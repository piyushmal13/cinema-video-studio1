#!/usr/bin/env python3
"""Finishing pass for the rendered master (free, local, safe-fallback).

Order:
1. Cinematic finish: a light FFmpeg grade with contrast, colour lift, subtle
   sharpen, shaped vignette and soft temporal grain. Enabled by default; set
   CINEMA_CINEMATIC_FINISH=0 to disable.
2. Optional RIFE / FFmpeg interpolation (CINEMA_POST_INTERPOLATE), unchanged.

When a pass fails or the tool is missing, the previous MP4 is kept untouched so
Telegram delivery never depends on an optional pass.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

if __package__:
    from .open_stack import interpolate_video
else:
    from open_stack import interpolate_video


def _ffmpeg_binary() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def cinematic_finish(video_path: str, enabled: bool = True, timeout: int = 900) -> dict:
    """Apply a subtle film finish and return a report dictionary."""
    source = Path(video_path)
    base = {
        "enabled": bool(enabled),
        "applied": False,
        "video": str(source),
        "filter": "eq=contrast=1.055:saturation=1.07:gamma=0.99,unsharp=5:5:0.35:3:3:0.0,vignette=angle=PI/7,noise=alls=2:allf=t",
    }
    if not enabled:
        base["reason"] = "disabled"
        return base
    if not source.is_file() or source.stat().st_size < 10_000:
        base["reason"] = "missing_or_tiny_input"
        return base
    ffmpeg = _ffmpeg_binary()
    if not ffmpeg:
        base["reason"] = "ffmpeg_missing"
        return base
    temporary = source.with_name(source.stem + "_cinematic" + source.suffix)
    base["attempted"] = True
    try:
        command = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
            "-vf", base["filter"],
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "copy", str(temporary),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        if result.returncode != 0:
            base["reason"] = "ffmpeg_failed"
            base["stderr"] = (result.stderr or "")[-600:]
            temporary.unlink(missing_ok=True)
            return base
        if not temporary.is_file() or temporary.stat().st_size < max(20_000, int(source.stat().st_size * 0.25)):
            base["reason"] = "invalid_output_size"
            temporary.unlink(missing_ok=True)
            return base
        probe = subprocess.run(
            [ffmpeg, "-v", "error", "-i", str(temporary), "-t", "1", "-f", "null", "-"],
            capture_output=True, text=True, timeout=120,
        )
        if probe.returncode != 0:
            base["reason"] = "output_decode_failed"
            temporary.unlink(missing_ok=True)
            return base
        os.replace(temporary, source)
        base.update({
            "applied": True,
            "output": str(source),
            "inputBytes": base.get("inputBytes"),
            "outputBytes": source.stat().st_size,
            "reason": "graded",
        })
        return base
    except Exception as error:  # pragma: no cover - defensive fallback
        temporary.unlink(missing_ok=True)
        base["reason"] = "exception"
        base["error"] = str(error)[:300]
        return base


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--report", default="out/enhancement_report.json")
    parser.add_argument("--fps", type=int, default=60)
    args = parser.parse_args()

    enabled = os.environ.get("CINEMA_CINEMATIC_FINISH", "1").casefold() not in {"0", "false", "no"}
    before_bytes = Path(args.video).stat().st_size if Path(args.video).is_file() else 0
    finish = cinematic_finish(args.video, enabled=enabled)
    finish["inputBytes"] = before_bytes
    interpolation = interpolate_video(args.video, args.fps)
    report = {
        "cinematicFinish": finish,
        "interpolation": interpolation,
        # Backward-compatible summary keys.
        "video": args.video,
        "applied": bool(finish.get("applied") or interpolation.get("applied")),
        "cinematicApplied": bool(finish.get("applied")),
        "interpolated": bool(interpolation.get("applied")),
    }
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
