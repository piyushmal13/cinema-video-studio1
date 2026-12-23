# Creative Director v2: topic comprehension + per-production art direction

Earlier upgrades varied the *edit* (story shape, hooks, shot treatments, caption
keyframes), but the Remotion renderer still executed one house look: navy base,
Montserrat/Inter/JetBrains Mono, dark-glass cards with a left accent bar, one
signature motif and one caption treatment. Two reels on different topics could
therefore read as the same template with different words.

Creative Director v2 adds two stages before storyboard generation and makes the
renderer consume them directly.

## Pipeline

1. **Topic comprehension** — `scripts/topic_comprehension.py:comprehend_topic`
   extracts the real subject, viewer question, domain profile, audience,
   thesis, tension, assumption, emotional arc, concrete visual motifs, pacing
   and grounded evidence. It never invents facts, prices or sources: without a
   supplied script or research context, `evidence.mode` is `conceptual` and
   `findings`/`mechanism` stay empty. The compact prompt contract returned by
   `topic_brief_instruction` is appended to both the system and user prompts.
2. **Art direction** — `scripts/art_direction.py:build_art_direction` turns the
   brief, production identity, master direction, playbook, explicit brand
   colour, format and the last three productions' visual memory into one
   coherent design system. `art_direction_instruction` states that contract for
   the storyboard model; `apply_art_direction_to_scenes` attaches each scene's
   `designCue`, `accentColor`, `transitionStyle` and (when absent)
   `cameraMotion` after the final cut is chosen.
3. **Rotation memory** — `scripts/production_memory.py` records the art
   direction and topic brief alongside the existing edit identity.
   `recent_art_direction(job_id, limit=3)` feeds back the newest-first families,
   palettes, type pairings, layouts, motifs, transitions, caption treatments
   and background kinds. Consecutive reels avoid each other on every axis; even
   with an exhausted catalogue the immediately previous choice is not repeated.
4. **Renderer** — `public/video_data.json` carries `topicBrief`,
   `artDirection` and `artDirectionSignature` (plus `out/production_report.json`
   diagnostics). `src/MainVideo.tsx` resolves and provides the direction via
   `src/artDirection.tsx:resolveArtDirection` / `ArtDirectionProvider`; all
   visual families consume `useArtDirection()`.

## Design system catalogue

| Axis | Options | Examples |
| --- | --- | --- |
| Visual families | 16 | `swiss_brutalist`, `editorial_ivory`, `nocturne_cinema`, `botanical_atlas`, `terminal_amber`, `bauhaus_primary`, `risograph_zine`, `quiet_minimal` |
| Palettes | 32 | light, dark and vivid worlds; `ink`/`muted`/`onAccent` contrast-checked >= 4.5:1 |
| Type pairings | 12 | Montserrat, Inter, Space Grotesk, Oswald, Bebas Neue, JetBrains Mono, Noto Serif, Playfair Display, Fraunces |
| Layout grammars | 8 | `side_editorial`, `split_counterweight`, `full_type`, `magazine_stack`, … |
| Atmospheres | 10 | `celluloid`, `paper_grain`, `print_halftone`, `clean_air`, `neon_haze`, … |
| Caption treatments | 7 | `clean`, `documentary`, `editorial`, `karaoke`, `ticker`, `box` |
| Procedural motifs | 14 | `diagonal`, `orbit`, `halftone`, `contour`, `ribbon`, `blueprint`, `rays`, `constellation`, `pulse`, `papercut`, `brackets`, `scan`, `grid`, `none` |
| Frames | 4 | `film_gate`, `crop_marks`, `inset`, `none` |

Each family carries domain and topic-kind affinities, so finance topics land in
coherent worlds (for example `terminal_amber`) rather than random palettes,
while the rotation guard still prevents back-to-back repetition. An explicit
`--color=#RRGGBB` or IFX gold becomes the palette accent with a contrast-safe
`onAccent` ink.

The `artDirection` object contains `signature`, `family`, `familyLabel`,
`concept`, `palette`, `typography`, `layout`, `background`, `graphics`, `motion`,
`atmosphere`, `captions`, `brand`, `audio`, `sceneDirections`, `uniqueness` and
`rendererTokens`. `SceneItem.artDirection?: string` is unchanged for legacy
compatibility; new per-scene cues live in `SceneItem.designCue`.

## Renderer consumption

- `src/artDirection.tsx`: contract, `DEFAULT_ART_DIRECTION`, resolver with
  section-wise defaults, `useArtDirection()` (safe default when no provider is
  present), `legacyArtDirection()` for old `video_data.json`, and helpers for
  alpha mixing, readable text/accent colours, fonts, easing, panel surfaces,
  accent chrome and per-scene cues.
- `src/components/ArtMotif.tsx`: procedural `ArtMotif`, `SceneMotifLayer`,
  `ArtFrame` and `ArtBrandTag`.
- Shared primitives and authored scenes: `SceneDirector`, `ViralScene`,
  `ProductMotionStage`, `PrecisionStage`, `ProductDemoEffects`,
  `ShortFormEffects`, `VfxOverlay`, `SceneChoreography`, `ShotMotion`,
  `CinemaBackdrop`, `EditorialAtmosphere`, `ProductionSignature`,
  `ThreeDScenes`, `CartoonWorld` and `CharacterScene`.
- `MainVideo.tsx` drives captions (style, font, weight, uppercase, tracking,
  background, position, active colour), transitions, atmosphere, frame, brand
  placement and the active scene's motif/accent.

Old `public/video_data.json` files without `artDirection` still render through
`legacyArtDirection`/`DEFAULT_ART_DIRECTION`, and the existing public output fields
are preserved.

## Verification

- `python -m unittest tests.test_topic_comprehension tests.test_art_direction tests.test_production_memory`
- `python -m unittest discover -s tests`
- `npm test` and `npx tsc --noEmit`

The unit tests cover domain grounding, no invented evidence, deterministic
seeds, unique signatures, rotation against recent memory, contrast/readability
of every catalogue palette, scene cue application and legacy fallback behaviour.
