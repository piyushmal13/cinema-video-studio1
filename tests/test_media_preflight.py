from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.media_preflight import inspect_media_admission
from scripts.media_graphic_rescue import rescue_unbacked_scenes


class MediaPreflightTests(unittest.TestCase):
    def test_blocks_low_coverage_and_missing_opening_media(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scenes = [
                {"type": "live_action", "mediaKind": "none"},
                {"type": "live_action", "mediaKind": "image", "mediaFile": "gold.jpg"},
                {"type": "live_action", "mediaKind": "none"},
                {"type": "character_explain"},
            ]
            (root / "gold.jpg").write_bytes(b"image")
            data = root / "video_data.json"
            data.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
            report = inspect_media_admission(data, root)
            self.assertFalse(report["passed"])
            self.assertEqual(report["media_coverage"], 0.333)
            self.assertFalse(report["opening_media_backed"])
            self.assertTrue(report["critical_warnings"])

    def test_rescue_converts_only_missing_scenes_to_authored_graphics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "hero.mp4").write_bytes(b"real footage")
            scenes = [
                {"type": "cinema_hero", "headline": "Opening", "mediaMode": "video",
                 "mediaKind": "video", "mediaFile": "hero.mp4"},
                {"type": "editorial_montage", "headline": "Proof", "mediaMode": "video",
                 "mediaKind": "none"},
                {"type": "editorial_montage", "headline": "CTA", "mediaMode": "video",
                 "mediaKind": "none"},
            ]
            data = root / "video_data.json"
            data.write_text(json.dumps({"title": "Product commercial", "mode": "commercial",
                                        "scenes": scenes}), encoding="utf-8")
            rescue = rescue_unbacked_scenes(data, root)
            report = inspect_media_admission(data, root)
            saved = json.loads(data.read_text(encoding="utf-8"))
            self.assertEqual(rescue["rescued_count"], 2)
            self.assertTrue(report["passed"])
            self.assertEqual(saved["scenes"][0]["mediaKind"], "video")
            self.assertTrue(all(s["mediaMode"] == "graphic" for s in saved["scenes"][1:]))
            self.assertEqual(saved["scenes"][1]["visualTreatment"], "dashboard_grid")
            self.assertEqual(saved["scenes"][2]["visualTreatment"], "demo_cta")

    def test_explicit_graphic_led_rescue_waives_only_video_coverage_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("one.jpg", "two.jpg", "three.jpg"):
                (root / name).write_bytes(name.encode())
            scenes = [
                {"type": "live_action", "mediaKind": "image", "mediaFile": "one.jpg"},
                {"type": "live_action", "mediaKind": "image", "mediaFile": "two.jpg"},
                {"type": "live_action", "mediaKind": "image", "mediaFile": "three.jpg"},
                {"type": "editorial_montage", "mediaKind": "none", "mediaMode": "graphic"},
            ]
            data = root / "video_data.json"
            data.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
            strict = inspect_media_admission(data, root)
            rescued = inspect_media_admission(data, root, allow_graphic_led=True)
            self.assertFalse(strict["passed"])
            self.assertTrue(rescued["passed"])
            self.assertEqual(rescued["video_coverage"], 0.0)
            self.assertEqual(rescued["video_requirement"], "waived_for_explicit_graphic_led_fallback")
            self.assertTrue(any("graphic-led fallback" in warning for warning in rescued["warnings"]))

    def test_rescue_converts_image_only_reel_to_explicit_motion_graphics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scenes = []
            for index in range(7):
                name = f"plate-{index}.jpg"
                (root / name).write_bytes(f"unique image {index}".encode())
                scenes.append({
                    "type": "editorial_montage",
                    "headline": f"Beat {index}",
                    "visualQuery": f"unique subject {index}",
                    "visualTreatment": f"treatment-{index}",
                    "mediaMode": "video",
                    "mediaKind": "image",
                    "mediaFile": name,
                })
            scenes.extend([
                {"type": "cinema_hero", "headline": "Opening", "mediaMode": "graphic", "mediaKind": "none"},
                {"type": "process_diagram", "headline": "Mechanism", "mediaMode": "graphic", "mediaKind": "none"},
                {"type": "cinema_outro", "headline": "Close", "mediaMode": "graphic", "mediaKind": "none"},
            ])
            data = root / "video_data.json"
            data.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")

            rescue = rescue_unbacked_scenes(data, root)
            report = inspect_media_admission(
                data,
                root,
                allow_graphic_led=rescue["applied"],
                video_coverage_before_fallback=rescue["video_coverage_before_fallback"],
                footage_candidates_before_fallback=rescue["footage_candidate_scenes_before_fallback"],
            )
            saved = json.loads(data.read_text(encoding="utf-8"))

            self.assertTrue(rescue["video_requirement_waived"])
            self.assertEqual(rescue["video_coverage_before_fallback"], 0.0)
            self.assertTrue(all(scene["mediaKind"] == "image" for scene in saved["scenes"][:7]))
            self.assertTrue(all(scene["mediaMode"] == "graphic" for scene in saved["scenes"][:7]))
            self.assertTrue(all(scene["graphicRescue"]["sourceMediaKind"] == "image" for scene in saved["scenes"][:7]))
            self.assertTrue(report["passed"])
            self.assertEqual(report["video_coverage"], 0.0)
            self.assertEqual(report["video_requirement"], "waived_for_explicit_graphic_led_fallback")

    def test_accepts_complete_media_backed_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("hero.jpg", "market.mp4"):
                (root / name).write_bytes(name.encode())
            scenes = [
                {"type": "live_action", "mediaKind": "image", "mediaFile": "hero.jpg"},
                {"type": "live_action", "mediaKind": "video", "mediaFile": "market.mp4"},
                {"type": "character_explain"},
                {"type": "live_action", "mediaKind": "image", "mediaFile": "hero.jpg"},
            ]
            # Repeated source media is intentionally not allowed in cinematic plans.
            scenes[2] = {"type": "character_explain"}
            scenes[3] = {"type": "live_action", "mediaKind": "image", "mediaFile": "market.mp4"}
            # Make all live-action placements unique.
            (root / "closeup.jpg").write_bytes(b"closeup")
            scenes[3]["mediaFile"] = "closeup.jpg"
            data = root / "video_data.json"
            data.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
            report = inspect_media_admission(data, root)
            self.assertTrue(report["passed"])
            self.assertEqual(report["media_coverage"], 1.0)


if __name__ == "__main__":
    unittest.main()
