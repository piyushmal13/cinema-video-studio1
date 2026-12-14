#!/usr/bin/env python3
"""Run the QC team: one named specialist per inspection area.

Each specialist reads a real artefact (frames, streams, storyboard, OCR report)
and returns a verdict. The team passes only when every specialist passes, so a
production can never be "mostly fine" and still be delivered.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

try:
    from .frame_qa import analyze as analyze_frames
except ImportError:
    from frame_qa import analyze as analyze_frames

try:
    from .viral_craft import validate_edit_plan
except ImportError:
    from viral_craft import validate_edit_plan

try:
    from .visual_quality import inspect_audio_levels
except ImportError:
    from visual_quality import inspect_audio_levels


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, OSError):
        return ""


def _verdict(key: str, name: str, passed: bool, detail: str, metrics: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "key": key,
        "name": name,
        "status": "passed" if passed else "failed",
        "detail": detail,
        "metrics": metrics or {},
    }


def pixel_inspector(frame_report: dict[str, Any]) -> dict[str, Any]:
    analysis = frame_report.get("analysis", {})
    passed = bool(frame_report.get("passed")) and int(analysis.get("framesInspected", 0) or 0) > 0
    detail = (
        f"inspected {analysis.get('framesInspected', 0)} frames "
        f"({analysis.get('pixelsInspected', 0)} pixels at {analysis.get('width', 0)}x{analysis.get('height', 0)})"
        if passed
        else "frame inspection failed: " + "; ".join(frame_report.get("critical", [])[:3] or frame_report.get("errors", [])[:3])
    )
    return _verdict("pixel_inspector", "Frame Pixel Inspector", passed, detail, analysis)


def motion_continuity(frame_report: dict[str, Any]) -> dict[str, Any]:
    # Scenes with no rendered frames are a different defect; the pixel
    # inspector already reports them. Do not count them as "static" here.
    scenes = [
        scene for scene in frame_report.get("scenes", [])
        if isinstance(scene, dict) and int(scene.get("frames", 0) or 0) > 0
    ]
    frozen = [
        scene["index"] + 1 for scene in scenes
        if (scene.get("motionFailures") or {}).get("frozen", scene.get("longestFrozenSec", 0) > 1.0)
    ]
    static = [
        scene["index"] + 1 for scene in scenes
        if (scene.get("motionFailures") or {}).get("static", scene.get("meanMotion", 0) < 0.35)
    ]
    passed = bool(scenes) and not frozen and not static
    detail = (
        f"all {len(scenes)} scenes move; longest freeze "
        f"{max((scene.get('longestFrozenSec', 0) for scene in scenes), default=0)}s"
        if passed
        else f"frozen scenes: {frozen or 'none'}; static scenes: {static or 'none'}"
    )
    return _verdict("motion_continuity", "Motion Continuity Supervisor", passed, detail, {
        "frozenScenes": frozen,
        "staticScenes": static,
    })


def colour_supervisor(frame_report: dict[str, Any]) -> dict[str, Any]:
    scenes = [
        scene for scene in frame_report.get("scenes", [])
        if isinstance(scene, dict) and int(scene.get("frames", 0) or 0) > 0
    ]
    dark = [scene["index"] + 1 for scene in scenes if scene.get("meanLuma", 0) < 12]
    flat = [scene["index"] + 1 for scene in scenes if scene.get("meanDetail", 0) < 0.3]
    passed = bool(scenes) and not dark and not flat
    detail = (
        f"{len(scenes)} scenes within luma and detail range"
        if passed
        else f"dark scenes: {dark or 'none'}; flat scenes: {flat or 'none'}"
    )
    return _verdict("colour_supervisor", "Colour & Exposure Supervisor", passed, detail, {
        "darkScenes": dark,
        "flatScenes": flat,
    })


def typography_guardian(
    video_data: dict[str, Any],
    quality_report: dict[str, Any] | None,
) -> dict[str, Any]:
    scenes = [scene for scene in video_data.get("scenes", []) if isinstance(scene, dict)]
    problems: list[str] = []
    for index, scene in enumerate(scenes):
        headline = str(scene.get("headline", ""))
        if not headline.strip():
            problems.append(f"scene {index + 1} has no headline")
        if len(headline) > 110:
            problems.append(f"scene {index + 1} headline is {len(headline)} characters; it will crowd the safe zone")
        if len(scene.get("bullets") or []) > 4:
            problems.append(f"scene {index + 1} lists more than four bullets")
    overlap = (quality_report or {}).get("text_overlap")
    if isinstance(overlap, dict):
        if overlap.get("available") is False:
            problems.append("OCR text-overlap inspection was not available")
        elif overlap.get("passed") is not True:
            problems.append(f"{overlap.get('collision_count', 'unknown')} text collisions detected")
    else:
        problems.append("no OCR text-overlap report was supplied")
    passed = not problems
    return _verdict(
        "typography_guardian",
        "Typography & Safe-Zone Guardian",
        passed,
        "headlines, bullet counts and OCR collision report are clean" if passed else "; ".join(problems[:4]),
        {"checkedScenes": len(scenes)},
    )


def audio_engineer(video: str | Path) -> dict[str, Any]:
    ffmpeg = _ffmpeg()
    if not ffmpeg or not Path(video).is_file():
        return _verdict("audio_engineer", "Voice & Loudness Engineer", False, "video or FFmpeg unavailable")
    probe = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(video)],
        capture_output=True, text=True, timeout=60, check=False,
    )
    if "Audio:" not in probe.stderr:
        return _verdict("audio_engineer", "Voice & Loudness Engineer", False, "no audio stream in the delivered file")
    levels = inspect_audio_levels(video)
    if not levels.get("available"):
        return _verdict(
            "audio_engineer", "Voice & Loudness Engineer", False,
            str(levels.get("reason", "could not measure the delivered mix")),
        )
    def numeric_metric(value: Any) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    mean_volume = numeric_metric(levels.get("mean_volume_db"))
    max_volume = numeric_metric(levels.get("max_volume_db"))
    integrated_lufs = numeric_metric(levels.get("integrated_lufs"))
    true_peak_dbtp = numeric_metric(levels.get("true_peak_dbtp"))
    problems: list[str] = []
    if mean_volume is None:
        problems.append("could not measure loudness")
    elif mean_volume < -35:
        problems.append(f"audio is too quiet ({mean_volume} dB mean)")
    elif mean_volume > -6:
        problems.append(f"audio is too hot ({mean_volume} dB mean)")
    if max_volume is not None and max_volume >= -0.1:
        problems.append(f"audio peaks at {max_volume} dB and will clip")
    if integrated_lufs is None:
        problems.append("integrated LUFS could not be measured")
    elif not -18.0 <= integrated_lufs <= -10.0:
        problems.append(f"integrated loudness is {integrated_lufs:.1f} LUFS; target is -14 LUFS ±4 LU")
    if true_peak_dbtp is None:
        problems.append("true peak could not be measured")
    elif true_peak_dbtp > -1.0:
        problems.append(f"true peak is {true_peak_dbtp:.1f} dBTP; maximum is -1.0 dBTP")
    silence_intervals = levels.get("long_silence_intervals", 0)
    if isinstance(silence_intervals, int) and silence_intervals > 0:
        problems.append(f"the delivered mix has {silence_intervals} silent interval(s) of at least 2 seconds")
    passed = not problems
    return _verdict(
        "audio_engineer",
        "Voice & Loudness Engineer",
        passed,
        (
            f"{integrated_lufs:.1f} LUFS integrated, {true_peak_dbtp:.1f} dBTP true peak"
            if passed else "; ".join(problems)
        ),
        {
            "meanVolumeDb": mean_volume,
            "maxVolumeDb": max_volume,
            "integratedLufs": integrated_lufs,
            "truePeakDbtp": true_peak_dbtp,
        },
    )


def contract_auditor(video_data: dict[str, Any]) -> dict[str, Any]:
    scenes = [scene for scene in video_data.get("scenes", []) if isinstance(scene, dict)]
    problems: list[str] = []
    if not scenes:
        problems.append("storyboard has no scenes")
    if not video_data.get("totalDurationSec"):
        problems.append("totalDurationSec is missing")
    plan = {"scenes": [scene.get("craft", {}) for scene in scenes]}
    validation = validate_edit_plan(plan) if scenes else {"passed": False, "problems": ["no scenes"]}
    problems.extend(validation.get("problems", [])[:5])
    return _verdict(
        "contract_auditor",
        "Storyboard Contract Auditor",
        not problems,
        "scene timing, craft plan and keyframe validation passed" if not problems else "; ".join(problems[:4]),
        {"scenes": len(scenes)},
    )


SPECIALISTS: tuple[tuple[str, str], ...] = (
    ("pixel_inspector", "Frame Pixel Inspector"),
    ("motion_continuity", "Motion Continuity Supervisor"),
    ("colour_supervisor", "Colour & Exposure Supervisor"),
    ("typography_guardian", "Typography & Safe-Zone Guardian"),
    ("audio_engineer", "Voice & Loudness Engineer"),
    ("contract_auditor", "Storyboard Contract Auditor"),
)


def run_team(
    video: str | Path,
    video_data: dict[str, Any],
    *,
    quality_report: dict[str, Any] | None = None,
    frame_report: dict[str, Any] | None = None,
    width: int = 480,
    max_frames: int = 3600,
) -> dict[str, Any]:
    frames = frame_report or analyze_frames(video, video_data, width=width, max_frames=max_frames)
    checks: list[dict[str, Any]] = [
        pixel_inspector(frames),
        motion_continuity(frames),
        colour_supervisor(frames),
        typography_guardian(video_data, quality_report),
        audio_engineer(video),
        contract_auditor(video_data),
    ]
    failed = [check["key"] for check in checks if check["status"] != "passed"]
    return {
        "gate": "qc_team",
        "video": str(video),
        "specialists": len(checks),
        "checks": checks,
        "frame_analysis": frames.get("analysis", {}),
        "failed": failed,
        "passed": not failed,
    }


def _load(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--video-data", default="public/video_data.json")
    parser.add_argument("--quality-report", default="out/render_quality_report.json")
    parser.add_argument("--frame-report", default="out/frame_qa_report.json")
    parser.add_argument("--report", default="out/qc_team_report.json")
    parser.add_argument("--width", type=int, default=480)
    parser.add_argument("--max-frames", type=int, default=3600)
    args = parser.parse_args()

    video_data = _load(Path(args.video_data)) or {}
    quality_report = _load(Path(args.quality_report))
    frames = analyze_frames(args.video, video_data, width=max(64, args.width), max_frames=max(1, args.max_frames))
    frame_path = Path(args.frame_report)
    frame_path.parent.mkdir(parents=True, exist_ok=True)
    frame_path.write_text(json.dumps(frames, indent=2), encoding="utf-8")

    report = run_team(
        args.video, video_data,
        quality_report=quality_report, frame_report=frames,
        width=args.width, max_frames=args.max_frames,
    )
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "passed": report["passed"],
        "specialists": report["specialists"],
        "failed": report["failed"],
        "checks": [
            {"key": check["key"], "status": check["status"], "detail": check["detail"]}
            for check in report["checks"]
        ],
    }, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
