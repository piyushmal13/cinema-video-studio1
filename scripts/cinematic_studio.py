"""Four final-cut production desks and the master final-cut competition.

Every film is planned by four senior finishing teams, each with a distinct
craft signature: product film, cinematic VFX, kinetic editorial and film colour.
Each desk proposes a complete per-scene direction (shot size, lens, lighting,
shadow style, colour grade, motion track, VFX pulse and sound layer). The
final-cut producer scores every proposal against the chosen format playbook,
picks the winning desk and blends specialist scenes where another desk is
stronger. All logic is deterministic, local and free.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


FINAL_CUT_DESKS: dict[str, dict[str, Any]] = {
    "apple_product_film": {
        "title": "Clean Product Film Desk",
        "signature": "Apple-keynote clarity: macro product beauty, soft gradient light, precise cursor action, confident negative space, silky push-ins and a clean final lockup.",
        "strengths": ("product_ad", "technology", "tutorial_series"),
        "palette": "clean neutral studio with one saturated brand accent and soft skylight gradients",
        "grade": "contrast=1.06:saturation=1.08:highlights=soft:shadowTint=cool",
        "shadows": "soft feathered contact shadows with gentle floor reflection and bright key light",
        "lighting": "bright soft key from upper left, cool fill, clean rim separation and protected highlight roll-off",
        "shadowDirection": "shadow falls down-right from the hero card; contact shadow tightens as the card lifts",
        "colorScience": "clean neutral whites, one saturated brand accent, gentle cool shadow tint, no crushed blacks",
        "motionEnergy": "smooth",
        "lenses": ("85mm macro", "50mm product portrait", "35mm hero wide", "100mm detail macro"),
        "shotSizes": ("macro detail", "hero medium", "wide establishing", "tight interface closeup", "end lockup"),
        "motionStyle": "smooth dolly push, precise parallax, eased cursor trace, zero camera shake",
        "typography": "clean geometric sans, tight tracking, one bold accent phrase, generous margins",
        "sound": "clean UI ticks, soft low swell on reveal, crisp logo chime",
        "vfx": ("lens_flare", "particle_bloom", "ui_highlight", "light_sweep", "diagram_build"),
        "transitions": ("cut", "push", "wipe", "dissolve"),
        "music": "minimal modern pulse with a clear build and clean resolve",
    },
    "cinematic_vfx_trailer": {
        "title": "Cinematic VFX Trailer Desk",
        "signature": "High-impact trailer craft: dramatic macro silhouettes, volumetric light, speed ramps, impact frames, glitch hits and a huge finale reveal.",
        "strengths": ("story_documentary", "news_highlight", "product_ad", "market_update"),
        "palette": "deep teal shadows, molten amber highlights, electric rim light",
        "grade": "contrast=1.14:saturation=1.16:highlights=warm:shadowTint=teal",
        "shadows": "hard dramatic rim light, deep shaped shadow falloff, atmospheric haze",
        "lighting": "low hard key from screen right, electric amber rim, volumetric haze and negative fill",
        "shadowDirection": "long dramatic shadow drags left across the frame on every impact beat",
        "colorScience": "deep teal shadows, molten amber highlights, electric rim light with controlled bloom",
        "motionEnergy": "high",
        "lenses": ("24mm anamorphic wide", "35mm low angle", "85mm compressed", "100mm macro"),
        "shotSizes": ("extreme wide", "low angle hero", "macro insert", "silhouette medium", "epic finale wide"),
        "motionStyle": "whip-pan transitions, speed ramp into impact, slow-motion hero drift, snap zoom",
        "typography": "bold condensed uppercase, impact flashes, one giant number or word",
        "sound": "low braams, riser into impact, reverse whoosh, sub boom, tight tail",
        "vfx": ("impact_flash", "speed_lines", "lens_flare", "type_glitch", "grid_surge", "particle_bloom"),
        "transitions": ("flash", "push", "wipe", "cut"),
        "music": "cinematic trailer build with drums, riser and decisive drop",
    },
    "kinetic_editorial": {
        "title": "Kinetic Editorial Desk",
        "signature": "High-retention social editor: rhythmic hard cuts, split screens, data callouts, kinetic type bursts, pattern interrupts every few seconds and clear captions.",
        "strengths": ("explainer", "news_highlight", "market_update", "tutorial_series"),
        "palette": "high-contrast editorial white, ink black and one electric accent",
        "grade": "contrast=1.09:saturation=1.03:sharpen=medium:shadowTint=neutral",
        "shadows": "crisp graphic drop shadows under type panels, flat clean background separation",
        "lighting": "even editorial key with bright negative space, crisp edge light and readable mid-tones",
        "shadowDirection": "hard short graphic shadow falls 8px down-right under each type panel and card",
        "colorScience": "editorial white, ink black, one electric accent; every word stays above 7:1 contrast",
        "motionEnergy": "high",
        "lenses": ("28mm editorial wide", "40mm reportage", "70mm detail", "24mm overhead"),
        "shotSizes": ("headline full frame", "split compare", "overhead layout", "tight detail", "recap card"),
        "motionStyle": "snap punch-in on the beat, masked wipes, speed ramp between facts, quick parallax",
        "typography": "heavy italic or condensed sans, keyword highlights, numbered step chips",
        "sound": "type ticks, whooshes on transitions, pulse hits on data, clean beat sync",
        "vfx": ("news_ticker", "data_focus", "step_counter", "split_mask", "type_glitch", "grid_surge"),
        "transitions": ("cut", "push", "wipe", "flash", "cut"),
        "music": "rhythmic editorial beat with clear section changes",
    },
    "film_documentary_color": {
        "title": "Filmic Colour & Shadow Desk",
        "signature": "Premium film finishing: natural skin tones, rich halation, deep shaped contrast, soft grain, motivated camera movement and restrained cinematic type.",
        "strengths": ("story_documentary", "travel", "explainer", "technology"),
        "palette": "warm skin tones, teal-green shadows, golden practical highlights",
        "grade": "contrast=1.07:saturation=1.02:highlights=warm:shadowTint=teal:grain=soft",
        "shadows": "soft window light, shaped falloff, gentle halation around practical lights",
        "lighting": "motivated warm window key from camera left, cool ambient fill, gentle halation on practicals",
        "shadowDirection": "soft shadow stretches away from the window; foreground objects stay separated from the wall",
        "colorScience": "warm skin tones, teal-green shadows, golden practical highlights and fine filmic grain",
        "motionEnergy": "measured",
        "lenses": ("24mm natural wide", "35mm documentary", "50mm portrait", "85mm compressed detail"),
        "shotSizes": ("wide establishing", "observational medium", "hands closeup", "macro texture", "quiet wide"),
        "motionStyle": "motivated handheld drift, slow dolly, subtle lens breathing, patient holds",
        "typography": "refined serif for chapter beats, restrained sans for supporting lines",
        "sound": "room tone, cloth foley, warm music bloom, natural ambient tail",
        "vfx": ("film_grain", "light_sweep", "lens_flare", "particle_bloom", "split_mask"),
        "transitions": ("dissolve", "cut", "dissolve", "push"),
        "music": "warm orchestral or ambient score with breathing room",
    },
}

_DESK_ORDER = (
    "apple_product_film",
    "cinematic_vfx_trailer",
    "kinetic_editorial",
    "film_documentary_color",
)

_PLAYBOOK_AFFINITY = {
    "news_highlight": {"kinetic_editorial": 10, "cinematic_vfx_trailer": 8, "film_documentary_color": 4, "apple_product_film": 2},
    "explainer": {"kinetic_editorial": 10, "film_documentary_color": 7, "apple_product_film": 6, "cinematic_vfx_trailer": 5},
    "product_ad": {"apple_product_film": 12, "kinetic_editorial": 7, "cinematic_vfx_trailer": 7, "film_documentary_color": 4},
    "tutorial_series": {"kinetic_editorial": 10, "apple_product_film": 8, "film_documentary_color": 5, "cinematic_vfx_trailer": 4},
    "market_update": {"kinetic_editorial": 10, "cinematic_vfx_trailer": 7, "film_documentary_color": 4, "apple_product_film": 3},
    "story_documentary": {"film_documentary_color": 12, "cinematic_vfx_trailer": 7, "kinetic_editorial": 5, "apple_product_film": 3},
    "travel": {"film_documentary_color": 12, "cinematic_vfx_trailer": 6, "apple_product_film": 4, "kinetic_editorial": 4},
    "technology": {"apple_product_film": 10, "cinematic_vfx_trailer": 9, "kinetic_editorial": 7, "film_documentary_color": 5},
}

_LENS_ANGLE = re.compile(r"\b(wide|closeup|close-up|macro|overhead|aerial|top[- ]down|silhouette|low[- ]angle|detail|pattern|establishing)\b", re.I)


def _hash(*parts: object) -> int:
    raw = "\0".join(str(part) for part in parts).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:8], 16)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _micro_beats(duration: float, seed: int, intensity: str = "high") -> list[dict[str, Any]]:
    """Create a precise sub-second action map for one scene."""
    duration = max(0.6, float(duration or 2.4))
    step_options = (0.72, 0.86, 1.04, 1.22) if intensity == "high" else (0.95, 1.15, 1.35, 1.55)
    beats: list[dict[str, Any]] = []
    at = 0.0
    index = 0
    events = ("light_pulse", "punch_in", "caption_pop", "speed_ramp", "shadow_shift", "particle_burst", "glitch_hit")
    while at < duration - 0.12:
        kind = events[(seed + index * 3) % len(events)]
        beats.append({
            "atSec": round(at, 2),
            "durationSec": round(min(0.32, step_options[index % len(step_options)] * 0.34), 2),
            "event": kind,
            "intensity": round(0.45 + ((seed >> index) % 5) * 0.11, 2),
            "onBeat": index == 0 or index % 3 == 0,
        })
        at += step_options[(seed + index) % len(step_options)]
        index += 1
    return beats[:10]


def _motion_track(scene: dict[str, Any], index: int, camera: str, focus_track: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a smooth start/end focus path for crop and camera motion."""
    if focus_track and isinstance(focus_track, dict) and focus_track.get("start") and focus_track.get("end"):
        start = focus_track["start"]
        end = focus_track["end"]
        confidence = float(focus_track.get("confidence", 0.8) or 0.8)
        source = str(focus_track.get("source", "saliency"))
    else:
        # Direction is derived from camera grammar so the crop never leaves frame.
        sx, sy, ex, ey = 0.5, 0.46, 0.5, 0.44
        if camera in {"pan_left"}:
            sx, ex = 0.6, 0.4
        elif camera in {"pan_right"}:
            sx, ex = 0.4, 0.6
        elif camera in {"tilt_up"}:
            sy, ey = 0.58, 0.38
        elif camera in {"tilt_down"}:
            sy, ey = 0.36, 0.56
        elif camera == "drift_diagonal":
            sx, sy, ex, ey = 0.42, 0.56, 0.58, 0.4
        elif camera == "zoom_in":
            sx, sy, ex, ey = 0.5, 0.48, 0.5, 0.44
        start = {"x": round(sx, 3), "y": round(sy, 3)}
        end = {"x": round(ex, 3), "y": round(ey, 3)}
        confidence = 0.62
        source = "camera_direction"
    return {
        "start": start,
        "end": end,
        "zoomStart": 1.04 if index % 2 == 0 else 1.08,
        "zoomEnd": 1.18 if index % 2 == 0 else 1.12,
        "confidence": round(_clamp(confidence), 2),
        "source": source,
        "smoothing": "easeInOutCubic",
        "trackedAtFps": 30,
    }


