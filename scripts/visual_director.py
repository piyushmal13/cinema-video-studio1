from __future__ import annotations

import hashlib
import re
from typing import Any


VISUAL_TREATMENTS = frozenset({
    "hero_full_bleed",
    "documentary_lower_third",
    "editorial_split",
    "editorial_cover",
    "kinetic_typography",
    "vertical_timeline",
    "process_blueprint",
    "comparative_split",
    "data_stage",
    "market_chart",
    "orbit_stage",
    "cinema_end_frame",
    "immersive_photo",
    "photo_essay",
    "cinematic_side_caption",
    "glass_widgets",
    "studio_console",
    "minimal_kinetic",
    "floating_panels",
    "feature_stack",
    "dashboard_grid",
    "demo_cta",
    "character_stage",
    "walk_cycle",
    "product_stage",
})

# Scenes the renderer draws from scratch as real animation. They are authored
# output, not stock footage with a caption, so they must never trigger a media
# download and must not count against live-action media coverage.
ANIMATED_SCENE_TYPES = frozenset({"character_explain", "cartoon_story", "three_d_product"})
CHARACTER_SCENE_TYPES = frozenset({"character_explain", "cartoon_story"})

CAMERA_MOTIONS = (
    "zoom_in", "zoom_out", "pan_left", "pan_right", "dolly_push",
    "tilt_up", "tilt_down", "drift_diagonal", "handheld", "static",
)

# Short-form reference edits are carried by clean cuts, not a dissolve on every
# boundary. Keep cuts in the grammar even when no reference profile is loaded.
TRANSITIONS = ("cut", "cut", "dissolve", "cut", "push", "cut", "wipe", "flash")

_TYPE_ONLY_TREATMENTS = frozenset({
    "kinetic_typography", "cinema_end_frame", "minimal_kinetic"
})


_TYPE_TREATMENTS = {
    "cinema_hero": (
        "hero_full_bleed", "editorial_cover", "documentary_lower_third",
        "cinematic_side_caption", "immersive_photo",
    ),
    "editorial_montage": (
        "immersive_photo", "photo_essay", "editorial_split",
        "documentary_lower_third", "editorial_cover",
    ),
    "three_d_globe": ("orbit_stage", "studio_console", "hero_full_bleed", "cinematic_side_caption"),
    "three_d_bars": ("dashboard_grid", "glass_widgets", "data_stage", "market_chart"),
    "data_viz": ("dashboard_grid", "glass_widgets", "data_stage", "market_chart"),
    "candlestick_chart": ("market_chart", "glass_widgets", "data_stage"),
    "split_compare": (
        "comparative_split", "editorial_split", "kinetic_typography",
        "documentary_lower_third", "editorial_cover",
    ),
    "step_list": (
        "feature_stack", "vertical_timeline", "kinetic_typography", "editorial_cover",
        "documentary_lower_third", "photo_essay",
    ),
    "process_diagram": (
        "process_blueprint", "kinetic_typography", "editorial_split",
        "documentary_lower_third", "editorial_cover",
    ),
    "kinetic_type": ("kinetic_typography", "minimal_kinetic", "editorial_cover"),
    "cinema_outro": ("demo_cta", "cinema_end_frame", "hero_full_bleed"),
    "character_explain": ("character_stage", "walk_cycle", "kinetic_typography"),
    "cartoon_story": ("walk_cycle", "character_stage", "cinematic_side_caption"),
    "three_d_product": ("product_stage", "orbit_stage", "hero_full_bleed"),
}

_GENERIC_TREATMENTS = (
    "hero_full_bleed",
    "documentary_lower_third",
    "editorial_split",
    "editorial_cover",
    "kinetic_typography",
    "immersive_photo",
    "photo_essay",
    "cinematic_side_caption",
    "glass_widgets",
    "studio_console",
    "floating_panels",
    "feature_stack",
    "dashboard_grid",
)


def _hash_int(*parts: object) -> int:
    raw = "\0".join(str(part) for part in parts).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:8], 16)


def _shot_size(query: str, index: int, seed: int) -> str:
    text = query.casefold()
    if re.search(r"\b(?:macro|microscopic|texture|detail|close[- ]?up)\b", text):
        return "macro"
    if re.search(r"\b(?:aerial|drone|overhead|bird.?s.?eye)\b", text):
        return "aerial"
    if re.search(r"\b(?:wide|panorama|landscape|establishing)\b", text):
        return "wide"
    if re.search(r"\b(?:person|people|worker|analyst|crowd|human|hands)\b", text):
        return "human"
    return ("wide", "medium", "closeup", "overhead", "low_angle", "detail")[(seed + index) % 6]


