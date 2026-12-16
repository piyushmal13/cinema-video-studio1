# ProfileForge Architecture (v2.0.0)

This document explains how ProfileForge is built, why each part exists, and where to extend it safely.

## 1. Design goals

1. **Free-first and offline-capable.** Zero required keys. Standard library runtime; Pillow optional for PNG; SQLite storage; any free OpenAI-compatible LLM is optional.
2. **Grounded, not hallucinated.** All text from an author is the only allowed fact source. Drafts are checked for ungrounded numbers and hype phrases.
3. **Human approval is structural.** The database status and engine transitions enforce it; the payload cannot bypass it.
4. **Untrusted input by default.** All ingested text is screened and wrapped before LLM use.
5. **Debuggable.** Every step writes an agent log; every LLM call, publish attempt and lifecycle event is persisted.
6. **Upgrade-safe.** Versioned SQLite migrations; every external feature has a deterministic fallback.

## 2. Module map

| File | Layer | Responsibility |
|---|---|---|
| `config.py` | Config | Frozen `Settings` dataclass, env parsing, `LLMProvider`, provider chain, version. |
| `security.py` | Security | Injection patterns, sanitisation, wrappers, secret redaction, number extraction/grounding, similarity, hashing. |
| `ingest.py` | Intake | Parse plain text (`---`), CSV (LinkedIn export), JSON, demo payload; clean/limit text. |
| `db.py` | Persistence | SQLite schema v1, migration v2, CRUD, telemetry, cache, feedback, events, metrics. |
| `llm.py` | Provider routing | OpenAI-compatible router: chain, retries, circuit breaker, cache, daily budget, JSON repair, call logging. |
| `agents.py` | Reasoning | Analyze, enrich, apply enrichment, deterministic drafts, LLM draft normalisation, critique, repair, LLM revision. |
| `renderer.py` | Visual | Deterministic 1200×627 SVG card and optional PNG (Pillow), file naming `post-<id>.svg/.png`. |
| `engine.py` | Orchestration | Pipeline, revision loop, state machine, feedback memory, bundle assembly, metrics, export. |
| `publisher.py` | Publishing | Manual export default; official LinkedIn `/rest/posts` + image upload; retries; safe errors. |
| `server.py` | HTTP | `ThreadingHTTPServer`, JSON API, static UI, security headers, request IDs, rate limiter. |
| `static/` | UI | Offline single-page app (`index.html`, `app.js`, `styles.css`), no external assets. |

The dependency direction is one-way: `server → engine → agents / llm / renderer / publisher → db / security / config`. `agents` imports `llm` and `security`; `llm` imports `db` and `security`; no cycles.

## 3. Data flow

```text
POST /api/profiles
  └─ engine.create_profile_and_run
       ├─ ingest.parse_import  (posts, metadata, limits)
       ├─ db.insert_profile + db.insert_content_items
       └─ engine.run_pipeline
            ├─ Scout log
            ├─ agents.analyze (VoiceAnalyst + IdeaMiner + Shield)
            │     ├─ stats, themes, key phrases, hooks, proof bank
            │     ├─ voice metrics + fingerprint + profile_model
            │     ├─ content_plan (6 slots)
            │     └─ security report (injection signals)
            ├─ agents.enrich (optional, provider chain) → apply_enrichment
            ├─ db.save_analysis + event
            ├─ agents.draft_posts (existing posts + variant seed)
            ├─ for each draft:
            │     ├─ agents.critique (grounding + dedupe + scores)
            │     ├─ one revision pass if failed (LLM revise or deterministic repair)
            │     ├─ re-critique
            │     ├─ renderer.render_post_image
            │     └─ db.insert_post
            ├─ db.finish_run + ApprovalGate log + run_completed event
            └─ get_bundle
```

## 4. Post state machine

```text
pending_approval ──approve──▶ approved ──publish──▶ published
       │                        │  │
       │                        │  └─(manual mode)──▶ approved (publish_mode = "manual")
       │                        └─(API failure)────▶ publish_failed ──publish──▶ published
       │
       ├──edit──▶ pending_approval  (critic + grounding recomputed, visual rerendered, approval reset)
       └──reject──▶ rejected        (reason stored in feedback; can be edited to resubmit)

published posts: immutable through the API (edit/reject raise 409).
repeat publish on a published post: returns {already_published: true}, no API call, no new attempt.
```

