import json
import tempfile
import unittest
from pathlib import Path

from scripts.reference_style_profile import (
    _cadence,
    _ocr_from_json,
    _parse_tesseract_tsv,
    build_profile,
    prompt_context,
)


class ReferenceStyleProfileTests(unittest.TestCase):
    def test_missing_video_returns_safe_empty_profile(self):
        profile = build_profile(video_path="does-not-exist.mp4")

        self.assertFalse(profile["available"])
        self.assertEqual(profile["schema_version"], 1)
        self.assertEqual(profile["editor_rules"], [])
        self.assertEqual(profile["audio"], {})
        self.assertEqual(profile["motion"], {})
        self.assertTrue(profile["limitations"])

    def test_cadence_measures_regular_hard_cuts(self):
        cadence = _cadence(
            {"scene_cuts_sec": [0.03, 4.6, 9.2, 13.8, 18.4]},
            "does-not-exist.mp4",
            23.0,
        )

        self.assertEqual(cadence["shot_count"], 5)
        self.assertEqual(cadence["average_shot_sec"], 4.6)
        self.assertGreaterEqual(cadence["regularity"], 0.99)
        self.assertEqual(cadence["transition_bias"], "hard_cut")

    def test_external_ocr_json_produces_typography_signals(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ocr.json"
            path.write_text(json.dumps([{
                "frame": "shot-01.jpg",
                "words": [
                    {"text": "MARKETS", "conf": 96, "bbox": [100, 800, 250, 835]},
                    {"text": "TODAY", "conf": 94, "bbox": [260, 805, 350, 838]},
                ],
            }]), encoding="utf-8")

            result = _ocr_from_json(path)

        self.assertTrue(result["available"])
        self.assertEqual(result["dominant_zone"], "lower_third")
        self.assertEqual(result["sample_text"], ["MARKETS", "TODAY"])
        self.assertGreater(result["median_word_height_1080"], 30)

    def test_tesseract_tsv_parser_keeps_confident_level_five_words(self):
        tsv = "\n".join([
            "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
            "5\t1\t1\t1\t1\t1\t100\t800\t150\t35\t96\tMARKETS",
            "5\t1\t1\t1\t1\t2\t260\t805\t90\t33\t42\tweak",
        ])

        words = _parse_tesseract_tsv(tsv)

        self.assertEqual([word["text"] for word in words], ["MARKETS"])
        self.assertEqual(words[0]["y"], 0.833)

    def test_prompt_context_is_bounded_and_direction_only(self):
        profile = {
            "available": True,
            "cadence": {"average_shot_sec": 4.63, "shot_count": 11, "regularity": 0.98},
            "grade": {"look": "near-black neutral with near-white type"},
            "typography": {"available": True, "dominant_zone": "lower_third", "median_word_height_1080": 60},
            "audio": {"available": True, "median_rms_db": -21.5, "working_range_db": 25.8},
            "motion": {"available": True, "median_frame_delta": 0.7},
            "editor_rules": ["Use one short message per shot."],
        }

        result = prompt_context(profile, "existing direction")

        self.assertLessEqual(len(result), 1200)
        self.assertIn("existing direction", result)
        self.assertIn("4.63s", result)
        self.assertIn("never copy footage", result)
        self.assertIn("one short message", result)

    def test_prompt_context_without_profile_preserves_existing(self):
        self.assertEqual(
            prompt_context({"available": False}, "keep this"),
            "keep this",
        )


if __name__ == "__main__":
    unittest.main()
