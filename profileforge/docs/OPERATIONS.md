# ProfileForge Operations Guide (v2.0.0)

How to configure, run, back up, monitor, upgrade and troubleshoot ProfileForge. Everything works offline with zero keys; all external services are optional.

## 1. Prerequisites

- Python 3.10+ (standard library only). Pillow is optional and only needed for PNG output.
- A writable data directory (default: `profileforge/data/`, gitignored).
- Optional: an OpenAI-compatible LLM endpoint (local Ollama or a free-tier hosted provider).
- Optional: a LinkedIn access token for automatic publishing.

Install Pillow (recommended for PNG visuals):

```bash
python3 -m pip install --user -r profileforge/requirements.txt
```

## 2. Running

```bash
# Local only (default port 8765)
python3 -m profileforge.server --host 127.0.0.1 --port 8765

# On a preview VM or Docker network (do this only on trusted networks)
python3 -m profileforge.server --host 0.0.0.0 --port 3001

# Custom data directory
python3 -m profileforge.server --host 127.0.0.1 --port 8765 --data-dir /path/to/data
```

On startup the server initialises/migrates the database, prints the engine mode, provider count, budget, publisher mode and data directory. Health endpoint: `GET /api/health`.

## 3. Environment variables

All variables are optional. Copy `profileforge/.env.example` and export values in your shell, process manager or secrets store. Never commit real values.

| Variable | Default | Purpose |
|---|---|---|
| `PROFILEFORGE_DATA_DIR` | `profileforge/data` | Directory for the SQLite DB and rendered images. |
| `PROFILEFORGE_HOST` / `PROFILEFORGE_PORT` | `127.0.0.1` / `8765` | Server bind address (CLI flags override). |
| `PROFILEFORGE_LLM_BASE_URL` | empty | Primary OpenAI-compatible base URL (e.g. `http://127.0.0.1:11434/v1`). |
| `PROFILEFORGE_LLM_API_KEY` | empty | Key for primary provider (not needed for local Ollama). |
| `PROFILEFORGE_LLM_MODEL` | empty | Model name for primary provider. |
| `PROFILEFORGE_LLM_TIMEOUT` | `45` | Seconds per HTTP request. |
| `PROFILEFORGE_LLM_MAX_RETRIES` | `2` | Extra attempts per provider on retryable errors. |
| `PROFILEFORGE_LLM_BACKOFF_SECONDS` | `0.25` | Base exponential backoff (`0.25`, `0.5`, `1.0`…). |
| `PROFILEFORGE_LLM_DAILY_BUDGET` | `200` | Max non-cached LLM network calls per UTC day. |
| `PROFILEFORGE_LLM_CACHE_TTL_SECONDS` | `86400` | Response cache TTL; `0` disables caching. |
| `PROFILEFORGE_LLM_CIRCUIT_SECONDS` | `120` | Provider skip window after 2 failed calls; `0` disables. |
| `PROFILEFORGE_LLM_FALLBACK_1_BASE_URL` / `_MODEL` / `_API_KEY` | empty | Fallback provider 1. |
| `PROFILEFORGE_LLM_FALLBACK_2_BASE_URL` / `_MODEL` / `_API_KEY` | empty | Fallback provider 2. |
| `PROFILEFORGE_LLM_FALLBACK_3_BASE_URL` / `_MODEL` / `_API_KEY` | empty | Fallback provider 3. |
| `LINKEDIN_ACCESS_TOKEN` | empty | Official LinkedIn API bearer token (`w_member_social`). |
| `LINKEDIN_AUTHOR_URN` | empty | Author URN, e.g. `urn:li:person:XXXX`. |
| `LINKEDIN_VERSION` | `202506` | `LinkedIn-Version` header; update if LinkedIn requires a newer version. |
| `LINKEDIN_API_BASE` | `https://api.linkedin.com` | API base (override for testing/proxies). |
| `PROFILEFORGE_PUBLISH_IMAGE` | `1` | Set to `0` to publish text only without uploading the PNG. |
| `PROFILEFORGE_PUBLISH_RETRIES` | `2` | Retries for transient publish failures (429/5xx/network). |
| `PROFILEFORGE_PUBLISH_BACKOFF_SECONDS` | `0.5` | Base backoff for publish retries. |
| `PROFILEFORGE_RATE_LIMIT_PER_MINUTE` | `240` | Max POST requests per minute per client IP. |
| `PROFILEFORGE_MAX_BODY_BYTES` | `2000000` | Max request body size. |

