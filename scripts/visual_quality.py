from __future__ import annotations

import hashlib
import json
import re
import shutil
import statistics
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def audit_visual_plan(scenes: list[dict[str, Any]], public_dir: str | Path = "public") -> dict[str, Any]:
    root = Path(public_dir)
    errors: list[str] = []
    warnings: list[str] = []
    critical_warnings: list[str] = []
    queries = [str(scene.get("visualQuery", "")).strip().casefold() for scene in scenes]
    duplicate_queries = sorted({query for query in queries if query and queries.count(query) > 1})
    if duplicate_queries:
        warnings.append(f"Repeated visual queries were found: {len(duplicate_queries)}")
    files: list[str] = []
    media_backed_scenes = 0
    video_backed_scenes = 0
    animated_types = {"character_explain", "cartoon_story", "three_d_product"}
    animated_scenes = sum(1 for scene in scenes if scene.get("type") in animated_types)
    # Designed motion-graphic shots are authored output too. Counting them as
    # missing live-action footage rejected reels that were intentionally
    # illustrated end to end.
    graphic_scenes = sum(
        1
        for scene in scenes
        if scene.get("type") not in animated_types
        and str(scene.get("mediaMode", "")) == "graphic"
    )
    live_action_scenes = len(scenes) - animated_scenes - graphic_scenes
    # Animated and authored-graphic scenes are finished output, not missing
    # footage. A fully illustrated reel therefore has complete coverage.
    authored_scenes = animated_scenes + graphic_scenes
    semantic_graphic_types = {
        "cinema_hero", "cinema_outro", "data_viz", "three_d_bars",
        "candlestick_chart", "process_diagram", "step_list",
        "split_compare", "editorial_montage",
    }

    def is_substantive_graphic(scene: dict[str, Any]) -> bool:
        """Reject a treatment name painted over an otherwise empty gradient."""
        if str(scene.get("mediaMode", "")).casefold() != "graphic":
            return False
        motion = scene.get("productMotion")
        if isinstance(motion, dict) and isinstance(motion.get("items"), list):
            if len([item for item in motion["items"] if isinstance(item, str) and item.strip()]) >= 2:
                return True
        if str(scene.get("type", "")) in semantic_graphic_types:
            return True
        return bool(
            scene.get("statValue")
            or scene.get("leftLabel")
            or scene.get("rightLabel")
            or len(scene.get("bullets") or []) >= 2
            or len(scene.get("barValues") or []) >= 2
            or scene.get("motif")
        )
    for scene in scenes:
        if not isinstance(scene, dict) or scene.get("mediaKind") not in {"image", "video"}:
            continue
        scene_files: list[str] = []
        primary = scene.get("mediaFile")
        if isinstance(primary, str) and primary.strip():
            scene_files.append(primary.strip())
        sequence = scene.get("mediaFiles")
        if isinstance(sequence, list):
            scene_files.extend(item.strip() for item in sequence if isinstance(item, str) and item.strip())
        scene_files = list(dict.fromkeys(scene_files))
        if scene_files:
            media_backed_scenes += 1
            if scene.get("mediaKind") == "video":
                video_backed_scenes += 1
            files.extend(scene_files)
    substantive_graphic_scenes = sum(
        1 for scene in scenes if isinstance(scene, dict) and is_substantive_graphic(scene)
    )
    rescued_graphic_scenes = sum(
        1 for scene in scenes
        if isinstance(scene, dict)
        and str(scene.get("mediaMode", "")).casefold() == "graphic"
        and str(scene.get("graphicIntent", "")).casefold() == "rescue"
    )
    fallback_graphic_scenes = sum(
        1 for scene in scenes
        if isinstance(scene, dict)
        and str(scene.get("mediaMode", "")).casefold() == "graphic"
        and str(scene.get("graphicIntent", "")).casefold() == "fallback"
    )
    substantive_visual_scenes = media_backed_scenes + animated_scenes + substantive_graphic_scenes
    substantive_visual_coverage = substantive_visual_scenes / len(scenes) if scenes else 0.0
    if len(scenes) >= 4 and substantive_visual_coverage < 0.67:
        critical_warnings.append(
            "Substantive visual coverage is below 67% "
            f"({substantive_visual_scenes}/{len(scenes)} scenes); "
            "gradient/title cards are not production-ready visuals."
        )
    # Animated and 3D scenes are authored output, not missing footage, so
    # coverage is measured against the scenes that are meant to use media.
    media_coverage = (
        media_backed_scenes / live_action_scenes if live_action_scenes else 1.0
    )
    video_coverage = video_backed_scenes / live_action_scenes if live_action_scenes else 1.0
    if live_action_scenes and media_coverage < 0.85:
        warnings.append("Fewer than 85% of live-action scenes have unique downloaded/generated media.")
    if live_action_scenes and media_coverage < 0.75:
        critical_warnings.append(
            f"Media coverage is below 75% ({media_backed_scenes}/{live_action_scenes} live-action scenes); "
            "the edit would be dominated by procedural cards."
        )
    if live_action_scenes >= 3 and video_coverage < 0.25:
        critical_warnings.append(
            f"Real video footage coverage is below 25% ({video_backed_scenes}/{live_action_scenes} live-action scenes)."
        )
    opening_scene = scenes[0] if scenes else {}
    opening_media_backed = bool(
        opening_scene.get("mediaKind") in {"image", "video"}
    )
    opening_authored = bool(
        opening_scene.get("type") in animated_types
        or str(opening_scene.get("mediaMode", "")) == "graphic"
    )
    opening_substantive = bool(
        opening_media_backed
        or opening_scene.get("type") in animated_types
        or (isinstance(opening_scene, dict) and is_substantive_graphic(opening_scene))
    )
    if scenes and not opening_media_backed and not opening_authored:
        critical_warnings.append(
            "Opening scene has no real media; the hook must not be a static type card."
        )
    if scenes and not opening_substantive:
        critical_warnings.append(
            "Opening scene has no substantive visual system; a gradient and headline cannot carry the hook."
        )
    treatments = [str(scene.get("visualTreatment", "")).strip() for scene in scenes]
    treatments = [treatment for treatment in treatments if treatment]
    unique_treatments = sorted(set(treatments))
    adjacent_repeats = sum(
        left == right for left, right in zip(treatments, treatments[1:])
    )
    if len(scenes) >= 6 and len(unique_treatments) < min(5, len(scenes) // 2):
        warnings.append(
            f"Visual grammar is too narrow: {len(unique_treatments)} unique treatments "
            f"for {len(scenes)} scenes."
        )
    if adjacent_repeats:
        warnings.append(
            f"Adjacent scenes repeat the same composition {adjacent_repeats} time(s)."
        )

    hashes: dict[str, list[str]] = {}
    for relative in files:
        path = root / Path(*relative.replace("\\", "/").split("/"))
        if not path.is_file():
            warnings.append(f"Scene media is missing: {relative}")
            continue
        try:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            hashes.setdefault(digest, []).append(relative)
        except OSError as error:
            warnings.append(f"Could not inspect scene media {relative}: {error}")
    duplicates = [paths for paths in hashes.values() if len(paths) > 1]
    if duplicates:
        warnings.append(f"Duplicate media files are reused in {sum(len(group) for group in duplicates)} scene placements.")
    return {
        "passed": not errors,
        "scene_count": len(scenes),
        "media_backed_scenes": media_backed_scenes,
        "video_backed_scenes": video_backed_scenes,
        "video_coverage": round(video_coverage, 3),
        "animated_scenes": animated_scenes,
        "graphic_scenes": graphic_scenes,
        "authored_scenes": authored_scenes,
        "substantive_graphic_scenes": substantive_graphic_scenes,
        "rescued_graphic_scenes": rescued_graphic_scenes,
        "fallback_graphic_scenes": fallback_graphic_scenes,
        "substantive_visual_scenes": substantive_visual_scenes,
        "substantive_visual_coverage": round(substantive_visual_coverage, 3),
        "opening_authored": opening_authored,
        "opening_substantive": opening_substantive,
        "media_coverage": round(media_coverage, 3),
        "opening_media_backed": opening_media_backed,
        "visual_treatments": unique_treatments,
        "visual_treatment_count": len(unique_treatments),
        "adjacent_treatment_repeats": adjacent_repeats,
        "warnings": warnings,
        "critical_warnings": critical_warnings,
        "errors": errors,
    }


def measure_motion(video_path: str | Path) -> dict[str, Any]:
    """Sample inter-frame change at 2 fps to catch slide-deck-style renders."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"available": False}
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as handle:
        target = Path(handle.name)
    try:
        result = subprocess.run(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video_path),
                "-vf", "fps=2,tblend=all_mode=difference,signalstats,"
                       "metadata=print:key=lavfi.signalstats.YAVG:file=" + str(target),
                "-an", "-f", "null", "-",
            ],
            check=False, capture_output=True, text=True, timeout=90,
        )
        if result.returncode not in {0, 255} or not target.is_file():
            return {"available": False}
        values = [
            float(value)
            for value in re.findall(
                r"lavfi\.signalstats\.YAVG=([0-9.]+)",
                target.read_text(encoding="utf-8", errors="replace"),
            )
        ]
        if not values:
            return {"available": False}
        ordered = sorted(values)
        return {
            "available": True,
            "samples": len(values),
            "mean_frame_delta": round(statistics.fmean(values), 2),
            "median_frame_delta": round(statistics.median(values), 2),
            "p10_frame_delta": round(ordered[int(len(ordered) * 0.1)], 2),
            "p90_frame_delta": round(ordered[int(len(ordered) * 0.9)], 2),
            "low_motion_share": round(
                sum(1 for value in values if value < 0.18) / len(values), 3
            ),
        }
    except (OSError, ValueError, IndexError, statistics.StatisticsError, subprocess.SubprocessError):
        return {"available": False}
    finally:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass


def detect_cuts(video_path: str | Path, threshold: float = 0.28) -> dict[str, Any]:
    """Detect visible shot changes with FFmpeg's scene score.

    This is intentionally lightweight: no OpenCV, no model download, and no
    extra service. It answers the question "did the edit actually cut, or did
    the renderer hold one composition for ten planned scenes?"
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"available": False}
    try:
        result = subprocess.run(
            [
                ffmpeg, "-hide_banner", "-loglevel", "info", "-i", str(video_path),
                "-vf", f"select='gt(scene,{threshold})',showinfo",
                "-an", "-f", "null", "-",
            ],
            check=False, capture_output=True, text=True, timeout=90,
        )
        if result.returncode not in {0, 255}:
            return {"available": False}
        times: list[float] = []
        for raw in re.findall(r"pts_time:([0-9]+(?:\.[0-9]+)?)", result.stderr or ""):
            value = round(float(raw), 2)
            if not times or value - times[-1] >= 0.25:
                times.append(value)
        return {
            "available": True,
            "threshold": threshold,
            "cuts": len(times),
            "shot_count": len(times) + 1,
            "cut_times": times[:60],
        }
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"available": False}


