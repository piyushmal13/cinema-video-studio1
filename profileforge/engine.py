"""Workflow orchestration: intake -> multi-agent run -> approval -> publish."""
from __future__ import annotations

import re
import uuid
from typing import Any

from . import agents, db, ingest, publisher, renderer
from .config import VERSION, Settings


class EngineError(Exception):
    status = 400


class NotFoundError(EngineError):
    status = 404


class InvalidStateError(EngineError):
    status = 409


def _new_id(prefix: str) -> str:
    return prefix + uuid.uuid4().hex[:12]


def _clean_hashtags(values: Any) -> list[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for value in values:
        for part in re.split(r"[\s,]+", str(value or "")):
            tag = re.sub(r"[^A-Za-z0-9_]", "", part.lstrip("#"))
            if tag and tag not in result:
                result.append(tag)
    return result[:8]


def _log(settings: Settings, profile_id: str, run_id: str, agent: str, action: str, detail: str = "") -> None:
    with db.session(settings.db_path) as conn:
        db.add_log(conn, profile_id, run_id, agent, action, detail)


def health(settings: Settings) -> dict[str, Any]:
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    return {
        "status": "ok",
        "version": VERSION,
        "engine": {
            "mode": "llm+deterministic" if settings.llm_configured else "deterministic",
            "llm_configured": settings.llm_configured,
            "llm_model": settings.llm_model,
        },
        "publisher": {
            "configured": settings.publisher_configured,
            "mode": "linkedin" if settings.publisher_configured else "manual",
        },
    }


def get_demo(_: Settings) -> dict[str, Any]:
    demo = ingest.load_demo_payload()
    parsed = ingest.parse_import(content=demo.get("content") or demo.get("posts"), content_format="json")
    return {
        "name": demo.get("name", ""),
        "headline": demo.get("headline", ""),
        "about": demo.get("about", ""),
        "profile_url": demo.get("profile_url", ""),
        "source": "demo",
        "content": parsed["items"],
    }


def list_profiles(settings: Settings) -> list[dict[str, Any]]:
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    with db.session(settings.db_path) as conn:
        return db.list_profiles(conn)


def create_profile_and_run(settings: Settings, payload: dict[str, Any], run: bool = True) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    if payload.get("demo"):
        demo = ingest.load_demo_payload()
        parsed = ingest.parse_import(content=demo.get("content") or demo.get("posts"), content_format="json")
        meta = {
            key: ingest.clean_text(demo.get(key) or "", limit)
            for key, limit in (("name", 120), ("headline", 200), ("about", 2000), ("profile_url", 500))
        }
        source = "demo"
    else:
        parsed = ingest.parse_import(
            content_text=payload.get("content_text"),
            content=payload.get("content"),
            content_format=str(payload.get("format") or "auto"),
        )
        meta = parsed["meta"]
        source = str(payload.get("source") or "manual")[:24]
    name = ingest.clean_text(payload.get("name") or meta.get("name") or "", 120) or "Unnamed profile"
    headline = ingest.clean_text(payload.get("headline") or meta.get("headline") or "", 200)
    about = ingest.clean_text(payload.get("about") or meta.get("about") or "", 2000)
    url = ingest.clean_text(payload.get("profile_url") or meta.get("profile_url") or meta.get("url") or "", 500)
    if url and not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    items = parsed["items"]
    if not items:
        raise ValueError("No usable posts found.")
    profile_id = _new_id("p")
    with db.session(settings.db_path) as conn:
        db.insert_profile(
            conn,
            {"id": profile_id, "url": url, "name": name, "headline": headline, "about": about, "source": source},
        )
        db.insert_content_items(conn, profile_id, items)
    if not run:
        return get_bundle(settings, profile_id)
    return run_pipeline(settings, profile_id)


def run_pipeline(settings: Settings, profile_id: str, use_llm: bool = True) -> dict[str, Any]:
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    with db.session(settings.db_path) as conn:
        profile = db.get_profile(conn, profile_id)
        if not profile:
            raise NotFoundError("Profile not found.")
        items = db.get_content_items(conn, profile_id)
        if not items:
            raise ValueError("No content items to analyze.")
        run_id = _new_id("r")
        preliminary_mode = "llm+deterministic" if (use_llm and settings.llm_configured) else "deterministic"
        db.create_run(conn, run_id, profile_id, preliminary_mode)
        db.add_log(
            conn, profile_id, run_id, "Scout", "Loaded profile and content",
            f"{len(items)} posts · {profile.get('name')}",
        )

    mode = preliminary_mode
    try:
        analysis = agents.analyze(profile, items)
        _log(
            settings, profile_id, run_id, "VoiceAnalyst", "Analyzed voice and signals",
            analysis["voice"]["summary"],
        )
        if use_llm and settings.llm_configured:
            enrichment, info = agents.enrich(settings, profile, items, analysis)
            if enrichment:
                analysis = agents.apply_enrichment(analysis, enrichment)
                _log(settings, profile_id, run_id, "Strategist", "LLM enrichment applied", info)
            else:
                _log(settings, profile_id, run_id, "Strategist", "LLM enrichment skipped", info)
        else:
            _log(
                settings, profile_id, run_id, "Strategist", "Deterministic positioning",
                "No LLM endpoint configured; using local signals.",
            )
        mode = analysis["generated_by"]
        themes = ", ".join(theme["term"] for theme in analysis.get("themes", [])[:4])
        _log(settings, profile_id, run_id, "IdeaMiner", "Mined themes, hooks and proof lines", f"top themes: {themes}")
        with db.session(settings.db_path) as conn:
            db.save_analysis(conn, profile_id, run_id, analysis)

        draft_result = agents.draft_posts(settings, profile, items, analysis, use_llm=use_llm)
        drafts = draft_result["drafts"]
        _log(
            settings, profile_id, run_id, "PostWriter", "Drafted posts",
            f"{len(drafts)} drafts · source: {draft_result['source']} ({draft_result['info']})",
        )
        generated = 0
        for draft in drafts:
            critic = agents.critique(draft, analysis)
            post_id = _new_id("x")
            post = {
                **draft, "id": post_id, "profile_id": profile_id, "run_id": run_id,
                "critic": critic, "status": "pending_approval",
            }
            image = renderer.render_post_image(post, profile, settings.images_dir)
            post["image_file"] = image.get("image_file", "")
            post["image_png"] = image.get("image_png", "")
            with db.session(settings.db_path) as conn:
                db.insert_post(conn, post)
            generated += 1
            _log(
                settings, profile_id, run_id, "VisualDirector", "Rendered post visual",
                post["image_file"] + (f" + {post['image_png']}" if post["image_png"] else " (SVG only)"),
            )
            _log(
                settings, profile_id, run_id, "Critic", "Scored draft",
                f"overall {critic['overall']}/100 · {draft['format']}",
            )
        with db.session(settings.db_path) as conn:
            db.finish_run(
                conn, run_id, "completed",
                f"{generated} drafts generated ({analysis['generated_by']})", mode,
            )
            db.add_log(
                conn, profile_id, run_id, "ApprovalGate", "Queued drafts for human approval",
                "Nothing is published automatically. Approve, edit or reject each draft.",
            )
        return get_bundle(settings, profile_id)
    except Exception as exc:
        try:
            with db.session(settings.db_path) as conn:
                db.finish_run(conn, run_id, "failed", f"{type(exc).__name__}: {str(exc)[:200]}"[:300], mode)
                db.add_log(conn, profile_id, run_id, "Orchestrator", "Run failed", type(exc).__name__)
        except Exception:
            pass
        raise


def get_bundle(settings: Settings, profile_id: str) -> dict[str, Any]:
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    with db.session(settings.db_path) as conn:
        profile = db.get_profile(conn, profile_id)
        if not profile:
            raise NotFoundError("Profile not found.")
        run = db.latest_run(conn, profile_id)
        analysis = db.latest_analysis(conn, profile_id)
        posts = db.list_posts(conn, profile_id, run["id"] if run else None)
        logs = db.list_logs(conn, profile_id, limit=80)
        content_count = len(db.get_content_items(conn, profile_id))
        runs = db.fetch_all(
            conn,
            "SELECT id, status, mode, summary, created_at, finished_at FROM runs"
            " WHERE profile_id = ? ORDER BY created_at DESC LIMIT 10",
            (profile_id,),
        )
        return {
            "profile": {**profile, "content_count": content_count},
            "run": run,
            "analysis": analysis,
            "posts": posts,
            "logs": logs,
            "runs": runs,
        }


def approve_post(settings: Settings, post_id: str) -> dict[str, Any]:
    with db.session(settings.db_path) as conn:
        post = db.get_post(conn, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        if post["status"] != "pending_approval":
            raise InvalidStateError(f"Cannot approve a post in status '{post['status']}'.")
        db.update_post(
            conn, post_id,
            {"status": "approved", "approved_at": db.now_iso(), "rejected_at": "", "publish_error": ""},
        )
        db.add_log(
            conn, post["profile_id"], post["run_id"], "ApprovalGate", "Post approved by human",
            f"post {post_id} · {post['format']}",
        )
        profile_id = post["profile_id"]
    return get_bundle(settings, profile_id)


def reject_post(settings: Settings, post_id: str, reason: str = "") -> dict[str, Any]:
    with db.session(settings.db_path) as conn:
        post = db.get_post(conn, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        if post["status"] == "published":
            raise InvalidStateError("A published post cannot be rejected.")
        if post["status"] not in ("pending_approval", "approved", "publish_failed"):
            raise InvalidStateError(f"Cannot reject a post in status '{post['status']}'.")
        cleanup_reason = str(reason or "")[:300]
        db.update_post(
            conn, post_id,
            {"status": "rejected", "rejected_at": db.now_iso(), "publish_error": cleanup_reason, "publish_mode": ""},
        )
        db.add_log(
            conn, post["profile_id"], post["run_id"], "ApprovalGate", "Post rejected by human",
            reason[:200] if reason else f"post {post_id}",
        )
        profile_id = post["profile_id"]
    return get_bundle(settings, profile_id)


def edit_post(
    settings: Settings,
    post_id: str,
    hook: str | None = None,
    body: str | None = None,
    hashtags: Any = None,
) -> dict[str, Any]:
    settings.ensure_dirs()
    with db.session(settings.db_path) as conn:
        post = db.get_post(conn, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        if post["status"] == "published":
            raise InvalidStateError("A published post cannot be edited here.")
        profile = db.get_profile(conn, post["profile_id"])
    if not profile:
        raise NotFoundError("Profile not found.")
    if body is not None and len(str(body)) > 3000:
        raise ValueError("Post body must be 3000 characters or fewer.")
    new_body = ingest.clean_text(body if body is not None else post["body"], 3000)
    if not new_body:
        raise ValueError("Post body cannot be empty.")
    if hook is not None:
        new_hook = ingest.clean_text(hook, 200)
    else:
        current_hook = str(post.get("hook") or "")
        first_line = ingest.clean_text(new_body.splitlines()[0], 200) if new_body else ""
        new_hook = current_hook if current_hook and first_line == current_hook else first_line
    new_hook = new_hook or ingest.clean_text(new_body.splitlines()[0], 200)
    new_hashtags = _clean_hashtags(post.get("hashtags") if hashtags is None else hashtags)
    updated = {**post, "hook": new_hook, "body": new_body, "hashtags": new_hashtags}
    image = renderer.render_post_image(updated, profile, settings.images_dir)
    with db.session(settings.db_path) as conn:
        db.update_post(
            conn, post_id,
            {
                "hook": new_hook, "body": new_body, "hashtags": new_hashtags,
                "image_file": image.get("image_file", ""), "image_png": image.get("image_png", ""),
                "status": "pending_approval", "approved_at": "", "rejected_at": "",
                "publish_error": "", "publish_mode": "",
            },
        )
        db.add_log(
            conn, post["profile_id"], post["run_id"], "Editor", "Post edited; approval reset",
            f"post {post_id} · new hook and visual",
        )
        profile_id = post["profile_id"]
    return get_bundle(settings, profile_id)


def publish_post(settings: Settings, post_id: str) -> dict[str, Any]:
    with db.session(settings.db_path) as conn:
        post = db.get_post(conn, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        if post["status"] not in ("approved", "publish_failed"):
            raise InvalidStateError("Approve the post before publishing.")
    profile_id = post["profile_id"]
    run_id = post["run_id"]
    result = publisher.publish(settings, post)
    if result.get("published"):
        fields = {
            "status": "published", "published_at": db.now_iso(),
            "external_url": result.get("external_url", ""), "publish_mode": "linkedin", "publish_error": "",
        }
        detail = f"Published · {result.get('post_urn', '')}"
    elif result.get("mode") == "manual":
        fields = {"status": "approved", "publish_mode": "manual", "publish_error": ""}
        detail = "Manual export prepared (LinkedIn token not configured)."
    else:
        message = str(result.get("message", "Publishing failed."))[:500]
        fields = {"status": "publish_failed", "publish_mode": "error", "publish_error": message}
        detail = message[:300]
    with db.session(settings.db_path) as conn:
        db.update_post(conn, post_id, fields)
        db.add_log(conn, profile_id, run_id, "Publisher", "Publish action", detail)
    return {"result": result, "bundle": get_bundle(settings, profile_id)}
