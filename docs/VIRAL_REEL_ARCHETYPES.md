# High-retention animated reel archetypes

This is a **format library**, not a list of copied videos. No specific reel,
creator, like count or view count is claimed. Live web research was unavailable
when this was written, so these are generic, non-infringing structures distilled
from widely documented short-form editing practice. The studio's story shapes
and keyframe plan can express each one without reusing anyone's footage, script
or audio.

Each archetype lists the beat map the director should aim for. Map `hook`,
`setup`, `turn`, `proof` and `payoff` to `SceneCraft.role` from
`scripts/viral_craft.py`.

## 1. Contradiction hook

- 0–2 s: state the common belief, then immediately signal it is incomplete.
- 2–8 s: show the first concrete counter-example, not an opinion.
- 8–16 s: reveal the mechanism that the belief missed.
- 16–24 s: one sourced detail that would be hard to argue with.
- End: restate what is actually true; do not repeat the hook wording.
- Craft: `stagger_burst` hook, hard cut at the first beat, pattern interrupt at the mechanism reveal.

## 2. Countdown stakes

- 0–2 s: name the concrete stake (time, money, safety, opportunity).
- 2–22 s: three to five items in increasing surprise, each a different physical subject.
- End: reverse the opening assumption and resolve the stake.
- Craft: one punch per item on its nearest beat; scale grows slightly across items.

## 3. Myth bust

- 0–2 s: the myth in one short sentence.
- 2–10 s: two visible pieces of evidence that contradict it.
- 10–20 s: explain the boundary where the myth is actually true.
- End: the corrected statement.
- Craft: `contradiction` typography, `comparative_split` or `split_compare` on the evidence beats.

## 4. Before / after transformation

- 0–2 s: show the result first (reveal hook).
- 2–8 s: go back to the before state with the same object in frame.
- 8–18 s: the mechanism of change, shown as ordered steps.
- End: return to the result with a new detail visible.
- Craft: loop rhyme is mandatory; the last frame should echo the first composition.

## 5. Case file

- 0–2 s: a single intriguing document, object or frame.
- 2–18 s: three exhibits, each revealing one new fact or measurement.
- End: the finding, stated once.
- Craft: `process_blueprint` / `timeline` graphic family for exhibits; quiet captions.

## 6. Inside the process

- 0–2 s: enter a real place mid-action.
- 2–18 s: spatial continuity through entrance, work, instrument, risk, exit.
- End: the consequence of the process in one human-scale detail.
- Craft: camera grammar coherence; ambient drift only, no decorative motion.

## 7. Kinetic type lesson

- 0–2 s: one loaded word fills the frame.
- 2–16 s: word-by-word reveal that builds a single sentence or formula.
- End: the sentence resolves into one final accent word.
- Craft: `stagger_burst` hook, `resolve` payoff, exact `wordHits` alignment.

## 8. Data reveal without invented numbers

- 0–2 s: show the question the data should answer.
- 2–16 s: reveal only supplied or retrieved values, one per beat, each labelled.
- End: state the uncertainty if complete data is unavailable.
- Craft: bars grow with `easeOutCubic`; never stage an empty chart.

## 9. Character mini-story

- 0–2 s: character already in motion, no introduction.
- 2–16 s: one decision, one consequence, one reaction.
- End: a small change in the character's world that echoes the opening.
- Craft: `character_explain` / `cartoon_story` beats from `apply_motion_direction`; limit cast appearances.

## 10. Product demo

- 0–2 s: the result of using the product, mid-action.
- 2–10 s: the real problem shown before the product appears.
- 10–20 s: one feature demonstrated through a physical action or interface.
- End: one clear next step, only when the brief requested a CTA.
- Craft: `product_stage`, `dashboard_grid` / `feature_stack`, `demo_cta` only when explicitly requested.

## Shared rules across all archetypes

- One idea per beat; a new subject, scale or information layer every 1.5–3 seconds.
- First frame is already moving; no logo, greeting or static title card.
- At most one deliberate pattern interrupt per reel.
- Captions reveal on the spoken rhythm and never overlap the title.
- Endings resolve the hook instead of restating it.
- No invented facts, prices, quotations, testimonials or sources.

## Studio mapping

`scripts/creative_director.py::STORY_SHAPES` and `scripts/viral_engineer.py`
select the archetype family; `scripts/viral_craft.py` writes the keyframe plan;
the Remotion components listed in `docs/REEL_CRAFT_ENGINEERING.md` render it.