`engine.approve_post`, `reject_post`, `edit_post`, `publish_post` validate the current status before any transition. HTTP mapping: `NotFoundError → 404`, `InvalidStateError → 409`, `ValueError → 400`.

## 5. Agent contracts

### analyze(profile, items) → dict

Required stable keys (UI and tests depend on them):

- `generated_by`: `"deterministic"` or `"llm+deterministic"`
- `stats`: `posts_analyzed`, `total_words`, `avg_words`, `avg_sentence_words`, `total_engagement`, `avg_engagement`, `top_engagement`, `avg_hashtags`, `posts_with_links_ratio`, `reading_time_minutes`, `cadence` (`{first,last,span_days,posts_per_month}` or null)
- `voice`: `summary`, ratios, `tone_words`, `top_hook_type`, `fingerprint` (0–100 for directness, evidence, storytelling, conversation, authority), `signature_phrases`
- `themes`: `[{term, mentions, score}]` (top 10; repeated terms ranked first when ≥4 posts)
- `key_phrases`: repeated bigrams
- `pillars`: `[{theme, mentions?, source}]`
- `beliefs`, `audience` (empty until LLM enrichment; deterministic audience lives in `profile_model.audience`)
- `content_angles`, `tone_do`, `tone_dont`, `banned_phrases`
- `hooks`: top 5 `{line, type, engagement}`, `hook_mix`
- `proof_bank`: `[{type: stat|quote|story, text}]`, max 6
- `top_posts`, `strongest_lines`
- `content_plan`: 6 items `{slot, format, theme, angle, hook_seed}`
- `profile_model`: `{positioning, audience, pillars, signature_phrases, content_territory}`
- `security`: `{untrusted_items, injection_signals, signals, screened}`
- `mode_note`

### enrich(...) → (enrichment | None, info)

Calls `llm.chat_json(..., purpose="enrich")`. Returns sanitised lists (`voice_summary`, `pillars`, `beliefs`, `audience`, `content_angles`, `tone_do`, `tone_dont`). Entries containing injection patterns or empty content are dropped. Returns `None` on any failure; the pipeline logs the reason and continues.

### draft_posts(...) → `{drafts, source, info}`

- Deterministic path: two full template sets (A/B) covering insight, framework and story. The engine picks the set with the lowest max similarity against existing posts (tries up to 4 offsets). Variant seed = number of prior posts. This guarantees re-runs differ.
- LLM path: prompt includes wrapped profile, voice summary, pillars, beliefs, tone rules, banned phrases, wrapped proof bank, wrapped sample posts and existing opening lines to avoid. Normalised drafts are sanitised; drafts containing injection patterns are dropped. If fewer than 2 drafts survive, or any draft similarity > 0.72 against existing posts or earlier new drafts, the whole set falls back to a fresh deterministic variant (and the log says so).
- Every draft carries `similarity` (0–1, Jaccard over unigrams + bigrams).

### critique(draft, analysis, source_text="", similar_to=None) → dict

Stable keys: `hook`, `specificity`, `voice_match`, `cta`, `grounding`, `overall`, `notes`, `revision_plan`, `unsupported_numbers`, `similarity`, `passed`.

Weights: `0.28·hook + 0.22·specificity + 0.20·voice + 0.12·cta + 0.18·grounding`.

`passed` requires `overall ≥ 66`, `grounding ≥ 70`, `hook ≥ 55`, `similarity ≤ 0.72`.

Grounding: all numeric tokens in the body (digits and number words one..hundred) are compared with the source posts. Structural numbers 1–5 are always allowed. Missing numbers reduce grounding by 30 each (minimum 20) and produce notes plus a revision-plan instruction.

### Revision loop (engine `_apply_critic`)

