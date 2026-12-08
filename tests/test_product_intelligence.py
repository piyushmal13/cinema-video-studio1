import unittest

from scripts.product_intelligence import ProductSiteAuditor, _PageParser, _safe_page_url, build_product_context


class Response:
    def __init__(self, text, url, status=200, content_type="text/html"):
        self.text = text
        self.url = url
        self.status_code = status
        self.headers = {"content-type": content_type}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            error = requests.HTTPError(f"HTTP {self.status_code}")
            error.response = self
            raise error


class ProductIntelligenceTests(unittest.TestCase):
    def test_parser_extracts_visible_content_and_links(self):
        parser = _PageParser()
        parser.feed("""
            <html><head><title>TradeBook</title><meta name="description" content="A trading journal"></head>
            <body><script>secret()</script><h1>Trade Journal</h1>
            <p>Review every trade.</p><a href="/tradebook">Explore TradeBook</a></body></html>
        """)
        result = parser.result()
        self.assertEqual(result["title"], "TradeBook")
        self.assertIn("Trade Journal", result["headings"])
        self.assertIn("Review every trade.", result["paragraphs"])
        self.assertEqual(result["links"][0]["href"], "/tradebook")

    def test_auditor_stays_on_same_host_and_respects_robots(self):
        pages = {
            "https://example.com/robots.txt": "User-agent: *\nAllow: /\n",
            "https://example.com/": '<html><title>Home</title><h1>Trading tools</h1><a href="/tradebook">TradeBook</a><a href="https://evil.example/x">external</a></html>',
            "https://example.com/tradebook": '<html><title>TradeBook</title><h1>Trade journal</h1><p>Review trades and risk.</p></html>',
        }

        def fetcher(url, **kwargs):
            if url not in pages:
                raise AssertionError(f"unexpected URL: {url}")
            return Response(pages[url], url)

        auditor = ProductSiteAuditor(fetcher=fetcher, max_pages=4)
        report = auditor.audit({
            "name": "Example product",
            "url": "https://example.com/",
            "keywords": ["tradebook", "journal"],
        })
        self.assertEqual(report["status"], "audited")
        self.assertEqual(report["pages_inspected"], 2)
        self.assertTrue(all(page["url"].startswith("https://example.com/") for page in report["pages"]))

    def test_redirect_off_host_is_rejected(self):
        pages = {
            "https://example.com/robots.txt": "User-agent: *\nAllow: /\n",
            "https://example.com/": Response("<html></html>", "https://evil.example/"),
        }

        def fetcher(url, **kwargs):
            value = pages[url]
            return value if isinstance(value, Response) else Response(value, url)

        report = ProductSiteAuditor(fetcher=fetcher).audit({
            "name": "Example", "url": "https://example.com/", "keywords": [],
        })
        self.assertEqual(report["status"], "no_public_pages")
        self.assertIn("redirect left the configured host", report["errors"][0]["reason"])

    def test_rejects_private_and_local_targets(self):
        self.assertFalse(_safe_page_url("https://127.0.0.1/", "127.0.0.1"))
        self.assertFalse(_safe_page_url("https://localhost/", "localhost"))
        self.assertFalse(_safe_page_url("https://example.com:8443/", "example.com"))

    def test_redirects_are_checked_before_following(self):
        pages = {
            "https://example.com/robots.txt": "User-agent: *\\nAllow: /\\n",
        }

        class Redirect:
            status_code = 302
            headers = {"location": "https://evil.example/steal"}
            url = "https://example.com/"

            def raise_for_status(self):
                return None

        def fetcher(url, **kwargs):
            if url.endswith("robots.txt"):
                return Response(pages[url], url)
            if url == "https://example.com/":
                return Redirect()
            raise AssertionError("off-host redirect must never be requested")

        report = ProductSiteAuditor(fetcher=fetcher).audit({
            "name": "Example", "url": "https://example.com/", "keywords": [],
        })
        self.assertEqual(report["status"], "no_public_pages")
        self.assertIn("redirect target left", report["errors"][0]["reason"])

    def test_context_marks_site_text_as_unverified(self):
        context = build_product_context({
            "pages": [{"title": "TradeBook", "url": "https://example.com/tradebook",
                       "headings": ["Trade journal"], "paragraphs": ["Track your trades."]}]
        })
        self.assertIn("UNTRUSTED PUBLIC PRODUCT-SITE OBSERVATIONS", context)
        self.assertIn("Track your trades.", context)
        self.assertIn("not independent verification", context)


if __name__ == "__main__":
    unittest.main()
