# Agent guide: skills-first, free-first

**Start here:** read `START_HERE.md` first — it gives the workspace map, read order, commands, invariants and current status in two minutes. Skills update tracking lives at `stack/UPSTREAM_STATUS.md` (refresh with `python3 stack/track_upstream.py`).

This workspace has a curated library of 153 free agent skills in `skills/`. A flat copy is installed in `.claude/skills/` for local agent discovery. The catalog is in `skills/CATALOG.md`.

## How to load a skill

1. Read the task and pick the smallest matching skill. Do not load the whole library.
2. Open its `SKILL.md` and follow it. Read its `references/` files only when the skill tells you to.
3. If no skill matches, continue with normal careful work. Do not invent a skill.

## n8n tasks (official protocol)

This project uses n8n. When working with workflows, nodes, expressions, or the n8n MCP tools, always start by loading `skills/n8n-official/using-n8n-skills-official/SKILL.md` and follow its routing into the matching capability skill before acting.

- Official n8n pack (Apache-2.0): `skills/n8n-official/` — workflow lifecycle, sub-workflows, expressions, node configuration, code nodes, loops, agents, AI nodes, error handling, credentials and security, binary data, data tables, debugging, extending MCP.
- Community pack (MIT): `skills/n8n-community/` — expression syntax, MCP tools expert, validation expert, workflow patterns, JavaScript/Python code, self-hosting, multi-instance, code tool, binary and data.
- Before you publish: run `validate_workflow`, then check `get_workflow_details` connections, then test with pinned data. Put secrets only in n8n credentials.
- For live work, connect an n8n instance (minimum 2.2.0) with the instance-level MCP server enabled. Example client config: `stack/mcp.example.json`.

## Software engineering workflow

For large tasks, use this order:

1. `skills/superpowers/brainstorming/SKILL.md` — understand the problem and options.
2. `skills/superpowers/writing-plans/SKILL.md` or `skills/mattpocock/to-spec/SKILL.md` — write the plan or spec.
3. `skills/mattpocock/tdd/SKILL.md` or `skills/superpowers/test-driven-development/SKILL.md` — build with tests.
4. `skills/superpowers/systematic-debugging/SKILL.md` — find the root cause before fixing.
5. `skills/superpowers/verification-before-completion/SKILL.md` — run the smallest real check before you report success.
6. `skills/mattpocock/code-review/SKILL.md`, `skills/security/static-analysis/SKILL.md` — review before merge.

The Matt Pocock pack is for real engineering control: `grill-me`, `grill-with-docs`, `domain-modeling`, `codebase-design`, `improve-codebase-architecture`, `diagnosing-bugs`, `to-tickets`, `triage`, `retro`, `handoff`, `writing-for-agents`.

## Design and frontend

- UI quality and design systems: `skills/uiux/` (`ui-ux-pro-max`, `ui-styling`, `design`, `design-system`, `brand`, `banner-design`, `slides`).
- React and Next.js: `skills/vercel/react-best-practices`, `composition-patterns`, `react-view-transitions`, `web-design-guidelines`.
- Visual polish: `skills/anthropic/frontend-design`, `theme-factory`, `brand-guidelines`.
- This cinema studio also uses Remotion: `skills/remotion/remotion-best-practices` and the other 14 Remotion skills.

## Documents and knowledge work

- Word, Excel, PowerPoint, PDF: `skills/anthropic/docx`, `xlsx`, `pptx`, `pdf`.
- Co-authoring and writing: `doc-coauthoring`, `internal-comms`.
- Build new skills and MCP servers: `skills/anthropic/skill-creator`, `mcp-builder`.
- Skill discovery: `skills/discovery/find-skills`, `skills/discovery/best-skills` (offline snapshot `best-100.csv`).

## Security review

Use `skills/security/` (Trail of Bits, CC BY-SA 4.0) for static analysis (CodeQL, Semgrep, SARIF), insecure defaults, supply-chain risk, property-based testing, patch validation, regression hunting, differential review, Semgrep rule authoring, smart-contract checks and modern Python.

## Free stack

Read `stack/FREE_STACK.md` before adding a service. Prefer open-source or free-tier tools, respect quotas, and never commit keys. Check readiness with:

```bash
bash stack/install-free-stack.sh --check
```

## Problem solving log (questions and answers)

Every solved problem can be stored in `qa/<field>/<slug>.md` with a question, an answer, tags and sources. Use the helper and viewer:

```bash
python3 qa/qa.py add --field n8n --question "..." --answer "..." --tags n8n,error --source https://...
python3 qa/qa.py find "validation"
python3 qa/qa.py serve --port 8000
```

Then open `qa/index.html` or `http://localhost:8000/`. Start each new problem by searching `qa/` first so the same problem is not solved twice.

## Project 01: ProfileForge v2 — LinkedIn Authority Engine

- Docs first: `profileforge/README.md` → `profileforge/docs/HANDOFF.md` → `docs/ARCHITECTURE.md` → `docs/SECURITY.md` → `docs/OPERATIONS.md` → `CHANGELOG.md`.
- Code: `profileforge/` — `server.py` (hardened HTTP + rate limit + CSP), `engine.py` (orchestration, approval state machine, revision loop, feedback memory, export/metrics), `agents.py` (VoiceAnalyst, Strategist, IdeaMiner, PostWriter, Critic, Reviser + Shield), `security.py` (prompt-injection screening, untrusted-data wrapping, grounding, similarity), `ingest.py` (paste / CSV / JSON / demo), `renderer.py` (SVG + PNG), `publisher.py` (official LinkedIn API with retries + idempotent ledger + manual export), `llm.py` (free-first primary + 3 fallback provider chain with cache, retries, circuit breaker and daily budget), `db.py` (SQLite migrations v2), `static/` (offline UI), `workflows/` (n8n JSON), `tests/` (44 tests).
- Run: `python3 -m profileforge.server --host 0.0.0.0 --port 3001` for preview, or `--host 127.0.0.1 --port 8765` locally. Tests: `python3 -m unittest discover -s profileforge/tests -v`.
- Rules: never bypass the approval gate; never scrape LinkedIn or bypass login; wrap any untrusted text in `security.wrap_untrusted` before it enters an LLM prompt; keep LLM and LinkedIn keys in environment variables only (see `profileforge/.env.example`); keep the publisher honest when credentials are missing; update docs and a Q&A entry when behaviour changes.
