#!/usr/bin/env python3
"""Extract measurable senior-editor DNA from a local reference video.

This module deliberately avoids heavyweight ML dependencies. It uses FFmpeg,
ffprobe and (when installed) Tesseract to quantify pacing, grade, typography and
audio energy. The reference footage itself is never reused as source media.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import statistics
import subprocess
import tempfile
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
MAX_CONTEXT_CHARS = 1200


def _run(command: list[str], timeout: int = 120) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=True)
    except (OSError, subprocess.SubprocessError):
        return None


def _load_json(path: str | Path | None) -> dict[str, Any]:
    if not path:
        return {}
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _manifest_video(manifest_path: str | Path | None) -> str:
    manifest = _load_json(manifest_path)
    if str(manifest.get("kind", "")).casefold() != "video":
        return ""
    path = str(manifest.get("path") or "").strip()
    return path if Path(path).is_file() else ""


def _cut_timestamps(video_path: str | Path, duration: float) -> list[float]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or duration <= 0:
        return []
    # showinfo is an info-level filter, so loglevel must not be "error".
    result = _run([
        ffmpeg, "-hide_banner", "-i", str(video_path),
        "-vf", "select='gt(scene,0.28)',showinfo", "-an", "-f", "null", "-",
    ], timeout=180)
    if not result:
        return []
    cuts = [round(float(value), 3) for value in re.findall(
        r"pts_time:([0-9]+(?:\.[0-9]+)?)", result.stderr or ""
    )]
    # FFmpeg's scene detector often emits a false cut on the first decoded
    # frame. Treat sub-half-second detections as encoder warm-up noise.
    return [value for value in cuts if 0.5 <= value < duration]


def _cadence(style_report: dict[str, Any], video_path: str | Path, duration: float) -> dict[str, Any]:
    cuts = [float(value) for value in (style_report.get("scene_cuts_sec") or []) if isinstance(value, (int, float))]
    if not cuts:
        cuts = _cut_timestamps(video_path, duration)
    cuts = sorted(set(round(value, 3) for value in cuts if 0.5 <= value < duration))
    boundaries = [0.0, *cuts, duration]
    intervals = [round(b - a, 3) for a, b in zip(boundaries, boundaries[1:]) if b > a]
    average = round(statistics.fmean(intervals), 3) if intervals else None
    deviation = statistics.pstdev(intervals) if len(intervals) > 1 else 0.0
    regularity = round(max(0.0, 1.0 - deviation / max(average or 1.0, 1e-6)), 3)
    return {
        "cuts_sec": cuts,
        "shot_count": len(intervals),
        "intervals_sec": intervals,
        "average_shot_sec": average,
        "median_shot_sec": round(statistics.median(intervals), 3) if intervals else None,
        "regularity": regularity,
        "transition_bias": "hard_cut" if regularity >= 0.75 else "varied",
    }


def _sample_frames(video_path: str | Path, times: list[float], width: int = 270) -> list[tuple[bytes, int, int]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not times:
        return []
    frames: list[tuple[bytes, int, int]] = []
    for timestamp in times:
        result = subprocess.run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", f"{timestamp:.3f}",
            "-i", str(video_path), "-frames:v", "1", "-vf", f"scale={width}:-2",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
        ], capture_output=True, timeout=60)
        if result.returncode != 0:
            continue
        height = len(result.stdout) // (width * 3)
        if height > 0 and len(result.stdout) == width * height * 3:
            frames.append((result.stdout, width, height))
    return frames


def _quantize(rgb: tuple[int, int, int], step: int = 32) -> tuple[int, int, int]:
    return tuple(min(255, (value // step) * step + step // 2) for value in rgb)


def _frame_color(frame: tuple[bytes, int, int]) -> dict[str, Any]:
    data, width, height = frame
    step = 4
    count = 0
    totals = [0, 0, 0]
    luma = 0.0
    saturation = 0.0
    palette: dict[tuple[int, int, int], int] = {}
    for y in range(0, height, step):
        row = y * width * 3
        for x in range(0, width, step):
            index = row + x * 3
            red, green, blue = data[index], data[index + 1], data[index + 2]
            totals[0] += red
            totals[1] += green
            totals[2] += blue
            luma += 0.299 * red + 0.587 * green + 0.114 * blue
            saturation += max(red, green, blue) - min(red, green, blue)
            bucket = _quantize((red, green, blue))
            palette[bucket] = palette.get(bucket, 0) + 1
            count += 1
    if not count:
        return {}
    top = sorted(palette.items(), key=lambda item: item[1], reverse=True)[:6]
    return {
        "avg_rgb": [round(value / count, 1) for value in totals],
        "avg_luma": round(luma / count, 1),
        "avg_saturation": round(saturation / count, 1),
        "palette": [{"rgb": list(color), "share": round(share / count, 3)} for color, share in top],
    }


def _audio_energy(video_path: str | Path) -> dict[str, Any]:
    """Measure loudness envelope with FFmpeg astats; no extra dependencies."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"available": False}
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as handle:
        target = Path(handle.name)
    try:
        result = _run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video_path),
            "-af", "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=" + str(target),
            "-f", "null", "-",
        ], timeout=180)
        if not result or not target.is_file():
            return {"available": False}
        text = target.read_text(encoding="utf-8", errors="replace")
        values = [float(value) for value in re.findall(
            r"lavfi\.astats\.Overall\.RMS_level=(-?[0-9.]+)", text
        )]
        if not values:
            return {"available": False}
        active = [value for value in values if value > -60]
        ordered = sorted(values)
        return {
            "available": True,
            "samples": len(values),
            "mean_rms_db": round(statistics.fmean(active or values), 2),
            "median_rms_db": round(statistics.median(active or values), 2),
            "p10_rms_db": round(ordered[int(len(ordered) * 0.1)], 2),
            "p90_rms_db": round(ordered[int(len(ordered) * 0.9)], 2),
            "peak_rms_db": round(max(values), 2),
            "working_range_db": round(ordered[int(len(ordered) * 0.9)] - ordered[int(len(ordered) * 0.1)], 2),
            "silence_share": round(1.0 - len(active) / len(values), 3),
        }
    except (OSError, ValueError, IndexError, statistics.StatisticsError):
        return {"available": False}
    finally:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass


