from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .visual_quality import audit_visual_plan
except ImportError:
    from visual_quality import audit_visual_plan


CRITICAL_MARKERS = (
    "Scene media is missing:",
    "Duplicate media files are reused",
    "Repeated visual queries were found:",
    "Visual grammar is too narrow:",
    "Adjacent scenes repeat the same composition",
)


def inspect_media_admission(
    video_data_path: str | Path,
    public_dir: str | Path = "public",
    *,
    allow_graphic_led: bool = False,
    video_coverage_before_fallback: float | None = None,
    footage_candidates_before_fallback: int | None = None,
) -> dict[str, Any]:
    try:
        data = json.loads(Path(video_data_path).read_text(encoding="utf-8"))
        scenes = data.get("scenes", [])
        if not isinstance(scenes, list) or not scenes:
            raise ValueError("Storyboard has no scenes.")
        plan = audit_visual_plan(scenes, public_dir)
        critical = [
            warning for warning in plan.get("warnings", [])
            if any(marker in warning for marker in CRITICAL_MARKERS)
        ]
        critical.extend(plan.get("critical_warnings") or [])
        warnings = list(plan.get("warnings", []))
        waived_video_requirement = False
        if allow_graphic_led:
            video_gate = "Real video footage coverage is below 25%"
            retained: list[str] = []
            for warning in critical:
                if warning.startswith(video_gate):
                    waived_video_requirement = True
                    warnings.append(
                        "Explicit graphic-led fallback: the 25% live-action video threshold is waived; "
                        "the film must be presented as authored motion graphics and still-image-backed, not live-action footage."
                    )
                else:
                    retained.append(warning)
            critical = retained
            if video_coverage_before_fallback is not None and video_coverage_before_fallback < 0.25:
                waived_video_requirement = True
                warnings.append(
                    "Explicit graphic-led fallback: verified video footage was below 25% "
                    f"before fallback ({video_coverage_before_fallback:.1%}); still-image plates "
                    "remain identified as images and are not represented as live footage."
                )
        critical = list(dict.fromkeys(critical))
        return {
            "passed": bool(plan.get("passed")) and not critical,
            "scene_count": len(scenes),
            "media_backed_scenes": plan.get("media_backed_scenes", 0),
            "video_backed_scenes": plan.get("video_backed_scenes", 0),
            "video_coverage": (
                round(video_coverage_before_fallback, 4)
                if video_coverage_before_fallback is not None
                else plan.get("video_coverage", 0.0)
            ),
            "footage_candidates_before_fallback": footage_candidates_before_fallback,
            "live_action_scenes": max(
                0,
                len(scenes) - int(plan.get("animated_scenes", 0)) - int(plan.get("graphic_scenes", 0)),
            ),
            "media_coverage": plan.get("media_coverage", 0.0),
            "opening_media_backed": plan.get("opening_media_backed", False),
            "video_requirement": (
                "waived_for_explicit_graphic_led_fallback"
                if waived_video_requirement else "enforced"
            ),
            "warnings": warnings,
            "critical_warnings": critical,
            "errors": plan.get("errors", []),
        }
    except (OSError, ValueError, TypeError) as error:
        return {
            "passed": False,
            "scene_count": 0,
            "media_backed_scenes": 0,
            "video_backed_scenes": 0,
            "video_coverage": 0.0,
            "live_action_scenes": 0,
            "media_coverage": 0.0,
            "opening_media_backed": False,
            "warnings": [],
            "critical_warnings": [],
            "errors": [f"Could not inspect media admission: {error}"],
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify real media admission or explicitly author motion-graphics fallback scenes.")
    parser.add_argument("--video-data", default="public/video_data.json")
    parser.add_argument("--public-dir", default="public")
    parser.add_argument("--report", default="out/media_preflight_report.json")
    parser.add_argument("--rescue-graphics", action="store_true", help="Convert only unbacked scenes into authored Remotion graphic treatments.")
    args = parser.parse_args()
    rescue = None
    if args.rescue_graphics:
        try:
            if __package__:
                from .media_graphic_rescue import rescue_unbacked_scenes
            else:
                from media_graphic_rescue import rescue_unbacked_scenes
            rescue = rescue_unbacked_scenes(args.video_data, args.public_dir)
        except (OSError, ValueError, TypeError) as error:
            print(f"Motion-graphics rescue unavailable: {error}")
    report = inspect_media_admission(
        args.video_data,
        args.public_dir,
        allow_graphic_led=bool(rescue and rescue.get("applied")),
        video_coverage_before_fallback=(
            rescue.get("video_coverage_before_fallback") if rescue else None
        ),
        footage_candidates_before_fallback=(
            rescue.get("footage_candidate_scenes_before_fallback") if rescue else None
        ),
    )
    if rescue is not None:
        report["graphic_rescue"] = rescue
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["passed"]:
        print("MEDIA PREFLIGHT BLOCKED: repair scene assets or explicitly author a motion-graphics production; do not silently render procedural cards as cinematic footage.")
        return 1
    print("MEDIA PREFLIGHT PASSED: scene assets are present and meet cinematic admission rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
