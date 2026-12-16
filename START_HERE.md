# START HERE

Read this page first. It gives any human or AI agent the full map of this workspace in about two minutes.

Updated: 2026-12-16 · ProfileForge version: **2.0.0**

## What this repository holds

This repository is the **cinema-video-studio1** project plus the **N8N-originals** workspace additions built here:

| Area | Path | What it is |
|---|---|---|
| Skills library | `skills/` | 153 curated free agent skills (n8n official + community, engineering, security, design, media). A flat install copy is in `.claude/skills/`. |
| Skill catalog and upstream pins | `skills/CATALOG.md`, `skills/UPSTREAM.json` | Full list, licences and pinned commits for every upstream repo. |
| Free stack map | `stack/FREE_STACK.md`, `stack/UPSTREAM_STATUS.md`, `stack/install-free-stack.sh`, `stack/track_upstream.py` | Free-first tool choices, readiness checks, and a no-key upstream update tracker. |
| Q&A knowledge base | `qa/` | Question → answer entries grouped by field, with CLI (`qa/qa.py`) and offline viewer (`qa/index.html`). |
| Project 01 | `profileforge/` | **ProfileForge** — a local-first, free-first, prompt-injection-shielded LinkedIn authority engine with multi-agent drafting, grounded critique, visuals, approval gate and optional official publishing. |
| Agent rules | `AGENTS.md` | How to pick skills, engineering workflow, project rules. |

The cinema studio code (video pipeline, Remotion, Telegram worker, workflows) is unchanged and documented in the root `README.md` and `docs/`.

## Read order

1. `START_HERE.md` (this file).
2. `AGENTS.md` — skills-first workflow and project rules.
3. `stack/FREE_STACK.md` — free tools and quotas; read before adding any service.
4. `profileforge/README.md` — what ProfileForge is and how to run it.
5. `profileforge/docs/ARCHITECTURE.md` — modules, data flow, state machine, DB schema, agent contracts, decisions.
6. `profileforge/docs/SECURITY.md` — threat model and implemented controls.
7. `profileforge/docs/OPERATIONS.md` — configuration, free LLM chain, publishing, n8n, troubleshooting.
8. `profileforge/docs/HANDOFF.md` — current status, invariants, roadmap for the next agent.
9. `profileforge/CHANGELOG.md` — version history.
10. `skills/CATALOG.md` and `qa/` — when you need a skill or a solved answer.

## Fast commands

```bash
# Run ProfileForge (offline deterministic mode needs no keys)
python3 -m profileforge.server --host 127.0.0.1 --port 8765

# On a preview VM
python3 -m profileforge.server --host 0.0.0.0 --port 3001

# Run all ProfileForge tests (44 tests; 17 core + 27 advanced)
python3 -m unittest discover -s profileforge/tests -v

# Check installed free tools
bash stack/install-free-stack.sh --check

# Refresh upstream skill update status (uses git ls-remote; no API key)
python3 stack/track_upstream.py

# Q&A base
python3 qa/qa.py find "prompt injection"
python3 qa/qa.py serve --port 8000
```

## Non-negotiable rules

- **Free-first.** Every dependency must be open source or a free tier, and the app must work with zero keys (local deterministic engine + manual export).
- **No LinkedIn scraping.** Use your own data export (`Shares.csv`), pasted posts, JSON or the fictional demo.
- **Human approval before publishing.** No draft is published without `approved` status. Editing an approved post resets approval.
- **Untrusted text stays untrusted.** Every ingested string is screened for prompt injection and wrapped in `<untrusted_data>` blocks before it enters an LLM prompt.
- **No invented facts.** The critic checks numbers in each draft against the author's own source posts. Ungrounded numbers are flagged in the UI and stored on the post.
- **Keys never enter files or logs.** Put secrets in environment variables only. Error paths are redacted.
- **Deterministic fallback always exists.** An unreachable model never fails a run; the log shows why the fallback was used.
- **Honest reporting.** If something was not tested live (n8n workflow, real LinkedIn post), say so.

## Current status

- ProfileForge v2.0.0 is implemented, covered by 44 passing tests, and served as an offline SPA.
- Database uses versioned SQLite migrations (`PRAGMA user_version = 2`); existing v1 databases upgrade in place.
- Live LinkedIn publishing is implemented but tested with mocks only (no credentials here).
- The two n8n workflow JSONs are ready for import but have not run on a live n8n instance.
- Push to `piyushmal13/N8N-originals` is blocked from this VM (no credentials). A ready bundle lives in `n8n-originals/` (ignored by this repo).

## Next steps (priority order)

1. Push `n8n-originals/` to `piyushmal13/N8N-originals` from a machine with Git credentials.
2. Import `profileforge/workflows/*.json` into a live n8n instance and run one end-to-end flow.
3. Add real `LINKEDIN_ACCESS_TOKEN` / `LINKEDIN_AUTHOR_URN` in a safe environment to validate live publishing.
4. Add authentication before exposing the server beyond localhost.
5. Add scheduling (n8n Schedule Trigger or cron) for repeat runs, using the feedback memory already stored in SQLite.

## Where outputs live

- Runtime DB and images: `profileforge/data/` (gitignored).
- Preview screenshots: `out/` (gitignored).
- Local N8N-originals bundle: `n8n-originals/` (gitignored by this repo; own git repo).
