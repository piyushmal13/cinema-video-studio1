# IFX Trades on Windows

With the updated Worker, use **/reel tradebook promo** or **/cloud** followed by a public brief to run on GitHub Actions with the PC off. Workflow metadata can be public. Keep confidential material out of cloud prompts. /status shows the latest cloud stage and Windows contact. History uses cached digests and style identifiers. Eviction or concurrent runs can allow repeats.

Plain text and /film queue on Windows for up to seven days. For sensitive work use the desktop editor with research=off.

## Install or upgrade

1. Close the old renderer console and desktop editor first. Keep the existing installation and device key. Extract the whole archive to a new folder.
2. On 64-bit Windows 11, run **windows\\Install.cmd** as your normal user. Allow Python 3.12, the virtual environment and verified model downloads. A current graphics driver supporting OpenGL 3.3 is needed. Allow at least 8 GB free plus space for masters. The first general script may download another 2.5 GB for Qwen3 4B. The console prints the graphics adapter.
3. If this PC has already been paired, the installer now detects the encrypted device key automatically, preserves it and starts the worker. It does not ask for a pairing code or bot token. Only a genuinely new PC, a deleted device key or an explicit **/unpairwindows** requires **/pairwindows** once.
4. The worker starts quietly after sign-in. Open IFX Film Studio to check status. To restart it use **IFX Film Studio → Start**. The PC must be signed in, awake and online for Windows jobs. **/status** shows UTC contact time and the first ten jobs. Idle polling is every 110 seconds. Contact time refreshes about every five minutes when idle. During a long render it can look stale. Allow another minute for queue replication. If it never updates, check the Studio status, pairing and firewall.
5. Send a message. The bot acknowledges the queue, then sends an MP4 document after Windows finishes. Verify the job number in the caption against **Telegram renders**. A successful webhook health check alone cannot verify a PC or file.
6. For a private job, open the desktop editor, paste your prompt, optionally select your approved product stills in filename order, and click **Render on this PC**. This route keeps delivery local. Use research=off with a plain brief to avoid external topic lookups. Complete model downloads first.
7. To disconnect, send **/unpairwindows**, close the renderer and run **windows\\Disconnect.cmd**. Local films remain.

## Direction

Use **/film tradebook promo** for a short Tradebook Pro product demonstration. Optional voice=male, voice=female and voice=duet change the read. The two authored edits alternate after successful exports. The moving paths illustrate a hypothetical excursion and share the same baseline and stop. They are original diagrams, not account records or screenshots of the app.

For custom product briefs include product, launch, promo, app demo or marketing. The local director rotates three approaches based on completed history. A workflow version cuts rapidly from friction to a longer demonstration. A device version anchors one product while each headline changes. A comparison version opens with a question and resolves it on a shared example. Supply approved product media for actual screen demonstrations. Review features, figures and claims before publication. The reference movies are not part of the runtime.

Send plain text or **/film** for Windows. Use English, Hindi or Hinglish instructions. Current speech and on-screen text are English. Use 18–60 seconds. The exact spoken duration can run slightly over to preserve complete words.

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

The Windows desktop and Telegram render commands share a single render slot. On 12 logical processors Studio budgets eight threads for encoding and planning. IFX_CPU_THREADS can reduce this further. The local planner defaults to a 7,168-token context. Local previews try AMD AMF after a short encode probe. Set IFX_PREVIEW_ENCODER=libx264 to use the software encoder. Masters keep the quality-first x264 settings.

New custom films vary how they demonstrate the idea independently of the opening and pacing. The last 20 completed edits supply local fingerprints for the opening and spoken body. Changing just a hook, caption or closing line cannot pass off the same body as a new story. Older records lack body fingerprints. Semantic paraphrases still need human review. Authored lessons and explicit plan replays remain repeatable.

For best results give the director the concrete observation, the cause and the outcome. The local planner requests different shots for the setup, evidence and answer. It checks for repeated screens and unsupported figures before review. For compact, detailed English briefs it also checks whether the narration keeps the main vocabulary of the example. This heuristic can reject a valid paraphrase or miss a factual mistake. Review direction.json and captions.srt before publication. Mark invented examples as hypothetical in the brief.

## December Windows update

Run windows/Install.cmd after extracting the entire folder. Close older renderer windows first. Keep the existing LocalAppData folder. The Next Click button fills the editor with a worked example that needs no planning model. The standalone windows/Seven-Wins.cmd renders the earlier Seven Wins example at 30 fps. In Telegram send the following as a fresh job for the 60 fps master.

    seven wins voice=female cut=friction research=off

The local renderer saves final.mp4, captions.srt, direction.json and audit.json in its output folder. Captions follow measured speech intervals at sentence level. Check every upload for accuracy, pronunciation and rights. The renderer never posts to social media.

### If planning fails

