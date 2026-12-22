# IFX Trades on Windows

The deployed bot accepts private messages from its configured owner. Windows handles research, writing, voice synthesis, animation, encoding and checks. Telegram carries messages and files. Cloudflare verifies the webhook, holds pending briefs for up to seven days and relays the MP4. There is no automatic GitHub render or WhatsApp intake in this mode. The GitHub production and benchmark workflows remain separate manual tools.

## Install or upgrade

1. Close the old renderer console and desktop editor first. Keep the existing installation and device key. Extract the whole archive to a new folder.
2. On 64-bit Windows 11, run **windows\\Install.cmd** as your normal user. Allow Python 3.12, the virtual environment and verified model downloads. A current graphics driver supporting OpenGL 3.3 is needed. Allow at least 8 GB free plus space for masters. The first general script may download another 2.5 GB for Qwen3 4B. The console prints the graphics adapter.
3. If prompted to reuse pairing, press Enter. For a new connection choose Y, send **/pairwindows** in the bot’s private chat, then paste the full one-time code into the installer within ten minutes. Input stays hidden. Never send that code or the bot token to anyone. Replacing a pairing abandons pending jobs for the old device. Resubmit those briefs.
4. Leave the console running after sign-in. To restart it use **IFX Film Studio → Start Telegram worker**. The PC must be signed in, awake and online for Telegram. **/status** shows UTC contact time and the first ten jobs. Idle polling is every 110 seconds. Contact time refreshes about every five minutes when idle. During a long render it can look stale. Allow another minute for queue replication. If it never updates, check the console, pairing and firewall.
5. Send a message. The bot acknowledges the queue, then sends an MP4 document after Windows finishes. Verify the job number in the caption against **Telegram renders**. A successful webhook health check alone cannot verify a PC or file.
6. For a private job, open the desktop editor, paste your prompt, optionally select your approved product stills in filename order, and click **Render on this PC**. This route keeps delivery local. Use research=off with a plain brief to avoid external topic lookups. Complete model downloads first.
7. To disconnect, send **/unpairwindows**, close the renderer and run **windows\\Disconnect.cmd**. Local films remain.

## Direction

Send plain text, **/film** or **/reel**. Use English, Hindi or Hinglish instructions. Current speech and on-screen text are English. Use 18–60 seconds. The exact spoken duration can run slightly over to preserve complete words.

If the PC is offline, send **/cloud** followed by the brief. This is an explicit shared GitHub Actions fallback and sends the result to Telegram when complete. It uses the cloud renderer's limits and does not create the same local Windows master. Ordinary messages never fall back automatically, so a cloud render is never started unexpectedly.

- Explain why the same percentage gain cannot undo a loss. Show a hypothetical example. 28 seconds voice=duet tone=energy cut=friction
- Show the decision before a market opens. How does spread change the cost? Use a hypothetical quote. 24 seconds cut=clock voice=female
- https://www.ifxtrades.com/ Show one visible product action, then how to verify it. 26 seconds voice=male cut=handoff
- Explain a mechanical camera shutter to a beginner. 23 seconds cut=macro tone=warm research=off

Without an override, new general scripts rotate between **friction**, **macro**, **clock**, **handoff** and **montage**. A local model proposes three hooks, drafts and critiques. The script validator rejects exact recent opening repeats, production labels and malformed shots. Specific gold, recovery math and F1 lessons retain their authored copy and geometry. The desktop Tradebook comparison also has its own fixed direction. Use a more specific new brief for a fresh demonstration.

Public pages must work without login or JavaScript. Only the first HTTPS URL is inspected. Metadata and copy are used as evidence. Matching images and short video excerpts are selected by descriptive text. Tell the bot **require media** to fail instead of using generated graphics if no match loads. For an ordinary brief the approved short ASCII title may be sent to Wikipedia for assets. Use **search=off** to disable that step or **research=off** to disable both that step and the public feeds. An explicit page is still fetched. Review relevance, permission, licensing and credits before posting. No social login, paywall bypass, or automatic Instagram posting is included.

## Performance and measurement

The PC checks the public IFX news wire and Google Trends India at the start of a general job. It logs matching entries under 36 hours old in direction.json, with fetch times or error types. Keyword overlap influences the choice of angle. Headlines never supply a price or a trade recommendation. Feed availability varies. These signals cannot measure Instagram reach.

For your own account, put a UTF-8 file named insights.csv in %LOCALAPPDATA%\\IFX Studio. Use one row per reel, the same measurement window for each, and the header below. The installer includes a blank template. No account credentials are required.

    cut,reach,avg_watch_s,length_s,shares,saves

The local heuristic weights average watch fraction at 60% and shares plus saves per reached account at 40% (saturating at 10%). It uses two or more observations per cut with at least 200 reach each. This is a weak prior for new experiments, never a guarantee. See the [five-reference study](REFERENCE-EDITS.md).

## Output and diagnosis

Under %LOCALAPPDATA%\\IFX Studio\\out look in windows\\JOB or desktop\\TIMESTAMP. **final.mp4** is a 1080 × 1920, 60 fps H.264 CRF 14 master with 2× geometry supersampling, AAC 320 kb/s at 48 kHz and a −14 LUFS normalization target. Source footage is processed at up to 30 distinct frames per second. A separate audited share.mp4 is made if needed to stay under 48.5 MB. Keep the master for publication.

**direction.json** contains selected copy, timings, research, voices and media URLs. Keep it private. **audit.json** records frame and audio checks. **studio.log** helps diagnose a failed render. A failed production is removed from the pending queue. Fix the source, disk, driver or script issue and resend. Upload failures retry from an approved master while the job remains available. Single-device polling and eventually consistent storage can delay status or deliver duplicates if a receipt is lost. Closing the console pauses polling. No remote shell or bot token is installed on the PC.

The PC is configured with a 12 GB working budget, eight CPU threads and an 8,192-token local planning context on a 16 GB machine. This is a ceiling for concurrent planning and render work, not a request to consume every free byte. Leaving headroom prevents Windows, the graphics driver and FFmpeg from competing with the model.
