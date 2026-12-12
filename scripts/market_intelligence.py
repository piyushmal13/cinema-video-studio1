"""Live market intelligence for the cinema production pipeline.

The studio already has a free CC0 media path, but finance reels need real,
recent evidence more than they need another generic stock photo. IFXTrades
publishes a small public API (news wire, market board and economic calendar)
that the website itself uses. This module turns that feed into:

* a grounded prompt context for the storyboard model,
* scene-level market fields for the Remotion data cards,
* real news images that can replace unrelated CC0 photography.

Everything is best-effort. A missing API, timeout or malformed payload must
never fail a render; the caller gets ``available: False`` and continues with
the existing pipeline.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

API_BASE = os.environ.get(
    "CINEMA_IFX_API_BASE", "https://ifxtrades-api.onrender.com"
).rstrip("/")
CACHE_DIR = Path(os.environ.get("CINEMA_MARKET_CACHE_DIR", ".cache/cinema-media"))
CACHE_FILE = CACHE_DIR / "market_intelligence.json"
CACHE_TTL_SECONDS = int(os.environ.get("CINEMA_MARKET_CACHE_TTL", "900"))

SYMBOL_ALIASES: dict[str, tuple[str, ...]] = {
    "XAUUSD": ("xauusd", "gold", "xau", "bullion", "sona", "sone"),
    "XAGUSD": ("xagusd", "silver", "xag", "chandi"),
    "EURUSD": ("eurusd", "eur/usd", "euro dollar", "euro-dollar"),
    "GBPUSD": ("gbpusd", "gbp/usd", "cable", "pound dollar"),
    "USDJPY": ("usdjpy", "usd/jpy", "dollar yen", "yen"),
    "USDCHF": ("usdchf", "usd/chf", "franc"),
    "USDCAD": ("usdcad", "usd/cad", "canadian dollar"),
    "AUDUSD": ("audusd", "aud/usd", "aussie"),
    "NZDUSD": ("nzdusd", "nzd/usd", "kiwi"),
    "DXY": ("dxy", "dollar index", "dollar strength"),
    "BTCUSD": ("btcusd", "bitcoin", "btc"),
    "ETHUSD": ("ethusd", "ethereum", "eth"),
    "SOLUSD": ("solusd", "solana", "sol"),
    "SPX": ("spx", "s&p", "sp500", "s&p 500", "sp 500"),
    "NDX": ("ndx", "nasdaq", "nasdaq 100"),
    "WTI": ("wti", "crude", "oil", "brent"),
}

KNOWN_SYMBOLS = tuple(SYMBOL_ALIASES)

_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "has", "have", "how", "in", "is", "it", "its", "may",
    "not", "of", "on", "or", "our", "that", "the", "their", "then", "this",
    "to", "was", "we", "were", "what", "when", "which", "who", "why", "will",
    "with", "would", "you", "your", "make", "create", "video", "reel",
})


def _safe_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _normalise_symbol(value: Any) -> str:
    text = re.sub(r"[^A-Za-z0-9]", "", str(value or "")).upper()
    return text[:12]


def detect_symbols(text: str) -> list[str]:
    """Return market symbols mentioned in a prompt, most specific first."""
    haystack = f" {str(text or '').casefold()} "
    found: list[str] = []
    for symbol, aliases in SYMBOL_ALIASES.items():
        for alias in aliases:
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", haystack):
                found.append(symbol)
                break
    # A bare uppercase ticker such as "EURUSD" is already covered by aliases,
    # but support arbitrary 6-letter FX pairs the API may add later.
    for ticker in re.findall(r"\b[A-Z]{6}\b", str(text or "")):
        if ticker not in found:
            found.append(ticker)
    return list(dict.fromkeys(found))


def _prompt_tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]{3,}", str(text or "").casefold())
        if token not in _STOPWORDS
    }


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _read_cache() -> dict[str, Any] | None:
    try:
        payload = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    fetched_at = _safe_float(payload.get("fetchedAtEpoch"))
    if fetched_at is None or time.time() - fetched_at > CACHE_TTL_SECONDS:
        return None
    return payload


def _write_cache(payload: dict[str, Any]) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        temporary = CACHE_FILE.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload), encoding="utf-8")
        temporary.replace(CACHE_FILE)
    except OSError:
        pass


def _get_json(path: str, timeout: float) -> Any:
    response = requests.get(
        f"{API_BASE}{path}",
        headers={
            "Accept": "application/json",
            "User-Agent": "CinemaVideoStudio/1.0 (IFXTrades market intelligence)",
        },
        timeout=(3.0, timeout),
    )
    response.raise_for_status()
    return response.json()


def _fetch_raw(timeout: float) -> dict[str, Any]:
    news: list[dict[str, Any]] = []
    market: list[dict[str, Any]] = []
    calendar: list[dict[str, Any]] = []
    errors: list[str] = []
    for label, path, target in (
        ("news", "/api/news?limit=20", news),
        ("market", "/api/intelligence/market-board", market),
        ("calendar", "/api/intelligence/calendar", calendar),
    ):
        try:
            payload = _get_json(path, timeout)
        except (requests.RequestException, ValueError) as error:
            errors.append(f"{label}: {error}")
            continue
        if isinstance(payload, dict):
            payload = payload.get("news") or payload.get("data") or []
        if isinstance(payload, dict):
            payload = payload.get("events") or []
        if isinstance(payload, list):
            target.extend(item for item in payload if isinstance(item, dict))
    return {
        "fetchedAt": _now_iso(),
        "fetchedAtEpoch": time.time(),
        "news": news[:30],
        "market": market[:40],
        "calendar": calendar[:60],
        "errors": errors,
    }


def _normalise_news(item: dict[str, Any]) -> dict[str, Any]:
    symbols = item.get("relatedSymbols") or item.get("symbols") or []
    if isinstance(symbols, str):
        symbols = [symbols]
    return {
        "id": str(item.get("id") or item.get("headline") or "")[:80],
        "headline": re.sub(r"\s+", " ", str(item.get("headline") or "")).strip(),
        "summary": re.sub(
            r"\s+", " ", str(item.get("summary") or item.get("fullBody") or "")
        ).strip(),
        "category": str(item.get("category") or "").strip(),
        "impact": str(item.get("impact") or "").strip().upper(),
        "source": str(item.get("source") or "IFXTrades Market Desk").strip(),
        "imageUrl": str(item.get("imageUrl") or "").strip(),
        "imageAttribution": str(item.get("imageAttribution") or "").strip(),
        "timestamp": str(item.get("timestamp") or "").strip(),
        "symbols": [str(symbol).upper() for symbol in symbols if str(symbol).strip()],
        "bias": str(item.get("bias") or "").strip().upper(),
    }


def _normalise_quote(item: dict[str, Any]) -> dict[str, Any] | None:
    symbol = _normalise_symbol(item.get("symbol"))
    price = _safe_float(item.get("price"))
    if not symbol or price is None:
        return None
    return {
        "symbol": symbol,
        "price": price,
        "prevClose": _safe_float(item.get("prevClose")),
        "changePct": _safe_float(item.get("changePct")),
        "high24h": _safe_float(item.get("high24h")),
        "low24h": _safe_float(item.get("low24h")),
        "source": str(item.get("source") or "Yahoo Finance").strip(),
        "asOf": str(item.get("asOf") or "").strip(),
    }


def _selected_news(
    news: list[dict[str, Any]],
    prompt: str,
    primary_symbols: list[str],
    limit: int = 5,
) -> list[dict[str, Any]]:
    tokens = _prompt_tokens(prompt)
    primary = set(primary_symbols)
    scored: list[tuple[float, dict[str, Any]]] = []
    for item in news:
        headline = item["headline"]
        if not headline:
            continue
        haystack = f"{headline} {item['summary']}".casefold()
        score = 0.0
        if primary & set(item["symbols"]):
            score += 6.0
        score += 2.0 * len(tokens & _prompt_tokens(haystack))
        if "central bank" in haystack or "fed" in haystack or "ecb" in haystack:
            if any(word in prompt.casefold() for word in ("fed", "ecb", "central bank", "rate")):
                score += 2.0
        if item["impact"] == "HIGH":
            score += 1.0
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def _context_text(
    market: list[dict[str, Any]],
    news: list[dict[str, Any]],
    calendar: list[dict[str, Any]],
    as_of: str,
) -> str:
    lines = [
        f"REAL MARKET SNAPSHOT · IFXTrades Market Desk · as of {as_of}",
        "Use these exact values only. Never invent a price, percentage or event.",
    ]
    for quote in market[:6]:
        change = quote.get("changePct")
        change_text = f"{change:+.2f}%" if change is not None else "n/a"
        low = quote.get("low24h")
        high = quote.get("high24h")
        range_text = (
            f" | 24h range {low:g}–{high:g}"
            if low is not None and high is not None
            else ""
        )
        lines.append(
            f"- {quote['symbol']} {quote['price']:g} ({change_text}){range_text}"
        )
    if news:
        lines.append("NEWS WIRE:")
        for item in news[:4]:
            stamp = item["timestamp"][:16].replace("T", " ")
            symbols = ", ".join(item["symbols"][:3])
            suffix = f" [{symbols}]" if symbols else ""
            lines.append(f"- {item['headline']} ({item['source']}, {stamp}){suffix}")
    if calendar:
        lines.append("UPCOMING EVENTS:")
        for event in calendar[:4]:
            when = str(event.get("scheduled_at") or "")[:16].replace("T", " ")
            currency = str(event.get("currency") or "")
            title = str(event.get("title") or "")
            forecast = event.get("forecast")
            previous = event.get("previous")
            detail = " | ".join(
                part
                for part in (
                    f"forecast {forecast}" if forecast not in (None, "") else "",
                    f"previous {previous}" if previous not in (None, "") else "",
                )
                if part
            )
            if title:
                lines.append(
                    f"- {when} {currency} {title}" + (f" ({detail})" if detail else "")
                )
    return "\n".join(lines)


def build_snapshot(
    prompt: str,
    topic_kind: str = "",
    *,
    timeout: float = 6.0,
    force: bool = False,
    news_item: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fetch, rank and shape the live feed. Never raises on network failure.

    ``news_item`` is the headline the operator explicitly picked in Telegram.
    It is placed first in the ranked wire so the storyboard is built around the
    chosen story instead of a generic "latest" item.
    """
    mentioned = detect_symbols(prompt)
    if news_item:
        mentioned = list(dict.fromkeys([
            *mentioned,
            *(str(symbol).upper() for symbol in (news_item.get("symbols") or [])),
        ]))
    finance_topic = str(topic_kind).casefold() in {
        "market_update", "finance", "financial", "economy", "crypto", "trading",
    }
    if not finance_topic and not mentioned:
        return {"available": False, "reason": "not a finance production"}

    raw = None if force else _read_cache()
    if raw is None:
        raw = _fetch_raw(timeout)
        if raw.get("news") or raw.get("market") or raw.get("calendar"):
            _write_cache(raw)
    if not (raw.get("news") or raw.get("market") or raw.get("calendar")):
        return {
            "available": False,
            "reason": "; ".join(raw.get("errors") or ["market API unavailable"]),
        }

    news = [_normalise_news(item) for item in raw.get("news", [])]
    quotes = [
        quote
        for quote in (_normalise_quote(item) for item in raw.get("market", []))
        if quote
    ]
    quotes_by_symbol = {quote["symbol"]: quote for quote in quotes}

    if not mentioned:
        # Prefer symbols the news desk is actually writing about, then movers.
        mentioned = [
            symbol
            for item in news[:8]
            for symbol in item["symbols"]
            if symbol in quotes_by_symbol
        ]
        mentioned = list(dict.fromkeys(mentioned))[:4]
    if not mentioned:
        mentioned = [
            quote["symbol"]
            for quote in sorted(
                quotes,
                key=lambda quote: abs(quote.get("changePct") or 0.0),
                reverse=True,
            )[:4]
        ]

    selected_quotes = [quotes_by_symbol[symbol] for symbol in mentioned if symbol in quotes_by_symbol]
    # Keep a few extra quotes for the ticker and scene rotation.
    for quote in quotes:
        if quote not in selected_quotes and len(selected_quotes) < 8:
            selected_quotes.append(quote)

    selected_news = _selected_news(news, prompt, mentioned)
    if not selected_news:
        selected_news = news[:4]
    if news_item and str(news_item.get("headline") or "").strip():
        chosen = _normalise_news(news_item)
        selected_news = [
            chosen,
            *[
                item
                for item in selected_news
                if item["headline"].casefold() != chosen["headline"].casefold()
            ],
        ]
    calendar = [
        item
        for item in raw.get("calendar", [])
        if isinstance(item, dict) and item.get("title")
    ][:8]
    as_of = raw.get("fetchedAt") or _now_iso()
    return {
        "available": True,
        "asOf": as_of,
        "fetchedAtEpoch": raw.get("fetchedAtEpoch"),
        "source": "IFXTrades Market Desk",
        "primarySymbols": mentioned,
        "market": selected_quotes[:8],
        "news": selected_news,
        "calendar": calendar,
        "context": _context_text(selected_quotes[:6], selected_news, calendar, as_of),
        "errors": raw.get("errors", []),
    }


