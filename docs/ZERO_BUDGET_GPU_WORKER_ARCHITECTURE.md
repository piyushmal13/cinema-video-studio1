# Zero-Budget Compute and GPU Worker Architecture

Status: implementation target for the existing Cloudflare + GitHub Actions + Remotion + FFmpeg system.

## Non-negotiable budget and reliability rules

- The production system must not require a paid GPU host, paid API, credit card, or trial subscription.
- Never treat a free notebook runtime as an always-on server. Free GPU availability is quota-limited, can be queued, and can terminate without notice.
- Never bypass provider idle limits, usage quotas, anti-abuse controls, or notebook restrictions.
- Do not silently downgrade a requested generative-video job and claim it was completed at the requested quality.
- Every job must remain resumable when compute disappears. Persist inputs, stage state, outputs, and checksums outside the ephemeral GPU runtime.
- A zero-cost mode may take longer or wait for an available GPU. It must communicate this honestly.

## Retained system architecture

1. Telegram -> Cloudflare Worker: authenticate webhook, validate chat, create a stable request ID, and acknowledge receipt.
2. Durable coordination: persist job state, stage events, idempotency keys, worker leases, and retry counters. Cloudflare KV may store non-critical context, but KV alone is not a transactional queue or a safe distributed lock.
3. GitHub Actions: run deterministic orchestration, research, script/storyboard planning, CPU-capable media preparation, Remotion rendering, FFmpeg finishing, QA, and delivery.
4. GPU execution adapters: submit bounded generative asset jobs to an available worker. A GPU worker must pull work over outbound HTTPS; do not expose ComfyUI's unauthenticated port publicly.
5. Remotion + FFmpeg: remain the authoritative final assembly and export pipeline.
6. Telegram: send progress only when a real stage transition is recorded; deliver only after the final artifact passes QA and Telegram confirms the upload.

## Free compute tiers and what they can realistically do

### Existing user-owned PC (best always-available zero-cash option)

- Can run a local ComfyUI/worker agent when the PC is powered on and connected.
- The currently recorded desktop has an AMD Radeon 4 GB GPU, not an NVIDIA CUDA GPU. Do not assume CUDA workflows will run. Test DirectML/appropriate AMD backend support and VRAM limits before enabling video models.
- Use CPU for orchestration, audio, metadata, subtitles, and deterministic assembly when GPU acceleration is unavailable.
- The worker must advertise capabilities (backend, VRAM, RAM, free disk, installed models) and accept only jobs that fit.

### Kaggle Notebooks (opportunistic free GPU)

- Suitable for bounded, user-initiated GPU batches when free GPU capacity is granted.
- GPU access can be queued and usage/session quotas apply. It is not a permanent daemon or production SLA.
- Use a notebook as a batch worker: download one signed job bundle, generate a bounded set of assets, upload outputs and a manifest, then exit.
- Do not attempt to keep sessions alive artificially or automate around inactivity/usage limits.

### Google Colab Free (opportunistic free GPU)

- Free GPU access is not guaranteed and runtime sessions can terminate. Free runtimes have a maximum duration that depends on availability and usage.
- Use only for bounded, user-initiated batches and save checkpoints/output externally before the session ends.
- Do not treat Colab as a 24/7 worker or evade its resource/idle policies.

### GitHub Actions

- Keep it for CI, orchestration, CPU workloads, deterministic Remotion/FFmpeg tasks and small previews.
- Do not assume hosted runners include a GPU. Detect capabilities at runtime and never schedule CUDA-only work on a CPU runner.
- Use artifacts only as temporary handoff; keep a durable manifest and recoverable outputs for jobs that outlive artifact retention.

### Vercel and Cloudflare

- Vercel Hobby functions are short-lived serverless compute, not GPU hosts or persistent workers.
- Cloudflare Workers are the control plane, not the render engine. Their free CPU and memory limits make them unsuitable for rendering or loading generative models.
- Use Cloudflare for webhook ingress, authorization, job coordination and status endpoints. Never run FFmpeg, ComfyUI, PyTorch or Remotion rendering inside the Worker.

## Worker protocol

A GPU worker is an optional, outbound-only agent. It must:

