# ProfileForge — LinkedIn Authority Engine (v2.0.0)

ProfileForge is Project 01 in N8N-originals. Give it a LinkedIn profile's own posts (pasted, CSV export, JSON or bundled demo). It screens untrusted text, reverse-engineers the author's voice, builds a proof bank and content plan, runs a grounded multi-agent drafting pipeline, renders a custom visual per post, and queues drafts for human approval before anything is published.

It is **local-first** and **free-first**: Python standard library only (Pillow optional for PNG), SQLite storage, offline SVG/PNG visuals, optional free OpenAI-compatible LLM chain with deterministic fallback, no scraped LinkedIn data, no paid API required.

## Documentation map

| Document | Purpose |
|---|---|
| `docs/ARCHITECTURE.md` | Modules, data flow, state machine, DB schema, agent contracts, decisions (ADRs). |
| `docs/SECURITY.md` | Threat model and implemented controls, with test evidence and limits. |
| `docs/OPERATIONS.md` | Configuration, free LLM chain, publishing, n8n, backup, troubleshooting. |
| `docs/HANDOFF.md` | Current status, invariants and next steps for the next engineer/agent. |
| `CHANGELOG.md` | Version history (v2.0.0 and v1.0.0). |
| `../START_HERE.md` | Workspace-wide orientation. |

## Pipeline

```text
Profile URL + own posts (paste / CSV / JSON / demo)
        |
        v
[Scout] ingest + normalise posts
        |
        v
[Shield] screen untrusted text for prompt injection  (security.py)
        |
        v
[VoiceAnalyst]  ->  [Strategist]        ->  [IdeaMiner]
 voice signals       LLM enrichment          themes, key phrases, hooks,
 fingerprint         (optional, free         proof bank, 6-slot content plan
                     provider chain)
        |
        v
[PostWriter] --> [Critic] --> [Reviser] --> [VisualDirector]
 3 drafts        scores,       one LLM or     SVG + PNG card
 LLM or local    grounding,    micro-repair
 templates       dedupe        pass, then
                              re-critique
        |
        v
[ApprovalGate]  pending_approval  (nothing posts automatically)
        |
   human approves / edits / rejects    (edit recomputes critic + resets approval)
        |
        v
[Publisher]  manual export (default)  OR  official LinkedIn REST API (retries, idempotent)
```

## Multi-agent roles

| Agent | File | Job |
|---|---|---|
| Scout | `engine.py` | Validates and stores the profile and its content items. |
| Shield | `security.py` + `agents.py` | Detects and neutralises prompt-injection patterns; wraps all untrusted text in `<untrusted_data>` blocks. |
| VoiceAnalyst | `agents.py` | Measures sentence length, person ratios, question/story/data ratios, hooks, cadence, plus a 5-bar heuristic voice fingerprint. |
| Strategist | `agents.py` + `llm.py` | Optional free LLM enrichment (pillars, beliefs, audience, tone rules, angles). Falls back cleanly when no provider is reachable or the daily budget is spent. |
| IdeaMiner | `agents.py` | Extracts recurring themes, key phrases, hook types, strongest lines, a typed proof bank and a 6-slot content plan. |
| PostWriter | `agents.py` | Writes three drafts (insight, framework, story). Uses an LLM when configured; otherwise deterministic templates that rotate between two full sets to keep re-runs fresh. |
| Critic | `agents.py` | Scores hook, specificity, voice match, CTA and grounding (numbers vs source posts); flags banned hype phrases and duplicate similarity; returns a revision plan. |
| Reviser | `agents.py` + `engine.py` | One bounded revision pass when the critic fails a draft: an LLM revision (for LLM drafts) or deterministic micro-repairs (shorten hook, add closing question, strip hype). Then re-critique. |
| VisualDirector | `renderer.py` | Renders a 1200×627 quote card as SVG (always) and PNG (with Pillow), with deterministic palettes and escaped text. |
| ApprovalGate | `engine.py` | Enforces `pending_approval` → `approved` → publish. Editing resets approval and recomputes the critic. |
| Editor | `engine.py` | Applies human edits, re-renders the visual, recomputes critic/grounding, resets approval, records feedback. |
| Publisher | `publisher.py` + `engine.py` | Uses the official LinkedIn REST API when credentials exist (transient-error retries, idempotent repeat calls); otherwise returns a copy/download export. Never fakes a publish. |

Every step writes to `agent_logs` and appears in the UI agent trace. Lifecycle events also go to the `events` table.

## Quick start

