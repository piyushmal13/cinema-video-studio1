"""Resolve a production request that arrives as a pushed JSON file.

The workflow can normally start only from ``workflow_dispatch`` or a Worker
``repository_dispatch``. Both need a token or the deployed Worker. A guarded
push entry point removes that dependency:

* the workflow listens to ``push`` events only for
  ``.github/production-request.json``, so no other push can start a film;
* this module validates that file (explicit marker, prompt length, format);
* the workflow feeds the result into the same ``PROMPT`` and ``FORMAT`` values
  the other triggers already use, so no production stage needs a second path.

A rejected request stops the job with one readable message instead of running a
film with an empty brief.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

REQUEST_PATH = Path(".github/production-request.json")
REQUEST_MARKER = "production"
MIN_PROMPT_CHARS = 8
MAX_PROMPT_CHARS = 3500
FORMATS = ("vertical", "landscape")


class RequestError(ValueError):
    """A request file that must not start a production."""


def _single_line(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def parse_request(text: str) -> dict[str, str]:
    """Validate request JSON and return the prompt and format it asks for."""
    try:
        payload = json.loads(text)
    except ValueError as error:
        raise RequestError(f"request file is not valid JSON: {error}") from error
    if not isinstance(payload, dict):
        raise RequestError("request file must contain one JSON object")
    if _single_line(payload.get("request", "")).casefold() != REQUEST_MARKER:
        raise RequestError('request file must set "request": "production"')
    prompt = _single_line(payload.get("prompt", ""))
    if len(prompt) < MIN_PROMPT_CHARS:
        raise RequestError(
            f"prompt must be at least {MIN_PROMPT_CHARS} characters long"
        )
    if len(prompt) > MAX_PROMPT_CHARS:
        raise RequestError(
            f"prompt must be at most {MAX_PROMPT_CHARS} characters long"
        )
    output_format = _single_line(payload.get("format", "vertical")).casefold() or "vertical"
    if output_format not in FORMATS:
        raise RequestError("format must be vertical or landscape")
    return {"prompt": prompt, "format": output_format}


def resolve(path: Path | str = REQUEST_PATH) -> dict[str, str]:
    """Read and validate the request file at ``path``."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise RequestError(f"cannot read {path}: {error}") from error
    return parse_request(text)


def main() -> int:
    event = os.environ.get("GITHUB_EVENT_NAME", "").strip()
    if event != "push":
        # Manual and Telegram triggers already supply PROMPT and FORMAT.
        print(f"Trigger is {event or 'local'}; the request file is not used.")
        return 0
    try:
        request = resolve()
    except RequestError as error:
        print(f"Production request rejected: {error}", file=sys.stderr)
        return 1
    lines = [
        f"prompt={request['prompt']}",
        f"format={request['format']}",
        "source=push_request_file",
    ]
    target = os.environ.get("GITHUB_OUTPUT", "").strip()
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    print(
        "Production request accepted: format={format}, prompt={prompt}".format(
            format=request["format"], prompt=request["prompt"][:160]
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
