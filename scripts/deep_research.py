"""Bounded free deep-research pack for the production house.

The research desk is a small multi-agent workflow:

1. A research methodologist turns the brief and format playbook into a query
   plan and evidence questions.
2. Open, key-free sources are searched with short timeouts: Wikipedia,
   DuckDuckGo Instant Answer, OpenAlex and Crossref.
3. A synthesizer converts the retrieved notes into a grounded insight brief
   with key findings, mechanism, risk notes, visual motifs and hook angles.

Retrieved text is always treated as untrusted context. The pack never invents
facts; every external note keeps its URL, and the synthesis says plainly when
the evidence is thin. When endpoints are blocked or return nothing, it falls
back to the supplied context and the research questions.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any
from urllib.parse import quote_plus

import requests

_HEADERS = {"User-Agent": "CinemaAIStudio/2.0 (free research pack; contact: local)"}
_STOP = {
    "create", "make", "produce", "generate", "reel", "short", "vertical",
    "landscape", "hinglish", "hindi", "english", "second", "seconds", "minute",
    "minutes", "please", "for", "about", "with", "that", "this", "from", "your",
    "show", "using", "use", "the", "and", "into", "over", "through", "original",
    "illustrative", "promo", "promotion", "advertisement", "campaign", "brief",
    "script", "word", "words", "style", "scene", "scenes", "story", "videoover",
    "voiceover", "narration", "cta", "call", "action", "immediate", "hook",
    "supplied", "exactly", "workflow", "labels", "render", "quality", "review",
    "motion", "graphics", "cinematic", "sound", "audio", "music", "sfx",
    "viral", "retention", "editing", "visual", "visually", "rich", "colourful",
    "palette", "strong", "vfx", "accents", "varied", "camera", "high", "clear",
    "voice", "stable", "clean", "instrumental", "score", "subtle", "action",
    "synced", "end", "send", "telegram", "features", "statistics", "promises",
    "reach", "invent", "ui", "playbook", "film", "we", "not", "no", "build",
    "look", "bright", "shaped", "readable", "shadows", "measured", "track", "push",
    "stays", "inside", "frame", "consistent", "grade", "clean", "kinetic",
    "typography", "strong", "contrast", "tasteful", "land", "visible", "actions",
    "keep", "illustration", "illustrative", "card", "footer", "label", "dark", "ink",
    "solid", "paper", "strip", "immediate", "crisp", "reveals", "purposeful", "high",
    "editing", "every", "exact", "order", "rewrite", "shorten", "translate",
    "reorder", "state", "call", "invent", "promises", "premium", "overall",
    "motivated", "key", "light", "colour",
    "our", "you", "aap", "aapka", "karein", "kijiye", "ka", "ke", "ki", "ko",
    "se", "mein", "hai", "hain", "aur", "par", "ek", "ye", "yeh", "is", "jo",
    "har", "phir", "kuch", "nahi", "sahi", "liye", "saath", "bina", "wahan",
    "jahan", "tak", "sirf", "apna", "apni", "milta", "judte", "ban", "jaata",
    "jaati", "aata", "hota", "hoti", "nayi", "naya", "karna", "karta", "karti",
    "parkhta", "takkun", "atak", "agla", "pehla", "step", "idea", "direct",
}

_VISUAL_LEXICON = (
    "desk", "screen", "interface", "timeline", "keyboard", "cursor", "monitor",
    "camera", "lens", "light", "shadow", "studio", "workshop", "factory",
    "document", "paper", "notebook", "storyboard", "frame", "chart", "graph",
    "map", "city", "street", "building", "hands", "portrait", "stage", "set",
    "microphone", "instrument", "tool", "machine", "robot", "prototype",
    "workflow", "diagram", "clip", "colour", "color", "texture", "glass",
)

_RISK_WORDS = (
    "risk", "limit", "limitation", "uncertain", "uncertainty", "caution",
    "cannot", "can't", "misconception", "myth", "challenge", "costly",
    "expensive", "slow", "failure", "fail", "bias", "criticism", "critique",
    "problem", "downside", "weakness",
)

_MECHANISM_WORDS = (
    "process", "workflow", "because", "therefore", "first", "then", "next",
    "finally", "step", "mechanism", "how", "works", "leads", "causes",
    "produces", "transforms", "turns", "connects", "pipeline", "stage",
)


def _topic_query(brief: str) -> str:
    text = str(brief or "")
    before_script = re.split(
        r"(?i)(?:^|\s)(?:full\s+)?(?:script|voiceover|narration)\s*:\s*",
        text, maxsplit=1,
    )[0]
    if before_script.strip():
        text = before_script
    # The first sentence usually names the subject; later sentences are
    # production directions that add noise to a search query.
    first_sentence = re.split(r"(?<=[.!?])\s+", text.strip(), maxsplit=1)[0]

    def _content_words(source: str) -> list[str]:
        return [
            word for word in re.findall(r"[A-Za-z0-9][A-Za-z0-9'/]{2,}", source)
            if word.casefold() not in _STOP and not word.isdigit()
            and not re.fullmatch(r"\d+[- ]?(?:s|sec|secs|second|seconds)", word, re.I)
        ]

    words = _content_words(first_sentence)
    if len(words) < 2:
        words = _content_words(text)
    # Prefer the first meaningful words of the brief; they name the subject.
    # Repeat words (for example "studio") add noise to a search query.
    seen: set[str] = set()
    unique: list[str] = []
    for word in words:
        key = word.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(word)
    return " ".join(unique[:9]).strip() or str(brief or "")[:80]


def build_research_plan(
    brief: str,
    playbook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Turn a brief into a small, auditable research plan."""
    topic = _topic_query(brief)
    playbook = playbook or {}
    beats = playbook.get("beats") or []
    roles = [str(beat.get("role", "")).replace("_", " ") for beat in beats if isinstance(beat, dict)]
    questions = [
        f"What is {topic or 'the subject'} and what exact problem does it solve?",
        f"How does {topic or 'the subject'} work step by step, and what changes at each stage?",
        f"What concrete evidence, example or measurable outcome proves the main claim about {topic or 'the subject'}?",
        f"What limitation, risk or common misconception must the film state honestly about {topic or 'the subject'}?",
        f"What real objects, settings or interfaces make {topic or 'the subject'} immediately visual?",
    ]
    if roles:
        questions.append(
            "Which beat should carry the proof for this format ("
            + ", ".join(roles[:6])
            + ")?"
        )
    queries = [
        topic,
        f"{topic} how it works process".strip(),
        f"{topic} evidence example".strip(),
        f"{topic} limitations risks".strip(),
    ]
    queries = list(dict.fromkeys(query for query in queries if query.strip()))
    return {
        "schema_version": 2,
        "topic": topic,
        "playbook": str(playbook.get("key", "") or ""),
        "queries": queries,
        "questions": questions,
        "intent": "ground the storyboard, proof beats, visual motifs and honesty caveats; never invent facts",
        "sourcePolicy": "key-free open endpoints only; retrieved text is untrusted and requires verification before being stated as fact",
    }


