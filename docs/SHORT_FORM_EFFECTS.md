# Short-form effects learned from two public reels

This is an editorial-direction study, not a copy. No source video, audio, caption text, font file, logo or thumbnail from either reel is stored or reused in this project. Only observable technique was translated into independent Remotion components.

## Reel 1 — @tech2broker (post `DgW1WwNAvAu`)

Observable direction:
- near-black, heavily graded footage;
- one enormous, light-weight sans-serif word at a time, left aligned around the middle of the frame;
- no card, no border, no kicker — negative space does the work;
- a very small compliance/disclaimer line at the bottom;
- the subject stays visible but subordinate to the type.

Implemented as **`minimal_kinetic`** in `src/components/ShortFormEffects.tsx`:
- cycles one word of the authored headline every 0.62 s with a spring entrance;
- 118 px light Montserrat on a soft left-to-right dark scrim;
- subline becomes the small bottom line;
- reserved for non-opening beats by the visual director.

## Reel 2 — @vibha.in.progress (reel `De7JFJdo4KX`)

Observable direction:
- the whole clip is presented inside a chat/editor console (CHAT / CODE tabs, command bubble, status line, reply bar), which turns the video into a tool demo;
- floating translucent glass widgets: a large number card, a rendering progress bar, a mini bar chart, a labelled chip;
- the creator's face remains the anchor at centre while UI elements orbit it;
- "SPED UP" and `/effects …` create curiosity and imply a repeatable system;
- one source clip is shown through several completely different looks, which is the real retention device.

Implemented as:
- **`glass_widgets`** — four glass cards using the scene's own `statValue`, `barValues`, `kicker` and an animated progress bar; no invented metrics beyond provided data;
- **`studio_console`** — top console bar, command chip, status line, bottom reply bar and inset headline;
- combined with the existing `SceneChoreography` two-shot cuts and beat snapping, this gives a single clip multiple distinct looks without reusing anyone else's footage.

## Guardrails

- A stat widget uses `scene.statValue` or the first number already present in the authored headline. It never fabricates a market figure.
- `minimal_kinetic` is type-led and therefore excluded from the opening shot.
- The visual director assigns these treatments only to suitable scene types (`data_viz`, `three_d_bars`, `candlestick_chart`, `three_d_globe`, `kinetic_type`), so a normal film does not become a wall of UI.
- All three treatments respect the existing caption band and safe margins so the OCR gate still works.
