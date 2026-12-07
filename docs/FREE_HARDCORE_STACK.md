# Hardcore free production stack

Run `python scripts/free_stack_doctor.py` (or `--json`) for a live inventory of
what is configured on this machine. The doctor sends no prompts and downloads
nothing.

## What is genuinely free in 2026

Source inspected: Apiframe, "Free AI Video Generation API: What's Actually Free
in 2026" (updated 29 Oct 2026),
`https://apiframe.ai/blog/free-ai-video-generation-api-2026`.

Its conclusion is blunt: hosted "free" AI video is trial credits, watermarks,
720p/length caps and queues. **Truly free generation means running an open model
yourself.** Open-source options named: Wan 2.2 (Apache 2.0), Mochi 1 (Apache
2.0), LTX-Video, HunyuanVideo (community licence — read it before commercial
use). The repo's existing Wan notebook, ComfyUI adapter and LTX-Video Space
client are the correct routes for that; this change does not pretend otherwise.

## Paths this studio already has

| Path | Cost | Role |
|---|---|---|
| Pollinations text POST/GET | keyless, best-effort | storyboard director |
| Pollinations image / video | keyless, best-effort | generated stills and motion clips |
| Hugging Face LTX-Video Space | free queue | real generative video clips |
| Gemini / GitHub Models / Groq / OpenRouter / Mistral / Cerebras | free tiers with quotas | storyboard + visual-query refinement |
| Pexels / Pixabay | free API keys | real licensed stock video |
| Wikimedia / Openverse / Archive.org | CC0/public domain | licensed stills and footage |
| Edge TTS / gTTS / Kokoro | free / local | narration |
| Ollama / ComfyUI / Wan notebook | own hardware | private generation |

## Fully local, no key, no model download

New in this build:

- `src/components/ThreeDCharacterWorld.tsx` — a drawn 2D character placed in a
  real 3D set (floor grid, lights, fog, orbiting rings, camera dolly) using the
  already-installed `@remotion/three` and `three`. This is the "flat character
  in a 3D world" format without any generative API, and it is frame-deterministic.
- `src/components/Hybrid3DStage.tsx` — CSS-3D rotating object for non-character
  beats.
- `scripts/viral_craft.py` — keyframes, multi-reset retention rhythm, caption
  interrupts and reveal-timed audio drops.
- `scripts/free_stack_doctor.py` — honest readiness report.

## What still needs hardware or a key

- High-fidelity generative 2D-character-in-3D-world footage: Wan 2.2 / Mochi 1
  / LTX-Video on a real GPU, or a hosted key. Set `COMFYUI_BASE_URL` with a
  workflow, or run the Colab/Kaggle Wan notebook.
- Reliable high-volume storyboards: any configured LLM key from the table.
- Licensed 4K stock at volume: `PEXELS_API_KEY`, `PIXABAY_API_KEY`.

No code change can replace a GPU or a quota. The studio degrades honestly and
marks `degradedMode: true` when it does.
