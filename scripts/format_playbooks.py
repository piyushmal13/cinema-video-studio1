"""Content format brainstorm trees for the Cinema AI production house.

Each tree is a complete, reproducible directing playbook for one video format:
story beats, hook rules, visual grammar, VFX cues, sound cues, camera cycle,
typography, voice direction and negative rules. The storyboard model receives
the chosen playbook as a production contract, and the Remotion renderer uses
the same cue names for its VFX layer.

This module is deterministic and 100% local. It never calls a paid service.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


PLAYBOOKS: dict[str, dict[str, Any]] = {
    "news_highlight": {
        "title": "News Highlight Flash",
        "summary": "Fast, high-trust news reel that makes one headline impossible to miss and explains why it matters.",
        "audience": "viewers who need the verified headline, the key number and the consequence in under 30 seconds",
        "hookFormulas": (
            "Name the single biggest change in the first 1.5 seconds.",
            "Open on the number or named event that changed today, then say what it means.",
            "Start with the consequence for the viewer before the background.",
        ),
        "beats": (
            ("news_hook", "Breaking Hook", "State the single verified change with urgency and zero hype.", "full-bleed news photo or wire shot with headline bar", "impact_flash", "boom"),
            ("headline_proof", "Headline Proof", "Show the source, timestamp or document that proves the headline.", "wire photo, document crop or verified data card", "news_ticker", "pulse"),
            ("context", "Context", "Give the minimum background a first-time viewer needs.", "map, timeline or location footage", "light_sweep", "whoosh"),
            ("key_detail", "Key Detail", "Explain the one number, quote or mechanism that drives the story.", "data callout or macro detail shot", "data_focus", "pulse"),
            ("impact", "Who Is Affected", "Make the practical consequence concrete for the audience.", "real people, street or market reaction shot", "speed_lines", "whoosh"),
            ("caveat", "Verification & Caveat", "State what is confirmed, what is still unknown and avoid speculation.", "source card, official statement or records", "grid_surge", "pulse"),
            ("takeaway", "Takeaway", "Close with one sentence the viewer can repeat and a clean end card.", "branded end frame with source line", "lens_flare", "boom"),
        ),
        "typography": {
            "display": "condensed uppercase sans with a bold accent keyword",
            "kicker": "BREAKING / CONFIRMED / WATCH labels",
            "weights": "900 display, 700 labels, 400 subline",
            "rules": "Headline at most 5 words; put the source in a lower strip.",
        },
        "palette": "signal red, electric white, ink navy, one rare electric cyan accent",
        "cameraCycle": ("zoom_in", "pan_right", "dolly_push", "tilt_up", "zoom_in", "pan_left", "drift_diagonal"),
        "transitionCycle": ("cut", "push", "flash", "cut", "wipe", "cut", "dissolve"),
        "vfxStack": ("impact_flash", "news_ticker", "data_focus", "speed_lines", "light_sweep"),
        "soundCues": "tight news pulse, low impact on the headline, tick on data, clean whoosh on context shifts; no constant noise bed",
        "voice": {"tone": "confident newsroom anchor", "pace": "brisk but clear, 2.8-3.2 words per second", "emphasis": "verb and number", "pause": "micro-pause before the consequence"},
        "retentionRules": (
            "First frame carries the headline and motion; never open on a slow logo.",
            "Every 3-4 seconds introduce a new fact, number or affected group.",
            "Keep pictures matched to the exact spoken claim; label stock footage as file footage when needed.",
        ),
        "negativeRules": (
            "No unverified numbers, causes, quotes or predictions.",
            "No panic words, fake urgency sirens or invented eyewitness claims.",
        ),
        "captionStyle": "ticker",
    },
    "explainer": {
        "title": "Deep Explainer",
        "summary": "A clear visual explanation that starts from a question and builds one mechanism step at a time.",
        "audience": "curious viewers who have heard the term but cannot yet explain how it works",
        "hookFormulas": (
            "Ask the exact question the viewer is afraid to ask.",
            "Show a surprising result first, then promise the hidden mechanism.",
            "Name a common belief and say it misses one link.",
        ),
        "beats": (
            ("question_hook", "Question Hook", "Ask the sharp question the viewer already has.", "real subject shot or bold question typography", "type_glitch", "whoosh"),
            ("misconception", "What People Miss", "Show the common but incomplete mental model.", "before-state footage or simple comparison", "split_mask", "pulse"),
            ("step_one", "Mechanism Step 1", "Explain the first cause in plain words.", "labelled diagram over real footage", "diagram_build", "pulse"),
            ("step_two", "Mechanism Step 2", "Connect the second cause to the first.", "process closeup with animated flow line", "grid_surge", "whoosh"),
            ("proof", "Evidence", "Show the concrete example that proves the mechanism.", "real demonstration, data or sourced example", "data_focus", "boom"),
            ("implication", "Why It Matters", "Translate the mechanism into one everyday consequence.", "real-world consequence shot", "light_sweep", "whoosh"),
            ("recap", "One-Line Recap", "Restate the mechanism in one memorable sentence.", "clean recap card or hero return shot", "particle_bloom", "pulse"),
        ),
        "typography": {
            "display": "bold geometric sans with one highlighted keyword",
            "kicker": "numbered STEP 01 / STEP 02 labels",
            "weights": "800 display, 700 step labels, 500 body",
            "rules": "One idea per card; diagram labels at most 3 words each.",
        },
        "palette": "deep indigo, warm cream, vivid coral and mint semantic accents",
        "cameraCycle": ("dolly_push", "pan_right", "zoom_in", "tilt_down", "drift_diagonal", "zoom_out", "pan_left"),
        "transitionCycle": ("wipe", "dissolve", "cut", "push", "cut", "dissolve", "cut"),
        "vfxStack": ("diagram_build", "type_glitch", "grid_surge", "data_focus", "particle_bloom"),
        "soundCues": "short type ticks on each step, soft click when a diagram link appears, one clean impact on the proof",
        "voice": {"tone": "friendly expert teacher", "pace": "measured, 2.4-2.8 words per second", "emphasis": "key noun and action verb", "pause": "short breath after each mechanism step"},
        "retentionRules": (
            "Promise the answer in the hook and reveal it only in the final third.",
            "Each step adds one new visual layer; never repeat an earlier diagram unchanged.",
            "Use a concrete object or example in every abstract beat.",
        ),
        "negativeRules": (
            "No jargon without a plain-language translation.",
            "No decorative 3D shapes that do not explain the mechanism.",
        ),
        "captionStyle": "karaoke",
    },
    "product_ad": {
        "title": "Product Advertisement Film",
        "summary": "A high-converting product film that shows the pain, proves the product, answers one objection and lands one CTA.",
        "audience": "the specific buyer deciding if this product solves their daily problem",
        "hookFormulas": (
            "Open on the exact annoying workflow the product removes.",
            "Show the mess before the magic in the first two seconds.",
            "Start with the outcome the product delivers, then show how.",
        ),
        "beats": (
            ("pain", "Pain", "Show the real friction point the user feels every day.", "operator hands, messy tabs or manual work", "impact_flash", "boom"),
            ("old_way", "Broken Old Way", "Show why the old workaround fails.", "split screen or repeated manual steps", "speed_lines", "whoosh"),
            ("reveal", "Product Reveal", "Reveal the product as one clean connected surface.", "hero product interface or product closeup", "lens_flare", "boom"),
            ("feature_proof_1", "Feature Proof 1", "Show one verified feature doing its real job.", "cursor or finger action on the exact control", "ui_highlight", "pulse"),
            ("feature_proof_2", "Feature Proof 2", "Show a second verified feature that completes the workflow.", "macro interface detail with callout", "data_focus", "pulse"),
            ("objection", "Objection Answer", "Resolve the biggest practical doubt with visual proof.", "comparison or simple setup shot", "split_mask", "whoosh"),
            ("cta", "Call To Action", "Show one decisive next step and the brand lockup.", "clean branded end frame with one CTA", "particle_bloom", "boom"),
        ),
        "typography": {
            "display": "premium modern sans with tight tracking and one accent phrase",
            "kicker": "PROBLEM / SOLUTION / RESULT micro labels",
            "weights": "900 hero, 700 UI callouts, 500 supporting line",
            "rules": "On-screen copy shorter than narration; one CTA only; no paragraph blocks.",
        },
        "palette": "product-led palette with supplied brand colour as accent; avoid an all-dark template",
        "cameraCycle": ("zoom_in", "dolly_push", "pan_right", "zoom_in", "tilt_up", "pan_left", "zoom_out"),
        "transitionCycle": ("cut", "push", "wipe", "cut", "flash", "push", "dissolve"),
        "vfxStack": ("ui_highlight", "lens_flare", "speed_lines", "particle_bloom", "impact_flash"),
        "soundCues": "subtle UI tick on each verified interaction, low impact on the reveal, soft riser into the CTA",
        "voice": {"tone": "calm confident product guide", "pace": "2.5-2.9 words per second", "emphasis": "outcome word and product name", "pause": "clean beat before the CTA"},
        "retentionRules": (
            "Product must appear before the 40% mark and stay visually dominant in proof beats.",
            "Every feature mention must be supported by an actual visual action.",
            "Final frame holds the brand name and one CTA long enough to read.",
        ),
        "negativeRules": (
            "Never invent features, customers, metrics, awards or integrations.",
            "Never claim guaranteed income, virality or results.",
        ),
        "captionStyle": "minimal",
    },
    "tutorial_series": {
        "title": "Day-Wise Tutorial Series",
        "summary": "A step-by-step lesson episode (for example Forex Day 1) that teaches one practice session and teases the next day.",
        "audience": "beginners following a structured series who want one actionable lesson per episode",
        "hookFormulas": (
            "Open with the exact skill the viewer will perform by the end of this episode.",
            "Show the finished practice result first, then rewind to Day 1 steps.",
            "Name the beginner mistake this episode prevents.",
        ),
        "beats": (
            ("episode_promise", "Episode Promise", "State the one skill learned in this episode.", "bold episode number card over real subject", "type_glitch", "boom"),
            ("setup", "Setup", "Show what tool, chart or material the learner needs.", "screen recording or real desk setup", "ui_highlight", "pulse"),
            ("step_one", "Step 1 - Read", "Walk through the first action slowly.", "zoomed interface with highlighted control", "data_focus", "pulse"),
            ("step_two", "Step 2 - Plan", "Show how to define risk or the next rule.", "checklist overlay on real screen", "diagram_build", "whoosh"),
            ("step_three", "Step 3 - Practice", "Demonstrate the practice action in sequence.", "macro screen interaction with cursor trace", "ui_highlight", "pulse"),
            ("mistake", "Common Mistake", "Warn about the one error beginners make here.", "split comparison or warning callout", "split_mask", "whoosh"),
            ("next_day", "Recap & Next Episode", "Summarize today and preview the next lesson.", "two-line recap card and episode end frame", "light_sweep", "boom"),
        ),
        "typography": {
            "display": "friendly rounded sans with numbered step chips",
            "kicker": "DAY 01 / STEP 1 OF 3 labels",
            "weights": "800 headline, 700 step chips, 500 notes",
            "rules": "Use DAY label once in the opening and once in the end frame; keep steps to 3 short lines.",
        },
        "palette": "bright teal, warm yellow, clean white and charcoal text for lesson clarity",
        "cameraCycle": ("zoom_in", "zoom_out", "pan_right", "zoom_in", "pan_left", "tilt_down", "drift_diagonal"),
        "transitionCycle": ("push", "cut", "wipe", "cut", "push", "cut", "dissolve"),
        "vfxStack": ("step_counter", "ui_highlight", "diagram_build", "split_mask", "light_sweep"),
        "soundCues": "soft step confirmation clicks, gentle whoosh between steps, warm resolve chime on the next-day teaser",
        "voice": {"tone": "patient encouraging coach", "pace": "slow and clear, 2.2-2.6 words per second", "emphasis": "step number and action verb", "pause": "pause after each instruction for comprehension"},
        "retentionRules": (
            "Keep the lesson promise visible in the first scene and pay it off before the last.",
            "One action per scene; show the exact interface or object before naming it.",
            "Always include a clear Day/Episode marker and a next-episode hook.",
        ),
        "negativeRules": (
            "Never present a practice trade or lesson as financial advice or a guaranteed strategy.",
            "Never invent prices, broker names, profit numbers or results.",
        ),
        "captionStyle": "karaoke",
    },
    "market_update": {
        "title": "Market Update Desk",
        "summary": "Data-grounded market update that separates verified moves, causes, risk and what to watch next.",
        "audience": "traders who need a verified snapshot, mechanism and risk context without hype",
        "hookFormulas": (
            "Open with the verified biggest market move and its timestamp.",
            "Name the one event driving today's board before explaining it.",
        ),
        "beats": (
            ("market_hook", "Market Hook", "Name the verified move and the session.", "live market snapshot or trading desk footage", "data_focus", "boom"),
            ("verified_move", "Verified Move", "Show the sourced price or percentage from the feed.", "chart or quote card with source and time", "news_ticker", "pulse"),
            ("driver", "Driver", "Explain the verified event or data behind the move.", "economic calendar, headline or macro footage", "diagram_build", "whoosh"),
            ("context", "Context", "Compare with the previous session or wider market.", "multiple charts or sector map", "grid_surge", "pulse"),
            ("risk", "Risk & Caveat", "Show what could invalidate the read.", "volatility gauge or calendar warning", "split_mask", "pulse"),
            ("watch_next", "What To Watch", "List the next scheduled event or level to watch.", "calendar card with clean type", "light_sweep", "whoosh"),
            ("takeaway", "Desk Takeaway", "Close with a neutral, sourced summary.", "branded desk end card with source line", "lens_flare", "boom"),
        ),
        "typography": {
            "display": "clean newsroom sans with tabular numbers",
            "kicker": "symbol, session and source labels",
            "weights": "800 numbers, 700 labels, 500 context",
            "rules": "Every number carries source and timestamp; no directional call without evidence.",
        },
        "palette": "dark navy desk, emerald up accent, coral down accent, warm gold brand accent",
        "cameraCycle": ("zoom_in", "pan_right", "dolly_push", "pan_left", "zoom_in", "tilt_up", "drift_diagonal"),
        "transitionCycle": ("cut", "wipe", "cut", "dissolve", "cut", "wipe", "dissolve"),
        "vfxStack": ("data_focus", "news_ticker", "grid_surge", "diagram_build", "light_sweep"),
        "soundCues": "restrained ticker ticks, low desk impact on sourced numbers, quiet tail under risk",
        "voice": {"tone": "measured market desk anchor", "pace": "steady, 2.6-3.0 words per second", "emphasis": "verified value and time", "pause": "slow down on risk and caveats"},
        "retentionRules": (
            "Every market claim must map to the verified snapshot, source and timestamp.",
            "Never fabricate a chart, candle or price.",
        ),
        "negativeRules": (
            "No profit promises, no buy/sell calls without explicit sourced basis.",
            "No alarmist predictions.",
        ),
        "captionStyle": "ticker",
    },
    "story_documentary": {
        "title": "Character & Documentary Story",
        "summary": "A human story built from observed details, a turning point and an earned emotional resolution.",
        "audience": "viewers drawn to real people, decisions and places",
        "hookFormulas": (
            "Open on a small concrete gesture or object that carries the whole story.",
            "Start with the decision that changed everything, then step back.",
        ),
        "beats": (
            ("cold_open", "Cold Open", "Show one observed moment that raises a question.", "real hands, object or place in natural light", "film_grain", "whoosh"),
            ("context", "Context", "Place the person or event in time and setting.", "wide location footage", "light_sweep", "pulse"),
            ("challenge", "Challenge", "Show the obstacle in concrete action.", "close detail of the difficult task", "split_mask", "pulse"),
            ("turning_point", "Turning Point", "Reveal the decision or change.", "motivated camera move to a new place", "impact_flash", "boom"),
            ("detail", "Observed Detail", "Slow down on the evidence of change.", "macro detail with shallow depth", "data_focus", "pulse"),
            ("resolution", "Resolution", "Show the after-state without exaggeration.", "wide after-state scene", "particle_bloom", "whoosh"),
            ("theme", "Theme Line", "Close with one quiet universal thought.", "restrained end card over hero image", "lens_flare", "boom"),
        ),
        "typography": {
            "display": "refined serif for chapter moments, clean sans for captions",
            "kicker": "location and time stamps in small mono",
            "weights": "600 serif display, 700 mono labels",
            "rules": "Very little on-screen text; let the image and narration carry the beat.",
        },
        "palette": "natural daylight tones, restrained filmic contrast, one warm accent",
        "cameraCycle": ("drift_diagonal", "pan_left", "zoom_in", "handheld", "dolly_push", "pan_right", "tilt_up"),
        "transitionCycle": ("dissolve", "cut", "dissolve", "cut", "fade_soft", "dissolve", "cut"),
        "vfxStack": ("film_grain", "light_sweep", "split_mask", "particle_bloom", "lens_flare"),
        "soundCues": "room tone, cloth or object foley, music bloom at the turning point, natural tail",
        "voice": {"tone": "intimate documentary narrator", "pace": "unhurried, 2.2-2.6 words per second", "emphasis": "image and emotion words", "pause": "protect pauses at the turning point"},
        "retentionRules": (
            "One clear question in the opening; answer it in the resolution.",
            "Every beat uses a different physical subject, place or scale.",
        ),
        "negativeRules": (
            "Never invent quotes, people, events or locations.",
            "Never turn a real story into a fake reenactment without labelling it.",
        ),
        "captionStyle": "documentary",
    },
    "travel": {
        "title": "Cinematic Travel Reel",
        "summary": "A sensory destination film that sells the feeling of a place and gives one practical reason to go.",
        "audience": "viewers deciding whether this place belongs on their next trip",
        "hookFormulas": (
            "Open on the single most cinematic view of the destination.",
            "Start with a surprising sensory detail, then reveal the place.",
        ),
        "beats": (
            ("arrival_hook", "Arrival Hook", "Show the destination's strongest first impression.", "wide golden-hour establishing shot", "lens_flare", "whoosh"),
            ("place_context", "Place Context", "Tell the viewer where this is and what makes it distinct.", "aerial or moving street footage", "light_sweep", "pulse"),
            ("sensory_detail", "Sensory Detail", "Show food, texture, sound or local craft.", "macro food or market detail", "film_grain", "pulse"),
            ("hidden_gem", "Hidden Gem", "Reveal one less obvious spot or moment.", "walking POV into a quiet street", "speed_lines", "whoosh"),
            ("practical_tip", "Practical Tip", "Give one useful timing, budget or route tip.", "map card or simple label over footage", "ui_highlight", "pulse"),
            ("emotional_peak", "Emotional Peak", "Let the viewer feel the best moment of the trip.", "slow-motion wide shot or golden-hour pan", "particle_bloom", "boom"),
            ("invitation", "Invitation", "End with a clean destination card and next step.", "destination title frame with one line", "light_sweep", "pulse"),
        ),
        "typography": {
            "display": "elegant wide-tracked serif or light sans for place names",
            "kicker": "city and country lower-third",
            "weights": "600 display, 700 small location labels",
            "rules": "Place name once per scene, large; practical tip in one short line.",
        },
        "palette": "sun-warmed highlights, deep sky blue, natural foliage green",
        "cameraCycle": ("pan_right", "drift_diagonal", "zoom_out", "tilt_up", "dolly_push", "pan_left", "zoom_in"),
        "transitionCycle": ("dissolve", "cut", "push", "dissolve", "cut", "wipe", "dissolve"),
        "vfxStack": ("lens_flare", "light_sweep", "film_grain", "speed_lines", "particle_bloom"),
        "soundCues": "ambient location tone, soft swell on the wide reveal, light whoosh on location changes",
        "voice": {"tone": "warm travel storyteller", "pace": "relaxed, 2.3-2.7 words per second", "emphasis": "place name and sensory adjective", "pause": "let the view breathe before the tip"},
        "retentionRules": (
            "Every scene is a new view, texture or practical reason to visit.",
            "No repeated skyline or generic beach shot.",
        ),
        "negativeRules": (
            "Never invent prices, opening hours, safety claims or availability.",
            "Do not add a brand or CTA unless the brief asks for it.",
        ),
        "captionStyle": "documentary",
    },
    "technology": {
        "title": "Technology Deep Dive",
        "summary": "A clear technology film that separates what the tech is, how it works, its real proof and its limits.",
        "audience": "curious viewers who want to understand what the technology actually changes",
        "hookFormulas": (
            "Open with the concrete capability that sounds impossible, then ground it.",
            "Name the common assumption about the tech and show what it really does.",
        ),
        "beats": (
            ("claim_hook", "Capability Hook", "Show the concrete capability in action.", "real device, lab or demo footage", "type_glitch", "boom"),
            ("what_it_is", "What It Is", "Define the technology in one plain sentence.", "clean diagram or component macro", "diagram_build", "pulse"),
            ("how_it_works", "How It Works", "Break the mechanism into two visual steps.", "animated flow over real hardware", "grid_surge", "whoosh"),
            ("real_proof", "Real-World Proof", "Show a documented use case, not a hypothetical.", "real installation or sourced demo", "data_focus", "boom"),
            ("limitation", "Limitation", "State the boundary or cost honestly.", "comparison or constraint visual", "split_mask", "pulse"),
            ("impact", "What Changes", "Explain the practical implication for people.", "everyday consequence footage", "light_sweep", "whoosh"),
            ("takeaway", "Tech Takeaway", "Close with one clear grounded statement.", "clean end card over subject shot", "particle_bloom", "pulse"),
        ),
        "typography": {
            "display": "precise geometric sans with mono technical labels",
            "kicker": "spec and version micro labels only when sourced",
            "weights": "800 headline, 700 mono labels, 500 body",
            "rules": "Diagrams at most 4 nodes; no fake stats.",
        },
        "palette": "cool steel blue, electric violet, warm white and one signal green",
        "cameraCycle": ("zoom_in", "pan_right", "dolly_push", "tilt_up", "drift_diagonal", "pan_left", "zoom_out"),
        "transitionCycle": ("wipe", "cut", "dissolve", "push", "cut", "wipe", "dissolve"),
        "vfxStack": ("diagram_build", "grid_surge", "type_glitch", "data_focus", "particle_bloom"),
        "soundCues": "clean digital ticks on mechanism steps, low impact on proof, light air transition",
        "voice": {"tone": "clear tech correspondent", "pace": "2.5-2.9 words per second", "emphasis": "capability verb and boundary word", "pause": "pause before the limitation"},
        "retentionRules": (
            "Show the real object early; explain after the viewer has seen it.",
            "Always include one honest limitation before the takeaway.",
        ),
        "negativeRules": (
            "Never invent benchmarks, specs, partners or release dates.",
            "No sci-fi visuals that contradict the real technology.",
        ),
        "captionStyle": "karaoke",
    },
}

_ALIASES: dict[str, tuple[str, ...]] = {
    "news_highlight": ("news", "breaking", "headline", "headlines", "current affairs", "news flash", "news highlight", "report", "update"),
    "product_ad": ("product", "promo", "promotional", "advertisement", "ad film", "advert", "campaign", "launch", "brand", "saas", "app", "platform", "feature", "demo", "website", "software", "tradebook", "ifxtrades"),
    "tutorial_series": ("day 1", "day one", "day 2", "day-1", "day-wise", "day wise", "lesson", "episode", "series", "tutorial", "course", "beginner", "step by step", "step-by-step", "academy", "learn"),
    "market_update": ("market update", "market today", "forex", "xauusd", "gold price", "nifty", "sensex", "nasdaq", "crypto", "bitcoin", "trading news", "economic calendar", "stock market"),
    "explainer": ("explain", "explainer", "how to", "how does", "how do", "why ", "what is", "what are", "meaning of", "simply", "understand", "mechanism"),
    "story_documentary": ("story", "biography", "history", "founder", "documentary", "true story", "journey", "profile", "life of"),
    "travel": ("travel", "trip", "destination", "city guide", "country guide", "hotel", "food tour", "restaurant", "vacation", "itinerary"),
    "technology": ("technology", "artificial intelligence", " ai ", "robot", "science", "coding", "programming", "space", "quantum", "gadget"),
}

_TOPIC_MAP = {
    "market_update": "market_update",
    "commercial": "product_ad",
    "explainer": "explainer",
    "travel": "travel",
    "story": "story_documentary",
    "technology": "technology",
    "general": "explainer",
}


def _normalise(text: str) -> str:
    collapsed = re.sub(r"\s+", " ", str(text or "").casefold()).strip()
    return " " + collapsed + " "


def brainstorm_directory() -> dict[str, Any]:
    """Return the complete format tree directory as a JSON-ready object."""
    return {
        "schema_version": 1,
        "name": "Cinema AI Format Brainstorm Directory",
        "purpose": "One brainstorm tree per content format; every tree drives script, storyboard, VFX, sound, voice and edit.",
        "stack": "100% free and local: deterministic playbooks + free LLM providers + Remotion + FFmpeg + faster-whisper",
        "playbooks": [
            {
                "key": key,
                "title": item["title"],
                "summary": item["summary"],
                "audience": item["audience"],
                "beats": [
                    {"index": index + 1, "role": beat[0], "label": beat[1], "intent": beat[2], "visual": beat[3], "vfx": beat[4], "sound": beat[5]}
                    for index, beat in enumerate(item["beats"])
                ],
                "hookFormulas": list(item["hookFormulas"]),
                "typography": item["typography"],
                "palette": item["palette"],
                "cameraCycle": list(item["cameraCycle"]),
                "transitionCycle": list(item["transitionCycle"]),
                "vfxStack": list(item["vfxStack"]),
                "soundCues": item["soundCues"],
                "voice": item["voice"],
                "retentionRules": list(item["retentionRules"]),
                "negativeRules": list(item["negativeRules"]),
                "captionStyle": item["captionStyle"],
            }
            for key, item in PLAYBOOKS.items()
        ],
    }


def resolve_playbook(prompt: str, topic_kind: str = "", request_mode: str = "standard") -> dict[str, Any]:
    """Choose the best format tree from explicit words, topic kind and request mode."""
    text = _normalise(prompt)
    mode = str(request_mode or "standard").casefold()
    kind = str(topic_kind or "").casefold()

    if mode in {"news", "daily"} or re.search(r"\b(news|breaking|headline|headlines|news flash)\b", text):
        # A news brief that is explicitly a product ad still routes to the ad tree.
        if not re.search(r"\b(product|promo|advertisement|ad film|launch campaign)\b", text):
            return _playbook_copy("news_highlight")
    if re.search(r"\b(product promo|product ad|advertisement|ad film|promo video|product campaign|product launch|promotional|promo for|ad for)\b", text) or re.search(r"\b(product|software|platform|tradebook|saas|app)\b.*\b(promo|ad|advert|campaign|launch|feature|demo)\b", text):
        return _playbook_copy("product_ad")
    if any(token in text for token in ("day 1", "day one", "day-1", "day-wise", "day wise", "series episode", "episode 1", "lesson 1")) or re.search(r"\b(tutorial|course|academy|beginner|step by step|step-by-step|learn .* trading|how to trade)\b", text):
        return _playbook_copy("tutorial_series")
    if re.search(r"\b(forex|xauusd|gold price|market update|nifty|sensex|nasdaq|crypto|bitcoin|trading news|economic calendar|stock market)\b", text):
        # A pure educational forex brief without news words belongs to tutorial/explainer.
        if re.search(r"\b(how|kaise|learn|sikho|step|beginner|explain|tutorial)\b", text):
            return _playbook_copy("tutorial_series" if re.search(r"\b(how to trade|kaise trade|trade karte|steps?)\b", text) else "explainer")
        return _playbook_copy("market_update")
    if re.search(r"\b(technology|tech explainer|artificial intelligence|ai|robot|chip|chips|semiconductor|coding|programming|satellite|space tech|gadget)\b", text):
        return _playbook_copy("technology")
    if re.search(r"\b(explain|explainer|how does|how do|how to|why |what is|what are|mechanism|simply understand|samjhao|samjhao|samjhaao)\b", text):
        return _playbook_copy("explainer")
    if re.search(r"\b(advertisement|advert|commercial|brand film|product)\b", text) or kind == "commercial":
        return _playbook_copy("product_ad")
    mapped = _TOPIC_MAP.get(kind)
    if mapped:
        if mapped == "explainer" and re.search(r"\b(news|breaking|headline)\b", text):
            return _playbook_copy("news_highlight")
        return _playbook_copy(mapped)
    # Alias scoring as a final fallback.
    scores = {key: sum(1 for alias in aliases if alias in text) for key, aliases in _ALIASES.items()}
    best = max(scores, key=lambda key: (scores[key], key == "explainer"))
    return _playbook_copy(best if scores[best] > 0 else "explainer")


def _playbook_copy(key: str) -> dict[str, Any]:
    source = PLAYBOOKS[key]
    data = json.loads(json.dumps(source))
    data["key"] = key
    data["beats"] = [
        {"role": beat[0], "label": beat[1], "intent": beat[2], "visual": beat[3], "vfx": beat[4], "sound": beat[5]}
        for beat in source["beats"]
    ]
    return data


def beats_for_count(playbook: dict[str, Any], scene_count: int) -> list[dict[str, Any]]:
    """Distribute the tree beats across the exact scene count, keeping first/last."""
    beats = list(playbook.get("beats", []))
    if not beats:
        return []
    count = max(1, int(scene_count or 1))
    if count <= len(beats):
        if count == 1:
            return [beats[0]]
        if count == 2:
            return [beats[0], beats[-1]]
        indexes = [round(i * (len(beats) - 1) / (count - 1)) for i in range(count)]
        return [beats[index] for index in indexes]
    result = []
    for index in range(count):
        if index == 0:
            result.append(beats[0])
        elif index == count - 1:
            result.append(beats[-1])
        else:
            middle = beats[1:-1] or beats
            result.append(middle[(index - 1) % len(middle)])
    return result


def playbook_instruction(playbook: dict[str, Any], scene_count: int = 7) -> str:
    """Compact prompt-ready contract for the storyboard model."""
    beats = beats_for_count(playbook, scene_count)
    lines = [
        f"FORMAT PLAYBOOK: {playbook.get('title', '')} ({playbook.get('key', '')})",
        f"Summary: {playbook.get('summary', '')}",
        f"Audience: {playbook.get('audience', '')}",
        "Story tree in order:",
    ]
    for index, beat in enumerate(beats):
        lines.append(
            f"  {index + 1}. {beat['label']} [{beat['role']}]: {beat['intent']} "
            f"| Visual: {beat['visual']} | VFX: {beat['vfx']} | Sound: {beat['sound']}"
        )
    hook_formulas = playbook.get("hookFormulas") or ()
    if hook_formulas:
        lines.append("Hook rules: " + " ".join(str(item) for item in hook_formulas))
    typography = playbook.get("typography", {})
    lines.append(
        "Typography: " + "; ".join(
            f"{key}={value}" for key, value in (typography.items() if isinstance(typography, dict) else ())
        )
    )
    voice = playbook.get("voice", {})
    lines.append(
        "Voice direction: " + "; ".join(
            f"{key}={value}" for key, value in (voice.items() if isinstance(voice, dict) else ())
        )
    )
    lines.append(
        "Camera cycle: " + ", ".join(playbook.get("cameraCycle", ()))
        + " | Transitions: " + ", ".join(playbook.get("transitionCycle", ()))
    )
    lines.append("VFX stack: " + ", ".join(playbook.get("vfxStack", ())))
    lines.append("Sound cues: " + str(playbook.get("soundCues", "")))
    lines.append("Retention rules: " + " ".join(str(item) for item in playbook.get("retentionRules", ())))
    lines.append("Negative rules: " + " ".join(str(item) for item in playbook.get("negativeRules", ())))
    lines.append(
        "Every scene must name its storyRole, vfxCue, sfxCue, cameraMotion and transitionStyle from this playbook. "
        "Do not copy a fixed template across reels; adapt the subjects and proof objects to the brief."
    )
    return "\n".join(lines)


def specialist_brief(department_key: str, playbook: dict[str, Any], brief: str = "") -> dict[str, Any]:
    """Small auditable artifact returned by each format specialist agent."""
    key = str(department_key)
    factory = {
        "news_highlight_editor": "news_hook_and_verification_rules",
        "explainer_curriculum_designer": "mechanism_step_sequence",
        "advertising_strategist": "pain_proof_objection_cta_map",
        "tutorial_series_designer": "day_episode_step_plan",
    }
    if key not in factory:
        raise KeyError(f"Unknown format specialist: {key}")
    return {
        "specialist": key,
        "artifact": factory[key],
        "playbook": playbook.get("key", ""),
        "title": playbook.get("title", ""),
        "beatCount": len(playbook.get("beats", ())),
        "voiceTone": (playbook.get("voice") or {}).get("tone", ""),
        "vfxStack": list(playbook.get("vfxStack", ())),
        "promptCharacters": len(str(brief or "")),
    }


def apply_playbook_to_scenes(
    scenes: list[dict[str, Any]],
    playbook: dict[str, Any],
    job_id: str = "",
) -> list[dict[str, Any]]:
    """Assign playbook beats, VFX cues, camera and sound to each storyboard scene."""
    if not scenes:
        return scenes
    assigned = beats_for_count(playbook, len(scenes))
    cameras = list(playbook.get("cameraCycle") or ())
    transitions = list(playbook.get("transitionCycle") or ())
    vfx_stack = list(playbook.get("vfxStack") or ())
    caption_style = str(playbook.get("captionStyle", "documentary") or "documentary")
    seed = sum(ord(char) for char in str(job_id or playbook.get("key", "")))
    sfx_cycle = ("boom", "pulse", "whoosh", "pulse", "boom", "whoosh", "pulse")
    for index, scene in enumerate(scenes):
        beat = assigned[index] if index < len(assigned) else {}
        role = str(beat.get("role", "") or f"beat_{index + 1}")
        scene["playbookKey"] = str(playbook.get("key", ""))
        scene["storyRole"] = role
        scene["beatLabel"] = str(beat.get("label", "") or role.replace("_", " ").title())
        vfx_cue = str(beat.get("vfx", "") or vfx_stack[index % len(vfx_stack)] if vfx_stack else "light_sweep")
        scene["vfxCue"] = vfx_cue
        if not scene.get("sfxCue") or index in {0, len(scenes) - 1}:
            scene["sfxCue"] = str(beat.get("sound", "") or sfx_cycle[index % len(sfx_cycle)])
        if cameras:
            scene["cameraMotion"] = cameras[(index + seed) % len(cameras)]
        if transitions and index > 0:
            scene["transitionStyle"] = transitions[(index + seed) % len(transitions)]
        scene["captionStyle"] = caption_style
        if not scene.get("mood"):
            scene["mood"] = str((playbook.get("voice") or {}).get("tone", ""))
        effects = list(scene.get("effects") or [])
        for cue in (vfx_cue, playbook.get("key", "")):
            if cue and cue not in effects:
                effects.append(cue)
        scene["effects"] = effects[:8]
        scene["storyBeatIntent"] = str(beat.get("intent", ""))
    return scenes


def write_brainstorm_directory(path: str | Path = "docs/FORMAT_BRAINSTORM_DIRECTORY.json") -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(brainstorm_directory(), indent=2, ensure_ascii=False), encoding="utf-8")
    return target


if __name__ == "__main__":
    written = write_brainstorm_directory()
    print(f"Wrote format brainstorm directory: {written}")
