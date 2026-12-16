import unittest
from unittest.mock import patch

from scripts.prompt_intent import (
    compose_story_prompt,
    default_language_for_topic,
    parse_prompt_intent,
    validate_storyboard,
    with_default_language,
)


class PromptIntentTests(unittest.TestCase):
    def test_interprets_natural_format_duration_language_and_voice(self):
        intent = parse_prompt_intent(
            "/video Make a 90-second widescreen Hindi film with a female narrator",
            "vertical",
        )

        self.assertEqual(intent.format, "landscape")
        self.assertEqual(intent.mode, "cinema")
        self.assertEqual(intent.duration_sec, 90)
        self.assertEqual(intent.voice, "hi-IN-SwaraNeural")
        self.assertIn("90 seconds", intent.target_words)
        self.assertEqual(intent.min_narration_words, 230)
        self.assertNotIn("/video", intent.prompt)

    def test_45_second_brief_has_enough_narration_for_the_runtime_gate(self):
        intent = parse_prompt_intent(
            "/video Make a 45-second vertical reel about ocean science"
        )

        self.assertEqual(intent.min_narration_words, 115)
        self.assertIn("115 to 121 words", intent.target_words)

    def test_branding_is_opt_in_and_ifx_is_detected_from_explicit_request(self):
        general = parse_prompt_intent("Create a cinematic video about ocean science")
        self.assertEqual(general.brand, "")
        self.assertEqual(general.color, "#A8B2C0")

        ifx = parse_prompt_intent("Create today's market update reel for IFX Trades")
        self.assertEqual(ifx.brand, "IFXTRADES")
        self.assertEqual(ifx.color, "#D4AF37")

        excluded = parse_prompt_intent(
            "Create a market explainer but do not include IFX Trades branding"
        )
        self.assertEqual(excluded.brand, "")
        self.assertEqual(excluded.color, "#A8B2C0")

    def test_preserves_prompt_topic_after_brand_option(self):
        intent = parse_prompt_intent(
            "/video --brand=IFXTRADES --color=#12abEF Explain how solar panels work"
        )

        self.assertEqual(intent.brand, "IFXTRADES")
        self.assertEqual(intent.color, "#12ABEF")
        self.assertEqual(intent.prompt, "Explain how solar panels work")

    def test_explicit_natural_format_overrides_workflow_hint(self):
        intent = parse_prompt_intent("Create a 30 sec vertical reel about ocean science", "landscape")

        self.assertEqual(intent.format, "vertical")
        self.assertEqual(intent.duration_sec, 30)

    def test_supports_hinglish_and_cli_duration(self):
        intent = parse_prompt_intent(
            "--movie --duration=2m --hinglish --female A story about India's moon mission"
        )

        self.assertEqual(intent.format, "landscape")
        self.assertEqual(intent.duration_sec, 120)
        self.assertEqual(intent.voice, "hi-IN-SwaraNeural")
        self.assertEqual(intent.prompt, "A story about India's moon mission")

    def test_rejects_bad_color_and_empty_prompt(self):
        with self.assertRaisesRegex(ValueError, "Color must use"):
            parse_prompt_intent("--color=gold Explain solar power")
        with self.assertRaisesRegex(ValueError, "non-empty"):
            parse_prompt_intent("   ")

    def test_context_is_explicit_and_latest_request_is_authoritative(self):
        self.assertEqual(compose_story_prompt("New topic"), "New topic")
        contextual = compose_story_prompt("Make it shorter", "A film about ocean science")

        self.assertIn("Earlier requests:", contextual)
        self.assertIn("Latest request:\nMake it shorter", contextual)
        self.assertIn("overrides conflicting earlier details", contextual)

    def test_storyboard_requires_complete_narration_and_valid_scenes(self):
        scenes = [
            {
                "type": "cinema_hero",
                "weight": 1,
                "kicker": "OPENING",
                "headline": f"Scene {index}",
                "visualQuery": "cinematic ocean waves at night",
                "cameraMotion": "zoom_in",
                "sfxCue": "whoosh",
            }
            for index in range(5)
        ]
        storyboard = {
            "narration": "A complete narration with enough words for the requested short film.",
            "scenes": scenes,
        }

        self.assertIs(validate_storyboard(storyboard, 10), storyboard)
        with self.assertRaisesRegex(ValueError, "too short"):
            validate_storyboard(
                {"narration": "Too short.", "scenes": scenes},
                10,
            )
        short_count = validate_storyboard(
            {"narration": "Enough narration words for this validation case.", "scenes": scenes[:4]},
            1,
        )
        self.assertEqual(len(short_count["scenes"]), 4)
        self.assertAlmostEqual(sum(scene["weight"] for scene in short_count["scenes"]), 1.0)

    def test_storyboard_scene_counts_are_padded_trimmed_and_weights_normalized(self):
        base_scene = {
            "type": "cinema_hero",
            "weight": 4,
            "kicker": "OPENING",
            "headline": "Scene",
            "visualQuery": "cinematic ocean waves at night",
            "cameraMotion": "zoom_in",
            "sfxCue": "whoosh",
        }
        narration = "Enough narration words for flexible scene count normalization."

        padded = validate_storyboard(
            {"narration": narration, "scenes": [dict(base_scene)]},
            1,
        )
        self.assertEqual(len(padded["scenes"]), 3)
        self.assertEqual([scene["weight"] for scene in padded["scenes"]], [0.25, 0.25, 0.5])

        many_scenes = [
            {**base_scene, "weight": index if index % 2 else 0}
            for index in range(1, 17)
        ]
        normalized = validate_storyboard(
            {"narration": narration, "scenes": many_scenes},
            1,
        )
        self.assertEqual(len(normalized["scenes"]), 14)
        self.assertAlmostEqual(sum(scene["weight"] for scene in normalized["scenes"]), 1.0)
        self.assertTrue(all(scene["weight"] > 0 for scene in normalized["scenes"]))

    def test_storyboard_rejects_bad_chart_data(self):
        scenes = [
            {
                "type": "three_d_bars",
                "weight": 1,
                "kicker": "CHART",
                "headline": "Scene",
                "visualQuery": "cinematic chart glowing in darkness",
                "cameraMotion": "zoom_in",
                "sfxCue": "pulse",
                "barValues": [{"label": "Q1", "value": -1}],
            }
            for _ in range(5)
        ]

        with self.assertRaisesRegex(ValueError, "invalid chart data"):
            validate_storyboard(
                {"narration": "Enough narration words for this chart validation.", "scenes": scenes},
                1,
            )


    def test_roman_hindi_request_is_detected_as_hinglish(self):
        intent = parse_prompt_intent(
            "Pane hisab se aaj pura market ka overview nikal kar ek accha updates reel banao"
        )
        self.assertEqual(intent.voice, "hi-IN-MadhurNeural")
        self.assertEqual(intent.input_mode, "brief")

    def test_routed_story_script_preserves_lines_and_control_words(self):
        from scripts.research_director import route_production_request
        from scripts.viral_engineer import strip_viral_flags
        from scripts.creative_director import infer_creative_intent
        narration = "A customer found a note.\nIt said --viral on the cover."
        original = "Create an original story reel. --duration=29s\nSCRIPT:\n" + narration
        routed = route_production_request(original, research_enabled=False)
        parsed = parse_prompt_intent(strip_viral_flags(routed.prompt))
        self.assertEqual(parsed.input_mode, "script")
        self.assertEqual(parsed.script_text, narration)
        self.assertEqual(parsed.duration_sec, 29)
        self.assertEqual(infer_creative_intent(original).topic_kind, "story")

    def test_explicit_script_is_extracted_and_kept_as_source_text(self):
        supplied = (
            "Aaj hum gold market ke movement ko samjhenge. "
            "Dollar aur bond yields ka impact alag alag dekhenge. "
            "Koi bhi scenario certainty nahi hai. Risk ko samajhna zaroori hai."
        )
        prompt = "Make a 30 sec reel." + chr(10) + "SCRIPT:" + chr(10) + supplied
        intent = parse_prompt_intent(prompt)
        self.assertEqual(intent.input_mode, "script")
        self.assertEqual(intent.script_text, supplied)
        self.assertEqual(intent.voice, "hi-IN-MadhurNeural")


    def test_ifx_brand_profile_can_be_enabled_for_every_production(self):
        with patch.dict("os.environ", {"CINEMA_BRAND_PROFILE": "IFXTRADES"}):
            intent = parse_prompt_intent("Explain how gold spreads work")
        self.assertEqual(intent.brand, "IFXTRADES")
        self.assertEqual(intent.color, "#D4AF37")

    def test_explicit_brand_exclusion_overrides_ifx_profile(self):
        with patch.dict("os.environ", {"CINEMA_BRAND_PROFILE": "IFXTRADES"}):
            intent = parse_prompt_intent("Explain gold spreads without IFX Trades branding")
        self.assertEqual(intent.brand, "")


    def test_rejects_voiceover_that_repeats_the_title_phrase(self):
        narration = (
            "Gold market pricing responds to rates. "
            "The gold market also reflects currency demand. "
            "Investors compare the gold market with bond yields. "
            "Every gold market view needs a timestamp."
        )
        scenes = [{
            "type": "cinema_hero",
            "headline": "Gold prices",
            "kicker": "MARKET",
            "visualQuery": "gold bullion bars vault trading floor",
            "cameraMotion": "zoom_in",
            "sfxCue": "pulse",
            "weight": 1.0,
        }]
        storyboard = {
            "title": "Premium 30-Second Cinematic Hindi Gold-Market | Studio Production",
            "narration": narration,
            "scenes": scenes,
        }

        with self.assertRaisesRegex(ValueError, "repeats the title phrase"):
            validate_storyboard(storyboard, 1)

    def test_accepts_topic_specific_narration_with_natural_topic_mentions(self):
        narration = (
            "Gold market structure depends on more than one headline. "
            "XAU/USD spot and COMEX futures are different instruments. "
            "US real yields can change the opportunity cost of holding gold. "
            "A useful analysis checks the quote timestamp and the source. "
            "Liquidity and spreads matter during every trading session. "
            "Without verified live data, avoid inventing a current price."
        )
        scenes = [{
            "type": "cinema_hero",
            "headline": "Gold price drivers",
            "kicker": "MARKET",
            "visualQuery": "gold bullion bars vault trading floor",
            "cameraMotion": "zoom_in",
            "sfxCue": "pulse",
            "weight": 1.0,
        }]
        storyboard = {
            "title": "Gold Market | Market Explainer",
            "narration": narration,
            "scenes": scenes,
        }

        result = validate_storyboard(storyboard, 1)
        self.assertEqual(result["narration"], narration)

    def test_user_supplied_script_is_not_rewritten_or_rejected_by_generated_script_gate(self):
        narration = (
            "Gold market, gold market: this is the script the user supplied. "
            "The repeated phrase is intentional and must remain unchanged. "
            "Gold market analysis needs source checks and careful context. "
            "This exact wording belongs to the user, not the generated fallback."
        )
        scenes = [{
            "type": "cinema_hero",
            "headline": "Gold market",
            "kicker": "OPEN",
            "visualQuery": "gold bullion bars vault trading floor",
            "cameraMotion": "zoom_in",
            "sfxCue": "pulse",
            "weight": 1.0,
        }]
        storyboard = {
            "title": "Gold Market | User Script",
            "narration": narration,
            "scenes": scenes,
        }

        result = validate_storyboard(
            storyboard, 1, editorial_quality_check=False
        )
        self.assertEqual(result["narration"], narration)

    def test_topic_defaults_keep_news_english_and_explainers_hinglish(self):
        self.assertEqual(default_language_for_topic("market_update", "news"), "English")
        self.assertEqual(default_language_for_topic("market_update", "daily"), "Hinglish")
        self.assertEqual(default_language_for_topic("explainer"), "Hinglish")
        self.assertEqual(default_language_for_topic("travel"), "English")

        explainer = with_default_language(
            parse_prompt_intent("Explain how compound interest works"),
            "explainer",
        )
        self.assertEqual(explainer.voice, "hi-IN-MadhurNeural")
        self.assertIn("Hinglish", explainer.lang_instruction)

        news = with_default_language(
            parse_prompt_intent("Gold jumps as the dollar cools"),
            "market_update",
            "news",
        )
        self.assertFalse(news.voice.startswith("hi-IN-"))
        self.assertIn("English", news.lang_instruction)

    def test_explicit_language_always_wins_over_topic_defaults(self):
        intent = with_default_language(
            parse_prompt_intent("Explain how compound interest works in English"),
            "explainer",
        )
        self.assertEqual(intent.voice, parse_prompt_intent(
            "Explain how compound interest works in English"
        ).voice)
        self.assertIn("English", intent.lang_instruction)

if __name__ == "__main__":
    unittest.main()
