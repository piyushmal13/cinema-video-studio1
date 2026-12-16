# Cinema AI Film & Reels Studio

> **Start here:** read [START_HERE.md](START_HERE.md) for the workspace map, the free skills library, the Q&A base and Project 01 (ProfileForge v2, prompt-injection shielded LinkedIn authority engine). ProfileForge docs: [profileforge/README.md](profileforge/README.md).

Telegram-first video production built on the existing Cloudflare Worker, GitHub Actions, Python, FFmpeg, Remotion and optional Colab/Kaggle Wan worker. This upgrade improves the current pipeline incrementally rather than replacing the working infrastructure.

## Telegram prompt understanding

The creative director routes messages into distinct production modes:

- Brief to video: a short topic or rough instruction becomes original narration, creative direction and a scene-by-scene storyboard. The Telegram command itself is not used as voiceover.
- Script to video: text after an explicit SCRIPT:, VOICEOVER: or NARRATION: marker is treated as the supplied script. Longer clean narration may also be detected as a script. The supplied text becomes the canonical voiceover; the model directs the visuals around it.
- Current market update: a market topic combined with a current-update request routes to the vertical newsroom director and a bounded research pass.
- Other production styles: commercial, explainer, travel, narrative, technology and general editorial briefs use their own creative instructions.
- Follow-up edits: the Worker passes earlier prompts only when the latest message clearly reads as a follow-up. /forget clears saved context.

Roman Hindi/Hinglish is detected from common words as well as explicit Hindi / Hinglish hints. English remains the default when the language is ambiguous.

## Creative and visual production

The generator coordinates the creative director, research director, scene timing, media providers, speech generation, audio mastering and video-data output.

- scripts/creative_director.py classifies the topic, distinguishes briefs from supplied scripts, builds subject-specific creative direction and repairs duplicate visual queries inside one storyboard.
- The automatic editor now cuts on musical beats, splits each scene into two punch-in/pan shots, pops word-level captions and grades each shot. See docs/EDITORIAL_CRAFT.md for the CapCut/VN-style tool mapping and docs/SHORT_FORM_EFFECTS.md for the glass-widget, console-frame and quiet-one-word effects learned from two public reels.
- The commercial director includes a product-ecosystem reveal grammar informed by a frame-timed teardown of a user-supplied Tech2Broker product film. It is scoped to relevant software/platform commercials and does not impose that visual style on market updates, documentaries, explainers or stories. See docs/REFERENCE_TECH2BROKER_PRODUCT_FILM_STUDY.md for the timeline, craft analysis and anti-cloning guardrails.
- prompts/skills contains dedicated market-update, general editorial, commercial, explainer, travel, story and technology skills.
- Provider order: reachable self-hosted Ollama when configured; configured Gemini keys (rotated, with rate-limit cooldown) when a key is supplied and PREFER_GEMINI is enabled; free OpenAI-compatible providers (GitHub Models with the workflow token, Groq, OpenRouter, Mistral, Cerebras, or a custom endpoint); then keyless Pollinations. A second free-model pass only rewrites weak `visualQuery` fields into concrete, filmable subjects; it never changes narration or timing. Provider limits and failures are recorded in storyboardProvider, visualQuerySource and degradedMode.
- The degraded fallback is topic-specific and shorter than the former fixed 12-scene generic template. It is explicitly marked as degraded rather than presented as a normal AI-written script.
- Every Telegram production receives a unique request ID. Media cache entries are scoped to the production, so an image from an earlier video is not silently reused just because the visual query is identical.
- Generated-motion attempts are spread across opening, middle and ending scenes instead of being hard-coded to positions 0 and 2. GitHub Actions now attempts up to five generated-motion clips per production (subject to provider availability and timeouts). Other scenes can use subject-matched footage, still photography or scene graphics.
- Media sources remain bounded and best-effort: Pollinations video/image endpoints, the existing Lightricks ZeroGPU Space, Archive.org, Wikimedia Commons and Openverse public-domain/CC0 media. Openverse is used as a subject-matched photo fallback when Commons is rate-limited or returns no usable file. Downloaded stills are cropped to the delivery aspect ratio with face-aware framing (OpenCV headless when installed, centre-weighted Pillow otherwise) so a landscape photo is never cut blindly in a vertical reel. Free providers can queue, rate-limit or change availability.
- Pexels and Pixabay keys are also pooled and rotated. The render gate now measures real frame-to-frame motion and FFmpeg scene changes, so a ten-scene storyboard that produced two visible cuts is flagged instead of passing silently.
- Added scene families include editorial montage, kinetic typography, process diagrams and data-viz. 3D bar visuals only render when real barValues are supplied; the renderer no longer invents chart numbers.
- IFXTrades branding is opt-in. It is applied only when the current request names IFXTrades / IndiaFXTrades or supplies an explicit brand option.

