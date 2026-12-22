import unittest

from scripts.format_playbooks import resolve_playbook
from scripts.master_approval import approve_and_repair_storyboard, review_storyboard


class MasterApprovalTests(unittest.TestCase):
    def _storyboard(self):
        return {
            "title": "Inflation Explained",
            "hook": "Why does your grocery bill keep rising?",
            "scenes": [
                {
                    "headline": "Why does your grocery bill keep rising every single month without fail?",
                    "visualQuery": "grocery store aisle",
                    "cameraMotion": "zoom_in",
                },
                {
                    "headline": "The money supply grows",
                    "visualQuery": "grocery store aisle",
                    "cameraMotion": "zoom_in",
                },
                {
                    "headline": "What it means for you",
                    "visualQuery": "family kitchen table",
                    "cameraMotion": "pan_right",
                },
            ],
        }

    def test_review_reports_dimensions_and_never_claims_fact_validation(self):
        playbook = resolve_playbook("Explain how inflation works in simple words")
        report = review_storyboard(self._storyboard(), playbook, "Inflation reduces how much your money can buy over time.", input_mode="brief")
        self.assertIn("dimensions", report)
        self.assertIn("factualCaution", report["dimensions"])
        self.assertEqual(report["reviewer"], "Master Editor-in-Chief")
        self.assertIn("claims still need source validation", report["dimensions"]["factualCaution"]["detail"])

    def test_repair_shortens_headline_varies_query_and_approves_plan(self):
        playbook = resolve_playbook("Explain how inflation works in simple words")
        narration = "Inflation reduces how much your money can buy over time."
        bundle = approve_and_repair_storyboard(
            self._storyboard(), playbook, narration, job_id="job-approval"
        )
        report = bundle["approval"]
        scenes = bundle["storyboard"]["scenes"]
        self.assertTrue(report["approved"])
        self.assertGreaterEqual(report["score"], 55)
        self.assertLessEqual(len(scenes[0]["headline"].split()), 7)
        self.assertNotEqual(scenes[0]["visualQuery"], scenes[1]["visualQuery"])
        self.assertEqual(scenes[0]["storyRole"], playbook["beats"][0]["role"])
        self.assertEqual(scenes[-1]["storyRole"], playbook["beats"][-1]["role"])
        self.assertTrue(report["repairsApplied"])
        # The supplied narration is never rewritten by approval.
        self.assertNotIn("narration", bundle["storyboard"])
        self.assertEqual(report["jobId"], "job-approval")

    def test_shortened_headline_drops_duplicate_bullets(self):
        playbook = resolve_playbook("Explain how inflation works in simple words")
        storyboard = {
            "title": "Pit Stop",
            "scenes": [
                {
                    "headline": "Race mein har tenth of a second matter karta hai",
                    "bullets": ["Race mein har tenth of a second", "Matter karta hai"],
                    "visualQuery": "pit crew closeup",
                },
                {
                    "headline": "Discipline race jeetne aur haarne ka farq banati hai",
                    "bullets": ["Discipline race jeetne", "Haarne ka farq banati hai"],
                    "visualQuery": "race car closeup",
                },
            ],
        }
        bundle = approve_and_repair_storyboard(storyboard, playbook, "Short line.", job_id="dedupe")
        scenes = bundle["storyboard"]["scenes"]
        self.assertEqual(scenes[0]["headline"], "Race mein har tenth of a second")
        self.assertEqual(scenes[0]["bullets"], ["Matter karta hai"])
        self.assertEqual(scenes[1]["headline"], "Discipline race jeetne aur haarne ka farq")
        self.assertEqual(scenes[1]["bullets"], [])

    def test_empty_storyboard_is_not_approved(self):
        playbook = resolve_playbook("Breaking news highlight")
        bundle = approve_and_repair_storyboard({"scenes": []}, playbook, "Short line.", job_id="empty")
        self.assertFalse(bundle["approval"]["approved"])
        self.assertTrue(bundle["approval"]["blocking"])


if __name__ == "__main__":
    unittest.main()
