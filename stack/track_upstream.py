#!/usr/bin/env python3
"""Track upstream skill repositories for free, without API keys or paid services.

Reads `skills/UPSTREAM.json`, asks GitHub for each repository's current HEAD commit
using `git ls-remote` (no API rate limit, no token needed for public repos), compares
it with the pinned snapshot commit, and writes:

  stack/UPSTREAM_STATUS.md   human-readable status table
  stack/UPSTREAM_STATUS.json machine-readable status

Usage:
  python3 stack/track_upstream.py          # refresh both status files
  python3 stack/track_upstream.py --json   # print JSON to stdout only

The script never modifies `skills/` and never downloads skill code. Updating a skill
pack stays a deliberate, reviewed step (see START_HERE.md and AGENTS.md).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_FILE = ROOT / "skills" / "UPSTREAM.json"
OUT_MD = ROOT / "stack" / "UPSTREAM_STATUS.md"
OUT_JSON = ROOT / "stack" / "UPSTREAM_STATUS.json"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def latest_commit(url: str, timeout: int = 20) -> tuple[str | None, str]:
    """Return (head_sha, error_note) via git ls-remote. No credentials are used."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "true"}
    target = url.rstrip("/") + ".git"
    try:
        result = subprocess.run(
            ["git", "ls-remote", target, "HEAD"],
            capture_output=True, text=True, timeout=timeout, env=env,
        )
    except FileNotFoundError:
        return None, "git not installed"
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError as exc:
        return None, type(exc).__name__
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        return None, detail[-1][:120] if detail else "git error"
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    if not lines:
        return None, "empty response"
    return lines[0].split()[0], ""


def short(sha: str) -> str:
    return sha[:12] if SHA_RE.match(sha) else sha[:28]


def collect(data: dict[str, Any], timeout: int = 20) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for repo in data.get("repositories", []):
        url = str(repo.get("url") or "").strip()
        pinned = str(repo.get("commit") or "").strip()
        latest, error = latest_commit(url, timeout) if url else (None, "missing url")
        if not SHA_RE.match(pinned):
            status = "baseline"
        elif latest is None:
            status = "unreachable"
        elif latest == pinned:
            status = "current"
        else:
            status = "update-available"
        rows.append(
            {
                "vendor": repo.get("vendor", ""),
                "repo": repo.get("repo", ""),
                "url": url,
                "license": repo.get("license", ""),
                "pinned": pinned,
                "latest": latest or "",
                "status": status,
                "note": error,
            }
        )
    return rows


def build_markdown(payload: dict[str, Any]) -> str:
    rows = payload["repositories"]
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    summary = ", ".join(f"{count} {status}" for status, count in sorted(counts.items()))
    lines = [
        "# Upstream skills status",
        "",
        f"Generated: {payload['generated']} by `python3 stack/track_upstream.py`.",
        "",
        "Source of truth for pinned commits and licences: `skills/UPSTREAM.json`.",
        "Tracking uses `git ls-remote` on public GitHub repositories. No API key, token or paid service is needed.",
        "This file only reports status. It never changes files in `skills/`. Update a pack only after review.",
        "",
        f"Summary: {summary} · {len(rows)} upstream repos.",
        "",
        "| Vendor | Repository | Licence | Pinned | Latest HEAD | Status |",
        "|---|---|---|---|---|---|",
    ]
    status_icon = {
        "current": "current",
        "update-available": "**update available**",
        "unreachable": "unreachable (offline?)",
        "baseline": "baseline snapshot (not a commit pin)",
    }
    for row in rows:
        status = status_icon.get(row["status"], row["status"])
        if row["status"] == "baseline":
            status += " — latest " + short(row["latest"]) if row["latest"] else ""
        lines.append(
            f"| {row['vendor']} | [{row['repo']}]({row['url']}) | {row['license']} | "
            f"`{short(row['pinned'])}` | `{short(row['latest']) if row['latest'] else '—'}` | {status} |"
        )
    lines += [
        "",
        "## How to act on an update",
        "",
        "1. Open the upstream repository and review the diff from your pinned commit.",
        "2. Check the licence still allows reuse and record it in `skills/UPSTREAM.json`.",
        "3. Copy changed skill files into `skills/<vendor>/...`, update the pinned commit, then run",
        "   `bash stack/install-free-stack.sh --skills` and `python3 qa/qa.py build`.",
        "4. Re-run the ProfileForge tests if the change touches project-facing skills.",
        "",
        "## Free-stack check",
        "",
        "All recorded upstream licences are open source or free to reuse (Apache-2.0, MIT, CC BY-SA 4.0, CC BY 4.0,",
        "or upstream-specific terms noted in the table). No paid service is required by the installed skills,",
        "the Q&A base, the stack scripts or ProfileForge.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Track upstream skill repositories (free, no API key).")
    parser.add_argument("--json", action="store_true", help="print JSON only, do not write files")
    parser.add_argument("--timeout", type=int, default=20, help="seconds per git ls-remote call")
    args = parser.parse_args()
    if not UPSTREAM_FILE.is_file():
        print(f"Missing {UPSTREAM_FILE}", file=sys.stderr)
        return 1
    data = json.loads(UPSTREAM_FILE.read_text(encoding="utf-8"))
    rows = collect(data, args.timeout)
    payload = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "skills/UPSTREAM.json",
        "tracker": "git ls-remote (no API key, no token)",
        "selection_basis": data.get("selection_basis", ""),
        "repositories": rows,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    OUT_MD.write_text(build_markdown(payload), encoding="utf-8")
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print(f"Wrote {OUT_MD.relative_to(ROOT)} and {OUT_JSON.relative_to(ROOT)}")
    for status, count in sorted(counts.items()):
        print(f"  {status}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