def propose_final_cut(
    desk_key: str,
    scenes: list[dict[str, Any]],
    playbook: dict[str, Any],
    brief: str = "",
    job_id: str = "",
) -> dict[str, Any]:
    """One finishing desk proposes a complete per-scene direction."""
    if desk_key not in FINAL_CUT_DESKS:
        raise KeyError(f"Unknown final-cut desk: {desk_key}")
    desk = FINAL_CUT_DESKS[desk_key]
    playbook_key = str(playbook.get("key", "explainer"))
    beat_roles = [beat.get("role") for beat in playbook.get("beats", [])] or []
    directions: list[dict[str, Any]] = []
    for index, scene in enumerate(scenes):
        seed = _hash(job_id, desk_key, index, scene.get("headline", ""))
        current_camera = str(scene.get("cameraMotion", "zoom_in") or "zoom_in")
        query = str(scene.get("visualQuery", "") or "")
        angle = _LENS_ANGLE.search(query)
        shot_size = desk["shotSizes"][(seed + index) % len(desk["shotSizes"])]
        if angle and angle.group(1).casefold() in {"macro", "close-up", "closeup", "detail"}:
            shot_size = "macro detail"
        elif angle and angle.group(1).casefold() in {"wide", "establishing", "aerial"}:
            shot_size = "wide establishing"
        story_role = str(scene.get("storyRole", "") or (beat_roles[index % len(beat_roles)] if beat_roles else "beat"))
        duration = float(scene.get("endSec", 0) or 0) - float(scene.get("startSec", 0) or 0)
        if duration <= 0:
            duration = 2.6
        vfx_pool = list(desk["vfx"])
        vfx_cue = vfx_pool[(seed + index) % len(vfx_pool)]
        if story_role in {"hook", "news_hook", "question_hook", "pain", "episode_promise", "market_hook", "cold_open", "arrival_hook", "claim_hook"}:
            vfx_cue = "impact_flash" if desk_key == "cinematic_vfx_trailer" else vfx_cue
        elif story_role in {"cta", "recap", "takeaway", "next_day", "invitation", "theme", "recap"}:
            vfx_cue = "lens_flare" if desk_key in {"apple_product_film", "film_documentary_color"} else vfx_cue
        track = _motion_track(scene, index, current_camera)
        directions.append({
            "sceneIndex": index,
            "desk": desk_key,
            "storyRole": story_role,
            "shotSize": shot_size,
            "lens": desk["lenses"][(seed + index) % len(desk["lenses"])],
            "lighting": desk["lighting"],
            "shadowStyle": desk["shadows"],
            "shadowDirection": desk["shadowDirection"],
            "colorGrade": desk["grade"],
            "colorScience": desk["colorScience"],
            "palette": desk["palette"],
            "cameraMotion": current_camera,
            "motionStyle": desk["motionStyle"],
            "transitionStyle": desk["transitions"][(seed + index) % len(desk["transitions"])] if index > 0 else "cut",
            "vfxCue": vfx_cue,
            "typography": desk["typography"],
            "sfxLayer": desk["sound"],
            "musicDynamics": desk["music"],
            "motionTrack": track,
            "cropPlan": {
                "subject": shot_size,
                "focusStart": track["start"],
                "focusEnd": track["end"],
                "safeArea": "keep title and workflow labels inside the central 86% of frame",
            },
            "microBeats": _micro_beats(duration, seed, "high" if desk_key in {"cinematic_vfx_trailer", "kinetic_editorial"} else "medium"),
            "shadowIntensity": round(0.32 + (seed % 4) * 0.08, 2),
        })
    affinity = _PLAYBOOK_AFFINITY.get(playbook_key, {})
    rubric = _score_directions(desk_key, directions, playbook_key, brief, affinity)
    score = float(rubric["total"])
    critique = _critique_proposal(desk_key, directions, playbook_key, rubric)
    return {
        "desk": desk_key,
        "title": desk["title"],
        "signature": desk["signature"],
        "score": round(score, 1),
        "rubric": rubric,
        "critique": critique,
        "strengths": list(desk["strengths"]),
        "directions": directions,
        "directionCount": len(directions),
        "uniqueShotSizes": len({item["shotSize"] for item in directions}),
    }


