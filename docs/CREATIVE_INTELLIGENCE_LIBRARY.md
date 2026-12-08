# Creative Intelligence Library

The Creative Intelligence Library is a low-cost, persistent discovery layer for the production house.

## What it does

- Reads a bounded list of public HTTPS RSS/Atom feeds (search trends, AI video advertising, CGI campaigns and financial-content leads).
- Stores source metadata, title, URL, summary, publication time and capture time in SQLite.
- Deduplicates by source URL.
- Builds prompt-relevant context with explicit "research lead, not independently verified" labels.
- Stores reference-analysis observations and timestamped user/official-API-supplied metrics (views, likes, shares, saves, retention and watch time) without inventing missing values.
- Uses the existing .cache/cinema-media cache directory so the library can persist between GitHub Actions runs when the cache is restored.

## What it does not claim

RSS discovery is not social video analytics. It does not scrape private Instagram/TikTok accounts, download copyrighted creator videos, infer views, or pretend it inspected a video frame-by-frame. YouTube channel statistics require an official API integration and configured channel IDs; Instagram/TikTok metrics require authorized platform access. Supplied reference videos continue through the existing local reference analyzer.

## Configuration

Edit config/creative_intelligence_sources.json to add public feed URLs. All feeds must use HTTPS. The sync is bounded to 12 feeds, 25 entries per feed and a five-second request timeout. Network failures are non-fatal and reported per source.

Set CINEMA_INTELLIGENCE_ENABLED=0 to disable feed sync. Set CINEMA_INTELLIGENCE_DB to choose a different SQLite path. No paid API key is required.

## CLI

    python scripts/creative_intelligence.py --sync --prompt "AI video advertising"

The report is written to out/creative_intelligence_report.json.
