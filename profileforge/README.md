# ProfileForge — LinkedIn Authority Engine

ProfileForge is the first project in N8N-originals. Give it a LinkedIn profile's own posts (pasted, CSV export or JSON). It reverse-engineers that person's voice, runs a multi-agent drafting pipeline, renders a custom visual for every post, and queues drafts for human approval before anything is published.

It is local-first and free-first: Python standard library only (Pillow optional for PNG), SQLite storage, offline SVG/PNG visuals, no scraped LinkedIn data, no paid API required.

## Pipeline

```text
Profile URL + own posts (paste / CSV / JSON / demo)
        |
        v
[Scout] ingest + normalise posts
        |
        v
[VoiceAnalyst]  ->  [Strategist]  ->  [IdeaMiner]
 voice signals       LLM enrichment   themes, hooks,
 (local metrics)     (optional, free  proof lines,
                      OpenAI-compat)  angles
        |
        v
[PostWriter]  ->  [VisualDirector]  ->  [Critic]
 3 drafts          SVG + PNG card       scores + notes
        |
        v
[ApprovalGate]  pending_approval  (nothing posts automatically)
        |
   human approves / edits / rejects
        |  (edit resets approval)
        v
[Publisher]  manual export (default)  OR  official LinkedIn REST API
```

## Multi-agent roles

| Agent | File | Job |
|---|---|---|
| Scout | `engine.py` | Validates and stores the profile and its content items. |
| VoiceAnalyst | `agents.py` | Measures sentence length, first/second-person use, question, story and data ratios, hooks and cadence. |
| Strategist | `agents.py` + `llm.py` | Optional free LLM enrichment: pillars, beliefs, audience, tone rules, angles. Falls back cleanly when no LLM is reachable. |
| IdeaMiner | `agents.py` | Extracts recurring themes, hook types, strongest proof lines and top posts. |
| PostWriter | `agents.py` | Writes three drafts (insight, framework, story). Uses an LLM when configured; otherwise a deterministic template writer. |
| VisualDirector | `renderer.py` | Renders a 1200×627 quote card as SVG (always) and PNG (with Pillow), with deterministic palettes and escaped text. |
| Critic | `agents.py` | Scores hook, specificity, voice match and CTA; adds concrete notes. |
| ApprovalGate | `engine.py` | Enforces `pending_approval` → `approved` → publish. Editing an approved post resets approval. |
| Editor | `engine.py` | Applies human edits, re-renders the visual and resets approval. |
| Publisher | `publisher.py` | Uses the official LinkedIn REST API when credentials exist; otherwise returns a copy/download export. Never fakes a publish. |

Every step writes to the `agent_logs` table and appears in the UI agent trace.

## Quick start

```bash
# 1. Optional but recommended for PNG rendering:
python3 -m pip install --user -r profileforge/requirements.txt

# 2. Start the app (bind localhost for private use):
python3 -m profileforge.server --host 127.0.0.1 --port 8765

# On a preview VM or Docker network:
python3 -m profileforge.server --host 0.0.0.0 --port 8765
```

Open `http://localhost:8765/`. Click **Load demo profile** (fictional 8-post profile), then **Analyze & generate drafts**. Approve a draft, then **Publish to LinkedIn** to see manual export mode.

State is stored in `profileforge/data/profileforge.db` plus rendered files in `profileforge/data/images/` (both gitignored).

## Free LLM enrichment (optional)

Set any OpenAI-compatible endpoint. Examples:

```bash
# Local Ollama (fully free, private)
export PROFILEFORGE_LLM_BASE_URL=http://127.0.0.1:11434/v1
export PROFILEFORGE_LLM_MODEL=<a-model-you-pulled>

# Groq free tier (quota-limited)
export PROFILEFORGE_LLM_BASE_URL=https://api.groq.com/openai/v1
export PROFILEFORGE_LLM_API_KEY=...
export PROFILEFORGE_LLM_MODEL=<model>
```

Without these, ProfileForge works offline with the deterministic engine. When the endpoint fails, the run still completes and the log shows why.

## Input options (no LinkedIn scraping)

ProfileForge does not log in to LinkedIn, scrape profiles or bypass any access control. Use data you own:

