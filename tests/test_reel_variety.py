"""Regression tests for the 'same reel every time' failure mode."""

import os
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import generate_assets
from scripts.fallback_storyboard import build_varied_storyboard
from scripts.media_memory import MediaUsageLedger
from scripts.prompt_intent import parse_prompt_intent
from scripts.stock_video_engine import _rotated
from scripts.viral_engineer import build_viral_plan


class FallbackVarietyTests(unittest.TestCase):
    def test_different_jobs_get_different_storyboards_for_the_same_brief(self):
        first = build_varied_storyboard(
            "Explain how gold-market liquidity works", "", "#fff", "shorts",
            False, min_words=60, job_id="job-one",
        )
        second = build_varied_storyboard(
            "Explain how gold-market liquidity works", "", "#fff", "shorts",
            False, min_words=60, job_id="job-two",
        )
        self.assertNotEqual(first["narration"], second["narration"])
        self.assertNotEqual(
            [(scene["kicker"], scene["headline"]) for scene in first["scenes"]],
            [(scene["kicker"], scene["headline"]) for scene in second["scenes"]],
        )
        self.assertTrue(first["degradedMode"])

    def test_same_job_is_reproducible(self):
        args = ("A short film on ocean plastics", "", "#fff", "shorts", False)
        first = build_varied_storyboard(*args, job_id="stable-job")
        second = build_varied_storyboard(*args, job_id="stable-job")
        self.assertEqual(first, second)

    def test_fallback_has_six_distinct_filmable_scenes(self):
        storyboard = build_varied_storyboard(
            "Create a reel about how a modern port works", "", "#fff", "shorts",
            False, min_words=60, job_id="job-media",
        )
        scenes = storyboard["scenes"]
        self.assertEqual(len(scenes), 6)
        self.assertEqual(
            len({scene["visualQuery"].casefold() for scene in scenes}), 6
        )
        for scene in scenes:
            self.assertTrue(4 <= len(scene["visualQuery"].split()) <= 7)
            # The degraded fallback is intentionally graphic-only: stock search
            # cannot vouch for an arbitrary sentence, and a designed graphic
            # always matches the line it illustrates.
            self.assertEqual(scene["mediaMode"], "graphic")


class ProductionIdentityTests(unittest.TestCase):
    def test_hook_and_narrator_rotate_with_the_production_key(self):
        prompt = "Explain how compound interest works"
        first = build_viral_plan(prompt, "shorts", 45, variation_key="job-one")
        second = build_viral_plan(prompt, "shorts", 45, variation_key="job-two")
        self.assertNotEqual(first.hook_type, second.hook_type)
        voices = {
            parse_prompt_intent(prompt, variation_key=f"job-{index}").voice
            for index in range(12)
        }
        self.assertGreater(len(voices), 1)

    def test_explainer_keeps_concrete_footage_and_drops_abstract_stock(self):
        scenes = [
            {
                "type": "cinema_hero",
                "headline": "Open",
                "visualQuery": "wide trading floor opening bell",
                "mediaMode": "graphic",
            },
            {
                "type": "data_viz",
                "headline": "System",
                "visualQuery": "workflow system process",
                "mediaMode": "video",
            },
            {
                "type": "cinema_outro",
                "headline": "Close",
                "visualQuery": "documentary city architecture dusk",
                "mediaMode": "graphic",
            },
        ]
        result = generate_assets.enforce_explainer_visuals(scenes, "explainer")
        self.assertIn(result[0]["mediaMode"], {"video", "image"})
        self.assertIn(result[2]["mediaMode"], {"video", "image"})
        self.assertEqual(result[1]["mediaMode"], "graphic")
        self.assertEqual(result[1]["mediaFiles"], [])

    def test_duplicate_scene_gets_a_new_headline_not_just_a_new_query(self):
        scenes = [
            {
                "type": "cinema_hero", "kicker": "HOOK", "headline": "Same claim",
                "visualQuery": "gold bars in a vault",
            },
            {
                "type": "data_viz", "kicker": "DATA", "headline": "Same claim",
                "visualQuery": "gold bars in a vault",
            },
        ]
        result = generate_assets.diversify_scenes(scenes)
        self.assertNotEqual(result[0]["visualQuery"], result[1]["visualQuery"])
        self.assertNotEqual(result[0]["headline"], result[1]["headline"])


class AudioCraftTests(unittest.TestCase):
    def test_reveal_drops_are_framed_around_decision_points_only(self):
        filters = generate_assets._reveal_drop_filters([1.0, 5.5])
        self.assertEqual(len(filters), 2)
        self.assertIn("between(t,0.840,1.100)", filters[0])
        self.assertIn("between(t,5.340,5.600)", filters[1])
        self.assertEqual(generate_assets._reveal_drop_filters([0.1]), [])
        self.assertEqual(generate_assets._reveal_drop_filters(None), [])


class MediaRotationTests(unittest.TestCase):
    def test_rotated_candidates_are_stable_and_job_specific(self):
        items = ["a", "b", "c", "d", "e"]
        self.assertEqual(items, _rotated(items, ""))
        first = _rotated(items, "job-one")
        second = _rotated(items, "job-two")
        self.assertEqual(first, _rotated(items, "job-one"))
        self.assertNotEqual(first, second)
        self.assertEqual(sorted(first), sorted(items))

    def test_still_video_fingerprints_are_distinct(self):
        ledger = MediaUsageLedger()
        self.assertNotEqual(
            ledger.pexels_fingerprint("123"),
            ledger.pexels_fingerprint("124"),
        )
        self.assertNotEqual(
            ledger.pexels_fingerprint("123"),
            ledger.pixabay_fingerprint("123"),
        )

    def test_stale_reference_files_are_ignored(self):
        with tempfile.TemporaryDirectory() as root:
            stale = os.path.join(root, "reference.json")
            with open(stale, "w", encoding="utf-8") as handle:
                handle.write("{}")
            old = time.time() - 10 * 86400
            os.utime(stale, (old, old))
            with patch.dict(os.environ, {"CINEMA_REFERENCE_ENABLED": "1"}):
                self.assertFalse(generate_assets._reference_files_are_current(stale))
                recent = time.time()
                os.utime(stale, (recent, recent))
                self.assertTrue(generate_assets._reference_files_are_current(stale))


if __name__ == "__main__":
    unittest.main()
