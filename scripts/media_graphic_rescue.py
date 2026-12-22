"""Honest, authored motion-graphics fallback when licensed footage is unavailable.

This does not relabel empty footage as video. It converts only unbacked scenes
into explicit Remotion graphic treatments, while preserving every verified
real-media scene and keeping factual charts free of invented values.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

_ANIMATED_TYPES = {"character_explain", "cartoon_story", "three_d_product"}

_PRODUCT_TREATMENTS = (
    "floating_panels",
    "dashboard_grid",
    "feature_stack",
    "glass_widgets",
    "studio_console",
    "demo_cta",
)
_EDITORIAL_TREATMENTS = (
    "minimal_kinetic",
    "glass_widgets",
    "studio_console",
    "process_blueprint",
    "data_stage",
    "cinema_end_frame",
)
_DOCUMENTARY_TREATMENTS = (
    "minimal_kinetic",
    "cinematic_side_caption",
    "glass_widgets",
    "process_blueprint",
    "studio_console",
    "cinema_end_frame",
)


def _valid_media_paths(scene: dict[str, Any], public_dir: Path) -> list[str]:
    kind = str(scene.get("mediaKind") or "").casefold()
    if kind not in {"image", "video"}:
        return []
    paths: list[str] = []
    primary = scene.get("mediaFile")
    if isinstance(primary, str) and primary.strip():
        paths.append(primary.strip())
    sequence = scene.get("mediaFiles")
    if isinstance(sequence, list):
        paths.extend(item.strip() for item in sequence if isinstance(item, str) and item.strip())
    valid: list[str] = []
    seen: set[str] = set()
    for item in paths:
        normalized = item.replace("\\", "/")
        path = (public_dir / Path(*normalized.split("/"))).resolve()
        try:
            if not path.is_relative_to(public_dir.resolve()) or not path.is_file():
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            continue
        if digest not in seen:
            seen.add(digest)
            valid.append(normalized)
    return valid

def _genre(data: dict[str, Any]) -> str:
    hints = " ".join(str(data.get(key) or "") for key in (
        "topicKind", "topic_kind", "viralMode", "mode", "title", "brief", "genre"
    )).casefold()
    if any(term in hints for term in ("commercial", "product", "saas", "software", "brand film", "demo")):
        return "product"
    if any(term in hints for term in ("documentary", "human story", "profile film", "story")):
        return "documentary"
    return "editorial"


def rescue_unbacked_scenes(
    video_data_path: str | Path = "public/video_data.json",
    public_dir: str | Path = "public",
) -> dict[str, Any]:
    """Convert missing-media scenes to real, authored Remotion graphic treatments."""
    video_path = Path(video_data_path)
    public_root = Path(public_dir)
    data = json.loads(video_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Cannot rescue an empty or invalid storyboard.")

    genre = _genre(data)
    treatments = {
        "product": _PRODUCT_TREATMENTS,
        "documentary": _DOCUMENTARY_TREATMENTS,
        "editorial": _EDITORIAL_TREATMENTS,
    }[genre]
    animated_count = sum(1 for scene in scenes if isinstance(scene, dict) and scene.get("type") in _ANIMATED_TYPES)
    existing_graphics = sum(
        1 for scene in scenes
        if isinstance(scene, dict)
        and scene.get("type") not in _ANIMATED_TYPES
        and str(scene.get("mediaMode") or "").casefold() == "graphic"
    )
    footage_candidates = max(0, len(scenes) - animated_count - existing_graphics)
    verified_video_count = sum(
        1 for scene in scenes
        if isinstance(scene, dict)
        and str(scene.get("mediaKind") or "").casefold() == "video"
        and bool(_valid_media_paths(scene, public_root))
    )
    video_coverage_before_fallback = (
        verified_video_count / footage_candidates if footage_candidates else 1.0
    )
    graphic_led_fallback = footage_candidates >= 3 and video_coverage_before_fallback < 0.25
    rescued: list[dict[str, Any]] = []
    preserved = 0
    seen_media_hashes: set[str] = set()

    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            raise ValueError(f"Scene {index + 1} is not an object.")
        is_animated = scene.get("type") in _ANIMATED_TYPES
        is_graphic = str(scene.get("mediaMode") or "").casefold() == "graphic"
        if is_animated or is_graphic:
            if is_graphic and not scene.get("graphicIntent"):
                # A graphic that existed before emergency media rescue was an
                # authored director choice. Preserve that provenance so the
                # quality gate does not confuse it with a missing-asset card.
                scene["graphicIntent"] = "director"
            if graphic_led_fallback and not isinstance(scene.get("graphicRescue"), dict):
                scene["graphicRescue"] = {
                    "version": 1,
                    "reason": "The requested edit is explicitly authored as a graphic-led fallback because verified live footage did not meet the coverage floor.",
                    "genre": genre,
                    "treatment": scene.get("visualTreatment") or "authored_animation",
                    "sourceMediaKind": scene.get("mediaKind") or "none",
                    "factualIntegrity": "Preserve supplied claims and verified source values; do not present authored animation or still-image plates as live footage.",
                }
                rescued.append({
                    "sceneIndex": index,
                    "headline": str(scene.get("headline") or ""),
                    "treatment": scene["graphicRescue"]["treatment"],
                    "reason": "existing authored graphic explicitly identified in the fallback plan",
                })
            preserved += 1
            continue
        valid_paths = _valid_media_paths(scene, public_root)
        unique_paths: list[str] = []
        for relative in valid_paths:
            path = public_root / Path(*relative.split("/"))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest not in seen_media_hashes:
                seen_media_hashes.add(digest)
                unique_paths.append(relative)
        if unique_paths:
            scene["mediaFile"] = unique_paths[0]
            scene["mediaFiles"] = unique_paths
            if graphic_led_fallback and str(scene.get("mediaKind") or "").casefold() == "image":
                scene["mediaMode"] = "graphic"
                scene["graphicIntent"] = "rescue"
                scene["graphicRescue"] = {
                    "version": 1,
                    "reason": "Verified moving footage did not meet the coverage floor; retain this verified still as an animated source plate in an authored graphic-led scene.",
                    "genre": genre,
                    "treatment": scene.get("visualTreatment") or treatments[index % len(treatments)],
                    "sourceMediaKind": "image",
                    "factualIntegrity": "The retained photograph is a still-image plate, not live footage. Animate it with the selected treatment; use only supplied copy and verified source values.",
                }
                if not scene.get("visualTreatment"):
                    scene["visualTreatment"] = scene["graphicRescue"]["treatment"]
                rescued.append({
                    "sceneIndex": index,
                    "headline": str(scene.get("headline") or ""),
                    "treatment": scene["visualTreatment"],
                    "reason": "still-image plate retained and explicitly re-authored as motion graphics",
                })
            preserved += 1
            continue

        # Remove stale, missing or duplicate media references before authoring the graphic scene.
        scene["mediaFile"] = ""
        scene["mediaFiles"] = []
        scene["mediaKind"] = "none"
        scene["mediaMode"] = "graphic"
        scene["graphicIntent"] = "rescue"
        if genre == "product" and index == len(scenes) - 1:
            treatment = "demo_cta"
        elif genre == "product":
            treatment = treatments[index % (len(treatments) - 1)]
        else:
            treatment = treatments[index % len(treatments)]
        scene["visualTreatment"] = treatment
        scene["graphicRescue"] = {
            "version": 1,
            "reason": "No verified, licensed scene media was available at preflight.",
            "genre": genre,
            "treatment": scene["visualTreatment"],
            "factualIntegrity": "Use only supplied copy and sourced values; never invent chart data, metrics, product capabilities or testimonials.",
        }
        prior = str(scene.get("editNote") or "").strip()
        note = "Authored motion-graphics fallback; no missing footage is represented as live action."
        scene["editNote"] = (prior + " " + note).strip()
        rescued.append({
            "sceneIndex": index,
            "headline": str(scene.get("headline") or ""),
            "treatment": scene["visualTreatment"],
            "reason": "unbacked scene converted to authored motion graphics",
        })

    # Preserved plates and rescued scenes can still collide on the same
    # treatment. Walk the final scene list and replace any adjacent repeat with
    # an unused treatment from the same pool.
    previous_treatment = ""
    used_treatments: set[str] = set()
    for scene in scenes:
        if not isinstance(scene, dict):
            continue
        treatment = str(scene.get("visualTreatment") or "").strip()
        if not treatment or treatment == previous_treatment:
            options = [
                item for item in treatments
                if item != previous_treatment
            ] or list(treatments)
            unused = [item for item in options if item not in used_treatments]
            replacement = (unused or options)[0]
            scene["visualTreatment"] = replacement
            if isinstance(scene.get("graphicRescue"), dict):
                scene["graphicRescue"]["treatment"] = replacement
            treatment = replacement
        previous_treatment = treatment
        used_treatments.add(treatment)

    video_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "applied": bool(rescued),
        "genre": genre,
        "video_requirement_waived": bool(graphic_led_fallback and rescued),
        "video_coverage_before_fallback": round(video_coverage_before_fallback, 4),
        "footage_candidate_scenes_before_fallback": footage_candidates,
        "rescued_count": len(rescued),
        "preserved_count": preserved,
        "rescued_scenes": rescued,
        "policy": "Verified real media is preserved; only missing-media scenes are explicitly authored as motion graphics.",
    }
