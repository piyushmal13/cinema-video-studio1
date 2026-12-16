# Changelog

All notable changes to ProfileForge are recorded here. Format follows a simple `Added / Changed / Fixed / Security` structure per version.

## [2.0.0] — 2026-12-16

Major architecture hardening. Everything from 1.0.0 still works; existing databases migrate in place.

### Added

- **Security layer** (`security.py`): prompt-injection pattern detection (6 families), text neutralisation, `<untrusted_data>` wrappers, secret redaction, model-output sanitising, numeric grounding helpers, Jaccard similarity, content hashing.
- **Shield step** in the pipeline: screens every ingested post and profile field, records `analysis.security`, logs a `Shield` entry and shows the result in the UI.
- **Grounded critic**: checks all numbers in each draft against the author's source posts (structural 1–5 and number words handled), adds grounding score, `unsupported_numbers`, `revision_plan`, `passed`, banned hype phrase checks and duplicate-similarity penalty.
- **Reviser loop**: one bounded revision pass when a draft fails the critic — LLM revision for LLM drafts or deterministic micro-repairs (shorten long hook, add closing question, remove hype phrases, ensure hashtags) — followed by re-critique. Post stores `critic_rounds`, `revision_count`, `grounding`, `provenance`.
- **Second deterministic template set** (A/B) covering insight, framework and story; engine picks the lowest-similarity variant so re-runs produce fresh hooks and bodies; LLM drafts that are too similar fall back to a fresh deterministic variant.
- **Richer analysis**: 5-bar voice fingerprint (directness, evidence, storytelling, conversation, authority), repeated key phrases, typed proof bank (`stat` / `quote` / `story`), 6-slot content plan, `profile_model`, average hashtags, link ratio, reading time.
- **LLM router v2** (`llm.py`): ordered primary + up to 3 fallback providers, exponential-backoff retries for retryable errors, circuit breaker, SQLite response cache with TTL, daily call budget, one JSON repair attempt, redacted call telemetry in `llm_calls`.
- **Database v2** (`db.py`): `PRAGMA user_version` migrations from v1; new tables `feedback`, `llm_calls`, `llm_cache`, `publish_attempts`, `events`; new post columns `critic_rounds`, `revision_count`, `grounding`, `provenance`, `similarity`.
- **Feedback memory**: approve/edit/reject/publish actions recorded with reasons/details; bundle returns `feedback_summary` and `metrics`; UI shows a Feedback memory card.
- **Idempotent publishing and retries**: repeat publish on a published post returns `already_published` without a new API call; every attempt recorded in `publish_attempts`; transient LinkedIn failures (408/425/429/5xx/network) retry with backoff; non-retryable errors fail fast.
- **HTTP hardening** (`server.py`): CSP, nosniff, no-referrer, permissions policy, per-request `X-Request-Id`, per-IP POST rate limiter with `429` + `Retry-After`, configurable body limit, request ID in error payloads.
- **New endpoints**: `GET /api/metrics` (global counters + router health), `GET /api/profiles/{id}/export` (self-contained JSON export with attachment header), `POST /api/profiles/{id}/run` accepts `{ "use_llm": false }`.
- **UI v2**: shield pill/chip and Content shield card, fingerprint bars, proof bank with type labels, content plan list, feedback memory card, LLM usage chip, provenance/revision badges, grounding score and pass/needs-review badge, revision details, ungrounded-number warnings, Export JSON link, clearer manual-export button label.
- **Tests**: 27 new tests in `tests/test_v2.py` (total 44).
- **Documentation pack**: `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/OPERATIONS.md`, `docs/HANDOFF.md`, `CHANGELOG.md`; rewritten README; workspace `START_HERE.md`; upstream tracker `stack/track_upstream.py` + `stack/UPSTREAM_STATUS.md`; Q&A entry for prompt injection and grounding.

### Changed

- `Settings` extended with LLM router, publish retry, rate limit and body size fields; `LLMProvider` dataclass and `llm_providers` property.
- `engine.edit_post` now recomputes critic/grounding/similarity and records feedback.
- `engine.reject_post` records the reason in `feedback`.
- `publisher.build_commentary` strips control characters and uses hardened hashtag sanitising.
- Unreachable LLM messages are now prefixed `unavailable: ...` and include provider/purpose details.
- `server` body limit and rate limit come from settings instead of module constants.

### Fixed

- Re-run duplication: repeated deterministic runs previously produced identical hooks/bodies; now variant rotation + dedupe prevents that.
- Grounding feedback after human edits: edits previously kept a stale critic; now the critic is recomputed.
- Manual-export button label no longer says "Publish to LinkedIn" when credentials are not configured.
- SVG/UI text safety re-verified with sanitisation.

### Security

- All LLM prompts wrap untrusted profile/post/draft text and include a non-negotiable data-only security rule.
- Model output containing injection patterns is dropped; HTML/script tags are stripped before storage.
- Publish errors and LLM errors are redacted before logging.
- Existing v1 database files upgrade without data loss (tested).

## [1.0.0] — 2026-12-16

First release of ProfileForge (Project 01).

### Added

- Local Python stdlib HTTP server + offline SPA, SQLite storage, ingest for pasted text (`---`), LinkedIn `Shares.csv`, JSON and fictional demo profile.
- Deterministic voice analysis (sentence length, person ratios, question/story/data ratios, hooks, cadence, themes, strongest lines), optional free OpenAI-compatible LLM enrichment.
- Multi-agent pipeline: Scout, VoiceAnalyst, Strategist, IdeaMiner, PostWriter (insight/framework/story), VisualDirector (SVG + optional Pillow PNG 1200×627), Critic, ApprovalGate, Editor, Publisher.
- Approval state machine with HTTP 409 for unapproved publishing; manual export default; official LinkedIn REST API publishing with PNG upload when credentials exist.
- 17 tests covering ingest, pipeline, visuals, approval/edit/reject, LLM fallback and mocked publisher/API.
- n8n workflow JSONs (`profileforge-run.json`, `profileforge-publish.json`).
- QA entry, root README/AGENTS sections, local `n8n-originals/` bundle.