- Runs only when `critic.passed` is false, at most one pass.
- LLM drafts: `agents.revise_with_llm` with the critic's revision plan and wrapped draft/source. If it returns nothing valid, deterministic repair runs.
- Deterministic drafts: `agents.repair_draft` shortens hooks > 90 chars (keeping the body's first line synced), appends a closing question, removes hype phrases, ensures hashtags.
- If any fix or LLM revision applied: `revision_count = 1`, `critic_rounds = 2`, similarity and critic are recomputed.
- Provenance stores `{source, llm_info, variant, revision_count, fixes, revision_info}`.

## 6. LLM router

`llm.chat_json(settings, system, user, *, purpose, profile_id, run_id, allow_cache)` returns `(parsed | None, info)` and never raises.

Order per call:

1. Resolve providers from settings (`llm_providers`). Empty → `(None, "not configured")`.
2. Daily budget check against `llm_calls` for today's UTC date (counts non-cached rows). Exhausted → `(None, "budget exhausted (...)" )`.
3. For each provider:
   - skip if circuit open (`_CIRCUIT` keyed by base URL + model; opens for `llm_circuit_seconds` after 2 recorded failures);
   - if `allow_cache`: look up `llm_cache` by SHA-256(provider, base URL, model, system, user); a hit returns parsed JSON and logs `status="cached"`, `cached=1`;
   - attempt up to `1 + llm_max_retries`: POST `{base_url}/chat/completions`; on retryable `LLMError` (408/409/425/429/5xx/network/timeout) sleep `backoff · 2^attempt` and retry; non-retryable errors (e.g. 401/404) break to the next provider immediately;
   - parse JSON from raw content, code fences or the first `{`/`[` region. If parsing fails, make one repair call with the invalid output and a "return only valid JSON" instruction;
   - on success: validate object/array, log `status="ok"`, reset circuit, store in cache if TTL > 0, return `(parsed, "ok (provider=..., model=..., attempt=N)")`.
4. Failure of all providers → `(None, "unavailable: ...")`.

Every call writes a row to `llm_calls` (provider, model, purpose, status, cached, latency_ms, prompt/response chars, redacted error). Logging failures are swallowed so telemetry never breaks a run.

## 7. Database schema (user_version = 2)

v1 tables: `profiles`, `content_items`, `runs`, `analyses`, `posts`, `agent_logs`.

v2 additions:

| Table | Key columns | Purpose |
|---|---|---|
| `feedback` | `profile_id, post_id, action(approve/edit/reject/publish), reason, detail, created_at` | Human feedback memory shown in the UI and export. |
| `llm_calls` | `profile_id, run_id, provider, model, purpose, status, cached, latency_ms, prompt_chars, response_chars, error, created_at` | Call telemetry, budget counting. |
| `llm_cache` | `cache_key PK, provider, model, response, created_at` | TTL response cache. |
| `publish_attempts` | `post_id, profile_id, attempt, mode, status, detail, created_at` | Publish ledger and idempotency evidence. |
| `events` | `profile_id, run_id, kind, payload(JSON), created_at` | Lifecycle audit trail. |

`posts` gained: `critic_rounds INTEGER`, `revision_count INTEGER`, `grounding TEXT(JSON)`, `provenance TEXT(JSON)`, `similarity REAL`.

Migration strategy: `init_db` checks `PRAGMA user_version`; if < 1 it runs the v1 schema; if < 2 it runs `_migration_v2` (`_ensure_column` for each new post column + `CREATE TABLE IF NOT EXISTS` for new tables), then sets `user_version = 2`. It is idempotent and upgrades existing v1 files in place. Never edit old migrations; add migration v3 and bump `SCHEMA_VERSION`.

## 8. HTTP layer

- `Handler._send` adds security headers to every response and a per-request `X-Request-Id`.
- `_handle` maps engine/value errors to 404/409/400; unexpected errors log the stack to stderr and return a generic 500 with the request ID.
- `_read_json` enforces `Content-Length ≤ settings.max_body_bytes` and requires a JSON object.
- `_static` and `_image` resolve paths and enforce containment; images must match `[A-Za-z0-9_-]+\.(svg|png)`.
- `RateLimiter` (sliding 60s window per client IP, limit `rate_limit_per_minute`) runs at the start of every POST route and returns 429 + `Retry-After`.
- `BoundHandler` gets a fresh `settings` and `rate_limiter` per `create_server` call, so tests can run isolated servers on port 0.

## 9. Bundle shape (`GET /api/profiles/{id}`)

```json
{
  "profile": {"id": "...", "name": "...", "headline": "...", "content_count": 8, "...": "..."},
  "run": {"id": "...", "status": "completed", "mode": "...", "summary": "...", "created_at": "...", "finished_at": "..."},
  "analysis": {"generated_by": "...", "stats": {}, "voice": {}, "proof_bank": [], "content_plan": [], "security": {}, "profile_model": {}, "...": "..."},
  "posts": [{"id": "...", "status": "pending_approval", "critic": {}, "grounding": {}, "provenance": {}, "similarity": 0.0, "publish_attempts": [], "...": "..."}],
  "logs": [{"agent": "Shield", "action": "...", "detail": "...", "created_at": "..."}],
  "runs": [],
  "feedback_summary": {"approve": 0, "edit": 0, "reject": 0, "publish": 0, "rejection_reasons": [], "recent": []},
  "metrics": {"drafts_total": 3, "pending_approval": 3, "approved": 0, "published": 0, "rejected": 0, "publish_failed": 0, "avg_critic_overall": 0, "llm_usage": {}},
  "events": []
}
```

`GET /api/metrics` returns global counters + `llm_router` health. `GET /api/profiles/{id}/export` returns `{format: "profileforge-export/2", version, exported_at, profile, analysis, runs, posts, feedback, events}` with an attachment header.

## 10. UI structure

`static/app.js` is a dependency-free SPA. All user/server strings go through `textContent` or `createElement` via the `h()` helper; no `innerHTML` with data. Dynamic attributes are set with `setAttribute`; event handlers are bound with `addEventListener`, so the CSP can forbid inline scripts. Rendered sections: health pills, intake form, analysis (voice signature + fingerprint bars, content shield, proof bank, content plan, hooks, angles, top posts, feedback memory), post cards (badges, hook/body, hashtags, critic box with grounding/notes/revision extras, actions, manual export panel), agent trace. Images are served from `/api/images/{file}`.

## 11. Decisions (ADR log)

| ID | Decision | Reason | Trade-off |
|---|---|---|---|
| ADR-001 | Python stdlib HTTP + SQLite, offline SPA | Zero install, free, portable, easy to audit | No async framework; fine for single-user local load |
| ADR-002 | Optional OpenAI-compatible provider chain with deterministic fallback | Works with Ollama, Groq, OpenRouter, Cerebras, Mistral, GitHub Models; never blocks on a model | Deterministic copy is structured, less natural than a strong LLM |
| ADR-003 | Human approval encoded as DB status transitions | Hard to bypass accidentally or via prompt injection | Not fully autonomous; deliberate |
| ADR-004 | All ingested text treated as untrusted; screened + wrapped | LLM prompts can be hijacked by post content | Some legitimate instruction-like text is neutralised in prompts (raw content still stored untouched) |
| ADR-005 | Grounding via numeric-token comparison against source posts | Cheap, deterministic, catches the most damaging fabrication (invented stats) | Does not verify non-numeric factual claims |
| ADR-006 | `PRAGMA user_version` migrations | Upgrades existing installs in place; no migration framework | Migrations must stay additive |
| ADR-007 | Two full deterministic template sets + similarity dedupe | Re-runs stay fresh without an LLM | Templates are still finite; LLM improves variety |
| ADR-008 | Publish ledger + early return on published posts | Prevents double posting on retries or double clicks | No distributed lock; single-process SQLite assumption |
| ADR-009 | CSP + rate limit + request IDs without login | Useful hardening for a local tool | Not safe for public exposure without auth/reverse proxy |
| ADR-010 | Telemetry in SQLite tables, no paid observability | Free-first, portable, exportable | Local only; no dashboards beyond `/api/metrics` |

## 12. Extension points

- **New provider:** add env fields in `config.Settings.from_env` or extend `llm_fallbacks`; router handles the rest.
- **New agent:** add a function in `agents.py` with pure inputs/outputs, call it from `engine.run_pipeline`, log with `db.add_log`, store output on the analysis/post. Add tests in `tests/test_v2.py`.
- **New draft format:** add to `_deterministic_drafts` (both variant sets), allow it in `_normalize_llm_drafts`, extend `renderer.format_label` if needed.
- **New DB field/table:** bump `SCHEMA_VERSION`, add `_migration_v3`, update `POST_FIELDS` / `serialize_post` / `insert_post`. Never change v1/v2 migration code.
- **Scheduler:** drive `POST /api/profiles/{id}/run` from n8n Schedule Trigger or cron. The pipeline already varies output across runs and records feedback memory.
