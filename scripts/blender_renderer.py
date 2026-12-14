"""Render an explicitly configured Blender project as a scene asset.

The fixed worker only adjusts delivery settings. The project's models,
materials, camera, animation and render engine remain authored in Blender.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def render_blender_clip(
    output_path: str | Path,
    duration_sec: float,
    orientation: str = "vertical",
) -> bool:
    """Render CINEMA_BLENDER_PROJECT atomically, returning False on failure."""
    configured = os.environ.get("CINEMA_BLENDER_PROJECT", "").strip()
    if not configured:
        return False
    blender = shutil.which("blender")
    probe = shutil.which("ffprobe")
    project = Path(configured).expanduser().resolve()
    try:
        duration = float(duration_sec)
        timeout = float(os.environ.get("CINEMA_BLENDER_TIMEOUT", "600"))
    except (ValueError, TypeError):
        return False
    if (
        not blender or not probe or not project.is_file()
        or project.suffix.casefold() != ".blend"
        or orientation not in {"vertical", "landscape"}
        or not math.isfinite(duration) or not 0 < duration <= 60
        or not math.isfinite(timeout) or not 1 <= timeout <= 3600
    ):
        return False

    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    width, height = (1080, 1920) if orientation == "vertical" else (1920, 1080)
    frames = max(1, round(duration * 30))
    try:
        with tempfile.TemporaryDirectory(prefix=".blender-", dir=destination.parent) as directory:
            candidate = Path(directory) / "clip.mp4"
            config = {
                "output": str(candidate),
                "scene": os.environ.get("CINEMA_BLENDER_SCENE", "").strip(),
                "width": width,
                "height": height,
                "frames": frames,
            }
            manifest = Path(directory) / "delivery.json"
            manifest.write_text(json.dumps(config), encoding="utf-8")
            result = subprocess.run(
                [
                    blender, "--background", "--disable-autoexec", str(project),
                    "--python-exit-code", "7", "--python", str(Path(__file__).resolve()),
                    "--", str(manifest),
                ],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                timeout=timeout, check=False,
            )
            if result.returncode or not candidate.is_file():
                print("Blender project did not produce a complete scene asset.")
                return False
            metadata = subprocess.run(
                [
                    probe, "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=width,height,duration",
                    "-of", "json", str(candidate),
                ],
                capture_output=True, text=True, timeout=20, check=True,
            )
            stream = json.loads(metadata.stdout)["streams"][0]
            if (
                stream.get("width") != width or stream.get("height") != height
                or abs(float(stream.get("duration", 0)) - frames / 30) > 0.1
            ):
                return False
            os.replace(candidate, destination)
        print(f"Blender scene asset verified: {frames} frames, {width}x{height}.")
        return True
    except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
        print("Blender scene asset unavailable; continuing with the configured media pipeline.")
        return False


def _render_project(manifest_path: str) -> None:
    import bpy

    config = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    scene = bpy.data.scenes.get(config["scene"]) if config["scene"] else bpy.context.scene
    if scene is None or scene.camera is None:
        raise ValueError("The selected Blender scene needs an authored camera.")
    scene.render.resolution_x = config["width"]
    scene.render.resolution_y = config["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1
    scene.frame_end = scene.frame_start + config["frames"] - 1
    scene.frame_step = 1
    scene.render.filepath = config["output"]
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.audio_codec = "NONE"
    scene.render.use_file_extension = True
    bpy.ops.render.render(animation=True, scene=scene.name)


if __name__ == "__main__":
    if "--" not in sys.argv:
        raise SystemExit("This module is called by the studio's Blender asset route.")
    _render_project(sys.argv[sys.argv.index("--") + 1])