```bash
# 1. Optional but recommended for PNG rendering:
python3 -m pip install --user -r profileforge/requirements.txt

# 2. Start the app (bind localhost for private use):
python3 -m profileforge.server --host 127.0.0.1 --port 8765

# On a preview VM or Docker network:
python3 -m profileforge.server --host 0.0.0.0 --port 8765
```

Open `http://localhost:8765/`. Click **Load demo profile** (fictional 8-post profile), then **Analyze & generate drafts**. Approve a draft, then **Prepare manual export** to see the copy/download panel.

State is stored in `profileforge/data/profileforge.db` plus rendered files in `profileforge/data/images/` (both gitignored). Data location can be changed with `PROFILEFORGE_DATA_DIR`.

## Free LLM chain (optional)

Set any OpenAI-compatible endpoint as the primary provider, plus up to three fallbacks. All are free-tier or local options. Without them, ProfileForge works offline with the deterministic engine.

```bash
# Primary: local Ollama (fully free, private)
export PROFILEFORGE_LLM_BASE_URL=http://127.0.0.1:11434/v1
export PROFILEFORGE_LLM_MODEL=<a-model-you-pulled>

# Fallback 1: Groq free tier (quota-limited)
export PROFILEFORGE_LLM_FALLBACK_1_BASE_URL=https://api.groq.com/openai/v1
export PROFILEFORGE_LLM_FALLBACK_1_MODEL=<model>
export PROFILEFORGE_LLM_FALLBACK_1_API_KEY=...

# Fallback 2: OpenRouter free models (quota-limited)
export PROFILEFORGE_LLM_FALLBACK_2_BASE_URL=https://openrouter.ai/api/v1
export PROFILEFORGE_LLM_FALLBACK_2_MODEL=<free-model-id>
export PROFILEFORGE_LLM_FALLBACK_2_API_KEY=...
```

Router behaviour (`llm.py`):

- Ordered attempts: primary → fallback-2 → fallback-3 → fallback-4.
- Retries with exponential backoff for 429/425/408/5xx/network errors (`PROFILEFORGE_LLM_MAX_RETRIES`, default 2).
- Circuit breaker skips a provider for `PROFILEFORGE_LLM_CIRCUIT_SECONDS` (default 120s) after two failed calls.
- SQLite response cache keyed by provider + model + prompt hash, TTL `PROFILEFORGE_LLM_CACHE_TTL_SECONDS` (default 24h).
- Daily budget `PROFILEFORGE_LLM_DAILY_BUDGET` (default 200 network calls/day) to protect free quotas.
- Strict JSON extraction with one repair attempt; every call is logged to `llm_calls`.
- Any failure returns `(None, "unavailable: ...")`; the pipeline continues with deterministic output and logs the reason.

See `docs/OPERATIONS.md` for provider base URLs and tuning.

## Input options (no LinkedIn scraping)

ProfileForge does not log in to LinkedIn, scrape profiles or bypass any access control. Use data you own:

1. **LinkedIn data export** — request "Get a copy of your data", then upload `Shares.csv` (or paste it). The importer reads `ShareCommentary`, dates and engagement columns when present.
2. **Paste posts** — separate each post with a line containing `---`.
3. **JSON** — object with profile metadata and a `posts`/`content` list (see `fixtures/demo_profile.json`).
4. **Demo profile** — `fixtures/demo_profile.json`, fictional data for testing.

Limits: 200 posts, 5,000 characters per post, request body limit `PROFILEFORGE_MAX_BODY_BYTES` (default 2 MB).

## Security highlights

- **Prompt-injection defence:** pattern detection, neutralisation, `<untrusted_data>` wrapping, output sanitising, and a system rule that forbids following embedded instructions.
- **Grounding:** every number in a draft is checked against the author's source posts (structural list numbers 1–5 and number words are handled). Fabricated numbers are flagged on the post and shown before approval.
- **Approval gate and idempotency:** publishing requires `approved`; repeat publish on a published post returns `already_published` without a second API call; every attempt is recorded.
- **HTTP hardening:** strict CSP, nosniff, no-referrer, permissions policy, request IDs, per-IP write rate limit, body size cap, path traversal guards, generic 500 errors.
- **Secrets:** environment variables only; error text redacted before logging; no keys in the database.

Full detail and test evidence: `docs/SECURITY.md`.

## Publishing

Default mode needs no credentials. After approval, **Prepare manual export** returns a manual export with the exact post text and visual URLs.

To publish automatically through the official API, create a LinkedIn app with the "Share on LinkedIn" product (scope `w_member_social`) and set:

```bash
export LINKEDIN_ACCESS_TOKEN=...
export LINKEDIN_AUTHOR_URN=urn:li:person:YOUR_ID
# Optional: export LINKEDIN_VERSION=202506
```

