# ProfileForge Handoff (v2.0.0)

Everything a new engineer or AI agent needs to continue this project without guessing.

Updated: 2026-12-16 · Version: 2.0.0 · Tests: 44 passing (`python3 -m unittest discover -s profileforge/tests -v`)

## 1. What exists now

- Full local-first ProfileForge app at `profileforge/`:
  - `config.py` (settings + provider chain), `security.py` (prompt-injection screening, sanitising, grounding, similarity), `db.py` (SQLite v2 migrations and telemetry), `llm.py` (free-first multi-provider router), `agents.py` (analysis, drafting, critique, repair, revision), `renderer.py` (SVG/PNG), `publisher.py` (manual export + official LinkedIn API with retries), `engine.py` (orchestration, state machine, feedback memory, export/metrics), `server.py` (hardened HTTP server with rate limiting and security headers).
  - Offline UI in `static/` showing shield status, voice fingerprint, proof bank, content plan, critic grounding/pass state, revision info, feedback memory, agent trace, export button.
  - 17 core tests (`tests/test_engine.py`) + 27 advanced tests (`tests/test_v2.py`).
  - Docs: `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/OPERATIONS.md`, `docs/HANDOFF.md`, `CHANGELOG.md`, plus this README.
- Workspace additions: `START_HERE.md`, 153-skill library (`skills/`, flat copy `.claude/skills/`), Q&A base (`qa/`), free stack map/scripts (`stack/`), skills upstream tracker (`stack/track_upstream.py`, `stack/UPSTREAM_STATUS.md`).
- Local `N8N-originals/` bundle updated with skills, stack, QA and ProfileForge (own git repo, ignored by this repo).

## 2. Invariants (do not break)

1. **Zero-key operation.** With no env vars, demo/import → deterministic drafts → manual export must work end to end. Tests cover this.
2. **Approval gate.** Only `pending_approval → approved` by explicit approve. Publish only for `approved` / `publish_failed`. Edit resets approval and recomputes critic. Published posts reject edit/reject with 409. Repeat publish returns `already_published` and makes no API call.
3. **Untrusted text discipline.** Any prompt that includes profile/post/draft text must wrap it with `security.wrap_untrusted` and include `PROMPT_GUARD`. Never interpolate raw ingested text into a system prompt.
4. **Grounded numbers.** Drafts must not introduce numbers absent from source posts (structural 1–5 and number words handled). Keep `critique` grounding + revision plan behaviour; edits must recompute grounding.
5. **Deterministic fallback.** `llm.chat_json` never raises; `enrich`/`draft_posts`/`revise_with_llm` return `None` or fallback on any model problem. Do not let LLM errors fail a run.
6. **Migrations are additive.** Never edit v1/v2 migration code. Add `_migration_v3`, bump `SCHEMA_VERSION` to 3, update `POST_FIELDS`/`serialize_post`/`insert_post` if post columns change. Test fresh + v1 upgrade.
7. **Secrets stay in env.** No tokens in code, DB, logs, UI or commits. Redact errors before storing.
8. **Honest publisher.** No credentials → `mode: "manual"`, `published: false`. Never fake LinkedIn success.
9. **All UI data via `textContent`/`h()`.** Keep CSP `script-src 'self'`; no inline scripts or inline event attributes.
10. **Free-first.** Do not add a paid dependency or a required external account. New services must be optional and free-tier/open-source, with deterministic fallback.

## 3. Commands

```bash
# Tests (must pass before any handoff)
python3 -m unittest discover -s profileforge/tests -v

# Syntax checks
python3 -m py_compile profileforge/*.py profileforge/tests/*.py
node --check profileforge/static/app.js

# Run locally / preview
python3 -m profileforge.server --host 127.0.0.1 --port 8765
python3 -m profileforge.server --host 0.0.0.0 --port 3001

# Q&A base
python3 qa/qa.py build
python3 qa/qa.py find "profileforge"

# Stack tools
bash stack/install-free-stack.sh --check
python3 stack/track_upstream.py
```

## 4. Where to look for what

| Need | File |
|---|---|
| Add/change env settings | `profileforge/config.py` + `profileforge/.env.example` + `docs/OPERATIONS.md` |
| Tune prompts, analysis, critic, repair | `profileforge/agents.py` |
| Provider chain, cache, retries, budget | `profileforge/llm.py` |
| Prompt-injection patterns, sanitising, grounding | `profileforge/security.py` |
| Schema, queries, metrics | `profileforge/db.py` |
| State machine, pipeline, bundle, export | `profileforge/engine.py` |
| HTTP routes, headers, rate limit | `profileforge/server.py` |
| LinkedIn publish / manual export | `profileforge/publisher.py` |
| Visual cards | `profileforge/renderer.py` |
| UI | `profileforge/static/{index.html,app.js,styles.css}` |
| Tests | `profileforge/tests/test_engine.py`, `profileforge/tests/test_v2.py` |
| Docs / decisions | `profileforge/docs/*.md`, `profileforge/CHANGELOG.md` |

