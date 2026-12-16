# Ultimate Format Trees, VFX and Master Approval

This upgrade adds a format-first directing layer on the existing 100% free stack.

## 1. Format brainstorm directory

`scripts/format_playbooks.py` defines 8 complete content trees:

| Playbook | Use for | Core tree |
| --- | --- | --- |
| `news_highlight` | breaking news, headlines, current affairs | hook -> proof -> context -> key detail -> impact -> caveat -> takeaway |
| `explainer` | how/why/tutorial explanations | question -> misconception -> step 1 -> step 2 -> proof -> implication -> recap |
| `product_ad` | product promos, ads, launches | pain -> old way -> reveal -> feature proof 1 -> feature proof 2 -> objection -> CTA |
| `tutorial_series` | day-wise lessons (e.g. Forex Day 1) | episode promise -> setup -> step 1 -> step 2 -> step 3 -> mistake -> next day |
| `market_update` | verified market updates | market hook -> verified move -> driver -> context -> risk -> watch next -> takeaway |
| `story_documentary` | real stories and profiles | cold open -> context -> challenge -> turning point -> detail -> resolution -> theme |
| `travel` | destination reels | arrival hook -> context -> sensory detail -> hidden gem -> tip -> peak -> invitation |
| `technology` | tech and science explainers | capability hook -> what it is -> how it works -> proof -> limitation -> impact -> takeaway |

Each tree carries hook formulas, 7 beats, typography rules, palette, camera cycle,
transition cycle, VFX stack, sound cues, voice tone/pace/pauses, retention rules
and negative rules. The generated JSON directory lives at
`docs/FORMAT_BRAINSTORM_DIRECTORY.json`.

Regenerate it with:

```bash
python scripts/format_playbooks.py
```

## 2. New specialist employees (36 total)

- `format_playbook_architect` selects the tree from the brief.
- `news_highlight_editor`, `explainer_curriculum_designer`,
  `advertising_strategist`, `tutorial_series_designer` run for their format.
- `vfx_supervisor` assigns VFX, camera, transitions and sound cues per scene.
- `keyframe_choreographer` owns beat-synced keyframe generation.
- `master_approval_editor` reviews and repairs the plan before assets and voice.

## 3. Master approval gate

`scripts/master_approval.py` scores hook, structure, visual variety, typography,
retention, voice readiness and factual caution. It shortens over-long headlines,
varies duplicate visual queries, and pins the opening hook and closing payoff.
The result is written to `out/master_approval_report.json` and copied into
`public/video_data.json` as `masterApproval`.

The approval is a plan preflight. It does not certify facts; news and market
claims still need source context from the research/market snapshot.

## 4. Renderer VFX layer

`src/components/VfxOverlay.tsx` renders a deterministic overlay for each
playbook cue: `impact_flash`, `news_ticker`, `light_sweep`, `lens_flare`,
`speed_lines`, `data_focus`, `ui_highlight`, `diagram_build`, `grid_surge`,
`type_glitch`, `split_mask`, `particle_bloom`, `step_counter` and `film_grain`.

## 5. Telegram bot and n8n

`scripts/telegram_polling_bot.py` now detects the format tree and tells the user
which tree was selected. New hint commands: `/news`, `/ad`, `/explain`,
`/tutorial`.

`orchestration/n8n/cinema-production-workflow.json` is an importable free n8n
template: Telegram Trigger -> GitHub repository_dispatch -> Telegram reply.

## 6. Free stack

No paid API is added. All playbook routing, approval scoring and VFX overlays
run locally. Free LLM providers, Remotion, FFmpeg, faster-whisper and GitHub
Actions remain the production stack.