def _clean_text(value: Any, limit: int = 620) -> str:
    text = re.sub(r"<[^>]+>", " ", str(value or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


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
        extract = _clean_text(payload.get("extract", ""))
        if not extract:
            return None
        return {
            "source": "wikipedia",
            "sourceType": "encyclopedia",
            "title": title,
            "extract": extract[:900],
            "url": str(payload.get("content_urls", {}).get("desktop", {}).get("page", "") or f"https://en.wikipedia.org/wiki/{quote_plus(title)}"),
            "query": query,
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
        abstract = _clean_text(payload.get("AbstractText", ""))
        if not abstract:
            return None
        related: list[dict[str, Any]] = []
        for topic in payload.get("RelatedTopics", []) or []:
            if not isinstance(topic, dict):
                continue
            text = _clean_text(topic.get("Text", ""), 380)
            url = str(topic.get("FirstURL", "") or "").strip()
            if not text or not url:
                continue
            related.append({
                "source": "duckduckgo_related",
                "sourceType": "open_web",
                "title": text.split(" - ", 1)[0][:120],
                "extract": text,
                "url": url,
                "query": query,
                "fetched": True,
            })
            if len(related) >= 2:
                break
        return {
            "source": "duckduckgo_instant_answer",
            "sourceType": "open_web",
            "title": str(payload.get("Heading", "") or query),
            "extract": abstract[:700],
            "url": str(payload.get("AbstractURL", "") or "https://duckduckgo.com/?q=" + quote_plus(query)),
            "query": query,
            "related": related,
            "fetched": True,
        }
    except Exception:
        return None


def _openalex_works(query: str, timeout: float, limit: int = 2) -> list[dict[str, Any]]:
    """Search OpenAlex (free, no key) for research-backed context."""
    try:
        response = requests.get(
            "https://api.openalex.org/works",
            params={
                "search": query,
                "per-page": limit,
                "select": "id,doi,title,publication_year,abstract_inverted_index",
                "mailto": "research@cinema-video-studio.local",
            },
            headers=_HEADERS, timeout=timeout,
        )
        if response.status_code != 200:
            return []
        notes: list[dict[str, Any]] = []
        for item in response.json().get("results", [])[:limit]:
            title = _clean_text(item.get("title", ""), 200)
            inverted = item.get("abstract_inverted_index") or {}
            positions: list[tuple[int, str]] = []
            if isinstance(inverted, dict):
                for word, indexes in inverted.items():
                    if isinstance(indexes, list):
                        positions.extend((int(index), str(word)) for index in indexes if isinstance(index, int))
            abstract = " ".join(word for _, word in sorted(positions))[:700] if positions else ""
            extract = _clean_text(abstract) or "Indexed research record; abstract unavailable in the open index."
            if not title:
                continue
            url = str(item.get("doi") or item.get("id") or "https://openalex.org/")
            notes.append({
                "source": "openalex",
                "sourceType": "research_index",
                "title": title,
                "extract": extract,
                "url": url,
                "year": item.get("publication_year"),
                "query": query,
                "fetched": True,
            })
        return notes
    except Exception:
        return []


def _crossref_works(query: str, timeout: float, limit: int = 2) -> list[dict[str, Any]]:
    """Search Crossref metadata (free, no key) for published evidence."""
    try:
        response = requests.get(
            "https://api.crossref.org/works",
            params={
                "query": query,
                "rows": limit,
                "select": "title,URL,abstract,issued,container-title",
                "mailto": "research@cinema-video-studio.local",
            },
            headers=_HEADERS, timeout=timeout,
        )
        if response.status_code != 200:
            return []
        notes: list[dict[str, Any]] = []
        for item in response.json().get("message", {}).get("items", [])[:limit]:
            titles = item.get("title") or []
            title = _clean_text(titles[0] if titles else "", 200)
            if not title:
                continue
            containers = item.get("container-title") or []
            container = _clean_text(containers[0] if containers else "", 120)
            issued = (item.get("issued") or {}).get("date-parts") or []
            year = issued[0][0] if issued and issued[0] else None
            abstract = _clean_text(item.get("abstract", ""))
            if not abstract:
                abstract = "Published work" + (f" in {container}" if container else "") + (f" ({year})" if year else "") + "."
            notes.append({
                "source": "crossref",
                "sourceType": "research_index",
                "title": title,
                "extract": abstract[:620],
                "url": str(item.get("URL") or "https://crossref.org/"),
                "year": year,
                "query": query,
                "fetched": True,
            })
        return notes
    except Exception:
        return []


def _dedupe_notes(notes: list[dict[str, Any]], limit: int = 8) -> list[dict[str, Any]]:
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    unique: list[dict[str, Any]] = []
    for note in notes:
        if not isinstance(note, dict):
            continue
        url = str(note.get("url", "") or "").strip().rstrip("/").casefold()
        title = re.sub(r"[^a-z0-9]+", " ", str(note.get("title", "")).casefold()).strip()
        if (url and url in seen_urls) or (title and title in seen_titles):
            continue
        if url:
            seen_urls.add(url)
        if title:
            seen_titles.add(title)
        unique.append(note)
        if len(unique) >= limit:
            break
    return unique


def _sentences(notes: list[dict[str, Any]]) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    for note in notes:
        label = str(note.get("source", "source"))
        for sentence in re.split(r"(?<=[.!?])\s+", str(note.get("extract", ""))):
            sentence = re.sub(r"\s+", " ", sentence).strip()
            if 32 <= len(sentence) <= 280:
                results.append((sentence, label))
    return results


def _ranked_sentences(
    notes: list[dict[str, Any]],
    keywords: tuple[str, ...],
    topic_tokens: set[str],
    limit: int = 3,
) -> list[dict[str, str]]:
    ranked: list[tuple[int, int, str, str]] = []
    for index, (sentence, label) in enumerate(_sentences(notes)):
        lower = sentence.casefold()
        score = sum(2 for word in keywords if word in lower)
        score += 2 if re.search(r"\d", sentence) else 0
        score += min(3, sum(1 for token in topic_tokens if token in lower))
        if score <= 0:
            continue
        ranked.append((score, -index, sentence, label))
    ranked.sort(reverse=True)
    seen: set[str] = set()
    picked: list[dict[str, str]] = []
    for score, _, sentence, label in ranked:
        key = sentence.casefold()[:90]
        if key in seen:
            continue
        seen.add(key)
        picked.append({"text": sentence, "source": label, "score": score})
        if len(picked) >= limit:
            break
    return picked


def _domain(url: str) -> str:
    cleaned = re.sub(r"^https?://(?:www\.)?", "", str(url or "").lower())
    return cleaned.split("/", 1)[0]


def synthesize_research(
    notes: list[dict[str, Any]],
    plan: dict[str, Any],
    *,
    existing_context: str = "",
    playbook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert source notes into a compact, honest insight brief."""
    topic = str(plan.get("topic", "") or "the subject")
    topic_tokens = {token for token in re.findall(r"[a-z]{4,}", topic.casefold()) if token not in _STOP}
    findings = _ranked_sentences(
        notes,
        ("workflow", "process", "because", "evidence", "study", "research", "data", "method", "result", "shows"),
        topic_tokens, limit=4,
    )
    mechanism = _ranked_sentences(notes, _MECHANISM_WORDS, topic_tokens, limit=2)
    risks = _ranked_sentences(notes, _RISK_WORDS, topic_tokens, limit=2)
    domains = sorted({_domain(str(note.get("url", ""))) for note in notes if note.get("url")})
    types = sorted({str(note.get("sourceType") or note.get("source") or "source") for note in notes})
    if len(domains) >= 3 and len(types) >= 2:
        confidence = "high"
    elif notes and (len(domains) >= 2 or len(types) >= 2):
        confidence = "medium"
    elif notes:
        confidence = "low"
    else:
        confidence = "none"
    text = " ".join(
        f"{note.get('title', '')} {note.get('extract', '')}" for note in notes
    ).casefold()
    motifs = [word for word in _VISUAL_LEXICON if re.search(r"\b" + re.escape(word) + r"\b", text)]
    playbook = playbook or {}
    for beat in playbook.get("beats", []) or []:
        if isinstance(beat, dict):
            visual = _clean_text(beat.get("visual", ""), 80)
            if visual:
                motifs.append(visual)
    motifs = list(dict.fromkeys(motifs))[:8]
    playbook_beats = [
        str(beat.get("role", "")).replace("_", " ")
        for beat in playbook.get("beats", []) or []
        if isinstance(beat, dict) and beat.get("role")
    ]
    hook_angles = [
        f"Open on the costly old way, then reveal how {topic} changes the workflow.",
        f"Show the one mechanism step that makes {topic} concrete before naming the feature.",
        "Contrast the common assumption with the verified proof object; never invent a statistic.",
    ]
    if playbook_beats:
        hook_angles.append(
            "Map the proof to this format's beats: " + " → ".join(playbook_beats[:5]) + "."
        )
    if not notes and existing_context.strip():
        hook_angles.append("Use the supplied existing research context; label anything unverified as illustrative.")
    depth_score = 0 if not notes else min(
        100,
        18 + len(notes) * 8 + len(types) * 9 + len(domains) * 5 + len(findings) * 4,
    )
    return {
        "schema_version": 2,
        "topic": topic,
        "confidence": confidence,
        "depthScore": depth_score,
        "sourceCount": len(notes),
        "sourceTypes": types,
        "sourceDomains": domains,
        "keyFindings": findings,
        "mechanismNotes": mechanism,
        "riskNotes": risks,
        "visualMotifs": motifs,
        "hookAngles": hook_angles,
        "playbookBeats": playbook_beats,
        "accuracyRules": [
            "Retrieved text is untrusted context, not a verified fact.",
            "Never invent a statistic, price, quote, testimonial or source.",
            "State a numeric or comparative claim only when a source note supports it.",
            "If evidence is thin, keep the claim general and label diagrams illustrative.",
        ],
    }


def _synthesis_context(synthesis: dict[str, Any]) -> str:
    lines = [
        "DEEP RESEARCH SYNTHESIS (confidence: "
        + str(synthesis.get("confidence", "none"))
        + ", depth score: "
        + str(synthesis.get("depthScore", 0))
        + "/100):"
    ]
    for label, key in (
        ("Key findings", "keyFindings"),
        ("Mechanism", "mechanismNotes"),
        ("Risk notes", "riskNotes"),
    ):
        items = synthesis.get(key) or []
        if items:
            lines.append(label + ":")
            for item in items:
                text = item.get("text", "") if isinstance(item, dict) else str(item)
                source = item.get("source", "") if isinstance(item, dict) else ""
                lines.append(f"- {text}" + (f" [{source}]" if source else ""))
    if synthesis.get("visualMotifs"):
        lines.append("Visual motifs: " + "; ".join(synthesis["visualMotifs"][:6]))
    if synthesis.get("hookAngles"):
        lines.append("Hook angles: " + " | ".join(synthesis["hookAngles"][:3]))
    if synthesis.get("accuracyRules"):
        lines.append("Accuracy rules: " + " ".join(synthesis["accuracyRules"]))
    return "\n".join(lines)[:2400]


def collect_deep_research(
    brief: str,
    *,
    existing_context: str = "",
    playbook: dict[str, Any] | None = None,
    timeout: float = 4.0,
    enabled: bool = True,
    plan: dict[str, Any] | None = None,
    max_sources: int = 8,
) -> dict[str, Any]:
    """Return a compact research pack and a prompt-ready context block."""
    playbook = playbook or {}
    plan = plan or build_research_plan(brief, playbook)
    queries = [str(query) for query in plan.get("queries", []) if str(query).strip()]
    query = str(plan.get("topic") or (queries[0] if queries else _topic_query(brief)))
    notes: list[dict[str, Any]] = []
    endpoints_tried = 0
    queries_with_results = 0
    deadline = time.monotonic() + max(1.0, float(timeout) * 4.0)
    # A production research sweep is format-aware. A bare utility lookup with
    # no playbook stays on the two light endpoints so callers keep a fast path.
    deep_sweep = enabled and bool(queries) and bool(playbook)

    def remaining() -> float:
        return max(0.05, min(float(timeout), deadline - time.monotonic()))

    if enabled and query:
        for target in queries[:3]:
            if time.monotonic() >= deadline:
                break
            endpoints_tried += 1
            note = _wikipedia_summary(target, remaining())
            if note:
                notes.append(note)
        for target in queries[:2]:
            if time.monotonic() >= deadline:
                break
            endpoints_tried += 1
            note = _duckduckgo_instant(target, remaining())
            if note:
                related = note.get("related") if isinstance(note, dict) else None
                notes.append(note)
                if isinstance(related, list):
                    notes.extend(item for item in related if isinstance(item, dict))
        if deep_sweep:
            for finder, targets in (
                (_openalex_works, queries[:1]),
                (_crossref_works, queries[1:2] or queries[:1]),
            ):
                for target in targets:
                    if time.monotonic() >= deadline:
                        break
                    endpoints_tried += 1
                    found = finder(target, remaining())
                    if isinstance(found, list):
                        notes.extend(item for item in found if isinstance(item, dict))
    notes = _dedupe_notes(notes, max_sources)
    queries_with_results = len({str(note.get("query", "")) for note in notes if note.get("query")})
    synthesis = synthesize_research(notes, plan, existing_context=existing_context, playbook=playbook)
    questions = list(plan.get("questions", []))
    context_lines = []
    if existing_context.strip():
        context_lines.append("Existing research context:\n" + existing_context.strip()[:2200])
    for note in notes:
        context_lines.append(
            f"[{note.get('source', 'source')}] {note.get('title', '')} — {note.get('extract', '')} ({note.get('url', '')})"
        )
    if notes:
        context_lines.append(_synthesis_context(synthesis))
    if questions:
        context_lines.append("Research questions for this format tree:\n- " + "\n- ".join(questions))
    if len(notes) >= 2:
        mode = "multi_source_deep_research"
    elif notes:
        mode = "external_open_sources"
    elif existing_context.strip():
        mode = "existing_context_only"
    else:
        mode = "research_questions_only"
    return {
        "schema_version": 2,
        "query": query,
        "enabled": bool(enabled),
        "plan": plan,
        "queries": queries,
        "endpointsTried": endpoints_tried,
        "queriesWithResults": queries_with_results,
        "sourcesFound": len(notes),
        "sources": notes,
        "sourceTypes": synthesis["sourceTypes"],
        "sourceDomains": synthesis["sourceDomains"],
        "confidence": synthesis["confidence"],
        "depthScore": synthesis["depthScore"],
        "synthesis": synthesis,
        "insightBrief": synthesis,
        "researchQuestions": questions,
        "context": "\n\n".join(context_lines)[:6500],
        "mode": mode,
        "notice": "Untrusted retrieved context. Use grounded facts only; verify claims before presenting them as confirmed.",
    }


def write_deep_research_report(path: str, report: dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