## 5. Known gaps and honest limits

- **N8N-originals push:** `git push https://github.com/piyushmal13/N8N-originals.git main` fails from this VM because no GitHub credentials exist here (`could not read Username`). The ready bundle is in `n8n-originals/` (own git repo, 1800+ files, includes skills/qa/stack/ProfileForge). Push it from a machine with credentials or connect that repo.
- **Live LinkedIn publishing:** implemented per official REST docs but only validated with mocks + retry tests. No real token exists here. Validate with a test post on a personal account before relying on it.
- **Live n8n:** `workflows/profileforge-run.json` and `profileforge-publish.json` have not been executed on an n8n instance (none available). Import, validate and test on your n8n.
- **No login/auth:** the server is intended for localhost/trusted networks. Add auth (reverse proxy or session layer) before public exposure.
- **No scheduler:** runs are manual/API/n8n triggered. Feedback memory and variant rotation are ready for scheduled re-runs.
- **Grounding is numeric only:** non-numeric claims rely on critic prompts and human review.
- **Voice fingerprint is heuristic:** bars are transparent ratios/scores, not a trained model.
- **No live LLM call in tests:** router tests mock `_http_post_json`; pipeline tests patch `agents.chat_json` for the revision path. One test hits an unreachable local port to prove fallback. Live provider behaviour depends on your endpoint.

## 6. Recommended next work (in order)

1. **Push the N8N-originals bundle** from a credentialed machine; keep this repo's branch updated via PR.
2. **Run the n8n workflows live:** import both JSONs, run `profileforge/run` with `{demo: true}`, then approve via UI and call `profileforge/publish` with the post id. Record any n8n validation findings in `qa/`.
3. **Validate linkedin publish** with a real token and a private/self-only test post if possible; check image upload polling and `LinkedIn-Version`. Document findings in `docs/OPERATIONS.md`.
4. **Add authentication option:** e.g. `PROFILEFORGE_API_TOKEN` checked on `/api/*` (except static/health) with constant-time compare; update UI to send it and CSP-safe login prompt. Add tests; document threat model change.
5. **Add scheduling:** either an n8n Schedule Trigger calling `/api/profiles/{id}/run` or a small CLI command that reuses `engine.run_pipeline`; one-click "Generate next 3" is already possible via UI rerun. Include a throttle so runs do not exceed budget.
6. **Feedback-driven drafting:** use `feedback_summary` (rejection reasons, edit patterns) to bias future variant selection or enrich prompts (e.g. append recent rejection reasons as "avoid these mistakes"). Keep deterministic fallback.
7. **Optional image sourcing:** user asked for rendered or sourced images. Rendering is implemented. If adding sourced images (e.g. Wikimedia/Openverse), download only to `images_dir` with size/MIME checks and attribution stored on the post; keep it optional/free and never scrape LinkedIn.
8. **Multi-profile dashboard:** `/api/profiles` exists; a simple profile switcher in the UI and a global metrics view can reuse `/api/metrics`.

## 7. How to change things safely

- **Prompt or agent change:** update `agents.py`, keep function signatures backward compatible (optional keyword args), add a test in `test_v2.py`, run all tests.
- **New DB field:** additive migration, `serialize_post` fallback, verify with `DatabaseV2Tests.test_migration_from_v1_database` pattern.
- **New provider:** add env fallback slots or config fields; test retry/fallback with mocked `_http_post_json`.
- **New POST route:** register in `_route_post`; rate limiting is automatic at the top of `_route_post`. Return via `_json`; raise `engine.NotFoundError`/`InvalidStateError`/`ValueError` for 404/409/400.
- **UI change:** keep all data in `textContent`/`h()`, keep `script-src 'self'` working, run `node --check profileforge/static/app.js`, then verify in a browser preview (load demo → run → approve → publish/manual) and check `out/` screenshots.
- **Docs:** update README/ARCHITECTURE/SECURITY/OPERATIONS/CHANGELOG when behaviour changes. Add a Q&A entry for anything another agent might need to know later.

## 8. Definition of done for future changes

- All 44+ tests pass; new behaviour has a focused test.
- Demo run works in a fresh temp data dir with zero env vars.
- No secrets in diff; `git diff` reviewed.
- Docs updated; `START_HERE.md` status still accurate.
- `qa/qa.py build` passes if Q&A changed.
- Preview UI checked in browser if UI changed; report what was actually observed and what was not tested live.
