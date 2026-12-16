"""SQLite persistence layer for ProfileForge v2 with versioned migrations."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA_VERSION = 2

SCHEMA_V1 = """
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

V2_TABLES = """
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    post_id TEXT NOT NULL,
    action TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_feedback_profile ON feedback(profile_id, id);

CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL DEFAULT '',
    run_id TEXT NOT NULL DEFAULT '',
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    purpose TEXT NOT NULL DEFAULT 'generic',
    status TEXT NOT NULL,
    cached INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    prompt_chars INTEGER NOT NULL DEFAULT 0,
    response_chars INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_llm_calls_profile ON llm_calls(profile_id, run_id);
CREATE INDEX IF NOT EXISTS idx_llm_calls_created ON llm_calls(created_at);

CREATE TABLE IF NOT EXISTS llm_cache (
    cache_key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    response TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS publish_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id TEXT NOT NULL,
    profile_id TEXT NOT NULL,
    attempt INTEGER NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_publish_attempts_post ON publish_attempts(post_id, id);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL DEFAULT '',
    run_id TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL,
    payload TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_profile ON events(profile_id, id);
"""

V2_POST_COLUMNS = [
    ("critic_rounds", "INTEGER NOT NULL DEFAULT 0"),
    ("revision_count", "INTEGER NOT NULL DEFAULT 0"),
    ("grounding", "TEXT NOT NULL DEFAULT '{}'"),
    ("provenance", "TEXT NOT NULL DEFAULT '{}'"),
    ("similarity", "REAL NOT NULL DEFAULT 0"),
]

POST_FIELDS = {
    "format", "hook", "body", "hashtags", "image_prompt", "image_file", "image_png",
    "rationale", "critic", "grounding", "provenance", "similarity", "critic_rounds",
    "revision_count", "status", "approved_at", "rejected_at", "published_at",
    "external_url", "publish_error", "publish_mode",
}
JSON_POST_FIELDS = ("hashtags", "critic", "grounding", "provenance")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _migration_v2(conn: sqlite3.Connection) -> None:
    for column, definition in V2_POST_COLUMNS:
        _ensure_column(conn, "posts", column, definition)
    conn.executescript(V2_TABLES)


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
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
        current = int(conn.execute("PRAGMA user_version").fetchone()[0])
        if current < 1:
            conn.executescript(SCHEMA_V1)
            conn.execute("PRAGMA user_version = 1")
            current = 1
        if current < 2:
            _migration_v2(conn)
            conn.execute("PRAGMA user_version = 2")
        conn.commit()
    finally:
        conn.close()
    return path


def schema_version(db_path: str | Path) -> int:
    conn = connect(db_path)
    try:
        return int(conn.execute("PRAGMA user_version").fetchone()[0])
    finally:
        conn.close()