def _score_directions(
    desk_key: str,
    directions: list[dict[str, Any]],
    playbook_key: str,
    brief: str,
    affinity: dict[str, int],
) -> dict[str, Any]:
    """Visible rubric: every point has a craft reason and a bounded cap."""
    low = brief.casefold()
    components: dict[str, float] = {}
    components["playbookAffinity"] = round(float(affinity.get(desk_key, 5)) * 4, 1)
    shot_sizes = {item["shotSize"] for item in directions}
    components["shotVariety"] = round(len(shot_sizes) * 2.2, 1)
    transitions = [item.get("transitionStyle") for item in directions[1:]]
    components["transitionVariety"] = round(min(8.0, len(set(transitions)) * 1.4), 1)
    events = {
        beat.get("event")
        for item in directions
        for beat in item.get("microBeats", [])
        if isinstance(beat, dict)
    }
    components["motionBeatVariety"] = round(min(8.0, len(events) * 1.1), 1)
    cues = [item.get("vfxCue") for item in directions]
    components["vfxRelevance"] = round(min(9.0, len(set(cues)) * 2.0), 1)
    roles = {str(item.get("storyRole", "")) for item in directions}
    role_fit = 0.0
    if roles & {"feature_proof", "feature_proof_1", "feature_proof_2", "proof", "key_detail", "demo"}:
        role_fit += 5.0 if desk_key == "apple_product_film" else 1.0
    if roles & {"news_hook", "market_hook", "headline_proof", "hook", "pain"}:
        role_fit += 3.0 if desk_key == "kinetic_editorial" else 1.0
    if roles & {"climax", "impact", "finale", "turning_point"}:
        role_fit += 4.0 if desk_key == "cinematic_vfx_trailer" else 1.0
    if roles & {"human_moment", "theme", "emotional_peak", "resolution", "cold_open"}:
        role_fit += 3.0 if desk_key == "film_documentary_color" else 1.0
    components["roleFit"] = round(min(10.0, role_fit), 1)
    components["briefTone"] = 0.0
    if any(word in low for word in ("cinematic", "film", "apple", "premium")):
        components["briefTone"] += 4.0 if desk_key in {"apple_product_film", "cinematic_vfx_trailer", "film_documentary_color"} else 1.0
    if any(word in low for word in ("news", "explain", "tutorial", "viral", "reel")):
        components["briefTone"] += 3.0 if desk_key == "kinetic_editorial" else 1.0
    components["briefTone"] = round(components["briefTone"], 1)
    # Repetition penalty: repeated VFX and transition cues flatten the edit.
    adjacent_cues = sum(left == right for left, right in zip(cues, cues[1:]))
    adjacent_transitions = sum(left == right for left, right in zip(transitions, transitions[1:]))
    components["repetitionPenalty"] = round(-min(6.0, adjacent_cues * 1.5 + adjacent_transitions * 0.8), 1)
    total = round(sum(components.values()), 1)
    return {
        "components": components,
        "total": max(0.0, total),
        "rules": "playbook affinity + shot/transition/motion variety + VFX relevance + role fit + brief tone - repetition",
    }