def inspect_audio_levels(video_path: str | Path) -> dict[str, Any]:
    """Measure integrated sample loudness and long silent gaps with FFmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        # The renderer and frame-QA tests can use imageio's bundled binary on
        # runners where FFmpeg is installed as a Python dependency, not on PATH.
        try:
            import imageio_ffmpeg

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except (ImportError, OSError, RuntimeError):
            return {"available": False, "reason": "ffmpeg unavailable"}
    try:
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", str(video_path),
             "-vn", "-af", "volumedetect,silencedetect=n=-55dB:d=2,ebur128=peak=true:framelog=verbose",
             "-f", "null", "-"],
            check=False, capture_output=True, text=True, timeout=90,
        )
        diagnostic = (result.stderr or "") + (result.stdout or "")
        mean_match = re.search(r"mean_volume:\s*(-inf|[-0-9.]+)\s*dB", diagnostic, re.I)
        peak_match = re.search(r"max_volume:\s*(-inf|[-0-9.]+)\s*dB", diagnostic, re.I)
        if not mean_match or not peak_match:
            return {"available": False, "reason": "FFmpeg did not return volume measurements"}
        mean_value = float("-inf") if mean_match.group(1).casefold() == "-inf" else float(mean_match.group(1))
        peak_value = float("-inf") if peak_match.group(1).casefold() == "-inf" else float(peak_match.group(1))
        lufs_match = re.search(
            r"Integrated loudness:\s*I:\s*(-inf|[-0-9.]+)\s*LUFS",
            diagnostic,
            re.I,
        )
        true_peak_match = re.search(
            r"True peak:\s*Peak:\s*(-inf|[-0-9.]+)\s*dBFS",
            diagnostic,
            re.I,
        )
        integrated_lufs = (
            None if not lufs_match else
            float("-inf") if lufs_match.group(1).casefold() == "-inf" else
            float(lufs_match.group(1))
        )
        true_peak_dbtp = (
            None if not true_peak_match else
            float("-inf") if true_peak_match.group(1).casefold() == "-inf" else
            float(true_peak_match.group(1))
        )
        silence_count = len(re.findall(r"silence_start:", diagnostic))
        warnings: list[str] = []
        if mean_value < -45:
            warnings.append(f"Audio mean level is very low ({mean_value:.1f} dB); voice/music may be difficult to hear.")
        if peak_value > -0.5:
            warnings.append(f"Audio peaks at {peak_value:.1f} dB and may clip.")
        if integrated_lufs is None:
            warnings.append("Integrated LUFS could not be measured; delivery loudness is unverified.")
        elif not -18.0 <= integrated_lufs <= -10.0:
            warnings.append(
                f"Integrated loudness is {integrated_lufs:.1f} LUFS; target is -14 LUFS ±4 LU."
            )
        if true_peak_dbtp is None:
            warnings.append("True peak could not be measured; codec headroom is unverified.")
        elif true_peak_dbtp > -1.0:
            warnings.append(
                f"True peak is {true_peak_dbtp:.1f} dBTP; keep at or below -1.0 dBTP."
            )
        if silence_count:
            warnings.append(f"Detected {silence_count} audio silence interval(s) lasting at least 2 seconds; review narration/music continuity.")
        passed = (
            mean_value != float("-inf")
            and integrated_lufs is not None
            and -18.0 <= integrated_lufs <= -10.0
            and true_peak_dbtp is not None
            and true_peak_dbtp <= -1.0
            and silence_count == 0
        )
        return {
            "available": True,
            "mean_volume_db": mean_value if mean_value != float("-inf") else "-inf",
            "max_volume_db": peak_value if peak_value != float("-inf") else "-inf",
            "integrated_lufs": integrated_lufs if integrated_lufs != float("-inf") else "-inf",
            "true_peak_dbtp": true_peak_dbtp if true_peak_dbtp != float("-inf") else "-inf",
            "long_silence_intervals": silence_count,
            "warnings": warnings,
            "passed": passed,
        }
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return {"available": False, "reason": str(error)[:300]}


def audit_audio_timing(streams: list[dict[str, Any]], container_duration: float) -> dict[str, Any]:
    """Compare audio/video stream lengths to catch truncated or drifting narration."""
    video_streams = [item for item in streams if item.get("codec_type") == "video"]
    audio_streams = [item for item in streams if item.get("codec_type") == "audio"]
    if not video_streams or not audio_streams:
        return {"available": False, "reason": "audio or video stream missing"}
    def duration_of(stream: dict[str, Any]) -> float | None:
        try:
            value = float(stream.get("duration"))
            return value if value > 0 else None
        except (TypeError, ValueError):
            return None
    video_duration = duration_of(video_streams[0]) or container_duration
    audio_duration = duration_of(audio_streams[0])
    if audio_duration is None or video_duration <= 0:
        return {"available": False, "reason": "stream duration metadata unavailable"}
    offset = round(audio_duration - video_duration, 3)
    warnings: list[str] = []
    if abs(offset) > 1.0:
        warnings.append(
            f"Audio/video duration mismatch is {offset:+.3f}s; inspect narration and ending alignment."
        )
    return {
        "available": True,
        "video_duration_sec": round(video_duration, 3),
        "audio_duration_sec": round(audio_duration, 3),
        "audio_minus_video_sec": offset,
        "warnings": warnings,
        "passed": abs(offset) <= 2.0,
    }


def audit_render(
    video_path: str | Path,
    expected_scenes: int | None = None,
) -> dict[str, Any]:
    path = Path(video_path)
    if not path.is_file() or path.stat().st_size == 0:
        return {"passed": False, "errors": [f"Video output is missing: {path}"], "warnings": []}
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {
            "passed": False,
            "errors": ["ffprobe is not installed; rendered stream verification cannot run."],
            "warnings": [],
        }
    try:
        result = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "stream=codec_type,width,height,duration,sample_rate,channels",
             "-show_entries", "format=duration,size", "-of", "json", str(path)],
            check=True, capture_output=True, text=True, timeout=30,
        )
        probe = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return {
            "passed": False,
            "errors": [f"ffprobe verification failed: {error}"],
            "warnings": [],
        }

    streams = probe.get("streams", [])
    stream_types = {stream.get("codec_type") for stream in streams}
    duration = float(probe.get("format", {}).get("duration", 0.0) or 0.0)
    errors: list[str] = []
    warnings: list[str] = []
    audio_timing = audit_audio_timing(streams, duration)
    audio_levels = inspect_audio_levels(path) if "audio" in stream_types else {"available": False}
    if audio_levels.get("available"):
        warnings.extend(audio_levels.get("warnings", []))
        if not audio_levels.get("passed", True):
            errors.append(
                "Audio is silent, outside the integrated loudness target, or above the true-peak ceiling."
            )
    elif "audio" in stream_types:
        warnings.append("Audio loudness could not be measured; inspect the mix manually.")
    if audio_timing.get("available"):
        warnings.extend(audio_timing.get("warnings", []))
        if not audio_timing.get("passed", True):
            errors.append("Audio and video stream durations differ by more than 2.0 seconds.")
    elif "audio" in stream_types:
        warnings.append("Audio/video stream timing could not be verified from container metadata.")
    if not {"video", "audio"}.issubset(stream_types):
        errors.append(f"Expected video and audio streams, found: {stream_types}")
    if duration < 3:
        errors.append(f"Rendered video is unexpectedly short: {duration:.2f}s")

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg and duration >= 3:
        # These are conservative warnings, not an AI detector. Cinematic pauses and
        # deliberate fades can be intentional, so only report unusually long events.
        try:
            scan = subprocess.run(
                [
                    ffmpeg, "-hide_banner", "-i", str(path),
                    "-vf", "blackdetect=d=0.8:pix_th=0.12,freezedetect=n=-55dB:d=3",
                    "-an", "-f", "null", "-",
                ],
                check=False, capture_output=True, text=True, timeout=90,
            )
            diagnostic = (scan.stderr or "") + (scan.stdout or "")
            black_events = len(re.findall(r"black_start:", diagnostic))
            freeze_events = len(re.findall(r"freeze_start:", diagnostic))
            if black_events:
                warnings.append(
                    f"FFmpeg detected {black_events} black intervals of at least 0.8 seconds; review intentional fades versus blank frames."
                )
            if freeze_events:
                warnings.append(
                    f"FFmpeg detected {freeze_events} possible frozen intervals of at least 3 seconds; review static shots."
                )
            if scan.returncode not in {0, 255}:
                warnings.append("FFmpeg artifact scan could not complete.")
        except (OSError, subprocess.SubprocessError) as error:
            warnings.append(f"FFmpeg artifact scan unavailable: {error}")

    motion = measure_motion(path) if duration >= 3 else {"available": False}
    if motion.get("available"):
        if motion["median_frame_delta"] < 0.35 and motion["low_motion_share"] > 0.35:
            warnings.append(
                "Render motion is too low for a short-form edit: "
                f"median frame delta {motion['median_frame_delta']}, "
                f"{round(motion['low_motion_share'] * 100)}% of samples nearly static."
            )
        elif motion["low_motion_share"] > 0.60:
            warnings.append(
                "Most sampled frames barely change; review long typography holds "
                "and add a continuous camera move or media motion."
            )

    cuts = detect_cuts(path) if duration >= 3 else {"available": False}
    if cuts.get("available") and expected_scenes:
        minimum_shots = max(2, round(int(expected_scenes) * 0.6))
        if int(cuts["shot_count"]) < minimum_shots:
            warnings.append(
                f"Only {cuts['shot_count']} shot changes were detected for "
                f"{expected_scenes} planned scenes; hard cuts may not be landing."
            )

    return {
        "passed": not errors,
        "motion": motion,
        "cuts": cuts,
        "audio_timing": audio_timing,
        "audio_levels": audio_levels,
        "duration_sec": round(duration, 2),
        "size_bytes": path.stat().st_size,
        "streams": sorted(stream_types),
        "errors": errors,
        "warnings": warnings,
    }
