import unittest
from unittest import mock

from scripts.market_intelligence import (
    build_news_storyboard,
    build_snapshot,
    enrich_scenes,
)
from scripts.prompt_intent import validate_storyboard

FIXTURE = {
    "fetchedAt": "2026-12-12T05:00:00Z",
    "fetchedAtEpoch": 1765515600.0,
    "errors": [],
    "news": [
        {
            "id": "wire_1",
            "headline": "Gold jumps as the dollar index cools",
            "summary": "Gold rose 1.2% after the dollar index slipped. Traders now watch the next US inflation print.",
            "source": "IFX Wire",
            "timestamp": "2026-12-12T04:45:00Z",
            "symbols": ["XAUUSD"],
            "impact": "high",
        },
        {
            "id": "wire_2",
            "headline": "Euro steadies before ECB remarks",
            "summary": "The euro traded in a narrow range before central-bank commentary.",
            "source": "IFX Wire",
            "timestamp": "2026-12-12T03:30:00Z",
            "symbols": ["EURUSD"],
            "impact": "medium",
        },
    ],
    "market": [
        {
            "symbol": "XAUUSD",
            "price": 4200.5,
            "prevClose": 4150.0,
            "changePct": 1.22,
            "high24h": 4212.0,
            "low24h": 4148.0,
            "source": "Yahoo Finance",
            "asOf": "2026-12-12T04:50:00Z",
        },
        {
            "symbol": "EURUSD",
            "price": 1.0791,
            "changePct": -0.42,
            "source": "Yahoo Finance",
            "asOf": "2026-12-12T04:50:00Z",
        },
    ],
    "calendar": [
        {
            "title": "US CPI m/m",
            "currency": "USD",
            "scheduled_at": "2099-01-15T13:30:00Z",
            "forecast": "0.3%",
            "previous": "0.2%",
        }
    ],
}


class MarketIntelligenceTests(unittest.TestCase):
    def test_pinned_wire_item_is_ranked_first(self):
        with mock.patch("scripts.market_intelligence._read_cache", return_value=None), mock.patch(
            "scripts.market_intelligence._fetch_raw", return_value=FIXTURE
        ):
            snapshot = build_snapshot(
                "gold market update",
                "market_update",
                news_item={
                    "headline": "Euro steadies before ECB remarks",
                    "summary": "The euro traded in a narrow range.",
                    "source": "IFX Wire",
                    "timestamp": "2026-12-12T03:30:00Z",
                    "symbols": ["EURUSD"],
                },
            )
        self.assertTrue(snapshot["available"])
        self.assertEqual(snapshot["news"][0]["headline"], "Euro steadies before ECB remarks")
        self.assertIn("XAUUSD 4200.5 (+1.22%)", snapshot["context"])
        self.assertIn("US CPI m/m", snapshot["context"])

    def test_enrichment_uses_exact_live_values(self):
        snapshot = {
            "available": True,
            "asOf": "2026-12-12T05:00:00Z",
            "primarySymbols": ["XAUUSD"],
            "market": [FIXTURE["market"][0], FIXTURE["market"][1]],
        }
        scenes = [{
            "type": "data_viz",
            "visualTreatment": "data_stage",
            "headline": "Gold moves",
            "visualQuery": "gold market data board",
        }]
        enriched = enrich_scenes(scenes, snapshot, "market_update")
        self.assertEqual(enriched[0]["marketSymbol"], "XAUUSD")
        self.assertEqual(enriched[0]["marketPrice"], 4200.5)
        self.assertEqual(enriched[0]["statValue"], "4,200.50")
        self.assertEqual(enriched[0]["marketSource"], "Yahoo Finance")
        self.assertEqual(
            enriched[0]["barValues"],
            [
                {"label": "XAUUSD", "value": 1.22},
                {"label": "EURUSD", "value": 0.42},
            ],
        )

    def test_grounded_news_fallback_is_valid_and_uses_real_numbers(self):
        with mock.patch("scripts.market_intelligence._read_cache", return_value=None), mock.patch(
            "scripts.market_intelligence._fetch_raw", return_value=FIXTURE
        ):
            snapshot = build_snapshot("gold market update", "market_update")
        storyboard = build_news_storyboard(
            "gold market update",
            snapshot,
            brand="IFXTRADES",
            color="#D4AF37",
            is_hinglish=True,
            seed="job-94",
        )
        validated = validate_storyboard(storyboard, 35)
        self.assertEqual(len(validated["scenes"]), 6)
        self.assertIn("Gold jumps as the dollar index cools", validated["narration"])
        self.assertIn("4,200.50", validated["narration"])
        self.assertIn("trade signal", validated["narration"])
        self.assertEqual(validated["storyboardProvider"], "ifx-news-fallback")
        for scene in validated["scenes"]:
            self.assertGreaterEqual(len(scene["visualQuery"].split()), 4)
            self.assertLessEqual(len(scene["visualQuery"].split()), 7)

    def test_unavailable_snapshot_returns_no_grounded_storyboard(self):
        self.assertEqual(build_news_storyboard("gold", {"available": False}), {})


if __name__ == "__main__":
    unittest.main()
