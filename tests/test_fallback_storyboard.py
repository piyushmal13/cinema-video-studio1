import unittest

from scripts.fallback_storyboard import build_varied_storyboard
from scripts.prompt_intent import narration_quality_issue, validate_storyboard

LIGHTHOUSE = (
    "A 45 second cinematic vertical film about the lighthouse keepers who guided "
    "ships before satellites existed. Use only real historical detail, name the "
    "places, and do not invent facts, numbers or quotes."
)
GOLD = "A 45 second market update about gold, real yields and demand channels. No live price claim."
HINGLISH = (
    "Ek 45 second vertical Hinglish video banao: forex spread kaise kaam karta hai, "
    "bid ask aur execution cost samjhao."
)


def _build(prompt: str, job_id: str, hinglish: bool = False) -> dict:
    return build_varied_storyboard(
        prompt, "IFXTRADES", "#D4AF37", "shorts", hinglish,
        min_words=108, job_id=job_id,
    )


class FallbackStoryboardTests(unittest.TestCase):
    def test_subject_phrase_holds_no_relative_pronoun(self):
        storyboard = _build(LIGHTHOUSE, "job-1")
        self.assertEqual(storyboard["title"], "Lighthouse Keepers | Studio Film")

    def test_fallback_narration_passes_the_quality_gate(self):
        # The gate rejected the fallback script, which stopped whole productions
        # whenever every AI provider was unavailable.
        for prompt, hinglish in ((LIGHTHOUSE, False), (GOLD, False), (HINGLISH, True)):
            for index in range(6):
                storyboard = _build(prompt, f"job-{index}", hinglish)
                self.assertEqual(
                    narration_quality_issue(storyboard["narration"], storyboard["title"]),
                    "",
                    f"{prompt[:40]} job-{index} repeats the subject",
                )

    def test_fallback_passes_full_storyboard_validation(self):
        storyboard = _build(LIGHTHOUSE, "job-2")
        validated = validate_storyboard(storyboard, 100)
        self.assertGreaterEqual(len(validated["scenes"]), 3)
        for scene in validated["scenes"]:
            self.assertTrue(4 <= len(scene["visualQuery"].split()) <= 7)

    def test_two_jobs_on_one_topic_differ(self):
        narration = {
            _build(LIGHTHOUSE, f"job-{index}")["narration"] for index in range(5)
        }
        self.assertGreaterEqual(len(narration), 4, "fallback narration must vary by job")

    def test_fallback_scenes_are_designed_graphics(self):
        # Mismatched stock photos failed the media admission gate; a degraded
        # film is an authored explainer, so every scene is a graphic.
        storyboard = _build(LIGHTHOUSE, "job-4")
        self.assertEqual({scene["mediaMode"] for scene in storyboard["scenes"]}, {"graphic"})

    def test_fallback_is_marked_as_degraded(self):
        storyboard = _build(LIGHTHOUSE, "job-3")
        self.assertTrue(storyboard["degradedMode"])
        self.assertEqual(storyboard["storyboardProvider"], "subject-led-fallback")


if __name__ == "__main__":
    unittest.main()
