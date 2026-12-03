# Editorial craft — what the automated editor now does

This document maps the studio's automatic editing decisions to the tools a senior short-form editor uses in CapCut, VN or Premiere. Every item is code, not a prompt suggestion.

| Editor technique | Implementation | Where |
|---|---|---|
| Cut on the beat | Internal scene boundaries move to the nearest detected music beat within ±0.30 s; total narration duration is unchanged | `scripts/generate_assets.py::snap_scene_boundaries_to_beats` |
| Hard cuts | `cut` boundaries get zero transition padding and no `TransitionSeries.Transition` | `src/MainVideo.tsx`, `scripts/visual_director.py` |
| Punch-in / two-camera illusion | Every scene is split into two physical shots at the nearest beat inside the middle half of the scene; each shot has its own push or pull and a grade shift | `src/components/SceneChoreography.tsx` |
| Camera position / pan | `cameraMotion` drives slow drift, pan travel direction and per-shot origin | `src/components/CinemaBackdrop.tsx`, `ShotMotion.tsx`, `SceneChoreography.tsx` |
| Rhythmic emphasis | A short scale pulse on each nearest beat, subtle enough not to disturb OCR | `SceneChoreography.tsx`, `CinemaBackdrop.tsx` |
| Karaoke / word pops | Word-level captions with spring entry, active-word colour chip, scale pop and optional documentary underline | `src/MainVideo.tsx::SubtitleOverlay` |
| Text animation variety | Eleven visual treatments with distinct layouts, reveals, kickers and ghost indices | `src/components/SceneDirector.tsx`, `scripts/visual_director.py` |
| Colour / look | Per-treatment filters plus a per-shot grade shift and a restrained film-finish layer (grain, scanlines, light sweep, vignette) | `CinemaBackdrop.tsx`, `EditorialAtmosphere.tsx` |
| Auto-reframe | Downloaded stills crop to 9:16 or 16:9 around the detected face with headroom | `scripts/smart_framing.py` |
| B-roll relevance | Literal Openverse results require two subject matches; related-family fallbacks are scored separately so an unrelated parliament photo cannot win a finance shot | `scripts/generate_assets.py::_openverse_score` |
| Sound design | Scene SFX cues, beat-tracked ambient bed, sidechain ducking and loudnorm master | `scripts/generate_assets.py::mix_final_audio` |
| Quality control | Plan-level media coverage, opening media, treatment variety, render motion, real scene-change count and OCR collision checks | `scripts/visual_quality.py`, `scripts/render_quality_gate.py` |

## Why two shots per scene matters

A five-second still with a slow zoom still reads as one slide. Splitting it into two shots with a hard beat-aligned cut, a punch-in on the first half and a slightly wider pull on the second half gives the viewer the rhythm of a two-camera edit without needing a second media asset. The grade shift makes the cut legible even when the underlying image is similar.

## What is deliberately not done

- No speed ramps on narration: they would desynchronise word timings.
- No J/L cuts: the master audio is one mixed stem, so per-scene audio handles would require a different timeline architecture.
- No viral-clone copying: reference videos inform pacing and type zones only; source pixels and audio are never reused.

## Live proof path

Inspect any production artifact's `out/render_quality_report.json`. A healthy edit shows:

- `plan.media_coverage` at or above 0.90
- `plan.opening_media_backed: true`
- `render.motion.low_motion_share` near 0.0
- `render.cuts.shot_count` roughly twice the planned scene count after `SceneChoreography`
- `text_overlap.passed: true`
