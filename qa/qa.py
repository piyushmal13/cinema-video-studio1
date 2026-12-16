#!/usr/bin/env python3
"""Question-and-answer knowledge base grouped by field. Standard library only."""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

QA_DIR = Path(__file__).resolve().parent
FIELDS_FILE = QA_DIR / "fields.json"
DATA_FILE = QA_DIR / "data.js"
REQUIRED = ("field", "question", "answer", "status", "updated")


def load_fields() -> list[dict]:
    data = json.loads(FIELDS_FILE.read_text(encoding="utf-8"))
    fields = data.get("fields", [])
    if not fields:
        raise ValueError("fields.json has no fields")
    return fields


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        raise ValueError("missing frontmatter (file must start with ---)")
    end = text.find("\n---", 3)
    if end == -1:
        raise ValueError("frontmatter is not closed with ---")
    data: dict = {}
    for raw in text[3:end].splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"invalid frontmatter line: {raw!r}")
        key, value = line.split(":", 1)
        value = value.strip()
        if value.startswith("[") or value.startswith('"'):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError(f"bad value for {key}: {exc}") from exc
        data[key.strip()] = value
    return data, text[end + 4 :].strip()


def load_entries() -> tuple[list[dict], list[str]]:
    fields = {f["id"]: f for f in load_fields()}
    entries: list[dict] = []
    errors: list[str] = []
    for path in sorted(QA_DIR.glob("*/*.md")):
        if path.name.lower() == "readme.md":
            continue
        rel = path.relative_to(QA_DIR).as_posix()
        try:
            meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
            missing = [k for k in REQUIRED if not str(meta.get(k, "")).strip()]
            if missing:
                raise ValueError("missing required keys: " + ", ".join(missing))
            if meta["field"] not in fields:
                raise ValueError(f"unknown field {meta['field']!r}")
            if meta["field"] != path.parent.name:
                raise ValueError(f"field {meta['field']!r} does not match folder {path.parent.name!r}")
            for key in ("tags", "sources"):
                value = meta.get(key, [])
                if isinstance(value, str):
                    value = [v.strip() for v in value.split(",") if v.strip()]
                if not isinstance(value, list):
                    raise ValueError(f"{key} must be a list")
                meta[key] = [str(v) for v in value]
            meta["slug"] = path.stem
            meta["file"] = rel
            meta["details"] = body
            entries.append(meta)
        except Exception as exc:  # noqa: BLE001 - report every bad entry
            errors.append(f"{rel}: {exc}")
    entries.sort(key=lambda e: (fields[e["field"]]["name"].lower(), e["question"].lower()))
    return entries, errors


def build() -> int:
    fields = load_fields()
    entries, errors = load_entries()
    if errors:
        for err in errors:
            print("INVALID " + err, file=sys.stderr)
        return 1
    payload = {
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fields": fields,
        "entries": entries,
    }
    js = "window.QA_DATA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n"
    DATA_FILE.write_text(js, encoding="utf-8")
    counts = {f["id"]: 0 for f in fields}
    for entry in entries:
        counts[entry["field"]] += 1
    print(f"Built {DATA_FILE.name}: {len(entries)} entries in {len(fields)} fields")
    for f in fields:
        print(f"  {f['id']}: {counts[f['id']]}")
    return 0


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60].strip("-") or "question"


def cmd_add(args: argparse.Namespace) -> int:
    fields = {f["id"] for f in load_fields()}
    if args.field not in fields:
        print(f"Unknown field {args.field!r}. Valid fields: {', '.join(sorted(fields))}", file=sys.stderr)
        return 1
    folder = QA_DIR / args.field
    folder.mkdir(parents=True, exist_ok=True)
    base = slugify(args.slug or args.question)
    slug = base
    counter = 2
    while (folder / f"{slug}.md").exists():
        slug = f"{base}-{counter}"
        counter += 1
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    sources = args.source or []
    today = datetime.date.today().isoformat()
    lines = [
        "---",
        f"field: {json.dumps(args.field)}",
        f"question: {json.dumps(args.question, ensure_ascii=False)}",
        f"answer: {json.dumps(args.answer, ensure_ascii=False)}",
        f"tags: {json.dumps(tags, ensure_ascii=False)}",
        f"sources: {json.dumps(sources, ensure_ascii=False)}",
        f"status: {json.dumps(args.status)}",
        f"updated: {json.dumps(today)}",
        "---",
        "",
        "## Details",
        "",
        args.details.strip() if args.details else "Add notes, commands or caveats here.",
        "",
    ]
    path = folder / f"{slug}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {path.relative_to(QA_DIR.parent)}")
    return build()


def cmd_find(args: argparse.Namespace) -> int:
    entries, errors = load_entries()
    if errors:
        for err in errors:
            print("INVALID " + err, file=sys.stderr)
        return 1
    needle = args.query.casefold()
    matches = []
    for entry in entries:
        haystack = " ".join(
            [entry["field"], entry["question"], entry["answer"], " ".join(entry["tags"]), entry["details"]]
        ).casefold()
        if needle in haystack:
            matches.append(entry)
    if not matches:
        print(f"No match for {args.query!r}")
        return 0
    for entry in matches:
        print(f"[{entry['field']}] {entry['question']}")
        print(f"  -> {entry['answer']}")
        if entry["sources"]:
            print("  sources: " + ", ".join(entry["sources"]))
        print(f"  file: qa/{entry['file']}")
    print(f"{len(matches)} match(es)")
    return 0


def cmd_fields(_: argparse.Namespace) -> int:
    entries, _ = load_entries()
    counts = {f["id"]: 0 for f in load_fields()}
    for entry in entries:
        counts[entry["field"]] += 1
    for f in load_fields():
        print(f"{f['id']}: {counts[f['id']]}  {f['name']} — {f['description']}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    if build() != 0:
        return 1
    handler = partial(SimpleHTTPRequestHandler, directory=str(QA_DIR))
    server = ThreadingHTTPServer(("0.0.0.0", args.port), handler)
    print(f"Serving Q&A viewer at http://localhost:{args.port}/ (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped")
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="validate entries and write data.js")
    p_build.set_defaults(func=lambda _: build())

    p_add = sub.add_parser("add", help="add a new question and answer")
    p_add.add_argument("--field", required=True)
    p_add.add_argument("--question", required=True)
    p_add.add_argument("--answer", required=True)
    p_add.add_argument("--tags", default="")
    p_add.add_argument("--source", action="append", default=[])
    p_add.add_argument("--details", default="")
    p_add.add_argument("--slug", default="")
    p_add.add_argument("--status", default="answered", choices=["answered", "open"])
    p_add.set_defaults(func=cmd_add)

    p_find = sub.add_parser("find", help="search entries")
    p_find.add_argument("query")
    p_find.set_defaults(func=cmd_find)

    p_fields = sub.add_parser("fields", help="list fields and counts")
    p_fields.set_defaults(func=cmd_fields)

    p_serve = sub.add_parser("serve", help="serve the viewer locally")
    p_serve.add_argument("--port", type=int, default=8000)
    p_serve.set_defaults(func=cmd_serve)

    args = parser.parse_args()
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
