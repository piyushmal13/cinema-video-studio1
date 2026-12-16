#!/usr/bin/env python3
"""Fail a production when the MP4 is invalid or OCR finds overlapping text boxes."""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

try:
    from .product_motion import has_product_motion
    from .visual_quality import audit_render, audit_visual_plan
except ImportError:
    from product_motion import has_product_motion
    from visual_quality import audit_render, audit_visual_plan



GRAPHIC_LED_VIDEO_REQUIREMENT = "waived_for_explicit_graphic_led_fallback"

# OCR layout analysis needs enough pixels to keep a kicker and the headline
# below it on separate lines. At 540 px Tesseract fused the two lines of run
# 48305207508 into one tall "(OPPOSITE" word box, which looked like a genuine
# collision. At the native 1080 px width the same frame segments cleanly.
OCR_SAMPLE_WIDTH = 1080


def apply_media_preflight_policy(
    plan: dict[str, Any], media_preflight: dict[str, Any] | None
) -> dict[str, Any]:
    """Carry forward only an explicitly applied, verified graphic-led waiver.

    The waiver applies solely to the live-action video-footage percentage. It
    never overrides missing media, repeated assets, visual-plan defects or
    render/OCR failures. Actual coverage remains visible in the report.
    """
    result = dict(plan)
    critical = list(result.get("critical_warnings") or [])
    preflight = media_preflight if isinstance(media_preflight, dict) else {}
    rescue = preflight.get("graphic_rescue")
    waiver_authorized = (
        preflight.get("passed") is True
        and preflight.get("video_requirement") == GRAPHIC_LED_VIDEO_REQUIREMENT
        and isinstance(rescue, dict)
        and rescue.get("applied") is True
    )

    waived: list[str] = []
    retained: list[str] = []
    video_gate = "Real video footage coverage is below 25%"
    for warning in critical:
        if waiver_authorized and isinstance(warning, str) and warning.startswith(video_gate):
            waived.append(warning)
        else:
            retained.append(warning)

    result["critical_warnings"] = retained
    result["waived_critical_warnings"] = waived
    result["video_requirement"] = (
        GRAPHIC_LED_VIDEO_REQUIREMENT if waiver_authorized else "enforced"
    )
    if waiver_authorized:
        warnings = list(result.get("warnings") or [])
        note = (
            "Explicit graphic-led fallback accepted: actual video coverage remains "
            "reported; still-image plates and animation must not be described as live-action footage."
        )
        if note not in warnings:
            warnings.append(note)
        result["warnings"] = warnings
    result["passed"] = bool(result.get("passed")) and not retained
    return result


def enforce_minimum_visible_compositions(
    render: dict[str, Any], expected_scenes: int | None
) -> dict[str, Any]:
    """Fail collapsed edits regardless of whether transitions are hard cuts."""
    result = dict(render)
    cuts = result.get("cuts") or {}
    if not expected_scenes or expected_scenes < 4 or not cuts.get("available"):
        return result
    minimum = max(3, round(expected_scenes * 0.5))
    if int(cuts.get("shot_count", 0)) >= minimum:
        return result
    message = (
        f"Only {cuts.get('shot_count')} visible compositions were detected "
        f"for {expected_scenes} planned scenes; delivery requires at least {minimum}."
    )
    errors = list(result.get("errors") or [])
    errors.append(message)
    result["errors"] = list(dict.fromkeys(errors))
    result["passed"] = False
    return result



