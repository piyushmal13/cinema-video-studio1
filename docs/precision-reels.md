# Precision product reels

Use a software promo brief in the existing Telegram flow. For example

    Create a 25 second vertical app launch for Orbit. Reel style: mobile.
    Workflow: Watchlist -> Open chart -> Set alert
    CTA: Explore Orbit

Choose mobile, signal, loop or classic before the workflow line. Mobile device terms, price charts and backtesting can also select a look. This uses the existing 4–6 scene product route with at least two supplied labels. Explicit reference stills and Blender shots retain precedence. Illustrations use synthetic paths marked DEMO. Supply approved screen assets when showcasing real UI. Check captions, copy length and brand claims before publishing.

## Render with your own CPU and RAM

Use a local checkout of this branch with Node 22, Python 3.11+, FFmpeg and NumPy. From the repository root run

    npm ci
    python -m pip install numpy
    python scripts/local_master.py --proof --workers 2
    python scripts/proof_score.py out/Reel-master.mp4 out/Orbit.mp4

Use --wide for landscape and Wide-master.mp4 as the score input. Use --browser with a local Chrome executable if needed. The proof is a fixed ten-second timing study. The score command is only for this proof and writes an intermediate WAV beside it.

For actual productions, first prepare public/video_data.json and all referenced assets using the existing studio workflow. Then run

    python scripts/local_master.py --workers 2

The master uses PNG intermediate frames, slow H.264 CRF 15 and the production audio. The worker count controls concurrent frames. Start with one worker on memory-constrained machines. Check RAM and disk before increasing. Keep the computer awake. This command does not register a runner, fetch Telegram jobs or upload media. Cloud jobs cannot borrow RAM from an unconnected computer.

## Reference study

    python scripts/frame_scan.py input.mp4 frames.csv

Run on short constant-rate clips with audio and video starting together. Frame zero is the first decoded picture. The scanner compares every consecutive pair at 160×90 grayscale, and measures mono 24 kHz audio per frame. Differences can indicate flashes or motion as well as cuts. RMS is not integrated loudness. The scanner holds the decoded proxies in memory.

All three supplied masters were 1276×718 at 30 fps. Ranges below are visual observations at roughly one-second intervals. Exact events come from the frame scan. The editing rationale is inferred. Source project files, plugins and original easing curves were unavailable.

|Film|Observed rhythm|Frame evidence|Direction|
|---|---|---|---|
|AI models, 1207 frames|0–7s menu to tagged candles, 7–11s model names, 11–19s 3D grid to single value, 19–37s examples, closing mark|556–558 show rapid luminance changes. Frame 557 at 18.567s has mean absolute difference 85.29/255 and RMS −12.85 dBFS.|Move from context to a single focal point. Avoid competing permanent overlays.|
|Mobile, 902 frames|0–6s macro logo, 6–19s device on right and benefit on left, 19–27s reversed layout, 27–30s store CTA|Frame 165 at 5.50s has difference 130.19 and RMS −2.61 dBFS.|Land the reveal on a sound accent. Stack copy above device in portrait.|
|Quant, 1645 frames|0–9s desktop and identity, 9–21s user input, 21–36s parallel tests, 36–51s results, final lockup|Frame 651 at 21.70s has difference 124.41 and RMS −8.34 dBFS. Frame 1530 at 51s reaches mean luma 242.2.|Convey elapsed time through parallel traces. Keep the ending still enough to read.|

The new stage uses normalized shot timing. Text enters in staggered words, a reflection crosses the device, the scan advances, and a scale pulse peaks at 44% for action/detail or 18% for other phases. Only enabled audio cues play. The closing shot removes the device. These are authored choices, not recovered source keyframes. Review the final mix after voice synthesis and the actual Telegram encode.