def _motion_energy(video_path: str | Path) -> dict[str, Any]:
    """Measure adjacent-frame change at 2 fps using FFmpeg tblend."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"available": False}
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as handle:
        target = Path(handle.name)
    try:
        result = _run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video_path),
            "-vf", "fps=2,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=" + str(target),
            "-an", "-f", "null", "-",
        ], timeout=180)
        if not result or not target.is_file():
            return {"available": False}
        values = [float(value) for value in re.findall(
            r"lavfi\.signalstats\.YAVG=([0-9.]+)",
            target.read_text(encoding="utf-8", errors="replace"),
        )]
        if not values:
            return {"available": False}
        return {
            "available": True,
            "samples": len(values),
            "mean_frame_delta": round(statistics.fmean(values), 2),
            "median_frame_delta": round(statistics.median(values), 2),
            "p90_frame_delta": round(sorted(values)[int(len(values) * 0.9)], 2),
            "high_motion_events": sum(1 for value in values if value > 5),
        }
    except (OSError, ValueError, IndexError, statistics.StatisticsError):
        return {"available": False}
    finally:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass


def _signal_stats(video_path: str | Path) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"available": False}
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as handle:
        target = Path(handle.name)
    try:
        result = _run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video_path),
            "-vf", "fps=1,signalstats,metadata=print:file=" + str(target),
            "-an", "-f", "null", "-",
        ], timeout=180)
        if not result or not target.is_file():
            return {"available": False}
        text = target.read_text(encoding="utf-8", errors="replace")
        values: dict[str, list[float]] = {}
        for key in ("YAVG", "SATAVG", "YLOW", "YHIGH"):
            values[key] = [float(match) for match in re.findall(
                rf"lavfi\.signalstats\.{key}=([0-9.]+)", text
            )]
        return {
            "available": bool(values.get("YAVG")),
            **{key: round(statistics.fmean(items), 2) for key, items in values.items() if items},
            "samples": len(values.get("YAVG", [])),
        }
    except (OSError, ValueError, statistics.StatisticsError):
        return {"available": False}
    finally:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass


def _parse_tesseract_tsv(text: str) -> list[dict[str, Any]]:
    """Parse level-5 Tesseract TSV rows into normalized 540x960 word boxes."""
    words: list[dict[str, Any]] = []
    for line in text.splitlines()[1:]:
        row = line.split("\t")
        if len(row) < 12 or row[0].strip() != "5":
            continue
        word = row[11].strip()
        if not re.search(r"[A-Za-z0-9]", word):
            continue
        try:
            if float(row[10]) < 60:
                continue
            left, top, width, height = (int(row[6]), int(row[7]), int(row[8]), int(row[9]))
        except (ValueError, IndexError):
            continue
        words.append({
            "text": word,
            "x": round(left / 540, 3),
            "y": round(top / 960, 3),
            "w": round(width / 540, 3),
            "h": round(height / 960, 3),
        })
    return words


def _ocr_frames(video_path: str | Path, times: list[float]) -> dict[str, Any]:
    tesseract = shutil.which("tesseract")
    ffmpeg = shutil.which("ffmpeg")
    if not tesseract or not ffmpeg or not times:
        return {"available": False, "reason": "tesseract or ffmpeg is unavailable"}
    words: list[dict[str, Any]] = []
    samples = 0
    with tempfile.TemporaryDirectory(prefix="cinema-style-ocr-") as directory:
        for index, timestamp in enumerate(times):
            image = Path(directory) / f"frame-{index:02d}.png"
            extracted = _run([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", f"{timestamp:.3f}",
                "-i", str(video_path), "-frames:v", "1",
                "-vf", "scale=540:960:force_original_aspect_ratio=decrease,pad=540:960:(ow-iw)/2:(oh-ih)/2",
                "-y", str(image),
            ], timeout=60)
            if not extracted or not image.is_file():
                continue
            samples += 1
            result = _run([tesseract, str(image), "stdout", "tsv"], timeout=30)
            if not result:
                continue
            words.extend(_parse_tesseract_tsv(result.stdout))
    if not samples or not words:
        return {"available": False, "reason": "OCR found no confident word boxes", "samples": samples}
    upper = sum(1 for word in words if word["y"] < 0.4)
    lower = sum(1 for word in words if word["y"] > 0.6)
    heights = sorted(word["h"] for word in words)
    return {
        "available": True,
        "samples": samples,
        "word_count": len(words),
        "dominant_zone": (
            "upper_and_lower_thirds"
            if upper / max(len(words), 1) >= 0.25 and lower / max(len(words), 1) >= 0.25
            else "lower_third" if lower > upper
            else "upper_third" if upper
            else "center"
        ),
        "upper_third_share": round(upper / len(words), 3),
        "lower_third_share": round(lower / len(words), 3),
        "median_word_height_1080": round(heights[len(heights) // 2] * 1080, 1),
        "headline_height_1080": round(heights[min(len(heights) - 1, int(len(heights) * 0.9))] * 1080, 1),
        "min_x": round(min(word["x"] for word in words), 3),
        "max_x": round(max(word["x"] + word["w"] for word in words), 3),
        "sample_text": [word["text"] for word in words[:24]],
    }


def _shot_text_states(
    video_path: str | Path,
    boundaries: list[float],
) -> dict[str, Any]:
    """Measure the on-screen text of every reference shot, not just one average.

    This is the frame-by-frame learn pass: for each detected shot it records how
    many confident word boxes exist, how large the largest word is, and whether
    the layout looks like a quiet one-word beat, a widget grid, or a console UI.
    The source pixels are never stored in the project — only these measurements.
    """
    tesseract = shutil.which("tesseract")
    ffmpeg = shutil.which("ffmpeg")
    if not tesseract or not ffmpeg or len(boundaries) < 2:
        return {"available": False, "reason": "tesseract/ffmpeg unavailable or no shot boundaries"}
    shots: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="cinema-shot-text-") as directory:
        for index, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
            duration = float(end) - float(start)
            if duration < 0.4:
                continue
            timestamp = round(float(start) + duration / 2, 3)
            image = Path(directory) / f"shot-{index:02d}.png"
            extracted = _run([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", f"{timestamp:.3f}",
                "-i", str(video_path), "-frames:v", "1",
                "-vf", "scale=540:960:force_original_aspect_ratio=decrease,pad=540:960:(ow-iw)/2:(oh-ih)/2",
                "-y", str(image),
            ], timeout=60)
            if not extracted or not image.is_file():
                continue
            ocr = _run([tesseract, str(image), "stdout", "tsv"], timeout=30)
            if not ocr:
                continue
            words = _parse_tesseract_tsv(ocr.stdout)
            if not words:
                shots.append({
                    "index": index,
                    "start_sec": round(float(start), 3),
                    "end_sec": round(float(end), 3),
                    "word_count": 0,
                    "one_word_beat": False,
                    "widget_grid": False,
                    "console_frame": False,
                })
                continue
            heights = sorted(word["h"] for word in words)
            largest = heights[-1]
            upper = sum(1 for word in words if word["y"] < 0.36)
            lower = sum(1 for word in words if word["y"] > 0.62)
            middle = len(words) - upper - lower
            shots.append({
                "index": index,
                "start_sec": round(float(start), 3),
                "end_sec": round(float(end), 3),
                "word_count": len(words),
                "largest_word_height_1080": round(largest * 1080, 1),
                "upper_share": round(upper / len(words), 3),
                "middle_share": round(max(0, middle) / len(words), 3),
                "lower_share": round(lower / len(words), 3),
                "one_word_beat": len(words) <= 2 and largest >= 0.07,
                "widget_grid": len(words) >= 4 and upper >= 1 and lower >= 1,
                "console_frame": len(words) >= 5 and upper >= 2 and lower >= 1 and middle <= 2,
                "sample_text": [word["text"] for word in words[:8]],
            })
    if not shots:
        return {"available": False, "reason": "No reference shot could be OCR sampled"}
    def share(key: str) -> float:
        return round(sum(1 for shot in shots if shot.get(key)) / len(shots), 3)
    return {
        "available": True,
        "shots": shots,
        "shot_count": len(shots),
        "one_word_per_shot_share": share("one_word_beat"),
        "widget_grid_share": share("widget_grid"),
        "console_frame_share": share("console_frame"),
        "silent_beat_share": round(
            sum(1 for shot in shots if shot.get("word_count") == 0) / len(shots), 3
        ),
    }


def _ocr_from_json(path: str | Path) -> dict[str, Any]:
    """Import word boxes from an external OCR pass (for example tesseract.js)."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return {"available": False, "reason": "OCR JSON could not be read"}
    entries = payload if isinstance(payload, list) else []
    words: list[dict[str, Any]] = []
    samples = 0
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        samples += 1
        for word in entry.get("words") or []:
            if not isinstance(word, dict):
                continue
            text = str(word.get("text") or "").strip()
            box = word.get("bbox") or []
            if not text or not re.search(r"[A-Za-z0-9]", text) or len(box) < 4:
                continue
            try:
                left, top, right, bottom = (float(box[0]), float(box[1]), float(box[2]), float(box[3]))
            except (TypeError, ValueError):
                continue
            words.append({
                "text": text,
                "x": round(left / 540, 3),
                "y": round(top / 960, 3),
                "w": round((right - left) / 540, 3),
                "h": round((bottom - top) / 960, 3),
            })
    if not words:
        return {"available": False, "reason": "External OCR JSON had no confident word boxes", "samples": samples}
    upper = sum(1 for word in words if word["y"] < 0.4)
    lower = sum(1 for word in words if word["y"] > 0.6)
    heights = sorted(word["h"] for word in words)
    return {
        "available": True,
        "samples": samples,
        "word_count": len(words),
        "dominant_zone": (
            "upper_and_lower_thirds"
            if upper / max(len(words), 1) >= 0.25 and lower / max(len(words), 1) >= 0.25
            else "lower_third" if lower > upper
            else "upper_third" if upper
            else "center"
        ),
        "upper_third_share": round(upper / len(words), 3),
        "lower_third_share": round(lower / len(words), 3),
        "median_word_height_1080": round(heights[len(heights) // 2] * 1080, 1),
        "headline_height_1080": round(heights[min(len(heights) - 1, int(len(heights) * 0.9))] * 1080, 1),
        "min_x": round(min(word["x"] for word in words), 3),
        "max_x": round(max(word["x"] + word["w"] for word in words), 3),
        "sample_text": [word["text"] for word in words[:24]],
        "source": "external-ocr-json",
    }


def _rules(profile: dict[str, Any]) -> list[str]:
    rules: list[str] = []
    cadence = profile.get("cadence") or {}
    grade = profile.get("grade") or {}
    typography = profile.get("typography") or {}
    if cadence.get("average_shot_sec"):
        regularity = cadence.get("regularity", 0)
        rhythm = "near-equal beats" if regularity >= 0.75 else "varied beats"
        rules.append(
            f"Match the reference rhythm: {cadence['average_shot_sec']:.2f}s average shots with {rhythm}."
        )
    if cadence.get("transition_bias") == "hard_cut":
        rules.append("Prefer clean hard cuts; reserve fades for the opening and closing frames.")
    luma = grade.get("signal", {}).get("YAVG") or grade.get("frame_mean_luma")
    saturation = grade.get("signal", {}).get("SATAVG") or grade.get("frame_mean_saturation")
    if isinstance(luma, (int, float)) and luma < 70:
        rules.append(f"Use a dark low-key grade (reference mean luma {luma}/255).")
    if isinstance(saturation, (int, float)) and saturation < 12:
        rules.append(f"Keep the palette restrained and near-neutral (reference saturation {saturation}).")
    if typography.get("available"):
        zone = typography.get("dominant_zone", "upper_third").replace("_", " ")
        rules.append(
            f"Hold type in the {zone}; keep one short message per shot and leave safe side margins."
        )
    audio = profile.get("audio") or {}
    if audio.get("available"):
        rules.append(
            f"Keep the audio bed restrained: reference median RMS {audio['median_rms_db']:.1f} dB "
            f"with {audio['working_range_db']:.1f} dB of working range."
        )
    shots = profile.get("shot_analysis") or {}
    if shots.get("available"):
        if shots.get("one_word_per_shot_share", 0) >= 0.3:
            rules.append(
                "Use quiet one-word beats for several shots (minimal_kinetic); "
                "let one large light-weight word carry the frame."
            )
        if shots.get("widget_grid_share", 0) >= 0.3:
            rules.append(
                "Stage data shots with floating glass widgets: one number, one progress "
                "indicator and one small chart per shot (glass_widgets)."
            )
        if shots.get("console_frame_share", 0) >= 0.25:
            rules.append(
                "For technology shots, frame the clip inside a restrained console UI "
                "with a command chip and status line (studio_console)."
            )
        if shots.get("silent_beat_share", 0) >= 0.25:
            rules.append("Allow pure visual beats with no on-screen words between message shots.")
    motion = profile.get("motion") or {}
    if motion.get("available") and motion.get("median_frame_delta", 99) < 3:
        rules.append(
            "Let the edit carry the energy; the reference uses low inter-frame motion "
            f"(median delta {motion['median_frame_delta']:.2f})."
        )
    if not rules:
        rules.append("Use the reference as pacing and grade direction only; do not reuse its footage or audio.")
    return rules


def build_profile(
    style_report_path: str | Path | None = None,
    manifest_path: str | Path | None = None,
    video_path: str | Path | None = None,
    ocr_json_path: str | Path | None = None,
) -> dict[str, Any]:
    style_report = _load_json(style_report_path)
    source = str(video_path or "").strip() or _manifest_video(manifest_path)
    profile: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "analysis_mode": "senior_editor_dna",
        "source_video": source or None,
        "available": bool(source and Path(source).is_file()),
        "limitations": [
            "Reference footage is analyzed for direction only and is never reused as rendered source media.",
            "Typography signals are estimates from local OCR, not exact font identification.",
        ],
        "cadence": {},
        "grade": {},
        "typography": {},
        "shot_analysis": {},
        "audio": {},
        "motion": {},
        "editor_rules": [],
    }
    if not profile["available"]:
        profile["limitations"].append("No local reference video was available; profile is empty.")
        return profile
    source_path = Path(source)
    video = style_report.get("video") if isinstance(style_report.get("video"), dict) else {}
    duration = float(video.get("duration_sec") or 0)
    if duration <= 0:
        probe = _run([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(source_path),
        ], timeout=30)
        try:
            duration = float((probe.stdout if probe else "").strip() or 0)
        except ValueError:
            duration = 0.0
    profile["cadence"] = _cadence(style_report, source_path, duration)
    cuts = profile["cadence"].get("cuts_sec") or []
    boundaries = [0.0, *cuts, duration] if duration > 0 else []
    times = [
        round((a + b) / 2, 3) for a, b in zip(boundaries, boundaries[1:])
    ][:12] or [duration * (index + 0.5) / 6 for index in range(6)] if duration > 0 else []
    frames = _sample_frames(source_path, times)
    colors = [_frame_color(frame) for frame in frames]
    colors = [item for item in colors if item]
    signal = _signal_stats(source_path)
    frame_luma = [item["avg_luma"] for item in colors if "avg_luma" in item]
    frame_saturation = [item["avg_saturation"] for item in colors if "avg_saturation" in item]
    palette: dict[tuple[int, int, int], int] = {}
    for item in colors:
        for entry in item.get("palette", []):
            rgb = tuple(int(value) for value in entry["rgb"])
            palette[rgb] = palette.get(rgb, 0) + int(round(entry["share"] * 1000))
    top_palette = [
        {"rgb": list(color), "weight": weight}
        for color, weight in sorted(palette.items(), key=lambda item: item[1], reverse=True)[:6]
    ]
    profile["grade"] = {
        "signal": signal,
        "frame_mean_luma": round(statistics.fmean(frame_luma), 2) if frame_luma else None,
        "frame_mean_saturation": round(statistics.fmean(frame_saturation), 2) if frame_saturation else None,
        "palette": top_palette,
        "look": _grade_name(signal, frame_luma, frame_saturation),
    }
    profile["typography"] = (
        _ocr_from_json(ocr_json_path) if ocr_json_path else _ocr_frames(source_path, times)
    )
    profile["shot_analysis"] = _shot_text_states(source_path, boundaries)
    profile["audio"] = _audio_energy(source_path)
    profile["motion"] = _motion_energy(source_path)
    profile["editor_rules"] = _rules(profile)
    profile["prompt_context"] = prompt_context(profile)
    return profile


def _grade_name(signal: dict[str, Any], luma: list[float], saturation: list[float]) -> str:
    values = [signal.get("YAVG"), signal.get("SATAVG")]
    mean_luma = values[0] if isinstance(values[0], (int, float)) else (statistics.fmean(luma) if luma else 128)
    mean_sat = values[1] if isinstance(values[1], (int, float)) else (statistics.fmean(saturation) if saturation else 128)
    if mean_luma < 55 and mean_sat < 12:
        return "near-black neutral with near-white type"
    if mean_luma < 80:
        return "low-key cinematic"
    if mean_sat > 45:
        return "saturated high-energy"
    return "balanced cinematic"


def prompt_context(profile: dict[str, Any], existing: str = "") -> str:
    if not profile.get("available"):
        return existing.strip()
    cadence = profile.get("cadence") or {}
    grade = profile.get("grade") or {}
    typography = profile.get("typography") or {}
    pieces = ["REFERENCE EDIT DNA (direction only, never copy footage or audio):"]
    if cadence.get("average_shot_sec"):
        pieces.append(
            f"{cadence.get('shot_count', 0)} shots, {cadence['average_shot_sec']:.2f}s average, "
            f"regularity {cadence.get('regularity', 0):.2f}."
        )
    if grade.get("look"):
        pieces.append(f"Grade: {grade['look']}.")
    if typography.get("available"):
        pieces.append(
            f"Type: {str(typography.get('dominant_zone', 'upper third')).replace('_', ' ')}, "
            f"one short message per shot, headline cap height about "
            f"{typography.get('headline_height_1080') or typography.get('median_word_height_1080', 0):.0f}px at 1080p."
        )
    audio = profile.get("audio") or {}
    motion = profile.get("motion") or {}
    if audio.get("available"):
        pieces.append(f"Audio: median {audio['median_rms_db']:.1f} dB RMS, {audio['working_range_db']:.1f} dB working range.")
    if motion.get("available"):
        pieces.append(f"Motion: median frame delta {motion['median_frame_delta']:.2f}; cuts carry the pace.")
    pieces.extend(profile.get("editor_rules") or [])
    text = " ".join(pieces)
    combined = "\n".join(part for part in (existing.strip(), text) if part)
    return combined[:MAX_CONTEXT_CHARS]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", help="Reference manifest from fetch_telegram_reference.py")
    parser.add_argument("--style", help="Existing reference_style.json for measured cuts")
    parser.add_argument("--video", help="Local reference video path")
    parser.add_argument("--ocr-json", help="Precomputed word boxes from an external OCR pass")
    parser.add_argument("--output", default="out/reference_style_profile.json")
    parser.add_argument("--context", help="Print prompt context from an existing profile instead of analyzing")
    parser.add_argument("--existing", default="", help="Existing PROMPT_CONTEXT to prepend in --context mode")
    args = parser.parse_args()

    if args.context:
        print(prompt_context(_load_json(args.context), args.existing))
        return 0

    profile = build_profile(args.style, args.manifest, args.video, args.ocr_json)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(profile, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
