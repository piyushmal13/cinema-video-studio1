import unittest

from scripts.editorial_blueprint import build_editorial_blueprint


class EditorialBlueprintTests(unittest.TestCase):
    def test_product_film_gets_progressive_interface_reveal_and_audio_score(self):
        identity = type("Identity", (), {"topic_kind": "commercial"})()
        plan = type("Plan", (), {"archetype": "product_demo"})()
        score = build_editorial_blueprint("A brokerage CRM platform demo", identity, plan, 6)
        self.assertEqual(score["genre"], "product")
        self.assertIn("progressive system reveal", score["storyGrammar"])
        self.assertEqual(len(score["beats"]), 6)
        self.assertTrue(all(beat["motionCue"] and beat["graphicCue"] and beat["soundCue"] for beat in score["beats"]))
        self.assertEqual(score["audioMix"]["truePeakCeilingDbtp"], -1.5)
        self.assertIn("learnedReferenceDna", score)
        self.assertIn("breath-sized phrases", score["learnedReferenceDna"]["humanVoice"])
        self.assertIn("graphicChoreography", score["learnedReferenceDna"])

    def test_market_update_uses_evidence_first_visuals(self):
        identity = type("Identity", (), {"topic_kind": "market_update"})()
        plan = type("Plan", (), {"archetype": "explainer"})()
        score = build_editorial_blueprint("Forex market update", identity, plan, 5)
        self.assertEqual(score["genre"], "market")
        self.assertIn("never fabricate a chart", score["beats"][0]["cutRule"])

    def test_documentary_protects_emotional_pauses(self):
        identity = type("Identity", (), {"topic_kind": "story"})()
        plan = type("Plan", (), {"archetype": "documentary"})()
        score = build_editorial_blueprint("A documentary human story", identity, plan, 4)
        self.assertEqual(score["genre"], "documentary")
        self.assertIn("emotional pauses", score["beats"][0]["cutRule"])


if __name__ == "__main__":
    unittest.main()
