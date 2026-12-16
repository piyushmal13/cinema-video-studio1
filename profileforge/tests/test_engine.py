"""Tests for ProfileForge. Run: python3 -m unittest discover -s profileforge/tests -v"""
from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from profileforge import engine, ingest, publisher
from profileforge.config import Settings
from profileforge.server import create_server


def make_settings(directory: str, **overrides) -> Settings:
    path = Path(directory)
    return Settings(data_dir=path, db_path=path / "profileforge.db", images_dir=path / "images", **overrides)


class IngestTests(unittest.TestCase):
    def test_plain_text_separator(self) -> None:
        parsed = ingest.parse_import(content_text="First post about onboarding.\n---\nSecond post about activation.", content_format="auto")
        self.assertEqual([item["text"] for item in parsed["items"]], ["First post about onboarding.", "Second post about activation."])

    def test_csv_export_is_detected(self) -> None:
        csv_text = (
            "ShareCommentary,Date,Reactions,Comments\n"
            "\"Hello, world from onboarding\",2026-01-01,12,3\n"
            "Second post about retention,2026-01-02,5,1\n"
        )
        parsed = ingest.parse_import(content_text=csv_text, content_format="auto")
        self.assertEqual(len(parsed["items"]), 2)
        self.assertEqual(parsed["items"][0]["text"], "Hello, world from onboarding")
        self.assertEqual(parsed["items"][0]["reactions"], 12)
        self.assertEqual(parsed["items"][0]["published_at"], "2026-01-01")

    def test_json_metadata_and_items(self) -> None:
        payload = json.dumps({"name": "Demo Person", "headline": "Founder", "posts": [{"text": "Post one"}, {"commentary": "Post two"}]})
        parsed = ingest.parse_import(content_text=payload, content_format="auto")
        self.assertEqual(parsed["meta"]["name"], "Demo Person")
        self.assertEqual(len(parsed["items"]), 2)

    def test_empty_input_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ingest.parse_import(content_text="   ", content_format="auto")

    def test_item_limit(self) -> None:
        text = "\n---\n".join(f"Post number {i} with some useful words." for i in range(250))
        parsed = ingest.parse_import(content_text=text, content_format="text")
        self.assertEqual(len(parsed["items"]), ingest.MAX_ITEMS)


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = make_settings(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_demo_pipeline_deterministic(self) -> None:
        bundle = engine.create_profile_and_run(self.settings, {"demo": True})
        self.assertEqual(bundle["profile"]["name"], "Ananya Rao")
        self.assertEqual(bundle["profile"]["source"], "demo")
        analysis = bundle["analysis"]
        self.assertEqual(analysis["generated_by"], "deterministic")
        self.assertEqual(analysis["stats"]["posts_analyzed"], 8)
        terms = [theme["term"] for theme in analysis["themes"]]
        self.assertIn("onboarding", terms)
        self.assertTrue(analysis["voice"]["summary"])
        self.assertEqual(len(bundle["posts"]), 3)
        formats = {post["format"] for post in bundle["posts"]}
        self.assertEqual(formats, {"insight", "framework", "story"})
        for post in bundle["posts"]:
            self.assertEqual(post["status"], "pending_approval")
            self.assertGreater(post["critic"]["overall"], 0)
            self.assertTrue((self.settings.images_dir / post["image_file"]).is_file())
            svg = (self.settings.images_dir / post["image_file"]).read_text(encoding="utf-8")
            self.assertIn("<svg", svg)
            self.assertRegex(svg, r"PROFILEFORGE")
            # user content is escaped in the SVG
            self.assertNotIn("<script", svg)
        agents = {log["agent"] for log in bundle["logs"]}
        for expected in ("Scout", "VoiceAnalyst", "Strategist", "IdeaMiner", "PostWriter", "VisualDirector", "Critic", "ApprovalGate"):
            self.assertIn(expected, agents)
        self.assertIn("completed", bundle["run"]["status"])

    def test_manual_text_input_and_profile_name(self) -> None:
        bundle = engine.create_profile_and_run(
            self.settings,
            {"name": "Test Author", "headline": "Builder", "content_text": "Most teams get onboarding wrong.\n\nLook at the first ten minutes.\n---\n3 questions I ask about activation metrics before I trust a dashboard."},
        )
        self.assertEqual(bundle["profile"]["name"], "Test Author")
        self.assertEqual(bundle["profile"]["content_count"], 2)
        self.assertEqual(len(bundle["posts"]), 3)

    def test_approval_gate_and_manual_publish(self) -> None:
        bundle = engine.create_profile_and_run(self.settings, {"demo": True})
        post_id = bundle["posts"][0]["id"]
        with self.assertRaises(engine.InvalidStateError):
            engine.publish_post(self.settings, post_id)
        approved = engine.approve_post(self.settings, post_id)
        self.assertEqual(approved["posts"][0]["status"], "approved")
        with self.assertRaises(engine.InvalidStateError):
            engine.approve_post(self.settings, post_id)
        result = engine.publish_post(self.settings, post_id)
        self.assertFalse(result["result"]["published"])
        self.assertEqual(result["result"]["mode"], "manual")
        self.assertIn("#", result["result"]["export"]["text"])
        published_post = result["bundle"]["posts"][0]
        self.assertEqual(published_post["status"], "approved")
        self.assertEqual(published_post["publish_mode"], "manual")
        # Unapproved posts stay blocked.
        with self.assertRaises(engine.InvalidStateError):
            engine.publish_post(self.settings, bundle["posts"][1]["id"])

    def test_edit_revokes_approval_and_rerenders(self) -> None:
        bundle = engine.create_profile_and_run(self.settings, {"demo": True})
        post_id = bundle["posts"][0]["id"]
        engine.approve_post(self.settings, post_id)
        new_body = "A sharper edited hook.\n\n" + bundle["posts"][0]["body"]
        updated = engine.edit_post(self.settings, post_id, body=new_body, hashtags=["Onboarding", "#Activation", "bad tag!"])
        post = updated["posts"][0]
        self.assertEqual(post["status"], "pending_approval")
        self.assertEqual(post["approved_at"], "")
        self.assertEqual(post["hook"], "A sharper edited hook.")
        self.assertEqual(post["hashtags"], ["Onboarding", "Activation", "bad", "tag"])
        self.assertIn("A sharper edited hook.", (self.settings.images_dir / post["image_file"]).read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            engine.edit_post(self.settings, post_id, body="x" * 3001)
        with self.assertRaises(ValueError):
            engine.edit_post(self.settings, post_id, body="   ")

    def test_reject_blocks_publish(self) -> None:
        bundle = engine.create_profile_and_run(self.settings, {"demo": True})
        post_id = bundle["posts"][0]["id"]
        rejected = engine.reject_post(self.settings, post_id, "off-topic")
        self.assertEqual(rejected["posts"][0]["status"], "rejected")
        with self.assertRaises(engine.InvalidStateError):
            engine.publish_post(self.settings, post_id)
        with self.assertRaises(engine.InvalidStateError):
            engine.approve_post(self.settings, post_id)

    def test_unreachable_llm_falls_back_cleanly(self) -> None:
        settings = make_settings(
            self.tmp.name, llm_base_url="http://127.0.0.1:9/v1", llm_model="missing-model", llm_timeout=0.4
        )
        bundle = engine.create_profile_and_run(settings, {"demo": True})
        self.assertEqual(bundle["analysis"]["generated_by"], "deterministic")
        self.assertEqual(len(bundle["posts"]), 3)
        details = " ".join(log["detail"].lower() for log in bundle["logs"])
        self.assertIn("unavailable", details)

    def test_unknown_profile_raises(self) -> None:
        with self.assertRaises(engine.NotFoundError):
            engine.get_bundle(self.settings, "does-not-exist")


class PublisherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = make_settings(
            self.tmp.name, linkedin_token="test-token", linkedin_author_urn="urn:li:person:abc", linkedin_version="202506"
        )
        self.post = {
            "id": "x1", "hook": "Hook line", "body": "Hook line\n\nBody text.",
            "hashtags": ["Onboarding"], "image_prompt": "Card", "image_png": "", "image_file": "",
        }

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_missing_credentials_returns_manual_export(self) -> None:
        settings = make_settings(self.tmp.name)
        result = publisher.publish(settings, self.post)
        self.assertEqual(result["mode"], "manual")
        self.assertFalse(result["published"])
        self.assertIn("Hook line", result["export"]["text"])
        self.assertIn("#Onboarding", result["export"]["text"])

    def test_publish_text_payload(self) -> None:
        with mock.patch("profileforge.publisher._http") as http:
            http.return_value = {"status": 201, "headers": {"x-restli-id": "urn:li:share:123"}, "body": b""}
            result = publisher.publish(self.settings, self.post)
        self.assertTrue(result["published"])
        self.assertEqual(result["mode"], "linkedin")
        self.assertEqual(result["external_url"], "https://www.linkedin.com/feed/update/urn:li:share:123/")
        args, kwargs = http.call_args
        self.assertEqual(args[0], "POST")
        self.assertTrue(args[1].endswith("/rest/posts"))
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-token")
        self.assertEqual(kwargs["headers"]["LinkedIn-Version"], "202506")
        payload = json.loads(kwargs["data"].decode("utf-8"))
        self.assertEqual(payload["author"], "urn:li:person:abc")
        self.assertEqual(payload["visibility"], "PUBLIC")
        self.assertIn("#Onboarding", payload["commentary"])
        self.assertNotIn("content", payload)

    def test_publish_with_image_upload(self) -> None:
        self.settings.images_dir.mkdir(parents=True, exist_ok=True)
        (self.settings.images_dir / "post-x1.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
        post = {**self.post, "image_png": "post-x1.png"}
        with mock.patch("profileforge.publisher._upload_image", return_value="urn:li:image:9") as upload, \
             mock.patch("profileforge.publisher._http") as http:
            http.return_value = {"status": 201, "headers": {"x-restli-id": "urn:li:share:9"}, "body": b""}
            result = publisher.publish(self.settings, post)
        self.assertTrue(result["published"])
        upload.assert_called_once()
        payload = json.loads(http.call_args.kwargs["data"].decode("utf-8"))
        self.assertEqual(payload["content"]["media"]["id"], "urn:li:image:9")

    def test_http_error_returns_safe_error(self) -> None:
        with mock.patch("profileforge.publisher._http", side_effect=publisher.PublishError("LinkedIn API error 403: denied")):
            result = publisher.publish(self.settings, self.post)
        self.assertFalse(result["published"])
        self.assertEqual(result["mode"], "error")
        self.assertIn("403", result["message"])


class ServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = make_settings(self.tmp.name)
        self.server = create_server(self.settings, "127.0.0.1", 0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.tmp.cleanup()

    def request(self, method: str, path: str, payload=None) -> tuple[int, bytes]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read()

    def test_end_to_end_api(self) -> None:
        status, static = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"ProfileForge", static)
        status, body = self.request("GET", "/static/app.js")
        self.assertEqual(status, 200)
        self.assertIn(b"renderBundle", body)
        status, health = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(health)["status"], "ok")
        status, demo = self.request("GET", "/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(demo)["content"]), 8)

        status, raw = self.request("POST", "/api/profiles", {"demo": True})
        self.assertEqual(status, 200)
        bundle = json.loads(raw)
        profile_id = bundle["profile"]["id"]
        post = bundle["posts"][0]
        self.assertEqual(post["status"], "pending_approval")

        status, raw = self.request("GET", f"/api/images/{post['image_file']}")
        self.assertEqual(status, 200)
        self.assertIn(b"<svg", raw)
        if post["image_png"]:
            status, png = self.request("GET", f"/api/images/{post['image_png']}")
            self.assertEqual(status, 200)
            self.assertTrue(png.startswith(b"\x89PNG"))

        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.request("POST", f"/api/posts/{post['id']}/publish", {})
        self.assertEqual(ctx.exception.code, 409)
        ctx.exception.close()

        status, raw = self.request("POST", f"/api/posts/{post['id']}/approve", {})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["bundle"]["posts"][0]["status"], "approved")

        status, raw = self.request("POST", f"/api/posts/{post['id']}/publish", {})
        self.assertEqual(status, 200)
        data = json.loads(raw)
        self.assertEqual(data["result"]["mode"], "manual")
        self.assertEqual(data["bundle"]["posts"][0]["publish_mode"], "manual")

        status, raw = self.request("GET", f"/api/profiles/{profile_id}")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(raw)["posts"]), 3)

        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.request("GET", "/api/images/..%2f..%2fprofileforge.db")
        self.assertEqual(ctx.exception.code, 404)
        ctx.exception.close()


if __name__ == "__main__":
    unittest.main()
