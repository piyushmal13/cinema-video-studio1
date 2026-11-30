#!/usr/bin/env python3
"""Read-only Telegram and Worker diagnostics. Never prints the bot token."""
from __future__ import annotations

import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def telegram_api(token: str, method: str, attempts: int = 3) -> dict:
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        headers={"User-Agent": "cinema-telegram-doctor/1.0"},
    )
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urlopen(request, timeout=20) as response:
                payload = json.load(response)
            if not payload.get("ok"):
                raise RuntimeError(
                    f"Telegram {method} failed: {payload.get('description', 'unknown error')}"
                )
            return payload["result"]
        except HTTPError as error:
            if error.code < 500 and error.code != 429:
                raise
            last_error = error
        except (URLError, TimeoutError, OSError) as error:
            last_error = error
        if attempt < attempts:
            time.sleep(2 * attempt)
    assert last_error is not None
    raise last_error


def origin_of(url: str) -> str:
    if not url:
        return ""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}" if parts.scheme and parts.netloc else ""


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN is not set.", file=sys.stderr)
        return 2

    try:
        me = telegram_api(token, "getMe")
        webhook = telegram_api(token, "getWebhookInfo")
    except (HTTPError, URLError, RuntimeError, ValueError) as error:
        print(f"Telegram API check failed: {error}", file=sys.stderr)
        return 1

    webhook_url = str(webhook.get("url") or "")
    report = {
        "bot_username": me.get("username"),
        "bot_id": me.get("id"),
        "webhook_configured": bool(webhook_url),
        "webhook_origin": origin_of(webhook_url),
        "webhook_path_present": bool(urlsplit(webhook_url).path.strip("/")),
        "pending_update_count": webhook.get("pending_update_count", 0),
        "last_error_date": webhook.get("last_error_date"),
        "last_error_message": webhook.get("last_error_message"),
        "max_connections": webhook.get("max_connections"),
        "allowed_updates": webhook.get("allowed_updates"),
    }

    worker_url = os.environ.get("CINEMA_WORKER_URL", "").strip().rstrip("/")
    if worker_url:
        try:
            health_request = Request(
                f"{worker_url}/healthz",
                headers={"User-Agent": "cinema-telegram-doctor/1.0"},
            )
            with urlopen(health_request, timeout=20) as response:
                status = response.status
                raw_body = response.read().decode("utf-8", errors="replace")
            report["worker_health_http_status"] = status
            try:
                report["worker_health"] = json.loads(raw_body)
            except ValueError:
                report["worker_health"] = {
                    "error": "non-JSON health response",
                    "body": raw_body[:200],
                }
        except HTTPError as error:
            report["worker_health_http_status"] = error.code
            try:
                report["worker_health"] = json.load(error)
            except (ValueError, OSError):
                report["worker_health"] = {"error": "non-JSON health response"}
        except (URLError, ValueError) as error:
            report["worker_health_http_status"] = None
            report["worker_health"] = {"error": str(error)}
    else:
        report["worker_health"] = "skipped: CINEMA_WORKER_URL is not configured"

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
