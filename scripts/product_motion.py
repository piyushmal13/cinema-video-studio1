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


def extract_workflow_contract(brief: str) -> dict[str, Any]:
    """Read the exact workflow, CTA and product name the brief supplies.

    The software product architect uses this contract before any model call so
    an explicit workflow is never replaced by generic product copy.
    """
    labels = _supplied_labels(brief, [])
    cta_match = re.search(r"\b(?:cta|call to action):\s*([^\r\n;.!?]+)", brief, re.I)
    name_match = re.search(r"\b(?:product name|brand):\s*([^\r\n;.!?]+)", brief, re.I)
    if not name_match:
        name_match = re.search(r"\b(?:promo|demo|commercial|showcase)\s+for\s+([^\r\n;.!?]+)", brief, re.I)
    note_match = re.search(r"\bexample note:[ \t]*([^\r\n;]+)", brief, re.I)
    return {
        "is_workflow_promo": bool(_PRODUCT.search(brief) and labels),
        "labels": labels,
        "product_name": " ".join(name_match[1].split()) if name_match else "",
        "cta": " ".join(cta_match[1].split()) if cta_match else "",
        "example_note": " ".join(note_match[1].split()) if note_match else "",
    }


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
    # Keep the general workflow stage for unrelated products.
    style = re.search(r"\breel style:\s*(mobile|signal|loop|classic)\b", brief, re.I)
    look = style[1].lower() if style else next((
        name for name, pattern in (
            ("mobile", r"mobile|iphone|android"),
            ("loop", r"backtests?|backtesting"),
            ("signal", r"candlesticks?|trading chart|price chart"),
        ) if re.search(rf"\b(?:{pattern})\b", brief, re.I)
    ), "classic")
    for scene, slot in zip(scenes, slots):
        bullets = scene.get("bullets")
        named = {_normalized(item) for item in bullets if isinstance(item, str)} if isinstance(bullets, list) else set()
        focus = next(
            (position for position, label in enumerate(labels) if _normalized(label) in named),
            min(len(labels) - 1, max(0, slot - 2)),
        )
        motion = {"phase": _PHASES[slot], "items": labels, "focus": focus}
        if look != "classic":
            motion["look"] = look
            motion["impactFraction"] = 0.44 if slot in (2, 4) else 0.18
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


def _spoken_words(text: str) -> int:
    return len(re.findall(r"[^\W_]+", text, flags=re.UNICODE))


def _workflow_sentences(labels: list[str], note: str, is_hinglish: bool) -> list[str]:
    """Distinct, claim-free narration lines grounded in the supplied workflow."""
    sentences: list[str] = []
    if is_hinglish:
        templates = (
            "Step {n} hai {label}. Brief ko clear rakhna aur direction ko focused rakhna zaroori hai.",
            "Step {n} par {label} plan ko agle visible result tak le jaata hai.",
            "Step {n}: {label}. Poore sequence ko ek connected flow ki tarah dekhiye.",
            "Step {n}: {label}. Studio har stage ko aapke brief ke saath aligned rakhta hai.",
        )
        if note:
            sentences.append(f"Example note: {note}")
        for index, label in enumerate(labels):
            sentences.append(
                templates[index % len(templates)].format(n=index + 1, label=label)
            )
        sentences.append("Pehla step direction set karta hai. Har agla stage usi brief se juda hai.")
        sentences.append("Final review mein poora sequence dekhiye aur har step ko brief se compare kijiye.")
        sentences.append("Ek accha workflow har step ko simple, visible aur repeatable banata hai.")
    else:
        templates = (
            "Step {n} is {label}. Keep the brief clear and the direction focused.",
            "At step {n}, {label} turns the plan into the next visible result.",
            "Step {n}: {label}. Read the sequence as one connected flow.",
            "Step {n}: {label}. The studio keeps each stage aligned with your brief.",
        )
        if note:
            sentences.append(f"Example note: {note}")
        for index, label in enumerate(labels):
            sentences.append(
                templates[index % len(templates)].format(n=index + 1, label=label)
            )
        sentences.append("The first step sets the direction.")
        sentences.append("Follow the same brief through the remaining stages and review the complete sequence.")
        sentences.append("A clear workflow keeps every step simple, visible and repeatable.")
    return sentences


