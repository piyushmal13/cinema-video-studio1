"""Report the actual failed GitHub Actions job/step to Telegram.

Uses the built-in GITHUB_TOKEN read scope. Never prints tokens, response headers,
or environment values. Notification failure is non-fatal to the completed run.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request


def failed_steps(payload: dict) -> list[str]:
    failures: list[str] = []
    for job in payload.get("jobs", []):
        if not isinstance(job, dict):
            continue
        conclusion = str(job.get("conclusion") or "").casefold()
        if conclusion not in {"failure", "timed_out", "cancelled", "action_required"}:
            continue
        job_name = str(job.get("name") or "unknown job")
        failed = [
            str(step.get("name") or "unnamed step")
            for step in (job.get("steps") or [])
            if isinstance(step, dict)
            and str(step.get("conclusion") or "").casefold() in {"failure", "timed_out", "cancelled"}
        ]
        if failed:
            failures.extend(f"{job_name} → {name}" for name in failed[:5])
        else:
            failures.append(f"{job_name} ({conclusion})")
    return failures[:12]


def _request(url: str, *, token: str = "", payload: dict | None = None) -> dict:
    headers = {"User-Agent": "cinema-failure-diagnostics/1.0"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(request, timeout=15) as response:
        body = response.read().decode("utf-8", errors="replace")
    try:
        parsed = json.loads(body)
        return parsed if isinstance(parsed, dict) else {}
    except ValueError:
        return {}


def main() -> int:
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    run_id = os.environ.get("GITHUB_RUN_ID", "").strip()
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    bot_token = os.environ.get("BOT_TOKEN", "").strip()
    chat_id = os.environ.get("CHAT_ID", "").strip()
    run_url = os.environ.get("RUN_URL", "").strip()
    worker = os.environ.get("WORKER_URL", "").strip().rstrip("/")
    callback_secret = os.environ.get("CALLBACK_SECRET", "").strip()
    failures: list[str] = []
    if repo and run_id and token:
        try:
            payload = _request(
                f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100",
                token=token,
            )
            failures = failed_steps(payload)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            print(f"Could not inspect Actions failure details: {type(error).__name__}", file=sys.stderr)
    detail = "\n".join(f"• {item}" for item in failures) or "GitHub Actions did not expose a failed step; inspect the run summary."
    message = ("Production failed.\n" + detail + (f"\nRun: {run_url}" if run_url else ""))[:3500]
    if worker and callback_secret and run_id:
        request_id = os.environ.get("JOB_ID", run_id).strip()
        try:
            _request(
                worker + "/internal/progress",
                payload={"request_id": request_id, "stage": "failed", "message": message[:500], "notify": True},
                token=callback_secret, 
            )
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            print(f"Worker failure callback unavailable: {type(error).__name__}", file=sys.stderr)
    if bot_token and chat_id:
        try:
            _request(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                payload={"chat_id": chat_id, "text": "🎬 " + message},
            )
            print("Failure diagnostics sent to Telegram.")
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            print(f"Telegram failure notification unavailable: {type(error).__name__}", file=sys.stderr)
    else:
        print("Direct Telegram failure notification skipped: credentials unavailable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