def fetch_all(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def fetch_one(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> dict | None:
    row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------- profiles/content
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


# ---------------------------------------------------------------- runs/analyses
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
    row = fetch_one(conn, "SELECT payload FROM analyses WHERE profile_id = ? ORDER BY id DESC LIMIT 1", (profile_id,))
    if not row:
        return None
    try:
        return json.loads(row["payload"])
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------- posts
def serialize_post(row: dict) -> dict:
    post = dict(row)
    for key, fallback in (("hashtags", []), ("critic", {}), ("grounding", {}), ("provenance", {})):
        raw = post.get(key)
        if isinstance(raw, str):
            try:
                post[key] = json.loads(raw)
            except json.JSONDecodeError:
                post[key] = fallback
        if not isinstance(post.get(key), type(fallback)):
            post[key] = fallback
    post.setdefault("critic_rounds", 0)
    post.setdefault("revision_count", 0)
    post.setdefault("similarity", 0.0)
    return post


def insert_post(conn: sqlite3.Connection, post: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO posts (id, profile_id, run_id, format, hook, body, hashtags, image_prompt, image_file, image_png,"
        " rationale, critic, grounding, provenance, similarity, critic_rounds, revision_count, status, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            post["id"], post["profile_id"], post["run_id"], post.get("format", "insight"),
            post.get("hook", ""), post["body"], json.dumps(post.get("hashtags", []), ensure_ascii=False),
            post.get("image_prompt", ""), post.get("image_file", ""), post.get("image_png", ""),
            post.get("rationale", ""), json.dumps(post.get("critic", {}), ensure_ascii=False),
            json.dumps(post.get("grounding", {}), ensure_ascii=False),
            json.dumps(post.get("provenance", {}), ensure_ascii=False),
            float(post.get("similarity", 0.0)), int(post.get("critic_rounds", 0)), int(post.get("revision_count", 0)),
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
    for key in JSON_POST_FIELDS:
        if key in clean and not isinstance(clean[key], str):
            clean[key] = json.dumps(clean[key], ensure_ascii=False)
    assignments = ", ".join(f"{key} = ?" for key in clean)
    conn.execute(f"UPDATE posts SET {assignments} WHERE id = ?", (*clean.values(), post_id))


# ---------------------------------------------------------------- logs/events
def add_log(conn: sqlite3.Connection, profile_id: str, run_id: str, agent: str, action: str, detail: str = "") -> None:
    conn.execute(
        "INSERT INTO agent_logs (profile_id, run_id, agent, action, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (profile_id, run_id, agent[:60], action[:160], detail[:800], now_iso()),
    )


def list_logs(conn: sqlite3.Connection, profile_id: str, limit: int = 60) -> list[dict]:
    rows = fetch_all(
        conn, "SELECT agent, action, detail, created_at FROM agent_logs WHERE profile_id = ? ORDER BY id DESC LIMIT ?",
        (profile_id, limit),
    )
    return list(reversed(rows))


def record_event(conn: sqlite3.Connection, profile_id: str, run_id: str, kind: str, payload: dict[str, Any] | None = None) -> None:
    conn.execute(
        "INSERT INTO events (profile_id, run_id, kind, payload, created_at) VALUES (?, ?, ?, ?, ?)",
        (profile_id or "", run_id or "", kind[:80], json.dumps(payload or {}, ensure_ascii=False)[:4000], now_iso()),
    )


def list_events(conn: sqlite3.Connection, profile_id: str = "", limit: int = 50) -> list[dict]:
    if profile_id:
        rows = fetch_all(conn, "SELECT * FROM events WHERE profile_id = ? ORDER BY id DESC LIMIT ?", (profile_id, limit))
    else:
        rows = fetch_all(conn, "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))
    for row in rows:
        try:
            row["payload"] = json.loads(row.get("payload") or "{}")
        except json.JSONDecodeError:
            row["payload"] = {}
    return list(reversed(rows))


# ---------------------------------------------------------------- feedback memory
def add_feedback(conn: sqlite3.Connection, profile_id: str, post_id: str, action: str, reason: str = "", detail: str = "") -> None:
    conn.execute(
        "INSERT INTO feedback (profile_id, post_id, action, reason, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (profile_id, post_id, action[:24], (reason or "")[:300], (detail or "")[:600], now_iso()),
    )


def list_feedback(conn: sqlite3.Connection, profile_id: str, limit: int = 40) -> list[dict]:
    rows = fetch_all(conn, "SELECT * FROM feedback WHERE profile_id = ? ORDER BY id DESC LIMIT ?", (profile_id, limit))
    return list(reversed(rows))


def feedback_summary(conn: sqlite3.Connection, profile_id: str) -> dict[str, Any]:
    counts = {"approve": 0, "edit": 0, "reject": 0, "publish": 0}
    for row in conn.execute("SELECT action, COUNT(*) AS n FROM feedback WHERE profile_id = ? GROUP BY action", (profile_id,)):
        if row["action"] in counts:
            counts[row["action"]] = row["n"]
    reasons = [
        {"post_id": row["post_id"], "reason": row["reason"], "created_at": row["created_at"]}
        for row in conn.execute(
            "SELECT post_id, reason, created_at FROM feedback WHERE profile_id = ? AND action = 'reject' ORDER BY id DESC LIMIT 5",
            (profile_id,),
        ).fetchall()
    ]
    recent = fetch_all(conn, "SELECT post_id, action, reason, created_at FROM feedback WHERE profile_id = ? ORDER BY id DESC LIMIT 8", (profile_id,))
    return {**counts, "rejection_reasons": reasons, "recent": list(reversed(recent))}


# ---------------------------------------------------------------- LLM telemetry/cache
def record_llm_call(
    conn: sqlite3.Connection, *, profile_id: str = "", run_id: str = "", provider: str, model: str, purpose: str,
    status: str, cached: bool = False, latency_ms: int = 0, prompt_chars: int = 0, response_chars: int = 0, error: str = "",
) -> None:
    conn.execute(
        "INSERT INTO llm_calls (profile_id, run_id, provider, model, purpose, status, cached, latency_ms, prompt_chars, response_chars, error, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            profile_id or "", run_id or "", provider[:40], model[:80], purpose[:40], status[:40], 1 if cached else 0,
            int(latency_ms), int(prompt_chars), int(response_chars), (error or "")[:300], now_iso(),
        ),
    )


def llm_calls_today(conn: sqlite3.Connection) -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM llm_calls WHERE cached = 0 AND created_at LIKE ?", (today + "%",)
    ).fetchone()
    return int(row["n"] or 0)


def llm_usage_summary(conn: sqlite3.Connection, profile_id: str | None = None, run_id: str | None = None) -> dict[str, Any]:
    clauses, params = [], []
    if profile_id:
        clauses.append("profile_id = ?")
        params.append(profile_id)
    if run_id:
        clauses.append("run_id = ?")
        params.append(run_id)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    row = conn.execute(
        "SELECT COUNT(*) AS total, COALESCE(SUM(cached), 0) AS cached,"
        " COALESCE(SUM(CASE WHEN status NOT IN ('ok', 'cached') THEN 1 ELSE 0 END), 0) AS errors,"
        " COALESCE(SUM(latency_ms), 0) AS latency_ms"
        f" FROM llm_calls{where}",
        tuple(params),
    ).fetchone()
    return {
        "total_calls": int(row["total"] or 0), "cached_calls": int(row["cached"] or 0),
        "error_calls": int(row["errors"] or 0), "total_latency_ms": int(row["latency_ms"] or 0),
    }


def get_llm_cache(conn: sqlite3.Connection, cache_key: str, ttl_seconds: int) -> str | None:
    row = fetch_one(conn, "SELECT response, created_at FROM llm_cache WHERE cache_key = ?", (cache_key,))
    if not row:
        return None
    try:
        created = datetime.fromisoformat(row["created_at"])
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    if ttl_seconds <= 0 or datetime.now(timezone.utc) - created > timedelta(seconds=ttl_seconds):
        return None
    return row["response"]


def put_llm_cache(conn: sqlite3.Connection, cache_key: str, provider: str, model: str, response: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO llm_cache (cache_key, provider, model, response, created_at) VALUES (?, ?, ?, ?, ?)",
        (cache_key, provider[:40], model[:80], response, now_iso()),
    )


def prune_llm_cache(conn: sqlite3.Connection, ttl_seconds: int) -> int:
    if ttl_seconds <= 0:
        return 0
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=ttl_seconds)).replace(microsecond=0).isoformat()
    cursor = conn.execute("DELETE FROM llm_cache WHERE created_at < ?", (cutoff,))
    return cursor.rowcount or 0


# ---------------------------------------------------------------- publish attempts
def add_publish_attempt(conn: sqlite3.Connection, post_id: str, profile_id: str, attempt: int, mode: str, status: str, detail: str = "") -> None:
    conn.execute(
        "INSERT INTO publish_attempts (post_id, profile_id, attempt, mode, status, detail, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (post_id[:40], profile_id[:40], int(attempt), mode[:24], status[:24], (detail or "")[:300], now_iso()),
    )


def next_publish_attempt(conn: sqlite3.Connection, post_id: str) -> int:
    row = conn.execute("SELECT COALESCE(MAX(attempt), 0) AS n FROM publish_attempts WHERE post_id = ?", (post_id,)).fetchone()
    return int(row["n"] or 0) + 1


def list_publish_attempts(conn: sqlite3.Connection, post_id: str, limit: int = 20) -> list[dict]:
    return fetch_all(
        conn, "SELECT * FROM publish_attempts WHERE post_id = ? ORDER BY id DESC LIMIT ?", (post_id, limit)
    )


# ---------------------------------------------------------------- metrics
def global_metrics(conn: sqlite3.Connection) -> dict[str, Any]:
    def scalar(sql: str) -> int:
        return int(conn.execute(sql).fetchone()[0] or 0)

    posts_by_status: dict[str, int] = {}
    critic_overalls: list[float] = []
    for row in conn.execute("SELECT status, critic FROM posts").fetchall():
        posts_by_status[row["status"]] = posts_by_status.get(row["status"], 0) + 1
        try:
            overall = float(json.loads(row["critic"] or "{}").get("overall", 0))
        except (json.JSONDecodeError, TypeError, ValueError):
            overall = 0.0
        if overall:
            critic_overalls.append(overall)
    feedback_counts: dict[str, int] = {}
    for row in conn.execute("SELECT action, COUNT(*) AS n FROM feedback GROUP BY action").fetchall():
        feedback_counts[row["action"]] = int(row["n"])
    llm = llm_usage_summary(conn)
    return {
        "schema_version": SCHEMA_VERSION,
        "profiles": scalar("SELECT COUNT(*) FROM profiles"),
        "content_items": scalar("SELECT COUNT(*) FROM content_items"),
        "runs": scalar("SELECT COUNT(*) FROM runs"),
        "failed_runs": scalar("SELECT COUNT(*) FROM runs WHERE status = 'failed'"),
        "posts_total": sum(posts_by_status.values()),
        "posts_by_status": posts_by_status,
        "avg_critic_overall": round(sum(critic_overalls) / len(critic_overalls), 1) if critic_overalls else 0,
        "feedback": feedback_counts,
        "llm": llm,
        "llm_calls_today": llm_calls_today(conn),
        "publish_attempts": scalar("SELECT COUNT(*) FROM publish_attempts"),
        "cache_entries": scalar("SELECT COUNT(*) FROM llm_cache"),
        "events": scalar("SELECT COUNT(*) FROM events"),
    }