def _caption_style(treatment: str, topic_kind: str) -> str:
    if topic_kind == "market_update":
        return "ticker"
    if treatment in {"kinetic_typography", "hero_full_bleed", "cinema_end_frame"}:
        return "minimal"
    if treatment in {"documentary_lower_third", "photo_essay", "immersive_photo"}:
        return "documentary"
    return "karaoke"


def _motif_for(text: str) -> str:
    value = text.casefold()
    rules = (
        ("growth", r"\b(?:gain|grow|growth|rise|profit|surge|increase|scale|record|up)\b"),
        ("money", r"\b(?:money|price|cost|coin|dollar|rupee|salary|revenue|invest|capital)\b"),
        ("idea", r"\b(?:idea|think|insight|learn|brain|light|discover|why|question|imagine)\b"),
        ("process", r"\b(?:process|system|step|workflow|machine|automate|pipeline|how)\b"),
        ("warning", r"\b(?:risk|danger|warn|mistake|loss|crash|avoid|problem|fail)\b"),
        ("data", r"\b(?:data|metric|chart|number|stat|measure|report)\b"),
    )
    for motif, pattern in rules:
        if re.search(pattern, value):
            return motif
    return "orbit"


def apply_motion_direction(
    scenes: list[dict[str, Any]],
    topic_kind: str,
    job_id: str,
    animated_budget: int = 2,
) -> list[dict[str, Any]]:
    """Guarantee the finished film contains authored animation.

    A language model reliably asks for footage and a headline card; it cannot
    know this studio also owns a character rig and a 3D product stage. This
    director pass converts a share of the middle scenes into genuinely animated
    shots, so every relevant production contains real motion design instead of
    a stack of stock clips with type over them. It is deterministic, so a re-run
    of the same job reproduces the same edit.
    """
    if not scenes:
        return scenes
    if topic_kind not in {"explainer", "technology", "commercial", "story", "general"}:
        return scenes
    if any(str(scene.get("type")) in ANIMATED_SCENE_TYPES for scene in scenes):
        for scene in scenes:
            if str(scene.get("type")) in CHARACTER_SCENE_TYPES:
                scene.setdefault("characterAction", "present")
                scene.setdefault("characterStyle", "toon")
                scene.setdefault("characterCount", 1)
                scene.setdefault("motif", _motif_for(str(scene.get("headline", ""))))
                scene["mediaMode"] = "graphic"
        return scenes

    convertible = {
        "editorial_montage", "process_diagram", "split_compare",
        "step_list", "cinema_hero", "data_viz",
    }
    candidates = [
        index
        for index, scene in enumerate(scenes)
        if 0 < index < len(scenes) - 1 and str(scene.get("type")) in convertible
    ]
    if not candidates:
        candidates = [index for index in range(1, max(1, len(scenes) - 1))]
    if not candidates:
        return scenes

    budget = max(1, min(animated_budget, len(scenes) // 3 or 1))
    chosen: list[int] = [candidates[len(candidates) // 2]]
    while len(chosen) < budget:
        remaining = [index for index in candidates if index not in chosen]
        if not remaining:
            break
        # Spread the animated beats rather than stacking them together.
        chosen.append(
            max(remaining, key=lambda index: min(abs(index - picked) for picked in chosen))
        )

    for order, index in enumerate(sorted(chosen)):
        scene = scenes[index]
        seed = _hash_int(job_id, index, scene.get("headline", ""))
        headline = str(scene.get("headline", ""))
        kicker = str(scene.get("kicker", ""))
        if topic_kind == "commercial" and order == 0 and len(scenes) >= 5:
            scene["type"] = "three_d_product"
            scene["visualTreatment"] = "product_stage"
            scene["mediaMode"] = "graphic"
            continue
        is_story = order % 2 == 1 or topic_kind in {"story", "explainer"}
        scene["type"] = "cartoon_story" if is_story else "character_explain"
        scene["visualTreatment"] = "walk_cycle" if is_story else "character_stage"
        scene["mediaMode"] = "graphic"
        motif = _motif_for(f"{headline} {kicker}")
        # The gesture should act on what is actually on screen: point at a growth
        # chart, think about an idea, present money. A random gesture read as a
        # character waving at nothing.
        scene["characterAction"] = {
            "growth": "point",
            "data": "point",
            "money": "present",
            "idea": "think",
            "process": "present",
            "warning": "point",
            "orbit": "present",
        }.get(motif, "present")
        scene["characterStyle"] = "stickman" if seed % 3 == 0 else "toon"
        scene["characterCount"] = 2 if is_story else 1
        scene["motif"] = motif
    return scenes


def assign_visual_language(
    scenes: list[dict[str, Any]],
    topic_kind: str,
    job_id: str,
    orientation: str = "vertical",
    avoid_treatments: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Give every scene an authored composition, camera grammar and transition.

    The language layer is deliberately separate from scene meaning: the AI still
    chooses what each shot depicts, while this director ensures the finished film
    does not become one repeated headline-card template.

    ``avoid_treatments`` carries the previous production's per-scene treatment
    sequence. When supplied, the director steps to a different treatment at the
    same position, so two consecutive reels cannot repeat one visual rotation.
    """
    if not scenes:
        return scenes

    previous_treatments = [
        str(item).strip() for item in (avoid_treatments or []) if str(item).strip()
    ]
    recent_treatments: list[str] = []
    recent_motions: list[str] = []
    previous_transition = ""
    for index, scene in enumerate(scenes):
        scene_type = str(scene.get("type", "editorial_montage"))
        options = _TYPE_TREATMENTS.get(scene_type, _GENERIC_TREATMENTS)
        if (
            scene_type in {"data_viz", "three_d_bars", "candlestick_chart"}
            and not scene.get("barValues")
            and not scene.get("statValue")
        ):
            # Never stage an empty chart. Without sourced numbers, use a
            # designed type beat instead of implying data that does not exist.
            options = (
                "kinetic_typography",
                "documentary_lower_third",
                "editorial_cover",
                "cinematic_side_caption",
            )
        seed = _hash_int(job_id, topic_kind, index, scene.get("headline", ""))
        requested = str(scene.get("visualTreatment", "")).strip()
        if requested not in VISUAL_TREATMENTS:
            requested = ""

        ranked = list(options)
        offset = seed % len(ranked)
        ranked = ranked[offset:] + ranked[:offset]
        ranked.extend(item for item in _GENERIC_TREATMENTS if item not in ranked)

        banned = set(recent_treatments[-2:])
        if index < len(previous_treatments):
            banned.add(previous_treatments[index])
        chosen = requested if requested and requested not in banned else next(
            (item for item in ranked if item not in banned),
            ranked[0],
        )
        if chosen in recent_treatments[-2:] or (
            index < len(previous_treatments)
            and chosen == previous_treatments[index]
        ):
            chosen = next(
                (item for item in ranked if item not in banned),
                chosen,
            )
        if index == 0 and chosen in _TYPE_ONLY_TREATMENTS:
            # The hook must show a real subject, not a full-frame type card.
            # This also protects against a storyboard that explicitly requests
            # kinetic_typography for scene one.
            chosen = next(
                (item for item in ranked
                 if item not in _TYPE_ONLY_TREATMENTS and item not in banned),
                "hero_full_bleed",
            )
        scene["visualTreatment"] = chosen
        recent_treatments.append(chosen)

        scene["shotSize"] = _shot_size(
            str(scene.get("visualQuery", "")), index, seed
        )
        scene["textSide"] = "right" if (seed + index) % 2 else "left"
        scene["captionStyle"] = _caption_style(chosen, topic_kind)

        # --- MOTION COORDINATION ---
        # Production signature provides subtle ambient motion only.
        # Per-scene cameraMotion takes primary responsibility.
        # We ensure cameraMotion diversity and prevent the signature
        # from overriding or conflicting with scene-level motion.
        
        current_motion = scene.get("cameraMotion")
        if current_motion not in CAMERA_MOTIONS:
            current_motion = ""
        
        # Build motion order seeded per production, but step past recently used
        motion_offset = seed % len(CAMERA_MOTIONS)
        motion_order = CAMERA_MOTIONS[motion_offset:] + CAMERA_MOTIONS[:motion_offset]
        
        if not current_motion or current_motion in recent_motions[-2:]:
            # Step past the last 2 used motions, but also ensure we don't pick
            # a motion that would conflict with the production signature's dominant motif
            forbidden = set(recent_motions[-2:])
            # If production signature has a dominant motif, avoid its primary direction
            sig_motif = str(scene.get("productionSignatureMotif", "")).lower()
            if sig_motif == "ticker_tape":
                forbidden.add("zoom_in")  # ticker + zoom creates overwhelming motion
            if sig_motif == "chart_animation":
                forbidden.add("pulse_rings")  # chart anim + pulse rings = too busy
            current_motion = next(
                (item for item in motion_order if item not in forbidden),
                motion_order[0],
            )
        scene["cameraMotion"] = current_motion
        recent_motions.append(current_motion)

        # CRITICAL: Also store the primary motif for this scene so the
        # ProductionSignature can coordinate (not conflict)
        scene["productionSignatureMotif"] = current_motion

        transition_offset = (seed // 7 + index) % len(TRANSITIONS)
        transition_order = TRANSITIONS[transition_offset:] + TRANSITIONS[:transition_offset]
        transition = next(
            (item for item in transition_order if item != previous_transition),
            transition_order[0],
        )
        scene["transitionStyle"] = transition
        previous_transition = transition

        # A landscape film benefits from side-by-side information; a portrait cut
        # should reserve vertical space and favour stacked / tall-safe compositions.
        scene["composition"] = (
            "widescreen" if orientation == "landscape" else "portrait"
        )
    return scenes
