"""SQLite persistence layer for ProfileForge. Standard library only."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    headline TEXT NOT NULL DEFAULT '',
    about TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'manual',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS content_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'post',
    text TEXT NOT NULL,
    published_at TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    reactions INTEGER NOT NULL DEFAULT 0,
    comments INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'manual',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'deterministic',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    finished_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    run_id TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS posts (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    run_id TEXT NOT NULL,
    format TEXT NOT NULL DEFAULT 'insight',
    hook TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL,
    hashtags TEXT NOT NULL DEFAULT '[]',
    image_prompt TEXT NOT NULL DEFAULT '',
    image_file TEXT NOT NULL DEFAULT '',
    image_png TEXT NOT NULL DEFAULT '',
    rationale TEXT NOT NULL DEFAULT '',
    critic TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'pending_approval',
    created_at TEXT NOT NULL,
    approved_at TEXT NOT NULL DEFAULT '',
    rejected_at TEXT NOT NULL DEFAULT '',
    published_at TEXT NOT NULL DEFAULT '',
    external_url TEXT NOT NULL DEFAULT '',
    publish_error TEXT NOT NULL DEFAULT '',
    publish_mode TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS agent_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    run_id TEXT NOT NULL DEFAULT '',
    agent TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_content_profile ON content_items(profile_id);
CREATE INDEX IF NOT EXISTS idx_analyses_profile ON analyses(profile_id, id);
CREATE INDEX IF NOT EXISTS idx_posts_profile ON posts(profile_id, run_id);
CREATE INDEX IF NOT EXISTS idx_logs_profile ON agent_logs(profile_id, id);
"""

POST_FIELDS = {
    "format", "hook", "body", "hashtags", "image_prompt", "image_file", "image_png",
    "rationale", "critic", "status", "approved_at", "rejected_at", "published_at",
    "external_url", "publish_error", "publish_mode",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path) -> Path:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
    return path


def fetch_all(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def fetch_one(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> dict | None:
    row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None


def insert_profile(conn: sqlite3.Connection, profile: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO profiles (id, url, name, headline, about, source, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            profile["id"], profile.get("url", ""), profile["name"], profile.get("headline", ""),
            profile.get("about", ""), profile.get("source", "manual"), now_iso(), now_iso(),
        ),
    )


def insert_content_items(conn: sqlite3.Connection, profile_id: str, items: list[dict[str, Any]]) -> None:
    created = now_iso()
    conn.executemany(
        "INSERT INTO content_items (profile_id, kind, text, published_at, url, reactions, comments, source, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                profile_id, item.get("kind", "post"), item["text"], item.get("published_at", ""),
                item.get("url", ""), int(item.get("reactions", 0)), int(item.get("comments", 0)),
                item.get("source", "manual"), created,
            )
            for item in items
        ],
    )


def get_profile(conn: sqlite3.Connection, profile_id: str) -> dict | None:
    return fetch_one(conn, "SELECT * FROM profiles WHERE id = ?", (profile_id,))


def list_profiles(conn: sqlite3.Connection) -> list[dict]:
    return fetch_all(
        conn,
        "SELECT p.id, p.url, p.name, p.headline, p.source, p.created_at,"
        " (SELECT COUNT(*) FROM content_items c WHERE c.profile_id = p.id) AS content_count,"
        " (SELECT COUNT(*) FROM posts x WHERE x.profile_id = p.id) AS post_count,"
        " (SELECT MAX(created_at) FROM runs r WHERE r.profile_id = p.id) AS last_run_at"
        " FROM profiles p ORDER BY p.created_at DESC",
    )


def get_content_items(conn: sqlite3.Connection, profile_id: str) -> list[dict]:
    return fetch_all(
        conn,
        "SELECT id, kind, text, published_at, url, reactions, comments, source"
        " FROM content_items WHERE profile_id = ? ORDER BY id ASC",
        (profile_id,),
    )


def create_run(conn: sqlite3.Connection, run_id: str, profile_id: str, mode: str) -> None:
    conn.execute(
        "INSERT INTO runs (id, profile_id, status, mode, created_at) VALUES (?, ?, 'running', ?, ?)",
        (run_id, profile_id, mode, now_iso()),
    )


