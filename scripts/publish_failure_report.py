"""Publish a production stop where it can be read without a token.

GitHub serves job logs only to signed-in users and to tokens, and this studio is
operated from a workspace that holds neither. The stopped run therefore posts
its own diagnosis as a repository issue: the failed gate, its verdict and the
end of that command's output. The issue page is public, so the next reader —
human or agent — can see why the film stopped.

The step must never change the run verdict, so publishing is best effort.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

MAX_BODY_CHARS = 60_000
API_ROOT = "https://api.github.com"


def _read(path: Path, limit: int = 4000) -> str:
    try:
        return Path(path).read_text(encoding="utf-8").strip()[:limit]
    except OSError:
        return ""


def build_issue(
    *,
    reason: str,
    summary: str,
    run_id: str,
    repository: str,
    server_url: str = "https://github.com",
) -> dict[str, str]:
    """Return the issue payload for one stopped production."""
    reason = reason.strip() or "production stopped without a recorded reason"
    run_link = f"{server_url.rstrip('/')}/{repository}/actions/runs/{run_id}"
    body = [f"The run [stopped]({run_link}).", "", f"**Reason:** {reason}"]
    if summary.strip():
        body.extend(["", summary.strip()])
    body.append("")
    body.append("This issue is written by the production workflow so the stop is readable without log access.")
    return {
        "title": f"[production] stop {run_id}: {reason[:90]}",
        "body": "\n".join(body)[:MAX_BODY_CHARS],
    }


def post_issue(payload: dict[str, str], repository: str, token: str, opener=None) -> str:
    request = urllib.request.Request(
        f"{API_ROOT}/repos/{repository}/issues",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "cinema-production-diagnostics/1.0",
        },
        method="POST",
    )
    open_url = opener or urllib.request.urlopen
    with open_url(request, timeout=20) as response:
        result = json.load(response)
    return str(result.get("html_url", ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reason", default="out/failure_reason.txt")
    parser.add_argument("--report", default="out/production_orchestration_report.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    repository = os.environ.get("GITHUB_REPOSITORY", "").strip()
    run_id = os.environ.get("GITHUB_RUN_ID", "").strip()
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    server_url = os.environ.get("GITHUB_SERVER_URL", "https://github.com").strip()

    reason = _read(Path(args.reason), 2000)
    # Keep the diagnosis short: the report is large and issues have limits.
    summary = _read(Path(args.report), 3000)
    if not repository or not run_id:
        print("Failure publication skipped: GITHUB_REPOSITORY or GITHUB_RUN_ID is not set.")
        return 0

    payload = build_issue(
        reason=reason, summary="", run_id=run_id,
        repository=repository, server_url=server_url,
    )
    if summary:
        payload["body"] += "\n\n<details><summary>Orchestration report tail</summary>\n\n```json\n" + summary + "\n```\n\n</details>"
    if args.dry_run or not token:
        print("Failure publication dry run: " + json.dumps(payload)[:600])
        return 0
    try:
        url = post_issue(payload, repository, token)
        print("Failure diagnosis published: " + (url or "issue created"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        print(f"Failure publication skipped: {error}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
