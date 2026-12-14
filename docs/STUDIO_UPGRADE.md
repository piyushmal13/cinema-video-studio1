# Studio operation

A Telegram request passes through request routing, script preservation, story direction, assets, sound, rendering, measured review and delivery. The production coordinator records the actual specialist invocations in `out/agent_manifest.json`. Failed frame or render checks now send bounded findings into the next master-director prompt.

## Telegram

Product, Series and Story buttons set the mode for the next message for one hour. An explicit command chooses its own mode. Story briefs keep narrative intent even when they mention a customer or product. A marked SCRIPT block preserves narration and line breaks through routing.

The Worker registers /story during deployment. The existing deploy workflow runs after the Worker changes reach main. Live operation depends on the configured Telegram webhook, Cloudflare secrets and job store.

## Sound and motion

The bundled score uses original instrumental notes with rhythmic accents. Interface clicks and short tonal transitions accompany visible actions. Voice cleanup is conservative, narration controls music ducking, and short voiceovers keep the score through the ending. The final mix uses measured loudness and peak protection.

Workflow cameras arrive within half a second and settle for reading. The panel shows the active action and reveals the example note after cursor contact. Footage uses one camera transform instead of a second repeated beat zoom.

Current trending tracks can be selected through the licensed music source or added through the publishing platform's audio catalogue. The supplied instrumental score is original. No popularity metric is inferred from the selected music.

## Blender

Set `CINEMA_BLENDER_PROJECT` to a local authored .blend file to render three_d_product shots with Blender. Optional `CINEMA_BLENDER_SCENE` selects a scene. `CINEMA_BLENDER_TIMEOUT` is bounded to 1–3600 seconds. The route requires Blender and FFprobe on the render machine and an authored camera. It verifies H.264 output dimensions and duration before admitting the asset. Reference images take priority. Without a configured project the standard media pipeline handles the shot.

This route renders supplied models and animation. A production with bespoke 3D art still needs the project assets and suitable compute.

## Upstream review

Local shallow source checkouts used during this upgrade:

| Project | Revision | Purpose |
| --- | --- | --- |
| langchain-ai/langgraph | 3b44c564de6a858f6996d90ee6ad1ea1097d25cd | State, dependency and bounded recovery patterns |
| remotion-dev/skills | 5aa7ec5dea3e3f8dcb97345393b05a4f43648e1a | Frame-driven rendering and motion guidance |

The existing production coordinator remains the runtime. The upstream source checkouts are research copies outside the studio repository. Cloning a framework supplies source code. Model calls still depend on the selected provider, local hardware and provider quotas.

## Verification

The pipeline writes media admission, render, OCR, per-frame, sound and final-frame reports before publishing. These checks measure technical defects. The operator can assess creative quality using the proof render, source assets and the requested brief. Audience reach can be measured after publishing using authorized account analytics.
