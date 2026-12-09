import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.publish_failure_report import build_issue, main, post_issue


class PublishFailureReportTests(unittest.TestCase):
    def test_build_issue_names_run_and_reason(self):
        payload = build_issue(
            reason="generate: no model provider available",
            summary="",
            run_id="123",
            repository="owner/repo",
        )
        self.assertIn("stop 123", payload["title"])
        self.assertIn("no model provider available", payload["title"])
        self.assertIn("owner/repo/actions/runs/123", payload["body"])
        self.assertIn("**Reason:** generate: no model provider available", payload["body"])

    def test_build_issue_has_a_fallback_reason(self):
        payload = build_issue(reason="", summary="", run_id="9", repository="o/r")
        self.assertIn("without a recorded reason", payload["body"])

    def test_post_issue_returns_the_html_url(self):
        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

        calls = {}

        def opener(request, timeout=0):
            calls["url"] = request.full_url
            calls["body"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse(json.dumps({"html_url": "https://github.com/o/r/issues/7"}).encode())

        url = post_issue({"title": "t", "body": "b"}, "o/r", "token", opener=opener)
        self.assertEqual(url, "https://github.com/o/r/issues/7")
        self.assertTrue(calls["url"].endswith("/repos/o/r/issues"))
        self.assertEqual(calls["body"]["title"], "t")

    def test_main_reads_the_reason_file(self):
        with tempfile.TemporaryDirectory() as directory:
            reason = Path(directory) / "reason.txt"
            reason.write_text("frame_qa: motion specialist failed", encoding="utf-8")
            with mock.patch.dict("os.environ", {"GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "5"}, clear=False):
                os_environ_token = "GITHUB_TOKEN"
                with mock.patch.dict("os.environ", {os_environ_token: ""}, clear=False):
                    self.assertEqual(
                        main(["--reason", str(reason), "--report", str(Path(directory) / "missing.json")]), 0
                    )


if __name__ == "__main__":
    unittest.main()
