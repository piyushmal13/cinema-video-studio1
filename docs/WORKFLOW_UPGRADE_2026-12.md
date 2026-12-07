# End-to-end workflow upgrade (Dec 2026)

## How the stages now connect

1. **Trigger** — Telegram → Cloudflare Worker → `repository_dispatch` → `render-video.yml`.
2. **Direction** — intent, topic kind, research, creative identity, viral plan, then the **master director** (`scripts/master_director.py`). It produces one JSON brief covering concept and audience psychology, script/line discipline, 2D/3D visual system, camera and lens, lighting and mood, effects, keyframe editing policy, sound and marketing. With `GEMINI_API_KEY` it is model-generated; otherwise a deterministic director fills the same schema. Its compact form is appended to the storyboard system prompt, and its bounded per-scene fields (`lens`, `lighting`, `mood`, `effects`, `artDirection`) are merged after validation. Marketing copy feeds `post_production.py`.
3. **Storyboard** — Ollama → Gemini → free OpenAI-compatible providers →
   Pollinations POST/GET → varied subject-led fallback.
4. **Senior editor pass (new)** — `scripts/senior_editor_pass.py` critiques
   hook length, generic/repeated headlines, missing kickers and abstract visual
   queries before any media is fetched. With `GEMINI_API_KEY` it asks Gemini for
   a bounded JSON critique; otherwise it applies the same rules locally. It can
   only edit `headline`, `kicker` and `visualQuery` — never narration, facts,
   timing or numbers. Results are written to `editorNotes`, `editorScore`,
   `editorSource` in the production report.
5. **Scene refinement** — query diversification, shot families, motion
   direction, explainer realism, visual treatments.
6. **Keyframe edit plan** — `scripts/viral_craft.py` emits entry/drift/punch/
   exit keyframes, a true mid-scene cut, multiple retention resets, caption
   interrupts and reveal timestamps.
7. **Media + audio** — licensed/generated media, Edge TTS/gTTS, beat detection,
   `mix_final_audio` with frame-accurate micro-drops at authored reveal points.
8. **Render** — Remotion consumes every craft field via
   `src/choreography/keyframes.ts`, `SceneChoreography`, `ShotMotion`,
   `ViralScene`, `SceneDirector`, `CaptionInterrupt`, `Hybrid3DStage` and
   `ThreeDCharacterWorld`.
9. **Quality gates** — stream/OCR gate, then **final-frame verification (new)**:
   `scripts/final_frame_verification.py` extracts first and last frames and
   fails a black or frozen ending. This runs in CI between the MP4 gate and
   Telegram delivery.
10. **Publishing** — cover frame, social caption, hashtags, Telegram delivery.

## Gemini subscription/API note

A Gemini *subscription* (chat UI) does not automatically expose an API key to
CI. To activate the model critique, add `GEMINI_API_KEY` as a GitHub Actions
secret. Without it the local editor still runs, and Pollinations remains the
keyless storyboard route. The studio never claims a key exists when it does not.

## What is not claimed

- No system can guarantee a specific like count; distribution and timing are
  external.
- No code can substitute for a GPU or licensed media at volume.
- Gemini vision review of rendered frames is not enabled; final-frame
  verification uses deterministic image metrics today.