## 4. Free LLM provider chain

Any provider that implements `POST {base_url}/chat/completions` with `choices[0].message.content` works. Free-tier quotas and availability are controlled by the providers; no free service guarantees unlimited use.

| Provider | Base URL | Notes |
|---|---|---|
| Ollama (local) | `http://127.0.0.1:11434/v1` | Fully free/private; no API key; needs a pulled model and enough RAM/VRAM. |
| Groq | `https://api.groq.com/openai/v1` | Free tier with rate limits; API key required. |
| OpenRouter | `https://openrouter.ai/api/v1` | Some models are free; API key required. |
| Cerebras | `https://api.cerebras.ai/v1` | Free tier with limits; API key required. |
| Mistral | `https://api.mistral.ai/v1` | Free tier with limits; API key required. |
| GitHub Models | `https://models.github.ai/inference` | Free with a GitHub account, rate-limited. |

Example chain (Ollama primary, Groq fallback, OpenRouter fallback):

```bash
export PROFILEFORGE_LLM_BASE_URL=http://127.0.0.1:11434/v1
export PROFILEFORGE_LLM_MODEL=qwen2.5:7b-instruct

export PROFILEFORGE_LLM_FALLBACK_1_BASE_URL=https://api.groq.com/openai/v1
export PROFILEFORGE_LLM_FALLBACK_1_MODEL=llama-3.3-70b-versatile
export PROFILEFORGE_LLM_FALLBACK_1_API_KEY=...

export PROFILEFORGE_LLM_FALLBACK_2_BASE_URL=https://openrouter.ai/api/v1
export PROFILEFORGE_LLM_FALLBACK_2_MODEL=<a-free-model-id>
export PROFILEFORGE_LLM_FALLBACK_2_API_KEY=...
```

Notes:

- Model IDs change; check your provider dashboard and update env values.
- Keep `PROFILEFORGE_LLM_DAILY_BUDGET` below your lowest provider quota.
- To use zero LLM calls for a run, send `{ "use_llm": false }` to `POST /api/profiles/{id}/run`.
- The deterministic engine always works; LLM enrichment only improves analysis and drafting.

## 5. Data, backup and reset

- Database: `$PROFILEFORGE_DATA_DIR/profileforge.db` (SQLite with WAL).
- Images: `$PROFILEFORGE_DATA_DIR/images/post-<id>.svg` and `.png`.
- Backup (safe while server is stopped):

```bash
cp -a profileforge/data "profileforge-backup-$(date +%Y%m%d)"
```

Or online with SQLite: `sqlite3 profileforge/data/profileforge.db ".backup 'backup.db'"`.

- Reset: stop the server, remove `profileforge/data/` (this deletes profiles, drafts, feedback memory and images).
- Migrations: automatic on startup using `PRAGMA user_version`. v1 → v2 adds columns/tables without data loss. Back up before upgrading a database you care about.

## 6. Monitoring and inspection

- `GET /api/health` — version, schema version, engine mode, provider list, LLM budget/calls today, publisher mode, security flags.
- `GET /api/metrics` — global counters (profiles, content, runs, failed runs, posts by status, avg critic score, feedback counts, LLM total/cached/error calls, cache entries, publish attempts, events) plus `llm_router` health.
- Bundle `metrics.llm_usage` — LLM calls for the current profile / latest run.
- UI agent trace — per-step log (`Scout`, `Shield`, `VoiceAnalyst`, `Strategist`, `IdeaMiner`, `PostWriter`, `Reviser`, `VisualDirector`, `Critic`, `Dedupe`, `ApprovalGate`, `Editor`, `Publisher`).
- SQLite inspection:

```bash
sqlite3 profileforge/data/profileforge.db \
  "SELECT provider, model, purpose, status, cached, latency_ms, created_at FROM llm_calls ORDER BY id DESC LIMIT 20;"
sqlite3 profileforge/data/profileforge.db \
  "SELECT id, post_id, action, reason, datetime(created_at) FROM feedback ORDER BY id DESC LIMIT 20;"
sqlite3 profileforge/data/profileforge.db \
  "SELECT post_id, attempt, mode, status, detail, datetime(created_at) FROM publish_attempts ORDER BY id DESC LIMIT 20;"
```

- Server access/error logs go to stderr. Unexpected errors include a request ID that matches the `X-Request-Id` response header.

## 7. Publishing