1. **LinkedIn data export** — request "Get a copy of your data", then upload `Shares.csv` (or paste it). The importer reads `ShareCommentary`, dates and engagement columns when present.
2. **Paste posts** — separate each post with a line containing `---`.
3. **JSON** — object with profile metadata and a `posts`/`content` list (see `fixtures/demo_profile.json`).
4. **Demo profile** — `fixtures/demo_profile.json`, fictional data for testing.

Limits: 200 posts, 5,000 characters per post, 2 MB request body.

## Publishing

Default mode needs no credentials. After approval, **Publish to LinkedIn** returns a manual export with the exact post text and visual URLs, so you can copy the text and attach the PNG yourself.

To publish automatically through the official API, create a LinkedIn app with the "Share on LinkedIn" product (scope `w_member_social`) and set:

```bash
export LINKEDIN_ACCESS_TOKEN=...
export LINKEDIN_AUTHOR_URN=urn:li:person:YOUR_ID
# Optional: export LINKEDIN_VERSION=202506
```

Then the publisher uploads the rendered PNG through the LinkedIn Images API and creates the post through `POST /rest/posts`. Every publish call is blocked unless the post status is `approved` or `publish_failed`. The LinkedIn API is versioned and changes over time; update `LINKEDIN_VERSION` if LinkedIn requires it.

Safety rules built in: no secrets in code or database; error messages never print tokens; a published post cannot be edited or rejected; unapproved posts return HTTP 409.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Engine and publisher mode. |
| GET | `/api/demo` | Fictional demo profile. |
| POST | `/api/profiles` | Create profile and run the full pipeline. Body: `{profile_url, name, headline, about, content_text, source}` or `{demo: true}`. Returns the bundle. |
| GET | `/api/profiles` | Recent profiles. |
| GET | `/api/profiles/{id}` | Full bundle: profile, analysis, posts, logs, runs. |
| POST | `/api/profiles/{id}/run` | Run the pipeline again for a saved profile. |
| POST | `/api/posts/{id}/approve` | `pending_approval` → `approved`. |
| POST | `/api/posts/{id}/reject` | Reject a non-published post. |
| POST | `/api/posts/{id}/edit` | `{hook?, body?, hashtags?}`; re-renders visual and resets approval. |
| POST | `/api/posts/{id}/publish` | Publish an approved post (manual export or LinkedIn API). |
| GET | `/api/images/{file}` | Serve a rendered SVG/PNG. |

## n8n workflows

Import these files into n8n (Workflows → Import from File):

- `workflows/profileforge-run.json` — POST webhook `profileforge/run` → calls `POST /api/profiles` → returns drafts and analysis.
- `workflows/profileforge-publish.json` — POST webhook `profileforge/publish` with `{ "post_id": "..." }` → calls `POST /api/posts/{id}/publish` → returns the result.

The workflow URLs use `http://host.docker.internal:8765`. Replace that host with your ProfileForge URL if n8n runs on another machine. Keep the approval step in the ProfileForge UI (or an n8n approval step) so the API never receives a publish call before a human approves.

These workflow files were prepared for n8n import, but no live n8n instance was available in this workspace, so they were not executed in n8n. Validate them with n8n's workflow validation after import.

## Tests

```bash
python3 -m unittest discover -s profileforge/tests -v
```

Covers ingest formats and limits, deterministic analysis and drafting, rendered SVG/PNG, approval state machine, edit/reject flows, LLM fallback, publisher payloads with a mocked LinkedIn API, and an end-to-end HTTP API test.

## Limits and honest status

- LinkedIn profile scraping is intentionally not implemented. Use your own export or paste your posts.
- The deterministic writer produces structured drafts for human approval, not final ghostwritten copy. Connect a free LLM endpoint for stronger voice matching.
- Live LinkedIn publishing was tested only with mocks here, because no LinkedIn credentials exist in this workspace.
- There is no scheduler or job queue yet; each run is triggered by the UI, API or n8n webhook.
- The server has no user login. Run it locally or behind your own access control. Do not expose it to the public internet without adding authentication.
- Metrics come from the supplied content only. No analytics scraping or engagement prediction.