def _critique_proposal(
    desk_key: str,
    directions: list[dict[str, Any]],
    playbook_key: str,
    rubric: dict[str, Any],
) -> dict[str, Any]:
    components = rubric.get("components", {})
    strengths: list[str] = []
    risks: list[str] = []
    if components.get("playbookAffinity", 0) >= 32:
        strengths.append(f"strong fit for the {playbook_key} playbook")
    if components.get("shotVariety", 0) >= 6:
        strengths.append("varied shot scale across the cut")
    if components.get("vfxRelevance", 0) >= 6:
        strengths.append("distinct VFX cue per beat")
    if components.get("roleFit", 0) >= 5:
        strengths.append("specialist role craft matches the proof beats")
    if not directions:
        risks.append("no scenes to direct")
    if components.get("repetitionPenalty", 0) < 0:
        risks.append("adjacent cues repeat; add a pattern interrupt")
    if components.get("transitionVariety", 0) < 2:
        risks.append("transitions are too uniform")
    if components.get("motionBeatVariety", 0) < 4:
        risks.append("micro-beats lack variety")
    if not strengths:
        strengths.append("complete per-scene direction with lighting, shadow and motion data")
    return {
        "verdict": "strong" if rubric.get("total", 0) >= 60 else "competitive" if rubric.get("total", 0) >= 45 else "weak",
        "strengths": strengths[:4],
        "risks": risks[:4],
        "summary": f"{desk_key}: {rubric.get('total', 0)} pts. " + "; ".join(strengths[:2] or risks[:2]),
    }