## Visual storytelling and editorial grammar

The visual director and Remotion renderer are now separate systems. The storyboard controls the subject, action and narrative beat; the visual director assigns a scene-specific composition, camera grammar, caption treatment and transition. It prevents a topic-aware script from being flattened into one centred title card.

- Fifteen distinct composition systems are available: full-bleed hero, documentary lower-third, asymmetric editorial split, magazine cover, kinetic type, vertical timeline, process blueprint, comparative split, source-data stage, market chart, orbital stage, cinema end frame, immersive photo, photo essay and side-caption.
- The treatment is selected with scene meaning in mind, then adjusted across the sequence to avoid repeating the previous two compositions. Camera movement now includes tilts, diagonal drift, handheld and intentional static holds as well as push/pan/zoom.
- Each image scene can use a ComfyUI batch of up to three stills by default. The renderer crossfades through the returned photo set during that scene. Configure COMFYUI_IMAGE_WORKFLOW to return multiple images and set CINEMA_COMFY_IMAGES_PER_SCENE (1–5) to control the batch size. Providers that return one still continue to work unchanged.
- Documentary and photo-essay scenes use lighter image grading and restrained lower-thirds; data, blueprint and comparison scenes use their own information layouts. Subtitles adapt between minimal, documentary, karaoke and newsroom ticker treatments.
- Short-form plans carry a deterministic hook type (question, contradiction, stake, reveal or demo) and a hook law in the storyboard prompt. The opening scene is treated as the hook rather than an introduction, and the renderer gives it a full-frame type moment before settling into the scene grammar.
- Designed type is animated word by word with marker, outline and serif accent variants. The first frame is not a static title card: headlines reveal, rules draw, counters count up, bars grow and scene numbers ghost in behind the subject.
- The visual QA report now counts unique composition systems and flags repeated neighbouring layouts as well as duplicate media. A quality report is diagnostic and cannot certify that a stock or generated image is semantically perfect.

The default GitHub runner still uses best-effort public media and the existing AI providers. A configured ComfyUI image workflow can create a larger coherent photo batch on a GPU host; the repository does not silently download large checkpoints or assume GPU hardware.

## Reel variety and keyless reliability

See [docs/REEL_VARIETY_AND_QUALITY.md](docs/REEL_VARIETY_AND_QUALITY.md) for the repetition audit and the controls added to keep consecutive reels distinct. [docs/VIRAL_REEL_ARCHETYPES.md](docs/VIRAL_REEL_ARCHETYPES.md) lists the ten high-retention format patterns the director can express, and [docs/VIRAL_RESEARCH_2026.md](docs/VIRAL_RESEARCH_2026.md) records the public sources inspected in Chrome and exactly what was implemented from them. [docs/FREE_HARDCORE_STACK.md](docs/FREE_HARDCORE_STACK.md) and `python scripts/free_stack_doctor.py` inventory every free/self-hosted path honestly. [docs/WORKFLOW_UPGRADE_2026-12.md](docs/WORKFLOW_UPGRADE_2026-12.md) describes the full stage-to-stage interconnection, the Gemini master director (script, psychology, 2D/3D, camera/lens, lighting, mood, effects, keyframes, sound, marketing), the senior-editor pass and final-frame verification. [docs/SECURITY_AUDIT_2026-12.md](docs/SECURITY_AUDIT_2026-12.md) records the dependency and secret findings. [docs/SINGLE_POINT_OF_FAILURE_AUDIT.md](docs/SINGLE_POINT_OF_FAILURE_AUDIT.md) lists every stage's primary, fallbacks and residual concentration. Run `python scripts/production_orchestrator.py` (or the **Full Production (orchestrated)** workflow) for a verified generate → render → QA → final-frame → publish run with bounded repairs.

