"""Deterministic, dependency-free relevance scoring for stock-media search results.

The scorer is deliberately conservative for financial footage: a result must
match the requested subject, not merely contain generic words like business,
data, technology or success. It is a ranking/filtering aid, not a claim of
semantic understanding.
"""
from __future__ import annotations

import re
from typing import Any

STOPWORDS = {
    "a", "an", "and", "at", "by", "for", "from", "in", "into", "of", "on",
    "or", "the", "to", "with", "shot", "video", "footage", "cinematic",
    "documentary", "high", "quality", "real", "stock", "visual",
}
FINANCE_TERMS = {
    "bank", "banking", "banknote", "bond", "broker", "bullion", "cash",
    "coin", "currency", "debt", "dollar", "euro", "exchange", "finance",
    "forex", "fund", "gold", "inflation", "investment", "investor", "market",
    "money", "pound", "price", "stock", "trader", "trading", "treasury",
    "usd", "xauusd", "yen", "yield",
}
GENERIC_TERMS = {
    "business", "corporate", "data", "digital", "economy", "future",
    "growth", "industry", "innovation", "office", "success", "technology",
}


def _tokens(value: Any) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9]+", str(value or "").casefold())
        if len(token) > 1 and token not in STOPWORDS
    }


def score_media_candidate(query: str, title: str = "", description: str = "",
                          tags: Any = None, *, topic_kind: str = "") -> dict[str, Any]:
    """Score candidate metadata from 0..1 and explain exact token evidence."""
    query_tokens = _tokens(query)
    candidate_text = " ".join([
        str(title or ""), str(description or ""),
        " ".join(str(tag) for tag in (tags or []) if tag is not None)
        if isinstance(tags, (list, tuple, set)) else str(tags or ""),
    ])
    candidate_tokens = _tokens(candidate_text)
    meaningful = query_tokens - GENERIC_TERMS
    if not meaningful:
        meaningful = query_tokens
    matched = sorted(meaningful & candidate_tokens)
    coverage = len(matched) / max(1, len(meaningful))
    precision = len(matched) / max(1, len(candidate_tokens))
    finance_query = (
        str(topic_kind or "").casefold() in {"finance", "financial", "market_update"}
        or bool(query_tokens & FINANCE_TERMS)
    )
    finance_evidence = sorted(candidate_tokens & FINANCE_TERMS)
    finance_mismatch = finance_query and not finance_evidence
    # Coverage dominates: titles/tags may contain many harmless descriptive words.
    score = min(1.0, 0.82 * coverage + 0.18 * min(1.0, precision * 5))
    if finance_mismatch:
        score = min(score, 0.19)
    return {
        "score": round(score, 4),
        "matched_terms": matched,
        "query_terms": sorted(meaningful),
        "finance_evidence": finance_evidence,
        "finance_mismatch": finance_mismatch,
        "accepted": bool(matched) and not finance_mismatch and score >= 0.18,
    }
