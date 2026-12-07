"""Read-only inventory of every free/self-hosted production path.

It never downloads weights, never starts a server and never sends a prompt.
Run it before a production to see which no-cost providers can actually
contribute and which fallbacks will be used.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from typing import Any


PROVIDERS = (
    ("pollinations-text", "keyless", "none", "Storyboard text, POST /openai then GET"),
    ("pollinations-image", "keyless", "none", "Flux stills for scenes without licensed media"),
    ("pollinations-video", "keyless", "none", "Short generated motion clips"),
    ("huggingface-ltx", "free Space / queue", "HF_TOKEN optional", "LTX-Video ZeroGPU Space via Gradio client"),
    ("gemini", "free tier", "GEMINI_API_KEY / GEMINI_API_KEYS", "Primary storyboard director"),
    ("github-models", "free with Actions token", "GITHUB_TOKEN", "OpenAI-compatible fallback"),
    ("groq", "free tier", "GROQ_API_KEY", "OpenAI-compatible fallback"),
    ("openrouter", "free models", "OPENROUTER_API_KEY", "OpenAI-compatible fallback"),
    ("mistral", "free tier", "MISTRAL_API_KEY", "OpenAI-compatible fallback"),
    ("cerebras", "free tier", "CEREBRAS_API_KEY", "OpenAI-compatible fallback"),
    ("pexels", "free API key", "PEXELS_API_KEY", "Real stock video"),
    ("pixabay", "free API key", "PIXABAY_API_KEY", "Real stock video"),
    ("ollama", "self-hosted", "OLLAMA_BASE_URL / OLLAMA_MODEL", "Local LLM director"),
    ("comfyui", "self-hosted", "COMFYUI_BASE_URL + workflow", "Local image/video generation"),
    ("kokoro", "local TTS", "KOKORO_TTS_ENABLED", "Neural voice without a cloud TTS bill"),
    ("whisperx", "local alignment", "WHISPERX_ENABLED", "Word-level caption alignment"),
)


def _configured(spec: str, tier: str = "") -> tuple[bool, str]:
    if tier.startswith("keyless"):
        return True, "no key required (best-effort, rate limits apply)"
    if "optional" in spec:
        return True, "works anonymously; token raises limits"
    names = [part.strip() for part in spec.split("/") if part.strip()]
    found = [name for name in names if os.environ.get(name, "").strip()]
    if found:
        return True, "configured: " + ", ".join(found)
    return False, "not configured"


def _hardware() -> dict[str, Any]:
    info: dict[str, Any] = {
        "ffmpeg": bool(shutil.which("ffmpeg") or _imageio_ffmpeg()),
        "nvidia_smi": bool(shutil.which("nvidia-smi")),
        "gpu": "unknown",
    }
    if info["nvidia_smi"]:
        import subprocess
        try:
            output = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                capture_output=True, text=True, timeout=5, check=False,
            ).stdout.strip()
            info["gpu"] = output.splitlines()[0] if output else "unknown"
        except (OSError, subprocess.SubprocessError, IndexError):
            pass
    return info


def _imageio_ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, OSError):
        return ""


def report() -> dict[str, Any]:
    providers = []
    for name, tier, spec, purpose in PROVIDERS:
        ready, detail = _configured(spec, tier)
        providers.append({
            "name": name,
            "tier": tier,
            "ready": ready,
            "detail": detail,
            "purpose": purpose,
        })
    return {
        "providers": providers,
        "hardware": _hardware(),
        "notes": [
            "Hosted 'free' tiers are quotas/trials; they can watermark or throttle output.",
            "Truly unlimited generation requires self-hosted open models (Wan 2.2, Mochi 1, LTX-Video) on your own GPU.",
            "Keyless Pollinations endpoints are best-effort and can be rate-limited.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()
    data = report()
    if args.json:
        print(json.dumps(data, indent=2))
        return
    print("FREE / SELF-HOSTED PRODUCTION STACK")
    print("=" * 72)
    for item in data["providers"]:
        mark = "READY" if item["ready"] else "OFF  "
        print(f"{mark}  {item['name']:<20} {item['tier']:<22} {item['purpose']}")
        print(f"       {item['detail']}")
    print("=" * 72)
    print("Hardware: " + json.dumps(data["hardware"]))
    for note in data["notes"]:
        print("- " + note)


if __name__ == "__main__":
    main()
