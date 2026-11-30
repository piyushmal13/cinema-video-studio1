# Cinema Studio — Full-Film Production Standard

Status: target architecture and acceptance contract. This document is not a claim that every capability is implemented or deployed.

## Product promise

One Telegram command starts one traceable production job. The studio must create the complete requested film—not merely a storyboard, slideshow, teaser, or one generated clip—then inspect the rendered master and return the deliverables to the originating chat.

The creative system owns the complete film from brief to final master:
- Understand intent, audience, language, platform, runtime, aspect ratio, tone and any reference material.
- Research factual/current subjects with source and timestamp discipline.
- Write or preserve the narration according to brief-vs-script intent.
- Build a complete film treatment, shot list, scene timeline, visual continuity plan and audio plan.
- Acquire or generate suitable assets for every scene.
- Edit the complete sequence with intentional pacing, transitions, typography, sound, narration and music.
- Render a full-length master and requested social versions.
- Run technical and visual QA, repair failures, rerender and deliver a transparent production report.

A video is not complete because Remotion emitted an MP4. A render is complete only when its final QA report passes or a clearly labelled review copy is explicitly returned with its warnings.

## Telegram command contract

Examples:
- `/video Create a 60-second vertical cinematic documentary about deep-sea exploration, English narration, premium documentary edit`
- `/movie Create a 4-minute 16:9 Hindi documentary about India's space programme`
- `/video SCRIPT: ...`
- `/status`
- `/cancel <job-id>`
- `/retry <job-id>`
- `/deliver <job-id>`

Natural-language requests should work without requiring flags. Optional controls include runtime, aspect ratio, language, voice style, target audience, platform, brand kit, reference assets, pacing, subtitles and visual style. Ambiguous essentials should trigger one concise clarification before expensive production; sensible defaults apply otherwise.

On acceptance, Telegram returns a job ID and a truthful queued acknowledgement. Progress messages are stage-based and derived from persisted job state, not invented timers:
1. Request accepted / validated
2. Creative brief and research
3. Script and storyboard locked
4. Visual assets acquired/generated
5. Voice, music and sound design
6. Timeline and animation assembly
7. Master render
8. Quality inspection
9. Repair / rerender (if needed)
10. Publishing package and delivery

Every stage reports start/completion, elapsed time, retry state and actionable errors. The user can request status at any time. A duplicate Telegram update must never start a second paid/long render.

## Job orchestration and reliability

Use one authoritative Telegram ingress. Production currently documents Cloudflare Worker webhook → GitHub repository_dispatch → GitHub Actions. Do not run getUpdates polling for the same token while a webhook is configured.

Introduce a durable job record keyed by Telegram update ID / stable request ID:
- request_id, Telegram update_id, chat_id, user_id, prompt, normalized brief, format, status, stage, timestamps, attempt, workflow_run_id, artifact manifest, QA status, delivery status, failure code.
- Enforce idempotency at ingress and at the render workflow.
- Persist state outside the ephemeral GitHub runner; Cloudflare KV can hold short-lived chat context, but use a durable job store with atomic state transitions for job orchestration.
- Every transition is monotonic and append-only in an event log.
- Retry only transient failures with bounded exponential backoff and jitter; provider quotas/DNS failures open a circuit breaker and cool down.
- A failed job sends a concise stage-specific message plus run link and preserved diagnostic bundle.
- Cancellation prevents new stages and terminates safe-to-stop work; it must not claim a running render was cancelled if it was not.
- Use a queue/concurrency cap so simultaneous requests cannot exhaust GitHub minutes, memory or provider quotas.
- Secrets stay in GitHub/Cloudflare secret stores and never appear in prompt payload logs or artifacts.

## Creative direction and complete-film generation

The creative director produces a film-wide treatment before scene generation:
- Logline, audience, editorial thesis, emotional arc, hook, act/beat structure, ending and call-to-action policy.
- Runtime budget with narration word count and scene durations.
- Shot list with scene purpose, location/subject/action, shot size, camera movement, media type, transition in/out, text overlays and audio cues.
- Film-wide visual bible: palette, contrast, lens/shot grammar, texture, typography, lower thirds, recurring motifs and continuity constraints.
- Continuity ledger for locations, objects, wardrobe, character appearance and recurring visual motifs where relevant.
- Scene-to-scene rhythm plan: shot duration, scale changes, movement, quiet beats, visual reveals and transition variation.

