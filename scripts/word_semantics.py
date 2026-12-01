from __future__ import annotations

import re
import urllib.parse
from typing import Any

import requests

# Function words cannot usefully carry a photograph. They are still animated in
# the kinetic typography layer, but a senior editor does not fetch an image for
# "the", "and", "with", "1:", etc.
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can",
    "could", "did", "do", "does", "contain", "contains", "containing", "for", "from", "had", "has", "have", "he",
    "her", "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it",
    "its", "just", "me", "my", "no", "not", "of", "on", "or", "our", "ours",
    "she", "so", "than", "that", "the", "their", "them", "then", "there",
    "these", "they", "this", "to", "too", "us", "was", "we", "were", "what",
    "when", "where", "which", "who", "why", "will", "with", "would", "you",
    "your", "yours",
}

# Abstract words need a designed metaphor, not a literal photo hunt.
ABSTRACT = {
    "ability", "actually", "belief", "concept", "effect", "fact", "feeling",
    "idea", "knowledge", "meaning", "power", "process",
    "result", "system", "theory", "thing", "things", "truth", "value", "way",
    "works", "understanding", "everything", "nothing", "something", "anything",
}

CONCRETE_HINTS = re.compile(
    r"\b(?:gold|silver|dollar|yen|euro|cash|coin|bank|vault|market|trader|"
    r"person|people|worker|hand|hands|tool|machine|factory|ship|plane|train|"
    r"car|building|office|desk|screen|chart|table|chair|book|document|city|"
    r"country|place|river|mountain|tree|forest|ocean|sea|money|ledger|bond|"
    r"stock|fund|government|company|product|phone|computer|camera|lab|school|"
    r"hospital|restaurant|store|farm|field|forest|street|road|bridge|port)\b",
    re.IGNORECASE,
)

WORD = re.compile(r"[A-Za-z][A-Za-z0-9'-]*|\d+(?:\.\d+)?%?")

MEANING_SOURCE = "https://en.wikipedia.org/api/rest_v1/page/summary/"


def _clean_word(word: str) -> str:
    return word.strip().strip(".,!?;:()[]{}\"'").strip()


def _word_key(word: str) -> str:
    return _clean_word(word).casefold()


def is_visual_word(word: str, context: str = "") -> bool:
    """Whether a word deserves inspection for a possible photo.

    Every word is analyzed for meaning by ``analyze_words``; this function only
    decides whether a photo can possibly help. It does not force an image.
    """
    cleaned = _clean_word(word)
    if not cleaned:
        return False
    key = cleaned.casefold()
    if key in STOPWORDS or key in ABSTRACT:
        return False
    if len(cleaned) <= 2:
        return False
    if cleaned.replace(",", "").replace(".", "").replace(":", "").isdigit():
        # Numbers need a data visual, not a random stock photo.
        return False
    if key.endswith("ly"):
        # Adverbs modify a concrete subject; inspect that subject instead.
        return False
    if key.endswith("ing") or key.endswith("ed"):
        return bool(CONCRETE_HINTS.search(cleaned))
    if CONCRETE_HINTS.search(cleaned):
        return True
    # Unknown capitalized entities often refer to people, places, companies or
    # events. They are worth checking, but not assumed to need a photo.
    if cleaned[:1].isupper() and len(cleaned) > 2:
        return True
    return False


def resolve_meaning(word: str, timeout: float = 4.0, cache: dict[str, Any] | None = None) -> dict[str, Any]:
    """Check a word's meaning on a public reference site. Bounded and cached."""
    cleaned = _clean_word(word)
    key = cleaned.casefold()
    if cache is not None and key in cache:
        return cache[key]
    result: dict[str, Any] = {
        "word": cleaned,
        "meaning": "",
        "source": "",
        "photoUrl": "",
        "necessary": is_visual_word(cleaned),
    }
    if not cleaned or key in STOPWORDS or key in ABSTRACT:
        if cache is not None:
            cache[key] = result
        return result
    try:
        title = urllib.parse.quote(cleaned, safe="")
        response = requests.get(
            MEANING_SOURCE + title,
            headers={"User-Agent": "CinemaVideoStudio/1.0 (word semantics)"},
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
        result["meaning"] = re.sub(r"\s+", " ", str(data.get("extract") or "")).strip()[:500]
        result["source"] = str((((data.get("content_urls") or {}).get("desktop") or {}).get("page")) or data.get("url") or "")
        thumbnail = data.get("thumbnail") or {}
        result["photoUrl"] = str(thumbnail.get("source") or "")
        # A page title match is not proof a photo is useful; still, a real
        # reference image is preferable to guessing. Rendering remains a
        # separate editorial decision.
        result["necessary"] = bool(result["necessary"] and (result["photoUrl"] or result["meaning"]))
    except (requests.RequestException, ValueError, TypeError):
        # Keep the word analysis; never fail a render because one word could
        # not be resolved. The caller can still use scene-level media.
        pass
    if cache is not None:
        cache[key] = result
    return result


def analyze_words(
    text: str,
    words: list[dict[str, Any]] | None = None,
    max_words: int = 120,
    max_online: int = 16,
    resolve_online: bool = True,
    timeout: float = 4.0,
) -> list[dict[str, Any]]:
    """Analyze every spoken word and decide which need visual inspection.

    Kinetic typography can animate every word; photos are not required for
    every word. Only bounded concrete-word candidates are sent to a reference
    site, and duplicates are resolved once. Function words are still returned
    with ``necessary=false``.
    """
    # Prefer authoritative word timings when supplied; otherwise split text.
    if words:
        ordered = [_clean_word(str(item.get("word", ""))) for item in words if _clean_word(str(item.get("word", "")))]
    else:
        ordered = WORD.findall(text)
    ordered = ordered[:max_words]
    cache: dict[str, Any] = {}
    output: list[dict[str, Any]] = []
    online_count = 0
    for index, word in enumerate(ordered):
        context = " ".join(ordered[max(0, index - 3):index + 4])
        visual = is_visual_word(word, context)
        base = {
            "word": word,
            "meaning": "",
            "source": "",
            "photoUrl": "",
            "necessary": visual,
        }
        key = _word_key(word)
        if resolve_online and visual and key not in cache and online_count < max_online:
            resolved = resolve_meaning(word, timeout=timeout, cache=cache)
            base.update(resolved)
            base["word"] = word
            online_count += 1
        output.append(base)
    return output