- Every production now writes an explicit keyframe edit plan (`scripts/viral_craft.py`): named easings, entry/drift/punch/exit keyframes, one beat-synced pattern interrupt, word-level type hits and a loop rhyme. The Remotion layer consumes that plan through `src/choreography/keyframes.ts`, `SceneChoreography`, `ShotMotion`, `ViralScene` and `SceneDirector`; see [docs/REEL_CRAFT_ENGINEERING.md](docs/REEL_CRAFT_ENGINEERING.md).
- The keyless storyboard path now tries the Pollinations OpenAI-compatible JSON endpoint before the GET text endpoint. A 402 free-tier limit is respected immediately; other failures fall through to GET. This keeps a no-key production on a real, topic-specific script instead of the authored fallback.
- The fallback itself is no longer one fixed six-scene template per topic class. It selects among five beat sequences, several shot variants and several narration variants using the production key, keeps concrete subjects filmable, and stays explicitly marked as degraded.
- Hook grammar and the English narrator now rotate with the production key, not only with the prompt text. The same brief sent twice no longer opens the same way or sounds like the same voice.
- Explainer and technology reels keep real footage where the visual query names a filmable subject. Only abstract beats become authored graphics.
- Render seeds include the job ID and each scene's visual seed and query, so reused headlines cannot produce identical generated artwork.
- Pexels, Pixabay and Archive.org selection is seeded per production and checked against the media-usage ledger, and stale reference files from an earlier local production are ignored by default.

## Market research and source discipline

Current market requests use a separate route from general explainers. The public data pass requests indicative Yahoo Finance quotes for GC=F gold futures, the US Dollar Index, US 10-year Treasury yield, NIFTY 50 and NASDAQ Composite, then adds bounded Google News RSS / DuckDuckGo context. Quote timestamps and available sources are carried into the production context.

GC=F is a gold futures contract, not XAUUSD spot. Public quote endpoints may be delayed, stale outside market hours or unavailable. RSS headlines and search summaries are leads, not confirmed evidence by themselves. This route does not yet provide a complete licensed economic-calendar feed or a guaranteed live XAUUSD spot feed. When reliable information is unavailable, the video must say so rather than invent exact values. Market commentary is general information, not a personalised trading recommendation.

## Audio, post-production and publishing

- Edge TTS is the primary neural voice and gTTS remains the no-key fallback. FFmpeg creates ambient score and transition effects, trims pauses, mixes/ducks music and masters the audio.
- scripts/speech_alignment.py can use WhisperX for word-level alignment when explicitly enabled; otherwise existing TTS word timings remain active.
- scripts/timeline_export.py can export an OpenTimelineIO .otio timeline when the optional package is installed and OTIO_EXPORT_ENABLED=1.
- scripts/visual_quality.py checks media coverage, missing assets, duplicate queries/media and basic rendered stream/duration integrity. It is a diagnostic quality gate, not an AI detector or a guarantee of photorealism.
- scripts/post_production.py generates the topic-specific publishing package, platform caption, hashtags, source URLs and cover frame. Telegram delivery uses the generated caption and attaches the cover when it meets the thumbnail-size limit.
- Large MP4s retain the existing temporary-link fallback. Those links are public and expire after 48 hours.

## Optional free integrations

The six external open-source integrations, implementation status, licence notes and environment variables are inventoried in docs/FREE_OPEN_SOURCE_AI_STACK.md.

The default pipeline remains lightweight. Large model weights are not installed in every GitHub Actions run.

### Ollama
Set OLLAMA_BASE_URL to a reachable Ollama server and OLLAMA_MODEL to a model already pulled on that machine, e.g. gemma4:26b. A private Tailscale endpoint is suitable if the GitHub/Colab execution environment can reach it. The director falls through to Gemini/Pollinations if Ollama is unavailable.

### ComfyUI
scripts/comfyui_client.py uses the ComfyUI API workflow format. Configure a reachable ComfyUI server and provide your own workflow JSON and model/node packs:
- COMFYUI_BASE_URL
- COMFYUI_VIDEO_WORKFLOW for video
- COMFYUI_IMAGE_WORKFLOW for still images
- optional COMFYUI_VIDEO_MAPPING / COMFYUI_IMAGE_MAPPING JSON files for positive, negative and seed node IDs
- COMFYUI_TIMEOUT_SECONDS (default 240)

The adapter does not download large checkpoints or install arbitrary custom nodes. Without a reachable server and compatible workflow, existing Pollinations / public-media fallbacks remain active.

