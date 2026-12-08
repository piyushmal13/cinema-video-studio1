"""Render the Remotion master in the requested aspect ratio."""
from __future__ import annotations
import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("vertical", "landscape"), default="vertical")
    parser.add_argument("--concurrency", default="")
    args = parser.parse_args()
    script = "build:landscape" if args.format == "landscape" else "build"
    command = ["npm", "run", script]
    if args.concurrency:
        command += ["--", f"--concurrency={args.concurrency}"]
    result = subprocess.run(command, check=False)
    if result.returncode:
        return result.returncode
    if args.format == "landscape":
        source = Path("out/final_16x9.mp4")
        target = Path("out/final.mp4")
        if not source.is_file() or source.stat().st_size < 100_000:
            print("Landscape render did not produce a valid master.", file=sys.stderr)
            return 1
        shutil.move(str(source), str(target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
