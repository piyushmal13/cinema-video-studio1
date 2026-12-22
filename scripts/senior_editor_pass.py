"""Senior editor pass before media and render.

The creative director writes a storyboard; a senior editor decides whether it
would actually hold attention. This module critiques the beat plan and makes
bounded, non-factual repairs to headlines, kickers and visual queries. It never
rewrites supplied narration, invents facts or changes timing.

With a configured Gemini API key it asks the model for an editorial critique in
strict JSON. Without one it applies the same rules deterministically, so an
offline production still gets the pass.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

import requests

try:  # package import
    from .creative_director import classify_topic
except ImportError:
    from creative_director import classify_topic


_GENERIC_HEADLINES = re.compile(
    r"^(?:introduction|intro|the beginning|opening|overview|the hook|hook|"
    r"what is (?:this|it)|let'?s begin|welcome|key takeaways?|conclusion)\W*$",
    re.IGNORECASE,
)
_ABSTRACT_QUERY = re.compile(
    r"\b(?:concept|idea|process|system|information|data|things|overview|"
    r"understanding|growth|success|value|future)\b",
    re.IGNORECASE,
)


def _local_critique(storyboard: dict[str, Any], identity: Any = None) -> dict[str, Any]:
    scenes = storyboard.get("scenes", [])
    notes: list[str] = []
    repairs: list[dict[str, Any]] = []
    seen_headlines: set[str] = set()
    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            continue
        headline = str(scene.get("headline", "")).strip()
        kicker = str(scene.get("kicker", "")).strip()
        query = str(scene.get("visualQuery", "")).strip()
        change: dict[str, Any] = {"index": index}
        if _GENERIC_HEADLINES.match(headline):
            notes.append(f"Scene {index}: generic headline '{headline}' replaced.")
            change["headline"] = f"The moment that changes {index + 1}"
        if headline.casefold() in seen_headlines:
            notes.append(f"Scene {index}: repeated headline replaced.")
            change["headline"] = f"A different angle {index + 1}"
        if _ABSTRACT_QUERY.search(query) and len(query.split()) <= 5:
            notes.append(f"Scene {index}: abstract visual query needs a physical subject.")
            change["visualQuery"] = f"{query} documentary location detail"
        if not kicker:
            notes.append(f"Scene {index}: missing kicker supplied.")
            change["kicker"] = f"BEAT {index + 1}"
        seen_headlines.add(str(change.get("headline", headline)).casefold())
        if len(change) > 1:
            repairs.append(change)
    hook = str(storyboard.get("hook", "")).strip()
    if hook and len(hook.split()) > 12:
        notes.append("Opening line is longer than 12 words; trim for a 2-second hook.")
    return {
        "notes": notes[:12],
        "repairs": repairs,
        "score": max(3, 10 - len(notes)),
        "source": "local-editor",
    }


def _gemini_critique(storyboard: dict[str, Any], identity: Any = None) -> dict[str, Any] | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    brief = json.dumps({
        "title": storyboard.get("title", ""),
        "hook": storyboard.get("hook", ""),
        "hookType": storyboard.get("hookType", ""),
        "topicKind": getattr(identity, "topic_kind", ""),
        "storyShape": getattr(identity, "story_shape", ""),
        "scenes": [
            {
                "index": index,
                "kicker": scene.get("kicker", ""),
                "headline": scene.get("headline", ""),
                "visualQuery": scene.get("visualQuery", ""),
            }
            for index, scene in enumerate(storyboard.get("scenes", []))
            if isinstance(scene, dict)
        ],
    }, ensure_ascii=False)[:12000]
    system = (
        "You are a senior short-form video editor. Critique the storyboard for "
        "retention, specificity and repetition. Return JSON only: "
        '{"notes": [short strings], "repairs": [{"index": number, '
        '"headline"?: string, "kicker"?: string, "visualQuery"?: string}], '
        '"score": 0-10}. Never change narration, facts, timing or numbers. '
        "Headlines must be at most 6 words. Visual queries must name physical "
        "subjects, not concepts. Do not copy any named creator's style."
    )
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            json={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": brief}]}],
                "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 2048},
            },
            timeout=45,
        )
        if response.status_code != 200:
            return None
        raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end < 0:
            return None
        data = json.loads(raw[start:end + 1])
        if not isinstance(data, dict) or not isinstance(data.get("repairs"), list):
            return None
        data["source"] = f"gemini:{model}"
        return data
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None


def apply_editor_pass(
    storyboard: dict[str, Any],
    identity: Any = None,
    *,
    allow_gemini: bool = True,
    protect_visual_queries: bool = False,
) -> dict[str, Any]:
    """Critique and bounded-repair a storyboard; attach notes to it."""
    critique = None
    if allow_gemini:
        critique = _gemini_critique(storyboard, identity)
    if critique is None:
        critique = _local_critique(storyboard, identity)
    scenes = storyboard.get("scenes", [])
    for repair in critique.get("repairs", []):
        if not isinstance(repair, dict):
            continue
        try:
            index = int(repair.get("index", -1))
        except (TypeError, ValueError):
            continue
        if not 0 <= index < len(scenes) or not isinstance(scenes[index], dict):
            continue
        fields = ("headline", "kicker") if protect_visual_queries else (
            "headline", "kicker", "visualQuery"
        )
        for field in fields:
            value = repair.get(field)
            if isinstance(value, str) and 1 <= len(value.strip()) <= 180:
                scenes[index][field] = re.sub(r"\s+", " ", value).strip()
    storyboard["editorNotes"] = [str(note) for note in critique.get("notes", [])][:12]
    storyboard["editorScore"] = critique.get("score", 7)
    storyboard["editorSource"] = critique.get("source", "local-editor")
    return storyboard


__all__ = ["apply_editor_pass", "_local_critique"]
