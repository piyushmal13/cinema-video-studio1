#!/usr/bin/env python3
"""Apply a measured senior-editor pass to a storyboard before rendering.

The pass is intentionally conservative: it only changes optional editorial
fields and scene weights when a usable reference profile exists. It never
changes narration, source media, required scene vocabulary, or the narration
audio that was synthesized from the script.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

MAX_HEADLINE_WORDS = 7
MAX_SUBLINE_WORDS = 14


def load_profile(path: str | Path | None) -> dict[str, Any]:
    if not path:
        return {}
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _words(text: str) -> list[str]:
    return [part for part in re.split(r"\s+", str(text or "").strip()) if part]


def _tighten(text: str, limit: int) -> tuple[str, bool]:
    parts = _words(text)
    if len(parts) <= limit:
        return str(text or "").strip(), False
    return " ".join(parts[:limit]), True


def apply_edit_plan(
    scenes: list[dict[str, Any]],
    profile: dict[str, Any],
    total_duration: float,
) -> list[dict[str, Any]]:
    """Return scenes with reference-aware pacing and one-message-per-shot typography."""
    if not profile.get("available") or not scenes:
        return scenes
    cadence = profile.get("cadence") or {}
    target = float(cadence.get("average_shot_sec") or 0)
    regularity = float(cadence.get("regularity") or 0)
    current_average = float(total_duration) / max(len(scenes), 1)
    zone = ""
    notes: list[str] = []

    # A regular reference means equal beats are the edit, not the fallback.
    # Only rebalance when the storyboard is already in the same pacing family;
    # otherwise the authored weight curve is safer than forcing a match.
    if (
        target > 0
        and regularity >= 0.75
        and abs(current_average - target) / target <= 0.35
    ):
        for scene in scenes:
            scene["weight"] = 1.0
        notes.append(f"Reference cadence: {target:.2f}s regular beats")

    if cadence.get("transition_bias") == "hard_cut":
        # The measured reference is cut-driven. A profile-aware edit must set
        # the cut language explicitly instead of leaving the four-way
        # dissolve/push/wipe/flash rotation in place.
        for scene in scenes:
            scene["transitionStyle"] = "cut"
        notes.append("Reference cut language: clean hard cuts")

    average_shot = float(total_duration) / max(len(scenes), 1)
    if len(scenes) >= 4 and average_shot > 3.2:
        # A short-form hook earns attention in the first beat; it should not
        # occupy the same four-plus seconds as a mid-film explainer shot.
        first = scenes[0]
        first_weight = float(first.get("weight", 1.0) or 1.0)
        first["weight"] = min(first_weight, 0.75)
        second = scenes[1]
        second_weight = float(second.get("weight", 1.0) or 1.0)
        second["weight"] = min(second_weight, 0.9)
        notes.append("Hook and first answer tightened ahead of the body")

    typography = profile.get("typography") or {}
    if typography.get("available"):
        zone = str(typography.get("dominant_zone") or "upper_third")
        notes.append(f"Reference type zone: {zone}")

    changed_headlines = 0
    for scene in scenes:
        headline, tightened = _tighten(scene.get("headline", ""), MAX_HEADLINE_WORDS)
        if tightened:
            scene["headline"] = headline
            changed_headlines += 1
        subline, _ = _tighten(scene.get("subline", ""), MAX_SUBLINE_WORDS)
        if subline:
            scene["subline"] = subline
        if not scene.get("captionStyle"):
            scene["captionStyle"] = "documentary" if str(zone).startswith("lower") else "minimal"
        if notes:
            scene["editNote"] = " · ".join(notes)
    return scenes


def audit_edit(video_data: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """Read-only advisory report; deliberately never blocks delivery."""
    scenes = video_data.get("scenes") or []
    warnings: list[str] = []
    for index, scene in enumerate(scenes):
        words = _words(scene.get("headline", ""))
        if len(words) > MAX_HEADLINE_WORDS:
            warnings.append(f"Scene {index + 1} headline has {len(words)} words; target is {MAX_HEADLINE_WORDS}.")
        if not scene.get("mediaFile") and not scene.get("mediaFiles"):
            warnings.append(f"Scene {index + 1} has no real media asset.")
    if scenes and scenes[0].get("visualTreatment") in {"kinetic_typography", "cinema_end_frame", "minimal_kinetic"}:
        warnings.append("Opening scene is type-only; the hook needs a real visual subject.")
    previous = None
    repeats = 0
    for scene in scenes:
        treatment = scene.get("visualTreatment")
        if previous and treatment == previous:
            repeats += 1
        previous = treatment
    if repeats:
        warnings.append(f"Adjacent visual treatments repeat {repeats} times.")
    return {
        "passed": not warnings,
        "scene_count": len(scenes),
        "warnings": warnings,
        "profile_available": bool(profile.get("available")),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="video_data.json to edit or audit")
    parser.add_argument("--style", default="out/reference_style_profile.json")
    parser.add_argument("--output", default="", help="Write edited video_data here; defaults to --data")
    parser.add_argument("--audit-report", default="", help="Write an advisory audit JSON here")
    args = parser.parse_args()

    source = Path(args.data)
    try:
        video_data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as error:
        parser.error(f"Could not read --data: {error}")
    if not isinstance(video_data, dict) or not isinstance(video_data.get("scenes"), list):
        parser.error("--data must be an object with a scenes array")

    profile = load_profile(args.style)
    edited = dict(video_data)
    scenes = apply_edit_plan(list(edited["scenes"]), profile, float(edited.get("totalDurationSec") or 0))
    edited["scenes"] = scenes
    if profile.get("editor_rules"):
        edited["editorDirection"] = list(profile["editor_rules"])[:4]

    output = Path(args.output or args.data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(edited, ensure_ascii=False, indent=2), encoding="utf-8")

    report = audit_edit(edited, profile)
    if args.audit_report:
        target = Path(args.audit_report)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
