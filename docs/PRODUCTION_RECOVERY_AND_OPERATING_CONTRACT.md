# Cinema Video Studio — Production recovery and operating contract

## Authoritative production ingress

Production ingress is Cloudflare webhook only:

Telegram Bot API webhook → Cloudflare Worker → GitHub repository_dispatch
→ GitHub Actions render workflow → Python creative pipeline → Remotion/FFmpeg
→ QA → Telegram delivery.

The standalone polling runner is an alternative, not a second concurrently running service. Telegram does not allow getUpdates polling and a webhook for the same bot simultaneously. The polling runner must not delete a configured webhook by default. To migrate deliberately, first stop the webhook route, confirm the operational plan, then use --allow-webhook-removal. Never run both ingress modes against one bot token.

## Telegram service health checklist

1. Verify the deployed Worker GET /healthz returns status=ready with `allowed_chat_configured: true`.
2. Verify Telegram getWebhookInfo reports the intended Worker URL, no recent delivery errors, and expected allowed_updates.
3. Verify Worker secrets exist: TELEGRAM_BOT_TOKEN, GITHUB_PAT, TELEGRAM_WEBHOOK_SECRET; variables exist: GITHUB_REPO, ALLOWED_CHAT_ID.
4. Ensure Worker webhook secret matches Telegram setWebhook secret_token exactly.
5. Ensure authorized chat ID is the real private/group chat ID. For groups, configure BotFather privacy appropriately if ordinary unaddressed messages are expected.
6. Verify the GitHub token has permission to create repository dispatch events. Keep tokens out of source and logs.
7. Perform a controlled end-to-end test from the intended Telegram chat; require acknowledgement, workflow run, QA report, and final Telegram confirmation.

The /healthz response proves only that the Worker responds. It does not prove webhook registration, PAT access, provider health, rendering, QA or delivery.

## Polling runner risks

- Never delete a live webhook unless the operator explicitly migrates.
- /status must not claim renderer health without probing Telegram getMe/getWebhookInfo, GitHub access, and render-worker health.
- Persist update offset and idempotency state before production polling is adopted; current in-memory offset resets on process restart.
- Use Telegram update_id as the request identity, not wall-clock seconds.
- Route group commands such as /video@BotName.
- Confirm acknowledgement only after successful Telegram and GitHub API responses.
- Only one process may call getUpdates for a bot token.

## Rendering and quality policy

A valid MP4 is not necessarily a deliverable film. A delivery pass requires:
- Valid, non-empty MP4 with audio/video streams and expected duration/aspect ratio.
- Every storyboard media path resolves to a safe, non-empty, correctly typed asset.
- Footage coverage excludes scenes intentionally designed as kinetic typography, charts, title cards or diagrams; report numerator, denominator and exclusions.
- OCR uses normalized text regions/line clusters and confidence, not raw overlap of any two Tesseract boxes as ground truth.
- Preserve failed MP4, storyboard, source assets, OCR frames/TSV, reports and provider diagnostics as artifacts.
- Separate hard defects (clipped text, genuine collision, missing audio, invalid media) from review warnings (intentional fades, static charts, low motion).
- Do not silently ship a degraded result when the brief requires cinematic/footage-heavy output. Disclose degraded mode or fail with a clear recovery route.

## Provider reliability

Free endpoints and public inference queues have no guaranteed production uptime. Use bounded retries, Retry-After, timeouts, circuit breakers and provider cooldowns. Do not repeatedly call DNS-failing or exhausted providers for every scene. Use a verified, topic-relevant cache. Retain source/license/creator attribution for reusable media. A failed provider must not silently become an irrelevant portrait or generic background.

## Release checklist

- Node worker tests, complete Python suite, TypeScript check.
- Static checks: YAML parse, shell syntax, Python compile.
- Integration tests: webhook auth, GitHub dispatch schema, duplicate webhook delivery, Telegram API failure handling.
- Production canary: one vertical and one landscape text-only job, one reference attachment; review footage coverage, black/freeze diagnostics, audio sync and delivery.
- Deploy Worker separately, configure Telegram webhook separately, then verify a real message. GitHub commit/CI is not a production deployment.
