from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.media_preflight import inspect_media_admission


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
            self.assertAlmostEqual(report["media_coverage"], 1 / 3)
            self.assertFalse(report["opening_media_backed"])
            self.assertTrue(report["critical_warnings"])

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
