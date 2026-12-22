"""Master approval gate for the Cinema AI production house.

The master editor-in-chief reviews the storyboard and playbook contract before
audio, media and render work starts. It scores the plan on clear dimensions,
applies bounded deterministic repairs, and records an auditable approval
artifact. It never rewrites a supplied narration script and never invents facts.
"""
from __future__ import annotations

import copy
import re
from typing import Any

# Package-relative import support (tests and pipeline import both ways).
try:  # pragma: no cover - import path depends on caller
    from .format_playbooks import apply_playbook_to_scenes as _apply_scenes, beats_for_count
except Exception:  # pragma: no cover
    from format_playbooks import apply_playbook_to_scenes as _apply_scenes, beats_for_count

_STRONG_WORDS = re.compile(
    r"\b(now|today|stop|watch|how|why|this|one|secret|mistake|before|after|"
    r"aaj|abhi|kyun|kaise|mat|sach|dekho|samjho|kya|sirf|paise|risk|profit)\b",
    re.I,
)
_CTA_WORDS = re.compile(
    r"\b(telegram|whatsapp|visit|join|book|buy|start|try|send|comment|follow|dm|sign up|subscribe|click|download|get)\b",
    re.I,
)
_HEDGE = re.compile(r"\b(may|might|could|can|suggests?|approximately|about|risks?|watch|verify|confirmed|official|source)\b", re.I)


def _scene_text(scene: dict[str, Any]) -> str:
    return " ".join(
        str(scene.get(key, "") or "")
        for key in ("headline", "kicker", "subline", "visualQuery", "storyRole")
    ).strip()


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", str(text or "")))


def _dimension(score: float, detail: str) -> dict[str, Any]:
    return {"score": max(0, min(100, round(float(score), 1))), "detail": detail}