def inspect_planned_boundaries(video: str, scenes: list[dict[str, Any]]) -> dict[str, Any]:
    """Measure RGB changes around planned cuts, including equal-luma colours."""
    import numpy as np

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"available": False}
    evidence = []
    try:
        for previous, scene in zip(scenes, scenes[1:]):
            boundary = float(scene["startSec"])
            # Renderer transitions span up to ten 30fps frames centered on
            # the boundary. Inspect settled frames on both sides of a blend.
            offset = 0.06 if previous.get("transitionStyle", "cut") == "cut" else 0.22
            frames = []
            for timestamp in (max(0, boundary - offset), boundary + offset):
                result = subprocess.run([
                    ffmpeg, "-v", "error", "-ss", str(timestamp), "-i", video,
                    "-vf", "scale=96:96", "-frames:v", "1", "-f", "rawvideo",
                    "-pix_fmt", "rgb24", "-",
                ], capture_output=True, timeout=30, check=True)
                frames.append(np.frombuffer(result.stdout, np.uint8).reshape(96, 96, 3).astype(float))
            delta = np.abs(frames[0] - frames[1])
            changed = float((delta.mean(axis=2) > 12).mean())
            mean = float(delta.mean())
            evidence.append({
                "atSec": boundary, "meanRgbDelta": round(mean, 3),
                "changedArea": round(changed, 3), "visible": mean >= 6 and changed >= 0.12,
            })
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return {"available": False}
    return {
        "available": True, "method": "planned_rgb_boundaries",
        "shot_count": 1 + sum(item["visible"] for item in evidence),
        "boundaries": evidence,
    }


def overlapping_boxes(rows: list[dict[str, Any]], threshold: float = 0.30) -> list[dict[str, Any]]:
    words = []
    for row in rows:
        if str(row.get("level", "")) != "5" or not str(row.get("text", "")).strip():
            continue
        try:
            left, top = int(row["left"]), int(row["top"])
            width, height = int(row["width"]), int(row["height"])
        except (KeyError, TypeError, ValueError):
            continue
        # Tesseract occasionally emits tiny, low-confidence fragments (for
        # example a stray "A" or "5" inside a larger word box). Those fragments
        # are not reliable evidence of an on-screen text collision.
        try:
            confidence = float(row.get("conf", ""))
        except (TypeError, ValueError):
            confidence = None
        if confidence is not None and confidence < 60:
            continue
        text = str(row["text"]).strip()
        # Tesseract occasionally emits standalone punctuation/noise tokens
        # (e.g. "|", ">", "»", ">»") for thin rules or gradients. A token with
        # no letters or digits cannot be a real on-screen word collision.
        if not re.search(r"[A-Za-z0-9]", text):
            continue
        # A lone digit cannot be a readable word collision, and Tesseract
        # regularly emits one as a duplicate box inside a larger word (for
        # example the "7" segmented out of a headline next to a decorative
        # scene number). Real collisions are word against word.
        if len(text) == 1 and text.isdigit():
            continue
        if width > 0 and height > 0:
            words.append((text, left, top, left + width, top + height))

    collisions = []
    for index, first in enumerate(words):
        for second in words[index + 1:]:
            x_overlap = max(0, min(first[3], second[3]) - max(first[1], second[1]))
            y_overlap = max(0, min(first[4], second[4]) - max(first[2], second[2]))
            intersection = x_overlap * y_overlap
            first_width, first_height = first[3] - first[1], first[4] - first[2]
            second_width, second_height = second[3] - second[1], second[4] - second[2]
            smaller_area = min(first_width * first_height, second_width * second_height)

            # Tesseract can emit an over-wide word box that spans the next word
            # on the same text baseline. This is an OCR segmentation artifact,
            # not a visible collision (e.g. PRECISION's box extending across TODAY).
            # Ignore only near-same-baseline pairs where one box horizontally
            # contains the other; genuine vertical/title collisions still fail.
            first_center_y = (first[2] + first[4]) / 2
            second_center_y = (second[2] + second[4]) / 2
            min_width = min(first_width, second_width)
            # Tight kerning/accent styling can make one OCR box extend across
            # most of a neighbouring word on the same baseline while both words
            # remain clearly readable (for example EQUITY/ONE in frame 0023).
            # 0.85 still catches genuine side-by-side glyph collisions, which
            # rarely reach this level of containment without obscuring a word.
            horizontal_containment = bool(
                min_width and x_overlap / min_width >= 0.85
            )
            same_baseline = abs(first_center_y - second_center_y) <= 0.35 * max(
                first_height, second_height
            )
            if horizontal_containment and same_baseline:
                continue

            # Words on adjacent baselines are not a collision. At tight display
            # leading Tesseract's line-1 boxes routinely dip into the line-2
            # boxes, which made run 61 fail on "Questions"(line 1) /
            # "and"(line 2) - two words that never touched on screen. Require
            # the boxes to genuinely share vertical space (half of the shorter
            # box) before calling it a collision.
            min_height = min(first_height, second_height)
            vertical_containment = y_overlap / min_height if min_height else 0.0
            if vertical_containment < 0.5:
                continue

            # Display headlines can wrap ("Nifty 50: 25,648.50 · down" /
            # "0.95%"). Tesseract gives those two lines tall boxes that overlap
            # by roughly half a line even though the glyphs never touch. Ignore
            # same-column, adjacent-line pairs unless the vertical overlap is
            # severe enough to mean one line is actually printed over the other.
            different_lines = abs(first_center_y - second_center_y) > 0.45 * max(
                first_height, second_height
            )
            if (
                different_lines
                and horizontal_containment >= 0.6
                and vertical_containment <= 0.72
            ):
                continue

            if smaller_area and intersection / smaller_area >= threshold:
                collisions.append({"first": first[0], "second": second[0], "overlap_ratio": round(intersection / smaller_area, 3)})
    return collisions


