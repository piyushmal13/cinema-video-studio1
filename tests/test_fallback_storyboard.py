import unittest

from scripts.fallback_storyboard import build_script_storyboard, build_varied_storyboard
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

    def test_script_fallback_keeps_every_word_and_builds_rich_scenes(self):
        script = (
            "Ek Formula 1 car sirf do point do second mein rukti hai, aur chaar tyre badal jaate hain. "
            "Yeh magic nahi, ek drilled team ka system hai. "
            "Pehle, gun man signal par wait karta hai; car aate hi har wheel ke paas ek athlete pahunchta hai. "
            "Phir, pneumatic wheel gun ek hi second mein purane nut ko kholta hai. "
            "Naya tyre pehle se ready hota hai, sahi temperature aur sahi direction mein. "
            "Team ka ek hi goal hota hai: har move pehle se practice kiya hua ho. "
            "Isliye twenty mechanics ek body ki tarah kaam karte hain. "
            "Race mein har tenth of a second matter karta hai. "
            "Aur yahi discipline race jeetne aur haarne ka farq banti hai."
        )
        storyboard = build_script_storyboard(script, job_id="pit-stop-test")
        self.assertEqual(storyboard["narration"], script)
        self.assertEqual(storyboard["hook"], script.split(". ")[0] + ".")
        self.assertNotIn("every word", storyboard["narration"].casefold())
        self.assertNotIn("Studio Film", storyboard["title"])
        validated = validate_storyboard(storyboard, 1, editorial_quality_check=False)
        self.assertGreaterEqual(len(validated["scenes"]), 5)
        self.assertEqual(
            {scene["mediaMode"] for scene in validated["scenes"]},
            {"image", "video"},
        )
        self.assertNotIn("What people assume", [scene["headline"] for scene in validated["scenes"]])
        for scene in validated["scenes"]:
            self.assertTrue(scene.get("bullets"), scene["headline"])
            self.assertTrue(4 <= len(scene["visualQuery"].split()) <= 7, scene["visualQuery"])
            self.assertTrue(
                any(word in scene["visualQuery"].casefold().split() for word in (
                    "wide", "macro", "closeup", "overhead", "aerial", "detail", "location", "studio"
                )),
                scene["visualQuery"],
            )

    def test_script_headlines_and_bullets_are_complete_phrases(self):
        script = (
            "Ek Formula 1 car sirf 2.2 second mein rukti hai, aur chaar tyre badal jaate hain. "
            "Yeh magic nahi, ek drilled team ka system hai. "
            "Pehle, gunman signal par wait karta hai; car aate hi har wheel ke paas ek athlete pahunchta hai. "
            "Phir, pneumatic wheel gun ek hi second mein purane nut ko kholta hai. "
            "Naya tyre pehle se ready hota hai, sahi temperature aur sahi direction mein. "
            "Team ka ek hi goal hota hai: har move pehle se practice kiya hua ho. "
            "Isliye twenty mechanics ek body ki tarah kaam karte hain. "
            "Race mein har tenth of a second matter karta hai. "
            "Aur yahi discipline race jeetne aur haarne ka farq banati hai."
        )
        storyboard = build_script_storyboard(script, job_id="complete-phrases")
        headlines = [scene["headline"] for scene in storyboard["scenes"]]
        self.assertIn("Chaar tyre badal jaate hain", headlines)
        self.assertIn("Naya tyre pehle se ready hota hai", headlines)
        self.assertIn("Team ka ek hi goal hota hai", headlines)
        self.assertIn("Race mein har tenth of a second matter karta hai", headlines)
        self.assertIn("Discipline race jeetne aur haarne ka farq banati hai", headlines)
        self.assertNotIn("Pneumatic wheel gun ek hi second mein purane", headlines)
        self.assertIn("2.2 second mein rukti hai", " ".join(storyboard["scenes"][0]["bullets"]))
        for scene in storyboard["scenes"]:
            self.assertTrue(2 <= len(scene["bullets"]) <= 4, scene["bullets"])
            for bullet in scene["bullets"]:
                self.assertGreaterEqual(len(bullet.split()), 2)
                self.assertNotIn(bullet.casefold(), {"pneumatic wheel gun ek hi"})

    def test_fallback_scenes_are_designed_graphics(self):
        # Mismatched stock photos failed the media admission gate; a degraded
        # film is an authored explainer, so every scene is a graphic.
        storyboard = _build(LIGHTHOUSE, "job-4")
        self.assertEqual({scene["mediaMode"] for scene in storyboard["scenes"]}, {"graphic"})

    def test_fallback_is_marked_as_degraded(self):
        storyboard = _build(LIGHTHOUSE, "job-3")
        self.assertTrue(storyboard["degradedMode"])
        self.assertEqual(storyboard["storyboardProvider"], "subject-led-fallback")

    def test_forex_spread_fallback_is_specific_and_respects_runtime_budget(self):
        storyboard = build_varied_storyboard(
            "30-second Hinglish explainer about forex spreads, bid, ask and execution cost",
            "", "#A8B2C0", "shorts", True,
            min_words=65, max_words=81, job_id="spread-runtime",
        )
        narration = storyboard["narration"].casefold()
        self.assertLessEqual(len(storyboard["narration"].split()), 81)
        self.assertIn("bid", narration)
        self.assertIn("ask", narration)
        self.assertIn("liquidity", narration)
        self.assertIn("execution cost", narration)
        self.assertIn("spread direction predict nahi karta", narration)
        self.assertIn(
            "Ask minus bid",
            [scene["headline"] for scene in storyboard["scenes"]],
        )


if __name__ == "__main__":
    unittest.main()
