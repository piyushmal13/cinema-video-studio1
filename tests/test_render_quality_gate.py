import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from scripts.render_quality_gate import (
    OCR_SAMPLE_WIDTH,
    apply_media_preflight_policy,
    enforce_minimum_visible_compositions,
    overlapping_boxes,
    inspect_planned_boundaries,
)


class RenderQualityGateTests(unittest.TestCase):
    def test_equal_luma_colour_cut_is_visible_in_rgb(self):
        red = np.full((96, 96, 3), [255, 0, 0], dtype=np.uint8)
        green = np.full((96, 96, 3), [0, 130, 0], dtype=np.uint8)
        with patch("scripts.render_quality_gate.shutil.which", return_value="ffmpeg"), patch(
            "scripts.render_quality_gate.subprocess.run",
            side_effect=[SimpleNamespace(stdout=red.tobytes()), SimpleNamespace(stdout=green.tobytes())],
        ):
            report = inspect_planned_boundaries("film.mp4", [{"startSec": 0}, {"startSec": 2}])
        self.assertEqual(report["shot_count"], 2)
        self.assertGreater(report["boundaries"][0]["changedArea"], 0.9)

    def test_small_caption_change_does_not_count_as_a_composition(self):
        before = np.zeros((96, 96, 3), dtype=np.uint8)
        after = before.copy()
        after[5:12, 5:12] = 255
        with patch("scripts.render_quality_gate.shutil.which", return_value="ffmpeg"), patch(
            "scripts.render_quality_gate.subprocess.run",
            side_effect=[SimpleNamespace(stdout=before.tobytes()), SimpleNamespace(stdout=after.tobytes())],
        ):
            report = inspect_planned_boundaries("film.mp4", [{"startSec": 0}, {"startSec": 2}])
        self.assertEqual(report["shot_count"], 1)

    def test_collapsed_scene_edit_fails_regardless_of_transition_style(self):
        report = enforce_minimum_visible_compositions({
            "passed": True,
            "errors": [],
            "cuts": {"available": True, "shot_count": 2},
        }, 6)

        self.assertFalse(report["passed"])
        self.assertTrue(any("2 visible compositions" in item for item in report["errors"]))

    def test_scene_edit_with_enough_visible_compositions_passes(self):
        report = enforce_minimum_visible_compositions({
            "passed": True,
            "errors": [],
            "cuts": {"available": True, "shot_count": 4},
        }, 6)

        self.assertTrue(report["passed"])
        self.assertEqual(report["errors"], [])
    def test_detects_intersecting_text_boxes(self):
        rows = [
            {"level": "5", "text": "ENTRY", "left": "10", "top": "10", "width": "100", "height": "30"},
            {"level": "5", "text": "TRADER", "left": "40", "top": "18", "width": "100", "height": "30"},
        ]
        self.assertEqual(len(overlapping_boxes(rows)), 1)

    def test_ignores_overwide_same_baseline_ocr_word_box(self):
        # Tesseract may extend the first word's box over the next word even
        # though both words are visibly side-by-side on one baseline.
        rows = [
            {"level": "5", "text": "PRECISION", "left": "150", "top": "902", "width": "240", "height": "22"},
            {"level": "5", "text": "TODAY", "left": "253", "top": "898", "width": "51", "height": "37"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_ignores_tight_kerning_same_baseline_ocr_boxes(self):
        # Frame 0023 of run 46842048972: Tesseract reads both words clearly on
        # the same baseline, but its EQUITY box extends over 92% of ONE. This
        # is a kerning/accent segmentation artifact, not a visible collision.
        rows = [
            {"level": "5", "text": "EQUITY", "left": "225", "top": "853", "width": "151", "height": "27", "conf": "96"},
            {"level": "5", "text": "ONE", "left": "340", "top": "849", "width": "39", "height": "35", "conf": "89"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_does_not_flag_separate_text_lines(self):
        rows = [
            {"level": "5", "text": "TITLE", "left": "10", "top": "10", "width": "100", "height": "25"},
            {"level": "5", "text": "SUBTITLE", "left": "10", "top": "50", "width": "140", "height": "20"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_ignores_non_word_tesseract_rows(self):
        rows = [{"level": "4", "text": "LINE", "left": "10", "top": "10", "width": "100", "height": "20"}]
        self.assertEqual(overlapping_boxes(rows), [])



    def test_ignores_minor_adjacent_line_box_overlap_from_real_render(self):
        # Frame 0022: the bottoms of Tesseract's "se" box and the next-line
        # "ki" box overlap by only ~28%; the rendered glyphs remain readable.
        rows = [
            {"level": "5", "text": "se", "left": "153", "top": "363", "width": "39", "height": "65", "conf": "93.1"},
            {"level": "5", "text": "ki", "left": "155", "top": "419", "width": "34", "height": "32", "conf": "92.3"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_ignores_words_on_adjacent_baselines(self):
        # Run 61, frames 0039/0042: "Questions" ends line 1 and "and" starts
        # line 2. Their Tesseract boxes met at the line boundary and produced a
        # 0.38 area overlap, but the rendered words never touched.
        rows = [
            {"level": "5", "text": "Questions:", "left": "190", "top": "905", "width": "260", "height": "64", "conf": "94"},
            {"level": "5", "text": "and", "left": "250", "top": "955", "width": "120", "height": "42", "conf": "95"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_still_detects_words_stacked_on_each_other(self):
        # A real collision: one word printed on top of another shares almost
        # all of the shorter box's vertical space.
        rows = [
            {"level": "5", "text": "LATEST", "left": "100", "top": "400", "width": "220", "height": "60", "conf": "93"},
            {"level": "5", "text": "UPDATE", "left": "60", "top": "430", "width": "200", "height": "50", "conf": "92"},
        ]
        self.assertEqual(len(overlapping_boxes(rows)), 1)

    def test_ignores_low_confidence_tesseract_fragments(self):
        # Frames 0042-0046: Tesseract sees a tiny, low-confidence "A"/"5"
        # fragment at the edge between "Stop-loss" and "Risk"; not a real word.
        rows = [
            {"level": "5", "text": "Stop-loss", "left": "288", "top": "378", "width": "157", "height": "32", "conf": "90.9"},
            {"level": "5", "text": "A", "left": "382", "top": "409", "width": "10", "height": "7", "conf": "43.1"},
            {"level": "5", "text": "Risk", "left": "360", "top": "411", "width": "73", "height": "26", "conf": "96.4"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_ignores_punctuation_only_tesseract_noise(self):
        # A thin rule can make Tesseract emit standalone noise tokens with no
        # letters or digits; those are not rendered words.
        rows = [
            {"level": "5", "text": "the", "left": "100", "top": "400", "width": "50", "height": "24", "conf": "95"},
            {"level": "5", "text": ">»", "left": "115", "top": "404", "width": "22", "height": "18", "conf": "80"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_still_detects_substantial_real_overlap_with_confidence(self):
        rows = [
            {"level": "5", "text": "ENTRY", "left": "10", "top": "10", "width": "100", "height": "30", "conf": "95"},
            {"level": "5", "text": "TRADER", "left": "40", "top": "18", "width": "100", "height": "30", "conf": "94"},
        ]
        self.assertEqual(len(overlapping_boxes(rows)), 1)

    def test_adjacent_wrapped_headline_lines_are_not_a_collision(self):
        # Run 47108019587: "0.95%" and "Nifty" are two lines of one headline.
        # Tesseract's uneven box heights made them overlap by 60% of the
        # shorter box even though the glyphs were on separate baselines.
        rows = [
            {"level": "5", "text": "0.95%", "left": "100", "top": "500", "width": "50", "height": "20", "conf": "95"},
            {"level": "5", "text": "Nifty", "left": "100", "top": "452", "width": "50", "height": "60", "conf": "95"},
        ]
        self.assertEqual(overlapping_boxes(rows), [])

    def test_stacked_words_on_different_baselines_are_still_a_collision(self):
        rows = [
            {"level": "5", "text": "HEADLINE", "left": "100", "top": "480", "width": "100", "height": "40", "conf": "95"},
            {"level": "5", "text": "SUBTITLE", "left": "140", "top": "485", "width": "100", "height": "40", "conf": "95"},
        ]
        self.assertEqual(len(overlapping_boxes(rows)), 1)

    def test_ocr_samples_at_native_render_width(self):
        # Run 48305207508: at 540 px Tesseract merged the kicker "THE REVERSAL"
        # and the headline "THE OPPOSITE" into one tall word box, so the frame
        # looked like a text collision. The same frame is clean from 900 px up.
        self.assertGreaterEqual(OCR_SAMPLE_WIDTH, 900)

    def test_explicit_graphic_rescue_waives_only_the_video_footage_warning(self):
        video_warning = "Real video footage coverage is below 25% (0/4 live-action scenes)."
        plan = {
            "passed": True,
            "video_coverage": 0.0,
            "critical_warnings": [video_warning],
            "warnings": [],
        }
        preflight = {
            "passed": True,
            "video_requirement": "waived_for_explicit_graphic_led_fallback",
            "video_coverage": 0.0,
            "graphic_rescue": {"applied": True, "rescued_count": 2},
        }

        result = apply_media_preflight_policy(plan, preflight)

        self.assertTrue(result["passed"])
        self.assertEqual(result["critical_warnings"], [])
        self.assertEqual(result["waived_critical_warnings"], [video_warning])
        self.assertEqual(result["video_coverage"], 0.0)
        self.assertEqual(
            result["video_requirement"],
            "waived_for_explicit_graphic_led_fallback",
        )
        self.assertTrue(any("must not be described as live-action" in item for item in result["warnings"]))

    def test_explicit_graphic_rescue_is_reported_after_images_leave_video_denominator(self):
        plan = {"passed": True, "video_coverage": 1.0, "critical_warnings": [], "warnings": []}
        preflight = {
            "passed": True,
            "video_requirement": "waived_for_explicit_graphic_led_fallback",
            "video_coverage": 0.0,
            "graphic_rescue": {"applied": True, "rescued_count": 10},
        }

        result = apply_media_preflight_policy(plan, preflight)

        self.assertTrue(result["passed"])
        self.assertEqual(result["video_requirement"], "waived_for_explicit_graphic_led_fallback")
        self.assertTrue(any("still-image plates" in item for item in result["warnings"]))

    def test_graphic_waiver_does_not_hide_other_critical_visual_warnings(self):
        video_warning = "Real video footage coverage is below 25% (0/4 live-action scenes)."
        media_warning = "Media coverage is below 75% (2/4 live-action scenes)."
        plan = {
            "passed": True,
            "critical_warnings": [video_warning, media_warning],
            "warnings": [],
        }
        preflight = {
            "passed": True,
            "video_requirement": "waived_for_explicit_graphic_led_fallback",
            "graphic_rescue": {"applied": True},
        }

        result = apply_media_preflight_policy(plan, preflight)

        self.assertFalse(result["passed"])
        self.assertEqual(result["critical_warnings"], [media_warning])
        self.assertEqual(result["waived_critical_warnings"], [video_warning])

    def test_video_waiver_is_rejected_without_a_successful_explicit_rescue(self):
        video_warning = "Real video footage coverage is below 25% (0/4 live-action scenes)."
        plan = {"passed": True, "critical_warnings": [video_warning], "warnings": []}
        preflight = {
            "passed": True,
            "video_requirement": "waived_for_explicit_graphic_led_fallback",
            "graphic_rescue": {"applied": False},
        }

        result = apply_media_preflight_policy(plan, preflight)

        self.assertFalse(result["passed"])
        self.assertEqual(result["critical_warnings"], [video_warning])
        self.assertEqual(result["waived_critical_warnings"], [])

    def test_quality_gate_cli_help_has_no_duplicate_video_data_option(self):
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "scripts/render_quality_gate.py", "--help"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--video-data", result.stdout)


if __name__ == "__main__":
    unittest.main()
