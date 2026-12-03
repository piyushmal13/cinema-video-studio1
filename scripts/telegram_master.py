"""Create a Telegram-safe delivery copy of a rendered master.

Telegram bots cannot accept very large videos. Instead of immediately falling
back to an expiring download link, this module makes a smaller H.264/AAC copy
that keeps the full duration and aspect ratio. The original master remains the
archival/artifact copy; only the compressed copy is sent to Telegram.

The encoder is a normal FFmpeg install (already required by the pipeline), so
this works on GitHub Actions without a GPU or extra model downloads.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

DEFAULT_LIMIT_BYTES = 40 * 1024 * 1024
_MIN_VIDEO_BITRATE_K = 700


def _ffmpeg() -> str | None:
    path = shutil.which("ffmpeg")
    if path:
        return path
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def _ffprobe() -> str | None:
    return shutil.which("ffprobe")


def probe_video(path: str | Path) -> dict[str, Any]:
    probe = _ffprobe()
    if not probe:
        return {}
    try:
        result = subprocess.run(
            [
                probe, "-v", "error", "-show_entries",
                "format=duration:stream=codec_type,width,height",
                "-of", "json", str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        payload = json.loads(result.stdout)
        streams = payload.get("streams", [])
        video = next(
            (stream for stream in streams if stream.get("codec_type") == "video"),
            {},
        )
        return {
            "duration": float(payload.get("format", {}).get("duration", 0.0) or 0.0),
            "width": int(video.get("width", 0) or 0),
            "height": int(video.get("height", 0) or 0),
        }
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return {}


def prepare_telegram_master(
    source: str | Path,
    output: str | Path | None = None,
    *,
    limit_bytes: int = DEFAULT_LIMIT_BYTES,
    max_attempts: int = 4,
) -> dict[str, Any]:
    """Return a report and write a smaller MP4 to ``output`` when needed.

    ``path`` in the report is always the file that should be delivered. If no
    compression was needed or possible, it points at the original source.
    """
    original = Path(source)
    report: dict[str, Any] = {
        "applied": False,
        "path": str(original),
        "original_bytes": original.stat().st_size if original.is_file() else 0,
        "limit_bytes": limit_bytes,
        "attempts": [],
    }
    if not original.is_file() or report["original_bytes"] <= limit_bytes:
        return report
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        report["reason"] = "ffmpeg unavailable"
        return report

    info = probe_video(original)
    duration = float(info.get("duration", 0.0) or 0.0)
    if duration <= 0:
        report["reason"] = "could not determine duration"
        return report
    target = Path(output) if output else original.with_name(
        f"{original.stem}_telegram.mp4"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    audio_bitrate_k = 96
    factor = 0.92
    for attempt in range(max_attempts):
        total_kbps = (limit_bytes * 8 / duration) / 1000.0
        video_kbps = max(_MIN_VIDEO_BITRATE_K, int((total_kbps - audio_bitrate_k) * factor))
        command = [
            ffmpeg, "-y", "-i", str(original),
            "-map", "0:v:0", "-map", "0:a:0?",
            "-c:v", "libx264", "-preset", "veryfast",
            "-b:v", f"{video_kbps}k",
            "-maxrate", f"{int(video_kbps * 1.15)}k",
            "-bufsize", f"{video_kbps * 2}k",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", f"{audio_bitrate_k}k",
            "-movflags", "+faststart",
            str(target),
        ]
        # A final fallback reduces resolution before bitrate becomes unwatchable.
        if attempt >= max_attempts - 2 and info.get("width", 0) > 720:
            height = 1280 if info.get("height", 0) >= info.get("width", 0) else 720
            command[command.index("-pix_fmt"):command.index("-pix_fmt")] = [
                "-vf", f"scale=720:{height}:flags=lanczos"
            ]
        try:
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=float(os.environ.get("CINEMA_TELEGRAM_ENCODE_TIMEOUT", "900")),
            )
        except (OSError, subprocess.SubprocessError) as error:
            report["reason"] = str(error)
            break
        size = target.stat().st_size if target.is_file() else 0
        report["attempts"].append(
            {"video_kbps": video_kbps, "bytes": size, "returncode": result.returncode}
        )
        if result.returncode == 0 and 0 < size <= limit_bytes:
            report.update(
                applied=True,
                path=str(target),
                output_bytes=size,
                duration=round(duration, 2),
            )
            return report
        factor *= 0.82
    target.unlink(missing_ok=True)
    report["reason"] = "could not produce a video under the delivery limit"
    return report
