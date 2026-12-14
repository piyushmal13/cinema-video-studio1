"""Direct illustrative software workflow shots from the supplied brief."""
from __future__ import annotations

import re
import unicodedata
from typing import Any


_PRODUCT = re.compile(r"\b(?:software|saas|app|dashboard|platform|tradebook|interface|tool)\b", re.I)
_PROMO = re.compile(r"\b(?:demo|promo(?:tional)?|commercial|product (?:reel|film)|launch|showcase|ad)\b", re.I)
_PHASES = ("hook", "fragment", "action", "reveal", "detail", "end")
_TREATMENTS = (
    "hero_full_bleed", "floating_panels", "feature_stack",
    "dashboard_grid", "studio_console", "cinema_end_frame",
)
_SCENE_TYPES = (
    "cinema_hero", "split_compare", "step_list",
    "process_diagram", "editorial_montage", "cinema_outro",
)
_BEAT_SLOTS = {
    4: (0, 2, 3, 5),
    5: (0, 1, 2, 3, 5),
    6: (0, 1, 2, 3, 4, 5),
}


def is_product_motion_brief(brief: str, topic_kind: str) -> bool:
    return bool(_PRODUCT.search(brief) and (topic_kind == "commercial" or _PROMO.search(brief)))


def has_product_motion(scene: dict[str, Any]) -> bool:
    motion = scene.get("productMotion")
    if not isinstance(motion, dict) or motion.get("phase") not in _PHASES:
        return False
    items = motion.get("items")
    return isinstance(items, list) and sum(isinstance(item, str) and bool(item.strip()) for item in items) >= 2


def _normalized(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.findall(r"[^\W_]+", value))


def _supplied_labels(brief: str, scenes: list[dict[str, Any]]) -> list[str]:
    source = f" {_normalized(brief)} "
    labels: dict[str, str] = {}
    declared = re.search(r"\bworkflow:[ \t]*([^\r\n;]+?)(?=\s+example note:|[\r\n;]|$)", brief, re.I)
    if declared:
        for entry in re.split(r"→|->|\|", declared[1]):
            label = " ".join(entry.split())
            key = _normalized(label)
            if 2 <= len(label) <= 36 and key:
                labels.setdefault(key, label)
    for scene in scenes:
        bullets = scene.get("bullets")
        if not isinstance(bullets, list):
            continue
        for label in bullets:
            if not isinstance(label, str):
                continue
            label = " ".join(label.split())
            key = _normalized(label)
            if 2 <= len(label) <= 36 and key and f" {key} " in source:
                labels.setdefault(key, label)
    return list(labels.values())[:4]


def direct_product_motion(
    scenes: list[dict[str, Any]], brief: str, topic_kind: str,
) -> list[dict[str, Any]]:
    """Keep a software promo in one visual world when it has named workflow steps."""
    if not is_product_motion_brief(brief, topic_kind):
        return scenes
    slots = _BEAT_SLOTS.get(len(scenes))
    if slots is None:
        return scenes

    labels = _supplied_labels(brief, scenes)
    if len(labels) < 2:
        return scenes

    note_match = re.search(r"\bexample note:[ \t]*([^\r\n;]+)", brief, re.I)
    note = " ".join(note_match[1].split()) if note_match else ""
    for scene, slot in zip(scenes, slots):
        bullets = scene.get("bullets")
        named = {_normalized(item) for item in bullets if isinstance(item, str)} if isinstance(bullets, list) else set()
        focus = next(
            (position for position, label in enumerate(labels) if _normalized(label) in named),
            min(len(labels) - 1, max(0, slot - 2)),
        )
        motion = {"phase": _PHASES[slot], "items": labels, "focus": focus}
        if 0 < len(note) <= 95:
            motion["exampleNote"] = note
        scene.update({
            "productMotion": motion,
            "type": _SCENE_TYPES[slot],
            "visualTreatment": _TREATMENTS[slot],
            "mediaMode": "graphic",
            "graphicIntent": "director",
            "captionStyle": "minimal",
            "transitionStyle": "cut",
            "sfxCue": "pulse" if slot in {2, 4} else "whoosh",
            "sfxRequired": slot in {2, 3, 4},
        })
    return scenes
