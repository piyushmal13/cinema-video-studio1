"""Master director: one authoritative brief for every production discipline.

It turns the brief, creative identity and viral plan into a single structured
direction object covering concept, audience psychology, script discipline,
2D/3D visual system, camera/lens, lighting, mood, effects, keyframe editing,
sound and marketing. Gemini supplies the brief when a key is configured; the
deterministic director produces the same schema otherwise.

Hard rules: no invented facts, no named-creator imitation, no supplied-script
rewrites, no brand or CTA unless requested.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any

import requests

try:
    from .creative_director import CreativeIdentity
    from .editorial_blueprint import build_editorial_blueprint, editorial_blueprint_instruction
except ImportError:
    from creative_director import CreativeIdentity
    from editorial_blueprint import build_editorial_blueprint, editorial_blueprint_instruction


MASTER_SYSTEM_PROMPT = """You are the master director of a premium short-form video studio.
You direct every discipline at once: original script shape, audience psychology,
2D/3D animation, camera and lens, lighting, mood, effects, keyframe editing,
sound design and marketing. Return ONE valid JSON object with exactly these keys:

{
  "concept": {"oneLine": "...", "audience": "...", "psychology": {"scrollTrigger": "...", "desiredEmotion": "...", "retentionPromise": "..."}},
  "script": {"voiceoverStrategy": "...", "lineStyle": "...", "hookRule": "...", "wordCountTarget": 0},
  "visualSystem": {"style": "...", "medium": "2d|3d|hybrid|live|graphic", "palette": "...", "typography": "...", "mood": "..."},
  "camera": {"lens": "..." , "movementGrammar": "...", "framing": "...", "depthOfField": "..."},
  "lighting": {"setup": "...", "key": "...", "fill": "...", "colorTemperature": "..."},
  "effects": ["..."],
  "editing": {"cutRhythm": "...", "keyframePolicy": "...", "transitions": "...", "patternInterrupts": "..."},
  "audio": {"music": "...", "sfx": "...", "voice": "..."},
  "scenes": [{"index": 0, "shot": "...", "lens": "...", "lighting": "...", "mood": "...", "effects": ["..."], "onScreenText": "..."}],
  "marketing": {"caption": "...", "hashtags": ["..."], "cta": "", "coverIdea": "...", "distributionPsychology": "..."}
}