### WhisperX, OpenTimelineIO and Kokoro
These are optional packages listed in requirements-optional.txt; they are not installed in the default GitHub Actions pipeline. Install only what the chosen worker needs. Set WHISPERX_ENABLED=1 to enable WhisperX alignment and OTIO_EXPORT_ENABLED=1 to write out/final.otio. Kokoro ONNX is an optional local TTS provider for English and Hindi when model/voice files are installed and KOKORO_TTS_ENABLED=1; otherwise Edge TTS and gTTS remain automatic fallbacks. Model-weight and voice terms must be checked separately from software licences.

## Telegram and Cloudflare setup

The Worker requires `TELEGRAM_BOT_TOKEN`, `GITHUB_REPO`, `GITHUB_PAT`, `ALLOWED_CHAT_ID`, `TELEGRAM_WEBHOOK_SECRET`, `PIPELINE_CALLBACK_SECRET` and the `PROMPT_CONTEXT_KV` binding. The GitHub repository must hold these deployment secrets: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TELEGRAM_WEBHOOK_SECRET` and `PIPELINE_CALLBACK_SECRET`. Set the repository variable `CINEMA_WORKER_URL` to the Worker’s HTTPS URL. The long-lived `GITHUB_PAT` is a Worker-only secret, provisioned once through Wrangler and preserved by redeploys; it is deliberately not duplicated in GitHub Actions secrets. The deployment workflow creates or reuses the KV namespace, binds it, installs the other Worker secrets, registers the webhook and requires `/healthz` to report `ready`. Never paste tokens into chat or commit them to the repository.

The Worker is automatically redeployed when `cloudflare-worker/**` or its deployment workflow changes on `main`; it can also be redeployed manually from **Actions → Deploy Telegram Worker → Run workflow**. The deploy step refuses to run when required credentials are missing. A ready health response confirms configuration only; a real Telegram-to-GitHub production request is still required to prove the whole path.

### IFX news, daily update and the studio menu

`/start`, `/help` and `/menu` send an inline control center:

- **📰 Live News Reel** fetches the latest IFX Trades public news wire, shows three headlines and builds the reel from the story you tap.
- **🌅 Daily Market Update** runs the verified daily briefing immediately.
- **🎬 New Reel** keeps the normal topic/script flow.
- **📊 Job Status** shows the latest production stage.
- **🎥 Reference Video** explains the reference-style workflow.

The same modes are available as `/news` and `/daily`. A scheduled workflow (`.github/workflows/daily-market-reel.yml`) queues one daily update at **08:00 IST (02:30 UTC)**; it uses the same production workflow, secrets and delivery contract.

News and daily productions call `scripts/market_intelligence.py`, which reads the public IFX Trades feed (`/api/news`, `/api/intelligence/market-board`, `/api/intelligence/calendar`) and injects a bounded, source-stamped snapshot into the storyboard prompt. Real quotes are attached to data scenes, selected wire photographs replace unrelated stock images, and the grounded fallback (`build_news_storyboard`) still produces a valid, varied news reel when every language model is unavailable. It never invents a price, cause or direction call.

The render workflow accepts `mode=standard|news|daily` and an optional `news_item` JSON string. The Worker passes the selected story as structured `client_payload`; no headline needs to be re-scraped from chat text.

Language follows the topic unless the brief names one: news reels are English, while daily briefings and explainers default to simple Hinglish.

The render workflow installs Node/Remotion, Python media and voice packages, FFmpeg/ffprobe, Tesseract OCR and the required fonts on a fresh GitHub runner for each production. Optional free-tier keys (`GEMINI_API_KEY(S)`, `PEXELS_API_KEY(S)`, `PIXABAY_API_KEY(S)`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `MISTRAL_API_KEY` and `CEREBRAS_API_KEY`) improve provider choice but are not mandatory for the explicit degraded fallback. GitHub Models is optional. Provider quotas and model availability are provider-controlled; no free service promises unlimited throughput or uptime.

Delivery is inline whenever possible: `scripts/deliver_video.py` first makes a local H.264/AAC copy under 40 MiB with `scripts/telegram_master.py`, preserving duration, framing and audio. If inline delivery is refused, it falls back to a **direct** temporary download link (Litterbox, Uguu, then tmpfiles.org `/dl/` — never the ad-supported landing page). The original high-bitrate master remains in the Actions artifact. After Telegram confirms a video or link message, `out/telegram_delivery_report.json` records the delivery method and Telegram message ID and is uploaded as a separate artifact.

The **Full Video Engine Smoke Production** workflow installs the runtime from scratch, runs the complete orchestrated generation → media admission → Remotion render → enhancement → quality gate → final-frame gate → publishing-package pipeline, verifies the produced MP4 with ffprobe, and stores the test film and reports as a GitHub Actions artifact. It does not send the smoke film to Telegram.

## Colab / Kaggle GPU worker

notebooks/Kling_Class_GPU_Worker.ipynb remains the optional Wan 2.1 1.3B worker for Colab/Kaggle GPU runtimes. It preserves the existing sequential Telegram polling flow and local Wan callback while using the improved creative storyboard, market research, job-scoped media and post-production functions from this repository.

A free T4 allocation, quota, runtime duration, memory and throughput are not guaranteed. Telegram getUpdates polling cannot operate while the same bot has a webhook configured. Use a separate bot for simultaneous Cloudflare webhook and notebook polling. Do not assume Colab/Kaggle session storage is persistent.

Wan 2.2 TI2V-5B and larger models are not selected by default because their GPU memory requirements exceed what the existing free T4 workflow can reliably provide.

## Run and test

Run npm ci, install requirements.txt, then run:
- python -m unittest discover -s tests
- npm test
- npx tsc --noEmit

Video generation runs scripts/setup_real_audio.py and scripts/generate_assets.py before npm run build (or npm run build:landscape). GitHub Actions installs FFmpeg when missing. Run scripts/autonomous_qa_agent.py for unit tests, an isolated offline pipeline run, audio decoding checks and a short Remotion render.


## Automated Production House Engine (World-Class GitHub Stack)

Read [docs/FULL_FILM_PRODUCTION_STANDARD.md](docs/FULL_FILM_PRODUCTION_STANDARD.md) for the product promise, full-length film workflow, Telegram job lifecycle, editing/animation standard, technical and editorial QA, bounded repair loop, deliverables and end-to-end definition of done.

Read [docs/PRODUCTION_HOUSE_ECOSYSTEM.md](docs/PRODUCTION_HOUSE_ECOSYSTEM.md) for the complete production house setup integrating patterns from top GitHub repositories (**Remotion**, **MoneyPrinterTurbo**, **ShortGPT**, **Wan 2.1**, **LTX-Video**, and **ComfyUI**).

### Key Upgrades
1. **Real Videos Instead of Still Photos**:
   - `scripts/stock_video_engine.py` implements a waterfall search across **Pexels Video API**, **Pixabay Video API**, **Wikimedia Commons Video**, and **Internet Archive Open Movies**.
   - Ensures every scene receives real, dynamic cinematography rather than static photos.
2. **Elimination of Nonsense Girl / Model Photos**:
   - Abstract concepts (market, algorithm, inflation, crypto, tech) are automatically converted into concrete physical objects (trading screens, glowing microchips, banknote counters, server racks).
   - Removed conflicting portrait-attracting prompt tokens and "human activity" fallback tags.
3. **Standardized Broadcast Layout Grid**:
   - Eliminated erratic layout jumping (where titles previously flipped between top, bottom, and center).
   - All titles are anchored in the **Upper-Third Safe Zone** (`top: 11%` portrait / `8%` landscape).
   - Middle screen remains unobstructed for real video motion and visual charts.
   - Word-synced karaoke subtitles are pinned in the **Lower-Third Safe Zone** with zero visual collision.

## Free-first production intelligence

Read [docs/FREE_FIRST_PRODUCTION_MACHINE.md](docs/FREE_FIRST_PRODUCTION_MACHINE.md) for the architecture audit, compute limits, candidate repositories, licence gates and phased roadmap.

Optional tools:
- python scripts/hardware_doctor.py — read-only CPU/RAM/GPU/FFmpeg capability report; no model downloads or driver changes.
- python scripts/repo_scout.py --limit 30 — ranks GitHub repositories by licence signal, stars, recency and archive status. It never clones or executes results. Set GITHUB_TOKEN for higher API limits.
- python scripts/cost_ledger.py --output out/final.mp4 --video-data public/video_data.json — records measured duration, file sizes, providers and degraded-mode state. Unknown cash costs stay null, not zero.

## Model and GPU admission

- `python scripts/model_router.py` reports which local video models are even plausible for the detected NVIDIA free VRAM. It never downloads weights.
- `python scripts/model_router.py --list-models` prints the conservative model registry.
- See [docs/VIDEO_MODEL_AND_COMPUTE_MATRIX_2026.md](docs/VIDEO_MODEL_AND_COMPUTE_MATRIX_2026.md) for current model, licence and free-compute trade-offs.

This is a coarse admission gate, not a guarantee that a model will load or render successfully. Exact model revisions and workflows still require a benchmark.


## Reference-driven editing (new foundation)

The studio now includes an offline reference analyzer for user-supplied local videos and images:

```bash
python scripts/reference_analyzer.py --video /data/reference.mp4 --images /data/product.jpg --crop-to vertical
```

It extracts video format and shot-cut timing, creates a bounded frame contact sheet, inspects image dimensions, optionally asks a configured local Ollama vision model for a semantic description, and produces `out/reference_style.json`. It can smart-crop supplied images without stretching them. Set `CINEMA_VISION_MODEL` (for example, a locally installed vision model) to enable image descriptions; the default endpoint is local Ollama at `127.0.0.1:11434`.

The crop fallback uses image contrast/entropy as a focal-point heuristic; it is not semantic understanding and must not be treated as face/object detection. For production, use semantic subject and OCR/logo protection, generate crop previews and allow manual focal-point overrides. A social reel URL is a style reference only: this tool does not scrape, download or reproduce the creator's content.

See [docs/REFERENCE_DRIVEN_EDITING_AND_ORCHESTRATION.md](docs/REFERENCE_DRIVEN_EDITING_AND_ORCHESTRATION.md) for the intended reference workflow, safe integration steps and the Dagu/Kestra/Temporal decision. An optional Dagu DAG starter is in `orchestration/dagu/`. Dagu has not been installed on a remote VPS or benchmarked at runtime by this code change.


See [Studio operation](docs/STUDIO_UPGRADE.md) for Telegram modes, sound, motion, measured repairs and the optional Blender route.

### Software workflow reels

Give the studio a short software promo brief with two to four real steps in viewing order. The workflow renderer is selected automatically for a qualifying four-to-six-scene storyboard. You can supply exact labels, plus an optional short example note:

```text
/reel --duration=29s Create an IFXTrades Tradebook product reel about reviewing a decision. Close with “Open Tradebook” and ifxtrades.com.
Workflow: Trade record → Add your reason → Decision review
Example note: I wrote down what I saw before entering.
```

The layout carries the same objects through depth, alignment, interaction and the closing hold. The interface is marked as an illustration. Attached imagery can take the most relevant storyboard shot using the standard reference pipeline. Without a Workflow line, the director can use short labels grounded verbatim in the brief.

Supplied and licensed media are the default for productions. To enable generative footage or stills for deliberately synthetic concepts, set `CINEMA_GENERATIVE_MEDIA=1` locally or set the same Actions repository variable for hosted jobs.

Render the editable IFXTrades illustration directly without provider credentials:

```bash
npx remotion render src/index.ts MainComp out/ifx-workflow.mp4 --props=examples/ifxtrades-workflow.json
```

### Telegram reference attachments

You can now send a reference photo or video to the Telegram bot with a caption describing the new reel. A photo is fitted and inserted into the most relevant scene; a reference video is analyzed for aspect ratio and shot rhythm and guides the new edit without copying its footage or audio. Supported formats: JPG, PNG, WEBP, MP4 and MOV, up to 20 MB per attachment. The reference download is private to the ephemeral GitHub Actions runner and is not stored in a public bucket.

The bot requires the existing `TELEGRAM_BOT_TOKEN` GitHub secret. Semantic image understanding uses the existing `GEMINI_API_KEY` when available (model override: `CINEMA_REFERENCE_VISION_MODEL` or `GEMINI_MODEL`); this sends a resized reference image to Google's API and consumes its quota. If no Gemini key is supplied, configure a private Ollama vision endpoint with `CINEMA_VISION_MODEL`. Without either vision provider, the pipeline uses metadata and a conservative crop heuristic. This is not yet multi-image album ingestion, and the system should still be reviewed for clipped logos/text before commercial delivery.


## Brand selection

Telegram production is brand-neutral by default. IFXTrades branding and research are enabled only when the current brief explicitly requests IFXTrades / IndiaFXTrades or supplies an explicit brand option. The render workflow does not inject an IFX profile into unrelated topics.


## Render quality gate

Before Telegram delivery, the workflow now runs \`scripts/render_quality_gate.py\`:
- ffprobe checks for valid video/audio streams and a plausible duration.
- FFmpeg reports long black/frozen intervals for review.
- The storyboard audit records missing/repeated media and repetitive visual treatments.
- Tesseract samples the rendered MP4 and fails the job if OCR detects materially overlapping text boxes.

OCR is a practical automated screen, not a substitute for a human creative review. The report is saved as \`out/render_quality_report.json\` with the production telemetry artifact.


## Frame-by-frame QC team

After the normal quality gate, `scripts/qc_team.py` runs six named specialists on the rendered film and writes `out/qc_team_report.json`:

- Frame Pixel Inspector decodes the whole video (`scripts/frame_qa.py`), measures every analysed pixel of every frame, and reports black, blown-out and flat frames with timestamps.
- Motion Continuity Supervisor fails a scene with no visible motion or a freeze longer than one second.
- Colour & Exposure Supervisor fails an almost-dark or featureless scene.
- Typography & Safe-Zone Guardian checks headline fit, bullet counts and the measured OCR collision report.
- Voice & Loudness Engineer requires an audio stream, a sane mean level and no clipping.
- Storyboard Contract Auditor re-validates the keyframe plan with `validate_edit_plan()`.

The production orchestrator runs this team as the `frame_qa` stage, before the final-frame gate. The stage passes only when every specialist passes, so a failed frame check stops delivery and triggers the bounded repair loop. The report and the raw frame report (`out/frame_qa_report.json`) are uploaded with the production artifacts.

## One gate summary and production provenance

The orchestrator writes `out/production_gate_summary.json` at the end of every run, pass or fail. It lists each stage (`generate`, `media_preflight`, `render`, `enhance`, `quality_gate`, `frame_qa`, `final_frame`, `publish`), its final verdict and the repair count. The render workflow and the smoke workflow read this one file before delivery, so a gate can not pass in one place and be ignored in another.

`verify_video_data()` rejects a storyboard with no `jobId`, and a storyboard marked `sample: true` or `productionKind: sample`. The committed `public/video_data.json` is a sample with no production id, so a failed generation can not fall through to it and be delivered as the real brief. Every generated production stamps its own job id.

## Telegram-first production machine: deployment and operation

**The Telegram bot is the production trigger.** A message sent to the bot's private chat (or an authorized group where bot privacy settings permit it) is received by the Cloudflare Worker webhook. The Worker validates the request, creates a unique request ID and dispatches the `telegram_video_request` event to GitHub Actions. The workflow researches/directs the brief, generates media and voice, renders the MP4, runs quality gates, and sends the finished video or a failure notice back to the originating Telegram chat.

LinkedIn is not a render trigger. Publishing to LinkedIn is a separate downstream action and is not performed automatically by sending a Telegram brief.

### One-time Cloudflare setup

1. Add the deployment secrets and the `CINEMA_WORKER_URL` repository variable listed above. The Worker must already have its own `GITHUB_PAT` secret; on a brand-new Worker, provision it once using `npx wrangler secret put GITHUB_PAT --config cloudflare-worker/wrangler.toml`.
2. Run **Actions → Deploy Telegram Worker → Run workflow**, or merge a change under `cloudflare-worker/**` to `main`. The workflow creates/reuses `PROMPT_CONTEXT_KV`, binds it for this deployment, provisions the three Actions-managed Worker secrets, preserves the existing Worker-only `GITHUB_PAT`, sets `GITHUB_REPO` and `ALLOWED_CHAT_ID`, and registers the webhook without dropping pending Telegram updates.
3. The workflow verifies both `GET /healthz` (`status: ready`) and `getWebhookInfo`, then sends an authenticated `/id` probe to verify authorized chat ingress.
4. Send a real test brief such as `/video Explain how forex spreads work in a short educational reel`. Confirm a new `telegram_video_request` Actions run, inspect the production artifacts, and verify that the bot receives the final MP4 or a confirmed direct-download message.
5. The `/healthz` endpoint proves configuration only; it does not prove successful rendering or media delivery. The real test brief is the end-to-end acceptance test.

### Telegram group requirements

- In a private bot chat, send any topic or use `/video your topic`.
- In a group, add the bot and set BotFather `/setprivacy` to **Disable** if ordinary unaddressed text messages should trigger production. With privacy enabled, Telegram may only deliver commands, replies or messages that mention the bot.
- Set `ALLOWED_CHAT_ID` to the exact authorized chat ID. Group IDs are commonly negative; do not use the private-chat ID if production requests come from a group.
- Use `/id` in the intended chat to retrieve its chat ID. Never publish bot tokens, GitHub tokens or webhook secrets.

### Operational checks

- Send `/start` or `/help`: the bot should reply.
- Send `/id`: confirm the authorized chat ID.
- Send `/video Create a 30-second vertical explainer about ...`: the bot should acknowledge that the render is queued.
- GitHub Actions should start from the `repository_dispatch` event named `telegram_video_request`.
- On success, the finished MP4 (or a download link for a large file) returns to the same Telegram chat. On failure, the bot sends the run URL.
- Duplicate Telegram webhook deliveries are ignored for seven days when KV is configured. Prompt context and de-duplication keys share that KV namespace.
- `GET /healthz` confirms that the Worker is deployed and configured; it does not prove GitHub, Telegram or media providers are healthy. Use `getWebhookInfo` and a real test brief for end-to-end validation.

### Deployment boundary

The Worker deployment workflow now installs the bridge and registers the webhook after Worker/deployment-file changes land on `main), provided the required repository secrets and `CINEMA_WORKER_URL` are configured. Other repository code changes do not deploy the Worker. Do not consider the bridge live until the deployment workflow succeeds and a real Telegram-to-GitHub production test passes.


## Zero-budget GPU compute strategy

See [`docs/ZERO_BUDGET_GPU_WORKER_ARCHITECTURE.md`](docs/ZERO_BUDGET_GPU_WORKER_ARCHITECTURE.md) for the ₹0 compute design. Cloudflare remains the control plane; GitHub Actions remains the orchestration and deterministic render layer; Remotion + FFmpeg remain the final assembly pipeline. GPU generation is opportunistic and capability-routed: a user-owned PC is the preferred persistent no-cash worker when available, while Kaggle and Colab free GPUs are bounded, user-initiated batch capacity—not always-on servers. Vercel and Cloudflare serverless functions are not GPU workers. Jobs must checkpoint and resume, and must never silently claim high-quality generative footage when GPU capacity is unavailable. This architecture explicitly respects each provider's quotas, session limits and acceptable-use policies.


### Live progress and job status

The Telegram coordinator now supports authenticated production-stage callbacks and `/status` job lookup when Cloudflare KV is bound. See [docs/TELEGRAM_PRODUCTION_MACHINE_SETUP.md](docs/TELEGRAM_PRODUCTION_MACHINE_SETUP.md) for the required Cloudflare secrets, GitHub Actions variables, setup commands and end-to-end acceptance test. The repository does not deploy Cloudflare or change the Telegram webhook automatically.

## Free agent skills, stack and problem-solving Q&A base

This workspace also ships a curated free skills library and a question-and-answer base for solving real problems one by one:

- `skills/` — 153 free skills (official and community n8n packs, engineering workflow, design, docs, security, discovery), catalog in `skills/CATALOG.md`, upstream commits and licences in `skills/UPSTREAM.json`. A flat copy is installed in `.claude/skills/`.
- `AGENTS.md` — skills-first routing guide for AI agents, including the official n8n protocol.
- `stack/FREE_STACK.md` — free and open-source stack map with limits; `stack/mcp.example.json` — free MCP client example; `stack/install-free-stack.sh` — readiness check and helpers.
- `qa/` — Markdown questions and answers grouped by field, with an offline viewer (`qa/index.html`) and CLI (`python3 qa/qa.py`). Start here to solve and file each problem: `qa/<field>/<slug>.md`.

## Project 01: ProfileForge — LinkedIn Authority Engine

`profileforge/` turns a LinkedIn profile's own posts into voice-matched drafts, rendered visuals and an approval queue, then publishes through the official LinkedIn API or a manual export. It runs on the Python standard library (Pillow optional for PNG), SQLite storage and no scraping. See [profileforge/README.md](profileforge/README.md).

```bash
python3 -m profileforge.server --host 127.0.0.1 --port 8765
python3 -m unittest discover -s profileforge/tests -v
```

Importable n8n workflows are in `profileforge/workflows/`.
