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
    declared = re.search(r"\bworkflow:[ \t]*([^\r\n;]+?)(?=\s+(?:example note|cta|call to action|product name|brand):|[\r\n;]|$)", brief, re.I)
    if declared:
        for entry in re.split(r"→|->|\|", declared[1]):
            label = " ".join(entry.split()).rstrip(".")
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
    # Single-line dispatches can have more directions after the example.
    if note_match:
        note = re.split(r"(?<=[.!?])\s+(?=[A-Z])", note, maxsplit=1)[0]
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


def ground_degraded_workflow(
    storyboard: dict[str, Any], brief: str, topic_kind: str, *, is_hinglish: bool,
) -> dict[str, Any]:
    """Replace placeholder copy only for a degraded, explicitly named workflow.

    Every displayed step comes from the user's Workflow field. This path
    neither adds product claims nor rewrites an exact user-supplied script.
    Call it from brief mode after the master/editor pass, before narration.
    """
    if not storyboard.get("degradedMode") or not is_product_motion_brief(brief, topic_kind):
        return storyboard
    scenes = storyboard.get("scenes", [])
    if not isinstance(scenes, list) or len(scenes) not in _BEAT_SLOTS:
        return storyboard
    if not re.search(r"\bworkflow:", brief, re.I):
        return storyboard
    labels = _supplied_labels(brief, [])
    if len(labels) < 2:
        return storyboard
    name_match = re.search(r"\b(?:product name|brand):\s*([^\r\n;.!?]+)", brief, re.I)
    if not name_match:
        name_match = re.search(r"\b(?:promo|demo|commercial|showcase)\s+for\s+([^\r\n;.!?]+)", brief, re.I)
    name = " ".join(name_match[1].split()) if name_match else ""
    if len(name) > 45 or not re.search(r"[A-Za-z0-9\u0900-\u097f]", name):
        name = ""
    cta_match = re.search(r"\b(?:cta|call to action):\s*([^\r\n;.!?]+)", brief, re.I)
    cta = " ".join(cta_match[1].split()) if cta_match else ""
    if len(cta) > 70:
        cta = ""
    first, last = labels[0], labels[-1]
    label_sequence = ", ".join(labels[:-1]) + (" aur " if is_hinglish else " and ") + last
    if is_hinglish:
        hook = f"{name}: {first} se {last} tak." if name else f"{first} se {last} tak."
        parts = [
            hook,
            f"Iska workflow hai: {label_sequence}.",
            "Pehla step direction set karta hai. Har agla stage usi brief se juda hai. Final review mein poora sequence dekhiye.",
        ]
    else:
        hook = f"{name}: from {first} to {last}." if name else f"From {first} to {last}."
        parts = [
            hook,
            f"Follow the workflow: {label_sequence}.",
            "The first step sets the direction. Follow the same brief through the remaining stages and review the complete sequence.",
        ]
    if cta:
        parts.append(cta.rstrip(".!?") + ".")
    # Use unique copy for the opening, action beats, and end frame.
    inner_count = len(scenes) - 2
    inner = [labels[min(len(labels) - 1, i)] for i in range(inner_count)]
    if inner_count > len(labels):
        inner[-1] = "Review the workflow"
    headlines = [f"{len(labels)} steps from brief to reel" if "reel" in label_sequence.lower() and "brief" in label_sequence.lower() else f"{len(labels)} steps, one workflow", *inner, name or last]
    for index, (scene, headline) in enumerate(zip(scenes, headlines)):
        scene.update({
            "headline": headline[:75],
            "kicker": "",
            "subline": cta if index == len(scenes) - 1 else "",
            "bullets": [labels[min(len(labels)-1, max(0, index-1))]],
            "visualQuery": f"{name or 'software'} workflow {index + 1} {headline}",
        })
    storyboard.update(
        title=name or f"{first} to {last}",
        narration=" ".join(parts),
        hook=hook,
        hookType="demo",
        storyboardProvider="brief-grounded-workflow-fallback",
    )
    if name:
        storyboard["explicitWorkflowBrand"] = name
    return storyboard
