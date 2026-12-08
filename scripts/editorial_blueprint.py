"""Genre-aware editorial and sound blueprint for the master director.

The blueprint is a planning contract: it gives the storyboard model precise,
non-copying direction for rhythm, graphics, transitions and sound. It does not
pretend those cues have rendered until the final MP4 is inspected.
"""
from __future__ import annotations

import re
from typing import Any


_PROFILES = {
    "product": {
        "grammar": "problem → interface proof → progressive system reveal → objection/reassurance → one CTA",
        "visual_language": "real product UI, layered panels, cursor choreography, focus pulls, kinetic type",
        "motion": ("panel_stack", "cursor_trace", "focus_pull", "feature_grid", "clean_lockup"),
        "graphics": ("interface_callout", "connected_nodes", "feature_tile", "proof_label"),
        "sound": ("low_impact", "ui_tick", "riser", "soft_hit", "logo_chime"),
        "cut": "cut on the narrated noun or interface action; hold proof long enough to read",
    },
    "market": {
        "grammar": "market-moving hook → verified data point → cause → consequence → risk/context",
        "visual_language": "real market footage, sourced charts, data labels, editorial maps and restrained ticker motion",
        "motion": ("ticker_reveal", "chart_draw", "macro_cutaway", "data_focus", "quiet_hold"),
        "graphics": ("source_label", "chart_annotation", "number_callout", "risk_marker"),
        "sound": ("tight_pulse", "tick", "low_hit", "transition_whoosh", "quiet_tail"),
        "cut": "cut on verified data changes and spoken causal turns; never fabricate a chart",
    },
    "documentary": {
        "grammar": "human moment → context → observed detail → turning point → earned resolution",
        "visual_language": "observational footage, natural light, motivated camera movement, restrained typography",
        "motion": ("observational_hold", "handheld_follow", "macro_detail", "reveal", "emotional_release"),
        "graphics": ("chapter_marker", "location_tag", "archival_caption", "minimal_quote"),
        "sound": ("room_tone", "cloth_or_foley", "music_bloom", "subtle_transition", "natural_tail"),
        "cut": "protect emotional pauses; use motivated cuts and J/L-cuts instead of constant impacts",
    },
    "explainer": {
        "grammar": "contradiction → mechanism → visual demonstration → implication → takeaway",
        "visual_language": "live-action evidence plus explanatory diagrams, kinetic typography and stepwise reveals",
        "motion": ("type_burst", "diagram_build", "macro_cutaway", "split_reveal", "takeaway_hold"),
        "graphics": ("kinetic_keyword", "process_diagram", "comparison_panel", "source_note"),
        "sound": ("short_pulse", "type_tick", "diagram_click", "transition_whoosh", "resolved_hit"),
        "cut": "each cut must add a new fact, scale, angle or information layer",
    },
    "general": {
        "grammar": "specific hook → discovery → escalation → payoff → clean ending",
        "visual_language": "subject-led editorial footage, varied shot scale and purposeful graphic accents",
        "motion": ("cold_open", "push_in", "detail_cut", "pattern_interrupt", "payoff_hold"),
        "graphics": ("single_keyword", "editorial_label", "visual_annotation", "end_card"),
        "sound": ("texture", "soft_tick", "impact", "air_whoosh", "natural_tail"),
        "cut": "vary shot scale and pace; avoid repeated transitions and decorative motion without meaning",
    },
}


def _profile(identity: Any, brief: str, viral_plan: Any) -> tuple[str, dict[str, Any]]:
    kind = str(getattr(identity, "topic_kind", "") or "").casefold()
    archetype = str(getattr(viral_plan, "archetype", "") or "").casefold()
    text = f"{kind} {archetype} {brief}".casefold()
    if kind == "commercial" or any(x in text for x in ("saas", "software platform", "brokerage crm", "product demo")):
        return "product", _PROFILES["product"]
    if kind == "market_update" or any(x in text for x in ("forex", "market update", "gold price", "bitcoin", "economic calendar")):
        return "market", _PROFILES["market"]
    if kind == "story" or any(x in text for x in ("documentary", "human story", "profile film", "real person")):
        return "documentary", _PROFILES["documentary"]
    if kind in {"explainer", "technology"} or "explainer" in archetype:
        return "explainer", _PROFILES["explainer"]
    return "general", _PROFILES["general"]


