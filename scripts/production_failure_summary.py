"""Explain a failed production without opening the Actions log.

The orchestrator already records every gate, its verdict and the tail of the
command output that produced it. This module turns that report into one short
diagnosis, so a failure can be read from the job summary page and from the
Telegram status message instead of a 40 MB log.

It never changes the verdict: it always exits 0 and only writes text.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

MAX_TAIL_CHARS = 1200
MAX_REASON_CHARS = 600


def load_report(path: Path) -> dict:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _attempts(report: dict, stage: str) -> list[dict]:
    return [
        item for item in report.get("stages", [])
        if isinstance(item, dict) and item.get("stage") == stage
    ]


def diagnose(report: dict, max_tail: int = MAX_TAIL_CHARS) -> tuple[str, str]:
    """Return (markdown summary, one-line reason) for a production report."""
    if not report:
        return (
            "## Production gate diagnosis\n\n"
            "No orchestration report was written, so the failing stage is not "
            "recorded. Check the step before the orchestrator for the first error.\n",
            "orchestration report missing",
        )
    summary = report.get("gate_summary", {}) if isinstance(report.get("gate_summary"), dict) else {}
    gates = [gate for gate in summary.get("gates", []) if isinstance(gate, dict)]
    failed = [gate for gate in gates if not gate.get("passed")]
    passed = [str(gate.get("stage")) for gate in gates if gate.get("passed")]
    errors = [str(item) for item in report.get("errors", []) if str(item).strip()]

    lines = ["## Production gate diagnosis", ""]
    if not failed:
        lines.append("- No failed gate is recorded in the report.")
    else:
        lines.append("- Failed gates: **" + ", ".join(str(gate.get("stage")) for gate in failed) + "**")
    if passed:
        lines.append("- Passing gates: " + ", ".join(passed))
    lines.append(f"- Repairs used: {len(report.get('repairs', []))}")
    for error in errors[:3]:
        lines.append(f"- Error: {error}")

    reason_parts: list[str] = []
    for gate in failed[:2]:
        stage = str(gate.get("stage", "unknown"))
        detail = str(gate.get("detail", "")).strip() or "no detail recorded"
        lines.extend(["", f"### {stage}", "", f"Verdict: {detail}"])
        if stage not in reason_parts:
            reason_parts.append(f"{stage}: {detail}")
        attempts = _attempts(report, stage)
        if attempts:
            last = attempts[-1]
            lines.append(f"Exit code: {last.get('exitCode', 'unknown')}")
            tail = str(last.get("outputTail", "")).strip()[-max_tail:]
            if tail:
                lines.extend(["", "```text", tail, "```"])

    markdown = "\n".join(lines).rstrip() + "\n"
    reason = (" | ".join(reason_parts) or "production failed without a recorded gate")[:MAX_REASON_CHARS]
    return markdown, reason


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="out/production_orchestration_report.json")
    parser.add_argument("--reason-file", default="out/failure_reason.txt")
    args = parser.parse_args(argv)

    markdown, reason = diagnose(load_report(Path(args.report)))
    print(markdown)

    summary_file = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_file:
        try:
            with open(summary_file, "a", encoding="utf-8") as handle:
                handle.write(markdown + "\n")
        except OSError as error:
            print(f"Could not write the job summary: {error}")
    try:
        target = Path(args.reason_file)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(reason + "\n", encoding="utf-8")
    except OSError as error:
        print(f"Could not write the reason file: {error}")
    print("REASON: " + reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
