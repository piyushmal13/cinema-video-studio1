import unittest

from scripts.topic_comprehension import (
    DOMAIN_PROFILES,
    comprehend_topic,
    topic_brief_instruction,
)


class TopicComprehensionTests(unittest.TestCase):
    def test_domain_detection_routes_topics_to_expected_profiles(self):
        cases = (
            ("How does the forex bid-ask spread work for new traders?", "finance_markets"),
            ("AI agents are changing software engineering", "technology_ai"),
            ("Why do cats purr?", "biology_health"),
            ("The history of the Roman aqueducts", "history_culture"),
            ("Best street food in Bangkok", "travel_place"),
            ("How does a four-stroke engine work?", "everyday_mechanism"),
        )
        for brief, expected in cases:
            with self.subTest(brief=brief):
                result = comprehend_topic(brief, seed="domain-test")
                self.assertEqual(result["primaryDomain"], expected)
                self.assertEqual(result["domainLabel"], DOMAIN_PROFILES[expected]["label"])
                self.assertIn(expected, result["domains"])

    def test_subject_extraction_strips_commands_and_style_tails(self):
        result = comprehend_topic(
            "Create a 30-second vertical reel explaining how compound interest grows wealth "
            "with a cinematic dark style",
            topic_kind="explainer",
            seed="subject-test",
        )
        self.assertIn("compound interest", result["subject"].lower())
        self.assertNotIn("create", result["subject"].lower())
        self.assertNotIn("30-second", result["subject"])
        self.assertNotIn("cinematic", result["subject"].lower())

    def test_deterministic_for_same_seed_and_varies_angle_by_seed(self):
        kwargs = dict(topic_kind="explainer", duration_sec=30)
        first = comprehend_topic("How does GPS positioning work?", seed="job-1", **kwargs)
        again = comprehend_topic("How does GPS positioning work?", seed="job-1", **kwargs)
        self.assertEqual(first, again)
        angles = {
            comprehend_topic("How does GPS positioning work?", seed=f"job-{i}", **kwargs)["creativeAngle"]
            for i in range(8)
        }
        self.assertGreater(len(angles), 1)

    def test_evidence_is_never_invented_without_supplied_research(self):
        result = comprehend_topic(
            "How does inflation affect savings?",
            topic_kind="explainer",
            input_mode="brief",
            seed="evidence-test",
        )
        evidence = result["evidence"]
        self.assertEqual(evidence["mode"], "conceptual")
        self.assertEqual(evidence["findings"], [])
        self.assertEqual(evidence["mechanism"], [])
        self.assertTrue(any("Never invent" in rule for rule in evidence["rules"]))
        self.assertEqual(result["comprehensionScore"] <= 100, True)
        self.assertGreaterEqual(result["comprehensionScore"], 40)

    def test_research_and_insight_brief_ground_findings_and_motifs(self):
        result = comprehend_topic(
            "Explain the forex bid-ask spread",
            topic_kind="explainer",
            research_context=(
                "The bid-ask spread is the difference between the bid price and the ask price. "
                "Market makers widen spreads when liquidity is thin. "
                "Spreads tighten during major trading sessions when many orders compete."
            ),
            insight_brief={
                "keyFindings": ["Spreads widen when liquidity is thin."],
                "mechanismNotes": ["Market makers quote both sides of the trade."],
                "riskNotes": ["Slippage grows in fast markets."],
                "visualMotifs": ["currency pair ticket", "order book ladder"],
                "sourceCount": 3,
                "sourceDomains": ["investopedia.com", "babypips.com"],
                "confidence": "medium",
            },
            seed="research-test",
        )
        evidence = result["evidence"]
        self.assertEqual(evidence["mode"], "researched")
        self.assertEqual(evidence["confidence"], "medium")
        self.assertEqual(evidence["findings"][0], "Spreads widen when liquidity is thin.")
        self.assertTrue(any("bid-ask spread" in item.lower() for item in evidence["findings"]))
        self.assertEqual(evidence["mechanism"], ["Market makers quote both sides of the trade."])
        self.assertEqual(evidence["risks"], ["Slippage grows in fast markets."])
        self.assertEqual(evidence["sourcesCount"], 3)
        self.assertEqual(evidence["sourceDomains"], ["investopedia.com", "babypips.com"])
        self.assertIn("currency pair ticket", result["motifs"])
        self.assertIn("order book ladder", result["motifs"])

    def test_script_input_marks_evidence_as_supplied_script(self):
        result = comprehend_topic(
            "Script: Gold is a hedge, but it pays no interest.",
            topic_kind="explainer",
            input_mode="script",
            seed="script-test",
        )
        self.assertEqual(result["inputMode"], "script")

    def test_viewer_question_only_uses_real_questions(self):
        declaration = comprehend_topic(
            "AI agents are changing software engineering",
            topic_kind="technology",
            seed="q-declaration",
        )
        self.assertNotEqual(declaration["viewerQuestion"].lower(), "are changing software engineering?")
        self.assertTrue(declaration["viewerQuestion"].endswith("?"))
        question = comprehend_topic(
            "Why do cats purr?",
            topic_kind="explainer",
            seed="q-real",
        )
        self.assertEqual(question["viewerQuestion"], "Why do cats purr?")

    def test_audience_is_extracted_from_brief(self):
        result = comprehend_topic(
            "Explain forex spreads for absolute beginners in 30 seconds",
            topic_kind="explainer",
            seed="audience-test",
        )
        self.assertIn("beginners", result["audience"].lower())

    def test_every_domain_profile_has_complete_creative_fields(self):
        required = {
            "label", "pattern", "anchors", "metaphors", "assumptions", "tensions",
            "avoid", "audience", "register", "sound", "arc", "energy", "cut_seconds",
        }
        self.assertGreaterEqual(len(DOMAIN_PROFILES), 10)
        for key, profile in DOMAIN_PROFILES.items():
            with self.subTest(domain=key):
                self.assertTrue(required.issubset(profile.keys()))
                self.assertGreaterEqual(len(profile["anchors"]), 4)
                self.assertGreaterEqual(len(profile["metaphors"]), 3)
                self.assertGreaterEqual(len(profile["tensions"]), 3)
                self.assertGreaterEqual(len(profile["arc"]), 5)
                self.assertGreater(profile["cut_seconds"], 0.5)

    def test_playbook_beats_shape_the_narrative_plan(self):
        playbook = {
            "beats": [
                {"role": "hook", "visual": "Open on the spread gap on a live quote ticket"},
                {"role": "mechanism", "purpose": "Show the two prices and the gap between them"},
            ]
        }
        result = comprehend_topic(
            "How does the forex bid-ask spread work?",
            topic_kind="explainer",
            playbook=playbook,
            seed="playbook-test",
        )
        beats = result["narrativeBeats"]
        self.assertEqual(len(beats), 2)
        self.assertEqual(beats[0]["role"], "hook")
        self.assertIn("spread gap", beats[0]["intent"])
        self.assertEqual(beats[1]["role"], "mechanism")

    def test_pacing_energy_and_cut_rhythm_follow_topic_and_duration(self):
        market = comprehend_topic("Gold market update today", topic_kind="market_update", duration_sec=30, seed="p1")
        story = comprehend_topic("A village rebuilds after the flood", topic_kind="story", duration_sec=30, seed="p2")
        commercial = comprehend_topic("Launch film for a new running shoe", topic_kind="commercial", duration_sec=30, seed="p3")
        self.assertEqual(market["pacing"]["energy"], "urgent")
        self.assertEqual(story["pacing"]["energy"], "gentle")
        self.assertEqual(commercial["pacing"]["energy"], "kinetic")
        short = comprehend_topic("How do gears work?", topic_kind="explainer", duration_sec=15, seed="p4")
        long = comprehend_topic("How do gears work?", topic_kind="explainer", duration_sec=75, seed="p4")
        self.assertLess(short["pacing"]["cutEverySeconds"], long["pacing"]["cutEverySeconds"])

    def test_thesis_cliche_guard_and_instruction_contract(self):
        result = comprehend_topic(
            "How does the forex bid-ask spread work for new traders?",
            topic_kind="explainer",
            seed="contract-test",
        )
        self.assertTrue(result["thesis"])
        self.assertTrue(result["tension"])
        self.assertTrue(result["assumption"])
        self.assertGreaterEqual(len(result["emotionalArc"]), 5)
        self.assertTrue(any("glass cards" in item.lower() for item in result["clicheAvoid"]))
        contract = topic_brief_instruction(result)
        self.assertIn("TOPIC COMPREHENSION", contract)
        self.assertIn(result["viewerQuestion"], contract)
        self.assertIn("Thesis:", contract)
        self.assertIn("Never invent numbers", contract)
        self.assertEqual(topic_brief_instruction({}), "")

        grounded = comprehend_topic(
            "Explain the forex bid-ask spread",
            topic_kind="explainer",
            research_context="The bid-ask spread is the gap between bid and ask prices. Thin liquidity makes the spread wider.",
            seed="contract-grounded",
        )
        grounded_contract = topic_brief_instruction(grounded)
        self.assertIn("Grounded evidence notes", grounded_contract)
        self.assertNotIn("No external evidence was attached", grounded_contract)


if __name__ == "__main__":
    unittest.main()