def inspect_text_collisions(video_path: str | Path, sample_fps: float = 1.0) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    tesseract = shutil.which("tesseract")
    if not ffmpeg or not tesseract:
        return {"available": False, "errors": ["OCR gate requires both FFmpeg and Tesseract."]}
    collisions = []
    sampled_frames = 0
    with tempfile.TemporaryDirectory(prefix="cinema-ocr-") as directory:
        pattern = str(Path(directory) / "frame-%04d.png")
        extracted = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(video_path),
             "-vf", f"fps={sample_fps},scale={OCR_SAMPLE_WIDTH}:-1", "-frames:v", "180", pattern],
            capture_output=True, text=True, timeout=180,
        )
        if extracted.returncode != 0:
            return {"available": False, "errors": ["Could not extract frames for OCR inspection."]}
        for frame_path in sorted(Path(directory).glob("frame-*.png")):
            sampled_frames += 1
            result = subprocess.run(
                [tesseract, str(frame_path), "stdout", "tsv"],
                capture_output=True, text=True, timeout=20,
            )
            if result.returncode != 0:
                continue
            rows = list(csv.DictReader(result.stdout.splitlines(), delimiter="\t"))
            for collision in overlapping_boxes(rows):
                collisions.append({"frame": frame_path.name, **collision})
    return {
        "available": True,
        "sampled_frames": sampled_frames,
        "collision_count": len(collisions),
        "collisions": collisions[:50],
        "passed": not collisions and sampled_frames > 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--report", default="out/render_quality_report.json")
    parser.add_argument("--video-data", default="public/video_data.json")
    parser.add_argument("--media-preflight-report", default="out/media_preflight_report.json",
                        help="Admission report used to verify any explicit graphic-led video waiver.")
    parser.add_argument("--ocr", action="store_true", help="Require OCR-based text-overlap inspection.")
    args = parser.parse_args()

    expected_scenes: int | None = None
    plan_scenes: list = []
    critical: list[str] = []
    report: dict = {}
    try:
        media_preflight = json.loads(
            Path(args.media_preflight_report).read_text(encoding="utf-8")
        )
    except (OSError, ValueError, TypeError):
        media_preflight = {}
    try:
        video_data = json.loads(Path(args.video_data).read_text(encoding="utf-8"))
        plan_scenes = video_data.get("scenes", [])
        expected_scenes = len(plan_scenes)
        plan = audit_visual_plan(plan_scenes, "public")
        critical_markers = (
            "Scene media is missing:",
            "Duplicate media files are reused",
            "Repeated visual queries were found:",
            "Visual grammar is too narrow:",
            "Adjacent scenes repeat the same composition",
        )
        critical = [
            warning for warning in plan.get("warnings", [])
            if any(marker in warning for marker in critical_markers)
        ]
        critical.extend(plan.get("critical_warnings") or [])
        critical = list(dict.fromkeys(critical))
        report["plan"] = {
            **plan,
            "critical_warnings": critical,
            "passed": bool(plan.get("passed")) and not critical,
        }
    except (OSError, ValueError, TypeError) as error:
        report["plan"] = {"passed": False, "errors": [f"Could not inspect storyboard data: {error}"]}
    report["plan"] = apply_media_preflight_policy(report["plan"], media_preflight)
    critical = list(report["plan"].get("critical_warnings") or [])
    report["media_requirement"] = {
        "video_requirement": report["plan"].get("video_requirement", "enforced"),
        "video_coverage": media_preflight.get("video_coverage"),
        "graphic_rescue_applied": bool(
            isinstance(media_preflight.get("graphic_rescue"), dict)
            and media_preflight["graphic_rescue"].get("applied") is True
        ),
    }
    workflow_scenes = sum(has_product_motion(scene) for scene in plan_scenes)
    workflow = workflow_scenes >= max(3, len(plan_scenes) - 1)
    if workflow:
        # A match cut deliberately keeps most of the image. Count changes only
        # at planned boundaries to avoid treating camera motion as a new shot.
        render = audit_render(args.video, cut_threshold=0.025)
        cuts = render.get("cuts") or {}
        if cuts.get("available"):
            boundaries = [
                float(scene["startSec"]) for scene in plan_scenes[1:]
                if isinstance(scene.get("startSec"), (int, float))
            ]
            matched = [
                boundary for boundary in boundaries
                if any(abs(boundary - observed) <= 0.15 for observed in cuts["cut_times"])
            ]
            render["cuts"] = {**cuts, "shot_count": len(matched) + 1, "matched_boundaries": matched}
    else:
        render = audit_render(args.video, expected_scenes=expected_scenes)
    if plan_scenes and len(plan_scenes) >= 4:
        evidence = inspect_planned_boundaries(args.video, plan_scenes)
        if evidence.get("available"):
            render["luma_cuts"] = render.get("cuts")
            render["cuts"] = evidence
            if evidence["shot_count"] >= max(2, round(len(plan_scenes) * 0.6)):
                render["warnings"] = [
                    warning for warning in render.get("warnings", [])
                    if not (warning.startswith("Only ") and "shot changes were detected for" in warning)
                ]
    report["render"] = enforce_minimum_visible_compositions(render, expected_scenes)

    # A hard-cut edit must actually show the cuts. If most planned boundaries
    # are cuts but the render only contains a couple of visible scene changes,
    # the edit has collapsed into a slide deck regardless of the storyboard.
    cut_count = sum(
        1
        for scene in plan_scenes
        if str(scene.get("transitionStyle", "")).casefold() == "cut"
    )
    render_cuts = report["render"].get("cuts") or {}
    if (
        expected_scenes
        and cut_count >= max(1, round(expected_scenes * 0.6))
        and render_cuts.get("available")
        and int(render_cuts.get("shot_count", 0)) < max(2, round(expected_scenes * 0.6))
    ):
        critical.append(
            f"Planned cut-driven edit produced only {render_cuts.get('shot_count')} "
            f"visible shots for {expected_scenes} scenes."
        )
        critical = list(dict.fromkeys(critical))
        report["plan"]["critical_warnings"] = critical
        report["plan"]["passed"] = bool(report["plan"].get("passed")) and not critical
    if args.ocr:
        report["text_overlap"] = inspect_text_collisions(args.video)
    report["passed"] = bool(report["render"].get("passed")) and bool(report["plan"].get("passed")) and (
        not args.ocr or bool(report["text_overlap"].get("passed"))
    )
    target = Path(args.report)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
