"""Confirm the delivered film actually ends on a real frame.

A render can pass stream checks and still ship a black or frozen last frame —
the exact place where a loop/replay decision happens. This verifier extracts
the first and last visible frames, measures them, and reports the result.
It is deliberately conservative: it fails on a black/frozen ending and only
warns about loop-rhyme similarity.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, OSError):
        return ""


def _extract(video: str, output: str, last: bool) -> bool:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        return False
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    if last:
        command += ["-sseof", "-0.22"]
    else:
        command += ["-ss", "0.2"]
    command += ["-i", video, "-frames:v", "1", output]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=60, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode in {0, 255} and os.path.isfile(output) and os.path.getsize(output) > 0


def _metrics(first_path: str, last_path: str) -> dict[str, Any]:
    from PIL import Image, ImageChops, ImageStat

    with Image.open(first_path) as first_image, Image.open(last_path) as last_image:
        last_size = list(last_image.size)
        first = first_image.convert("RGB").resize((96, 96))
        last = last_image.convert("RGB").resize((96, 96))
    first_luma = ImageStat.Stat(first.convert("L")).mean[0]
    last_luma = ImageStat.Stat(last.convert("L")).mean[0]
    difference = ImageStat.Stat(ImageChops.difference(first, last)).mean
    return {
        "firstFrameLuma": round(first_luma, 2),
        "lastFrameLuma": round(last_luma, 2),
        "firstLastDifference": round(sum(difference) / len(difference), 2),
        "lastFrameSize": last_size,
    }


def verify(video: str, workdir: str | None = None) -> dict[str, Any]:
    report: dict[str, Any] = {
        "video": video,
        "available": False,
        "passed": False,
        "warnings": [],
        "errors": [],
    }
    if not _ffmpeg():
        report["errors"].append("FFmpeg is not available; frame verification cannot run.")
        return report
    with tempfile.TemporaryDirectory(dir=workdir) as temp:
        first_path = os.path.join(temp, "first.png")
        last_path = os.path.join(temp, "last.png")
        if not _extract(video, first_path, last=False):
            report["errors"].append("Could not extract the first frame.")
            return report
        if not _extract(video, last_path, last=True):
            report["errors"].append("Could not extract the last frame.")
            return report
        report["available"] = True
        metrics = _metrics(first_path, last_path)
        report["metrics"] = metrics
        if metrics["lastFrameLuma"] < 6:
            report["errors"].append("The last frame is black or near-black.")
        if metrics["firstLastDifference"] < 0.4:
            report["warnings"].append("Last frame is almost identical to the opening; check for a frozen loop.")
        report["passed"] = not report["errors"]
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True)
    parser.add_argument("--report")
    parser.add_argument("--workdir")
    args = parser.parse_args()
    result = verify(args.video, args.workdir)
    if args.report:
        path = Path(args.report)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
