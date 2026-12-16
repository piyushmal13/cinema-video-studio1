import unittest

from scripts.format_playbooks import (
    PLAYBOOKS,
    apply_playbook_to_scenes,
    beats_for_count,
    brainstorm_directory,
    playbook_instruction,
    resolve_playbook,
    specialist_brief,
)


class FormatPlaybookTests(unittest.TestCase):
    def test_directory_has_every_core_format_tree(self):
        directory = brainstorm_directory()
        keys = {item["key"] for item in directory["playbooks"]}
        self.assertEqual(keys, set(PLAYBOOKS))
        for item in directory["playbooks"]:
            self.assertGreaterEqual(len(item["beats"]), 7)
            self.assertTrue(item["vfxStack"])
            self.assertTrue(item["cameraCycle"])
            self.assertTrue(item["negativeRules"])
            self.assertTrue(item["voice"]["tone"])
        self.assertEqual(len(keys), 8)

    def test_prompt_routing_selects_the_right_tree(self):
        cases = {
            "Breaking news today: central bank rate decision": "news_highlight",
            "Create a 24-second vertical software product promo for Cinema Video Studio": "product_ad",
            "Explain how quantum computers work": "explainer",
            "Forex trading me kaise trade karte hain day one script banao": "tutorial_series",
            "Today forex market update gold price": "market_update",
            "Make a cinematic travel reel about Kyoto in autumn": "travel",
            "A documentary story about a village teacher": "story_documentary",
            "Technology explainer on how AI chips work": "technology",
        }
        for prompt, expected in cases.items():
            with self.subTest(prompt=prompt):
                self.assertEqual(resolve_playbook(prompt)["key"], expected)

    def test_news_request_mode_forces_news_playbook(self):
        playbook = resolve_playbook("Short update on policy", request_mode="news")
        self.assertEqual(playbook["key"], "news_highlight")

    def test_beats_distribute_for_any_scene_count_and_pin_hook_payoff(self):
        playbook = resolve_playbook("Explain how inflation works")
        for count in (1, 2, 4, 7, 12):
            beats = beats_for_count(playbook, count)
            self.assertEqual(len(beats), count)
            self.assertEqual(beats[0]["role"], playbook["beats"][0]["role"])
            if count >= 2:
                self.assertEqual(beats[-1]["role"], playbook["beats"][-1]["role"])

    def test_apply_playbook_assigns_cues_to_scenes_without_touching_narration(self):
        playbook = resolve_playbook("Product promo for a workflow app")
        scenes = [
            {"headline": "Manual work is slow", "visualQuery": "hands typing", "sfxCue": "whoosh"},
            {"headline": "One connected workflow", "visualQuery": "dashboard screen"},
            {"headline": "Send your brief", "visualQuery": "phone screen"},
        ]
        result = apply_playbook_to_scenes(scenes, playbook, "job-1")
        self.assertEqual(result[0]["storyRole"], "pain")
        self.assertEqual(result[-1]["storyRole"], "cta")
        for scene in result:
            self.assertEqual(scene["playbookKey"], "product_ad")
            self.assertTrue(scene["vfxCue"])
            self.assertTrue(scene["cameraMotion"])
            self.assertIn(scene["captionStyle"], {"ticker", "karaoke", "minimal", "documentary"})

    def test_prompt_instruction_contains_tree_voice_and_negative_rules(self):
        playbook = resolve_playbook("Forex Day 1 tutorial")
        instruction = playbook_instruction(playbook, 7)
        self.assertIn("DAY 01", instruction)
        self.assertIn("Voice direction", instruction)
        self.assertIn("Negative rules", instruction)
        self.assertIn("VFX stack", instruction)

    def test_specialist_briefs_are_auditable(self):
        playbook = resolve_playbook("Breaking news highlight")
        for key in (
            "news_highlight_editor",
            "explainer_curriculum_designer",
            "advertising_strategist",
            "tutorial_series_designer",
        ):
            brief = specialist_brief(key, playbook, "brief text")
            self.assertEqual(brief["specialist"], key)
            self.assertEqual(brief["playbook"], "news_highlight")


if __name__ == "__main__":
    unittest.main()
