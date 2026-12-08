from __future__ import annotations

import unittest

from scripts.media_relevance import score_media_candidate


class MediaRelevanceTests(unittest.TestCase):
    def test_gold_market_prefers_subject_specific_metadata(self):
        good = score_media_candidate("gold market bullion bars", "Gold bullion bars in vault")
        weak = score_media_candidate("gold market bullion bars", "Generic corporate office and data")
        self.assertTrue(good["accepted"])
        self.assertGreater(good["score"], weak["score"])
        self.assertFalse(weak["accepted"])

    def test_finance_queries_reject_candidates_without_financial_evidence(self):
        result = score_media_candidate(
            "forex market trading floor", "Generic abstract technology background"
        )
        self.assertFalse(result["accepted"])
        self.assertTrue(result["finance_mismatch"])

    def test_generic_queries_can_match_descriptive_tags(self):
        result = score_media_candidate(
            "robotic arm cleanroom", "Automated robotic arm in semiconductor cleanroom"
        )
        self.assertTrue(result["accepted"])
        self.assertIn("robotic", result["matched_terms"])


if __name__ == "__main__":
    unittest.main()