def review_storyboard(
    storyboard: dict[str, Any],
    playbook: dict[str, Any],
    narration: str = "",
    *,
    input_mode: str = "brief",
    request_mode: str = "standard",
) -> dict[str, Any]:
    """Return a scored, honest master review with specific issues."""
    scenes = list(storyboard.get("scenes") or [])
    beats = beats_for_count(playbook, len(scenes)) if scenes else []
    issues: list[str] = []
    blocking: list[str] = []

    hook = str(storyboard.get("hook") or "").strip()
    if not hook and scenes:
        hook = str(scenes[0].get("headline", "") or "")
    first_text = _scene_text(scenes[0]) if scenes else ""
    hook_score = 35 if not hook else 62
    if hook and _STRONG_WORDS.search(f"{hook} {first_text}"):
        hook_score += 22
    if scenes and str(scenes[0].get("vfxCue", "")):
        hook_score += 10
    if scenes and scenes[0].get("storyRole") in {"news_hook", "question_hook", "pain", "episode_promise", "market_hook", "cold_open", "arrival_hook", "claim_hook"}:
        hook_score += 8
    hook_score = min(100, hook_score)

    # Structure: expected role coverage from the selected tree.
    expected_roles = [beat["role"] for beat in beats]
    actual_roles = [str(scene.get("storyRole", "") or "") for scene in scenes]
    covered = sum(1 for role in expected_roles if role and role in actual_roles)
    structure_score = 100.0 if not expected_roles else 25 + 75 * covered / len(expected_roles)
    if not scenes:
        blocking.append("no scenes available for a complete production")
        structure_score = 0.0
    if expected_roles and covered < max(2, len(expected_roles) // 2):
        blocking.append("playbook story tree is not represented in scene roles")

    # Visual variety: unique queries, headlines and camera moves.
    queries = [str(scene.get("visualQuery", "")).strip().casefold() for scene in scenes if scene.get("visualQuery")]
    headlines = [str(scene.get("headline", "")).strip().casefold() for scene in scenes if scene.get("headline")]
    cameras = [str(scene.get("cameraMotion", "")).strip() for scene in scenes if scene.get("cameraMotion")]
    uniqueness = 1.0
    if scenes:
        uniqueness = (
            len(set(queries)) / max(1, len(queries) or 1)
            + len(set(headlines)) / max(1, len(scenes))
            + len(set(cameras)) / max(1, len(cameras) or 1)
        ) / 3
    variety_score = uniqueness * 100
    if scenes and uniqueness < 0.5:
        issues.append("repeated visual queries, headlines or camera moves reduce shot variety")

    # Typography discipline: short headlines and bounded on-screen copy.
    long_headlines = [
        index + 1 for index, scene in enumerate(scenes)
        if _word_count(str(scene.get("headline", ""))) > 8
    ]
    text_score = 100.0 - 14 * len(long_headlines)
    if long_headlines:
        issues.append(f"headline too long in scenes {long_headlines[:5]}")

    # Retention: scene count close to tree, at least one transition and CTA when requested.
    retention_score = 72.0
    if len(beats) >= 4:
        ratio = min(len(scenes), len(beats)) / max(1, max(len(scenes), len(beats)))
        retention_score = 55 + 35 * ratio
        if len(scenes) < max(3, len(beats) - 3):
            issues.append("too few scenes to complete the format story tree")
    if scenes and str(scenes[-1].get("storyRole", "")) in {b["role"] for b in beats[-2:]}:
        retention_score += 8
    cta_present = bool(_CTA_WORDS.search(" ".join([hook, narration] + headlines)))
    retention_score = min(100, retention_score)

    # Voice / alignment readiness.
    narration_words = _word_count(narration)
    voice_score = 70.0
    if narration_words >= 18:
        voice_score += 18
    if any(scene.get("sfxCue") for scene in scenes):
        voice_score += 6
    voice = playbook.get("voice", {}) if isinstance(playbook.get("voice"), dict) else {}
    if voice.get("pause"):
        voice_score += 6
    voice_score = min(100, voice_score)
    if input_mode == "brief" and narration_words < 15 and scenes:
        issues.append("narration is too short for a complete spoken story")

    # Factual caution: news/market/tutorial trees must include caveat / source discipline.
    caution_score = 82.0
    joined = " ".join([hook, narration] + [str(scene.get("subline", "")) for scene in scenes])
    if playbook.get("key") in {"news_highlight", "market_update"}:
        if _HEDGE.search(joined) or any(scene.get("sourceNote") for scene in scenes):
            caution_score += 12
        else:
            issues.append("news/market playbook needs an explicit source, timestamp or caveat")
    else:
        caution_score = 90.0
    caution_score = min(100, caution_score)
    if request_mode in {"news", "daily"} and not any(scene.get("sourceNote") for scene in scenes):
        scores_caution_note = "no explicit sourceNote; rely on verified market snapshot block"
        issues.append(scores_caution_note)

    dimensions = {
        "hook": _dimension(hook_score, f"hook={hook[:80] or 'missing'}"),
        "structure": _dimension(structure_score, f"{covered}/{len(expected_roles)} playbook beats covered"),
        "visualVariety": _dimension(variety_score, f"unique queries={len(set(queries))}/{len(queries)}, cameras={len(set(cameras))}"),
        "typography": _dimension(text_score, f"long headlines={len(long_headlines)}"),
        "retention": _dimension(retention_score, f"scenes={len(scenes)}, ctaPresent={cta_present}"),
        "voice": _dimension(voice_score, f"narration words={narration_words}"),
        "factualCaution": _dimension(caution_score, "automated plan preflight; claims still need source validation"),
    }
    weights = {
        "hook": 0.2, "structure": 0.18, "visualVariety": 0.16, "typography": 0.1,
        "retention": 0.14, "voice": 0.1, "factualCaution": 0.12,
    }
    total = sum(dimensions[key]["score"] * weight for key, weight in weights.items())
    if scenes:
        total += 3 if cta_present else 0
    score = max(0, min(100, round(total, 1)))
    approved = score >= 55 and not blocking
    return {
        "schema_version": 1,
        "reviewer": "Master Editor-in-Chief",
        "playbook": str(playbook.get("key", "")),
        "playbookTitle": str(playbook.get("title", "")),
        "approved": approved,
        "score": score,
        "threshold": 55,
        "dimensions": dimensions,
        "issues": issues,
        "blocking": blocking,
        "sceneCount": len(scenes),
    }


def approve_and_repair_storyboard(
    storyboard: dict[str, Any],
    playbook: dict[str, Any],
    narration: str = "",
    *,
    job_id: str = "",
    input_mode: str = "brief",
    request_mode: str = "standard",
) -> dict[str, Any]:
    """Apply bounded repairs, then return the approved storyboard and report."""
    repaired = copy.deepcopy(storyboard or {})
    repairs_applied: list[str] = []
    scenes = repaired.get("scenes")
    if not isinstance(scenes, list):
        scenes = []
        repaired["scenes"] = scenes
    if scenes:
        before_roles = [scene.get("storyRole") for scene in scenes]
        _apply_scenes(scenes, playbook, job_id)
        if any(scene.get("storyRole") for scene in scenes) and before_roles != [scene.get("storyRole") for scene in scenes]:
            repairs_applied.append("applied playbook beat roles, VFX, camera and transition cycle")
        # Shorten over-long headlines while keeping the spoken narration untouched.
        _LOW_VALUE = {
            "a", "an", "the", "ek", "ka", "ki", "ke", "ko", "mein", "par",
            "se", "aur", "hai", "hain", "ho", "hota", "hoti", "karta", "karti",
        }
        for scene in scenes:
            headline = str(scene.get("headline", "") or "").strip()
            words = headline.split()
            if len(words) > 8:
                shortened = " ".join(words[:7]).rstrip(" .,:;")
                scene["headline"] = shortened
                head_key = shortened.casefold()
                head_words = {
                    word for word in re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", head_key)
                    if word not in _LOW_VALUE
                }
                bullets = scene.get("bullets")
                if isinstance(bullets, list):
                    kept: list[Any] = []
                    for bullet in bullets:
                        text = str(bullet or "").strip()
                        key = text.casefold()
                        if not text or key == head_key or key in head_key or head_key in key:
                            continue
                        bullet_words = {
                            word for word in re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", key)
                            if word not in _LOW_VALUE
                        }
                        if bullet_words and head_words:
                            overlap = len(bullet_words & head_words) / len(bullet_words)
                            if overlap >= 0.6:
                                continue
                        kept.append(bullet)
                    scene["bullets"] = kept
                repairs_applied.append(f"shortened headline in scene {scenes.index(scene) + 1}")
        # Ensure unique visual queries inside this film.
        seen_queries: set[str] = set()
        camera_pool = list(playbook.get("cameraCycle") or ("zoom_in", "pan_right", "dolly_push"))
        for index, scene in enumerate(scenes):
            query = str(scene.get("visualQuery", "") or "").strip()
            key = query.casefold()
            if key and key in seen_queries:
                angle = ("macro detail", "wide establishing", "overhead layout", "low angle scale", "closeup hands", "aerial pattern")[index % 6]
                scene["visualQuery"] = f"{angle} {query}".strip()[:90]
                scene["cameraMotion"] = camera_pool[index % len(camera_pool)]
                repairs_applied.append(f"varied duplicate visual query in scene {index + 1}")
                key = scene["visualQuery"].casefold()
            if key:
                seen_queries.add(key)
        # Guarantee the opening scene carries the hook role when a tree is present.
        beats = beats_for_count(playbook, len(scenes))
        if beats:
            scenes[0]["storyRole"] = beats[0]["role"]
            scenes[0]["vfxCue"] = str(scenes[0].get("vfxCue") or beats[0]["vfx"])
            scenes[-1]["storyRole"] = beats[-1]["role"]
            scenes[-1]["vfxCue"] = str(scenes[-1].get("vfxCue") or beats[-1]["vfx"])
            repairs_applied.append("pinned opening hook and closing payoff roles")
    else:
        repairs_applied.append("no scenes available for repair")

    report = review_storyboard(
        repaired, playbook, narration, input_mode=input_mode, request_mode=request_mode
    )
    report["repairsApplied"] = repairs_applied
    report["approvedBeforeRepair"] = False if repairs_applied else report["approved"]
    report["jobId"] = str(job_id or "")
    report["planVersion"] = 2
    return {"storyboard": repaired, "approval": report}


def attach_vfx_cues(scene: dict[str, Any], playbook: dict[str, Any]) -> None:
    """Compatibility helper for callers that only need the cue fields."""
    stack = list(playbook.get("vfxStack") or ("light_sweep",))
    if not scene.get("vfxCue"):
        scene["vfxCue"] = stack[0]
