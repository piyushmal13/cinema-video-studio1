#!/usr/bin/env python3
"""Send a bounded production-stage update to the authenticated Cloudflare coordinator."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, choices=[
        "planning", "assets", "voice", "assembly", "quality", "repair", "delivery", "completed", "failed"
    ])
    parser.add_argument("--message", required=True)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    base = os.environ.get("CINEMA_WORKER_URL", "").strip().rstrip("/")
    secret = os.environ.get("PIPELINE_CALLBACK_SECRET", "").strip()
    request_id = os.environ.get("CINEMA_JOB_ID", "").strip()
    if not base or not secret or not request_id:
        print("Progress callback skipped: set CINEMA_WORKER_URL, PIPELINE_CALLBACK_SECRET and CINEMA_JOB_ID.")
        return 0

    payload = json.dumps({
        "request_id": request_id,
        "stage": args.stage,
        "message": args.message[:500],
        "notify": not args.quiet,
    }).encode("utf-8")
    request = urllib.request.Request(
        base + "/internal/progress",
        data=payload,
        headers={"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8", errors="replace")
            if response.status >= 300:
                raise RuntimeError(f"HTTP {response.status}: {body[:300]}")
            print(body)
    except (urllib.error.URLError, TimeoutError, RuntimeError) as error:
        # Status telemetry must not make the actual film render fail.
        print(f"Progress callback warning: {error}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