def build_editorial_blueprint(
    brief: str, identity: Any, viral_plan: Any, scene_count: int
) -> dict[str, Any]:
    """Create a deterministic, genre-specific cut, graphics and audio score."""
    count = max(1, min(int(scene_count or 1), 40))
    genre, profile = _profile(identity, brief, viral_plan)
    roles = {
        "product": ("pain", "fragmented_proof", "progressive_reveal", "feature_proof", "objection", "reassurance", "cta"),
        "market": ("hook", "data", "cause", "consequence", "context", "risk", "takeaway"),
        "documentary": ("human_moment", "context", "observation", "detail", "turning_point", "resolution", "afterglow"),
        "explainer": ("contradiction", "mechanism", "demonstration", "deeper_layer", "implication", "takeaway", "loop"),
        "general": ("hook", "discovery", "build", "pattern_interrupt", "payoff", "resolution", "loop"),
    }[genre]
    beats = []
    for index in range(count):
        progress = index / max(1, count - 1)
        role = roles[min(len(roles) - 1, round(progress * (len(roles) - 1)))]
        sfx_roles = {
            "pain", "progressive_reveal", "feature_proof", "cta",
            "hook", "data", "consequence", "takeaway",
            "human_moment", "turning_point", "demonstration",
            "contradiction", "pattern_interrupt", "payoff",
        }
        beats.append({
            "sceneIndex": index,
            "storyRole": role,
            "motionCue": profile["motion"][index % len(profile["motion"])],
            "graphicCue": profile["graphics"][index % len(profile["graphics"])],
            "soundCue": profile["sound"][index % len(profile["sound"])],
            "sfxRequired": role in sfx_roles,
            "cutRule": profile["cut"],
            "transitionPolicy": "motivated_cut; reserve designed transition for story turn",
            "typographyPolicy": "reveal in phrase-sized units; emphasize one semantic word; preserve safe margins",
            "proofRequirement": "visual must substantiate the spoken line or intentionally create an emotional pause",
        })
    reference_dna = {
        "sourceStudy": "Tech2Broker product-film reference; transfer craft mechanics, never protected brand expression",
        "visualRhythm": "alternate bold statement beats, layered proof, compact feature bursts and readable holds; avoid uniform scene lengths",
        "graphicChoreography": [
            "introduce interface or evidence panels in the same order the narration names them",
            "stagger panel entrances with distinct scale and depth; settle into a legible composition",
            "use a cursor, focus ring, mask or highlight only to guide attention to real evidence",
            "build a multi-panel system view, then resolve it into one coherent hero frame",
        ],
        "kineticTypography": "reveal phrase-sized units on spoken emphasis; use one semantic hero word; never turn the full narration into a paragraph card",
        "transitionGrammar": "use motivated directional pushes, match cuts, masked reveals and scale transitions; reserve a clean hard cut for a new idea",
        "soundGrammar": "pair subtle UI ticks with interface actions, a restrained low impact with the main reveal, and a short riser with transformation; never hit every cut",
        "humanVoice": "write for a person speaking to another person: varied sentence length, breath-sized phrases, contractions where natural, deliberate pauses and emphasis; do not read brochure copy",
        "genreAdaptation": "use UI/panel choreography for software and product films; translate the same progressive-reveal principle into evidence, objects or human moments for other genres",
    }
    return {
        "schemaVersion": 2,
        "genre": genre,
        "learnedReferenceDna": reference_dna,
        "storyGrammar": profile["grammar"],
        "visualLanguage": profile["visual_language"],
        "editPrinciples": [
            "progressive disclosure: reveal only the information needed for the current beat",
            "change at least one meaningful visual variable per cut: subject, scale, angle, focus, graphic layer or pace",
            "use fast micro-cuts only when the idea supports them; insert readable proof holds",
            "stagger layered panels and graphic elements in narration order, then resolve them into a clear composition",
            "use motion to direct attention and reveal meaning, not as decorative movement",
            "write and perform narration as human speech with breath, emphasis and natural pauses",
            "never add a graphic, transition, sound hit or camera move without a narrative reason",
            "do not reuse the reference brand, wording, logo, UI, footage, exact palette or shot sequence",
        ],
        "audioMix": {
            "voicePriority": "foreground, intelligible and naturally paced",
            "musicDucking": "automate music down under every spoken phrase; recover only in intentional gaps",
            "sfxPolicy": "sync accents to authored visual events, not every cut; avoid stacking impacts",
            "targetIntegratedLufs": -14,
            "truePeakCeilingDbtp": -1.5,
            "ending": "allow music and room tone to resolve; do not hard-truncate the final syllable",
            "verification": "measure final mix loudness and true peak; inspect speech/music balance and semantic scene sync",
        },
        "beats": beats,
    }


def editorial_blueprint_instruction(blueprint: dict[str, Any]) -> str:
    """Compact, prompt-ready production contract."""
    return "EDITORIAL + SOUND SCORE (genre-specific; follow unless evidence requires a change):\n" + str(blueprint)
