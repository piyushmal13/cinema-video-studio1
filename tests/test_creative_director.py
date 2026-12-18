import unittest

from scripts.creative_director import (
    build_creative_direction,
    choose_video_scene_indexes,
    classify_topic,
    derive_public_title,
    detect_language,
    detect_supplied_script,
    diversify_scenes,
    infer_creative_intent,
    resolve_creative_identity,
    select_editing_style,
    select_story_shape,
)


class CreativeDirectorTests(unittest.TestCase):
    def test_explicit_story_request_preserves_narrative_intent(self):
        self.assertEqual(classify_topic("Create an original story reel about a customer building a product."), "story")
        self.assertEqual(classify_topic("Ek founder ki kahani banao"), "story")
        self.assertEqual(classify_topic("एक ग्राहक की कहानी बनाओ"), "story")

    def test_detects_roman_hindi_in_natural_telegram_prompt(self):
        brief = "Pane hisab se aaj pura market ka overview nikal kar ek accha updates reel banao"
        self.assertEqual(detect_language(brief), "Hinglish")
        intent = infer_creative_intent(brief)
        self.assertEqual(intent.topic_kind, "market_update")
        self.assertTrue(intent.research_required)
        self.assertEqual(intent.input_mode, "brief")

    def test_lowercase_final_script_instruction_does_not_become_narration(self):
        prompt = (
            "Create a product promo for Cinema Video Studio. The narration below is final. "
            "Use every word in this exact order. SCRIPT: Har reel ek kahani hai. "
            "Send your brief on Telegram. END SCRIPT"
        )
        mode, extracted = detect_supplied_script(prompt)
        self.assertEqual(mode, "script")
        self.assertEqual(
            extracted,
            "Har reel ek kahani hai. Send your brief on Telegram.",
        )
        self.assertNotIn("use every word", extracted.casefold())
        self.assertEqual(
            infer_creative_intent(prompt).topic_kind,
            "commercial",
        )

    def test_public_title_comes_from_brief_not_script_instructions(self):
        prompt = (
            'Create a 30-second Hinglish cinematic explainer reel titled '
            '"The 2.2-Second Pit Stop" about how a Formula 1 pit crew changes four tyres. '
            'Use every word in this exact order. SCRIPT: Ek car do second mein rukti hai. END SCRIPT'
        )
        mode, script = detect_supplied_script(prompt)
        self.assertEqual(mode, "script")
        title = derive_public_title(prompt, script)
        self.assertEqual(title, "The 2.2-Second Pit Stop")

    def test_script_marker_preserves_user_supplied_narration(self):
        script = (
            "Gold moved higher during the session. The dollar softened after the release. "
            "Yields also moved lower. These developments do not guarantee the next move."
        )
        mode, extracted = detect_supplied_script("Make a 30 sec reel.\nSCRIPT:\n" + script)
        self.assertEqual(mode, "script")
        self.assertEqual(extracted, script)

    def test_long_detailed_instruction_is_not_assumed_to_be_a_script(self):
        brief = (
            "Please create a detailed explainer about how an electric vehicle battery works. "
            "Show the materials, cell structure, charging process, thermal management, "
            "safety controls, degradation and practical limitations. Make it accessible "
            "for people who are new to engineering and use clear visual examples."
        )
        self.assertEqual(detect_supplied_script(brief)[0], "brief")

    def test_classifies_market_update_separately_from_general_explainer(self):
        self.assertEqual(classify_topic("Aaj ka gold market overview"), "market_update")
        self.assertEqual(classify_topic("Explain how gold futures contracts work"), "explainer")
        self.assertEqual(classify_topic("A vertical explainer about forex spreads"), "explainer")
        self.assertEqual(classify_topic("Create a launch video for a new product"), "commercial")

    def test_editing_style_is_stable_per_job_and_selected_from_distinct_profiles(self):
        first = select_editing_style("job-2026-11-28-a")
        self.assertEqual(first, select_editing_style("job-2026-11-28-a"))
        self.assertIn(first[0], {
            "cinematic_documentary", "kinetic_editorial", "premium_minimal",
            "newsroom_data", "photo_essay", "high_energy_social", "product_ecosystem_reveal",
        })
        self.assertTrue(first[1])

    def test_commercial_director_uses_product_ecosystem_story_module(self):
        brief = build_creative_direction(
            "Create a product launch film for a brokerage technology platform",
            topic_kind="commercial",
            input_mode="brief",
            production_style="cinematic_commercial",
            seed="product-demo-test",
        )
        self.assertIn("COMMERCIAL STORY DIRECTOR", brief)
        self.assertIn("operator pain", brief)
        self.assertIn("visible evidence of fragmentation", brief)
        self.assertIn("connected-workflow reveal", brief)
        self.assertIn("never imply an unverified feature", brief)
        self.assertIn("Narration and edit must be one argument", brief)

    def test_non_commercial_films_do_not_inherit_product_ad_template(self):
        brief = build_creative_direction(
            "Explain why gold prices react to bond yields",
            topic_kind="explainer",
            input_mode="brief",
            production_style="visual_explainer",
            seed="gold-explainer-test",
        )
        self.assertNotIn("COMMERCIAL STORY DIRECTOR", brief)
        self.assertNotIn("feature constellation", brief)

    def test_video_generation_positions_are_spread_across_story(self):
        scenes = [{"weight": 1.0} for _ in range(12)]
        selected = choose_video_scene_indexes(scenes, max_clips=3)
        self.assertEqual(len(selected), 3)
        self.assertIn(0, selected)
        self.assertIn(11, selected)
        self.assertGreaterEqual(max(selected) - min(selected), 8)

    def test_story_shape_avoids_the_previous_production_shape(self):
        previous = select_story_shape("job-a")[0]
        rotated = select_story_shape("job-a", avoid=[previous])[0]

        self.assertNotEqual(previous, rotated)
        self.assertEqual(rotated, select_story_shape("job-a", avoid=[previous])[0])

    def test_creative_identity_rotates_story_and_motion_together(self):
        first = resolve_creative_identity("job-rotation")
        second = resolve_creative_identity(
            "job-rotation",
            avoid_story_shapes=[first.story_shape],
            avoid_motion_signatures=[first.motion_signature],
        )

        self.assertNotEqual(first.story_shape, second.story_shape)
        self.assertNotEqual(first.motion_signature, second.motion_signature)
        self.assertEqual(len(second.motifs), 3)

    def test_duplicate_visual_queries_are_repaired(self):
        scenes = [
            {"visualQuery": "cinematic gold market terminal closeup"},
            {"visualQuery": "cinematic gold market terminal closeup"},
            {"visualQuery": "gold bullion macro detail"},
        ]
        diversified = diversify_scenes(scenes)
        queries = [scene["visualQuery"].casefold() for scene in diversified]
        self.assertEqual(len(queries), len(set(queries)))


if __name__ == "__main__":
    unittest.main()