The publisher uploads the rendered PNG through the LinkedIn Images API and creates the post through `POST /rest/posts`. Transient failures retry with backoff (`PROFILEFORGE_PUBLISH_RETRIES`, default 2). Safety rules: unapproved posts return HTTP 409; a published post cannot be edited or rejected; a repeat publish returns `already_published`; provider error text never includes tokens.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Engine, LLM router, publisher, security mode, schema version. |
| GET | `/api/metrics` | Aggregate counters: profiles, content, runs, posts by status, avg critic score, LLM usage, feedback, publish attempts. |
| GET | `/api/demo` | Fictional demo profile. |
| GET | `/api/profiles` | Recent profiles. |
| POST | `/api/profiles` | Create profile and run the full pipeline. Body: `{profile_url, name, headline, about, content_text, source}` or `{demo: true}`. Returns the bundle. |
| GET | `/api/profiles/{id}` | Full bundle: profile, analysis, posts, logs, runs, feedback_summary, metrics, events. |
| GET | `/api/profiles/{id}/export` | Download a self-contained JSON export (`format: profileforge-export/2`). |
| POST | `/api/profiles/{id}/run` | Run the pipeline again for a saved profile. Optional body `{ "use_llm": false }`. |
| POST | `/api/posts/{id}/approve` | `pending_approval` → `approved`. |
| POST | `/api/posts/{id}/reject` | Reject a non-published post (`{reason?}`). |
| POST | `/api/posts/{id}/edit` | `{hook?, body?, hashtags?}`; re-renders visual, recomputes critic, resets approval. |
| POST | `/api/posts/{id}/publish` | Publish an approved post (manual export or LinkedIn API); idempotent once published. |
| GET | `/api/images/{file}` | Serve a rendered SVG/PNG. |

Errors include `{error, request_id}`. Mutating routes are rate-limited per IP (`429` + `Retry-After`).

## Database

SQLite file `profileforge.db`, versioned with `PRAGMA user_version`.

Tables: `profiles`, `content_items`, `runs`, `analyses`, `posts`, `agent_logs` (v1) and `feedback`, `llm_calls`, `llm_cache`, `publish_attempts`, `events` (v2). Posts gained `critic_rounds`, `revision_count`, `grounding`, `provenance`, `similarity`. Existing v1 databases migrate in place on startup; see `docs/ARCHITECTURE.md`.

## n8n workflows

Import these files into n8n (Workflows → Import from File):

- `workflows/profileforge-run.json` — POST webhook `profileforge/run` → calls `POST /api/profiles` → returns drafts and analysis.
- `workflows/profileforge-publish.json` — POST webhook `profileforge/publish` with `{ "post_id": "..." }` → calls `POST /api/posts/{id}/publish` → returns the result.

The workflow URLs use `http://host.docker.internal:8765`. Replace that host with your ProfileForge URL if n8n runs elsewhere. Keep approval in the ProfileForge UI (or an n8n approval step) so the API never receives a publish call before a human approves.

These workflow files were prepared for n8n import, but no live n8n instance was available in this workspace, so they were not executed in n8n. Validate them with n8n's workflow validation after import.

## Tests

```bash
python3 -m unittest discover -s profileforge/tests -v
```

44 tests:

- `tests/test_engine.py` (17): ingest formats/limits, deterministic pipeline, SVG/PNG, approval state machine, edit/reject flows, LLM fallback, publisher payloads with mocked LinkedIn API, end-to-end HTTP API.
- `tests/test_v2.py` (27): injection detection/neutralisation/secret redaction, grounded-number checks, prompt wrapping in LLM calls, repair and LLM revision loop, theme filtering, content plan quality, re-run variation and dedupe, router retry/fallback/cache/budget/repair/circuit breaker, v1→v2 migration, feedback memory/edit grounding/export/metrics, idempotent LinkedIn publish, publish retries, security headers/export/rate limit.

## Limits and honest status

- LinkedIn profile scraping is intentionally not implemented. Use your own export or paste your posts.
- The deterministic writer produces structured drafts for human approval, not final ghostwritten copy. Connect a free LLM endpoint for stronger voice matching.
- Voice fingerprint bars are transparent heuristics, not a trained model.
- Prompt-injection screening is defence in depth, not a proof of safety. Output sanitising, grounding, approval and offline fallback limit the impact.
- Live LinkedIn publishing was tested only with mocks here, because no LinkedIn credentials exist in this workspace.
- There is no scheduler or job queue yet; runs are triggered by the UI, API or n8n webhook.
- The server has no user login. Run it locally or behind your own access control.
- Metrics come from the supplied content only. No analytics scraping or engagement prediction.
- n8n workflow files have not been run on a live n8n instance.
