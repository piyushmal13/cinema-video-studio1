#!/usr/bin/env python3
"""Send a bounded production-stage update to the authenticated Cloudflare coordinator."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def send_direct(message: str) -> bool:
    """Fallback when the Worker callback is unreachable or still on an old build."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Direct Telegram fallback skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is not set.", file=sys.stderr)
        return False
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat_id, "text": f"🎬 {message}"[:4096]}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.load(response)
        if result.get("ok") is True:
            print("Progress sent directly to Telegram.")
            return True
        print(f"Direct Telegram fallback failed: {result}", file=sys.stderr)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        print(f"Direct Telegram fallback failed: {error}", file=sys.stderr)
    return False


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
        # Fall back to a direct Telegram message so progress is never silently
        # dropped (which would leave /status stuck on "queued").
        if not args.quiet:
            send_direct(args.message)
        return 0

    payload = json.dumps({
        "request_id": request_id,
        "stage": args.stage,
        "message": args.message[:500],
        "notify": not args.quiet,
        "run_id": os.environ.get("GITHUB_RUN_ID", "").strip(),
    }).encode("utf-8")
    request = urllib.request.Request(
        base + "/internal/progress",
        data=payload,
        headers={
            "Authorization": "Bearer " + secret,
            "Content-Type": "application/json",
            # Cloudflare rejects the default Python-urllib user agent with 403.
            "User-Agent": "cinema-telegram-progress/1.0",
        },
        method="POST",
    )
    delivered = False
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8", errors="replace")
            if response.status >= 300:
                raise RuntimeError(f"HTTP {response.status}: {body[:300]}")
            try:
                result = json.loads(body)
            except ValueError:
                result = None
            if not isinstance(result, dict) or result.get("ok") is not True:
                raise RuntimeError(f"Coordinator did not confirm progress: {body[:200]}")
            delivered = True
            print(body)
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as error:
        # Status telemetry must not make the actual film render fail.
        print(f"Progress callback warning: {error}", file=sys.stderr)

    if not delivered and not args.quiet:
        send_direct(args.message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
