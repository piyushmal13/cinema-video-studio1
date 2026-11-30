# Telegram production machine: operator setup

This runbook configures the existing Cloudflare Worker + GitHub Actions pipeline. Repository commits do not deploy the Worker or change the Telegram webhook.

## Required Cloudflare settings

Keep the existing Telegram webhook as the only update ingress. Do not run the polling bot against the same bot token while this webhook is active.

Worker secrets:
- `TELEGRAM_BOT_TOKEN`
- `GITHUB_PAT` (minimum repository permission needed to create repository dispatch events)
- `TELEGRAM_WEBHOOK_SECRET` (same value used in Telegram setWebhook)
- `PIPELINE_CALLBACK_SECRET` (a separate random secret shared only with the GitHub progress steps)

Worker variables:
- `GITHUB_REPO=piyushmal13/cinema-video-studio1`
- `ALLOWED_CHAT_ID` (the exact authorized private/group chat ID)

Bind a KV namespace as `PROMPT_CONTEXT_KV`. This stores prompt context, webhook update deduplication, and the latest job state for seven days. Without KV, requests can still dispatch but `/status` and durable deduplication are unavailable.

Example commands (run from the repository root after creating the namespace):
```bash
npx wrangler kv namespace create PROMPT_CONTEXT_KV
# Put the returned namespace id in cloudflare-worker/wrangler.toml.
npx wrangler secret put TELEGRAM_BOT_TOKEN --config cloudflare-worker/wrangler.toml
npx wrangler secret put GITHUB_PAT --config cloudflare-worker/wrangler.toml
npx wrangler secret put TELEGRAM_WEBHOOK_SECRET --config cloudflare-worker/wrangler.toml
npx wrangler secret put PIPELINE_CALLBACK_SECRET --config cloudflare-worker/wrangler.toml
npx wrangler deploy --config cloudflare-worker/wrangler.toml
```

## Automated deployment from GitHub Actions

The `Deploy Telegram Worker` workflow (manual dispatch only) deploys the Worker,
creates or reuses the `PROMPT_CONTEXT_KV` namespace, binds it, installs the
progress callback and webhook secrets, sets the production `GITHUB_REPO` and
`ALLOWED_CHAT_ID`, registers the Telegram webhook, and verifies both `/healthz`
and `getWebhookInfo`. Existing Worker secrets and variables are preserved with
`wrangler deploy --keep-vars`.

The Worker name in `cloudflare-worker/wrangler.toml` must match the live
`workers.dev` hostname. This repository uses `ifxreelsm`, so the deployment URL
is `https://ifxreelsm.<account-subdomain>.workers.dev`.

Add these repository secrets before running it:
- `CLOUDFLARE_API_TOKEN` with **Workers Scripts:Edit** and **Workers KV Storage:Edit**
- `CLOUDFLARE_ACCOUNT_ID`
- `PIPELINE_CALLBACK_SECRET` (generate once; the workflow installs the same value in the Worker and the render workflow uses it)
- `TELEGRAM_BOT_TOKEN` (the bot that owns the webhook)
- `TELEGRAM_CHAT_ID` (the authorized chat; the workflow also sets the Worker allowlist to this value)
- `TELEGRAM_WEBHOOK_SECRET` (random value; the workflow installs it in the Worker and passes it to `setWebhook`)

Then run **Actions → Deploy Telegram Worker → Run workflow**. The final steps
check that `/healthz` returns `status: ready`, that the webhook points at
`CINEMA_WORKER_URL`, and that a synthetic `/id` update from `TELEGRAM_CHAT_ID`
passes the webhook secret and allowlist. That synthetic probe sends one `/id`
reply to the authorized chat so the operator can see the end-to-end ingress
working.

## Required GitHub settings

Repository Actions variable:
- `CINEMA_WORKER_URL`: the deployed Worker origin, e.g. `https://your-worker.your-account.workers.dev` (no trailing path)

Repository Actions secret:
- `PIPELINE_CALLBACK_SECRET`: exactly the same random value configured in Cloudflare.

The progress secret is scoped only to progress-reporting steps, not the full render job. Do not reuse the Telegram bot token or GitHub PAT as the callback secret.

The repository also needs the existing `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` secrets for final delivery. For group delivery, the dispatch payload's chat ID is used and the Worker allowlist must match that group. The deployment workflow sets `ALLOWED_CHAT_ID` from `TELEGRAM_CHAT_ID`, so keep that secret pointed at the chat that should be allowed to create videos.

## Troubleshooting "Unauthorized chat"

If the live Worker answers a Telegram message with `Unauthorized chat` (or the
chat stays silent while `getWebhookInfo` shows no error), the deployed Worker is
an older build with a stale allowlist. Repository code cannot change a deployed
Worker by itself. Run **Actions → Deploy Telegram Worker → Run workflow** and
confirm the health response contains:

```json
{
  "status": "ready",
  "allowed_chat_configured": true,
  "job_store_configured": true
}
```

## Bot commands

- `/start` or `/help`: usage
- `/id`: show the current chat ID
- `/video <brief>` or `/movie <brief>`: queue production
- `/status`: show the latest stored job stage
- `/forget`: clear saved prompt context

## Health and acceptance

- `GET /healthz` reports whether Telegram and GitHub dispatch configuration is present, whether the chat allowlist is configured, whether KV is bound, and whether progress callbacks are configured. It explicitly does not claim a render is healthy.
- A real acceptance test must send a new brief from the intended Telegram chat, confirm the matching `repository_dispatch` run, observe progress messages, inspect the MP4 and quality report, and confirm delivery to that same chat.
- A green GitHub test run is not an end-to-end production canary.

## Compute reality

The standard GitHub-hosted runner is CPU-based. Remotion and FFmpeg assemble the film there; they do not become a generative GPU merely because a notebook GPU exists. Optional Kaggle/Colab GPU capacity is session-based and not guaranteed. The workflow must continue to label provider fallback/degraded output honestly; do not claim guaranteed photorealistic AI footage when no GPU worker was available.
