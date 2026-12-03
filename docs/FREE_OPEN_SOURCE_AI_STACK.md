# Free / open-source AI stack — integration map

This project is a **production orchestrator**, not a vendored copy of fifty upstream codebases. Heavy model weights and GPU-only frameworks stay in explicitly provisioned workers (Colab/Kaggle ComfyUI, a local NVIDIA box) or behind optional command adapters. The Telegram bot, Cloudflare Worker, GitHub Actions and Remotion renderer therefore remain reproducible on CPU runners.

Legend:

- **Live** — already used by the default pipeline.
- **Optional** — used only when the operator enables a flag, installs the package, or supplies a binary/command.
- **External** — supported as an upstream worker or inspiration; not installed into this repository.
- **Equivalent** — this project implements the same function with a lighter built-in path.

## 1. Foundation video models (GPU workers / ComfyUI)

| Repository | Role | Status | How to use |
|---|---|---|---|
| [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | High-fidelity T2V/I2V | External | Run TI2V-5B or A14B on a GPU ComfyUI worker; submit via `scripts/comfyui_client.py` |
| [Wan-Video/Wan2.1](https://github.com/Wan-Video/Wan2.1) | 1.3B low-VRAM T2V | External / Live notebook | `notebooks/Kling_Class_GPU_Worker.ipynb` already uses the 1.3B Diffusers pipeline |
| [Tencent-Hunyuan/HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo) | Cinematic 13B DiT | External | GPU worker only; evaluate weights and prompt adapter separately |
| [Lightricks/LTX-Video](https://github.com/Lightricks/LTX-Video) | Fast 720p/1080p clips | External / Optional | Public Lightricks Gradio Space is already used by `scripts/generate_assets.py`; self-host via ComfyUI |
| [genmoai/mochi](https://github.com/genmoai/mochi) | Fluid motion DiT | External | ComfyUI or Python worker; Apache-2.0 code, check weight terms |
| [zai-org/CogVideo](https://github.com/zai-org/CogVideo) | T2V/I2V with LoRA | External | GPU worker; useful for style LoRAs |
| [rhymes-ai/Allegro](https://github.com/rhymes-ai/Allegro) | Lightweight 720p clips | External | Experimental GPU worker |
| [hpcaitech/Open-Sora](https://github.com/hpcaitech/Open-Sora) | Open Sora reproduction | External | Training/inference research, not a default production path |
| [PKU-YuanGroup/Open-Sora-Plan](https://github.com/PKU-YuanGroup/Open-Sora-Plan) | Native 9:16 generation | External | Good fit for vertical Kling-style shots on a GPU worker |
| [SkyworkAI/SkyReels-V1](https://github.com/SkyworkAI/SkyReels-V1) | Human expressions/framing | External | Portrait-led shots only; review likeness and consent rules |

## 2. End-to-end reel pipelines

| Repository | Role | Status | Notes |
|---|---|---|---|
| [tsensei/OpenReels](https://github.com/tsensei/OpenReels) | Prompt-to-Reel with karaoke captions and critic loop | Inspiration | This project already has Remotion captions, key rotation and an editorial audit; no fork needed |
| [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | Agentic studio, reference-video cloning | External / Inspiration | `scripts/reference_style_profile.py` performs measured pacing/style analysis instead of copying source media |
| [harry0703/MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) | Battle-tested CPU all-in-one | Inspiration | Shared Pexels/Pixabay/Edge TTS/FFmpeg approach is already live here |
| [ATH-MaaS/Pixelle-Video](https://github.com/ATH-MaaS/Pixelle-Video) | One visual per sentence | Equivalent | Per-scene visual queries and shot families already live |
| [RayVentura/ShortGPT](https://github.com/RayVentura/ShortGPT) | JSON editing markup, dubbing | External | Its markup ideas map to `public/video_data.json` scenes |
| [FujiwaraChoki/MoneyPrinterV2](https://github.com/FujiwaraChoki/MoneyPrinterV2) | Modular shorts automation | Inspiration | Publishing adapters are intentionally separate here (Telegram delivery only) |
| [HKUDS/ViMax](https://github.com/HKUDS/ViMax) | Director/screenwriter agents | External | Free multi-model direction is covered by `scripts/free_llm.py` |
| [waooAI/waoowaoo](https://github.com/waooAI/waoowaoo) | Multi-agent short-drama studio | External | Long-form/story production path; evaluate for narrative jobs |
| [gyoridavid/short-video-maker](https://github.com/gyoridavid/short-video-maker) | MCP short-video generator | External | Optional external agent tool; core pipeline does not require MCP |
| [Anil-matcha/AI-Youtube-Shorts-Generator](https://github.com/Anil-matcha/AI-Youtube-Shorts-Generator) | Long-to-short hook extraction | External | Use as a separate clip-mining worker |
| [mutonby/openshorts](https://github.com/mutonby/openshorts) | Auto-reframe and highlight scoring | Optional concept | Face-aware framing is implemented in `scripts/smart_framing.py` |

## 3. Programmable editors

| Repository | Role | Status | Notes |
|---|---|---|---|
| [remotion-dev/remotion](https://github.com/remotion-dev/remotion) | React video renderer | **Live** | `src/MainVideo.tsx`, spring transitions, word captions, Actions MP4 export |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | HTML/CSS/GSAP renderer | External | Alternative renderer; not mixed into the React timeline |
| [nexu-io/openmotion](https://github.com/nexu-io/openmotion) | Local-first motion editor / MCP | External | Optional external editor |
| [hypit-ai/hypit](https://github.com/hypit-ai/hypit) | Declarative video markup | External | Concept reference for scene markup |
| [reactvideoeditor/free-react-video-editor](https://github.com/reactvideoeditor/free-react-video-editor) | Browser multi-track UI | External | Not used for headless production |
| [mifi/lossless-cut](https://github.com/mifi/lossless-cut) | Lossless trim/merge | **Equivalent** | FFmpeg/ffprobe are used directly in this repo for trims, probes and QA |
| [Zulko/moviepy](https://github.com/Zulko/moviepy) | Python compositing | Optional | Add only if a future adapter needs it; Remotion owns the final timeline |
| [OpenShot/openshot-qt](https://github.com/OpenShot/openshot-qt) | Desktop/headless editor | External | Not installed; OTIO handoff is available instead |
| [mltframework/mlt](https://github.com/mltframework/mlt) | XML-driven engine | External | Not installed; same reason as OpenShot |

## 4. Node workflows and character consistency

| Repository | Role | Status | Notes |
|---|---|---|---|
| [comfyanonymous/ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Node backend | **Live adapter** | `scripts/comfyui_client.py` submits user-owned API workflows |
| [Kosinkadink/ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite) | Video load/batch/interpolate/encode nodes | External node pack | Install on the ComfyUI host |
| [kijai/ComfyUI-WanVideoWrapper](https://github.com/kijai/ComfyUI-WanVideoWrapper) | Low-VRAM Wan 2.1/2.2 | External node pack | Preferred node pack for free-Tier GPU workers |
| [cubiq/ComfyUI_IPAdapter_plus](https://github.com/cubiq/ComfyUI_IPAdapter_plus) | Face/style consistency | External node pack | Use for recurring characters; check portrait consent |
| [HBAI-Ltd/Toonflow-app](https://github.com/HBAI-Ltd/Toonflow-app) | Storyboard canvas | External | Separate app, not part of the headless editor |

## 5. Neural voices, lip-sync, avatars

| Repository | Role | Status | Notes |
|---|---|---|---|
| [hexgrad/kokoro](https://github.com/hexgrad/kokoro) | Kokoro-82M TTS | **Optional (Live adapter)** | `scripts/kokoro_tts.py` + `thewh1teagle/kokoro-onnx` wrapper; enable with `KOKORO_TTS_ENABLED=1` |
| [rany2/edge-tts](https://github.com/rany2/edge-tts) | Free neural voices + word timings | **Live** | Primary TTS in `scripts/generate_assets.py` |
| [fishaudio/fish-speech](https://github.com/fishaudio/fish-speech) | Zero-shot cloning | External | Voice-cloning consent must be verified |
| [2noise/ChatTTS](https://github.com/2noise/ChatTTS) | Conversational TTS | External | Experimental GPU/CPU worker |
| [KlingAIResearch/LivePortrait](https://github.com/KlingAIResearch/LivePortrait) | Portrait animation | External | Requires a source portrait and driving motion |
| [bytedance/LatentSync](https://github.com/bytedance/LatentSync) | Lip-sync diffusion | External | GPU worker, avatar shots only |
| [Rudrabha/Wav2Lip](https://github.com/Rudrabha/Wav2Lip) | Fast lip-sync | External | GPU/CPU worker, avatar shots only |
| [duixcom/Duix-Avatar](https://github.com/duixcom/Duix-Avatar) | Talking avatar toolkit | External | Separate digital-human worker |

## 6. Captions, B-roll and post-processing

| Repository | Role | Status | Notes |
|---|---|---|---|
| [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Word-level ASR | **Optional adapter** | `FASTER_WHISPER_ENABLED=1`; used when WhisperX is not enabled |
| [m-bain/whisperX](https://github.com/m-bain/whisperX) | Millisecond forced alignment | **Optional Live adapter** | `scripts/speech_alignment.py`; `WHISPERX_ENABLED=1` |
| [linyqh/NarratoAI](https://github.com/linyqh/NarratoAI) | Video-to-narration | External | Separate analysis worker |
| [krillinai/OpenCreator](https://github.com/krillinai/OpenCreator) | Translation/dubbing/subtitles | External | Separate localization worker |
| [hzwer/ECCV2022-RIFE](https://github.com/hzwer/ECCV2022-RIFE) | 60 FPS interpolation | **Optional adapter** | `CINEMA_RIFE_CMD` command template; FFmpeg `minterpolate` fallback |
| [xinntao/Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) | 4K upscaling | **Optional adapter** | `CINEMA_ESRGAN_CMD` for stills; FFmpeg Lanczos fallback |
| [facebookresearch/audiocraft](https://github.com/facebookresearch/audiocraft) | MusicGen / AudioGen SFX | **Optional adapter** | `CINEMA_AUDIOCRAFT_CMD`; procedural audio remains the default |

## Recommended $0 stack (what actually runs here)

1. **Direction:** free LLM chain (GitHub Models, Groq, OpenRouter, Mistral, Cerebras) with per-key rotation → concrete shot queries.
2. **Visuals:** real CC/public-domain photography and footage first; ComfyUI + WanVideoWrapper on a Colab/Kaggle GPU only when available; RIFE/FFmpeg interpolation and optional ESRGAN upscaling as post steps.
3. **Voice/captions:** Edge TTS or Kokoro-82M, then WhisperX or faster-whisper word timings.
4. **Timeline:** Remotion, hard cuts, spring captions, film-finish atmosphere, OTIO handoff.
5. **Delivery:** render QA (media coverage, motion, cuts, OCR) → Telegram.

## Rules for adding more upstream code

- Never copy model weights, voice packs or scraped keys into this repository.
- GPU-only repositories stay behind explicit opt-in flags and command templates.
- Every adapter must fail closed: if the optional tool is missing, the existing polished fallback runs.
- Keep the Worker, Actions and Remotion tile reproducible; do not install Torch/CUDA stacks into the default test job.
