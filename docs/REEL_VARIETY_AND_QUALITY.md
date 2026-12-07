# Reel variety and quality: repetition audit

This document records why consecutive reels could look and read like the same
film, and what changed. It is an engineering note, not a promise that a free
provider always returns good footage.

## Root causes found

1. **Keyless storyboard regression.** `generate_storyboard` used only the
   Pollinations GET text endpoint. Long prompts were truncated into a URL, the
   endpoint frequently returned 404/429, and every failed production dropped
   into `build_fallback_storyboard`.
2. **Fixed degraded template.** That fallback had one narration list and one
   six-scene table per topic class. Only `{topic}` and a shuffle of the middle
   scenes varied, so kickers, headlines, camera moves and queries repeated.
   Travel and story briefs fell through to the same generic branch.
3. **Prompt-only identity.** The hook type (`viral_engineer.build_viral_plan`)
   and English narrator (`prompt_intent._voice_for`) were hashes of the prompt
   text alone. Re-sending one brief always produced the same opening grammar and
   voice.
4. **All-graphic explainers.** `enforce_explainer_visuals` converted every
   explainer/technology scene to `mediaMode: graphic`, removing all live-action
   cinematography from those reels.
5. **Deterministic stock selection.** `stock_video_engine` always took the
   first Pexels/Pixabay/Archive.org result and bypassed the media-usage ledger.
6. **Headline-only render seed.** `MainVideo` seeded generated artwork from
   headlines only, so two scenes sharing a headline shared a backdrop.
7. **Stale reference state.** Local and notebook workers re-read reference
   manifests left by an earlier, unrelated production.

## Controls added

| Cause | Control |
| --- | --- |
| 1 | Pollinations POST `/openai` with `response_format: json_object` is tried first; 402 stops immediately, other errors fall through to GET. A failed validation gets one retry with an explicit word minimum. |
| 2 | `scripts/fallback_storyboard.py` selects a beat sequence, shot variants and narration variants from `job_id` + topic. Six scenes, concrete filmable queries, unique queries, honest `degradedMode` flag. |
| 3 | `build_viral_plan(..., variation_key=JOB_ID)` and `parse_prompt_intent(..., variation_key=JOB_ID)` rotate hook grammar and narrator per production. |
| 4 | `enforce_explainer_visuals` keeps scenes whose query names a filmable subject; only abstract queries become graphics. |
| 5 | `_rotated()` offsets candidate order by a job/scene seed; stock results are checked against `MediaUsageLedger` and remembered after use. |
| 6 | `videoSeed` includes `jobId`, `visualSeed` and `visualQuery`. |
| 7 | `_reference_files_are_current()` requires reference files to be recent (default 6 hours); `CINEMA_REFERENCE_ENABLED=0` disables them entirely. |

## Environment controls

- `CINEMA_JOB_ID`: production key. Always set a fresh value per request; the
  worker and Actions workflow already do this.
- `CINEMA_REFERENCE_ENABLED=0`: never apply leftover reference files.
- `CINEMA_REFERENCE_MAX_AGE_SECONDS`: reference freshness window (default 21600).
- `POLLINATIONS_TEXT_MODEL`: keyless text model (default `openai`).

## What this does not guarantee

Free providers can be busy, rate-limited or unavailable. The fallback is now
varied and honest, but it is authored scaffolding, not researched reporting.
A production with no working AI provider should still disclose
`degradedMode: true` and should never invent facts, prices or sources.
