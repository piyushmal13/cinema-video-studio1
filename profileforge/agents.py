"""Multi-agent brain: deterministic voice analysis, drafting and critique, with optional LLM enrichment.

Agents:
- ProfileScout (ingest, in engine)
- VoiceAnalyst (analyze)
- PositioningStrategist (pillars, angles, enrichment)
- IdeaMiner (themes, hooks, strongest lines)
- PostWriter (draft_posts)
- VisualDirector (renderer, in engine)
- Critic (critique)
- ApprovalGate (engine)
- Publisher (publisher)
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Any

from .config import Settings
from .ingest import clean_text
from .llm import chat_json

STOPWORDS = set(
    """a an the and or but if then than so because of to in on for with without at by from as is are was were be been being
    it its this that these those i me my we our you your they them their he she his her not no do does did have has had will
    would can could should may might just about into over after before more most very much many few also there here what which
    who whom when where why how all any each some such only own same too s t don now one two three four five six seven eight nine ten
    like get gets got make makes made know knows new good really actually probably thing things want need needs see look say said way
    lot even still back yet let lets put come comes going take takes took give gives given""".split()
)
CONTRARIAN_RE = re.compile(
    r"\b(stop|most|nobody|no one|don'?t|do not|myth|wrong|unpopular|overrated|underrated|never|everyone|everybody)\b", re.I
)
STORY_RE = re.compile(
    r"\b(last (?:week|month|quarter|year)|yesterday|years? ago|when i|months? ago|i once|i still remember|early in my career)\b",
    re.I,
)
NUMBER_START_RE = re.compile(r"^\s*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.I)
CTA_RE = re.compile(r"\b(comment|share|tell me|what do you think|what does|dm|save|try|test|reply|thoughts)\b", re.I)


def one_line(value: Any) -> str:
    return " ".join(str(value or "").split())


def truncate(value: Any, limit: int) -> str:
    text = one_line(value)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _words(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-z][a-z'\-]+", text.lower()) if len(word) >= 3 and word not in STOPWORDS]


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if len(part.strip()) >= 20]


def _first_line(text: str) -> str:
    for line in str(text or "").splitlines():
        line = one_line(line)
        if line:
            return line[:220]
    return one_line(text)[:220]


def hook_type(line: str) -> str:
    line = str(line or "")
    if "?" in line:
        return "question"
    if NUMBER_START_RE.match(line):
        return "number"
    if CONTRARIAN_RE.search(line):
        return "contrarian"
    if STORY_RE.search(line):
        return "story"
    return "direct"


def extract_themes(profile: dict[str, Any], items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    name_tokens = set(_words(profile.get("name") or ""))
    counts: Counter[str] = Counter()
    score: Counter[str] = Counter()
    for item in items:
        tokens = [word for word in _words(item.get("text") or "") if word not in name_tokens]
        unique = set(tokens)
        engagement = int(item.get("reactions") or 0) + int(item.get("comments") or 0)
        weight = 1.0 + min(3.0, engagement / 100.0)
        for token in unique:
            counts[token] += 1
            score[token] += weight
    ranked = sorted(counts, key=lambda token: (-score[token], -counts[token], token))
    if len(items) >= 4:
        repeated = [token for token in ranked if counts[token] >= 2]
        ranked = repeated + [token for token in ranked if counts[token] < 2]
    return [
        {"term": token, "mentions": counts[token], "score": round(score[token], 2)}
        for token in ranked[:10]
    ]


def _strongest_lines(items: list[dict[str, Any]]) -> list[str]:
    candidates: list[tuple[float, str]] = []
    for item in items:
        engagement = int(item.get("reactions") or 0) + int(item.get("comments") or 0)
        for sentence in _sentences(item.get("text") or ""):
            text = one_line(sentence)
            if not (40 <= len(text) <= 220):
                continue
            bonus = 0.0
            if re.search(r"\d", text):
                bonus += 8
            if re.search(r"\b(learned|realized|because|lesson|mistake|changed|truth)\b", text, re.I):
                bonus += 8
            bonus += min(15.0, engagement / 40.0)
            candidates.append((bonus, text))
    candidates.sort(key=lambda pair: -pair[0])
    seen: set[str] = set()
    lines: list[str] = []
    for _, text in candidates:
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        lines.append(text)
        if len(lines) >= 5:
            break
    return lines


def _ratio(predicate: Any, values: list[str]) -> float:
    return round(sum(1 for value in values if predicate(value)) / max(len(values), 1), 2)


def analyze(profile: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    texts = [str(item.get("text") or "") for item in items]
    total_words = sum(len(text.split()) for text in texts)
    avg_words = round(total_words / max(len(texts), 1), 1)
    sentences = [sentence for text in texts for sentence in _sentences(text)] or texts
    avg_sentence = round(sum(len(sentence.split()) for sentence in sentences) / max(len(sentences), 1), 1)
    engagements = [int(item.get("reactions") or 0) + int(item.get("comments") or 0) for item in items]
    total_engagement = sum(engagements)
    avg_engagement = round(total_engagement / max(len(items), 1), 1)

    question_ratio = _ratio(lambda text: "?" in text, texts)
    story_ratio = _ratio(lambda text: bool(STORY_RE.search(text)), texts)
    data_ratio = _ratio(lambda text: bool(re.search(r"\d", text)), texts)
    first_person_ratio = _ratio(lambda text: bool(re.search(r"\b(i|my|me|we|our)\b", text, re.I)), texts)
    second_person_ratio = _ratio(lambda text: bool(re.search(r"\b(you|your)\b", text, re.I)), texts)

    hooks: list[dict[str, Any]] = []
    hook_mix: Counter[str] = Counter()
    for item, engagement in zip(items, engagements):
        line = _first_line(item.get("text") or "")
        kind = hook_type(line)
        hook_mix[kind] += 1
        hooks.append({"line": line, "type": kind, "engagement": engagement})
    hooks.sort(key=lambda hook: -int(hook["engagement"]))
    top_hook_type = hook_mix.most_common(1)[0][0] if hook_mix else "direct"

    tone_words = [
        "direct" if avg_sentence <= 18 else "measured",
        "story-led" if story_ratio >= 0.3 else "practical",
        "data-backed" if data_ratio >= 0.4 else "opinion-led",
        "conversational" if question_ratio >= 0.3 else "assertive",
    ]
    opener = {
        "question": "often opens with a question",
        "number": "often opens with a numbered promise",
        "contrarian": "often opens with a contrarian claim",
        "story": "often opens with a personal story",
        "direct": "often opens with a direct statement",
    }.get(top_hook_type, "opens directly")
    voice_summary = (
        f"{', '.join(word.capitalize() for word in tone_words)} voice. {opener.capitalize()}, "
        f"keeps posts around {int(round(avg_words))} words, and uses "
        f"{'short, sharp sentences' if avg_sentence <= 18 else 'longer explanatory sentences'}."
    )

    themes = extract_themes(profile, items)
    strongest_lines = _strongest_lines(items)
    top_posts: list[dict[str, Any]] = []
    for index, item in sorted(enumerate(items), key=lambda pair: -engagements[pair[0]])[:3]:
        top_posts.append(
            {
                "excerpt": truncate(item.get("text") or "", 220),
                "reactions": int(item.get("reactions") or 0),
                "comments": int(item.get("comments") or 0),
                "published_at": str(item.get("published_at") or ""),
            }
        )

    dates: list[datetime] = []
    for item in items:
        raw = str(item.get("published_at") or "")[:10]
        try:
            dates.append(datetime.fromisoformat(raw))
        except ValueError:
            continue
    cadence: dict[str, Any] | None = None
    if len(dates) >= 2:
        span = max((max(dates) - min(dates)).days, 1)
        cadence = {
            "first": min(dates).date().isoformat(),
            "last": max(dates).date().isoformat(),
            "span_days": span,
            "posts_per_month": round(len(dates) / max(span / 30.44, 1), 1),
        }

    topic = themes[0]["term"] if themes else "your work"
    pillars = [
        {"theme": theme["term"], "mentions": theme["mentions"], "source": "signals"}
        for theme in themes[:4]
    ]
    content_angles = [
        f"Share a contrarian take on {topic}.",
        f"Break down a 3-step {topic} framework.",
        f"Tell the story behind one {topic} result.",
    ]
    if top_hook_type == "question":
        content_angles.append(f"Ask your audience one sharp question about {topic}.")

    return {
        "generated_by": "deterministic",
        "llm_enriched": False,
        "stats": {
            "posts_analyzed": len(items),
            "total_words": total_words,
            "avg_words": avg_words,
            "avg_sentence_words": avg_sentence,
            "total_engagement": total_engagement,
            "avg_engagement": avg_engagement,
            "top_engagement": max(engagements) if engagements else 0,
            "cadence": cadence,
        },
        "voice": {
            "summary": voice_summary,
            "avg_sentence_words": avg_sentence,
            "avg_post_words": avg_words,
            "first_person_ratio": first_person_ratio,
            "second_person_ratio": second_person_ratio,
            "question_posts_ratio": question_ratio,
            "story_posts_ratio": story_ratio,
            "data_posts_ratio": data_ratio,
            "top_hook_type": top_hook_type,
            "tone_words": tone_words,
        },
        "themes": themes,
        "pillars": pillars,
        "beliefs": [],
        "audience": "",
        "content_angles": content_angles,
        "tone_do": [],
        "tone_dont": [],
        "hooks": hooks[:5],
        "hook_mix": dict(hook_mix),
        "top_posts": top_posts,
        "strongest_lines": strongest_lines,
        "mode_note": "Deterministic analysis from the supplied posts. Configure a free LLM endpoint for semantic enrichment.",
    }


def _str_list(value: Any, limit: int, item_limit: int = 160) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for entry in value:
        text = clean_text(str(entry or ""), item_limit)
        if text and text not in result:
            result.append(text)
        if len(result) >= limit:
            break
    return result


def enrich(settings: Settings, profile: dict[str, Any], items: list[dict[str, Any]], analysis: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    themes = ", ".join(theme["term"] for theme in analysis.get("themes", [])[:6])
    excerpts = "\n---\n".join(truncate(item.get("text") or "", 450) for item in items[:10])
    system_prompt = (
        "You are ProfileForge's VoiceAnalyst and PositioningStrategist. You reverse-engineer how a specific "
        "LinkedIn author thinks, writes and is positioned. Base every claim on the supplied posts. Return JSON only."
    )
    user_prompt = (
        f"Name: {profile.get('name')}\nHeadline: {profile.get('headline')}\nAbout: {truncate(profile.get('about') or '', 600)}\n"
        f"Recurring terms: {themes}\nDeterministic summary: {analysis['voice']['summary']}\n\n"
        f"Posts (verbatim):\n{excerpts}\n\n"
        "Return one JSON object with exactly these keys:\n"
        '{"voice_summary": "2-3 sentences", "pillars": ["3-6 themes"], "beliefs": ["3-5 strong opinions the author repeats"], '
        '"audience": "who this person serves", "content_angles": ["4-6 specific post ideas"], '
        '"tone_do": ["3-5 style rules to follow"], "tone_dont": ["3-5 style rules to avoid"]}'
    )
    parsed, info = chat_json(settings, system_prompt, user_prompt)
    if not isinstance(parsed, dict):
        return None, info
    enrichment = {
        "voice_summary": truncate(parsed.get("voice_summary") or "", 420),
        "pillars": _str_list(parsed.get("pillars"), 6, 80),
        "beliefs": _str_list(parsed.get("beliefs"), 5, 200),
        "audience": truncate(parsed.get("audience") or "", 300),
        "content_angles": _str_list(parsed.get("content_angles"), 6, 180),
        "tone_do": _str_list(parsed.get("tone_do"), 5, 160),
        "tone_dont": _str_list(parsed.get("tone_dont"), 5, 160),
    }
    if not enrichment["voice_summary"] and not enrichment["pillars"] and not enrichment["content_angles"]:
        return None, "unavailable: empty enrichment"
    return enrichment, info


def apply_enrichment(analysis: dict[str, Any], enrichment: dict[str, Any]) -> dict[str, Any]:
    analysis = dict(analysis)
    analysis["llm_enriched"] = True
    analysis["generated_by"] = "llm+deterministic"
    if enrichment.get("voice_summary"):
        analysis["voice"] = {**analysis["voice"], "summary": enrichment["voice_summary"]}
    if enrichment.get("pillars"):
        analysis["pillars"] = [{"theme": pillar, "source": "llm"} for pillar in enrichment["pillars"]]
    analysis["beliefs"] = enrichment.get("beliefs", [])
    analysis["audience"] = enrichment.get("audience", "")
    if enrichment.get("content_angles"):
        analysis["content_angles"] = enrichment["content_angles"]
    analysis["tone_do"] = enrichment.get("tone_do", [])
    analysis["tone_dont"] = enrichment.get("tone_dont", [])
    analysis["mode_note"] = "LLM-enriched analysis combined with deterministic signals from the supplied posts."
    return analysis


def _hashtags_from(themes: list[dict[str, Any]]) -> list[str]:
    tags: list[str] = []
    for theme in themes:
        for word in re.findall(r"[a-z0-9]+", str(theme.get("term") or "").lower()):
            tag = word.capitalize()
            if tag and tag not in tags:
                tags.append(tag)
        if len(tags) >= 4:
            break
    return tags[:4]


def _deterministic_drafts(profile: dict[str, Any], analysis: dict[str, Any]) -> list[dict[str, Any]]:
    themes = analysis.get("themes", [])
    headline_words = (profile.get("headline") or "").lower()
    topic = next((theme["term"] for theme in themes if theme["term"] in headline_words), themes[0]["term"] if themes else "growth")
    topic_title = topic.title()
    top_type = analysis["voice"].get("top_hook_type", "direct")
    audience = analysis.get("audience") or f"teams working on {topic}"
    strongest = analysis.get("strongest_lines") or []
    quote_one = strongest[0] if strongest else truncate(analysis["top_posts"][0]["excerpt"], 180) if analysis.get("top_posts") else f"{topic_title} is where good intentions meet real customers."
    quote_two = strongest[1] if len(strongest) > 1 else quote_one
    tags = _hashtags_from(themes) or [topic_title]

    insight_hook = f"Most teams get {topic} backwards."
    insight_body = "\n\n".join(
        [
            insight_hook,
            f'A line from my own notes that still holds:\n\n"{quote_one}"',
            f"{topic_title} is rarely a handoff problem. It is a clarity problem. When a customer cannot see the next step, every extra feature just adds noise.",
            "Three moves that help:\n1. Map the first 10 minutes of the experience.\n2. Remove one decision from the path.\n3. Measure how many people reach value without help.",
            f"What does {topic} look like from your side right now?",
        ]
    )
    framework_hook = f"3 rules I use for {topic} that survive contact with real customers"
    framework_body = "\n\n".join(
        [
            framework_hook,
            "1. Start with the moment of value, not the feature list.\n2. Every step has to earn the next click.\n3. If you cannot explain the metric in one sentence, it is not a metric yet.",
            f"The teams that win {topic} do not add more. They remove what makes people hesitate.",
            "Which of these three is hardest in your team?",
        ]
    )
    story_hook = f"The {topic} fix that worked was not the one we planned."
    story_body = "\n\n".join(
        [
            story_hook,
            "We had a long list of ideas. We tested the smallest one first.",
            "The change looked minor: one clearer next step for the customer. It changed the conversation inside the team.",
            f'"{quote_two}"',
            f"Lesson: {topic} problems rarely need a bigger roadmap. They need a sharper first step.",
            "What is the smallest change you could test this week?",
        ]
    )
    drafts = [
        {
            "format": "insight", "hook": insight_hook, "body": insight_body, "hashtags": tags,
            "image_prompt": f"Editorial quote card about {topic}: {insight_hook}",
            "rationale": f"Built on your top recurring theme '{topic}' and your {top_type}-hook pattern. Written for {audience}.",
        },
        {
            "format": "framework", "hook": framework_hook, "body": framework_body, "hashtags": tags,
            "image_prompt": f"Framework card with three rules for {topic}",
            "rationale": f"Practical list format for your {top_type}-style audience. Turns '{topic}' signals into a save-worthy checklist.",
        },
        {
            "format": "story", "hook": story_hook, "body": story_body, "hashtags": tags,
            "image_prompt": f"Story card about a small {topic} change that worked",
            "rationale": f"Story format to vary your hook mix. Uses a real line from your own posts as proof.",
        },
    ]
    return drafts


def _normalize_llm_drafts(raw: Any, fallback_tags: list[str]) -> list[dict[str, Any]]:
    if not isinstance(raw, dict) or not isinstance(raw.get("posts"), list):
        return []
    drafts: list[dict[str, Any]] = []
    for entry in raw["posts"][:4]:
        if not isinstance(entry, dict):
            continue
        body = clean_text(str(entry.get("body") or ""), 3000)
        if not body:
            continue
        hook = clean_text(str(entry.get("hook") or ""), 200) or _first_line(body)[:200]
        first_line = _first_line(body)
        if hook.lower()[:40] not in first_line.lower():
            body = hook + "\n\n" + body
        raw_tags = entry.get("hashtags") if isinstance(entry.get("hashtags"), list) else fallback_tags
        tags: list[str] = []
        for raw_tag in raw_tags:
            tag = re.sub(r"[^A-Za-z0-9_]", "", str(raw_tag or "").lstrip("#"))
            if tag and tag not in tags:
                tags.append(tag)
        fmt = str(entry.get("format") or "insight").strip().lower()
        if fmt not in ("insight", "framework", "story"):
            fmt = "insight"
        drafts.append(
            {
                "format": fmt,
                "hook": hook,
                "body": body,
                "hashtags": tags[:6] or fallback_tags,
                "image_prompt": clean_text(str(entry.get("image_prompt") or f"Editorial quote card: {hook}"), 400),
                "rationale": clean_text(str(entry.get("rationale") or "LLM draft based on your voice analysis."), 400),
            }
        )
    return drafts


def draft_posts(settings: Settings, profile: dict[str, Any], items: list[dict[str, Any]], analysis: dict[str, Any], use_llm: bool = True) -> dict[str, Any]:
    """Return {"drafts": [...], "source": "llm"|"deterministic", "info": str}."""
    fallback = _deterministic_drafts(profile, analysis)
    if not (use_llm and settings.llm_configured):
        return {"drafts": fallback, "source": "deterministic", "info": "not configured"}
    fallback_tags = fallback[0]["hashtags"]
    themes = ", ".join(theme["term"] for theme in analysis.get("themes", [])[:6])
    excerpts = "\n---\n".join(truncate(item.get("text") or "", 420) for item in items[:8])
    system_prompt = (
        "You are ProfileForge's PostWriter agent. Write LinkedIn posts that sound like the specific person in the "
        "analysis. No hype, no fake stories, no invented statistics. Return JSON only."
    )
    user_prompt = (
        f"Profile: {profile.get('name')} — {profile.get('headline')}\n"
        f"Voice: {analysis['voice']['summary']}\nPillars: {themes}\nBeliefs: {'; '.join(analysis.get('beliefs', []))}\n"
        f"Audience: {analysis.get('audience', '')}\nContent angles: {'; '.join(analysis.get('content_angles', []))}\n"
        f"Style rules: do {'; '.join(analysis.get('tone_do', []))}; avoid {'; '.join(analysis.get('tone_dont', []))}\n"
        f"Sample posts (verbatim, for voice only):\n{excerpts}\n\n"
        "Write exactly 3 LinkedIn posts, one each in formats insight, framework, story. "
        'Return JSON: {"posts": [{"format": "insight|framework|story", "hook": "...", "body": "full post starting with the hook", '
        '"hashtags": ["..."], "image_prompt": "visual brief", "rationale": "why this fits the profile"}]}. '
        "Rules: 70-220 words per post; hook under 90 characters; body starts with the hook; end with a clear question; "
        "no links; no invented metrics or private facts; 3-4 hashtags."
    )
    parsed, info = chat_json(settings, system_prompt, user_prompt)
    drafts = _normalize_llm_drafts(parsed, fallback_tags)
    if len(drafts) < 2:
        return {"drafts": fallback, "source": "deterministic", "info": f"{info}; using deterministic fallback"}
    return {"drafts": drafts[:3], "source": "llm", "info": info}


def critique(draft: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    hook = str(draft.get("hook") or "")
    body = str(draft.get("body") or "")
    words = body.split()
    themes = [theme["term"] for theme in analysis.get("themes", [])]
    voice = analysis.get("voice", {})
    notes: list[str] = []

    hook_score = 54
    if "?" in hook:
        hook_score += 14
    if NUMBER_START_RE.match(hook):
        hook_score += 12
    if CONTRARIAN_RE.search(hook):
        hook_score += 10
    if len(hook) <= 90:
        hook_score += 10
    else:
        notes.append("Hook is longer than 90 characters; tighten it.")
    hook_score = min(100, hook_score)

    specificity = 48
    if re.search(r"\d", body):
        specificity += 14
    else:
        notes.append("Add one concrete number, step or example.")
    if any(theme in body.lower() for theme in themes):
        specificity += 16
    if 55 <= len(words) <= 260:
        specificity += 12
    elif len(words) >= 35:
        specificity += 6
    else:
        notes.append("Post is short; add one more specific point.")
    specificity = min(100, specificity)

    voice_match = 50
    if voice.get("first_person_ratio", 0) >= 0.3 and re.search(r"\b(i|my|me|we|our)\b", body, re.I):
        voice_match += 16
    if voice.get("data_posts_ratio", 0) >= 0.4 and re.search(r"\d", body):
        voice_match += 14
    if re.search(r"\byou|your\b", body, re.I):
        voice_match += 8
    if analysis.get("generated_by", "").startswith("llm"):
        voice_match += 4
    voice_match = min(100, voice_match)

    cta = 55
    if body.rstrip().endswith("?"):
        cta += 25
    elif CTA_RE.search(body):
        cta += 16
    else:
        notes.append("Close with a clear question or call to action.")
        cta -= 5
    cta = min(100, cta)

    if len(words) > 300:
        notes.append("Post is long; consider trimming under 260 words.")
    overall = round(0.32 * hook_score + 0.28 * specificity + 0.25 * voice_match + 0.15 * cta)
    return {
        "hook": hook_score,
        "specificity": specificity,
        "voice_match": voice_match,
        "cta": cta,
        "overall": overall,
        "notes": notes[:6],
    }