### Manual mode (default)

No LinkedIn credentials needed. After approving a draft, click **Prepare manual export**. The API returns `{result: {mode: "manual", export: {text, image_file, image_png}}, ...}`. Post status stays `approved` with `publish_mode: "manual"`. Each manual publish records a `publish_attempts` row (`mode=manual`, `status=prepared`).

### Official LinkedIn API mode

Required env: `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_AUTHOR_URN`. Steps:

1. Create a LinkedIn app and request the "Share on LinkedIn" product with `w_member_social` scope.
2. Generate a member access token and find your person URN.
3. Start ProfileForge with both env vars.
4. Approve a draft, then publish. ProfileForge uploads the PNG via `/rest/images?action=initializeUpload` (when `image_png` exists and `PROFILEFORGE_PUBLISH_IMAGE` is not `0`) and creates the post via `POST /rest/posts`.
5. Status becomes `published`, with `external_url` and the publish attempt recorded.

Failure handling: transient errors (408/425/429/5xx/network) retry with backoff; other errors set `publish_failed` and show `publish_error` in the UI, with a **Retry publish** button. Repeat publish on a published post returns `already_published: true` and makes no API call.

### n8n import

1. Start ProfileForge and note its URL (`http://host.docker.internal:8765` works when n8n runs in Docker on the same host).
2. In n8n: Workflows → Import from File → `profileforge/workflows/profileforge-run.json` and `profileforge-publish.json`.
3. Activate the workflows. The webhook paths are `profileforge/run` (body: same payload as `POST /api/profiles`) and `profileforge/publish` (body: `{ "post_id": "x..." }`).
4. Keep human approval in the ProfileForge UI (or an n8n approval node) before the publish webhook is called.

Status: the workflow JSONs validate structurally but have not been executed on a live n8n instance in this workspace.

## 8. Upgrading

1. Read `profileforge/CHANGELOG.md`.
2. Run tests: `python3 -m unittest discover -s profileforge/tests -v`.
3. Back up `profileforge/data/`.
4. Start the server; migrations run automatically and `GET /api/health` reports the new `schema_version`.
5. Restart the preview/browser session and hard-refresh the UI (assets use `Cache-Control: no-cache`).

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Log says `LLM enrichment skipped: unavailable: ...` | No reachable provider, bad URL/key/model, circuit open, or daily budget spent | Check `GET /api/health` → `llm`, query `llm_calls` for status/error, verify base URL/model/quota; runs still complete deterministically. |
| Analysis mode says `Local deterministic` | No provider configured or `/run` sent `use_llm: false` | Set env vars or omit `use_llm`; check `engine.provider_count` in `/api/health`. |
| `409 Approve the post before publishing.` | Draft is `pending_approval`, `rejected`, or not approved after an edit | Approve the post first; editing always resets approval. |
| Publish result has `mode: "manual"` | `LINKEDIN_ACCESS_TOKEN` or `LINKEDIN_AUTHOR_URN` missing | Set both env vars and restart to publish through the API. |
| Publish failed with LinkedIn HTTP 4xx | Expired token, missing scope, wrong URN, wrong API version | Check `publish_error`, refresh token/scope, adjust `LINKEDIN_VERSION`. |
| PNG links missing / SVG only | Pillow not installed | `python3 -m pip install --user -r profileforge/requirements.txt`. |
| `429 Too many requests` | POST rate limit hit | Wait for `Retry-After` or raise `PROFILEFORGE_RATE_LIMIT_PER_MINUTE`. |
| `400 No usable posts found.` | Empty/whitespace input or wrong format | Paste posts separated by `---`, upload `Shares.csv`, or use JSON/demo. |
| UI shows stale content | Old preview tab or old server process | Restart the server (`python3 -m profileforge.server ...`) and hard-refresh. |
| n8n cannot reach ProfileForge | Wrong host from inside the n8n container | Use `http://host.docker.internal:8765` (Docker Desktop) or the host LAN IP; ensure server binds `0.0.0.0` on a trusted network. |
| `Budget exhausted` | Daily LLM call cap reached | Raise `PROFILEFORGE_LLM_DAILY_BUDGET` next day or run deterministic (`use_llm: false`); cached responses still work. |

## 10. Test and verification commands

```bash
python3 -m unittest discover -s profileforge/tests -v
node --check profileforge/static/app.js
python3 stack/track_upstream.py   # refreshes upstream status for installed skills
```
