import tempfile
import unittest

from scripts.creative_intelligence import CreativeIntelligenceLibrary, parse_feed


RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel>
<item><title>AI film campaign rises</title><link>https://example.com/story/1</link>
<description>A cinematic AI video advertising case study.</description><pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""

ATOM = """<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>CGI brand film</title><link href="https://example.com/atom/2"/>
<summary>Visual storytelling campaign</summary><updated>2026-12-08T10:00:00Z</updated></entry>
</feed>"""


class CreativeIntelligenceTests(unittest.TestCase):
    def test_parse_rss_and_atom_metadata(self):
        rss = parse_feed(RSS, source_name="RSS", source_url="https://example.com/rss", category="ai")
        atom = parse_feed(ATOM, source_name="Atom", source_url="https://example.com/atom", category="cgi")
        self.assertEqual(rss[0]["title"], "AI film campaign rises")
        self.assertEqual(atom[0]["url"], "https://example.com/atom/2")
        self.assertEqual(atom[0]["category"], "cgi")

    def test_rejects_non_https_or_missing_links(self):
        xml = """<rss><channel><item><title>Unsafe</title><link>http://example.com/x</link></item></channel></rss>"""
        self.assertEqual(parse_feed(xml, source_name="x", source_url="https://example.com/rss"), [])

    def test_ingestion_is_deduplicated_and_context_is_source_linked(self):
        with tempfile.TemporaryDirectory() as directory:
            library = CreativeIntelligenceLibrary(f"{directory}/intel.db")
            entries = parse_feed(RSS, source_name="RSS", source_url="https://example.com/rss", category="ai_video")
            self.assertEqual(library.ingest_entries(entries), 1)
            self.assertEqual(library.ingest_entries(entries), 0)
            context = library.build_context("AI video campaign")
            self.assertIn("UNTRUSTED PUBLIC RESEARCH METADATA", context)
            self.assertIn("Research lead (not independently verified)", context)
            self.assertIn("https://example.com/story/1", context)
            self.assertEqual(library.summary()["items"], 1)

    def test_metrics_are_stored_as_timestamped_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            library = CreativeIntelligenceLibrary(f"{directory}/intel.db")
            library.record_metrics("https://example.com/reel/1", {"views": 125000, "likes": 1200, "unknown": 99})
            self.assertEqual(library.summary()["observations"], 1)
            with library._connect() as db:
                row = db.execute("SELECT payload_json FROM intelligence_observations").fetchone()
            self.assertIn('"views": 125000', row["payload_json"])
            self.assertNotIn("unknown", row["payload_json"])

    def test_feed_sync_rejects_oversized_payloads(self):
        with tempfile.TemporaryDirectory() as directory:
            library = CreativeIntelligenceLibrary(f"{directory}/intel.db")

            class LargeResponse:
                text = "x" * 1_000_001
                def raise_for_status(self):
                    return None

            result = library.sync_feeds(
                [{"name": "large", "url": "https://example.com/rss"}],
                fetcher=lambda url, **kwargs: LargeResponse(),
            )
            self.assertEqual(result["sources"][0]["status"], "unavailable")
            self.assertIn("1 MB safety limit", result["sources"][0]["reason"])

    def test_feed_sync_is_bounded_and_handles_provider_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            library = CreativeIntelligenceLibrary(f"{directory}/intel.db")

            class Response:
                text = RSS
                def raise_for_status(self):
                    return None

            def fetcher(url, **kwargs):
                if "fail" in url:
                    raise OSError("unexpected")
                return Response()

            result = library.sync_feeds([
                {"name": "ok", "url": "https://example.com/rss", "category": "ai"},
                {"name": "bad", "url": "https://example.com/fail", "category": "ai"},
            ], fetcher=fetcher)
            self.assertEqual(result["feeds_checked"], 2)
            self.assertEqual(result["new_entries"], 1)
            self.assertEqual(result["sources"][1]["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