def select_final_cut(
    proposals: dict[str, dict[str, Any]],
    playbook: dict[str, Any],
    scenes: list[dict[str, Any]],
    brief: str = "",
    job_id: str = "",
) -> dict[str, Any]:
    """Master final-cut producer scores proposals and merges the best direction."""
    playbook_key = str(playbook.get("key", "explainer"))
    affinity = _PLAYBOOK_AFFINITY.get(playbook_key, {})
    ranked = sorted(
        proposals.values(),
        key=lambda item: (-float(item.get("score", 0)), -affinity.get(item.get("desk", ""), 0), item.get("desk", "")),
    )
    if not ranked:
        raise ValueError("No final-cut proposal available")
    winner = ranked[0]
    runner_up = ranked[1] if len(ranked) > 1 else winner
    selected_directions: list[dict[str, Any]] = []
    blends: list[dict[str, Any]] = []
    by_desk = {item["desk"]: item for item in ranked}
    for index, direction in enumerate(winner.get("directions", [])):
        chosen = dict(direction)
        role = str(chosen.get("storyRole", ""))
        # Specialist scene pick: use the strongest specialist desk for closeup
        # proof beats when it differs from the winning desk.
        if role in {"feature_proof", "feature_proof_1", "feature_proof_2", "proof", "key_detail", "demo"} and "apple_product_film" in by_desk and winner["desk"] != "apple_product_film":
            alt = next((d for d in by_desk["apple_product_film"]["directions"] if d.get("sceneIndex") == index), None)
            if alt:
                chosen = {**alt, "primaryDesk": winner["desk"], "blendReason": "specialist product macro proof"}
                blends.append({"sceneIndex": index, "desk": "apple_product_film", "reason": "specialist product macro proof"})
        elif role in {"news_hook", "market_hook", "headline_proof"} and "kinetic_editorial" in by_desk and winner["desk"] != "kinetic_editorial":
            alt = next((d for d in by_desk["kinetic_editorial"]["directions"] if d.get("sceneIndex") == index), None)
            if alt:
                chosen = {**alt, "primaryDesk": winner["desk"], "blendReason": "specialist kinetic news treatment"}
                blends.append({"sceneIndex": index, "desk": "kinetic_editorial", "reason": "specialist kinetic news treatment"})
        elif role in {"cold_open", "turning_point", "theme", "emotional_peak", "human_moment", "resolution"} and "film_documentary_color" in by_desk and winner["desk"] != "film_documentary_color":
            alt = next((d for d in by_desk["film_documentary_color"]["directions"] if d.get("sceneIndex") == index), None)
            if alt:
                chosen = {**alt, "primaryDesk": winner["desk"], "blendReason": "specialist film colour treatment"}
                blends.append({"sceneIndex": index, "desk": "film_documentary_color", "reason": "specialist film colour treatment"})
        elif role in {"climax", "impact", "finale", "epic_finale", "tension"} and "cinematic_vfx_trailer" in by_desk and winner["desk"] != "cinematic_vfx_trailer":
            alt = next((d for d in by_desk["cinematic_vfx_trailer"]["directions"] if d.get("sceneIndex") == index), None)
            if alt:
                chosen = {**alt, "primaryDesk": winner["desk"], "blendReason": "specialist trailer impact treatment"}
                blends.append({"sceneIndex": index, "desk": "cinematic_vfx_trailer", "reason": "specialist trailer impact treatment"})
        chosen["primaryDesk"] = winner["desk"]
        selected_directions.append(chosen)
    return {
        "schema_version": 1,
        "jobId": job_id,
        "playbook": playbook_key,
        "winner": winner["desk"],
        "winnerTitle": winner["title"],
        "winnerScore": winner["score"],
        "runnerUp": runner_up["desk"],
        "desks": [
            {
                "desk": item["desk"], "title": item["title"], "score": item["score"],
                "signature": item["signature"], "rubric": item.get("rubric", {}),
                "critique": item.get("critique", {}),
            }
            for item in ranked
        ],
        "blends": blends,
        "directions": selected_directions,
        "selectionRationale": (
            f"{winner['title']} won on {winner.get('rubric', {}).get('rules', 'craft rubric')}; "
            f"runner-up {runner_up['title']}. Specialist desks supplied {len(blends)} scene(s)."
        ),
        "craftRubric": winner.get("rubric", {}),
        "matchRules": "score = playbook affinity + shot/transition/motion variety + VFX relevance + role fit + brief tone - repetition; specialist desks supply proof/closeup/impact beats",
    }


