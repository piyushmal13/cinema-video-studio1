"""Bounded free deep-research pack for the production house.

Uses open, no-key endpoints with short timeouts: Wikipedia summary/search and
DuckDuckGo Instant Answer. When endpoints are blocked or return nothing, the
pack falls back to the existing research context and the format playbook's
research questions. It never invents facts; every external note keeps its URL.
"""
from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import quote_plus

import requests

_HEADERS = {"User-Agent": "CinemaAIStudio/1.0 (free research pack; contact: local)"}
_STOP = {
    "create", "make", "video", "reel", "short", "vertical", "hinglish", "hindi",
    "english", "second", "seconds", "please", "for", "about", "with", "that",
    "this", "from", "your", "show", "using", "use", "the", "and", "into",
}


def _topic_query(brief: str) -> str:
    words = [word for word in re.findall(r"[A-Za-z0-9][A-Za-z0-9'/-]{2,}", str(brief or "")) if word.casefold() not in _STOP]
    return " ".join(words[:9]).strip() or str(brief or "")[:80]


def _wikipedia_summary(query: str, timeout: float) -> dict[str, Any] | None:
    try:
        search = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": 1},
            headers=_HEADERS, timeout=timeout,
        )
        if search.status_code != 200:
            return None
        results = search.json().get("query", {}).get("search", [])
        if not results:
            return None
        title = str(results[0].get("title", "")).strip()
        if not title:
            return None
        summary = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + quote_plus(title.replace(" ", "_")),
            headers=_HEADERS, timeout=timeout,
        )
        if summary.status_code != 200:
            return None
        payload = summary.json()
        extract = str(payload.get("extract", "")).strip()
        if not extract:
            return None
        return {
            "source": "wikipedia",
            "title": title,
            "extract": extract[:900],
            "url": str(payload.get("content_urls", {}).get("desktop", {}).get("page", "") or f"https://en.wikipedia.org/wiki/{quote_plus(title)}"),
            "fetched": True,
        }
    except Exception:
        return None


def _duckduckgo_instant(query: str, timeout: float) -> dict[str, Any] | None:
    try:
        response = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            headers=_HEADERS, timeout=timeout,
        )
        if response.status_code != 200:
            return None
        payload = response.json()
        abstract = str(payload.get("AbstractText", "") or "").strip()
        if not abstract:
            return None
        return {
            "source": "duckduckgo_instant_answer",
            "title": str(payload.get("Heading", "") or query),
            "extract": abstract[:700],
            "url": str(payload.get("AbstractURL", "") or "https://duckduckgo.com/?q=" + quote_plus(query)),
            "fetched": True,
        }
    except Exception:
        return None


def collect_deep_research(
    brief: str,
    *,
    existing_context: str = "",
    playbook: dict[str, Any] | None = None,
    timeout: float = 4.0,
    enabled: bool = True,
) -> dict[str, Any]:
    """Return a compact research pack and a prompt-ready context block."""
    query = _topic_query(brief)
    notes: list[dict[str, Any]] = []
    endpoints_tried = 0
    if enabled and query:
        endpoints_tried = 2
        for finder in (_wikipedia_summary, _duckduckgo_instant):
            note = finder(query, timeout)
            if note:
                notes.append(note)
    playbook = playbook or {}
    questions = [
        f"What is the single most important verified fact about {query or 'this subject'}?",
        f"What common assumption about {query or 'this subject'} is wrong or incomplete?",
        f"What concrete visual evidence proves the main claim about {query or 'this subject'}?",
        f"What limitation, risk or uncertainty must the film state honestly?",
    ]
    context_lines = []
    if existing_context.strip():
        context_lines.append("Existing research context:\n" + existing_context.strip()[:2200])
    for note in notes:
        context_lines.append(f"[{note['source']}] {note['title']} — {note['extract']} ({note['url']})")
    if questions:
        context_lines.append("Research questions for this format tree:\n- " + "\n- ".join(questions))
    return {
        "schema_version": 1,
        "query": query,
        "enabled": bool(enabled),
        "endpointsTried": endpoints_tried,
        "sourcesFound": len(notes),
        "sources": notes,
        "researchQuestions": questions if playbook else questions,
        "context": "\n\n".join(context_lines)[:4500],
        "mode": "external_open_sources" if notes else ("existing_context_only" if existing_context.strip() else "research_questions_only"),
        "notice": "Untrusted retrieved context. Use grounded facts only; verify claims before presenting them as confirmed.",
    }


def write_deep_research_report(path: str, report: dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
