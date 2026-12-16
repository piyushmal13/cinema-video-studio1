import json
from pathlib import Path
import unittest

from scripts.product_motion import direct_product_motion, ground_degraded_workflow
from scripts.visual_quality import audit_visual_plan
from scripts.viral_engineer import build_viral_plan


class ProductMotionTests(unittest.TestCase):
    def test_named_workflow_is_shared_in_order_and_unverified_labels_are_ignored(self):
        scenes = [{"type": "editorial_montage", "bullets": ["Integrations"]} for _ in range(6)]
        brief = (
            "Create a software demo.\n"
            "Workflow: Trade Record → Add your reason -> Decision review\n"
            "Example note: I wrote down what I saw."
        )

        direct_product_motion(scenes, brief, "technology")

        self.assertEqual(
            [s["productMotion"]["phase"] for s in scenes],
            ["hook", "fragment", "action", "reveal", "detail", "end"],
        )
        for scene in scenes:
            self.assertEqual(scene["productMotion"]["items"], ["Trade Record", "Add your reason", "Decision review"])
            self.assertEqual(scene["productMotion"]["exampleNote"], "I wrote down what I saw.")
            self.assertEqual(scene["mediaMode"], "graphic")
            self.assertEqual(scene["transitionStyle"], "cut")
        self.assertFalse(scenes[0]["sfxRequired"])
        self.assertEqual(scenes[2]["sfxCue"], "pulse")

    def test_short_software_promo_requests_a_supported_scene_count(self):
        brief = "Tradebook product demo. Workflow: Trade record → Decision review"
        self.assertEqual(build_viral_plan(brief, "shorts", 29).scene_count, 6)
        self.assertEqual(build_viral_plan(brief, "shorts", 15).scene_count, 4)
        self.assertGreaterEqual(build_viral_plan("Product launch for a bicycle.", "shorts", 29).scene_count, 7)

    def test_workflow_survives_whitespace_normalization(self):
        scenes = [{"type": "editorial_montage"} for _ in range(6)]
        brief = "App product demo. Workflow: Trade Record → Decision review Example note: A visible note."

        direct_product_motion(scenes, brief, "commercial")

        self.assertEqual(scenes[0]["productMotion"]["items"], ["Trade Record", "Decision review"])
        self.assertEqual(scenes[0]["productMotion"]["exampleNote"], "A visible note.")

    def test_model_bullets_cannot_introduce_new_features(self):
        scenes = [{"bullets": ["Logs", "Guaranteed Returns", "Import"]} for _ in range(4)]
        direct_product_motion(scenes, "Commercial for an app that supports Logs and Import.", "commercial")
        self.assertEqual(scenes[0]["productMotion"]["items"], ["Logs", "Import"])
        self.assertEqual(
            [scene["productMotion"]["phase"] for scene in scenes],
            ["hook", "action", "reveal", "end"],
        )

    def test_editorial_and_unsupported_product_briefs_keep_existing_direction(self):
        for brief, kind in [
            ("A documentary about app developers who rely on Logs and Import.", "story"),
            ("A product reel for a bike with Logs and Import.", "commercial"),
            ("A product reel for an app that opens Logs.", "commercial"),
        ]:
            with self.subTest(brief=brief):
                scenes = [{"bullets": ["Logs", "Import"]} for _ in range(6)]
                direct_product_motion(scenes, brief, kind)
                self.assertTrue(all("productMotion" not in scene for scene in scenes))

    def test_degraded_promo_keeps_named_product_workflow_and_cta(self):
        brief = ("Create a Hinglish software product promo for Cinema Video Studio. "
                 "Workflow: Write brief → Story direction → Render reel → Quality review. "
                 "Example note: Check clear voice and stable graphics. Use a fast reveal. "
                 "End with the call to action: Send your brief on Telegram.")
        original = {"degradedMode": True, "narration": "Generic placeholder",
                    "scenes": [{"headline": "Generic placeholder"} for _ in range(6)]}
        result = ground_degraded_workflow(original, brief, "commercial", is_hinglish=True)
        self.assertEqual(result["title"], "Cinema Video Studio")
        self.assertEqual(result["explicitWorkflowBrand"], "Cinema Video Studio")
        self.assertIn("Send your brief on Telegram", result["narration"])
        self.assertEqual(result["scenes"][-1]["subline"], "Send your brief on Telegram")
        self.assertNotIn("Generic placeholder", result["narration"])
        direct_product_motion(result["scenes"], brief, "commercial")
        self.assertEqual(result["scenes"][0]["productMotion"]["items"],
                         ["Write brief", "Story direction", "Render reel", "Quality review"])
        self.assertEqual(result["scenes"][0]["productMotion"]["exampleNote"],
                         "Check clear voice and stable graphics.")

    def test_workflow_grounding_does_not_replace_nonfallback_or_narrative_briefs(self):
        for degraded, kind in [(False, "commercial"), (True, "story")]:
            original = {"degradedMode": degraded, "narration": "Original narration",
                        "scenes": [{"headline": "Original"} for _ in range(6)]}
            brief = "Documentary about an app. Workflow: Logs → Review" if kind == "story" else "Software promo. Workflow: Logs → Review"
            result = ground_degraded_workflow(original, brief, kind, is_hinglish=False)
            self.assertEqual(result["narration"], "Original narration")

    def test_ifx_fixture_passes_visual_admission_as_authored_workflow(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "ifxtrades-workflow.json"
        scenes = json.loads(example.read_text(encoding="utf-8"))["scenes"]
        report = audit_visual_plan(scenes)

        self.assertEqual(report["media_backed_scenes"], 0)
        self.assertEqual(report["substantive_visual_coverage"], 1)
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["critical_warnings"], [])


if __name__ == "__main__":
    unittest.main()
