from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.media_graphic_rescue import rescue_unbacked_scenes


class MediaGraphicRescueTests(unittest.TestCase):
    def test_preserves_verified_media_and_rescues_only_missing_product_scenes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "hero.mp4").write_bytes(b"verified")
            payload = {
                "title": "Brokerage software product commercial",
                "mode": "commercial",
                "scenes": [
                    {"type": "cinema_hero", "headline": "One platform", "mediaMode": "video",
                     "mediaKind": "video", "mediaFile": "hero.mp4"},
                    {"type": "editorial_montage", "headline": "Disconnected tools",
                     "mediaMode": "video", "mediaKind": "none"},
                    {"type": "cinema_outro", "headline": "Book a demo",
                     "mediaMode": "video", "mediaKind": "none"},
                ],
            }
            path = root / "video_data.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            result = rescue_unbacked_scenes(path, root)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["genre"], "product")
            self.assertEqual(result["rescued_count"], 2)
            self.assertEqual(saved["scenes"][0]["mediaKind"], "video")
            self.assertEqual(saved["scenes"][1]["visualTreatment"], "dashboard_grid")
            self.assertEqual(saved["scenes"][2]["visualTreatment"], "demo_cta")
            self.assertEqual(saved["scenes"][2]["mediaMode"], "graphic")
            self.assertEqual(saved["scenes"][2]["graphicIntent"], "rescue")

    def test_general_fallback_uses_distinct_authored_treatments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "video_data.json"
            path.write_text(json.dumps({"scenes": [
                {"type": "cinema_hero", "headline": "A"},
                {"type": "editorial_montage", "headline": "B"},
                {"type": "editorial_montage", "headline": "C"},
            ]}), encoding="utf-8")
            result = rescue_unbacked_scenes(path, root)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["rescued_count"], 3)
            self.assertEqual(len({s["visualTreatment"] for s in saved["scenes"]}), 3)
            self.assertTrue(all(s["mediaMode"] == "graphic" for s in saved["scenes"]))
            self.assertTrue(all(s["graphicIntent"] == "rescue" for s in saved["scenes"]))

    def test_adjacent_repeated_treatments_are_separated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "video_data.json"
            path.write_text(json.dumps({"scenes": [
                {"type": "cinema_hero", "headline": "A", "mediaMode": "graphic",
                 "visualTreatment": "process_blueprint"},
                {"type": "process_diagram", "headline": "B", "mediaMode": "graphic",
                 "visualTreatment": "process_blueprint"},
            ]}), encoding="utf-8")
            rescue_unbacked_scenes(path, root)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertNotEqual(
                saved["scenes"][0]["visualTreatment"],
                saved["scenes"][1]["visualTreatment"],
            )

    def test_existing_director_graphic_keeps_authored_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "video_data.json"
            path.write_text(json.dumps({"scenes": [
                {"type": "process_diagram", "headline": "Flow", "mediaMode": "graphic"},
            ]}), encoding="utf-8")

            rescue_unbacked_scenes(path, root)
            saved = json.loads(path.read_text(encoding="utf-8"))

            self.assertEqual(saved["scenes"][0]["graphicIntent"], "director")


if __name__ == "__main__":
    unittest.main()