Use windows/Check.cmd. Windows probes the native library in a subprocess and also isolates each inference pass. If native initialization or inference fails, the planner tries the local Ollama service on 127.0.0.1 port 11434. Start Ollama and run windows/Connect-Qwen.cmd once, including after upgrading from the older :local tag. Ollama 0.24 interprets that suffix as a routing instruction. The command registers ifx-studio-qwen:q4_k_m from verified weights and checks a real model response before enabling on-demand startup. Allow several GB of free disk space and enough RAM to run a 4B quantized model. If missing, weights download from Hugging Face. Wait for the local inference check to pass before resubmitting a custom job. No private pairing file is needed for troubleshooting.

### Real footage and narration

In the desktop editor choose Photos + video and select approved JPG, PNG, WebP, MP4, MOV or WebM files in filename order for a custom brief. Each file occupies one pre-logo shot. Clips use the first 15 seconds at most and their original audio is muted. The last frame holds if a clip ends early. Fixed lessons use their own graphics. Use research=off and omit links for private briefs.

For a human read, record the exact lines in direction.json as 01.wav, 02.wav and so on. Use mono 16-bit PCM at 24, 44.1 or 48 kHz. Place all takes inside the installed narration folder in a subfolder named for narration_id. Reuse the same script. To retain an exact custom script, copy its direction.json to a fresh output folder as plan.json and run the following from the installed Studio directory, with any approved media reselected as needed.

    set IFX_LOCAL_ONLY=1
    set IFX_REQUIRE_RECORDING=1
    venv\Scripts\python.exe -m ifx.render --master --planned --output out\recorded

Only use your own previously generated plans. Incomplete recordings stop the render. Without a matching narration directory the default is synthetic Kokoro narration. Remove the recording requirement to restore that default.

### Feedback and rollback

Log actual reach, watch time, length, shares and saves in insights.csv using the cut from direction.json. The existing selector starts using a style after two qualifying observations with at least 200 reach each. It also avoids recently completed cuts. This is a local heuristic. Social account analytics are not fetched automatically.

For rollback stop the worker, reinstall the previously extracted release, and keep device.dat and your output folders. The prior code ignores the new optional modules. Run the targeted Python tests from the repository root using the renderer requirements installed in an isolated environment.

    python -m unittest discover -s tests -p "test_*upgrade.py"
    python -m unittest discover -s tests -p "test_ifx.py"
    python -m unittest discover -s tests -p "test_windows_direction.py"
    python -m unittest discover -s tests -p "test_studio_finish.py"

## The Next Click

Close the old renderer console once before an update. If already on the quiet worker, use Stop after job and wait for Stopped before updating. Extract the whole package, run windows/Install.cmd and keep your LocalAppData folder. The sign-in shortcut uses pythonw. Start and Stop after job are in IFX Film Studio. Stop persists across sign-in until you press Start. The worker polls outbound, opens no incoming port, and cannot run arbitrary commands. Reinstalling retains pairing. Windows must be signed in, awake and online.

Use windows/Next-Click.cmd for a 30 fps private render. For a live test send the following in the paired Telegram chat.

    /film next click

Check /status for a new Windows contact and the corresponding job number. Verify the delivered file opens, has audio, and matches the job number. A paired device or a healthy bridge alone does not verify delivery. The job log stays in %LOCALAPPDATA%\IFX Studio\out\windows\JOB_ID\studio.log. Do not share the device key, token or pairing code.

The example rotates four written cuts after successful exports, with different openings, shot ordering and conclusions. It bypasses the local language model. Motion graphics are the default. With footage=stock, real video is downloaded from the fixed Pexels list in ifx/stock.py and checked against file hashes. Allow roughly 80 MB for clips and more for Studio models. No brief goes to this footage service. See FOOTAGE.md for credits. Studio uses synthetic narration unless matching recordings exist.

With footage=stock on English trading scripts the director selects footage by line and avoids recent compositions. Supplied footage and page media take precedence. Omit the flag to skip curated stock. Automatic clips can fall back to graphics if downloads fail. Other subjects and preset lessons retain their own paths. Review every visual match, all financial claims and the narration before publishing. Use actual measurements in insights.csv to influence future direction. No accounts are scraped.

Run python -m unittest discover -s tests from the repository root with Node installed. The Worker integration test uses mock Telegram transport, in-memory KV and a supplied video if IFX_TEST_MASTER is set. No production request is made by that test.

For a local summary run windows/Check-Connection.cmd. It lists the CPU budget, worker status and all local Windows job results without printing briefs or credentials. It does not poll the queue. Check Telegram separately to confirm the actual receipt.

The manual Telegram Doctor workflow defaults to read-only checks. With the private owner's permission, enabling the Windows test requests a status message and submits one synthetic Next Click event. Use only once, then wait for the existing worker. The test job number is 9 followed by the GitHub run ID. Compare it with the Windows output folder, the document caption and playback. The diagnostic exercises the deployed inbox, Windows and outbound Telegram delivery. It bypasses the phone-to-Telegram ingress step. A separate ordinary message from the private owner is required to verify that step.