def apply_selected_cut(scenes: list[dict[str, Any]], cut: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Attach the selected final-cut direction to every scene."""
    directions = {int(item.get("sceneIndex", index)): item for index, item in enumerate(cut.get("directions", []))}
    for index, scene in enumerate(scenes):
        direction = directions.get(index)
        if not direction:
            continue
        scene["finalCut"] = direction
        # The winning direction upgrades the render inputs too.
        scene["vfxCue"] = direction.get("vfxCue") or scene.get("vfxCue")
        scene["cameraMotion"] = direction.get("cameraMotion") or scene.get("cameraMotion")
        if direction.get("transitionStyle") and index > 0:
            scene["transitionStyle"] = direction["transitionStyle"]
        scene["shotSize"] = direction.get("shotSize", scene.get("shotSize", ""))
        scene["lens"] = direction.get("lens", scene.get("lens", ""))
        scene["lighting"] = direction.get("lighting", scene.get("lighting", ""))
        effects = list(scene.get("effects") or [])
        for cue in (direction.get("vfxCue"), str(cut.get("winner", ""))):
            if cue and cue not in effects:
                effects.append(cue)
        scene["effects"] = effects[:10]
        scene.setdefault("finalCutSummary", {
            "desk": direction.get("desk"),
            "shotSize": direction.get("shotSize"),
            "lens": direction.get("lens"),
            "grade": direction.get("colorGrade"),
        })
    cut = dict(cut)
    cut["sceneCount"] = len(scenes)
    return scenes, cut


def update_motion_track(scene: dict[str, Any], focus_track: dict[str, Any] | None) -> None:
    """Replace the direction-based focus path with a measured saliency path."""
    if not focus_track or "finalCut" not in scene:
        return
    index = int(scene.get("sceneIndex", 0) or 0)
    scene["finalCut"]["motionTrack"] = _motion_track(
        scene, index, str(scene.get("cameraMotion", "zoom_in")), focus_track
    )


def build_edit_timeline(scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten every scene's micro-beats into one per-second editing timeline."""
    timeline: list[dict[str, Any]] = []
    for index, scene in enumerate(scenes):
        cut = scene.get("finalCut") or {}
        start = float(scene.get("startSec", 0.0) or 0.0)
        end = float(scene.get("endSec", start + 2.0) or start + 2.0)
        beats = cut.get("microBeats") or []
        if not beats:
            beats = [{"atSec": 0.0, "event": "punch_in", "intensity": 0.5, "durationSec": 0.2}]
        for beat in beats:
            at = round(start + float(beat.get("atSec", 0.0) or 0.0), 2)
            if at >= end - 0.05:
                continue
            timeline.append({
                "sceneIndex": index,
                "atSec": at,
                "event": beat.get("event", "light_pulse"),
                "intensity": beat.get("intensity", 0.5),
                "durationSec": beat.get("durationSec", 0.2),
                "desk": cut.get("desk", ""),
                "storyRole": scene.get("storyRole", ""),
                "vfxCue": cut.get("vfxCue", scene.get("vfxCue", "")),
                "transitionStyle": scene.get("transitionStyle", "cut"),
            })
    timeline.sort(key=lambda item: item["atSec"])
    # Per-second index for quick inspection.
    seconds: dict[str, list[dict[str, Any]]] = {}
    for item in timeline:
        key = str(int(item["atSec"]))
        seconds.setdefault(key, []).append(item)
    return timeline


def write_final_cut_report(path: str | Path, cut: dict[str, Any], timeline: list[dict[str, Any]] | None = None) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(cut)
    if timeline is not None:
        payload["editTimeline"] = timeline
    payload["timelineEventCount"] = len(timeline or [])
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return target