NON-NEGOTIABLE:
- Never invent facts, prices, statistics, quotations, testimonials or sources.
- Never imitate a named creator or copy their footage, layout, script or audio.
- Do not add a brand, logo, watermark or call to action unless the brief explicitly requests one.
- A supplied script is immutable: direct visuals around it, never rewrite it.
- On-screen text must be at most 6 words per scene and must not repeat the narration.
- Visual queries and shot descriptions must name physical subjects, places or real interfaces.
- Keep every string short and directly usable by a renderer.
"""


def _hash(*parts: object) -> int:
    return int(
        hashlib.sha256("\0".join(str(part) for part in parts).encode("utf-8")).hexdigest()[:8],
        16,
    )


_LENSES = ("24mm wide establishing", "35mm documentary normal", "50mm portrait", "85mm compressed detail", "100mm macro")
_LIGHTS = (
    "single soft key with cool fill",
    "high-contrast side light with rim",
    "overhead diffused panel and bounce",
    "window light with gentle falloff",
    "practical screen glow with low fill",
)
_MOODS = ("restrained cinematic", "high-energy kinetic", "quiet premium", "editorial daylight", "cool analytical", "warm documentary")
_MEDIUM = {
    "explainer": "hybrid",
    "technology": "hybrid",
    "commercial": "3d",
    "story": "2d",
    "general": "graphic",
    "travel": "live",
    "market_update": "live",
}


def _local_direction(
    brief: str,
    identity: CreativeIdentity | None,
    viral_plan: Any,
    scene_count: int,
) -> dict[str, Any]:
    seed = _hash(brief, getattr(identity, "story_shape", ""), getattr(viral_plan, "archetype", ""))
    kind = str(getattr(identity, "topic_kind", "general") or "general")
    medium = _MEDIUM.get(kind, "graphic")
    scenes = []
    for index in range(scene_count):
        scenes.append({
            "index": index,
            "shot": "wide establishing" if index == 0 else "physical detail matching the beat",
            "lens": _LENSES[(seed + index) % len(_LENSES)],
            "lighting": _LIGHTS[(seed // 3 + index) % len(_LIGHTS)],
            "mood": _MOODS[(seed // 7 + index) % len(_MOODS)],
            "effects": ["subtle grain", "clean cuts"],
            "onScreenText": "",
        })
    return {
        "concept": {
            "oneLine": f"A distinct, subject-led short film about {brief[:120]}.",
            "audience": "viewers scrolling a vertical feed who need a reason to stop in two seconds",
            "psychology": {
                "scrollTrigger": "this looks like another template video",
                "desiredEmotion": "curiosity that resolves into a useful insight",
                "retentionPromise": "each beat adds a new, visible fact or change",
            },
        },
        "script": {
            "voiceoverStrategy": "original spoken narration, one idea per sentence, no filler",
            "lineStyle": "short concrete lines with one active verb",
            "hookRule": getattr(viral_plan, "hook_instruction", "open on a specific moment")[:300],
            "wordCountTarget": 0,
        },
        "visualSystem": {
            "style": getattr(identity, "editing_style", "subject_led_editorial"),
            "medium": medium,
            "palette": "near-black base, one accent colour, restrained highlights",
            "typography": "bold condensed display with a single accented word",
            "mood": _MOODS[seed % len(_MOODS)],
        },
        "camera": {
            "lens": _LENSES[seed % len(_LENSES)],
            "movementGrammar": ", ".join(getattr(identity, "motifs", ())) or "drift and punch",
            "framing": "9:16 safe zones, subject in the middle band, captions in the lower band",
            "depthOfField": "shallow on detail shots, deep on establishing shots",
        },
        "lighting": {
            "setup": _LIGHTS[seed % len(_LIGHTS)],
            "key": "soft directional key",
            "fill": "low cool fill",
            "colorTemperature": "neutral daylight with one warm accent",
        },
        "effects": ["film grain", "restrained colour grade", "beat-aligned punches"],
        "editing": {
            "cutRhythm": "a new subject, scale or information layer every 1.5-3 seconds",
            "keyframePolicy": "entry, camera drift, beat punch, one pattern interrupt, loop rhyme",
            "transitions": "hard cuts",
            "patternInterrupts": "hook-window change, middle reset, final turn",
        },
        "audio": {
            "music": "restrained bed that ducks under narration",
            "sfx": "one accent at each authored decision point",
            "voice": "natural pace with varied emphasis",
        },
        "scenes": scenes[:scene_count],
        "marketing": {
            "caption": "One specific promise plus one visible proof; no hype adjectives.",
            "hashtags": [],
            "cta": "",
            "coverIdea": "the hook frame with the accented word readable at thumbnail size",
            "distributionPsychology": "the first frame and first caption must work with sound off",
        },
    }


def _gemini_direction(
    brief: str,
    identity: CreativeIdentity | None,
    viral_plan: Any,
    scene_count: int,
) -> dict[str, Any] | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("GEMINI_MASTER_MODEL", os.environ.get("GEMINI_MODEL", "gemini-3.8-flash"))
    payload = {
        "brief": brief[:3000],
        "sceneCount": scene_count,
        "storyShape": getattr(identity, "story_shape", ""),
        "editingStyle": getattr(identity, "editing_style", ""),
        "motionSignature": getattr(identity, "motion_signature", ""),
        "hookType": getattr(viral_plan, "hook_type", ""),
        "archetype": getattr(viral_plan, "archetype", ""),
        "durationSec": (
            getattr(viral_plan, "duration_sec", 0)
            or getattr(viral_plan, "scene_count", 0) * 4
        ),
    }
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            json={
                "systemInstruction": {"parts": [{"text": MASTER_SYSTEM_PROMPT}]},
                "contents": [{"role": "user", "parts": [{"text": json.dumps(payload)}]}],
                "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 4096},
            },
            timeout=60,
        )
        if response.status_code != 200:
            return None
        raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end < 0:
            return None
        data = json.loads(raw[start:end + 1])
        required = ("concept", "script", "visualSystem", "camera", "lighting", "editing", "audio", "scenes", "marketing")
        if not all(key in data for key in required) or not isinstance(data["scenes"], list):
            return None
        data["source"] = f"gemini:{model}"
        return data
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None


def build_master_direction(
    brief: str,
    identity: CreativeIdentity | None,
    viral_plan: Any,
    scene_count: int = 6,
    *,
    allow_gemini: bool = True,
) -> dict[str, Any]:
    direction = None
    if allow_gemini:
        direction = _gemini_direction(brief, identity, viral_plan, scene_count)
    if direction is None:
        direction = _local_direction(brief, identity, viral_plan, scene_count)
        direction["source"] = "local-master-director"
    direction["sceneCount"] = scene_count
    direction["durationSec"] = (
        getattr(viral_plan, "duration_sec", 0)
        or direction.get("durationSec")
        or getattr(viral_plan, "scene_count", 0) * 4
    )
    # A second, deterministic directing pass adds genre-specific cut, graphics and sound intent.
    # It is retained even when a language model supplies the creative direction.
    blueprint = build_editorial_blueprint(brief, identity, viral_plan, scene_count)
    direction["editorialBlueprint"] = blueprint
    return direction


def direction_instruction(direction: dict[str, Any]) -> str:
    """Compact text form for the storyboard system prompt."""
    def part(key: str) -> str:
        value = direction.get(key)
        return json.dumps(value, ensure_ascii=False)[:900] if value is not None else ""

    return "\n\n".join([
        "MASTER DIRECTOR BRIEF (authoritative; do not contradict it):",
        "RUNTIME CONTRACT: " + str(direction.get("durationSec", "unspecified"))
        + " seconds total; pace every scene to this exact runtime, protect the hook, "
        "and leave room for the final thought to resolve.",
        "CONCEPT: " + part("concept"),
        "SCRIPT DISCIPLINE: " + part("script"),
        "VISUAL SYSTEM: " + part("visualSystem"),
        "CAMERA AND LENS: " + part("camera"),
        "LIGHTING AND MOOD: " + part("lighting"),
        "EFFECTS: " + part("effects"),
        "EDITING AND KEYFRAMES: " + part("editing"),
        "AUDIO: " + part("audio"),
        editorial_blueprint_instruction(direction.get("editorialBlueprint", {})),
    ])


def apply_master_direction(storyboard: dict[str, Any], direction: dict[str, Any]) -> dict[str, Any]:
    """Merge bounded per-scene art direction into a validated storyboard."""
    scenes = storyboard.get("scenes", [])
    scene_notes = direction.get("scenes", [])
    if not isinstance(scene_notes, list):
        return storyboard
    for note in scene_notes:
        if not isinstance(note, dict):
            continue
        try:
            index = int(note.get("index", -1))
        except (TypeError, ValueError):
            continue
        if not 0 <= index < len(scenes) or not isinstance(scenes[index], dict):
            continue
        scene = scenes[index]
        for field in ("lens", "lighting", "mood", "shot"):
            value = note.get(field)
            if isinstance(value, str) and 1 <= len(value.strip()) <= 120:
                scene[field] = re.sub(r"\s+", " ", value).strip()
        effects = note.get("effects")
        if isinstance(effects, list):
            cleaned = [str(item).strip()[:60] for item in effects if isinstance(item, str) and item.strip()]
            if cleaned:
                scene["effects"] = cleaned[:4]
        beat_notes = (direction.get("editorialBlueprint") or {}).get("beats", [])
        if isinstance(beat_notes, list):
            beat = next((item for item in beat_notes if isinstance(item, dict) and item.get("sceneIndex") == index), None)
            if beat:
                scene["editorialBeat"] = beat
                scene["sfxRequired"] = bool(beat.get("sfxRequired", False))
                sound_to_sfx = {
                    "low_impact": "boom", "low_hit": "boom",
                    "impact": "boom", "resolved_hit": "boom",
                    "riser": "whoosh", "transition_whoosh": "whoosh",
                    "subtle_transition": "whoosh", "air_whoosh": "whoosh",
                    "ui_tick": "pulse", "tick": "pulse",
                    "soft_hit": "pulse", "logo_chime": "pulse",
                    "tight_pulse": "pulse", "short_pulse": "pulse",
                    "type_tick": "pulse", "diagram_click": "pulse",
                }
                scene["sfxCue"] = sound_to_sfx.get(str(beat.get("soundCue", "")), "none")
        text = note.get("onScreenText")
        if isinstance(text, str) and 1 <= len(text.strip()) <= 60:
            # On-screen text is direction, not narration; keep it bounded.
            scene["artDirection"] = re.sub(r"\s+", " ", text).strip()
    storyboard["masterDirection"] = direction
    return storyboard


__all__ = [
    "MASTER_SYSTEM_PROMPT", "build_master_direction",
    "direction_instruction", "apply_master_direction",
]
