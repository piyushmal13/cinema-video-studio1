"""Honest, authored motion-graphics fallback when licensed footage is unavailable.

This does not relabel empty footage as video. It converts only unbacked scenes
into explicit Remotion graphic treatments, while preserving every verified
real-media scene and keeping factual charts free of invented values.
"""
from __future__ import annotations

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


def _has_valid_media(scene: dict[str, Any], public_dir: Path) -> bool:
    kind = str(scene.get("mediaKind") or "").casefold()
    if kind not in {"image", "video"}:
        return False
    paths: list[str] = []
    primary = scene.get("mediaFile")
    if isinstance(primary, str) and primary.strip():
        paths.append(primary.strip())
    sequence = scene.get("mediaFiles")
    if isinstance(sequence, list):
        paths.extend(item.strip() for item in sequence if isinstance(item, str) and item.strip())
    return bool(paths) and any((public_dir / Path(*item.replace("\\", "/").split("/"))).is_file() for item in paths)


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
    rescued: list[dict[str, Any]] = []
    preserved = 0

    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            raise ValueError(f"Scene {index + 1} is not an object.")
        if scene.get("type") in _ANIMATED_TYPES or str(scene.get("mediaMode") or "").casefold() == "graphic":
            preserved += 1
            continue
        if _has_valid_media(scene, public_root):
            preserved += 1
            continue

        # Remove stale/invalid media references before authoring the graphic scene.
        scene["mediaFile"] = ""
        scene["mediaFiles"] = []
        scene["mediaKind"] = "none"
        scene["mediaMode"] = "graphic"
        scene["visualTreatment"] = treatments[min(index, len(treatments) - 1)]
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

    video_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "applied": bool(rescued),
        "genre": genre,
        "rescued_count": len(rescued),
        "preserved_count": preserved,
        "rescued_scenes": rescued,
        "policy": "Verified real media is preserved; only missing-media scenes are explicitly authored as motion graphics.",
    }