def finish_run(conn: sqlite3.Connection, run_id: str, status: str, summary: str = "", mode: str | None = None) -> None:
    if mode is None:
        conn.execute("UPDATE runs SET status = ?, summary = ?, finished_at = ? WHERE id = ?", (status, summary, now_iso(), run_id))
    else:
        conn.execute(
            "UPDATE runs SET status = ?, summary = ?, mode = ?, finished_at = ? WHERE id = ?",
            (status, summary, mode, now_iso(), run_id),
        )


def latest_run(conn: sqlite3.Connection, profile_id: str) -> dict | None:
    return fetch_one(
        conn, "SELECT * FROM runs WHERE profile_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1", (profile_id,)
    )


def save_analysis(conn: sqlite3.Connection, profile_id: str, run_id: str, payload: dict) -> None:
    conn.execute(
        "INSERT INTO analyses (profile_id, run_id, payload, created_at) VALUES (?, ?, ?, ?)",
        (profile_id, run_id, json.dumps(payload, ensure_ascii=False), now_iso()),
    )


def latest_analysis(conn: sqlite3.Connection, profile_id: str) -> dict | None:
    row = fetch_one(
        conn, "SELECT payload FROM analyses WHERE profile_id = ? ORDER BY id DESC LIMIT 1", (profile_id,)
    )
    if not row:
        return None
    try:
        return json.loads(row["payload"])
    except json.JSONDecodeError:
        return None


def serialize_post(row: dict) -> dict:
    post = dict(row)
    for key, fallback in (("hashtags", []), ("critic", {})):
        raw = post.get(key)
        if isinstance(raw, str):
            try:
                post[key] = json.loads(raw)
            except json.JSONDecodeError:
                post[key] = fallback
    if not isinstance(post.get("hashtags"), list):
        post["hashtags"] = []
    if not isinstance(post.get("critic"), dict):
        post["critic"] = {}
    return post


def insert_post(conn: sqlite3.Connection, post: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO posts (id, profile_id, run_id, format, hook, body, hashtags, image_prompt, image_file, image_png,"
        " rationale, critic, status, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            post["id"], post["profile_id"], post["run_id"], post.get("format", "insight"),
            post.get("hook", ""), post["body"], json.dumps(post.get("hashtags", []), ensure_ascii=False),
            post.get("image_prompt", ""), post.get("image_file", ""), post.get("image_png", ""),
            post.get("rationale", ""), json.dumps(post.get("critic", {}), ensure_ascii=False),
            post.get("status", "pending_approval"), now_iso(),
        ),
    )


def get_post(conn: sqlite3.Connection, post_id: str) -> dict | None:
    row = fetch_one(conn, "SELECT * FROM posts WHERE id = ?", (post_id,))
    return serialize_post(row) if row else None


def list_posts(conn: sqlite3.Connection, profile_id: str, run_id: str | None = None) -> list[dict]:
    if run_id:
        rows = fetch_all(conn, "SELECT * FROM posts WHERE profile_id = ? AND run_id = ? ORDER BY created_at ASC, rowid ASC", (profile_id, run_id))
    else:
        rows = fetch_all(conn, "SELECT * FROM posts WHERE profile_id = ? ORDER BY created_at ASC, rowid ASC", (profile_id,))
    return [serialize_post(row) for row in rows]


def update_post(conn: sqlite3.Connection, post_id: str, fields: dict[str, Any]) -> None:
    clean = {key: value for key, value in fields.items() if key in POST_FIELDS}
    if not clean:
        return
    for key in ("hashtags", "critic"):
        if key in clean and not isinstance(clean[key], str):
            clean[key] = json.dumps(clean[key], ensure_ascii=False)
    assignments = ", ".join(f"{key} = ?" for key in clean)
    conn.execute(f"UPDATE posts SET {assignments} WHERE id = ?", (*clean.values(), post_id))


def add_log(conn: sqlite3.Connection, profile_id: str, run_id: str, agent: str, action: str, detail: str = "") -> None:
    conn.execute(
        "INSERT INTO agent_logs (profile_id, run_id, agent, action, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (profile_id, run_id, agent[:60], action[:120], detail[:600], now_iso()),
    )


def list_logs(conn: sqlite3.Connection, profile_id: str, limit: int = 60) -> list[dict]:
    rows = fetch_all(
        conn,
        "SELECT agent, action, detail, created_at FROM agent_logs WHERE profile_id = ? ORDER BY id DESC LIMIT ?",
        (profile_id, limit),
    )
    return list(reversed(rows))
