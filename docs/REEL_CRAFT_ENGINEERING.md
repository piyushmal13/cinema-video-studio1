# Reel craft engineering: keyframe choreography

## Scope and honesty

This document describes the craft model implemented in the studio. Live web
search and the paired browser were unavailable in the environment where this
was written, so no specific viral reel, creator, view count or like count is
being cited here. Nothing copies another creator's footage, layout or audio.
The patterns below are established short-form editing principles, encoded as
data so the renderer can reproduce them deterministically per production.

## Craft model

`scripts/viral_craft.py` converts a timed storyboard into an explicit edit plan.
Every scene receives a `craft` object with:

- `role`: `hook`, `setup`, `turn`, `proof` or `payoff`;
- `keyframes`: a list of tweens (`atSec`, `durationSec`, `property`, `from`,
  `to`, `easing`, `label`) for `scale`, `opacity`, `x`, `y` and `rotate`;
- `interrupt`: zero or one pattern interrupt in the middle of the reel, with
  style `flash`, `wipe`, `shake`, `hold` or `scale_pop`;
- `typography`: word-by-word reveal with an accent word and per-word hit times;
- `loopRhyme`: the closing shot deliberately echoes the opening energy.

Named easings: `easeOutCubic`, `easeInCubic`, `easeInOutCubic`, `easeOutBack`,
`easeOutExpo`, `snap`, `linear`. `scripts.viral_craft.keyframe_value` is the
reference interpolation implementation; the renderer uses the same curves.

## Edit principles encoded

1. **Motion on frame one.** The hook enters from a slightly oversized scale
   (entry > 1.0) with `easeOutBack`, so the first frame is already moving.
   Static title-card openings are not allowed.
2. **Continuous camera grammar.** Every shot has a slow `x`/`y` drift derived
   from its camera motion (`pan_left`, `tilt_up`, `drift_diagonal`, ...), using
   `easeInOutCubic` (linear only for `handheld`).
3. **Beat-synced punch.** One scale punch per shot lands on the nearest
   musical beat in the middle band of that shot, overriding the ambient drift.
   Beat timestamps come from `librosa.beat.beat_track` (true musical pulse),
   with onset detection kept only as a fallback for sparse tracks.
4. **One pattern interrupt per reel.** A single scene in the middle third gets
   a sudden scale pop or tilt snap, then settles. This is the retention reset;
   more than one per reel reads as noise.
5. **Word-synced type.** Headline words reveal on evenly spaced hits inside the
   first ~1.4 seconds, with one accented word chosen by the production seed.
6. **Loop closure.** The payoff scene is flagged as a loop rhyme so it can
   resolve the hook rather than restart it.
7. **Hard cuts.** Transitions remain hard cuts; the keyframes carry the motion,
   which is what short-form feeds actually show.

## Determinism and anti-repetition

Every random-looking choice (punch offset, interrupt scene, interrupt style,
accent word, easing family) is derived from `CINEMA_JOB_ID` plus the scene
index/headline. Re-running the same job reproduces the same edit; a new job on
the same brief gets a different keyframe track.

## Renderer integration

The plan is consumed on the render side by:

- `src/choreography/keyframes.ts` — the TypeScript port of the named easings
  and `keyframeValue`, so Python and Remotion agree on every curve;
- `src/components/SceneChoreography.tsx` — applies entry, drift, beat punch,
  the mid-scene hard cut/grade shift, pattern interrupt overlay and exit rise;
- `src/components/ShotMotion.tsx` — a reduced echo of the motion on the type
  layer plus the hook's first-frame reveal;
- `src/components/ViralScene.tsx` and `src/components/SceneDirector.tsx` —
  word-by-word reveals use the authored `typography.wordHits` and accent word;
- `src/MainVideo.tsx` — threads `scene.craft` into all of the above.

Static sample data without `craft` no longer renders as a frozen card.
`resolveSceneCraft()` in `src/choreography/keyframes.ts` returns a valid
plan for every scene: the authored one when it exists, otherwise a plan with
the same grammar (entry, reveal, camera drift, beat punch, exit) derived from
the scene's own timing, camera motion and headline. The same function drops
unrenderable keyframes (NaN time, zero duration, wrong property) and clamps
scale, rotation and opacity, so a damaged plan can not black out a frame.

The renderer also honours all three `typography.mode` values now:
`stagger_burst` for the hook, `word_by_word` for body scenes and `resolve`
for the payoff, where the line converges from a spread with a short blur. A
`loopRhyme` payoff skips the exit rise so the last frame matches the opening
framing.

`scripts/viral_craft.py` exposes `validate_edit_plan()`, which reports missing
entry/reveal keyframes, unknown easings, non-positive durations and out-of-range
opacity before a plan reaches the renderer.

## Data contract

`generate_assets.main()` calls `build_edit_plan()` after beat snapping and
writes:

- `scene["craft"]` on every scene;
- `videoData["editPlan"]` with the full plan and `patternInterruptScenes`.

The renderer can therefore stay declarative: it reads the plan instead of
inventing timing inside each component.

## Limitations

A keyframe plan is necessary but not sufficient for a high-quality reel. Media
relevance, factual accuracy, voice quality, licensed sources and the render
QA gate still matter. Free providers can degrade; a production that falls back
must keep `degradedMode: true` and must never invent facts or market data.
