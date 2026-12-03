#!/usr/bin/env python3
"""Optional finishing pass for the rendered master (RIFE / FFmpeg interpolation).

This script is deliberately a no-op unless CINEMA_POST_INTERPOLATE is enabled.
When the optional tool is missing or fails, the original MP4 is left untouched
so Telegram delivery never depends on a GPU-only dependency.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

if __package__:
    from .open_stack import interpolate_video
else:
    from open_stack import interpolate_video


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--report", default="out/enhancement_report.json")
    parser.add_argument("--fps", type=int, default=60)
    args = parser.parse_args()

    report = interpolate_video(args.video, args.fps)
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