1. Register its worker ID, version, backend, GPU name, VRAM, RAM, free disk, installed model IDs, and supported task types.
2. Poll/claim one job with a short lease. A lease expires if the worker disappears; another worker can resume the job.
3. Download a signed, expiring input bundle. Validate file hashes and size limits.
4. Execute only allowlisted workflows and model configurations. Never accept arbitrary shell commands or arbitrary ComfyUI graphs from Telegram input.
5. Emit heartbeats and stage events; store partial outputs after each completed scene/clip.
6. Upload outputs to durable object storage with checksum, MIME type, dimensions, duration, model provenance, seed and source prompt.
7. Mark a job complete only after upload verification. On failure, report a structured error and release/expire the lease.
8. Never receive GitHub PATs, Telegram bot tokens, Cloudflare API tokens, or other control-plane secrets.

## Queue and state model

Required states:

- queued
- planning
- waiting_for_gpu
- gpu_claimed
- generating_assets
- assembling
- quality_check
- repairing
- delivering
- completed
- failed
- cancelled

Each job record must include:
- request_id (idempotency key)
- Telegram chat/message/update identifiers
- requested runtime, aspect ratio, language, narration and quality profile
- current stage and monotonic stage event sequence
- worker ID and lease expiry
- retry count and failure reason
- input/output object keys and SHA-256 checksums
- expected vs measured duration, frame rate, dimensions and codec
- QA report and Telegram delivery confirmation

Cloudflare KV is useful for cached context and simple lookup, but it does not provide atomic compare-and-swap queue claims. Use a Durable Object as the single-writer job coordinator/queue, or another genuinely transactional free-tier store if available. Do not ship a KV-only lock implementation and call it concurrency-safe.

## Quality and graceful degradation

- Separate footage-led scenes from intentionally designed typography, charts, maps and motion-graphics scenes. Do not penalize designed scenes for lacking stock footage.
- Run technical checks (codec, dimensions, duration, audio stream, decode, black/frozen frames) and visual/editorial checks (scene relevance, continuity, text safe areas, caption sync, audio clipping).
- OCR overlap is a signal for review, not an automatic universal failure. Normalize boxes, cluster duplicate detections and distinguish intended title/caption layering.
- A failed scene should be repaired/rerendered independently where possible; do not throw away all successful scene assets.
- CPU fallback can assemble existing assets, create typography/motion graphics, mix audio and export. It cannot honestly replace unavailable high-quality generative video.
- If GPU capacity is unavailable, keep the job queued or ask the user to choose a lower-motion/stock/graphics-first treatment. Never silently substitute unrelated assets.

## Deployment safety

- Keep this work on the existing repair branch until tests pass and the owner approves deployment.
- Do not enable a KV namespace using a fabricated namespace ID. Create it in the owner's Cloudflare account and use the returned ID.
- Do not change the production Telegram webhook while adding a polling worker.
- Do not expose ComfyUI on a public unauthenticated URL. Worker-to-control-plane traffic must use signed requests and short-lived credentials.
- Production readiness requires a real Telegram canary that proves command receipt, job persistence, stage progress, render, QA, Telegram upload and final delivery.

## Implementation sequence

### P0 - Make the current control plane honest
- Replace the unconditional /healthz "ok" with component-aware status.
- Configure durable job state and idempotent Telegram update handling.
- Record dispatch and render workflow IDs; report the actual workflow URL on failure.
- Add a status callback from GitHub Actions for every real stage transition.

### P1 - Make render jobs recoverable
- Add durable manifests, per-scene checkpoints, checksums and resumable uploads.
- Add worker registration, leases, heartbeat, claim and completion protocol.
- Make all worker endpoints outbound-only; no public ComfyUI port.

### P2 - Add free opportunistic GPU execution
- Build a local user-owned worker agent first.
- Add notebook batch adapters for Kaggle and Colab that require explicit user-started sessions and comply with their quotas.
- Add capability-based routing; only send model jobs to a backend that supports them.

### P3 - Film-quality production and acceptance
- Add scene-level generation, repair loops and confidence-aware QA.
- Validate requested runtime against actual output; never turn a requested multi-minute film into a 50-second output without disclosure.
- Run repeated Telegram end-to-end canaries and measure success rate, render duration, GPU wait time, cost (must remain zero), and delivery success.

## Definition of done

The system is not production-ready until a real Telegram request survives worker interruption, resumes without duplicate charges or duplicate delivery, produces the requested runtime and format, passes documented QA, and returns the final MP4 and publishing package to the same Telegram chat. A green CI run alone is not acceptance.
