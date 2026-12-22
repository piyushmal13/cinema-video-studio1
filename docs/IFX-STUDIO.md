# IFX Trades • message to film

Send an ordinary text brief in the authorised private Telegram chat. Look for **IFX Studio • 60 fps** and use /status for progress. Example messages

    how to trade in gold Day 1
    /reel Explain how a wider spread changes the cost of entering a position. 25 seconds.

Gold Day 1 has a dedicated English lesson with an illustrative long position before fees, two voices and nine scenes. A different episode or additional direction goes to the custom planner. /video, /product and /series also use Studio for supported vertical briefs. Attachments, story mode, landscape, long briefs, news, daily and requests for unsupported durations use the earlier specialist pipeline. Studio accepts up to 1794 characters including prior context. Use plain text for follow-ups.

Explicit commands

    /ifx Tradebook Pro gold hook=interrupt
    /ifx Tradebook Pro silver hook=challenge
    /film 30 second reel. Explain why a losing streak changes drawdown. Compare a hypothetical 10% loss with the gain needed to recover. Use a calm question and a worked example. End at IFX Trades.

The first two commands share one authored, English, eleven-shot story. The three available openings are interrupt, challenge and question. Tradebook capabilities and the free five-ticket sandbox come from the [IFX Trades site](https://www.ifxtrades.com/journal). Check current offers before publishing. Gold and silver refer to lighting. The buy tickets, dashboard and price paths are illustrations. They are neither live performance nor captured account screens. Both numbers are measured from entry, without including spread or slippage.

For a different subject use /film. Brief it in English, Hindi or Hinglish. The director writes English copy, asks for three hooks, selects visuals and requests a critique and corrections. The planning limit is 20 minutes. It ends early when approved. Allow 18–60 seconds and 4–16 shots. The requested duration is a target. Excess speech is rejected rather than cut mid-sentence. The AI review is not independent financial verification. Review facts before posting. For /film the runner needs a free text provider or the downloadable local model. GitHub Models is tried with the workflow token, with the configured free providers as fallbacks. Only the explicit /ifx Tradebook preset with optional lighting and hook selects the comparison. Other /ifx text is planned as /film. Explicit /film and /ifx jobs have a separate queue without /status. Cancel these from GitHub Actions. The delivery step verifies a Telegram video file ID, message ID and configured recipient. It retries explicit short rate limits only.

## Production and privacy

The signed Telegram webhook and private owner chat enqueue **ifx_film** through the existing Cloudflare Worker. GitHub Actions renders and delivers only to the repository's TELEGRAM_CHAT_ID. Manual workflow dispatch renders without messaging. No Instagram posting. The GitHub repository is public. Do not include private data in briefs. Briefs go to GitHub and planning providers. Only send text. No subscription is required by this code, but API allowances, terms, hardware, quotas and any service fees still apply.

The cloud job renders 1080×1920 H.264 at 60 fps with a 1.5× geometry buffer, a measured voice timeline, an original generated score, ducking and AAC stereo. It checks every frame for dimension, duration, blank pictures, per-shot change, audio level and sync length. These are technical checks. A second Windows render uses a 2× geometry buffer. It consumes the same constrained plan. It does not pool memory with the cloud or replace cloud delivery. The PC uses OpenGL 3.3 and CPU inference. No open ports, system service or general-purpose runner.

## Windows 11 x64

1. Extract the entire package. Run windows/Install.cmd. It installs or finds Python 3.12, a private environment, verified model and graphic assets, and tests OpenGL. Use a current graphics driver and allow about 3 GB for setup and initial renders.
2. Choose y for optional login rendering. When prompted, send /pairwindows privately to your bot. Paste the full origin and code into the installer only. The code expires after ten minutes. The device credential is protected by Windows DPAPI. Pairing replaces the previous device. Allow a minute for KV changes to propagate.
3. Leave the console running or log in again. The shortcut runs at user login. Send /ifx Tradebook Pro gold hook=interrupt. The existing Telegram account receives the cloud render and, if available, a second PC document. Queued local plans expire after twelve hours. Polling runs every 110 seconds. A sleepy or offline PC does not delay the cloud.
4. Look in %LOCALAPPDATA%\IFX Studio\out\windows for local files. Archive or remove old masters periodically. Close the console to pause. To revoke, send /unpairwindows and run windows/Disconnect.cmd. That removes the login shortcut and local key, not your films.

## WhatsApp intake

Optional, off by default. Requires an owner-managed Meta WhatsApp Business Cloud API app and number. Configure Worker secrets WA_VERIFY_TOKEN (your chosen verification string), WA_APP_SECRET (Meta app secret), WA_OWNER (authorised sender digits including country code) and WA_PHONE_ID (business phone number ID). In Meta use your Worker origin followed by /whatsapp for the callback. Use the same verification token and subscribe to messages. The Worker checks the signature, phone ID, sender and message ID. Send /ifx followed by a Tradebook brief, or send plain text for /film. Videos and notices go to the configured Telegram chat. There is no outbound WhatsApp messaging or public media link.

## Reproduce on Linux

Install Python 3.12, EGL/Mesa and FFmpeg, then run from the repository root

    python -m pip install -r ifx/requirements.txt
    python -m ifx.render --master --brief "Tradebook Pro hook=interrupt"

Model, voices, font and brand graphic are cached after the first verified download. Offline /ifx rendering then works. Inspect out/ifx/direction.json, mix.wav, cover.jpg, audit.json and final.mp4. The sources are [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [ModernGL](https://github.com/moderngl/moderngl), [OpenCV](https://github.com/opencv/opencv), [Inter](https://github.com/rsms/inter), IFX Trades and FFmpeg. No reference footage, sampled reference voice, or model weights are committed.

### Desktop prompt workflow

The current Windows installer creates a desktop shortcut named **IFX Film Studio**. Pairing and sign-in launch are optional. Select New finance story, paste your own brief or a ChatGPT draft, then select Render on this PC. The local director downloads a checksum-verified Qwen3 4B model on the first custom story, about 2.5 GB extra. Allow 8 GB of free disk and preferably 16 GB of RAM. Open output folder for final.mp4. Desktop jobs keep their output on your own machine. Tradebook Pro comparison uses the pre-authored route. Do not run two heavy renders simultaneously on a small machine.

The cloud workflow can also use the CPU director when remote providers return no usable content. It uses [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) and [Qwen3-4B GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF). Model review and generated scripts can be wrong. Use the actual source for publication checks. The Windows worker and desktop app only need a shared local model cache, never GitHub credentials.

### Two-way quote example

    Gold trading Day 2. Explain the bid ask spread in 25 seconds with a hypothetical gold price. No live quotes.

Basic 22–34 second gold spread requests can use an authored example. It subtracts integer cents before showing the gap. Additional requirements such as specific prices or a different topic go through the planner. The desktop allows up to two hours to start a review on slow CPUs. Cloud planning retains the twenty-minute step limit. Custom scripts still require review.

## Windows and Telegram quick start

1. Extract the whole archive, run windows/Install.cmd and select Y. In the private Telegram chat send /pairwindows and paste the response only into the installer.
2. The renderer starts at login. The desktop shortcut can restart it via Start Telegram worker. Keep its console open. Telegram renders opens the folder of locally mastered films.
3. For a mechanical English illustration send "F1 pit stop in 32 seconds" as plain text. For a trading example send "how to trade in gold Day 1". These authored lessons have different geometry. Detailed creative changes go to the planner. The paired PC renders the same approved shot plan with a larger geometry buffer. Its local document is additional to the cloud video.
4. For a custom desktop brief choose Product images and select your approved website photos, named 01.jpg, 02.png, etc. Up to 15 pictures are sorted by filename, one per shot, excluding the outro. This option is local and only applies to a new AI-planned film. The fixed lessons and Telegram queue do not read those files.
5. Exact scripts with SCRIPT: in ordinary messages and attached footage follow the separate media pipeline. This pipeline does not use the desktop master. Do not send private data. Use only assets you have permission to publish.

### Website briefs and narration

Send a public HTTPS article or product page in an ordinary private message, optionally with one sentence about your audience. For example

    https://science.nasa.gov/mars/facts/ Explain Mars and its moons. voice=duet tone=energy

Use voice=female, voice=male or voice=duet. Tone options are tone=warm, tone=natural and tone=energy. These change the pace and speaker assignment of synthetic English narration. Leave duration out for tighter cuts. Preserve voice tags in the message. Use "require media" to stop if no source asset can be rendered.

Only share non-sensitive public URLs without private tokens. Page text is passed to the planner as evidence. The studio ranks public image and direct video candidates by page metadata and shot keywords, without executing scripts or signing in. A cloud brief without a link can search Wikipedia using the generated title. No match means procedural graphics. Sources, permissions and accuracy need human review before publication. Only use material you can republish. A paired Windows device may fetch selected assets again. Reinstall the updated package on that device before using website shots. Full scripts, attachments and specialist modes still use the separate production workflow.