def ground_degraded_workflow(
    storyboard: dict[str, Any], brief: str, topic_kind: str, *, is_hinglish: bool,
    target_seconds: float | None = None, min_words: int | None = None,
) -> dict[str, Any]:
    """Replace placeholder copy only for a degraded, explicitly named workflow.

    Every displayed step comes from the user's Workflow field. This path
    neither adds product claims nor rewrites an exact user-supplied script.
    Call it from brief mode after the master/editor pass, before narration.

    When ``target_seconds`` is supplied, the narration is sized to the spoken
    word budget so the rendered runtime matches the requested duration instead
    of stopping short and failing the duration gate.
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
    note_match = re.search(r"\bexample note:[ \t]*([^\r\n;]+)", brief, re.I)
    note = " ".join(note_match[1].split()) if note_match else ""
    # Single-line dispatches can have more directions after the example.
    if note_match:
        note = re.split(r"(?<=[.!?])\s+(?=[A-Z])", note, maxsplit=1)[0]
    first, last = labels[0], labels[-1]
    label_sequence = ", ".join(labels[:-1]) + (" aur " if is_hinglish else " and ") + last
    if is_hinglish:
        hook = f"{name}: {first} se {last} tak." if name else f"{first} se {last} tak."
        workflow_line = f"Iska workflow hai: {label_sequence}."
    else:
        hook = f"{name}: from {first} to {last}." if name else f"From {first} to {last}."
        workflow_line = f"Follow the workflow: {label_sequence}."
    cta_line = cta.rstrip(".!?") + "." if cta else ""
    body = _workflow_sentences(labels, note, is_hinglish)
    target_words = 0
    if target_seconds is not None and float(target_seconds) > 0:
        target_words = round(float(target_seconds) * 2.35)
    if min_words:
        target_words = max(target_words, int(min_words))

    def join_count(items: list[str]) -> int:
        return _spoken_words(" ".join(item for item in items if item))

    parts = [hook, workflow_line]
    if target_words <= 0:
        # Keep the previous compact shape when no duration target is supplied.
        parts.append(body[-2] if len(body) >= 2 else body[0])
        if len(body) >= 3:
            parts.append(body[-1])
    else:
        # Grow the script until it reaches the spoken budget. Priority order:
        # hook and workflow first, then the example note, each real step, and
        # only then generic direction lines. The CTA is always reserved.
        tail = [body[-2], body[-1]] if len(body) >= 2 else []
        optional = body[:-2] if len(body) >= 2 else body
        reserve = _spoken_words(hook) + _spoken_words(workflow_line) + join_count(tail) + _spoken_words(cta_line)
        chosen: list[str] = []
        current = reserve
        for sentence in optional:
            if current >= target_words:
                break
            chosen.append(sentence)
            current += _spoken_words(sentence)
        # If the full optional block overshoots the spoken budget by a wide
        # margin, drop the lowest-priority prefixed step lines while the CTA,
        # hook and at least one step sentence stay intact.
        max_words = round(target_words * 1.22) + 6
        label_set = {" ".join(item.split()).casefold() for item in labels}
        while current > max_words and len(chosen) > 1:
            removable = next(
                (sentence for sentence in reversed(chosen)
                 if not any(label.casefold() in sentence.casefold() for label in label_set)),
                None,
            )
            if removable is None:
                break
            chosen.remove(removable)
            current -= _spoken_words(removable)
        parts.extend(chosen)
        parts.extend(tail)
    if cta_line:
        parts.append(cta_line)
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
            "mediaMode": "graphic",
            "graphicIntent": "director",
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
