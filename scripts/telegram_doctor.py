#!/usr/bin/env python3
"""Read-only Telegram and Worker diagnostics. Never prints the bot token."""
from __future__ import annotations

import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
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


def health_summary(body: bytes) -> dict:
    """Only publish known states in the public Actions log."""
    try:
        data = json.loads(body)
    except ValueError:
        return {"error": "invalid response"}
    if not isinstance(data, dict):
        return {"error": "invalid response"}
    return {"ready": data.get("status") == "ready",
            "windows_only": data.get("production") == "windows-only",
            "queue_configured": data.get("job_store_configured") is True}


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN is not set.", file=sys.stderr)
        return 2

    try:
        telegram_api(token, "getMe")
        webhook = telegram_api(token, "getWebhookInfo")
    except (HTTPError, URLError, RuntimeError, ValueError) as error:
        print(f"Telegram API check failed ({type(error).__name__})", file=sys.stderr)
        return 1

    webhook_url = str(webhook.get("url") or "")
    report = {
        "webhook_configured": bool(webhook_url),
        "pending_update_count": webhook.get("pending_update_count", 0),
        "last_error_date": webhook.get("last_error_date"),
        "has_delivery_error": bool(webhook.get("last_error_message")),
        "max_connections": webhook.get("max_connections"),
        "allows_messages": not webhook.get("allowed_updates") or "message" in webhook["allowed_updates"],
    }

    worker_url = os.environ.get("CINEMA_WORKER_URL", "").strip().rstrip("/")
    if worker_url:
        report["webhook_matches_worker"] = webhook_url.rstrip("/") == worker_url
        try:
            health_request = Request(
                f"{worker_url}/healthz",
                headers={"User-Agent": "cinema-telegram-doctor/1.0"},
            )
            with urlopen(health_request, timeout=20) as response:
                report["worker_health_http_status"] = response.status
                report["worker_health"] = health_summary(response.read(65536))
        except HTTPError as error:
            report["worker_health_http_status"] = error.code
            report["worker_health"] = health_summary(error.read(65536))
        except (URLError, ValueError, OSError) as error:
            report["worker_health_http_status"] = None
            report["worker_health"] = {"error": type(error).__name__}
    else:
        report["worker_health"] = "skipped: CINEMA_WORKER_URL is not configured"

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
