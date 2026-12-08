# Product Intelligence

The Product Intelligence department inspects configured public product pages before product campaigns.

- HTTPS only, same-host only, robots.txt respected.
- Bounded crawl: maximum six pages per target, 1 MB per page and four-second request timeout.
- Extracts visible titles, descriptions, headings, paragraphs, interface labels and keyword-matched internal links.
- Does not access accounts, private APIs, hidden endpoints or off-domain sites.
- Site text is treated as the site's own statement, not independent proof. The script must not invent results, testimonials, savings, performance or customer outcomes.
- JavaScript-rendered sections may not be present in the extracted HTML.

Configure targets in config/product_intelligence_targets.json. Run:

    python scripts/product_intelligence.py

The report is written to out/product_intelligence_report.json.
