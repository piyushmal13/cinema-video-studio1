"""Optional adapters for the wider open-source video/audio stack.

These adapters never install model weights or change the default render path.
They run only when an operator supplies a command template and enables the
matching flag; otherwise the built-in FFmpeg/procedural path remains intact.

Supported upstream projects:

* RIFE / Practical-RIFE frame interpolation via ``CINEMA_RIFE_CMD``
* Real-ESRGAN still upscaling via ``CINEMA_ESRGAN_CMD``
* AudioCraft MusicGen/AudioGen via ``CINEMA_AUDIOCRAFT_CMD``

A template may use ``{input}``, ``{output}``, ``{fps}``, ``{prompt}`` and
``{duration}``. Example: ``CINEMA_RIFE_CMD="my_rife_wrapper {input} {output} {fps}"``.
Templates are split with shlex; no shell is invoked.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

_TRUE = {"1", "true", "yes", "on"}


def _enabled(env_name: str) -> bool:
    return os.environ.get(env_name, "").strip().casefold() in _TRUE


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


def _run_template(
    template: str,
    replacements: dict[str, str],
    *,
    timeout: float = 600.0,
) -> bool:
    if not template.strip():
        return False
    try:
        command = shlex.split(template.format(**replacements))
    except (KeyError, ValueError) as error:
        print(f"Optional command template is invalid: {error}")
        return False
    if not command:
        return False
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Optional tool failed: {error}")
        return False
    if result.returncode != 0:
        print(f"Optional tool exited {result.returncode}: {result.stderr[-400:]}")
        return False
    return True


def video_fps(video_path: str | Path) -> float:
    probe = _ffprobe()
    if not probe:
        return 0.0
    try:
        result = subprocess.run(
            [
                probe, "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=r_frame_rate",
                "-of", "default=noprint_wrappers=1:nokey=1", str(video_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=20,
        )
        raw = result.stdout.strip().splitlines()[0]
        numerator, denominator = raw.split("/", 1)
        return float(numerator) / max(1.0, float(denominator))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return 0.0


def _remux_audio(silent_video: Path, original: Path, destination: Path) -> bool:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        return False
    try:
        subprocess.run(
            [
                ffmpeg, "-y", "-i", str(silent_video), "-i", str(original),
                "-map", "0:v:0", "-map", "1:a:0?", "-c", "copy", "-shortest",
                str(destination),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return destination.is_file() and destination.stat().st_size > 10_000


def interpolate_video(
    video_path: str | Path,
    target_fps: int = 60,
    *,
    work_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Upgrade the render frame rate using RIFE or an FFmpeg interpolation fallback."""
    source = Path(video_path)
    report: dict[str, Any] = {"applied": False, "target_fps": target_fps}
    if not source.is_file() or not _enabled("CINEMA_POST_INTERPOLATE"):
        return report
    current = video_fps(source)
    if current and current >= target_fps - 2:
        report["reason"] = f"already {current:.1f} fps"
        return report
    directory = Path(work_dir) if work_dir else Path(tempfile.mkdtemp(prefix="cinema-fps-"))
    directory.mkdir(parents=True, exist_ok=True)
    silent = directory / "interpolated_silent.mp4"
    final = directory / "interpolated.mp4"
    ffmpeg = _ffmpeg()
    template = os.environ.get("CINEMA_RIFE_CMD", "").strip()
    try:
        if template:
            ok = _run_template(
                template,
                {
                    "input": str(source),
                    "output": str(silent),
                    "fps": str(target_fps),
                },
                timeout=float(os.environ.get("CINEMA_RIFE_TIMEOUT", "900")),
            )
            method = "rife"
        elif ffmpeg:
            ok = subprocess.run(
                [
                    ffmpeg, "-y", "-i", str(source),
                    "-vf", f"minterpolate=fps={target_fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
                    "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", str(silent),
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=float(os.environ.get("CINEMA_RIFE_TIMEOUT", "900")),
            ).returncode == 0
            method = "ffmpeg-minterpolate"
        else:
            report["reason"] = "no interpolation tool available"
            return report
        if not ok or not silent.is_file() or silent.stat().st_size < 10_000:
            report["reason"] = "interpolation produced no usable video"
            return report
        if not _remux_audio(silent, source, final):
            report["reason"] = "audio remux failed; original render retained"
            return report
        os.replace(final, source)
        report.update(
            applied=True,
            method=method,
            previous_fps=round(current, 2),
            output_fps=video_fps(source),
        )
        return report
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        report["reason"] = str(error)
        return report
    finally:
        if work_dir is None:
            shutil.rmtree(directory, ignore_errors=True)


def upscale_still(path: str | Path, scale: int = 2) -> dict[str, Any]:
    """Upscale a still before framing when explicitly enabled."""
    source = Path(path)
    report: dict[str, Any] = {"applied": False, "scale": scale}
    if not source.is_file() or not _enabled("CINEMA_UPSCALE_STILLS"):
        return report
    directory = source.parent
    temporary = directory / f".{source.stem}.upscaled{source.suffix}"
    ffmpeg = _ffmpeg()
    template = os.environ.get("CINEMA_ESRGAN_CMD", "").strip()
    try:
        if template:
            ok = _run_template(
                template,
                {"input": str(source), "output": str(temporary), "scale": str(scale)},
                timeout=float(os.environ.get("CINEMA_ESRGAN_TIMEOUT", "300")),
            )
            method = "real-esrgan"
        elif ffmpeg:
            ok = subprocess.run(
                [
                    ffmpeg, "-y", "-i", str(source),
                    "-vf", f"scale=iw*{scale}:ih*{scale}:flags=lanczos",
                    "-q:v", "2", str(temporary),
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=180,
            ).returncode == 0
            method = "ffmpeg-lanczos"
        else:
            report["reason"] = "no upscaler available"
            return report
        if ok and temporary.is_file() and temporary.stat().st_size > 1000:
            os.replace(temporary, source)
            report.update(applied=True, method=method)
        else:
            report["reason"] = "upscale produced no usable image"
        return report
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        report["reason"] = str(error)
        return report
    finally:
        temporary.unlink(missing_ok=True)


def try_audiocraft_score(prompt: str, output_path: str | Path, duration: float) -> bool:
    """Generate a score with AudioCraft when a command template is configured."""
    template = os.environ.get("CINEMA_AUDIOCRAFT_CMD", "").strip()
    if not template or not _enabled("CINEMA_AUDIOCRAFT"):
        return False
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    ok = _run_template(
        template,
        {
            "prompt": str(prompt)[:400],
            "output": str(output),
            "duration": str(max(1, round(float(duration)))),
        },
        timeout=float(os.environ.get("CINEMA_AUDIOCRAFT_TIMEOUT", "600")),
    )
    if ok and output.is_file() and output.stat().st_size > 10_000:
        print("Generated ambient score with AudioCraft.")
        return True
    output.unlink(missing_ok=True)
    return False
