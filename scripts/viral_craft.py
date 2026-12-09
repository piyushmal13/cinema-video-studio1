"""Keyframe choreography for short-form reels.

This module turns a timed storyboard into an explicit, renderer-agnostic edit
plan: named easing curves, per-property keyframes, beat-synced punches, pattern
interrupts and a loop rhyme between the last and first shot.

It encodes established short-form craft rather than copying any particular
creator's footage or layout:

* the first frame is already moving (no static title hold);
* a shot changes scale, position or information every 1.5-3 seconds;
* cuts and punches land on musical beats when beat timestamps are available;
* one deliberate pattern interrupt breaks the middle of the reel;
* captions reveal word by word on the spoken rhythm;
* the closing shot rhymes with the opening so the loop feels intentional.

Every choice is seeded by the production key, so the same brief produces a
reproducible edit but two different productions do not share a keyframe track.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any


EASINGS = (
    "easeOutCubic", "easeInOutCubic", "easeOutBack",
    "easeOutExpo", "snap", "linear",
)

# Camera grammar -> entry motion. A push arrives from slightly larger, a pull
# from slightly tighter. Static holds still get a sub-pixel settle so the first
# frame is never a frozen card.
_ENTRY_SCALE = {
    "zoom_in": 1.10,
    "zoom_out": 0.93,
    "dolly_push": 1.07,
    "pan_left": 1.04,
    "pan_right": 1.04,
    "tilt_up": 1.05,
    "tilt_down": 1.05,
    "drift_diagonal": 1.06,
    "handheld": 1.03,
    "static": 1.015,
}

# Styles derived from publicly documented short-form interruption techniques:
# framing reset, object pop-in, particle/wipe transition, whip-pan, masked
# reveal, and the deliberate half-second hold before a correction.
_INTERRUPT_STYLES = (
    "flash", "wipe", "shake", "hold", "scale_pop",
    "object_pop", "particle_wipe", "whip_pan", "masked_reveal",
)


def _hash_int(*parts: object) -> int:
    raw = "\0".join(str(part) for part in parts).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:8], 16)


def _round(value: float, digits: int = 3) -> float:
    return round(float(value), digits)


def _nearest_beat(time_sec: float, beats: list[float]) -> float | None:
    if not beats:
        return None
    return min(beats, key=lambda beat: abs(beat - time_sec))


def _keyframe(
    at_sec: float,
    prop: str,
    from_value: float,
    to_value: float,
    easing: str,
    label: str,
    duration: float = 0.3,
) -> dict[str, Any]:
    """A single tween: from ``atSec`` for ``durationSec`` using ``easing``."""
    return {
        "atSec": _round(at_sec),
        "durationSec": _round(max(0.001, duration)),
        "property": prop,
        "from": _round(from_value),
        "to": _round(to_value),
        "easing": easing if easing in EASINGS else "easeOutCubic",
        "label": label,
    }


_CAPTION_LINES = {
    "hook": (
        "Not what you expect.",
        "Look closer.",
        "Here is the real problem.",
        "This changes in three seconds.",
    ),
    "setup": (
        "That is the easy part.",
        "But the context matters.",
        "Watch what happens next.",
    ),
    "turn": (
        "Now the view changes.",
        "This is the part people miss.",
        "Same subject. Different meaning.",
    ),
    "proof": (
        "That is the evidence.",
        "See the difference.",
        "This is what actually holds up.",
    ),
    "payoff": (
        "So here is the rule.",
        "Remember this one thing.",
        "That answers the opening question.",
    ),
}


def _caption_line(role: str, seed: int) -> str:
    options = _CAPTION_LINES.get(role, _CAPTION_LINES["setup"])
    return options[seed % len(options)]


def _scene_window(scene: dict[str, Any]) -> tuple[float, float]:
    try:
        start = float(scene.get("startSec", 0.0))
        end = float(scene.get("endSec", start + 4.0))
    except (TypeError, ValueError):
        start, end = 0.0, 4.0
    if end <= start:
        end = start + 4.0
    return start, end


def _role_for(index: int, count: int) -> str:
    if index == 0:
        return "hook"
    if index == count - 1:
        return "payoff"
    position = index / max(1, count - 1)
    if position < 0.4:
        return "setup"
    if position < 0.72:
        return "turn"
    return "proof"


def build_scene_craft(
    scene: dict[str, Any],
    index: int,
    *,
    count: int,
    job_id: str,
    beats: list[float] | None = None,
    total_duration: float = 0.0,
    allow_interrupt: bool = True,
) -> dict[str, Any]:
    """Return the keyframe track and editorial role for one scene."""
    beats = list(beats or [])
    start, end = _scene_window(scene)
    duration = end - start
    role = _role_for(index, count)
    motion = str(scene.get("cameraMotion", "static"))
    seed = _hash_int(job_id, index, scene.get("headline", ""))
    easing = EASINGS[seed % len(EASINGS)]
    entry_scale = _ENTRY_SCALE.get(motion, 1.04)

    keyframes: list[dict[str, Any]] = []

    # Entry: the frame is already in motion. The hook is faster and slightly
    # more oversized so the first 2 seconds feel like a continuation.
    entry_duration = 0.30 if role == "hook" else 0.42
    keyframes.append(_keyframe(
        start, "scale",
        entry_scale if role != "hook" else entry_scale + 0.04,
        1.0,
        "easeOutBack" if role == "hook" else "easeOutCubic",
        "entry",
        duration=entry_duration,
    ))
    # No whole-scene opacity tween. A fade from zero makes the first frame of
    # every scene fully black, which the frame inspector correctly rejects and
    # which a viewer sees as a one-frame flash on every hard cut. Entry motion
    # comes from the scale overshoot above; the cut itself stays instant.

    # Sustained camera drift. Direction follows the chosen camera grammar.
    drift_x = 0.0
    drift_y = 0.0
    if motion in {"pan_left", "drift_diagonal"}:
        drift_x = -0.018
    elif motion == "pan_right":
        drift_x = 0.018
    if motion in {"tilt_up", "drift_diagonal"}:
        drift_y = -0.012
    elif motion == "tilt_down":
        drift_y = 0.012
    drift_easing = "easeInOutCubic" if motion != "handheld" else "linear"
    keyframes.append(_keyframe(
        start, "x", 0.0, drift_x, drift_easing, "camera_drift", duration=duration
    ))
    keyframes.append(_keyframe(
        start, "y", 0.0, drift_y, drift_easing, "camera_drift", duration=duration
    ))

    # Beat-synced punch. Use the closest musical beat inside the middle band;
    # if there is no beat data, fall back to the scene's midpoint.
    punch_target = start + duration * (0.45 + (seed % 20) / 100.0)
    punch_at = _nearest_beat(punch_target, beats) or punch_target
    if start + 0.3 < punch_at < end - 0.3:
        punch_scale = 1.025 + (seed % 5) * 0.005
        keyframes.append(_keyframe(
            punch_at - 0.10, "scale", 1.0, punch_scale, "snap", "punch_in", duration=0.10
        ))
        keyframes.append(_keyframe(
            punch_at, "scale", punch_scale, 1.0, "snap", "punch_out", duration=0.22
        ))

    # One deliberate pattern interrupt in the middle third of the reel.
    interrupt = None
    if allow_interrupt and 0 < index < count - 1:
        style = _INTERRUPT_STYLES[seed % len(_INTERRUPT_STYLES)]
        interrupt_at = _nearest_beat(start + duration * 0.62, beats) or (start + duration * 0.62)
        if start + 0.4 < interrupt_at < end - 0.2:
            interrupt = {
                "atSec": _round(interrupt_at),
                "style": style,
                "intensity": _round(0.5 + (seed % 4) * 0.12),
                "durationSec": 0.24 if style != "hold" else 0.16,
            }
            if style == "scale_pop":
                keyframes.append(_keyframe(
                    interrupt_at, "scale", 1.0, 1.07, "snap", "interrupt_pop", duration=0.06
                ))
                keyframes.append(_keyframe(
                    interrupt_at + 0.06, "scale", 1.07, 1.0, "easeOutCubic", "interrupt_settle", duration=0.18
                ))
            elif style == "shake":
                keyframes.append(_keyframe(
                    interrupt_at, "rotate", 0.0, -1.2, "snap", "interrupt_tilt", duration=0.06
                ))
                keyframes.append(_keyframe(
                    interrupt_at + 0.06, "rotate", -1.2, 0.0, "easeOutBack", "interrupt_settle", duration=0.18
                ))

    # Exit: a hard cut is the default; a subtle scale rise keeps the eye
    # moving into the cut instead of freezing on the last frame.
    keyframes.append(_keyframe(
        end - 0.16, "scale", 1.0, 1.012, "easeInCubic", "exit", duration=0.16
    ))

    typography_mode = "word_by_word"
    if role == "hook":
        typography_mode = "stagger_burst"
    elif role == "payoff":
        typography_mode = "resolve"
    word_hits: list[float] = []
    headline_words = str(scene.get("headline", "")).split()
    if headline_words:
        reveal_span = min(duration * 0.55, 1.4)
        for word_index in range(len(headline_words)):
            word_hits.append(_round(start + 0.10 + word_index * (reveal_span / len(headline_words))))

    return {
        "role": role,
        "easing": easing,
        "entryScale": _round(entry_scale),
        "keyframes": keyframes,
        "interrupt": interrupt,
        "typography": {
            "mode": typography_mode,
            "accentWord": seed % max(1, len(headline_words)),
            "wordHits": word_hits,
        },
        "loopRhyme": role == "payoff",
        "captionInterrupt": {
            "atSec": _round(
                (interrupt or {}).get("atSec")
                or (start + duration * 0.55)
            ),
            "durationSec": 0.85,
            "line": _caption_line(role, seed),
        },
        "shotSize": str(scene.get("shotSize", "")),
        "cameraMotion": motion,
    }


def build_edit_plan(
    scenes: list[dict[str, Any]],
    job_id: str = "",
    beats: list[float] | None = None,
    total_duration: float = 0.0,
) -> dict[str, Any]:
    """Attach a deterministic craft track to every scene in a storyboard."""
    middle = list(range(1, max(1, len(scenes) - 1)))
    interrupt_index = (
        middle[_hash_int(job_id, "interrupt", len(scenes)) % len(middle)]
        if middle else -1
    )
    plans = [
        build_scene_craft(
            scene,
            index,
            count=len(scenes),
            job_id=job_id,
            beats=beats,
            total_duration=total_duration,
            allow_interrupt=index == interrupt_index,
        )
        for index, scene in enumerate(scenes)
    ]
    # Current short-form guidance describes an "interrupt -> explain -> prove ->
    # reset" rhythm: a 20-45s reel needs a hook-window change and a middle
    # reset, not one effect at the halfway point. Keep exactly one primary
    # pattern interrupt for compatibility, and add secondary retention resets.
    duration = total_duration or max(
        (float(scene.get("endSec", 0.0)) for scene in scenes), default=0.0
    )
    fractions = (0.12, 0.42, 0.72) if duration <= 30 else (0.10, 0.34, 0.58, 0.82)
    for reset_index, fraction in enumerate(fractions):
        at_sec = duration * fraction
        if beats:
            at_sec = _nearest_beat(at_sec, beats) or at_sec
        for index, craft in enumerate(plans):
            start, end = _scene_window(scenes[index])
            if not (start + 0.25 <= at_sec < end - 0.2):
                continue
            primary = craft.get("interrupt")
            if primary and abs(float(primary["atSec"]) - at_sec) < 0.35:
                break
            resets = craft.setdefault("resets", [])
            if any(abs(float(item["atSec"]) - at_sec) < 0.4 for item in resets):
                break
            style = _INTERRUPT_STYLES[
                _hash_int(job_id, "reset", reset_index, index) % len(_INTERRUPT_STYLES)
            ]
            resets.append({
                "atSec": _round(at_sec),
                "style": style,
                "intensity": _round(0.35 + (_hash_int(job_id, "reset-i", reset_index) % 4) * 0.12),
                "durationSec": 0.18 if style != "hold" else 0.12,
            })
            break

    for scene, craft in zip(scenes, plans):
        scene["craft"] = craft
    interrupts = [
        index for index, craft in enumerate(plans) if craft.get("interrupt")
    ]
    return {
        "version": 2,
        "jobId": job_id,
        "totalDurationSec": _round(duration),
        "scenes": plans,
        "patternInterruptScenes": interrupts,
        "resetCount": sum(len(craft.get("resets", [])) for craft in plans) + len(interrupts),
        "loopRhyme": bool(plans),
    }


_KEYFRAME_PROPERTIES = ("scale", "opacity", "x", "y", "rotate")


def validate_edit_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Check an edit plan before it reaches the renderer.

    The renderer now tolerates a missing or damaged plan, but a production
    should still be told when its own keyframe data is incomplete. This returns
    a report instead of raising, so a caller can log it or repair the plan.
    """
    problems: list[str] = []
    scenes = plan.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return {"passed": False, "problems": ["edit plan has no scenes"]}
    for index, craft in enumerate(scenes):
        prefix = f"scene {index}"
        if not isinstance(craft, dict):
            problems.append(f"{prefix}: craft is not an object")
            continue
        if craft.get("role") not in {"hook", "setup", "turn", "proof", "payoff"}:
            problems.append(f"{prefix}: invalid role {craft.get('role')!r}")
        keyframes = craft.get("keyframes")
        if not isinstance(keyframes, list) or not keyframes:
            problems.append(f"{prefix}: no keyframes")
            continue
        labels = set()
        for kf_index, item in enumerate(keyframes):
            where = f"{prefix} keyframe {kf_index}"
            if not isinstance(item, dict):
                problems.append(f"{where}: not an object")
                continue
            for field in ("atSec", "durationSec", "from", "to"):
                value = item.get(field)
                if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    problems.append(f"{where}: {field} is not a finite number")
            if item.get("property") not in _KEYFRAME_PROPERTIES:
                problems.append(f"{where}: invalid property {item.get('property')!r}")
            if item.get("easing") not in EASINGS:
                problems.append(f"{where}: unknown easing {item.get('easing')!r}")
            duration = item.get("durationSec")
            if isinstance(duration, (int, float)) and float(duration) <= 0:
                problems.append(f"{where}: duration must be positive")
            at = item.get("atSec")
            if isinstance(at, (int, float)) and float(at) < 0:
                problems.append(f"{where}: negative start time")
            if item.get("property") == "opacity":
                for field in ("from", "to"):
                    value = item.get(field)
                    if isinstance(value, (int, float)) and not 0.0 <= float(value) <= 1.0:
                        problems.append(f"{where}: opacity {field} is outside 0..1")
                start_value = item.get("from")
                if isinstance(start_value, (int, float)) and float(start_value) <= 0.0:
                    problems.append(
                        f"{where}: opacity cannot start at zero; every scene opens "
                        "on a visible frame, not a black one"
                    )
            labels.add(str(item.get("label", "")))
        for required in ("entry",):
            if required not in labels:
                problems.append(f"{prefix}: missing {required} keyframe")
        typography = craft.get("typography")
        if not isinstance(typography, dict) or not typography.get("wordHits"):
            problems.append(f"{prefix}: typography has no wordHits")
        elif typography.get("mode") not in {"word_by_word", "stagger_burst", "resolve"}:
            problems.append(f"{prefix}: invalid typography mode {typography.get('mode')!r}")
    return {"passed": not problems, "problems": problems}


