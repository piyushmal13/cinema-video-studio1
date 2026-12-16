"""Import a profile's own content: pasted text, JSON, CSV export, or the demo fixture.

ProfileForge never scrapes LinkedIn or logs in on your behalf. Good inputs are:
- a LinkedIn data export (for example Shares.csv from "Get a copy of your data"),
- posts you paste yourself,
- a JSON file in the documented shape,
- the bundled fictional demo profile.
"""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Any

from .config import FIXTURES_DIR

MAX_ITEMS = 200
MAX_TEXT = 5000
MAX_META = 2000
SEPARATOR = re.compile(r"(?m)^\s*---\s*$")
TEXT_KEYS = ("text", "commentary", "sharecommentary", "content", "post", "description", "body", "message")
DATE_KEYS = ("published_at", "date", "created_at", "datetime", "time", "shareddate", "created")
URL_KEYS = ("url", "link", "permalink", "sharedurl")
REACTION_KEYS = ("reactions", "likes", "reactioncount", "numlikes", "likescount")
COMMENT_KEYS = ("comments", "commentcount", "numcomments", "commentscount")
META_KEYS = ("name", "full_name", "fullname", "headline", "occupation", "about", "summary", "profile_url", "url")
META_LIMITS = {"name": 120, "headline": 200, "about": 2000, "profile_url": 500, "url": 500}


def clean_text(value: Any, limit: int = MAX_TEXT) -> str:
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text[:limit]


def to_int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        return max(0, int(value))
    digits = re.sub(r"[^0-9]", "", str(value or ""))
    return int(digits) if digits else 0


def normalize_item(raw: Any, source: str = "manual") -> dict | None:
    if isinstance(raw, str):
        text = clean_text(raw)
        if not text:
            return None
        return {
            "kind": "post", "text": text, "published_at": "", "url": "",
            "reactions": 0, "comments": 0, "source": source,
        }
    if not isinstance(raw, dict):
        return None
    lower = {str(k).strip().lower(): v for k, v in raw.items()}
    text = next(
        (clean_text(lower[k]) for k in TEXT_KEYS if isinstance(lower.get(k), str) and lower[k].strip()),
        "",
    )
    if not text:
        return None
    published_at = next((str(lower[k]).strip() for k in DATE_KEYS if lower.get(k)), "")[:40]
    url = next((str(lower[k]).strip() for k in URL_KEYS if lower.get(k)), "")[:500]
    reactions = next((to_int(lower[k]) for k in REACTION_KEYS if k in lower), 0)
    comments = next((to_int(lower[k]) for k in COMMENT_KEYS if k in lower), 0)
    kind = str(lower.get("kind") or lower.get("type") or "post").strip()[:24] or "post"
    return {
        "kind": kind.lower(), "text": text, "published_at": published_at, "url": url,
        "reactions": reactions, "comments": comments, "source": source,
    }


def _meta_from_dict(data: dict) -> dict[str, str]:
    meta: dict[str, str] = {}
    lower = {str(k).strip().lower(): v for k, v in data.items()}
    for key in META_KEYS:
        value = lower.get(key)
        if isinstance(value, str) and value.strip():
            target = "profile_url" if key == "url" and "profile_url" not in meta else key
            if target in ("full_name", "fullname"):
                target = "name"
            if target in ("occupation",):
                target = "headline"
            if target in ("summary",):
                target = "about"
            limit = META_LIMITS.get(target, 300)
            meta.setdefault(target, clean_text(value, limit))
    return meta


def _parse_json(text: str, source: str) -> tuple[dict[str, str], list[dict]]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON import: {exc.msg}") from exc
    if isinstance(data, list):
        return {}, [item for item in (normalize_item(raw, source) for raw in data) if item]
    if isinstance(data, dict):
        meta = _meta_from_dict(data)
        raw_items = None
        lower = {str(k).lower(): v for k, v in data.items()}
        for key in ("content", "posts", "items", "shares", "activities", "entries"):
            if isinstance(lower.get(key), list):
                raw_items = lower[key]
                break
        if raw_items is None and any(isinstance(lower.get(k), str) for k in TEXT_KEYS):
            raw_items = [data]
        items = [item for item in (normalize_item(raw, source) for raw in (raw_items or [])) if item]
        return meta, items
    raise ValueError("JSON import must be a list of posts or an object with a content/posts list.")


def _parse_csv(text: str, source: str) -> list[dict]:
    sample = text[:2000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    items: list[dict] = []
    for row in reader:
        item = normalize_item(row, source)
        if item:
            items.append(item)
    return items


def parse_import(content_text: str | None = None, content: Any = None, content_format: str = "auto") -> dict[str, Any]:
    """Return {"meta": {...}, "items": [...]} from text, list, or dict input."""
    meta: dict[str, str] = {}
    items: list[dict] = []
    fmt = (content_format or "auto").strip().lower()

    if content is not None:
        if isinstance(content, dict):
            meta = _meta_from_dict(content)
            content = content.get("content") or content.get("posts") or content.get("items") or []
        if isinstance(content, list):
            items = [item for item in (normalize_item(raw, "import") for raw in content) if item]
    elif content_text is not None and str(content_text).strip():
        text = str(content_text).lstrip("\ufeff").strip()
        if fmt == "auto":
            first_line = text.splitlines()[0].strip()
            if text.startswith("{") or text.startswith("["):
                fmt = "json"
            elif "," in first_line and any(
                key in first_line.lower() for key in ("sharecommentary", "commentary", "post", "text", "content", "url")
            ) and "\n" in text:
                fmt = "csv"
            else:
                fmt = "text"
        if fmt == "json":
            meta, items = _parse_json(text, "json")
        elif fmt == "csv":
            items = _parse_csv(text, "csv")
        elif fmt in ("text", "plain", "txt"):
            chunks = SEPARATOR.split(text)
            if len(chunks) == 1:
                chunks = [text]
            items = [
                item for item in (
                    normalize_item({"text": chunk}, "paste") for chunk in chunks if chunk.strip()
                ) if item
            ]
        else:
            raise ValueError(f"Unsupported content format: {fmt}")
    if not items:
        raise ValueError("No usable posts found. Paste at least one post, or upload a CSV/JSON/text export.")
    if len(items) > MAX_ITEMS:
        items = items[:MAX_ITEMS]
    return {"meta": meta, "items": items}


def load_demo_payload() -> dict[str, Any]:
    path = FIXTURES_DIR / "demo_profile.json"
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Demo fixture is not a JSON object.")
    return data