def _download_image(url: str, destination_stem: Path, timeout: float = 12.0) -> Path | None:
    try:
        response = requests.get(
            url,
            headers={
                "Accept": "image/avif,image/webp,image/jpeg,image/png",
                "User-Agent": "CinemaVideoStudio/1.0 (news image fetch)",
            },
            timeout=(4.0, timeout),
        )
        response.raise_for_status()
    except requests.RequestException:
        return None
    content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    suffix = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }.get(content_type)
    if suffix is None or len(response.content) < 5000 or len(response.content) > 12 * 1024 * 1024:
        return None
    destination = destination_stem.with_suffix(suffix)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(response.content)
    except OSError:
        return None
    return destination


def download_news_images(
    snapshot: dict[str, Any],
    public_dir: str | Path = "public",
    *,
    limit: int = 3,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Download the selected wire images and attach local paths to the snapshot."""
    if not snapshot.get("available"):
        return snapshot
    root = Path(public_dir)
    downloaded = 0
    for item in snapshot.get("news", []):
        if downloaded >= limit:
            break
        image_url = str(item.get("imageUrl") or "").strip()
        if not image_url:
            continue
        if image_url.startswith("/"):
            image_url = f"{API_BASE}{image_url}"
        parsed = urlparse(image_url)
        if parsed.scheme not in {"http", "https"}:
            continue
        stem = root / "media" / f"news_{downloaded}_{_normalise_symbol(item.get('id'))[:10]}"
        path = _download_image(image_url, stem, timeout)
        if path is None:
            continue
        item["localFile"] = str(path.relative_to(root)).replace(os.sep, "/")
        item["localPath"] = str(path)
        downloaded += 1
    snapshot["downloadedNewsImages"] = downloaded
    return snapshot


def _scene_text(scene: dict[str, Any]) -> str:
    return " ".join(
        str(scene.get(key) or "")
        for key in ("headline", "subline", "visualQuery", "kicker")
    ).casefold()


def _quote_for_scene(
    scene: dict[str, Any],
    quotes: list[dict[str, Any]],
    fallback_index: int,
) -> dict[str, Any] | None:
    if not quotes:
        return None
    text = _scene_text(scene)
    for quote in quotes:
        aliases = SYMBOL_ALIASES.get(quote["symbol"], ())
        if quote["symbol"].casefold() in text or any(alias in text for alias in aliases):
            return quote
    return quotes[fallback_index % len(quotes)]


def _price_format(symbol: str, price: float) -> str:
    if symbol.endswith("JPY"):
        return f"{price:,.3f}"
    if price >= 1000:
        return f"{price:,.2f}"
    if price >= 10:
        return f"{price:,.2f}"
    return f"{price:,.4f}"


def enrich_scenes(
    scenes: list[dict[str, Any]],
    snapshot: dict[str, Any],
    topic_kind: str = "",
) -> list[dict[str, Any]]:
    """Attach real quote fields to data-led scenes. Never invents values."""
    if not scenes or not snapshot.get("available"):
        return scenes
    quotes = [quote for quote in snapshot.get("market", []) if quote.get("price") is not None]
    if not quotes:
        return scenes
    data_treatments = {
        "data_stage", "market_chart", "glass_widgets", "dashboard_grid",
        "comparative_split", "feature_stack", "cinema_end_frame",
    }
    data_types = {"data_viz", "candlestick_chart", "three_d_bars", "split_compare"}
    movers = sorted(
        quotes,
        key=lambda item: abs(item.get("changePct") or 0.0),
        reverse=True,
    )
    data_index = 0
    for scene in scenes:
        treatment = str(scene.get("visualTreatment") or "")
        scene_type = str(scene.get("type") or "")
        if treatment not in data_treatments and scene_type not in data_types:
            continue
        quote = _quote_for_scene(scene, quotes, data_index)
        data_index += 1
        if quote is None:
            continue
        scene["marketSymbol"] = quote["symbol"]
        scene["marketPrice"] = quote["price"]
        scene["marketChangePct"] = quote.get("changePct")
        scene["marketPrevClose"] = quote.get("prevClose")
        scene["marketHigh"] = quote.get("high24h")
        scene["marketLow"] = quote.get("low24h")
        scene["marketAsOf"] = quote.get("asOf") or snapshot.get("asOf")
        scene["marketSource"] = quote.get("source") or "IFXTrades Market Desk"
        scene["dataSource"] = f"{scene['marketSource']} · {scene['marketAsOf']}"
        # The model is allowed to suggest a value, but when a live quote is
        # available it becomes the only displayed number. This prevents a
        # confident-looking AI statistic from replacing the real market print.
        scene["statValue"] = _price_format(quote["symbol"], quote["price"])
        # Build a small, honest moves board from the same snapshot. Bars are
        # absolute 24h percentage moves, not invented illustrative heights.
        if scene_type in data_types or treatment in {
            "data_stage", "market_chart", "dashboard_grid", "feature_stack",
        }:
            scene["barValues"] = [
                {
                    "label": item["symbol"],
                    "value": round(abs(item.get("changePct") or 0.0), 2),
                }
                for item in movers[:5]
                if item.get("symbol")
            ]
        if treatment == "comparative_split" or scene_type == "split_compare":
            left = movers[0] if movers else quote
            right = next(
                (
                    item for item in movers[1:]
                    if (item.get("changePct") or 0.0) * (left.get("changePct") or 0.0) < 0
                ),
                movers[1] if len(movers) > 1 else left,
            )
            scene["leftLabel"] = left["symbol"]
            scene["leftValue"] = _price_format(left["symbol"], left["price"])
            scene["leftChange"] = left.get("changePct")
            scene["rightLabel"] = right["symbol"]
            scene["rightValue"] = _price_format(right["symbol"], right["price"])
            scene["rightChange"] = right.get("changePct")
    return scenes


def media_assignments(
    scenes: list[dict[str, Any]],
    snapshot: dict[str, Any],
) -> dict[int, dict[str, str]]:
    """Match downloaded wire images to scenes without forcing a wrong photo."""
    if not scenes or not snapshot.get("available"):
        return {}
    available = [
        item for item in snapshot.get("news", []) if item.get("localFile")
    ]
    if not available:
        return {}
    assignments: dict[int, dict[str, str]] = {}
    used: set[int] = set()
    scores: dict[int, float] = {}
    skip_treatments = {
        "kinetic_typography", "minimal_kinetic", "comparative_split",
        "process_blueprint", "vertical_timeline", "data_stage",
        "glass_widgets", "dashboard_grid", "feature_stack", "demo_cta",
        "cinema_end_frame",
    }
    for index, scene in enumerate(scenes):
        treatment = str(scene.get("visualTreatment") or "")
        if treatment in skip_treatments:
            continue
        scene_tokens = _prompt_tokens(_scene_text(scene))
        if not scene_tokens:
            continue
        best_index = -1
        best_score = 0.0
        for news_index, item in enumerate(available):
            if news_index in used:
                continue
            haystack = f"{item.get('headline', '')} {item.get('summary', '')}".casefold()
            score = float(len(scene_tokens & _prompt_tokens(haystack)))
            if set(item.get("symbols") or []) & set(snapshot.get("primarySymbols") or []):
                score += 2.0
            if score > best_score:
                best_score = score
                best_index = news_index
        # The opening hook may take the strongest relevant wire image even when
        # the headline overlap is thin, because a current news photo is more
        # credible than an unrelated CC0 photograph.
        if best_index < 0 and index == 0 and 0 not in used:
            best_index = 0
            best_score = 1.0
        if best_index < 0 or best_score <= 0:
            continue
        item = available[best_index]
        used.add(best_index)
        scores[index] = best_score
        scene["newsHeadline"] = item.get("headline", "")
        scene["newsSource"] = item.get("source", "IFXTrades Market Desk")
        scene["newsTimestamp"] = item.get("timestamp", "")
        assignments[index] = {
            "file": str(item["localFile"]),
            "credit": (
                f"{item.get('headline', 'Market wire')} · "
                f"{item.get('source', 'IFXTrades Market Desk')} · news wire"
            ),
        }

    # One scene is promoted to an editorial news plate: the wire photograph is
    # shown as a framed plate beside the type instead of being stretched to a
    # 9:16 full bleed from a 720px source. Only the strongest non-opening match
    # is promoted so the treatment stays special.
    photo_friendly = {
        "photo_essay", "editorial_split", "documentary_lower_third",
        "immersive_photo", "editorial_cover", "cinematic_side_caption",
    }
    candidates = [
        (score, index)
        for index, score in scores.items()
        if 0 < index < len(scenes) - 1
        and str(scenes[index].get("visualTreatment") or "") in photo_friendly
    ]
    if candidates:
        _, plate_index = max(candidates)
        scenes[plate_index]["visualTreatment"] = "news_plate"
        scenes[plate_index]["mediaMode"] = "image"
    return assignments


# ---------------------------------------------------------------------------
# Grounded fallback storyboard
# ---------------------------------------------------------------------------

def _digest_int(seed: str, salt: str) -> int:
    digest = hashlib.md5(f"{seed}:{salt}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _shorten(text: str, max_words: int = 8) -> str:
    words = re.sub(r"\s+", " ", str(text or "")).strip().split()
    return " ".join(words[:max_words]).rstrip(".,;:")


def _first_sentences(text: str, count: int = 2, limit: int = 300) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    clean = re.sub(r"\s*The post .*? appeared first on .*?\.?$", "", clean).strip()
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    return " ".join(sentences[:count])[:limit].strip()


def _future_event(calendar: list[dict[str, Any]]) -> dict[str, Any] | None:
    now = datetime.now(timezone.utc)
    for event in calendar:
        raw = str(event.get("scheduled_at") or "")
        try:
            when = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            continue
        if when >= now:
            return event
    return calendar[0] if calendar else None


def build_news_storyboard(
    prompt: str,
    snapshot: dict[str, Any],
    *,
    brand: str = "",
    color: str = "#D4AF37",
    mode: str = "shorts",
    is_hinglish: bool = False,
    seed: str = "",
) -> dict[str, Any]:
    """Author a grounded news/update storyboard from the live IFX snapshot.

    This is the honest fallback when every language model is unavailable. It
    never invents a price, level or quote: every number comes from the snapshot
    and every claim is attributed to the wire. The structure rotates so two
    consecutive news reels do not open and cut in the same order.
    """
    if not snapshot.get("available"):
        return {}
    news = [item for item in snapshot.get("news", []) if item.get("headline")]
    quotes = [quote for quote in snapshot.get("market", []) if quote.get("price") is not None]
    if not news and not quotes:
        return {}

    seed = seed or prompt or "ifx-news"
    variant = _digest_int(seed, "news-structure") % 3
    top = news[0] if news else {
        "headline": _shorten(prompt, 9) or "IFX Trades market update",
        "summary": "",
        "source": "IFXTrades Market Desk",
        "timestamp": snapshot.get("asOf", ""),
        "symbols": snapshot.get("primarySymbols", []),
    }
    summary = _first_sentences(top.get("summary", ""), 2, 280)
    primary = quotes[0] if quotes else None
    movers = sorted(
        quotes,
        key=lambda item: abs(item.get("changePct") or 0.0),
        reverse=True,
    )
    event = _future_event([item for item in snapshot.get("calendar", []) if isinstance(item, dict)])
    source = top.get("source") or "IFXTrades Market Desk"
    headline = str(top.get("headline") or "").strip()
    short_headline = _shorten(headline, 7) or "Market wire update"

    if primary:
        price_text = _price_format(primary["symbol"], primary["price"])
        change = primary.get("changePct")
        change_text = f"{change:+.2f}%" if change is not None else ""
        move_line_hi = (
            f"Market board par {primary['symbol']} {price_text} par hai"
            + (f", {change_text} ke saath" if change_text else "")
            + "."
        )
        move_line_en = (
            f"On the market board, {primary['symbol']} is at {price_text}"
            + (f", {change_text}" if change_text else "")
            + "."
        )
    else:
        move_line_hi = ""
        move_line_en = ""

    event_line_hi = ""
    event_line_en = ""
    if event and event.get("title"):
        when = str(event.get("scheduled_at") or "")[:10]
        event_line_hi = f"Agla important event: {event.get('currency', '')} {event.get('title')} {when}.".strip()
        event_line_en = f"The next scheduled event is {event.get('currency', '')} {event.get('title')} on {when}.".strip()

    disclaimer_hi = (
        "Yeh live market information hai, trade signal ya forecast nahi. "
        "Har value source aur timestamp ke saath verify karein."
    )
    disclaimer_en = (
        "This is live market information, not a trade signal or forecast. "
        "Verify every value against its source and timestamp."
    )

    if is_hinglish:
        narration = " ".join(
            part for part in (
                f"IFX Trades ki live news wire se: {headline}.",
                summary,
                move_line_hi,
                event_line_hi,
                disclaimer_hi,
            ) if part
        )
    else:
        narration = " ".join(
            part for part in (
                f"From the IFX Trades live news wire: {headline}.",
                summary,
                move_line_en,
                event_line_en,
                disclaimer_en,
            ) if part
        )
    if len(narration.split()) < 45:
        filler = (
            "Wire headline, market board aur economic calendar — teeno ek saath padhne se "
            "context clear hota hai."
            if is_hinglish
            else "Read the wire headline, the market board and the economic calendar together before forming a view."
        )
        narration = f"{narration} {filler}".strip()

    hook = (
        f"{short_headline}."
        if is_hinglish or len(short_headline.split()) <= 9
        else f"{short_headline}."
    )

    kicker_variants = ("MARKET WIRE", "JUST IN", "IFX UPDATE")
    kicker = kicker_variants[variant]
    motions = ("dolly_push", "pan_right", "tilt_up", "drift_diagonal", "pan_left", "zoom_in")

    def scene(
        index: int,
        scene_type: str,
        scene_kicker: str,
        scene_headline: str,
        subline: str,
        query: str,
        *,
        media_mode: str = "image",
        bars: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": scene_type,
            "weight": 1.0,
            "kicker": scene_kicker[:40],
            "headline": scene_headline[:90],
            "subline": subline[:180],
            "visualQuery": " ".join(query.split()[:7]),
            "cameraMotion": motions[(variant + index) % len(motions)],
            "sfxCue": ("boom", "whoosh", "pulse", "whoosh", "pulse", "boom")[index % 6],
            "mediaMode": media_mode,
        }
        if bars:
            payload["barValues"] = bars
        return payload

    bars = [
        {"label": item["symbol"], "value": round(abs(item.get("changePct") or 0.0), 2)}
        for item in movers[:5]
        if item.get("symbol")
    ]
    news_queries = (
        "financial newsroom wire desk breaking story",
        "trader reading live market news terminal",
        "global market data screens editorial room",
        "currency chart analyst reviewing evidence",
    )
    data_query = "market data board with real currency values"
    calendar_query = "economic calendar event countdown newsroom screen"
    outro_query = "premium financial intelligence end card studio"

    if variant == 1:
        ordered = [
            scene(0, "data_viz", "LIVE BOARD", short_headline, (primary and f"{primary['symbol']} {_price_format(primary['symbol'], primary['price'])}") or source, data_query, media_mode="graphic", bars=bars),
            scene(1, "cinema_hero", kicker, short_headline, summary, news_queries[variant]),
            scene(2, "editorial_montage", "WIRE DETAIL", _shorten(summary, 7) or short_headline, source, news_queries[variant + 1]),
            scene(3, "candlestick_chart", "MARKET MOVE", (primary and f"{primary['symbol']} {primary['price']:g}") or "Market board", (primary and f"{primary.get('changePct', 0):+.2f}% · {primary.get('source', 'Yahoo Finance')}") or source, data_query, media_mode="graphic", bars=bars),
            scene(4, "step_list", "WHAT MATTERS NEXT", (event and _shorten(event.get("title", ""), 6)) or "Check the calendar", (event and f"{event.get('currency', '')} · {str(event.get('scheduled_at', ''))[:10]}") or "Economic calendar", calendar_query, media_mode="graphic"),
            scene(5, "cinema_outro", "IFXTRADES", "Track the evidence, not the noise", "Market information, not a trade signal", outro_query, media_mode="graphic"),
        ]
    elif variant == 2:
        ordered = [
            scene(0, "cinema_hero", kicker, short_headline, summary, news_queries[variant]),
            scene(1, "editorial_montage", "WIRE DETAIL", _shorten(summary, 7) or short_headline, source, news_queries[variant + 1]),
            scene(2, "data_viz", "LIVE BOARD", (primary and f"{primary['symbol']} {primary['price']:g}") or "Market board", (primary and f"{primary.get('changePct', 0):+.2f}% today") or source, data_query, media_mode="graphic", bars=bars),
            scene(3, "split_compare", "TWO SIDES", "Price vs the story", "Separate the quote from the headline", news_queries[variant + 2]),
            scene(4, "process_diagram", "CHECK THE RELEASE", (event and _shorten(event.get("title", ""), 6)) or "Economic calendar", (event and f"{event.get('currency', '')} · {str(event.get('scheduled_at', ''))[:10]}") or "Upcoming events", calendar_query, media_mode="graphic"),
            scene(5, "cinema_outro", "IFXTRADES", "Verify first, then decide", "No invented prices. No trade calls.", outro_query, media_mode="graphic"),
        ]
    else:
        ordered = [
            scene(0, "cinema_hero", kicker, short_headline, summary, news_queries[variant]),
            scene(1, "data_viz", "MARKET BOARD", (primary and f"{primary['symbol']} {primary['price']:g}") or "Live market board", (primary and f"{primary.get('changePct', 0):+.2f}% · {primary.get('source', 'Yahoo Finance')}") or source, data_query, media_mode="graphic", bars=bars),
            scene(2, "editorial_montage", "WIRE DETAIL", _shorten(summary, 7) or short_headline, source, news_queries[variant + 1]),
            scene(3, "step_list", "WHAT MATTERS NEXT", (event and _shorten(event.get("title", ""), 6)) or "Check the calendar", (event and f"{event.get('currency', '')} · {str(event.get('scheduled_at', ''))[:10]}") or "Upcoming events", calendar_query, media_mode="graphic"),
            scene(4, "process_diagram", "SOURCE DISCIPLINE", "Quote, time, then context", "A headline is not a confirmed cause", news_queries[variant + 2]),
            scene(5, "cinema_outro", "IFXTRADES", "Evidence over noise", "Market information, not advice", outro_query, media_mode="graphic"),
        ]

    return {
        "title": f"{_shorten(headline, 8) or 'Market Update'} | IFXTrades",
        "brandTag": brand,
        "themeColor": color,
        "mode": mode,
        "narration": narration,
        "hook": hook,
        "hookType": "stake",
        "scenes": ordered,
        "degradedMode": True,
        "storyboardProvider": "ifx-news-fallback",
        "newsItem": top,
    }