The director must create a coherent beginning, middle and end. Each scene advances the story or explains a necessary concept. Do not fill duration with duplicate images, random portraits, generic abstract stock or repetitive cards.

The system supports two distinct creative modes:
- Footage-led documentary/commercial: prioritize relevant real footage and photography, with motion graphics used as editorial support.
- Designed motion-graphics/explainer: build purposeful animated diagrams, typography, charts and 3D sequences; do not fail it merely because it intentionally has less stock footage.

## Asset strategy and provider resilience

For each scene, define the exact asset need before selecting a provider. Use a ranked waterfall:
1. User-supplied licensed/reference assets (respect instructions and rights).
2. Relevant, attributable stock footage from configured providers.
3. Locally available or self-hosted ComfyUI image/video workflows.
4. Remote generative video/image providers when healthy and quota-admitted.
5. Relevant still photography with deliberate parallax/2.5D motion where the scene allows it.
6. Custom Remotion vector/3D/motion graphics for inherently explanatory scenes.

Record provider, source URL, creator, licence, retrieval time, dimensions, duration, checksum and scene mapping. Verify every downloaded file with ffprobe and decode a sample before accepting it. Reject wrong-topic, corrupted, duplicate, too-short or irrelevant media. Cache only validated assets with provenance and content hashes.

A provider timeout, DNS error, rate limit or exhausted quota must not trigger endless retries or silently substitute irrelevant content. Apply bounded retries, Retry-After, circuit breakers and provider cooldowns. Mark a job degraded if the fallback materially changes the requested aesthetic. The user must be told before delivery if the brief's core promise cannot be met.

## Full video editing and animation

The complete edit must be assembled as a timeline, not a list of unrelated clips:
- Frame-accurate scene boundaries and transitions.
- Intentional shot variation and continuity.
- Motion design: animated titles, lower thirds, callouts, diagrams, charts, maps and 3D only when they clarify the story.
- Smooth easing, restrained motion blur, depth/parallax, camera movement and consistent visual hierarchy.
- Subtitles aligned to spoken words, with safe margins for each platform.
- Narration-led edit with appropriate pauses and visual changes; do not cut every sentence into the same card.
- Sound design: voice cleanup, loudness normalization, music ducking, transition effects and final true-peak checks.
- No unlicensed music or assets. Keep attribution in the package.
- Use a common timeline/scene manifest so Remotion and FFmpeg outputs are deterministic and inspectable.

The requested runtime is a target with an explicit tolerance. For full films, use a scene/timeline budget that scales with runtime. Never silently truncate a 4-minute request to a 45-second short. If compute limits prevent the requested duration, ask for approval to produce a shorter version or route to an appropriate worker.

## Quality assurance: technical, editorial and visual

### Technical hard gates
- MP4 exists, non-zero and decodes end-to-end.
- Expected video/audio streams, codec, frame rate, resolution, aspect ratio and runtime tolerance.
- No unintended black/frozen segments, missing frames, truncated ending or audio gaps.
- Audio stream is audible, synchronized, free from clipping and within configured loudness/true-peak targets.
- All scene media references resolve and decode; all fonts/assets are available.
- Final file is within Telegram upload capability or a verified delivery alternative.

### Visual hard gates
- No clipped titles, subtitles outside safe zones or actual text collisions.
- OCR is confidence-aware and normalized by frame dimensions; adjacent words on one baseline are not automatically collisions.
- Inspect multiple frames per scene, especially transitions and animated text; sample at scene boundaries and during motion.
- Detect duplicate/frozen frames, unintended empty frames, poor crop, unreadable contrast and repeated shot/layout patterns.
- Verify scene-to-asset relevance with a vision-capable evaluator when configured; low confidence routes to human review rather than false pass.
- Footage coverage is evaluated only on scenes expected to use footage. Kinetic typography, diagrams, charts and title cards are excluded with explicit reasons.