def keyframe_value(
    craft: dict[str, Any],
    prop: str,
    at_sec: float,
    default: float = 0.0,
) -> float:
    """Interpolate a property at ``at_sec`` using the track's named easing.

    Later tweens override earlier ones, which is what makes a punch or pattern
    interrupt take precedence over the ambient camera drift.
    """
    candidates = [
        item for item in craft.get("keyframes", [])
        if item.get("property") == prop
    ]
    if not candidates:
        return default
    candidates.sort(key=lambda item: float(item.get("atSec", 0.0)))
    value = float(candidates[0].get("from", default))
    for item in candidates:
        start = float(item.get("atSec", 0.0))
        duration = max(0.001, float(item.get("durationSec", 0.3)))
        from_value = float(item.get("from", value))
        to_value = float(item.get("to", from_value))
        if at_sec < start:
            break
        if at_sec >= start + duration:
            value = to_value
            continue
        progress = (at_sec - start) / duration
        eased = _ease(progress, str(item.get("easing", "easeOutCubic")))
        return _round(from_value + (to_value - from_value) * eased, 5)
    return _round(value, 5)


def _ease(progress: float, easing: str) -> float:
    t = min(1.0, max(0.0, progress))
    if easing == "linear":
        return t
    if easing == "snap":
        return 1.0 if t >= 0.5 else 0.0
    if easing == "easeOutCubic":
        return 1.0 - (1.0 - t) ** 3
    if easing == "easeInCubic":
        return t ** 3
    if easing == "easeInOutCubic":
        return 4 * t ** 3 if t < 0.5 else 1.0 - ((-2 * t + 2) ** 3) / 2
    if easing == "easeOutExpo":
        return 1.0 if t >= 1.0 else 1.0 - 2 ** (-10 * t)
    if easing == "easeOutBack":
        overshoot = 1.70158
        return 1.0 + (overshoot + 1) * (t - 1) ** 3 + overshoot * (t - 1) ** 2
    return 1.0 - (1.0 - t) ** 3


__all__ = [
    "EASINGS", "build_edit_plan", "build_scene_craft", "validate_edit_plan",
    "keyframe_value", "_ease",
]
