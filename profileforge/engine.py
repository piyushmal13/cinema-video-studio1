"""Workflow orchestration v2: intake -> screened analysis -> agent run -> approval -> publish.

State machine (posts):
    pending_approval --approve--> approved --publish--> published | approved (manual) | publish_failed
    pending_approval|approved|publish_failed --reject--> rejected
    pending_approval|approved|publish_failed --edit--> pending_approval (approval reset, critic recomputed)
"""
from __future__ import annotations

import re
import uuid
from typing import Any

from . import agents, db, ingest, llm, publisher, renderer, security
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
            tag = security.sanitize_tag(part)
            if tag and tag not in result:
                result.append(tag)
    return result[:8]


def _log(settings: Settings, profile_id: str, run_id: str, agent: str, action: str, detail: str = "") -> None:
    with db.session(settings.db_path) as conn:
        db.add_log(conn, profile_id, run_id, agent, action, detail)


def health(settings: Settings) -> dict[str, Any]:
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    providers = settings.llm_providers
    return {
        "status": "ok",
        "version": VERSION,
        "schema_version": db.schema_version(settings.db_path),
        "engine": {
            "mode": "llm+deterministic" if settings.llm_configured else "deterministic",
            "llm_configured": settings.llm_configured,
            "llm_model": providers[0].model if providers else "",
            "provider_count": len(providers),
        },
        "llm": llm.health_summary(settings),
        "publisher": {
            "configured": settings.publisher_configured,
            "mode": "linkedin" if settings.publisher_configured else "manual",
            "retries": settings.publish_retries,
        },
        "security": {
            "prompt_injection_screening": True,
            "untrusted_data_wrapping": True,
            "grounding_checks": True,
            "approval_gate": True,
            "rate_limit_per_minute": settings.rate_limit_per_minute,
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


def _apply_critic(
    settings: Settings,
    profile: dict[str, Any],
    analysis: dict[str, Any],
    draft: dict[str, Any],
    source_text: str,
    draft_source: str,
    use_llm: bool,
    profile_id: str,
    run_id: str,
    bodies_so_far: list[str],
) -> tuple[dict[str, Any], dict[str, Any], int, list[str], str]:
    """Critique, optionally revise once, then critique again. Returns final state."""
    similarity = max((security.text_similarity(draft["body"], body) for body in bodies_so_far if body), default=0.0)
    critic = agents.critique(draft, analysis, source_text, similar_to=similarity)
    revision_count = 0
    fixes: list[str] = []
    revision_info = ""
    if critic["passed"]:
        return draft, critic, revision_count, fixes, revision_info
    revised_with_llm = False
    if draft_source == "llm" and use_llm and settings.llm_configured:
        revised, info = agents.revise_with_llm(
            settings, profile, analysis, draft, critic, source_text, profile_id=profile_id, run_id=run_id
        )
        revision_info = info
        if revised is not None:
            draft = revised
            fixes = ["llm-revision"]
            revised_with_llm = True
            _log(settings, profile_id, run_id, "Reviser", "Revised LLM draft from critic plan", info)
        else:
            _log(settings, profile_id, run_id, "Reviser", "LLM revision skipped", info)
    if not revised_with_llm:
        repaired, micro_fixes = agents.repair_draft(draft, analysis, critic, source_text)
        if micro_fixes:
            draft = repaired
            fixes = micro_fixes
            _log(settings, profile_id, run_id, "Reviser", "Applied deterministic micro-repairs", ", ".join(micro_fixes))
    if fixes:
        revision_count = 1
        similarity = max((security.text_similarity(draft["body"], body) for body in bodies_so_far if body), default=0.0)
        critic = agents.critique(draft, analysis, source_text, similar_to=similarity)
    return draft, critic, revision_count, fixes, revision_info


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
        prior_posts = db.list_posts(conn, profile_id)
        existing_bodies = [str(post.get("body") or "") for post in prior_posts]
        run_id = _new_id("r")
        preliminary_mode = "llm+deterministic" if (use_llm and settings.llm_configured) else "deterministic"
        db.create_run(conn, run_id, profile_id, preliminary_mode)
        db.record_event(conn, profile_id, run_id, "run_started", {"mode": preliminary_mode, "prior_posts": len(prior_posts)})
        db.add_log(
            conn, profile_id, run_id, "Scout", "Loaded profile and content",
            f"{len(items)} posts · {profile.get('name')}",
        )

    mode = preliminary_mode
    source_text = "\n---\n".join(str(item.get("text") or "") for item in items)
    try:
        analysis = agents.analyze(profile, items)
        safety = analysis.get("security", {})
        _log(
            settings, profile_id, run_id, "Shield", "Screened untrusted content",
            f"{safety.get('untrusted_items', len(items))} items · {safety.get('injection_signals', 0)} prompt-injection signal(s)"
            + (f" neutralised ({', '.join(safety.get('signals', []))})" if safety.get("signals") else ""),
        )
        _log(
            settings, profile_id, run_id, "VoiceAnalyst", "Analyzed voice and signals",
            analysis["voice"]["summary"],
        )
        if use_llm and settings.llm_configured:
            enrichment, info = agents.enrich(settings, profile, items, analysis, profile_id=profile_id, run_id=run_id)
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
        _log(
            settings, profile_id, run_id, "IdeaMiner", "Mined themes, hooks and proof lines",
            f"top themes: {themes} · {len(analysis.get('proof_bank', []))} proof lines · "
            f"{len(analysis.get('content_plan', []))}-slot plan",
        )
        with db.session(settings.db_path) as conn:
            db.save_analysis(conn, profile_id, run_id, analysis)
            db.record_event(conn, profile_id, run_id, "analysis_saved", {"generated_by": analysis["generated_by"]})

        draft_result = agents.draft_posts(
            settings, profile, items, analysis, use_llm=use_llm,
            existing_posts=[{"body": body} for body in existing_bodies],
            variant=len(existing_bodies), profile_id=profile_id, run_id=run_id,
        )
        drafts = draft_result["drafts"]
        _log(
            settings, profile_id, run_id, "PostWriter", "Drafted posts",
            f"{len(drafts)} drafts · source: {draft_result['source']} ({draft_result['info']})",
        )
        generated = 0
        revised_total = 0
        bodies_so_far = list(existing_bodies)
        for draft in drafts:
            draft, critic, revision_count, fixes, revision_info = _apply_critic(
                settings, profile, analysis, draft, source_text, draft_result["source"], use_llm,
                profile_id, run_id, bodies_so_far,
            )
            similarity = float(critic.get("similarity", draft.get("similarity", 0.0)))
            revised_total += revision_count
            post_id = _new_id("x")
            provenance = {
                "source": draft_result["source"],
                "llm_info": str(draft_result["info"])[:160],
                "variant": len(existing_bodies) % 2 if draft_result["source"] == "deterministic" else 0,
                "revision_count": revision_count,
                "fixes": fixes,
                "revision_info": str(revision_info)[:160],
            }
            post = {
                **draft,
                "id": post_id, "profile_id": profile_id, "run_id": run_id,
                "critic": critic,
                "grounding": {
                    "score": critic.get("grounding", 100),
                    "unsupported_numbers": critic.get("unsupported_numbers", []),
                    "checked": bool(source_text),
                },
                "provenance": provenance,
                "similarity": round(similarity, 4),
                "critic_rounds": 2 if revision_count else 1,
                "revision_count": revision_count,
                "status": "pending_approval",
            }
            image = renderer.render_post_image(post, profile, settings.images_dir)
            post["image_file"] = image.get("image_file", "")
            post["image_png"] = image.get("image_png", "")
            with db.session(settings.db_path) as conn:
                db.insert_post(conn, post)
            generated += 1
            bodies_so_far.append(str(post.get("body") or ""))
            _log(
                settings, profile_id, run_id, "VisualDirector", "Rendered post visual",
                post["image_file"] + (f" + {post['image_png']}" if post["image_png"] else " (SVG only)"),
            )
            notes = f"overall {critic['overall']}/100 · grounding {critic.get('grounding', 100)}/100 · {draft['format']}"
            if revision_count:
                notes += f" · revised ×{revision_count} ({', '.join(fixes)})"
            if critic.get("notes"):
                notes += " · notes: " + " | ".join(critic["notes"][:2])
            _log(settings, profile_id, run_id, "Critic", "Scored draft", notes[:280])
            if similarity > 0.72:
                _log(settings, profile_id, run_id, "Dedupe", "Draft close to an existing post", f"similarity {similarity:.2f}")
        with db.session(settings.db_path) as conn:
            summary = (
                f"{generated} drafts generated ({analysis['generated_by']})"
                + (f" · {revised_total} revised" if revised_total else "")
            )
            db.finish_run(conn, run_id, "completed", summary, mode)
            db.add_log(
                conn, profile_id, run_id, "ApprovalGate", "Queued drafts for human approval",
                "Nothing is published automatically. Approve, edit or reject each draft.",
            )
            db.record_event(
                conn, profile_id, run_id, "run_completed",
                {"drafts": generated, "revised": revised_total, "mode": mode},
            )
        return get_bundle(settings, profile_id)
    except Exception as exc:
        try:
            with db.session(settings.db_path) as conn:
                db.finish_run(conn, run_id, "failed", f"{type(exc).__name__}: {str(exc)[:200]}"[:300], mode)
                db.add_log(conn, profile_id, run_id, "Orchestrator", "Run failed", type(exc).__name__)
                db.record_event(conn, profile_id, run_id, "run_failed", {"error": type(exc).__name__})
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
        for post in posts:
            post["publish_attempts"] = db.list_publish_attempts(conn, post["id"], limit=5)
        logs = db.list_logs(conn, profile_id, limit=100)
        content_count = len(db.get_content_items(conn, profile_id))
        all_posts = db.list_posts(conn, profile_id)
        runs = db.fetch_all(
            conn,
            "SELECT id, status, mode, summary, created_at, finished_at FROM runs"
            " WHERE profile_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 10",
            (profile_id,),
        )
        feedback = db.feedback_summary(conn, profile_id)
        status_counts = {"pending_approval": 0, "approved": 0, "published": 0, "rejected": 0, "publish_failed": 0}
        for post in all_posts:
            if post["status"] in status_counts:
                status_counts[post["status"]] += 1
        metrics = {
            "drafts_total": len(all_posts),
            **status_counts,
            "avg_critic_overall": round(
                sum(float(post["critic"].get("overall", 0) or 0) for post in all_posts) / len(all_posts), 1
            ) if all_posts else 0,
            "llm_usage": db.llm_usage_summary(conn, profile_id=profile_id, run_id=run["id"] if run else None),
        }
        return {
            "profile": {**profile, "content_count": content_count},
            "run": run,
            "analysis": analysis,
            "posts": posts,
            "logs": logs,
            "runs": runs,
            "feedback_summary": feedback,
            "metrics": metrics,
            "events": db.list_events(conn, profile_id, limit=25),
        }


def export_bundle(settings: Settings, profile_id: str) -> dict[str, Any]:
    """Self-contained JSON export safe to share with another engineer or agent."""
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    with db.session(settings.db_path) as conn:
        profile = db.get_profile(conn, profile_id)
        if not profile:
            raise NotFoundError("Profile not found.")
        return {
            "format": "profileforge-export/2",
            "version": VERSION,
            "exported_at": db.now_iso(),
            "profile": profile,
            "analysis": db.latest_analysis(conn, profile_id),
            "runs": db.fetch_all(
                conn, "SELECT * FROM runs WHERE profile_id = ? ORDER BY created_at ASC, rowid ASC", (profile_id,)
            ),
            "posts": db.list_posts(conn, profile_id),
            "feedback": db.list_feedback(conn, profile_id, limit=200),
            "events": db.list_events(conn, profile_id, limit=200),
        }


def get_metrics(settings: Settings) -> dict[str, Any]:
    settings.ensure_dirs()
    db.init_db(settings.db_path)
    with db.session(settings.db_path) as conn:
        metrics = db.global_metrics(conn)
    return {**metrics, "version": VERSION, "llm_router": llm.health_summary(settings)}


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
        db.add_feedback(conn, post["profile_id"], post_id, "approve", detail=f"overall {post['critic'].get('overall', 0)}")
        db.add_log(
            conn, post["profile_id"], post["run_id"], "ApprovalGate", "Post approved by human",
            f"post {post_id} · {post['format']}",
        )
        db.record_event(conn, post["profile_id"], post["run_id"], "post_approved", {"post_id": post_id})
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
        db.add_feedback(conn, post["profile_id"], post_id, "reject", reason=cleanup_reason)
        db.add_log(
            conn, post["profile_id"], post["run_id"], "ApprovalGate", "Post rejected by human",
            reason[:200] if reason else f"post {post_id}",
        )
        db.record_event(conn, post["profile_id"], post["run_id"], "post_rejected", {"post_id": post_id, "reason": cleanup_reason})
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
    db.init_db(settings.db_path)
    with db.session(settings.db_path) as conn:
        post = db.get_post(conn, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        if post["status"] == "published":
            raise InvalidStateError("A published post cannot be edited here.")
        profile = db.get_profile(conn, post["profile_id"])
        analysis = db.latest_analysis(conn, post["profile_id"]) or {}
        items = db.get_content_items(conn, post["profile_id"])
        other_posts = [p for p in db.list_posts(conn, post["profile_id"]) if p["id"] != post_id]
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
    source_text = "\n---\n".join(str(item.get("text") or "") for item in items)
    similarity = max(
        (security.text_similarity(new_body, str(other.get("body") or "")) for other in other_posts), default=0.0
    )
    critic = agents.critique(updated, analysis if analysis else {"themes": [], "voice": {}}, source_text, similar_to=similarity)
    image = renderer.render_post_image(updated, profile, settings.images_dir)
    with db.session(settings.db_path) as conn:
        db.update_post(
            conn, post_id,
            {
                "hook": new_hook, "body": new_body, "hashtags": new_hashtags,
                "image_file": image.get("image_file", ""), "image_png": image.get("image_png", ""),
                "critic": critic, "similarity": round(similarity, 4),
                "grounding": {
                    "score": critic.get("grounding", 100),
                    "unsupported_numbers": critic.get("unsupported_numbers", []),
                    "checked": bool(source_text),
                },
                "status": "pending_approval", "approved_at": "", "rejected_at": "",
                "publish_error": "", "publish_mode": "",
            },
        )
        db.add_feedback(
            conn, post["profile_id"], post_id, "edit",
            detail=(
                f"words {len(str(post.get('body') or '').split())}->{len(new_body.split())}; "
                f"hook {'changed' if new_hook != post.get('hook') else 'kept'}"
            ),
        )
        db.add_log(
            conn, post["profile_id"], post["run_id"], "Editor", "Post edited; approval reset",
            f"post {post_id} · new hook and visual · critic {critic.get('overall', 0)}/100",
        )
        db.record_event(conn, post["profile_id"], post["run_id"], "post_edited", {"post_id": post_id})
        profile_id = post["profile_id"]
    return get_bundle(settings, profile_id)


def publish_post(settings: Settings, post_id: str) -> dict[str, Any]:
    with db.session(settings.db_path) as conn:
        post = db.get_post(conn, post_id)
        if not post:
            raise NotFoundError("Post not found.")
        if post["status"] == "published":
            profile_id = post["profile_id"]
            return {
                "result": {
                    "published": True,
                    "already_published": True,
                    "mode": post.get("publish_mode") or "linkedin",
                    "message": "Already published. No new API call was made.",
                    "external_url": post.get("external_url", ""),
                    "export": None,
                },
                "bundle": get_bundle(settings, profile_id),
            }
        if post["status"] not in ("approved", "publish_failed"):
            raise InvalidStateError("Approve the post before publishing.")
        attempt = db.next_publish_attempt(conn, post_id)
    profile_id = post["profile_id"]
    run_id = post["run_id"]
    result = publisher.publish(settings, post)
    if result.get("published"):
        fields = {
            "status": "published", "published_at": db.now_iso(),
            "external_url": result.get("external_url", ""), "publish_mode": "linkedin", "publish_error": "",
        }
        detail = f"Published · {result.get('post_urn', '')}"
        attempt_mode, attempt_status = "linkedin", "ok"
    elif result.get("mode") == "manual":
        fields = {"status": "approved", "publish_mode": "manual", "publish_error": ""}
        detail = "Manual export prepared (LinkedIn token not configured)."
        attempt_mode, attempt_status = "manual", "prepared"
    else:
        message = str(result.get("message", "Publishing failed."))[:500]
        fields = {"status": "publish_failed", "publish_mode": "error", "publish_error": message}
        detail = message[:300]
        attempt_mode, attempt_status = "linkedin", "error"
    with db.session(settings.db_path) as conn:
        db.update_post(conn, post_id, fields)
        db.add_publish_attempt(conn, post_id, profile_id, attempt, attempt_mode, attempt_status, detail)
        db.add_feedback(conn, profile_id, post_id, "publish", detail=f"{attempt_mode}:{attempt_status}")
        db.add_log(conn, profile_id, run_id, "Publisher", "Publish action", detail)
        db.record_event(
            conn, profile_id, run_id, "post_publish_attempt",
            {"post_id": post_id, "attempt": attempt, "mode": attempt_mode, "status": attempt_status},
        )
    return {"result": result, "bundle": get_bundle(settings, profile_id)}