### Editorial review
- Narration matches the requested language and script policy.
- Story has coherent hook, progression and ending.
- Facts have sources and are not fabricated.
- Visuals support the spoken line and do not contradict it.
- The film does not repeat filler, generic hooks or empty conclusions.
- Sound and transitions support pacing rather than distract.

### QA decisions
- PASS: all hard gates pass; deliver master and package.
- REVIEW: technical gates pass but uncertain visual/editorial items remain; send a review copy with warnings and ask for approval.
- FAIL: invalid file, missing required audio/scene, actual severe text overlap, wrong runtime/format, unsafe or materially irrelevant assets. Preserve artifacts, attempt bounded repair, then report the exact blocker.

Never disable a gate to make CI green. Every automated finding must include evidence (frame/timecode, confidence, region, expected/actual).

## Repair loop

For each failed finding:
1. Map it to scene/timecode/component/provider.
2. Choose the smallest safe repair (reposition text, adjust font, swap asset, regenerate one clip, remaster audio, rerender affected scene).
3. Re-render affected scenes where possible; otherwise rerender master.
4. Re-run all relevant QA, plus final full-file technical validation.
5. Limit repair attempts and report unresolved issues honestly.

Keep the original failed render, repaired render, QA reports and before/after evidence as artifacts.

## Deliverables

Send the originating Telegram chat:
- Final master MP4.
- Platform-ready vertical/landscape versions when requested.
- Cover/thumbnail.
- Caption and description in Markdown/text.
- Hashtags and platform-specific publishing copy.
- Full script/narration and scene list.
- Source/asset attribution manifest.
- QA report with PASS/REVIEW/FAIL and timecodes.
- Production manifest and edit timeline (OTIO when enabled).
- Optional SRT/VTT subtitles and audio-only narration.
- One concise completion message with runtime, resolution, format, job ID and any caveats.

Large files need a durable, private or access-controlled storage path. Do not use an unverified public temporary host as the only copy of a master film. Confirm Telegram sendVideo or link delivery succeeded before marking the job delivered.

## Observability and operational proof

A real production readiness dashboard/command must report:
- Telegram webhook registration and last delivery error.
- Cloudflare Worker health and required binding/secret presence (presence only; never secret values).
- GitHub dispatch permission and latest workflow result.
- Queue depth, active jobs, failure rate and median/p95 render time.
- Provider availability/quota/circuit state.
- Last successful end-to-end canary and artifact delivery confirmation.

Repository unit tests are necessary but not sufficient. Release requires a real canary from the intended Telegram chat through final MP4 delivery and a human visual review of the produced master.

## Phased implementation

### P0 — Restore reliable operation
- Single ingress ownership; no silent webhook deletion.
- Durable job IDs, idempotency and persisted stage state.
- Accurate Telegram acknowledgements and failure notifications.
- True /status health checks and an end-to-end canary.
- Preserve failed render artifacts and QA evidence.

### P1 — Full-film creative and production pipeline
- Film treatment, runtime-aware story/shot/timeline planning.
- Asset manifest, relevance validation, provider health/circuit breakers.
- Consistent voice/audio pipeline and scene continuity.
- Scene-level rendering and deterministic master assembly.

### P2 — Professional post-production and QA
- Frame/timecode-aware OCR and visual inspection.
- Audio loudness/sync/black/freeze checks.
- Bounded automated repair/rerender loop.
- Publishing package, captions, subtitles, attribution and timeline export.

### P3 — Scale and studio operations
- Durable queue and concurrency/resource admission.
- GPU worker routing for ComfyUI/Wan/LTX where available.
- Private durable master storage and resumable delivery.
- Production telemetry, canaries, regression films and release dashboards.

## Definition of done

A feature is not production-complete until:
1. Unit/integration tests pass.
2. A real Telegram command is accepted once and assigned a stable job ID.
3. Progress is delivered from persisted stage events.
4. The requested full runtime and aspect ratio are rendered.
5. QA evidence is attached and all hard gates pass.
6. The MP4 and publishing assets reach the originating Telegram chat.
7. Delivery is acknowledged by Telegram and the job record is marked delivered.
8. A human has reviewed a representative final output for cinematic quality.
