# Single-point-of-failure audit

The studio is deliberately built as a waterfall: each stage has a primary
provider and at least one fallback. This document lists what actually exists,
so "not dependent on one node" is a checked property, not a slogan.

| Stage | Primary | Fallbacks | Residual single point |
|---|---|---|---|
| Trigger | Cloudflare Worker webhook | Telegram long-polling bot (`telegram_polling_bot.py`) | Telegram bot token / GitHub repo access |
| Brief understanding | `classify_topic` + `parse_prompt_intent` | skill files in `prompts/skills` | none (local code) |
| Research | Yahoo Finance, Google News RSS | DuckDuckGo, Google Trends RSS | all network blocked → research context omitted, never invented |
| Storyboard | Ollama | Gemini (multi-key, multi-model) → free OpenAI-compatible chain → Pollinations POST → Pollinations GET → varied subject-led fallback | none for *getting* a storyboard; quality degrades honestly |
| Master direction | Gemini (`GEMINI_API_KEY`) | deterministic master director with identical schema | none for structure |
| Editorial critique | Gemini senior editor | deterministic local editor | none |
| Media | Pexels/Pixabay keys | Archive.org → Wikimedia video → Wikimedia photo → Openverse → ComfyUI → Pollinations image → procedural graphic | no licensed media if all providers fail |
| Voice | Edge TTS (rotating voices) | gTTS → local Kokoro ONNX | none offline (gTTS needs network) |
| Alignment | WhisperX | faster-whisper → TTS word timings | none |
| GPU video | user-owned PC / ComfyUI | Kaggle → Colab Wan notebook → opportunistic Pollinations/HF Space | no GPU → generated-motion attempts degrade |
| Render | Remotion (3 workers, x264 faster) | orchestrator retry with reduced concurrency and CRF 20 | GitHub Actions runner |
| Quality | `render_quality_gate` + `visual_quality` | `final_frame_verification` | ffprobe/Tesseract must exist in CI |
| Delivery | inline Telegram MP4 | Litterbox → Uguu → tmpfiles.org direct link | Telegram upload limits / link expiry |
| Orchestration | `production_orchestrator.py` | fresh `CINEMA_JOB_ID` on each repair changes identity, hook and keyframes | max 2 repairs by design |

## Orchestrator behaviour

`python scripts/production_orchestrator.py` runs generate → render → quality
gate → final-frame check → publish, verifies the artefact after each stage, and
on failure either retries with a fresh production key or replays from
generation after a QA failure. It writes
`out/production_orchestration_report.json` with every command, exit code,
verification result and repair reason. It is safe to call from GitHub Actions
or locally; it never silently skips a failed verification.

## Honest remaining concentrations

- One GitHub repository and one Actions runner are still required for the
  hosted path. A self-hosted runner removes that.
- A Gemini subscription does not create an API key. Without
  `GEMINI_API_KEY`, model direction/critique fall back to deterministic code;
  the storyboard still works via Pollinations.
- All hosted "free" video tiers are quotas or trials; see
  `docs/FREE_HARDCORE_STACK.md`. True unlimited generation requires own GPU.
