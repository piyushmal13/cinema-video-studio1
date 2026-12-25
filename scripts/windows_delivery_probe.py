"""One explicitly requested synthetic event through the existing owner inbox."""
import http.client
import json
import os
import time
from urllib.parse import urlsplit


def run():
    endpoint = urlsplit(os.environ["CINEMA_WORKER_URL"])
    if (endpoint.scheme != "https" or not endpoint.hostname or endpoint.path not in ("", "/")
            or endpoint.query or endpoint.fragment or endpoint.username or endpoint.port):
        raise ValueError("Expected Worker HTTPS origin")
    owner = int(os.environ["TELEGRAM_CHAT_ID"])
    secret = os.environ["TELEGRAM_WEBHOOK_SECRET"]
    run_id = os.environ["GITHUB_RUN_ID"]
    if not secret or owner <= 0 or not run_id.isdigit() or len(run_id) > 14:
        raise ValueError("Private delivery settings missing")
    # Distinct from Telegram update IDs. Retrying the same run retains the same job ID.
    ident = int("9" + run_id)
    cloud = os.getenv("IFX_CLOUD_TEST") == "true"
    requests = [(0, "/reel tradebook promo")] if cloud else [(-1, "/status"), (0, "/film next click")]
    for offset, text in requests:
        payload = {"update_id": ident + offset, "message": {
            "date": int(time.time()), "message_id": 1,
            "chat": {"type": "private", "id": owner},
            "from": {"id": owner, "is_bot": False, "first_name": "IFX diagnostic"},
            "text": text}}
        connection = http.client.HTTPSConnection(endpoint.hostname, timeout=35)
        try:
            connection.request("POST", "/", json.dumps(payload), {
                "Content-Type": "application/json", "X-Telegram-Bot-Api-Secret-Token": secret})
            result = connection.getresponse()
            print("Status" if offset else "Render", "HTTP", result.status, flush=True)
            if result.status != 200 or result.read(16) != b"OK":
                raise RuntimeError("Inbox rejected request")
        finally:
            connection.close()


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        raise SystemExit("Controlled test stopped (" + type(exc).__name__ + ")") from None
