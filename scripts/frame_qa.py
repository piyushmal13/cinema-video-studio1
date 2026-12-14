#!/usr/bin/env python3
"""Inspect every rendered frame, scene by scene, before delivery.

The existing quality gate samples a few frames for text overlap. This gate is
stricter: it decodes the whole film, measures every analysed pixel of every
frame, and gives each scene a verdict.

What it checks per frame:

* mean luma, so a black or blown-out frame is found anywhere in the film;
* black-pixel ratio, so a "dark" frame is not confused with a designed dark shot;
* detail (mean gradient), so a flat, featureless frame is visible in the report;
* motion against the previous frame, so a frozen scene is caught;
* detail in the top and bottom bands, where captions and titles are cropped.

It does not judge whether a shot is beautiful. It reports measured defects and
fails only on the defects it can measure.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Iterator

if __package__:
    from .product_motion import has_product_motion
else:
    from product_motion import has_product_motion

try:
    import numpy as np
except ImportError:  # pragma: no cover - reported at runtime
    np = None  # type: ignore[assignment]


DEFAULT_THRESHOLDS: dict[str, float] = {
    "blackFrameLuma": 4.0,
    "blackFrameRatio": 0.85,
    "clippedFrameLuma": 250.0,
    "clippedFrameRatio": 0.80,
    "flatFrameStd": 3.0,
    "sceneDarkLuma": 12.0,
    "sceneMotion": 0.35,
    "frozenDelta": 0.20,
    "frozenRunSec": 1.0,
    "sceneDetail": 0.30,
}


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, OSError):
        return ""


def _probe_fps(video: str) -> float:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        return 30.0
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", video],
        capture_output=True, text=True, timeout=60, check=False,
    )
    for line in result.stderr.splitlines():
        if " fps" in line and "Stream" in line:
            for token in line.split(","):
                token = token.strip()
                if token.endswith("fps"):
                    try:
                        value = float(token.split()[0])
                    except (ValueError, IndexError):
                        continue
                    if value > 0:
                        return value
    return 30.0


def _frames(video: str, width: int) -> tuple[Iterator[Any], int, int, Any]:
    """Yield every decoded frame as an RGB array at the analysis width."""
    ffmpeg = _ffmpeg()
    probe = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", video],
        capture_output=True, text=True, timeout=60, check=False,
    )
    height = 0
    for line in probe.stderr.splitlines():
        marker = "Video:"
        if marker in line and "x" in line:
            for token in line.split(","):
                token = token.strip()
                if token.count("x") == 1 and token.split("x")[0].isdigit():
                    try:
                        source_w, source_h = (int(part) for part in token.split("x"))
                    except ValueError:
                        continue
                    if source_w > 0 and source_h > 0:
                        height = max(2, round(width * source_h / source_w / 2) * 2)
                        break
        if height:
            break
    if not height:
        height = round(width * 16 / 9 / 2) * 2
    frame_bytes = width * height * 3
    process = subprocess.Popen(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", video,
         "-vf", f"scale={width}:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )

    def generator() -> Iterator[Any]:
        assert process.stdout is not None
        while True:
            buffer = process.stdout.read(frame_bytes)
            if not buffer or len(buffer) < frame_bytes:
                break
            frame = np.frombuffer(buffer, dtype=np.uint8)
            yield frame.reshape((height, width, 3))

    return generator(), width, height, process


def _luma(frame: Any) -> Any:
    return (
        frame[:, :, 0].astype(np.float32) * 0.299
        + frame[:, :, 1].astype(np.float32) * 0.587
        + frame[:, :, 2].astype(np.float32) * 0.114
    )


def _detail(gray: Any) -> float:
    return float(
        (np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean())
    )


def _band(gray: Any, top: bool) -> Any:
    rows = max(1, round(gray.shape[0] * 0.12))
    return gray[:rows] if top else gray[-rows:]


def analyze(
    video: str | Path,
    video_data: dict[str, Any] | None = None,
    *,
    width: int = 480,
    max_frames: int = 3600,
    thresholds: dict[str, float] | None = None,
) -> dict[str, Any]:
    limits = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    report: dict[str, Any] = {
        "gate": "frame_qa",
        "video": str(video),
        "available": False,
        "passed": False,
        "thresholds": limits,
        "scenes": [],
        "critical": [],
        "warnings": [],
        "errors": [],
    }
    path = Path(video)
    if np is None:
        report["errors"].append("NumPy is required for frame inspection.")
        return report
    if not _ffmpeg():
        report["errors"].append("FFmpeg is required for frame inspection.")
        return report
    if not path.is_file():
        report["errors"].append("Video file does not exist.")
        return report

    fps = _probe_fps(str(path))
    scenes = [
        scene for scene in (video_data or {}).get("scenes", [])
        if isinstance(scene, dict)
    ]
    scene_windows = []
    for scene in scenes:
        try:
            start = float(scene.get("startSec", 0.0))
            end = float(scene.get("endSec", start))
        except (TypeError, ValueError):
            continue
        if end > start:
            scene_windows.append((start, end, scene))

    generator, analysis_width, analysis_height, process = _frames(str(path), width)
    totals = {
        "frames": 0,
        "pixels": 0,
        "meanLuma": 0.0,
        "meanMotion": 0.0,
        "meanDetail": 0.0,
    }
    black_frames: list[dict[str, Any]] = []
    clipped_frames: list[dict[str, Any]] = []
    per_scene: dict[int, dict[str, Any]] = {}
    for start, end, scene in scene_windows:
        per_scene[len(per_scene)] = {
            "index": len(per_scene),
            "startSec": round(start, 3),
            "endSec": round(end, 3),
            "frames": 0,
            "lumaSum": 0.0,
            "minLuma": 255.0,
            "maxLuma": 0.0,
            "detailSum": 0.0,
            "motionSum": 0.0,
            "motionFrames": 0,
            "minMotion": None,
            "frozenRun": 0,
            "longestFrozenSec": 0.0,
            "productMotion": has_product_motion(scene),
            "productMovingFrames": 0,
            "topBandDetail": 0.0,
            "bottomBandDetail": 0.0,
            "bandFrames": 0,
        }

    previous = None
    try:
        for index, frame in enumerate(generator):
            if index >= max_frames:
                report["warnings"].append(f"Frame limit {max_frames} reached; later frames were not inspected.")
                break
            if frame.shape[0] != analysis_height or frame.shape[1] != analysis_width:
                analysis_height, analysis_width = frame.shape[0], frame.shape[1]
            gray = _luma(frame)
            at_sec = index / fps
            mean_luma = float(gray.mean())
            black_ratio = float((gray < 8).mean())
            white_ratio = float((gray > 247).mean())
            detail = _detail(gray)
            motion = 0.0
            if previous is not None and previous.shape == gray.shape:
                motion = float(np.abs(gray - previous).mean())
            scene = _scene_for(scene_windows, at_sec)
            if scene is not None:
                bucket = per_scene[scene]
                bucket["frames"] += 1
                bucket["lumaSum"] += mean_luma
                bucket["minLuma"] = min(bucket["minLuma"], mean_luma)
                bucket["maxLuma"] = max(bucket["maxLuma"], mean_luma)
                bucket["detailSum"] += detail
                if index > 0:
                    if bucket["productMotion"] and bucket["frames"] > 1 and motion > limits["frozenDelta"] * 30 / fps:
                        bucket["productMovingFrames"] += 1
                    bucket["motionSum"] += motion
                    bucket["motionFrames"] += 1
                    bucket["minMotion"] = motion if bucket["minMotion"] is None else min(bucket["minMotion"], motion)
                    if motion <= limits["frozenDelta"]:
                        bucket["frozenRun"] += 1
                        bucket["longestFrozenSec"] = max(bucket["longestFrozenSec"], bucket["frozenRun"] / fps)
                    else:
                        bucket["frozenRun"] = 0
                bucket["topBandDetail"] += _detail(_band(gray, True))
                bucket["bottomBandDetail"] += _detail(_band(gray, False))
                bucket["bandFrames"] += 1

            totals["frames"] += 1
            totals["pixels"] += int(gray.size)
            totals["meanLuma"] += mean_luma
            totals["meanMotion"] += motion
            totals["meanDetail"] += detail

            if mean_luma < limits["blackFrameLuma"] and black_ratio > limits["blackFrameRatio"]:
                if len(black_frames) < 40:
                    black_frames.append({"frame": index, "atSec": round(at_sec, 3), "luma": round(mean_luma, 2)})
            elif mean_luma > limits["clippedFrameLuma"] and white_ratio > limits["clippedFrameRatio"]:
                if len(clipped_frames) < 40:
                    clipped_frames.append({"frame": index, "atSec": round(at_sec, 3), "luma": round(mean_luma, 2)})
            elif float(gray.std()) < limits["flatFrameStd"] and mean_luma >= limits["blackFrameLuma"]:
                if len(clipped_frames) < 40:
                    report["warnings"].append(
                        f"Flat frame with no visible structure at {at_sec:.2f}s."
                    )
            previous = gray
    finally:
        try:
            generator.close()
        except (AttributeError, ValueError, RuntimeError):
            pass
        try:
            if process.stdout:
                process.stdout.close()
            process.wait(timeout=30)
        except (OSError, subprocess.SubprocessError):
            process.kill()

    frames = max(1, totals["frames"])
    report["analysis"] = {
        "width": analysis_width,
        "height": analysis_height,
        "fps": round(fps, 3),
        "framesInspected": totals["frames"],
        "pixelsInspected": totals["pixels"],
        "meanLuma": round(totals["meanLuma"] / frames, 2),
        "meanMotion": round(totals["meanMotion"] / frames, 3),
        "meanDetail": round(totals["meanDetail"] / frames, 3),
        "sceneWindows": len(scene_windows),
    }
    if totals["frames"] == 0:
        report["errors"].append("No frames could be decoded from the video.")
        return report
    report["available"] = True

    if black_frames:
        report["critical"].append(
            f"{len(black_frames)} black frame(s) detected, first at {black_frames[0]['atSec']}s."
        )
    report["blackFrames"] = black_frames
    report["clippedFrames"] = clipped_frames
    if clipped_frames:
        report["warnings"].append(
            f"{len(clipped_frames)} frame(s) are almost fully white (flash or overexposure)."
        )

    for bucket in per_scene.values():
        frames_in_scene = bucket["frames"]
        if frames_in_scene == 0:
            bucket.update({"passed": False, "error": "scene has no rendered frames in the video"})
            report["critical"].append(f"Scene {bucket['index'] + 1} has no rendered frames.")
            report["scenes"].append(_finalise_scene(bucket, frames_in_scene))
            continue
        bucket["meanLuma"] = bucket["lumaSum"] / frames_in_scene
        bucket["meanDetail"] = bucket["detailSum"] / frames_in_scene
        bucket["meanMotion"] = (
            bucket["motionSum"] / bucket["motionFrames"] if bucket["motionFrames"] else 0.0
        )
        bucket["topBandDetail"] = bucket["topBandDetail"] / max(1, bucket["bandFrames"])
        bucket["bottomBandDetail"] = bucket["bottomBandDetail"] / max(1, bucket["bandFrames"])
        scene_errors: list[str] = []
        scene_warnings: list[str] = []
        if bucket["meanLuma"] < limits["sceneDarkLuma"]:
            scene_errors.append("scene is almost entirely dark")
        # A deliberate reading hold follows visible interface motion. Counting
        # only in-scene motion prevents a hard cut into a still from passing.
        if bucket["productMotion"]:
            static = bucket["productMovingFrames"] / fps < 0.16
            frozen_limit = max(limits["frozenRunSec"], 6.0)
        else:
            static = bucket["meanMotion"] < limits["sceneMotion"]
            frozen_limit = limits["frozenRunSec"]
        frozen = bucket["longestFrozenSec"] > frozen_limit
        bucket["motionFailures"] = {"static": static, "frozen": frozen}
        if static:
            scene_errors.append("scene shows no visible motion; the shot reads as a frozen card")
        if frozen:
            scene_errors.append(
                f"scene freezes for {bucket['longestFrozenSec']:.2f}s"
            )
        if bucket["meanDetail"] < limits["sceneDetail"]:
            scene_warnings.append("scene has very little visible detail")
        bucket["errors"] = scene_errors
        bucket["warnings"] = scene_warnings
        for message in scene_errors:
            report["critical"].append(f"Scene {bucket['index'] + 1}: {message}")
        for message in scene_warnings:
            report["warnings"].append(f"Scene {bucket['index'] + 1}: {message}")
        report["scenes"].append(_finalise_scene(bucket, frames_in_scene))

    report["critical"] = list(dict.fromkeys(report["critical"]))
    report["warnings"] = list(dict.fromkeys(report["warnings"]))
    report["passed"] = not report["critical"] and not report["errors"]
    return report


def _scene_for(windows: list[tuple[float, float, dict[str, Any]]], at_sec: float) -> int | None:
    for index, (start, end, _scene) in enumerate(windows):
        if start <= at_sec < end:
            return index
    if windows and at_sec >= windows[-1][1]:
        return len(windows) - 1
    return None


def _finalise_scene(bucket: dict[str, Any], frames_in_scene: int) -> dict[str, Any]:
    result = {
        "index": bucket["index"],
        "startSec": bucket["startSec"],
        "endSec": bucket["endSec"],
        "frames": frames_in_scene,
        "meanLuma": round(bucket.get("meanLuma", 0.0), 2),
        "minLuma": round(bucket.get("minLuma", 255.0), 2),
        "maxLuma": round(bucket.get("maxLuma", 0.0), 2),
        "meanDetail": round(bucket.get("meanDetail", 0.0), 3),
        "meanMotion": round(bucket.get("meanMotion", 0.0), 3),
        "minMotion": round(bucket["minMotion"], 3) if bucket.get("minMotion") is not None else None,
        "longestFrozenSec": round(bucket.get("longestFrozenSec", 0.0), 2),
        "motionFailures": bucket.get("motionFailures"),
        "topBandDetail": round(bucket.get("topBandDetail", 0.0), 3),
        "bottomBandDetail": round(bucket.get("bottomBandDetail", 0.0), 3),
        "errors": bucket.get("errors", []) or ([bucket["error"]] if bucket.get("error") else []),
        "warnings": bucket.get("warnings", []),
    }
    result["passed"] = not result["errors"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--video-data", default="public/video_data.json")
    parser.add_argument("--report", default="out/frame_qa_report.json")
    parser.add_argument("--width", type=int, default=480,
                        help="Analysis width in pixels; every pixel of this decode is measured.")
    parser.add_argument("--max-frames", type=int, default=3600)
    args = parser.parse_args()

    video_data: dict[str, Any] = {}
    try:
        video_data = json.loads(Path(args.video_data).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        video_data = {}
    report = analyze(args.video, video_data, width=max(64, args.width), max_frames=max(1, args.max_frames))
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = {
        "passed": report["passed"],
        "frames": report.get("analysis", {}).get("framesInspected"),
        "scenes": len(report.get("scenes", [])),
        "critical": report["critical"][:8],
        "warnings": report["warnings"][:8],
    }
    print(json.dumps(summary, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
