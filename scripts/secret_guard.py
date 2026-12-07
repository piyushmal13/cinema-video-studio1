"""Fail CI if a provider credential is committed in source.

This does not replace GitHub secret scanning. It catches the simple but common
regression where a key is pasted into a default argument or an os.environ.get
name instead of a secret store.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


PATTERNS = (
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("xAI/Groq-style key", re.compile(r"\b(?:xai|gsk)-[0-9A-Za-z_-]{30,}")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[0-9A-Za-z]{30,}")),
    ("OpenAI key", re.compile(r"\bsk-[0-9A-Za-z_-]{32,}")),
    ("Telegram bot token", re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}")),
    ("Slack token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}")),
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)

INCLUDE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".mjs", ".yml", ".yaml", ".json", ".md"}
EXCLUDE_PARTS = {".git", "node_modules", "out", "public/media", ".cache"}


def scan(root: Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in INCLUDE_SUFFIXES:
            continue
        relative = path.relative_to(root).as_posix()
        if any(part in relative for part in EXCLUDE_PARTS):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for label, pattern in PATTERNS:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                findings.append({
                    "file": relative,
                    "line": line,
                    "type": label,
                    "fingerprint": match.group(0)[:6] + "…" + match.group(0)[-4:],
                })
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args()
    findings = scan(Path(args.root))
    if not findings:
        print("No committed credential patterns found.")
        return 0
    for item in findings:
        print(f"{item['file']}:{item['line']} {item['type']} {item['fingerprint']}")
    print(f"Found {len(findings)} possible credential(s). Use repository secrets and rotate any real key.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
