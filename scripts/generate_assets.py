import asyncio
import hashlib
import html
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
from dataclasses import replace
from pathlib import Path
from typing import Any

VIVID_ACCENTS = (
    "#FF5A5F", "#FF8A3D", "#FFC53D", "#2DD4BF",
    "#38BDF8", "#818CF8", "#C084FC", "#F472B6",
)


def _vivid_accent_color(prompt: str, job_id: str) -> str:
    """Pick a bold, readable accent so unbranded reels never look grey."""
    digest = hashlib.sha256(f"{job_id}\0{prompt}".encode("utf-8")).hexdigest()
    return VIVID_ACCENTS[int(digest[:8], 16) % len(VIVID_ACCENTS)]

import requests
import edge_tts
from gtts import gTTS
if __package__:
    from .prompt_intent import (
        compose_story_prompt,
        parse_prompt_intent,
        validate_storyboard,
        with_default_language,
    )
    from .viral_engineer import (
        build_viral_plan,
        enhance_story_prompt,
        fetch_trending_context,
        strip_viral_flags,
    )
    from .longform_director import documentary_direction
    from .research_director import route_production_request
    from .media_cache import MediaAssetCache
    from .setup_real_audio import SFX_VARIANTS, ensure_audio_assets
    from .creative_director import (
        apply_shot_variety,
        build_creative_direction,
        choose_video_scene_indexes,
        classify_topic,
        infer_creative_intent,
        derive_public_title,
        diversify_scenes,
        resolve_creative_identity,
        stable_visual_seed,
    )
    from .visual_director import apply_motion_direction, assign_visual_language
    from .fallback_storyboard import build_script_storyboard, build_varied_storyboard
    from .viral_craft import build_edit_plan
    from .senior_editor_pass import apply_editor_pass
    from .master_director import (
        apply_master_direction, build_master_direction, direction_instruction,
    )
    from .agent_system import AgentCoordinator, build_department_plan, evidence_preflight
    from .format_playbooks import apply_playbook_to_scenes, playbook_instruction, resolve_playbook, specialist_brief
    from .master_approval import approve_and_repair_storyboard
    from .cinematic_studio import (
        apply_selected_cut, build_edit_timeline, propose_final_cut,
        select_final_cut, update_motion_track, write_final_cut_report,
    )
    from .deep_research import (
        build_research_plan, collect_deep_research, synthesize_research,
        write_deep_research_report,
    )
    from .creative_intelligence import run_intelligence_sync
    from .product_intelligence import audit_configured_products
    from .media_memory import MediaUsageLedger
    from .production_memory import ProductionRotationMemory
    from .topic_comprehension import comprehend_topic, topic_brief_instruction
    from .art_direction import (
        apply_art_direction_to_scenes,
        art_direction_instruction,
        build_art_direction,
    )
    from .market_intelligence import (
        build_snapshot as build_market_snapshot,
        build_news_storyboard,
        download_news_images,
        enrich_scenes as enrich_scenes_with_market_data,
        media_assignments as market_media_assignments,
    )
    from .comfyui_client import generate_from_environment
    from .speech_alignment import align_with_faster_whisper, align_with_whisperx, select_word_alignment
    from .open_stack import try_audiocraft_score, upscale_still
    from .licensed_score import fetch_licensed_score
    from .timeline_export import export_otio
    from .blender_renderer import render_blender_clip
    from .product_motion import direct_product_motion, extract_workflow_contract, ground_degraded_workflow
    from .visual_quality import audit_visual_plan
    from .word_semantics import analyze_words, CONCRETE_HINTS
    from .kokoro_tts import generate_from_environment as generate_kokoro_from_environment
    from .reference_analyzer import prepare_reference_images, reference_prompt_context
    from .senior_editor import apply_edit_plan, load_profile as load_style_profile
    from .stock_video_engine import (
        fetch_best_real_video,
        has_stock_video_keys,
        resolve_concrete_subject,
    )
    from .smart_framing import focus_track, frame_image
    from .key_rotation import KeyPool, keys_from_env
    from .free_llm import (
        available_providers as free_llm_providers,
        generate_json as generate_free_llm_json,
        json_payload as free_llm_json_payload,
        provider_diagnostics as free_llm_diagnostics,
    )
else:
    from prompt_intent import (
        compose_story_prompt,
        parse_prompt_intent,
        validate_storyboard,
        with_default_language,
    )
    from viral_engineer import (
        build_viral_plan,
        enhance_story_prompt,
        fetch_trending_context,
        strip_viral_flags,
    )
    from longform_director import documentary_direction
    from research_director import route_production_request
    from media_cache import MediaAssetCache
    from setup_real_audio import SFX_VARIANTS, ensure_audio_assets
    from creative_director import (
        apply_shot_variety,
        build_creative_direction,
        choose_video_scene_indexes,
        classify_topic,
        infer_creative_intent,
        derive_public_title,
        diversify_scenes,
        resolve_creative_identity,
        stable_visual_seed,
    )
    from visual_director import apply_motion_direction, assign_visual_language
    from fallback_storyboard import build_script_storyboard, build_varied_storyboard
    from viral_craft import build_edit_plan
    from senior_editor_pass import apply_editor_pass
    from master_director import (
        apply_master_direction, build_master_direction, direction_instruction,
    )
    from agent_system import AgentCoordinator, build_department_plan, evidence_preflight
    from format_playbooks import apply_playbook_to_scenes, playbook_instruction, resolve_playbook, specialist_brief
    from master_approval import approve_and_repair_storyboard
    from cinematic_studio import (
        apply_selected_cut, build_edit_timeline, propose_final_cut,
        select_final_cut, update_motion_track, write_final_cut_report,
    )
    from deep_research import (
        build_research_plan, collect_deep_research, synthesize_research,
        write_deep_research_report,
    )
    from creative_intelligence import run_intelligence_sync
    from product_intelligence import audit_configured_products
    from media_memory import MediaUsageLedger
    from production_memory import ProductionRotationMemory
    from topic_comprehension import comprehend_topic, topic_brief_instruction
    from art_direction import (
        apply_art_direction_to_scenes,
        art_direction_instruction,
        build_art_direction,
    )
    from market_intelligence import (
        build_snapshot as build_market_snapshot,
        build_news_storyboard,
        download_news_images,
        enrich_scenes as enrich_scenes_with_market_data,
        media_assignments as market_media_assignments,
    )
    from comfyui_client import generate_from_environment
    from speech_alignment import align_with_faster_whisper, align_with_whisperx, select_word_alignment
    from open_stack import try_audiocraft_score, upscale_still
    from licensed_score import fetch_licensed_score
    from timeline_export import export_otio
    from blender_renderer import render_blender_clip
    from product_motion import direct_product_motion, extract_workflow_contract, ground_degraded_workflow
    from visual_quality import audit_visual_plan
    from word_semantics import analyze_words, CONCRETE_HINTS
    from kokoro_tts import generate_from_environment as generate_kokoro_from_environment
    from reference_analyzer import prepare_reference_images, reference_prompt_context
    from senior_editor import apply_edit_plan, load_profile as load_style_profile
    from stock_video_engine import (
        fetch_best_real_video,
        has_stock_video_keys,
        resolve_concrete_subject,
    )
    from smart_framing import focus_track, frame_image
    from key_rotation import KeyPool, keys_from_env
    from free_llm import (
        available_providers as free_llm_providers,
        generate_json as generate_free_llm_json,
        json_payload as free_llm_json_payload,
        provider_diagnostics as free_llm_diagnostics,
    )

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
VOICE_PROVIDER = "unknown"

# Delivery direction per narrator: pace and pitch are what make a read feel
# like a person rather than the same flat TTS preset on every upload.
VOICE_PROSODY = {
    "en-US-AndrewMultilingualNeural": ("+0%", "-2Hz"),
    "en-US-AvaMultilingualNeural": ("+4%", "+1Hz"),
    "en-US-EmmaMultilingualNeural": ("+2%", "+0Hz"),
    "en-US-BrianMultilingualNeural": ("-1%", "-3Hz"),
    "en-GB-SoniaNeural": ("+3%", "+2Hz"),
    "en-GB-RyanNeural": ("+0%", "-1Hz"),
    "hi-IN-MadhurNeural": ("-3%", "-1Hz"),
    "hi-IN-SwaraNeural": ("+0%", "+1Hz"),
    "en-IN-PrabhatNeural": ("-1%", "-1Hz"),
}
RAW_PROMPT = os.environ.get("PROMPT", "Create a cinematic short film on how AI is transforming global finance").strip()
JOB_ID = os.environ.get("CINEMA_JOB_ID", "").strip() or str(time.time_ns())


def _reference_files_are_current(path: str) -> bool:
    """Ignore reference files left behind by an unrelated earlier production.

    GitHub Actions starts from a clean checkout, but a local or notebook worker
    keeps old manifests on disk. Applying a stale edit cadence or reference
    image is a direct cause of a new brief looking like the previous reel.
    """
    if os.environ.get("CINEMA_REFERENCE_ENABLED", "1").casefold() in {"0", "false", "no"}:
        return False
    try:
        max_age = float(os.environ.get("CINEMA_REFERENCE_MAX_AGE_SECONDS", "21600"))
    except ValueError:
        max_age = 21600.0
    try:
        return os.path.isfile(path) and (time.time() - os.path.getmtime(path)) <= max_age
    except OSError:
        return False


SCENE_MEDIA_FILES: dict[int, list[str]] = {}
SCENE_MEDIA_CREDITS: dict[int, str] = {}
_AI_IMAGE_COOLDOWN_UNTIL = 0.0
_OPENVERSE_COOLDOWN_UNTIL = 0.0
_COMMONS_LAST_REQUEST_AT = 0.0
_COMMONS_SEARCH_CACHE: dict[tuple[str, str, str], dict] = {}
_AI_VIDEO_COOLDOWN_UNTIL = 0.0
_GEMINI_MODEL_COOLDOWN: dict[str, float] = {}
_ACTIVE_TOPIC_KIND = ""

# Finance shots used to be won by random"leaf" / nature photos because a CC0
# caption contained one incidental abstract word. Reject clearly off-topic
# visual families for money briefs before any relevance scoring happens.
_OFF_TOPIC_VISUAL = re.compile(
    r"\b(?:leaf|leaves|plant|tree|flower|forest|beach|ocean|mountain|garden|"
    r"palm|sunset|wedding|baby|puppy|kitten|cat|dog|food|recipe|salad|fruit)\b",
    re.IGNORECASE,
)

# A finance brief can legitimately cut to a supermarket shelf or a fuel pump
# for an inflation beat. But when the shot itself names a finance subject
# ("stock exchange", "treasury yields", "currency banknotes"), the returned
# photograph must prove that subject in its own title or tags. Generic tags
# such as "data" or "business" were letting vegetarian e-mails and memorial
# halls through as market imagery.
_FINANCE_VISUAL_ANCHORS = frozenset({
    "bank", "banking", "banknote", "banknotes", "bond", "bonds", "broker",
    "brokerage", "budget", "cash", "coin", "coins", "currency", "currencies",
    "debt", "dollar", "euro", "exchange", "finance", "financial", "fund",
    "funding", "funds", "inflation", "interest", "investment", "investor",
    "invoice", "ledger", "loan", "loans", "market", "markets", "money",
    "payment", "payments", "pound", "price", "prices", "receipt", "receipts",
    "salary", "stock", "stocks", "tax", "taxes", "trader", "traders",
    "trading", "transaction", "transactions", "treasury", "wage", "wages",
    "yen", "yield", "yields",
})


def set_active_topic_kind(kind: str) -> None:
    global _ACTIVE_TOPIC_KIND
    _ACTIVE_TOPIC_KIND = str(kind or "").casefold()


def _topic_rejects_visual(haystack: str) -> bool:
    return (
        _ACTIVE_TOPIC_KIND in {"market_update", "finance", "financial"}
        and bool(_OFF_TOPIC_VISUAL.search(str(haystack or "")))
    )


# ---------------------------------------------------------------------------
# Cross-production media memory
#
# GitHub restores .cache/cinema-media between renders, so this ledger survives
# from reel to reel. Media memory is only active for a real production job (the
# workflow always passes CINEMA_JOB_ID); local unit tests and ad-hoc runs keep
# the old stateless behaviour.
# ---------------------------------------------------------------------------
_MEDIA_LEDGER: MediaUsageLedger | None = None
_SESSION_MEDIA_FINGERPRINTS: set[str] = set()
_ROTATION_MEMORY: ProductionRotationMemory | None = None


def _media_memory_enabled() -> bool:
    if os.environ.get("CINEMA_MEDIA_MEMORY", "1").casefold() in {"0", "false", "no"}:
        return False
    return bool(os.environ.get("CINEMA_JOB_ID", "").strip())


def _media_memory() -> MediaUsageLedger:
    global _MEDIA_LEDGER
    if _MEDIA_LEDGER is None:
        _MEDIA_LEDGER = MediaUsageLedger()
    return _MEDIA_LEDGER


def _rotation_memory() -> ProductionRotationMemory:
    global _ROTATION_MEMORY
    if _ROTATION_MEMORY is None:
        _ROTATION_MEMORY = ProductionRotationMemory()
    return _ROTATION_MEMORY


def _media_used_recently(fingerprint: str) -> bool:
    if not fingerprint:
        return False
    if fingerprint in _SESSION_MEDIA_FINGERPRINTS:
        return True
    if not _media_memory_enabled():
        return False
    return _media_memory().seen_recently(fingerprint, job_id=JOB_ID)


def _remember_media(fingerprint: str, query: str, source: str = "") -> None:
    if not fingerprint:
        return
    _SESSION_MEDIA_FINGERPRINTS.add(fingerprint)
    if _media_memory_enabled():
        _media_memory().remember(fingerprint, JOB_ID, query, source)


def _seeded_order(items: list, salt: str) -> list:
    """Deterministic job-seeded shuffle so the same query can pick a different
    good result on the next production without becoming unrepeatable."""
    return sorted(
        items,
        key=lambda item: hashlib.sha1(
            f"{JOB_ID}\0{salt}\0{item!r}".encode("utf-8")
        ).hexdigest(),
    )


def _rotate_unique(items: list[str], salt: str) -> list[str]:
    unique = list(dict.fromkeys(item for item in items if item))
    if len(unique) < 2:
        return unique
    digest = hashlib.sha256(f"{JOB_ID}\0{salt}".encode("utf-8")).hexdigest()
    offset = int(digest[:8], 16) % len(unique)
    return unique[offset:] + unique[:offset]


def _gemini_retry_delay(error_text: str) -> float:
    """Honour Gemini's 'Retry after Ns' signal without retrying in a hot loop."""
    match = re.search(r"retry\s+after\s+(\d+(?:\.\d+)?)\s*s", str(error_text or ""), re.I)
    seconds = float(match.group(1)) if match else 30.0
    return max(5.0, min(120.0, seconds))

os.makedirs("public/media", exist_ok=True)
os.makedirs("out", exist_ok=True)

SYSTEM_PROMPT = """You are the creative director and lead writer of a professional, subject-led video studio.
Create a complete {target_words} spoken script and {scene_count_instruction} purposeful scenes.
{lang_instruction}
{style_instruction}
{creative_direction}
Use brandTag "{brand}", themeColor "{color}", and mode "{mode}".
{brand_style_instruction}

BRIEF MODE: The user has supplied an idea or instruction, not a finished script. Understand the real request, research it when requested/current, and write original narration. Never copy the Telegram command into voiceover.
SCRIPT MODE: When the user supplied a complete script, keep that exact script as the spoken narration. Do not paraphrase, summarise, shorten, translate or insert additional spoken words. Direct scenes and timing around it.
Do not invent facts, prices, statistics, quotes, people, sources or outcomes. Distinguish verified facts, analysis and scenarios. Never invent market data. Never use a chart without supplied or retrieved values. No generic AI phrases, empty hype, filler, or repetitive conclusions.
Never add a brand, logo, watermark, CTA or product promotion unless a brandTag is supplied above or the user explicitly requests it.

Return ONLY one valid JSON object:
- title: specific, concise title
- hook: the exact opening spoken line (at most 12 words). It must be the first sentence of narration.
- hookType: one of question, contradiction, stake, reveal, demo.
- narration: complete spoken narration
- scenes: {scene_count_instruction} scenes. Each scene must include type, weight, kicker, headline,
  visualQuery (4–7 specific words), cameraMotion, sfxCue and visualTreatment.
- Optional: subline, statValue, bullets (up to 4), leftLabel, rightLabel, barValues (source-backed only),
  mediaMode ("video", "image", or "graphic"), shotSize.
For a software promo with a workflow explicitly described in the input, put the product's short
workflow labels in bullets in the order the viewer needs them. Quote the exact wording from the
input (for example, a named screen or action). Include only relevant labels, 2–36 characters each.
Keep the final headline short and use subline for an explicitly requested CTA or destination.

The first scene's headline must be the on-screen hook, not a section label. Do not spend the opening
scene on a greeting, logo, channel name, definition, or generic context. Put the most visually
arresting subject in scene 1 and make the next scene answer the question the hook raises.
- visualTreatment must be one of hero_full_bleed, documentary_lower_third, editorial_split,
  editorial_cover, kinetic_typography, vertical_timeline, process_blueprint, comparative_split,
  data_stage, market_chart, orbit_stage, cinema_end_frame, immersive_photo, photo_essay,
  cinematic_side_caption, glass_widgets, studio_console, minimal_kinetic, floating_panels, feature_stack, dashboard_grid, demo_cta. Use floating_panels/feature_stack/dashboard_grid for product or technology demos with concrete named modules, demo_cta for the closing offer, glass_widgets for a data shot with a clear number, studio_console for a tool-interface shot, and minimal_kinetic at most once for a quiet one-word beat. The director may refine the composition to enforce film-wide variety; never use a text-only treatment for the opening.

These treatments and scene types are renderer capabilities, not a checklist. Choose a coherent visual grammar from the topic, audience, evidence and requested style. Glassmorphism, 3D, character animation, charts, kinetic typography and transitions are optional; use them only when they make this beat easier to understand or feel. Give the reel one or two recognizable brand anchors, then vary the episode's light, composition, subject, scale and medium. Explain each scene's visual action and proof object in its visualQuery/shot fields. Do not repeat a layout just to make the feed look consistent.

Available scene types: cinema_hero, three_d_globe, three_d_bars, candlestick_chart, split_compare, step_list, cinema_outro, kinetic_type, process_diagram, editorial_montage, data_viz, character_explain, cartoon_story, three_d_product.
ANIMATION AND 3D: use authored 2D/3D only when the prompt asks for it, the real subject is naturally spatial, or a diagram can explain an abstract mechanism more clearly than footage. Never add a character, product render, globe, bar chart or glass panel just to satisfy a quota. Finance and market visuals require sourced data; if data is absent, show the real workflow, question, risk or clearly labelled conceptual diagram instead. Real supplied/reference media remains the dominant visual unless the user requests a stylized transformation.
Use a different purposeful visual subject and shot family for every scene. Consecutive scenes must not repeat the same visual query, composition or treatment. Every scene needs a concrete, filmable subject that can be sourced as real photography or footage; default mediaMode to video or image. Use graphic or a text-led kinetic beat only when the words are genuinely stronger than any available image, at most once in a short film, and never for the opening or closing scene. Vary between full-bleed footage, editorial photography and restrained data visuals; do not default to two-column comparison cards or repeated boxed layouts. Never place all explanatory text at the bottom; use a deliberate upper/middle safe area and leave a separate lower caption band.
cameraMotion: zoom_in, zoom_out, pan_left, pan_right, dolly_push, tilt_up, tilt_down,
drift_diagonal, handheld, static.
sfxCue: boom, whoosh, riser, pulse.
Weights must be positive. Data must be grounded. Illustrative visuals must be clearly labelled illustrative.
Narration minimum for brief mode: {min_narration_words} words. In script mode, the supplied script overrides this length target."""


def clean_json_response(raw_text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.MULTILINE)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _legacy_build_fallback_storyboard(
    prompt: str,
    brand: str,
    color: str,
    mode: str,
    is_hinglish: bool,
    min_words: int = 60,
) -> dict:
    """Retained only for reproducing old production reports; not used by new jobs."""
    latest_request = re.search(
        r"Latest request:\s*(.*?)(?:\n\n|$)", prompt, re.IGNORECASE | re.DOTALL
    )
    brief = latest_request.group(1) if latest_request else prompt
    brief = re.sub(r"\s+", " ", brief).strip()
    ignored = {
        "a", "an", "and", "the", "for", "to", "of", "in", "on", "with", "about",
        "make", "create", "build", "generate", "produce", "video", "reel", "film",
        "short", "vertical", "landscape", "aaj", "abhi", "pane", "hisab", "se",
        "pura", "accha", "achha", "banao", "bana", "kar", "karo", "please",
    }
    topic_tokens = [
        word for word in re.findall(r"[\w'-]+", brief, flags=re.UNICODE)
        if word.casefold() not in ignored and len(word) > 1
    ]
    topic = " ".join(topic_tokens[:5]) or "the requested subject"
    kind = classify_topic(brief)
    rng = random.Random(stable_visual_seed(JOB_ID, 0, brief))

    if kind == "market_update":
        if is_hinglish:
            blocks = [
                f"Aaj ka market brief {topic} par focused hai. Sabse pehle timestamp aur source ke saath available data dekhein.",
                "Gold futures, dollar index aur Treasury yields alag instruments hain. Futures quote ko XAUUSD spot mat samjhein.",
                "Headline ko market move se tabhi connect karein jab source aur timing dono us explanation ko support karein.",
                "Current session ke catalysts aur upcoming economic calendar events ko clearly alag rakhein.",
                "Bullish aur bearish scenarios conditional possibilities hain, guaranteed direction ya trade calls nahi.",
                "Agar verified live quote available nahi hai, exact level banane ke bajaye limitation ko openly batayein.",
            ]
            extensions = [
                "Intraday move ko previous close, active session aur available liquidity ke context mein samajhna zaroori hai.",
                "USD aur yields ka direction useful context de sakta hai, lekin ek indicator akela cause prove nahi karta.",
                "Economic release ke actual result ko consensus aur previous reading se compare karna chahiye.",
                "Volatility ke time spread aur execution risk badal sakta hai, isliye chart ke saath conditions bhi dekhein.",
                "News headline aur market reaction ke beech timing mismatch ho toh causal claim avoid karein.",
                "Next update tabhi meaningful hoga jab naya data ya confirmed event market context ko badle.",
            ]
        else:
            blocks = [
                f"This market briefing focuses on {topic}. Start with only the price and event data that has a timestamp and identifiable source.",
                "Gold futures, the dollar index and Treasury yields are different instruments. A futures quote must never be labelled as XAUUSD spot.",
                "Connect a headline to a market move only when its source and timing support that explanation.",
                "Separate the current session's catalysts from events that are still ahead on the economic calendar.",
                "Bullish and bearish scenarios are conditional possibilities, not guaranteed direction or trading instructions.",
                "When a verified live quote is unavailable, disclose the gap rather than inventing a price level.",
            ]
            extensions = [
                "Compare the intraday move with the previous close, active session and available liquidity before drawing a conclusion.",
                "Dollar and yield direction can provide useful context, but one indicator alone does not prove causation.",
                "Compare an economic release with both consensus and its previous reading before explaining the surprise.",
                "Volatility can change spreads and execution conditions, so market structure matters alongside the chart.",
                "Avoid causal claims when a headline and the observed price reaction do not line up in time.",
                "The next update matters when fresh evidence or a confirmed event changes the market context.",
            ]
        specs = [
            ("cinema_hero", "MARKET OPEN", "The move that matters", "gold trading floor opening session", "dolly_push", "boom"),
            ("editorial_montage", "PRICE CONTEXT", "Read the verified snapshot", "gold bullion macro newsroom closeup", "pan_left", "whoosh"),
            ("data_viz", "CROSS ASSET", "Connect the market drivers", "dollar index treasury yields terminal", "zoom_in", "pulse"),
            ("process_diagram", "CATALYSTS", "What changed the session", "economic calendar analyst desk release", "pan_right", "whoosh"),
            ("split_compare", "SCENARIOS", "Separate fact from outlook", "bullish bearish scenario analysis desk", "zoom_out", "pulse"),
            ("cinema_outro", "TAKEAWAY", "What deserves attention next", "financial district market close view", "dolly_push", "boom"),
        ]
    elif kind == "commercial":
        if is_hinglish:
            blocks = [
                f"Yeh production {topic} ko ek real customer need ke through introduce karti hai, generic slogan ke through nahi.",
                "Product dikhane se pehle viewer ki actual situation aur problem establish karein.",
                "Ek real feature ko product detail, interface ya physical action se demonstrate karein.",
                "Differentiator wahi batayein jo supplied product information support karti hai.",
                "Ending mein requested next step dein; fake testimonial ya guarantee mat banayein.",
            ]
            extensions = [
                "Abstract animation se zyada useful actual product ka clear close-up demonstration hota hai.",
                "Feature ko us environment mein dikhayein jahan target customer use karega.",
                "Pricing aur performance claims ko source brief ke saath exactly match karein.",
                "Visual sequence benefit prove kare, same claim ko captions mein repeat na karein.",
                "CTA tabhi use karein jab user ne request kiya ho ya destination diya ho.",
                "Strong ending viewer ko ek clear next action deti hai.",
            ]
        else:
            blocks = [
                f"This production introduces {topic} through a specific audience need instead of a generic product slogan.",
                "Show the customer's situation before introducing the product or service.",
                "Demonstrate one real feature through a product detail, interface or physical action.",
                "Explain the differentiator only when it is supported by supplied product information.",
                "Close with the requested next step without inventing testimonials, outcomes or guarantees.",
            ]
            extensions = [
                "A close-up demonstration is more useful than an abstract animation that never shows the actual product.",
                "Show the feature in the environment where the intended audience would use it.",
                "Keep any pricing, performance or compatibility detail aligned with the supplied source.",
                "Let the visual sequence prove the benefit instead of repeating the claim in several captions.",
                "Use a clear call to action only when the user has requested one or supplied the destination.",
                "The strongest ending leaves the audience with one understandable next action.",
            ]
        specs = [
            ("cinema_hero", "THE NEED", "Start with the real problem", "customer product use environment closeup", "dolly_push", "boom"),
            ("editorial_montage", "THE PRODUCT", "Show the product in context", "authentic product surface macro detail", "pan_left", "whoosh"),
            ("process_diagram", "THE DEMO", "Make the feature tangible", "real product interface interaction recording", "zoom_in", "pulse"),
            ("split_compare", "THE DIFFERENCE", "Show the meaningful distinction", "before after product workflow comparison", "pan_right", "whoosh"),
            ("cinema_outro", "NEXT STEP", "Close with a clear action", "product hero natural studio detail", "zoom_out", "boom"),
        ]
    elif kind in {"technology", "explainer"}:
        if is_hinglish:
            blocks = [
                f"Yeh film {topic} ke peeche ka real problem ya question identify karti hai.",
                "Process ko chalane wale physical ya digital components ko clearly dikhayein.",
                "Information, materials ya decisions system mein kis order se move karte hain, samjhayen.",
                "Ek practical example ke saath un limitations ko batayein jo result badal sakti hain.",
                "Ending mein viewer ke liye iska real-world meaning clear karein.",
            ]
            extensions = [
                "Decorative shapes se better hai actual interface ya physical demonstration dikhana.",
                "Technical terms ko usi waqt explain karein jab viewer ko unki zaroorat ho.",
                "System kya karne ke liye bana hai aur practically kya kar sakta hai, dono alag rakhein.",
                "Input, process aur output dikhayein taaki cause aur effect clear ho.",
                "Jahan method fail ho sakta hai, wahan ek counterexample use karein.",
                "Final takeaway opening mein uthaye gaye question ka jawab de.",
            ]
        else:
            blocks = [
                f"This film investigates {topic} by identifying the real problem or question behind it.",
                "Show the physical or digital components that make the process work.",
                "Explain how information, materials or decisions move through the system in order.",
                "Use one concrete example and identify the limitations that change the result.",
                "Finish with the practical consequence for someone using or learning the technology.",
            ]
            extensions = [
                "A real interface or physical demonstration is more useful than a decorative floating diagram.",
                "Define unfamiliar terms at the moment they become necessary, not in a long opening lecture.",
                "Separate what the system is designed to do from what it can reliably do in practice.",
                "Show the input, the process and the output so the viewer can follow cause and effect.",
                "Include a counterexample when it helps explain where the method stops working.",
                "The final takeaway should answer the question raised in the opening scene.",
            ]
        specs = [
            ("cinema_hero", "THE QUESTION", "What does it actually do", "real hardware lab environment", "dolly_push", "boom"),
            ("editorial_montage", "THE COMPONENTS", "Look inside the system", "macro circuit board components inspection", "pan_left", "whoosh"),
            ("process_diagram", "THE MECHANISM", "Follow the information flow", "technical process schematic sequence", "zoom_in", "pulse"),
            ("data_viz", "THE EVIDENCE", "Measure what can be measured", "software interface actual metrics display", "pan_right", "whoosh"),
            ("split_compare", "THE LIMITS", "Understand the tradeoffs", "technology use case comparison scene", "zoom_out", "pulse"),
            ("cinema_outro", "THE IMPACT", "Why this changes the workflow", "datacenter server infrastructure monitoring room", "dolly_push", "boom"),
        ]
    else:
        if is_hinglish:
            blocks = [
                f"{topic} ko samajhne ke liye pehle ek real question se shuru karein, generic introduction se nahi.",
                f"Ek specific example dikhayein jo {topic} ko turant understandable banaye.",
                "Important mechanism ya sequence ko natural order mein explain karein.",
                "Ek counterpoint ya detail dikhayein jo viewer ka perspective badalti hai.",
                "Ending mein ek practical takeaway dein jo explanation se logically nikalta hai.",
            ]
            extensions = [
                "Viewer ko utna context dein jitna samajhne ke liye zaroori hai.",
                "Main idea ko visible banane ke liye real object, action ya situation use karein.",
                "Apni interpretation ko verified facts se clearly alag rakhein.",
                "Ek useful counterpoint explanation ko zyada credible banata hai.",
                "Reliable source ke bina statistics ya quotations add na karein.",
                "Conclusion mein naya meaning dein, opening line ko repeat na karein.",
            ]
        else:
            blocks = [
                f"Start with the most interesting real question about {topic}, not a generic introduction.",
                f"Show a specific example or scene that makes {topic} immediately understandable.",
                "Explain the important mechanism or sequence in a natural order.",
                "Introduce a counterpoint or detail that changes how the viewer sees the subject.",
                "End with one practical takeaway that follows from the explanation.",
            ]
            extensions = [
                "Give the viewer enough context to understand why this moment or detail matters.",
                "Use a concrete object, action or situation to make the main idea visible.",
                "Keep interpretation separate from details that can actually be verified.",
                "A useful counterpoint makes the explanation more credible and less predictable.",
                "Avoid adding statistics or quotations unless a reliable source supplied them.",
                "The conclusion should add meaning rather than repeat the opening sentence.",
            ]
        specs = [
            ("cinema_hero", "THE HOOK", "Open on a specific moment", "subject documentary establishing scene", "dolly_push", "boom"),
            ("editorial_montage", "THE DETAIL", "Show the evidence up close", "authentic macro detail photography", "pan_left", "whoosh"),
            ("process_diagram", "THE MECHANISM", "Make the process visible", "topic process demonstration sequence", "zoom_in", "pulse"),
            ("data_viz", "THE CONTEXT", "Add useful supporting context", "relevant real world information display", "pan_right", "whoosh"),
            ("split_compare", "THE COUNTERPOINT", "Show what changes the view", "contrasting real world situation", "zoom_out", "pulse"),
            ("cinema_outro", "THE TAKEAWAY", "Finish on the practical meaning", "authentic subject architectural environment", "dolly_push", "boom"),
        ]

    narration_parts = list(blocks)
    for extension in extensions:
        if len(" ".join(narration_parts).split()) >= max(35, min_words):
            break
        narration_parts.append(extension)
    narration = " ".join(narration_parts)

    topic_subject = topic.split()[:2]
    middle_specs = list(specs[1:-1])
    rng.shuffle(middle_specs)
    specs = specs[:1] + middle_specs + specs[-1:]
    scenes = []
    for index, (scene_type, kicker, headline, visual_hint, motion, cue) in enumerate(specs):
        query_words = topic_subject + visual_hint.split()[:5]
        visual_query = " ".join(query_words[:7])
        if len(visual_query.split()) < 4:
            visual_query = " ".join((visual_query + " documentary footage closeup wide").split()[:7])
        scenes.append({
            "type": scene_type,
            "weight": 1.0,
            "kicker": kicker,
            "headline": headline,
            "subline": topic if index in {0, len(specs) - 1} else "",
            "visualQuery": visual_query,
            "cameraMotion": motion,
            "sfxCue": cue,
            # Even the degraded fallback is an illustrated explainer. Fetching
            # literal stock photos for generic words produced protest footage and
            # gramophones under a finance script, so the fallback is graphic-only.
            "mediaMode": "graphic",
        })
    return {
        "title": f"{topic.title()} | Studio Production",
        "brandTag": brand,
        "themeColor": color,
        "mode": mode,
        "narration": narration,
        "hook": specs[0][2],
        "hookType": {
            "market_update": "stake",
            "commercial": "stake",
            "technology": "question",
            "explainer": "question",
            "travel": "reveal",
            "story": "reveal",
        }.get(kind, "contradiction"),
        "scenes": scenes,
        "degradedMode": True,
    }



def build_fallback_storyboard(
    prompt: str,
    brand: str,
    color: str,
    mode: str,
    is_hinglish: bool,
    min_words: int = 60,
    max_words: int | None = None,
) -> dict:
    """Subject-led degraded storyboard, rotated by the current production key.

    This is still an authored fallback, never a claim of researched reporting,
    but it no longer reuses one fixed narrative and one fixed set of shots for
    every request of the same topic class.
    """
    return build_varied_storyboard(
        prompt,
        brand,
        color,
        mode,
        is_hinglish,
        min_words=min_words,
        job_id=JOB_ID,
        max_words=max_words,
    )


def harden_script_storyboard(
    storyboard: dict,
    script: str,
    *,
    brand: str = "",
    color: str = "#A8B2C0",
    mode: str = "shorts",
    is_hinglish: bool = False,
    job_id: str = "",
) -> dict:
    """Keep a script-mode scene plan media-capable, concise and text-rich.

    Models sometimes return all-graphic cards with no visual data even when the
    script names concrete filmable action. The user script still wins; replace
    only that weak scene plan with the script-faithful visual plan.
    """
    scenes = storyboard.get("scenes") if isinstance(storyboard, dict) else None
    if not isinstance(scenes, list) or not scenes:
        scenes = []
    media_capable = sum(
        1 for scene in scenes
        if isinstance(scene, dict)
        and str(scene.get("mediaMode", "")).casefold() in {"image", "video"}
    )
    rich = sum(
        1 for scene in scenes
        if isinstance(scene, dict)
        and (
            scene.get("bullets") or scene.get("barValues")
            or scene.get("leftLabel") or scene.get("rightLabel")
            or scene.get("statValue")
        )
    )
    if (
        4 <= len(scenes) <= 8
        and media_capable == len(scenes)
        and rich >= len(scenes) - 1
    ):
        return storyboard
    repair = build_script_storyboard(
        script,
        brand,
        color,
        mode,
        is_hinglish,
        job_id=job_id,
    )
    provider = str(storyboard.get("storyboardProvider", "")) if isinstance(storyboard, dict) else ""
    updated = {**(storyboard if isinstance(storyboard, dict) else {})}
    updated["scenes"] = repair["scenes"]
    updated["scriptScenePlan"] = "script-derived-repair"
    if provider:
        updated["storyboardProvider"] = f"{provider}+script-scene-repair"
    print(
        "Script scene plan repaired: "
        f"old={len(scenes)} scenes/{media_capable} media/{rich} rich -> "
        f"new={len(repair['scenes'])} scenes, script-faithful visuals."
    )
    return updated


def generate_storyboard(
    prompt: str,
    sys_prompt: str,
    min_narration_words: int,
    brand: str = "",
    color: str = "#A8B2C0",
    mode: str = "shorts",
    is_hinglish: bool = False,
    variation_key: str = "",
    script_mode: bool = False,
    max_narration_words: int | None = None,
    market_snapshot: dict | None = None,
    request_mode: str = "standard",
    script_text: str = "",
) -> dict:
    # House minimum is 60 words for the default runtime. When a caller passes an
    # explicit shorter-duration minimum (for example 52 words for a 24-second
    # reel), honour it instead of rejecting a script the brief itself asked for.
    floor = 60 if min_narration_words <= 5 else 30
    minimum_words = max(1 if script_mode else floor, min_narration_words)
    variation_key = variation_key or JOB_ID
    variation_instruction = (
        f"\n\nCreative variation key: {variation_key}. This is a new production. "
        "Choose a fresh narrative angle, examples, shot sequence and visual treatment. "
        "Do not reuse a generic template or mention this key."
    )
    user_prompt = f"{prompt}{variation_instruction}"

    # 1) Optional self-hosted Ollama brain (works in Colab or on a reachable private server).
    ollama_base = os.environ.get("OLLAMA_BASE_URL", "").strip().rstrip("/")
    if ollama_base:
        model = os.environ.get("OLLAMA_MODEL", "gemma4:26b")
        try:
            response = requests.post(
                f"{ollama_base}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "format": "json",
                    "stream": False,
                    "options": {"temperature": 0.88},
                },
                timeout=120,
            )
            response.raise_for_status()
            raw = response.json().get("message", {}).get("content", "")
            result = validate_storyboard(
                clean_json_response(raw), minimum_words,
                editorial_quality_check=not script_mode,
            )
            result["storyboardProvider"] = f"ollama:{model}"
            print(f"Creative director used self-hosted Ollama ({model}).")
            return result
        except Exception as error:
            print(f"Ollama director unavailable; trying Gemini/Pollinations: {error}")

    # 2) Prefer the configured Gemini API over the keyless generic provider.
    # Multiple free-tier keys can be supplied as GEMINI_API_KEYS or
    # GEMINI_API_KEY_1..N; each model tries the available keys in rotation.
    gemini_keys = list(dict.fromkeys([
        key for key in [GEMINI_API_KEY, *keys_from_env("GEMINI_API_KEY")] if key
    ]))
    gemini_pool = KeyPool(gemini_keys)
    if gemini_pool and os.environ.get("PREFER_GEMINI", "1").casefold() not in {"0", "false", "no"}:
        models = list(dict.fromkeys([
            os.environ.get("GEMINI_MODEL", "gemini-3.8-flash"),
            "gemini-3.5-flash-lite",
            "gemini-3.6-flash",
        ]))
        for model_id in models:
            if time.time() < _GEMINI_MODEL_COOLDOWN.get(model_id, 0.0):
                print(f"Gemini {model_id} is cooling down after a rate limit; trying next model.")
                continue
            attempted = False
            for api_key in gemini_pool.candidates():
                attempted = True
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
                    response = requests.post(
                        url,
                        headers={
                            "Content-Type": "application/json",
                            "x-goog-api-key": api_key,
                        },
                        json={
                            "systemInstruction": {"parts": [{"text": sys_prompt}]},
                            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                            "generationConfig": {
                                "responseMimeType": "application/json",
                                "maxOutputTokens": 8192,
                            },
                        },
                        timeout=75,
                    )
                    if response.status_code != 200:
                        print(
                            f"Gemini {model_id} returned HTTP {response.status_code}: "
                            f"{response.text[:180]}"
                        )
                        if response.status_code in {401, 403, 429, 500, 502, 503, 504}:
                            gemini_pool.mark_failure(api_key, response.status_code)
                        if response.status_code in {402, 429}:
                            delay = _gemini_retry_delay(response.text)
                            _GEMINI_MODEL_COOLDOWN[model_id] = time.time() + delay
                            print(
                                f"Gemini {model_id} is rate-limited; cooling this model "
                                f"for {delay:.0f}s instead of retrying every production."
                            )
                        # A 402 model limit often clears on a different model,
                        # so keep the key available for the next variant.
                        continue
                    raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
                    result = validate_storyboard(
                clean_json_response(raw), minimum_words,
                editorial_quality_check=not script_mode,
            )
                    result["storyboardProvider"] = f"gemini:{model_id}"
                    _GEMINI_MODEL_COOLDOWN.pop(model_id, None)
                    gemini_pool.mark_success(api_key)
                    print(f"Creative director used Gemini ({model_id}).")
                    return result
                except Exception as error:
                    print(f"Gemini {model_id} unavailable; trying next provider: {error}")
            if not attempted:
                break

    # 3) Free OpenAI-compatible providers (GitHub Models, Groq, OpenRouter,
    # Mistral, Cerebras, or a custom endpoint) with key rotation.
    if free_llm_providers():
        free_prompt = (
            f"{user_prompt}\n\nReturn one complete, valid JSON object only. "
            "Do not wrap it in Markdown and do not omit the narration or scenes."
        )
        try:
            free_result = generate_free_llm_json(sys_prompt, free_prompt)
        except Exception as error:
            free_result = None
            print(f"Free LLM provider chain failed: {error}")
        if free_result:
            raw, provider_label = free_result
            try:
                result = validate_storyboard(
                clean_json_response(raw), minimum_words,
                editorial_quality_check=not script_mode,
            )
                result["storyboardProvider"] = f"free-llm:{provider_label}"
                print(f"Creative director used free LLM provider ({provider_label}).")
                return result
            except Exception as error:
                print(f"Free LLM storyboard failed validation; trying Pollinations: {error}")

    # 4) Keyless Pollinations. The OpenAI-compatible POST endpoint is tried
    # first because `response_format: json_object` yields a complete, valid
    # storyboard far more reliably than embedding a long prompt in a GET URL.
    # That reliability is what keeps a keyless production on a real,
    # topic-specific script instead of the generic degraded template. A 402
    # means the shared free-tier budget is exhausted, so it is respected
    # immediately; transport/server failures fall through to the GET endpoint.
    pollinations_error = None
    free_model = os.environ.get("POLLINATIONS_TEXT_MODEL", "openai")
    json_instruction = (
        "\n\nReturn one complete, valid JSON object only. "
        "Do not wrap it in Markdown and do not omit the narration or scenes."
    )
    free_tier_exhausted = False
    # Keep the keyless request small enough for the public gateway. Full
    # context is still sent to keyed providers; an oversized body is what made
    # Pollinations answer 413/414 while every other provider was rate-limited.
    post_system = sys_prompt[:6000]
    post_prompt = f"{user_prompt[:6000]}{json_instruction}"
    for post_attempt in range(2):
        try:
            post_response = requests.post(
                "https://text.pollinations.ai/openai",
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "cinema-studio/1.0",
                },
                json={
                    "model": free_model,
                    "messages": [
                        {"role": "system", "content": post_system},
                        {"role": "user", "content": post_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "max_tokens": 8192,
                    "temperature": 0.9,
                },
                timeout=75,
            )
            if post_response.status_code == 200:
                payload = post_response.json()
                choices = payload.get("choices") or []
                raw = (
                    choices[0].get("message", {}).get("content", "")
                    if choices else str(payload)
                )
                try:
                    result = validate_storyboard(
                        clean_json_response(str(raw)), minimum_words,
                        editorial_quality_check=not script_mode,
                    )
                except ValueError as error:
                    pollinations_error = str(error)
                    if post_attempt == 0:
                        post_prompt = (
                            f"{user_prompt}{json_instruction}\n\n"
                            f"The previous response was invalid: {error}. Return a fresh, "
                            f"complete JSON object with at least {minimum_words} narration "
                            "words and visually distinct, topic-specific scenes. "
                            "Do not shorten the narration."
                        )
                        print("Pollinations storyboard failed validation; retrying once with an explicit minimum.")
                        continue
                    break
                result["storyboardProvider"] = "pollinations:openai"
                print("Creative director used keyless Pollinations (openai JSON mode).")
                return result
            pollinations_error = f"HTTP {post_response.status_code}: {post_response.text[:180]}"
            if post_response.status_code == 402:
                free_tier_exhausted = True
                print(
                    "Pollinations free tier is exhausted (HTTP 402); "
                    "skipping the GET retry and using the explicit fallback."
                )
            else:
                print(f"Pollinations POST status {post_response.status_code}; trying GET.")
            break
        except Exception as error:
            pollinations_error = str(error)
            print(f"Pollinations POST unavailable; trying GET: {error}")
            break

    retry_prompt = f"{user_prompt}\n\nRespond with valid JSON only."
    if not free_tier_exhausted:
        for attempt in range(2):
            try:
                prompt_text = f"{sys_prompt}\n\n{retry_prompt}"
                params = {
                    "model": free_model,
                    "json": "true",
                    "seed": stable_visual_seed(JOB_ID, attempt, retry_prompt),
                }
                # The GET endpoint carries the prompt in the URL. Gateways reject
                # URLs above a few kilobytes (HTTP 414), so keep the path prompt
                # short and send the director notes only when they still fit.
                path_prompt = prompt_text
                if len(urllib.parse.quote(path_prompt, safe="")) > 2800:
                    path_prompt = retry_prompt[:1800]
                system_note = sys_prompt[:1200]
                if len(urllib.parse.quote(path_prompt, safe="")) + len(urllib.parse.quote(system_note, safe="")) < 5200:
                    params["system"] = system_note
                url = "https://text.pollinations.ai/" + urllib.parse.quote(path_prompt, safe="")
                response = requests.get(
                    url,
                    params=params,
                    headers={"User-Agent": "cinema-studio/1.0"},
                    timeout=90,
                )
                if response.status_code == 429 and attempt == 0:
                    pollinations_error = f"HTTP 429: {response.text[:180]}"
                    print("Pollinations free tier is busy; waiting 50s for one retry.")
                    time.sleep(50)
                    continue
                if response.status_code != 200:
                    pollinations_error = f"HTTP {response.status_code}: {response.text[:180]}"
                    print(f"Pollinations GET status {response.status_code}; moving to fallback.")
                    break
                raw = response.text
                if not raw.lstrip().startswith(("{", "[")):
                    raise ValueError("Pollinations returned prose instead of JSON.")
                result = validate_storyboard(
                clean_json_response(raw), minimum_words,
                editorial_quality_check=not script_mode,
            )
                result["storyboardProvider"] = f"pollinations-get:{free_model}"
                print(f"Creative director used keyless Pollinations GET ({free_model}).")
                return result
            except Exception as error:
                pollinations_error = str(error)
                print(f"Pollinations GET attempt {attempt + 1} failed: {error}")
                retry_prompt = (
                    f"{user_prompt}\n\nThe last response failed validation. Return a fresh, "
                    f"complete JSON object with at least {minimum_words} narration words and "
                    "visually distinct, topic-specific scenes. Do not shorten the narration."
                )

    detail = f" Provider diagnostic: {pollinations_error}" if pollinations_error else ""
    print(f"All AI storyboard providers unavailable; using explicit degraded fallback.{detail}")
    if request_mode in {"news", "daily"} and (market_snapshot or {}).get("available"):
        grounded = build_news_storyboard(
            prompt,
            market_snapshot or {},
            brand=brand,
            color=color,
            mode=mode,
            is_hinglish=is_hinglish,
            seed=variation_key or JOB_ID,
        )
        if grounded:
            print("Using grounded IFX news fallback from the live wire.")
            return validate_storyboard(
                grounded, 1 if script_mode else min(35, minimum_words),
                editorial_quality_check=not script_mode,
            )
    if script_mode:
        script_source = script_text.strip() or prompt
        fallback = build_script_storyboard(
            script_source,
            brand,
            color,
            mode,
            is_hinglish,
            job_id=variation_key or JOB_ID,
            max_words=max_narration_words,
        )
        print("Using script-faithful fallback storyboard; narration is unchanged.")
    else:
        fallback = build_fallback_storyboard(
            prompt,
            brand,
            color,
            mode,
            is_hinglish,
            min_words=minimum_words,
            max_words=max_narration_words,
        )
    return validate_storyboard(
        fallback, 1 if script_mode else min(35, minimum_words),
        editorial_quality_check=not script_mode,
    )




_GRADIO_VIDEO_SCRIPT = r"""
import os
import shutil
import sys
import requests
from gradio_client import Client

space, prompt, width, height, output_path, timeout = sys.argv[1:]
timeout = float(timeout)
client = Client(
    space,
    httpx_kwargs={"timeout": timeout},
    verbose=False,
    analytics_enabled=False,
)
job = client.submit(
    prompt,
    "blurry, distorted, flicker, captions, text, watermark",
    None,
    None,
    int(height),
    int(width),
    "text-to-video",
    2.0,
    9,
    42,
    True,
    1.0,
    False,
    api_name="/text_to_video",
)
result = job.result(timeout=timeout)
video = result[0] if isinstance(result, (tuple, list)) else result
if isinstance(video, dict):
    video = video.get("path") or video.get("url")
if hasattr(video, "path"):
    video = video.path
if not isinstance(video, str) or not video:
    raise RuntimeError("The Gradio Space returned no video path.")
if video.startswith(("http://", "https://")):
    response = requests.get(video, timeout=min(timeout, 12))
    response.raise_for_status()
    if len(response.content) <= 50000 or b"ftyp" not in response.content[:32]:
        raise RuntimeError("The Gradio Space returned an invalid or undersized MP4.")
    with open(output_path, "wb") as target:
        target.write(response.content)
else:
    if not os.path.isfile(video):
        raise RuntimeError("The Gradio Space output file is missing.")
    shutil.copyfile(video, output_path)
"""


def _is_valid_mp4(path: str) -> bool:
    if not os.path.isfile(path) or os.path.getsize(path) <= 50_000:
        return False
    with open(path, "rb") as video_file:
        if b"ftyp" not in video_file.read(32):
            return False
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return True
    try:
        result = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=format_name",
                "-of",
                "default=nw=1:nk=1",
                path,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and "mp4" in result.stdout.lower()


def try_generate_ai_video_clip(
    prompt: str,
    idx: int,
    orientation: str,
    out_mp4: str,
) -> bool:
    global _AI_VIDEO_COOLDOWN_UNTIL
    if os.environ.get("CINEMA_OFFLINE") == "1":
        return False
    cache = MediaAssetCache()
    cached = cache.get(
        prompt, orientation, expected_kind="video", variation=JOB_ID
    )
    if cached:
        cached_path, _ = cached
        os.makedirs(os.path.dirname(out_mp4) or ".", exist_ok=True)
        shutil.copyfile(cached_path, out_mp4)
        cached_license = Path(str(cached_path) + ".license.json")
        if cached_license.is_file():
            shutil.copyfile(cached_license, Path(out_mp4 + ".license.json"))
        print(f"Using this production's cached motion clip for scene {idx}.")
        return _is_valid_mp4(out_mp4)

    os.makedirs(os.path.dirname(out_mp4) or ".", exist_ok=True)

    # First use an optional user-configured ComfyUI workflow. It may run on Colab,
    # a self-hosted GPU or another reachable machine; it is never assumed to exist.
    try:
        comfy_outputs = generate_from_environment(
            prompt,
            os.path.dirname(out_mp4) or "public/media",
            media_kind="video",
            seed=stable_visual_seed(JOB_ID, idx, prompt),
        )
        for candidate in comfy_outputs:
            if candidate.suffix.lower() == ".mp4" and _is_valid_mp4(str(candidate)):
                shutil.copyfile(candidate, out_mp4)
                if _is_valid_mp4(out_mp4):
                    cache.store(prompt, orientation, out_mp4, "video", variation=JOB_ID)
                    print(f"Generated scene {idx} motion with configured ComfyUI.")
                    return True
    except Exception as error:
        print(f"Optional ComfyUI video route unavailable for scene {idx}: {error}")

    # Always run the bounded footage waterfall. Pexels/Pixabay self-skip when
    # keys are absent; Wikimedia Commons and Internet Archive remain keyless.
    try:
        if fetch_best_real_video(
            prompt, out_mp4, orientation, variation=JOB_ID, job_id=JOB_ID,
            ledger=_media_memory() if _media_memory_enabled() else None,
        ):
            if _is_valid_mp4(out_mp4):
                cache.store(prompt, orientation, out_mp4, "video", variation=JOB_ID)
                print(f"Generated scene {idx} licensed/stock cinematography via media waterfall.")
                return True
    except Exception as error:
        print(f"Licensed/stock video route for scene {idx}: {error}")

    if time.time() < _AI_VIDEO_COOLDOWN_UNTIL:
        print(
            f"AI motion providers are cooling down; scene {idx} will use real "
            "licensed footage or a designed still."
        )
        return False

    deadline = time.monotonic() + max(15, int(os.environ.get("CINEMA_VIDEO_CLIP_TIMEOUT", "45")))
    width, height = (832, 480) if orientation == "landscape" else (480, 832)
    video_prompt = (
        f"{prompt}, topic-specific documentary cinematography, "
        "coherent physical movement, natural camera motion, no text, no watermark"
    )
    encoded_prompt = urllib.parse.quote(video_prompt, safe="")
    model = os.environ.get("CINEMA_POLLINATIONS_VIDEO_MODEL", "wan")
    video_url = (
        f"https://video.pollinations.ai/prompt/{encoded_prompt}"
        f"?model={urllib.parse.quote(model)}&width={width}&height={height}"
    )

    try:
        response = requests.get(
            video_url,
            headers={"Accept": "video/mp4"},
            timeout=(4, min(18, max(1, deadline - time.monotonic()))),
        )
        if response.status_code == 200 and len(response.content) <= 80_000_000:
            with open(out_mp4, "wb") as output_file:
                output_file.write(response.content)
            if _is_valid_mp4(out_mp4):
                cache.store(prompt, orientation, out_mp4, "video", variation=JOB_ID)
                print(f"Generated scene {idx} video with Pollinations.")
                return True
        print(f"Pollinations video unavailable for scene {idx}: HTTP {response.status_code}.")
        _AI_VIDEO_COOLDOWN_UNTIL = time.time() + 600
    except (requests.RequestException, OSError) as error:
        print(f"Pollinations video unavailable for scene {idx}: {error}")
        _AI_VIDEO_COOLDOWN_UNTIL = time.time() + 600
    if os.path.isfile(out_mp4):
        os.remove(out_mp4)

    remaining = deadline - time.monotonic()
    if remaining <= 1:
        return False
    try:
        result = subprocess.run(
            [
                sys.executable, "-c", _GRADIO_VIDEO_SCRIPT,
                os.environ.get("CINEMA_LTX_SPACE", "Lightricks/ltx-video-distilled"),
                video_prompt, str(width), str(height), out_mp4,
                str(max(1, int(remaining))),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=remaining,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"Gradio video generation timed out or failed for scene {idx}: {error}")
        if os.path.isfile(out_mp4):
            os.remove(out_mp4)
        return False

    if result.returncode == 0 and _is_valid_mp4(out_mp4):
        cache.store(prompt, orientation, out_mp4, "video", variation=JOB_ID)
        print(f"Generated scene {idx} video with Hugging Face ZeroGPU.")
        _AI_VIDEO_COOLDOWN_UNTIL = 0.0
        return True
    if os.path.isfile(out_mp4):
        os.remove(out_mp4)
    detail = result.stderr.strip().splitlines()[-1:] if result.stderr else []
    detail_text = detail[0] if detail else ""
    print(
        f"Hugging Face video unavailable for scene {idx}"
        + (f": {detail_text[:240]}" if detail_text else ".")
    )
    # A ZeroGPU quota rejection will repeat for every scene and cannot be
    # repaired inside this production. Stop paying the retry cost.
    _AI_VIDEO_COOLDOWN_UNTIL = time.time() + (1800 if "quota" in detail_text.casefold() else 600)
    return False


_VISUAL_STOP_WORDS = {
    "a", "an", "and", "at", "by", "for", "from", "in", "into", "of", "on",
    "over", "the", "through", "to", "under", "with", "one", "cinematic", "photorealistic",
    "realistic", "wide", "close", "shot", "studio", "light", "lighting",
    "macro", "closeup", "close-up", "photography", "footage", "clip", "authentic",
    "overhead", "view", "angle", "marks", "mark", "camera", "frame", "scene",
    "background", "foreground", "perspective", "composition",
}
_REJECT_MEDIA_TERMS = re.compile(
    r"\b(?:anime|cartoon|illustration|clip[ -]?art|vector|icon|logo|"
    r"portrait|headshot|manga|drawing)\b",
    re.IGNORECASE,
)


def _visual_subject_terms(query: str) -> list[str]:
    terms = list(dict.fromkeys(
        term.lower()
        for term in re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", query)
        if term.lower() not in _VISUAL_STOP_WORDS
    ))
    if len(terms) <= 5:
        return terms
    # Keep the concept at the head and the physical subject at the tail. The
    # previous first-five cut routinely dropped the visual head noun (for
    # example "pump" from "grocery receipts rent bill fuel pump"), which made
    # both relevance checks and Openverse searches match the wrong subject.
    return list(dict.fromkeys([*terms[:2], *terms[-3:]]))


def _frame_still(relative_path: str, orientation: str) -> None:
    """Crop a downloaded still to the delivery frame with face-aware headroom."""
    if not relative_path:
        return
    path = os.path.join("public", relative_path.replace("/", os.sep))
    try:
        upscale = upscale_still(path, scale=2)
        if upscale.get("applied"):
            print(f"Upscaled {relative_path} with {upscale.get('method')}.")
        if frame_image(path, orientation):
            print(f"Framed {relative_path} for {orientation} delivery.")
    except (OSError, ValueError, TypeError) as error:
        print(f"Smart framing skipped for {relative_path}: {error}")


def _refine_visual_queries(scenes: list[dict], topic: str) -> list[dict]:
    """Use a second free model to turn abstract shot ideas into filmable subjects.

    Only the optional visual query is changed. Narration, headlines and timing
    remain authored by the first director, so this pass cannot desynchronise the
    voiceover. A rewrite must stay on the same subject and must not duplicate a
    query already used in the film.
    """
    if not scenes:
        return scenes
    if os.environ.get("CINEMA_FREE_VISUAL_REVIEW", "1").casefold() in {"0", "false", "no"}:
        return scenes
    if not free_llm_providers():
        return scenes
    request = {
        "topic": str(topic)[:600],
        "scenes": [
            {
                "index": index,
                "headline": str(scene.get("headline", ""))[:180],
                "visualQuery": str(scene.get("visualQuery", ""))[:180],
            }
            for index, scene in enumerate(scenes)
        ],
    }
    system_prompt = (
        "You are a senior documentary shot planner. Rewrite every visualQuery as "
        "a concrete, filmable physical subject that a real camera could capture "
        "today: a place, object, action, person at work, or measurable evidence. "
        "Keep the scene's original meaning and topic. Remove abstractions such as "
        "concept, idea, impact, future, growth or success unless a physical object "
        "is also present. Never repeat a query between scenes. Use 2 to 8 plain "
        "English words, no camera jargon, no punctuation, no proper-noun pileups."
    )
    user_prompt = (
        json.dumps(request, ensure_ascii=False)
        + '\n\nReturn exactly {"scenes":[{"index":0,"visualQuery":"..."}]} '
        "with one entry for every scene index."
    )
    try:
        result = generate_free_llm_json(
            system_prompt,
            user_prompt,
            timeout=50,
            temperature=0.35,
            max_tokens=1800,
        )
    except Exception as error:
        print(f"Free visual-query review unavailable: {error}")
        return scenes
    if not result:
        return scenes
    content, provider_label = result
    payload = free_llm_json_payload(content)
    updates = payload.get("scenes") if isinstance(payload, dict) else None
    if not isinstance(updates, list):
        print("Free visual-query review returned no usable scene list.")
        return scenes

    used = {
        str(scene.get("visualQuery", "")).strip().casefold()
        for scene in scenes
        if str(scene.get("visualQuery", "")).strip()
    }
    changed = 0
    for update in updates:
        if not isinstance(update, dict):
            continue
        index = update.get("index")
        if not isinstance(index, int) or not 0 <= index < len(scenes):
            continue
        scene = scenes[index]
        old_query = str(scene.get("visualQuery", "")).strip()
        query = re.sub(r"\s+", " ", str(update.get("visualQuery") or "")).strip()
        word_count = len(query.split())
        if not 2 <= word_count <= 12:
            continue
        if _REJECT_MEDIA_TERMS.search(query):
            continue
        if query.casefold() in used:
            continue
        new_terms = set(_visual_subject_terms(query))
        if len(new_terms) < 2:
            continue
        old_terms = set(_visual_subject_terms(old_query))
        old_is_abstract = (
            resolve_concrete_subject(old_query).casefold() != old_query.casefold()
        )
        if old_terms and not (old_terms & new_terms) and not old_is_abstract:
            # A completely unrelated rewrite is more dangerous than a slightly
            # generic original. Keep the director's subject unless the original
            # was abstract enough for a concrete replacement.
            continue
        used.discard(old_query.casefold())
        used.add(query.casefold())
        scene["visualQuery"] = query
        scene["visualQuerySource"] = f"free-llm:{provider_label}"
        changed += 1
    if changed:
        print(
            f"Free LLM refined {changed}/{len(scenes)} visual queries "
            f"with {provider_label}."
        )
    return scenes


def _subject_match_count(title: str, query: str) -> int:
    if _REJECT_MEDIA_TERMS.search(title):
        return 0
    terms = _visual_subject_terms(query)
    haystack = title.casefold()
    return sum(1 for term in terms if _word_in(term, haystack))


def _matches_visual_subject(title: str, query: str, minimum: int = 1) -> bool:
    if _REJECT_MEDIA_TERMS.search(title):
        return False
    terms = _visual_subject_terms(query)
    if not terms:
        return False
    matches = _subject_match_count(title, query)
    if matches >= minimum:
        return True
    # A single match is acceptable only when it is the visual head of the
    # query (the final noun). This keeps "fuel pump" but rejects a random
    # political rally that only mentions the word "funding".
    return bool(terms) and matches >= 1 and _word_in(terms[-1], title.casefold())


def _license_is_reusable(metadata: dict) -> bool:
    values = [
        metadata.get("licenseurl", ""),
        metadata.get("rights", ""),
        metadata.get("LicenseShortName", ""),
    ]
    for value in values:
        if isinstance(value, dict):
            value = value.get("value", "")
        plain = re.sub(r"<[^>]+>", " ", str(value)).lower()
        if "public domain" in plain or "cc0" in plain or "creativecommons.org/publicdomain/zero" in plain:
            return True
    return False


def _download_bounded(url: str, output_path: str, maximum_bytes: int = 15 * 1024 * 1024) -> bool:
    response = requests.get(
        url,
        headers={"User-Agent": "CinemaVideoStudio/1.0 (public-domain media fetcher)"},
        stream=True,
        timeout=(4, 10),
    )
    response.raise_for_status()
    declared_length = response.headers.get("Content-Length")
    if declared_length and int(declared_length) > maximum_bytes:
        return False

    written = 0
    try:
        with open(output_path, "wb") as output_file:
            iterator = getattr(response, "iter_content", None)
            chunks = iterator(chunk_size=64 * 1024) if callable(iterator) else [response.content]
            for chunk in chunks:
                if not chunk:
                    continue
                written += len(chunk)
                if written > maximum_bytes:
                    return False
                output_file.write(chunk)
    finally:
        close = getattr(response, "close", None)
        if callable(close):
            close()
    return written > 0


def _trim_video_clip(source_path: str, output_path: str, orientation: str) -> bool:
    width, height = (832, 480) if orientation == "landscape" else (480, 832)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    try:
        subprocess.run(
            [
                _ffmpeg_executable(), "-y", "-i", source_path, "-t", "5",
                "-map", "0:v:0", "-vf",
                f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height}",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-movflags", "+faststart", output_path,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Could not trim public-domain video: {error}")
        return False
    return _is_valid_mp4(output_path)


def try_archive_org_video(
    query: str,
    idx: int,
    orientation: str,
    out_mp4: str,
) -> bool:
    if os.environ.get("CINEMA_OFFLINE") == "1":
        return False
    terms = _visual_subject_terms(query)
    if not terms:
        return False
    search_terms = " OR ".join(f"title:{term} OR subject:{term}" for term in terms[:3])
    try:
        response = requests.get(
            "https://archive.org/advancedsearch.php",
            params={
                "q": f"mediatype:movies AND ({search_terms})",
                "fl[]": ["identifier"],
                "rows": 5,
                "page": 1,
                "output": "json",
            },
            headers={"User-Agent": "CinemaVideoStudio/1.0"},
            timeout=(4, 8),
        )
        response.raise_for_status()
        documents = response.json().get("response", {}).get("docs", [])
        os.makedirs(os.path.dirname(out_mp4) or ".", exist_ok=True)
        for document in documents:
            identifier = document.get("identifier", "")
            if not re.fullmatch(r"[A-Za-z0-9._-]{1,120}", identifier):
                continue
            metadata_response = requests.get(
                f"https://archive.org/metadata/{identifier}",
                headers={"User-Agent": "CinemaVideoStudio/1.0"},
                timeout=(4, 8),
            )
            metadata_response.raise_for_status()
            metadata = metadata_response.json()
            metadata_block = metadata.get("metadata", {})
            if not _license_is_reusable(metadata_block):
                continue
            candidates = [
                entry for entry in metadata.get("files", [])
                if isinstance(entry.get("name"), str)
                and entry["name"].lower().endswith(".mp4")
                and 0 < int(entry.get("size", 0) or 0) <= 15 * 1024 * 1024
            ]
            # Archive.org search is fuzzy and can return a political rally for
            # a finance query because one word appears in a long description.
            # Require two subject matches (or the visual head noun) across the
            # title, identifier and clip filenames before downloading.
            archive_subject = " ".join([
                str(metadata_block.get("title", "")),
                identifier,
                " ".join(str(entry.get("name", "")) for entry in candidates[:4]),
            ])
            if not _matches_visual_subject(archive_subject, query, minimum=2):
                continue
            for entry in sorted(candidates, key=lambda item: int(item.get("size", 0))):
                encoded_name = urllib.parse.quote(entry["name"], safe="")
                source_url = f"https://archive.org/download/{identifier}/{encoded_name}"
                with tempfile.TemporaryDirectory() as temp_dir:
                    source_path = os.path.join(temp_dir, "archive-source.mp4")
                    if not _download_bounded(source_url, source_path):
                        continue
                    if _trim_video_clip(source_path, out_mp4, orientation):
                        print(f"Using Archive.org public-domain clip for scene {idx}: {identifier}")
                        return True
    except (requests.RequestException, ValueError, TypeError, OSError) as error:
        print(f"Archive.org video search failed for scene {idx}: {error}")
    return False


def _is_wikimedia_upload_url(url: str) -> bool:
    """True only for the exact Wikimedia upload host, never a lookalike URL."""
    try:
        host = (urllib.parse.urlparse(url).hostname or "").casefold()
    except ValueError:
        return False
    return host == "upload.wikimedia.org"


def _retry_after_seconds(response: requests.Response, default: float = 1.5) -> float:
    raw = response.headers.get("Retry-After", "") if response is not None else ""
    try:
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return max(0.5, min(5.0, value))


def _commons_pages(query: str, filetype: str, orientation: str = "landscape") -> dict:
    global _WIKIMEDIA_COOLDOWN_UNTIL, _COMMONS_LAST_REQUEST_AT
    if time.time() < _WIKIMEDIA_COOLDOWN_UNTIL:
        raise requests.RequestException("Wikimedia Commons rate-limit cooldown active")
    cache_key = (query.casefold(), filetype, orientation)
    if cache_key in _COMMONS_SEARCH_CACHE:
        return _COMMONS_SEARCH_CACHE[cache_key]
    # Space public API calls so one production never trips Commons' burst limit.
    wait = 0.75 - (time.time() - _COMMONS_LAST_REQUEST_AT)
    if wait > 0:
        time.sleep(wait)
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:{filetype} {query}",
        "gsrnamespace": 6,
        "gsrlimit": 12,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
        # Portrait crops need enough source pixels to survive a 9:16 slice.
        "iiurlwidth": 1440 if orientation == "landscape" else 1600,
        "format": "json",
    }
    response = None
    for attempt in range(2):
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params=params,
            headers={
                "User-Agent": (
                    "CinemaVideoStudio/1.0 "
                    "(Wikimedia Commons media search; contact: cinema-video-studio)"
                )
            },
            timeout=(4, 8),
        )
        _COMMONS_LAST_REQUEST_AT = time.time()
        if response.status_code != 429:
            break
        if attempt == 0:
            time.sleep(_retry_after_seconds(response, default=2.0))
            continue
        # One sustained rate-limit hit otherwise burns four requests per scene
        # across video and photo lookups. Back off and let Openverse supply the
        # remaining stills.
        _WIKIMEDIA_COOLDOWN_UNTIL = time.time() + 180
    response.raise_for_status()
    try:
        pages = response.json().get("query", {}).get("pages", {})
    except ValueError:
        _WIKIMEDIA_COOLDOWN_UNTIL = time.time() + 90
        raise requests.RequestException("Wikimedia Commons returned invalid JSON")
    _COMMONS_SEARCH_CACHE[cache_key] = pages
    if len(_COMMONS_SEARCH_CACHE) > 64:
        _COMMONS_SEARCH_CACHE.pop(next(iter(_COMMONS_SEARCH_CACHE)))
    return pages


def _commons_license(image_info: dict) -> tuple[bool, str]:
    metadata = image_info.get("extmetadata", {})
    license_meta = metadata.get("LicenseShortName", {})
    license_name = re.sub(
        r"<[^>]+>", "", str(license_meta.get("value", ""))
    ).strip().lower()
    return license_name in {"cc0", "public domain"}, license_name


def try_wikimedia_video(
    query: str,
    idx: int,
    orientation: str,
    out_mp4: str,
) -> bool:
    if os.environ.get("CINEMA_OFFLINE") == "1":
        return False
    try:
        for page in _commons_pages(query, "video").values():
            title = str(page.get("title", ""))
            if not _matches_visual_subject(title, query):
                continue
            image_info = (page.get("imageinfo") or [{}])[0]
            reusable, license_name = _commons_license(image_info)
            media_url = image_info.get("url")
            if not reusable or not media_url:
                continue
            with tempfile.TemporaryDirectory() as temp_dir:
                source_path = os.path.join(temp_dir, "commons-source")
                if not _download_bounded(media_url, source_path):
                    continue
                if _trim_video_clip(source_path, out_mp4, orientation):
                    print(
                        f"Using Wikimedia Commons {license_name} video for scene {idx}: {title}"
                    )
                    return True
    except (requests.RequestException, ValueError, TypeError, OSError) as error:
        print(f"Wikimedia Commons video search failed for scene {idx}: {error}")
    return False


_UNRELATED_EVENT_RE = re.compile(
    r"\b(?:marathon|half marathon|fun run|10k|5k|triathlon|cyclist|cycling|"
    r"swimmer|swimming|horse race|horse racing|dog race|sailing|regatta)\b",
    re.IGNORECASE,
)
_F1_QUERY_RE = re.compile(r"\b(?:formula\s*(?:1|one)|f1)\b", re.IGNORECASE)
_F1_EVIDENCE_RE = re.compile(
    r"\b(?:formula\s*(?:1|one)|f1|grand\s+prix|[a-z]{0,4}gp|monza)\b",
    re.IGNORECASE,
)


def _best_public_search_query(query: str) -> str:
    """Compress a shot direction into one short subject-led public search."""
    raw = str(query or "")
    lower = raw.casefold()
    if "pneumatic" in lower and "wheel" in lower and any(
        term in lower for term in ("gun", "nut")
    ):
        return "Formula One wheel gun"
    if _F1_QUERY_RE.search(lower):
        # Never drop the sport from a Formula 1 query: generic tail pairs
        # ("race car", "tyre change") return rally cars or 1930s grand prix
        # photos and make an F1 explainer look like archive footage.
        if "pit lane" in lower:
            return "Formula One race"
        if any(term in lower for term in ("tyre", "tire", "pit stop")):
            return "Formula One pit stop"
        if any(term in lower for term in ("pit crew", "crew", "mechanic", "garage")):
            return "Formula One pit crew"
        if any(term in lower for term in ("race car", "speeding", "car")):
            return "Formula One car"
        return "Formula One motorsport"
    terms = _visual_subject_terms(raw)
    if len(terms) >= 3:
        # Prefer the two head nouns at the end ("tyre change", "pit lane") and
        # fall back to the core middle pair when an -ing action word would make
        # the search noisy ("mechanics working" -> "garage mechanics").
        tail = terms[-2:]
        if not any(word.casefold().endswith("ing") for word in tail):
            return " ".join(tail)
        return f"{terms[1]} {terms[2]}"
    if terms:
        return " ".join(terms)
    return re.sub(r"\s+", " ", raw).strip()


def _fetch_wikimedia_photo(query: str, idx: int, orientation: str) -> tuple[str, str]:
    global _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL
    if time.time() < _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL:
        return "", "none"
    candidates: list[tuple[int, str, dict, str]] = []
    seen_titles: set[str] = set()
    # One subject-led request per scene. Commons search uses AND semantics, so
    # long cinematic phrases return zero hits and a long ladder burns the small
    # public rate limit before later scenes get a chance.
    search_query = _best_public_search_query(query)
    if time.time() >= _WIKIMEDIA_COOLDOWN_UNTIL:
        try:
            pages = _commons_pages(search_query, "bitmap", orientation)
        except (requests.RequestException, ValueError, TypeError) as error:
            print(f"Wikimedia photo search skipped for {search_query!r}: {error}")
            pages = {}
        for page in pages.values():
            title = str(page.get("title", ""))
            if title.casefold() in seen_titles or title.lower().endswith(".svg"):
                continue
            seen_titles.add(title.casefold())
            if _REJECT_MEDIA_TERMS.search(title) or _topic_rejects_visual(title):
                continue
            score = _openverse_score(title, [], search_query, strict=True)
            if score <= 0:
                continue
            image_info = (page.get("imageinfo") or [{}])[0]
            reusable, license_name = _commons_license(image_info)
            if not reusable:
                continue
            candidates.append((score, title, image_info, license_name))
    ranked = sorted(candidates, key=lambda item: (-item[0], item[1]))
    for _, title, image_info, license_name in _seeded_order(ranked, f"commons-{idx}-{query}"):
        fingerprint = MediaUsageLedger.wikimedia_fingerprint(title)
        if _media_used_recently(fingerprint):
            continue
        image_url = image_info.get("thumburl") or image_info.get("url")
        if not image_url or image_url.lower().split("?")[0].endswith(".svg"):
            continue
        image_response = None
        for attempt in range(2):
            try:
                image_response = requests.get(
                    image_url,
                    headers={
                        "User-Agent": (
                            "CinemaVideoStudio/1.0 "
                            "(Wikimedia Commons image fetch; contact: cinema-video-studio)"
                        )
                    },
                    timeout=(4, 8),
                )
            except requests.RequestException:
                break
            if image_response.status_code != 429:
                break
            if attempt == 0:
                time.sleep(_retry_after_seconds(image_response))
                continue
            _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL = time.time() + 180
            image_response = None
        if image_response is None:
            continue
        try:
            image_response.raise_for_status()
        except requests.RequestException:
            continue
        content_type = image_response.headers.get("Content-Type", "").lower()
        if len(image_response.content) <= 5000 or content_type not in {
            "image/jpeg", "image/png", "image/webp",
        }:
            continue
        suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[content_type]
        relative_path = f"media/scene_{idx}_photo{suffix}"
        path = os.path.join("public", relative_path.replace("/", os.sep))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as image_file:
            image_file.write(image_response.content)
        credit_title = re.sub(r"^File:", "", title).rsplit(".", 1)[0]
        SCENE_MEDIA_CREDITS[idx] = (
            f"{credit_title} · {license_name.upper()} · Wikimedia Commons"
        )
        _remember_media(fingerprint, query, "wikimedia")
        _frame_still(relative_path, orientation)
        print(f"Using Wikimedia Commons {license_name} photo for scene {idx}: {title}")
        return relative_path, "image"
    return "", "none"


_WIKIMEDIA_COOLDOWN_UNTIL = 0.0
_WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL = 0.0


_OPENVERSE_REJECT = re.compile(
    # Reject clearly non-photographic artefacts, not real objects. A banknote,
    # receipt, ledger, map or document photographed on a desk is exactly the
    # evidence a finance explainer needs; the old list rejected all of them.
    r"\b(?:mirror|painting|drawing|sketch|sculpture|statue|coat|dress|"
    r"uniform|costume|manuscript|postcard|greeting card|cartoon|illustration|"
    r"clip[ -]?art|logo|icon|cannon|artillery|rifle|pistol|weapon|musket|"
    r"wheel[ -]?lock|firearm|handgun)\b",
    re.IGNORECASE,
)


def _openverse_queries(query: str) -> list[str]:
    """Relax a shot query into progressively broader, still-subject-led searches.

    Openverse is a small public index, not a commercial stock library. A long
    cinematic query such as "bank treasury desk funding papers" often returns
    zero hits even though "bank treasury" or "funding" has usable CC0 images.
    Keep the full query first, then fall back through concrete bigrams and
    finally single subject nouns. The caller still verifies the returned title
    and only accepts CC0/public-domain media.
    """
    terms = _visual_subject_terms(query)
    concrete = _visual_subject_terms(resolve_concrete_subject(query))
    candidates = [
        re.sub(r"\s+", " ", query).strip(),
        resolve_concrete_subject(query),
    ]
    for source in (terms, concrete):
        for width in (3, 2):
            for index in range(max(0, len(source) - width + 1)):
                candidates.append(" ".join(source[index:index + width]))
        candidates.extend(source[:3])
    unique: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        normalized = re.sub(r"\s+", " ", candidate).strip()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            unique.append(normalized)
    if not unique:
        return []
    # The literal query's own physical bigrams ("bank teller", "cash machine")
    # are the highest-value fallbacks and must never be rotated out of the
    # ladder. Rotation applies only to the broader derived candidates so two
    # reels on the same topic still probe a different fallback order.
    literal_bigrams = [
        " ".join(terms[index:index + 2])
        for index in range(max(0, len(terms) - 1))
    ]
    unique_set = set(unique)
    literal_ordered = list(dict.fromkeys(
        bigram for bigram in literal_bigrams if bigram in unique_set
    ))
    literal_set = set(literal_ordered)
    rotated_rest = _rotate_unique(
        [item for item in unique[1:] if item not in literal_set],
        "openverse-query-ladder",
    )
    result = [unique[0], *literal_ordered, *rotated_rest]
    return list(dict.fromkeys(result))[:12]


_OPENVERSE_FALLBACK_FAMILIES: tuple[tuple[str, float, frozenset[str], tuple[str, ...]], ...] = (
    (
        "retail",
        0.3,
        frozenset({
            "supermarket", "grocery", "store", "shop", "shelf", "shelves",
            "receipt", "receipts", "checkout", "aisle", "retail", "price",
            "prices", "shopping",
        }),
        (
            "supermarket shelves",
            "grocery store aisle",
            "checkout counter",
            "paper receipt closeup",
        ),
    ),
    (
        "energy",
        0.3,
        frozenset({"fuel", "petrol", "gas", "pump", "energy", "oil"}),
        ("fuel pump closeup", "gas station forecourt", "oil refinery pipes"),
    ),
    (
        "finance",
        0.2,
        frozenset({
            "bank", "banking", "cash", "money", "currency", "finance",
            "financial", "economy", "economic", "inflation", "market",
            "markets", "stock", "stocks", "bond", "bonds", "trader",
            "traders", "trading", "treasury", "fund", "funds", "funding",
            "rent", "bill", "bills", "loan", "loans", "debt", "interest",
            "rate", "rates",
        }),
        (
            "stock exchange trading floor",
            "financial district skyline",
            "currency banknotes closeup",
            "bank building interior",
        ),
    ),
    (
        "work",
        0.2,
        frozenset({
            "office", "desk", "paper", "papers", "document", "documents",
            "signing", "contract", "meeting", "worker", "workers",
        }),
        ("office desk paperwork", "business meeting table", "hands signing contract"),
    ),
    (
        "tech",
        0.2,
        frozenset({
            "tech", "technology", "artificial", "intelligence", "software",
            "data", "server", "servers", "computer", "code", "digital",
            "network", "chip", "chips", "semiconductor",
        }),
        ("server room corridor", "circuit board macro", "software developer screen"),
    ),
    (
        "city",
        0.1,
        frozenset({
            "city", "street", "building", "buildings", "architecture",
            "skyline", "urban", "district",
        }),
        ("city skyline dusk", "busy street documentary", "modern architecture facade"),
    ),
    (
        "health",
        0.1,
        frozenset({"health", "hospital", "doctor", "medical", "medicine", "clinic"}),
        ("hospital corridor", "medical equipment closeup", "doctor hands"),
    ),
    (
        "climate",
        0.1,
        frozenset({
            "climate", "environment", "forest", "ocean", "water", "earth",
            "nature", "wind", "solar",
        }),
        ("aerial forest landscape", "ocean waves aerial", "wind turbine field"),
    ),
)


def _openverse_fallback_queries(query: str, idx: int) -> list[str]:
    """Provide a semantically related real visual when a literal shot is absent.

    A world-class edit cuts to the closest true B-roll rather than holding a
    blank procedural card. These are deliberately broad, physical subjects from
    the same visual family; they are used only after every shot-specific search
    has failed, and the returned title is still scored against the fallback.
    """
    terms = set(_visual_subject_terms(query))
    ranked = []
    for name, priority, triggers, candidates in _OPENVERSE_FALLBACK_FAMILIES:
        hits = len(terms & triggers)
        if hits:
            ranked.append((hits + priority, name, candidates))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    if not ranked:
        return ["documentary city street", "city skyline dusk", "modern architecture"]
    queries: list[str] = []
    for _, _, candidates in ranked[:2]:
        offset = idx % len(candidates)
        queries.extend(candidates[offset:] + candidates[:offset])
    return list(dict.fromkeys(queries))[:4]


def _word_in(term: str, haystack: str) -> bool:
    return re.search(
        rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])",
        haystack,
    ) is not None


_GENERIC_FRAME_WORDS = frozenset({
    "interior", "exterior", "view", "closeup", "close-up", "detail", "room",
    "hall", "wall", "floor", "background", "scene", "photo", "photograph",
    "image", "picture", "building", "display", "surface",
})


def _openverse_score(
    title: str,
    tags: list[str],
    query: str,
    *,
    strict: bool = True,
) -> int:
    """Rank a CC result against the shot subject; negative means reject.

    The scorer has to reject beautiful-but-wrong photos. A "Memorial Hall
    interior" used to win a stock-exchange scene because "hall" and "interior"
    happened to match; both are generic frame words, not evidence for the
    subject. Title evidence now outweighs noisy tags, at least one *anchor*
    word (the specific place, object or instrument) must appear in the title
    for a literal search, and titles matching several anchors win.
    """
    title_text = str(title or "").casefold()
    tag_text = " ".join(str(tag) for tag in tags).casefold()
    haystack = f"{title_text} {tag_text}"
    if _REJECT_MEDIA_TERMS.search(haystack) or _OPENVERSE_REJECT.search(haystack):
        return -1
    if _UNRELATED_EVENT_RE.search(haystack) and any(
        _word_in(term, str(query).casefold())
        for term in ("formula", "car", "pit", "tyre", "tire", "wheel", "mechanic", "garage", "engine", "driver", "motorsport")
    ):
        return -1
    if _topic_rejects_visual(haystack) and not _topic_rejects_visual(query):
        return -1
    f1_query = bool(_F1_QUERY_RE.search(str(query or "")))
    if f1_query:
        if not _F1_EVIDENCE_RE.search(haystack):
            return -1
        # Formula 1 began in 1950. A 1921 French Grand Prix portrait is not F1.
        if re.search(r"\b(?:18\d\d|19[0-4]\d)\b", haystack):
            return -1
        # Verified Formula 1 evidence certifies the sport; credit the sport
        # anchor so real GP photos are not rejected for spelling out "GP"
        # instead of the full words "Formula One".
        title_text = f"{title_text} formula"
        haystack = f"{haystack} formula"
    terms = _visual_subject_terms(query)
    if not terms:
        return -1
    if f1_query and any(term in terms for term in {"car", "race", "motorsport", "track"}):
        # A generic F1 car/race shot is valid if the result proves F1 context;
        # titles such as "2018 Austrian Grand Prix turn 1" rarely repeat "car".
        return 4 + (2 if _F1_EVIDENCE_RE.search(str(title or "")) else 0)
    if _ACTIVE_TOPIC_KIND in {"market_update", "finance", "financial"}:
        finance_terms = [term for term in terms if term in _FINANCE_VISUAL_ANCHORS]
        if finance_terms and not any(
            _word_in(term, haystack) for term in finance_terms
        ):
            return -1
    title_hits = [term for term in terms if _word_in(term, title_text)]
    if "crew" in terms and _word_in("mechanic", title_text) and "crew" not in title_hits:
        title_hits.append("crew")
    if "mechanic" in terms and _word_in("crew", title_text) and "mechanic" not in title_hits:
        title_hits.append("mechanic")
    tag_only_hits = [
        term for term in terms
        if term not in title_hits and _word_in(term, tag_text)
    ]
    matched = list(dict.fromkeys([*title_hits, *tag_only_hits]))
    if not matched:
        return -1
    anchors = [term for term in terms if term not in _GENERIC_FRAME_WORDS]
    anchor_title_hits = [term for term in anchors if term in title_hits]
    anchor_hits = [term for term in anchors if term in matched]
    proper_noun = any(
        word[:1].isupper()
        for word in re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", query)
        if word.casefold() in terms
    )
    # The first subject words carry the shot's identity ("Formula", "garage"),
    # not generic trailing words ("strategy meeting"). A photo that matches
    # only the tail of the query is a different subject.
    head_terms = anchors[:2] if anchors else terms[:2]
    head_hit = any(_word_in(term, haystack) for term in head_terms)
    if strict:
        if len(terms) >= 3 and len(matched) < 2:
            return -1
        if anchors:
            # Require real subject coverage, not two incidental nouns from a
            # five-word query. This rejects "fire strategy meeting" for an F1
            # garage query and "bus garage mechanics" for Formula 1 pit crew.
            required = 2 if len(anchors) <= 3 else (len(anchors) * 3 + 4) // 5
            if len(anchor_hits) < required:
                return -1
            if not anchor_title_hits:
                # Tags alone are too noisy to prove a literal shot; allow a strong
                # two-anchor tag match so sparse CC metadata is not starved.
                if len(anchor_hits) < 2 or len(title_hits) < 1:
                    return -1
    score = len(title_hits) * 3 + len(tag_only_hits) + (3 if head_hit else 0)
    score += 2 if len(anchor_title_hits) >= 2 else 0
    score += 1 if proper_noun else 0
    if not strict and len(terms) >= 3 and len(matched) == 1 and not head_hit:
        score -= 1
    # Non-positive means "no usable subject evidence": the caller must skip it
    # rather than cutting to an unrelated photograph just because it is CC0.
    return max(0, score)


def _openverse_results(query: str, orientation: str, limit: int = 8) -> list[dict]:
    """Search CC0/public-domain photography when Commons has no subject match."""
    params = {
        "q": query,
        "page_size": max(1, min(20, limit)),
        "license": "cc0,pdm",
        "mature": "false",
        "aspect_ratio": "tall" if orientation != "landscape" else "wide",
    }
    response = None
    for attempt in range(2):
        response = requests.get(
            "https://api.openverse.org/v1/images/",
            params=params,
            headers={"User-Agent": "CinemaVideoStudio/1.0 (CC media search)"},
            timeout=(3, 7),
        )
        # A 429 means the shared public quota is exhausted. Another immediate
        # request only extends the block, so report it and let the caller pause.
        if response.status_code not in {500, 502, 503, 504}:
            break
        time.sleep(1.0 + attempt)
    response.raise_for_status()
    payload = response.json()
    results = payload.get("results", []) if isinstance(payload, dict) else []
    return [item for item in results if isinstance(item, dict)]


def _fetch_openverse_photo(query: str, idx: int, orientation: str) -> tuple[str, str]:
    global _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL, _OPENVERSE_COOLDOWN_UNTIL
    # One short, subject-led request per scene. The shared public quota is
    # small, and a long query ladder exhausted it before later scenes ran.
    search_phrase = _best_public_search_query(query)
    searches: list[tuple[str, str, bool]] = [(search_phrase, search_phrase, True)]
    seen_queries: set[str] = set()
    seen_urls: set[str] = set()
    deadline = time.monotonic() + 18.0
    for search_query, score_query, strict in searches:
        key = search_query.casefold()
        if key in seen_queries:
            continue
        seen_queries.add(key)
        if time.time() < _OPENVERSE_COOLDOWN_UNTIL:
            print("Openverse rate-limit cooldown active; skipping remaining searches.")
            break
        if time.monotonic() > deadline:
            print(f"Openverse search budget exhausted for scene {idx}.")
            break
        try:
            results = _openverse_results(search_query, orientation, limit=12)
        except (requests.RequestException, ValueError) as error:
            print(f"Openverse search unavailable for {search_query!r}: {error}")
            if "429" in str(error):
                _OPENVERSE_COOLDOWN_UNTIL = time.time() + 240
                print("Openverse rate limited; pausing Openverse for 4 minutes.")
                break
            continue
        candidates = []
        for result in results:
            title = str(result.get("title", ""))
            tags = [
                str(tag.get("name", ""))
                for tag in (result.get("tags") or [])
                if isinstance(tag, dict) and tag.get("name")
            ]
            score = max(
                _openverse_score(title, tags, score_query, strict=strict),
                _openverse_score(
                    title,
                    tags,
                    resolve_concrete_subject(score_query),
                    strict=strict,
                ),
            )
            if score > 0:
                # Prefer sources that do not hand us a rate-limited Wikimedia
                # upload URL; direct Wikimedia fetches are still allowed.
                if str(result.get("source", "")).casefold() != "wikimedia":
                    score += 1
                candidates.append((score, result))
        if not candidates:
            continue
        # Rotate inside the best score band. Search ranking is stable across
        # jobs, so always taking the first hit is exactly why the same NYSE
        # archive photo appeared in reel after reel. The ledger removes assets
        # used by recent productions; the seeded shuffle chooses a different
        # good candidate when several are equally valid.
        best = max(score for score, _ in candidates)
        band = [item for item in candidates if item[0] >= best - 1]
        for _, result in _seeded_order(band, f"openverse-{idx}-{search_query}"):
            title = str(result.get("title", ""))
            license_name = str(result.get("license", "")).casefold()
            if license_name not in {"cc0", "pdm"}:
                continue
            identity = str(
                result.get("id")
                or result.get("foreign_landing_url")
                or result.get("url")
                or title
            )
            fingerprint = MediaUsageLedger.openverse_fingerprint(identity)
            if _media_used_recently(fingerprint):
                continue
            urls = [
                str(result.get("url", "")),
                str(result.get("thumbnail", "")),
            ]
            for image_url in dict.fromkeys(url for url in urls if url.startswith("https://")):
                if image_url in seen_urls:
                    continue
                seen_urls.add(image_url)
                is_wikimedia_upload = _is_wikimedia_upload_url(image_url)
                if is_wikimedia_upload and time.time() < _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL:
                    continue
                try:
                    image_response = requests.get(
                        image_url,
                        headers={
                            "User-Agent": (
                                "CinemaVideoStudio/1.0 "
                                "(CC media fetch; contact: cinema-video-studio)"
                            )
                        },
                        timeout=(4, 12),
                    )
                except requests.RequestException as error:
                    print(f"Openverse image unavailable: {error}")
                    continue
                if image_response.status_code == 429 and is_wikimedia_upload:
                    _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL = time.time() + 180
                    continue
                try:
                    image_response.raise_for_status()
                except requests.RequestException as error:
                    print(f"Openverse image unavailable: {error}")
                    continue
                content_type = image_response.headers.get("Content-Type", "").split(";")[0].strip().lower()
                if (
                    len(image_response.content) <= 4000
                    or len(image_response.content) > 15 * 1024 * 1024
                    or content_type not in {"image/jpeg", "image/png", "image/webp"}
                ):
                    continue
                suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[content_type]
                relative_path = f"media/scene_{idx}_openverse{suffix}"
                path = os.path.join("public", relative_path.replace("/", os.sep))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as image_file:
                    image_file.write(image_response.content)
                creator = re.sub(r"\s+", " ", str(result.get("creator") or "Unknown creator")).strip()
                license_label = "CC0" if license_name == "cc0" else "PUBLIC DOMAIN"
                credit = title or search_query
                SCENE_MEDIA_CREDITS[idx] = f"{credit} · {creator} · {license_label} · Openverse"
                _remember_media(fingerprint, query, "openverse")
                _frame_still(relative_path, orientation)
                print(
                    f"Using Openverse {license_label} photo for scene {idx}: "
                    f"{credit} (search: {search_query})"
                )
                return relative_path, "image"
    return "", "none"


def _fetch_broll_or_ai_visual_uncached(
    query: str, idx: int, orientation: str, *, allow_generated: bool = True,
):
    global _AI_IMAGE_COOLDOWN_UNTIL
    if os.environ.get("CINEMA_OFFLINE") == "1":
        return "", "none"
    clip_path = os.path.join("public", "media", f"scene_{idx}_stock.mp4")
    # If API keys are supplied for professional stock video, check them first
    if has_stock_video_keys():
        if fetch_best_real_video(
            query,
            clip_path,
            orientation,
            variation=f"{JOB_ID}:{idx}",
            job_id=JOB_ID,
            ledger=_media_memory(),
        ):
            return f"media/scene_{idx}_stock.mp4", "video"
    if try_archive_org_video(query, idx, orientation, clip_path):
        return f"media/scene_{idx}_stock.mp4", "video"

    # Real, licensed stills come before generative images. The previous order
    # spent a Flux request on every scene first, so a keyless quota failure
    # starved the edit even when CC0 photography was available.
    try:
        relative_path, media_kind = _fetch_wikimedia_photo(query, idx, orientation)
        if media_kind != "none":
            return relative_path, media_kind
    except (requests.RequestException, ValueError, TypeError, OSError) as error:
        print(f"Wikimedia Commons photo fallback on scene {idx}: {error}")

    if time.time() < _OPENVERSE_COOLDOWN_UNTIL:
        print(f"Openverse cooling down; scene {idx} keeps licensed or procedural media.")
    else:
        try:
            relative_path, media_kind = _fetch_openverse_photo(query, idx, orientation)
            if media_kind != "none":
                return relative_path, media_kind
        except (requests.RequestException, ValueError, TypeError, OSError) as error:
            print(f"Openverse photo fallback on scene {idx}: {error}")

    # Commons video search uses the same small public quota as still search.
    # Keep those requests for stills, which are far more likely to exist.
    if not allow_generated:
        return "", "none"

    # Optional ComfyUI workflows can return a complete batch of distinct stills.
    # Preserve up to three outputs and let the Remotion scene sequence them as a short photo essay.
    try:
        comfy_outputs = generate_from_environment(
            query,
            "public/media",
            media_kind="image",
            seed=stable_visual_seed(JOB_ID, idx, query),
        )
        batch_limit = max(1, min(5, int(os.environ.get("CINEMA_COMFY_IMAGES_PER_SCENE", "3"))))
        media_batch: list[str] = []
        for candidate in comfy_outputs:
            if (
                candidate.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
                and candidate.is_file()
                and candidate.stat().st_size > 5_000
            ):
                relative_path = f"media/scene_{idx}_comfy_{len(media_batch) + 1}{candidate.suffix.lower()}"
                destination = os.path.join("public", relative_path.replace("/", os.sep))
                os.makedirs(os.path.dirname(destination), exist_ok=True)
                shutil.copyfile(candidate, destination)
                _frame_still(relative_path, orientation)
                media_batch.append(relative_path)
                if len(media_batch) >= batch_limit:
                    break
        if media_batch:
            SCENE_MEDIA_FILES[idx] = media_batch
            print(
                f"Generated scene {idx} still batch with configured ComfyUI "
                f"({len(media_batch)} image(s))."
            )
            return media_batch[0], "image"
    except Exception as error:
        print(f"Optional ComfyUI image route unavailable for scene {idx}: {error}")

    if time.time() < _AI_IMAGE_COOLDOWN_UNTIL:
        print(
            f"Generative image providers are cooling down; scene {idx} will use "
            "licensed media or a designed procedural backdrop."
        )
        return "", "none"

    try:
        width, height = (1280, 720) if orientation == "landscape" else (768, 1344)
        subjects = ", ".join(_visual_subject_terms(query))
        concrete_target = resolve_concrete_subject(query)
        locked_prompt = (
            f"Photorealistic documentary cinematography of exactly {subjects}; "
            f"the visible subject must directly match {subjects}. {query}. "
            f"Physical environment: {concrete_target}. "
            "Natural photographic detail, physically plausible light, real camera optics, "
            "use a scene-specific natural grade appropriate to the subject, unoccupied physical scene. "
            "NEGATIVE: NO anime, NO cartoon, "
            "NO illustration, NO random portrait, NO text, NO watermark, NO logo, "
            "NO collage, NO clip-art, NO unrelated subject."
        )
        encoded_prompt = urllib.parse.quote(locked_prompt, safe="")
        image_url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width={width}&height={height}&model=flux&nologo=true&seed={stable_visual_seed(JOB_ID, idx, query)}"
        )
        response = requests.get(image_url, timeout=(5, 20))
        content_type = response.headers.get("Content-Type", "").lower()
        if response.status_code == 200 and len(response.content) > 5000 and content_type.startswith("image/"):
            suffix = {
                "image/jpeg": ".jpg",
                "image/png": ".png",
                "image/webp": ".webp",
            }.get(content_type)
            if suffix:
                relative_path = f"media/scene_{idx}{suffix}"
                path = os.path.join("public", relative_path.replace("/", os.sep))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as image_file:
                    image_file.write(response.content)
                _frame_still(relative_path, orientation)
                return relative_path, "image"
        print(
            f"Flux image unavailable for scene {idx}: HTTP {response.status_code}, "
            f"content type {content_type or 'unknown'}."
        )
        _AI_IMAGE_COOLDOWN_UNTIL = time.time() + 600
    except (requests.RequestException, OSError, ValueError) as error:
        print(f"Flux image fallback on scene {idx}: {error}")
        _AI_IMAGE_COOLDOWN_UNTIL = time.time() + 600
    return "", "none"


def fetch_broll_or_ai_visual(
    query: str, idx: int, orientation: str, *, allow_generated: bool = True,
):
    if os.environ.get("CINEMA_OFFLINE") == "1":
        return "", "none"

    cache = MediaAssetCache()
    cache_scope = JOB_ID if allow_generated else f"{JOB_ID}:licensed-only"
    cached = cache.get(query, orientation, variation=cache_scope)
    if cached:
        cached_path, media_kind = cached
        relative_path = f"media/scene_{idx}_cached{cached_path.suffix}"
        destination = os.path.join("public", relative_path.replace("/", os.sep))
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.copyfile(cached_path, destination)
        cached_license = Path(str(cached_path) + ".license.json")
        if cached_license.is_file():
            shutil.copyfile(cached_license, Path(destination + ".license.json"))
        print(f"Reused cached {media_kind} media for scene {idx}.")
        return relative_path, media_kind

    relative_path, media_kind = _fetch_broll_or_ai_visual_uncached(
        query,
        idx,
        orientation,
        allow_generated=allow_generated,
    )
    if media_kind != "none" and relative_path:
        source = os.path.join("public", relative_path.replace("/", os.sep))
        cache.store(query, orientation, source, media_kind, variation=cache_scope)
    return relative_path, media_kind


def _ffmpeg_executable() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError as error:
            raise RuntimeError(
                "Install FFmpeg or imageio-ffmpeg to generate the score and transition sounds."
            ) from error
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to generate music and transition sounds.")
    return ffmpeg


def synthesize_transition_sfx(output_dir: str = "public") -> tuple[str, str]:
    os.makedirs(output_dir, exist_ok=True)
    asset_dir = os.environ.get("CINEMA_AUDIO_ASSET_DIR", "assets/audio")
    ensure_audio_assets(asset_dir)
    names = dict.fromkeys(
        name for variants in SFX_VARIANTS.values() for name in variants
    )
    for name in names:
        source = os.path.join(asset_dir, name)
        destination = os.path.join(output_dir, name)
        shutil.copyfile(source, destination)
    boom_path = os.path.join(output_dir, "sfx_boom.mp3")
    whoosh_path = os.path.join(output_dir, "sfx_whoosh.mp3")
    if any(not os.path.isfile(path) or os.path.getsize(path) == 0 for path in (boom_path, whoosh_path)):
        raise RuntimeError("Audio vault did not provide both transition sound effects.")
    return "sfx_boom.mp3", "sfx_whoosh.mp3"


def _sfx_variant_filename(scene: dict, scene_index: int) -> str | None:
    # Silence is an authored choice. Missing cues never become an automatic whoosh.
    if scene.get("sfxRequired") is False:
        return None
    cue = scene.get("sfxCue")
    if cue not in SFX_VARIANTS:
        return None
    variants = SFX_VARIANTS[cue]
    headline = str(scene.get("headline", ""))
    digest = hashlib.sha256(headline.encode("utf-8")).digest()[0]
    return variants[(scene_index + digest) % len(variants)]


def synthesize_ambient_cinema_score(
    duration_sec: float,
    out_mp3: str,
    scenes: list,
    score_style: str = "cinema",
):
    if scenes:
        duration_sec = max(duration_sec, float(scenes[-1].get("endSec", duration_sec)))
    ffmpeg = _ffmpeg_executable()
    asset_dir = os.environ.get("CINEMA_AUDIO_ASSET_DIR", "assets/audio")
    ensure_audio_assets(asset_dir)
    bed_name = "phonk_bed.mp3" if score_style == "phonk" else "cinema_bed.mp3"
    bed_path = os.path.join(asset_dir, bed_name)
    dur = max(1.0, duration_sec)
    fade_out_start = max(0.0, dur - min(1.2, dur / 3))
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-stream_loop", "-1", "-i", bed_path,
            "-t", str(dur),
            "-af",
            f"afade=t=in:st=0:d=0.12,afade=t=out:st={fade_out_start}:d={min(1.2, dur / 3)},"
            "alimiter=limit=0.9",
            "-c:a",
            "libmp3lame",
            "-b:a", "96k",
            out_mp3,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if not os.path.isfile(out_mp3) or os.path.getsize(out_mp3) == 0:
        raise RuntimeError("FFmpeg completed without producing the ambient score.")


def analyze_beat_timestamps(audio_path: str, duration_sec: float) -> list[float]:
    try:
        import librosa

        signal, sample_rate = librosa.load(
            audio_path,
            sr=None,
            mono=True,
            duration=min(max(duration_sec, 1), 60),
        )
        # True musical beats, not raw onsets. Onset detection returned hundreds
        # of events per reel, so a "beat-synced" punch could land on any tiny
        # transient instead of on the pulse the viewer actually feels.
        tempo, beat_frames = librosa.beat.beat_track(
            y=signal, sr=sample_rate, units="time", trim=False
        )
        beats = list(beat_frames)
        if len(beats) < 4:
            beats = librosa.onset.onset_detect(
                y=signal,
                sr=sample_rate,
                units="time",
                backtrack=False,
            )
    except (ImportError, OSError, ValueError, RuntimeError) as error:
        raise RuntimeError(f"Could not analyze the generated music beats: {error}") from error
    return [
        round(float(timestamp), 3)
        for timestamp in beats
        if 0 <= float(timestamp) < duration_sec
    ][:512]


def snap_scene_boundaries_to_beats(
    scenes: list[dict],
    beat_timestamps: list[float],
    tolerance: float = 0.30,
) -> int:
    """Move internal scene cuts to the nearest audible beat.

    Only boundaries already within ``tolerance`` of a beat move, so narration
    timing and total duration are never rewritten. This is the editor's basic
    cut-on-beat discipline without risking a cut in the middle of a word.
    """
    if len(scenes) < 2 or not beat_timestamps:
        return 0
    snapped = 0
    for index in range(len(scenes) - 1):
        current = float(scenes[index].get("endSec", 0.0))
        previous_start = float(scenes[index].get("startSec", 0.0))
        following_end = float(scenes[index + 1].get("endSec", current + 1.0))
        nearest = min(beat_timestamps, key=lambda beat: abs(beat - current))
        if abs(nearest - current) > tolerance or abs(nearest - current) < 0.02:
            continue
        if not previous_start + 0.4 < nearest < following_end - 0.4:
            continue
        scenes[index]["endSec"] = round(nearest, 2)
        scenes[index + 1]["startSec"] = round(nearest, 2)
        snapped += 1
    return snapped


def _retime_words(words: list[dict], original_duration: float, new_duration: float) -> list[dict]:
    if original_duration <= 0 or new_duration <= 0:
        raise ValueError("Audio timing durations must be positive.")
    ratio = new_duration / original_duration
    return [
        {
            **word,
            "start": round(min(new_duration, word["start"] * ratio), 3),
            "end": round(min(new_duration, word["end"] * ratio), 3),
        }
        for word in words
    ]


def trim_voiceover_silence(path: str, words: list[dict]) -> tuple[list[dict], float]:
    original_duration = _audio_duration_seconds(path)
    edited_path = f"{path}.edited.mp3"
    auto_editor = shutil.which("auto-editor") or shutil.which("auto_editor")
    if auto_editor:
        try:
            subprocess.run(
                [
                    auto_editor, path,
                    "--edit", "audio:threshold=0.04",
                    "--margin", "0.12s",
                    "--output", edited_path,
                    "-vn", "-sn", "-dn",
                    "--audio-bitrate", "128k",
                ],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
            )
            if os.path.isfile(edited_path) and os.path.getsize(edited_path) > 0:
                new_duration = _audio_duration_seconds(edited_path)
                os.replace(edited_path, path)
                return _retime_words(words, original_duration, new_duration), new_duration
        except (OSError, subprocess.SubprocessError, RuntimeError) as error:
            detail = (
                getattr(error, "stderr", None)
                or getattr(error, "stdout", None)
                or str(error)
            )
            print(f"auto-editor silence trim failed; using FFmpeg: {detail.strip()}")
        finally:
            if os.path.exists(edited_path):
                os.remove(edited_path)

    try:
        subprocess.run(
            [
                _ffmpeg_executable(), "-y", "-i", path,
                "-af",
                "silenceremove=start_periods=1:start_duration=0.12:"
                "start_threshold=-48dB:stop_periods=1:stop_duration=0.18:"
                "stop_threshold=-48dB",
                "-c:a", "libmp3lame", "-b:a", "128k", edited_path,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        )
        new_duration = _audio_duration_seconds(edited_path)
        os.replace(edited_path, path)
    except (OSError, subprocess.SubprocessError, RuntimeError) as error:
        if os.path.exists(edited_path):
            os.remove(edited_path)
        raise RuntimeError(f"Could not trim voiceover silence with auto-editor or FFmpeg: {error}") from error
    return _retime_words(words, original_duration, new_duration), new_duration


def _reveal_drop_filters(reveal_times: list[float] | None) -> list[str]:
    """Frame-accurate, music-only micro-ducks before a reveal.

    A senior editor drops the bed just before the picture turns; an effect on
    every cut becomes noise. These filters belong on the music bus before it is
    mixed with the voice. Applying them to the final mix makes the narration
    pump and causes syllables to disappear at keyframes.
    """
    filters: list[str] = []
    for raw in (reveal_times or []):
        try:
            at_sec = float(raw)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(at_sec) or at_sec < 0.2:
            continue
        start = max(0.0, at_sec - 0.16)
        end = at_sec + 0.10
        filters.append(
            f"volume='if(between(t,{start:.3f},{end:.3f}),0.45,1)':eval=frame"
        )
    return filters


def mix_final_audio(
    voiceover_path: str,
    score_path: str,
    output_path: str,
    scenes: list[dict],
    duration_sec: float,
    reveal_times: list[float] | None = None,
) -> None:
    asset_dir = os.environ.get("CINEMA_AUDIO_ASSET_DIR", "assets/audio")
    ensure_audio_assets(asset_dir)
    inputs = [
        _ffmpeg_executable(), "-y",
        "-i", voiceover_path,
        "-i", score_path,
    ]
    music_chain = f"apad,atrim=duration={duration_sec},highpass=f=38,volume=0.18,afade=t=out:st={max(0, duration_sec - 0.65)}:d=0.65"
    for drop in _reveal_drop_filters(reveal_times):
        music_chain += "," + drop
    filters = [
        f"[1:a]{music_chain}[bg]",
        "[0:a]highpass=f=75,afftdn=nr=6:nf=-50,equalizer=f=220:t=q:w=1:g=-1.2,equalizer=f=3200:t=q:w=0.8:g=1.2,"
        f"acompressor=threshold=0.12:ratio=1.8:attack=12:release=180,apad,atrim=duration={duration_sec},asplit=2[voice][control]",
        "[bg][control]sidechaincompress=threshold=0.03:ratio=5:attack=18:release=280[ducked]",
    ]
    audio_labels = ["[voice]", "[ducked]"]
    for scene_index, scene in enumerate(scenes):
        filename = _sfx_variant_filename(scene, scene_index)
        if not filename:
            continue
        start = float(scene.get("startSec", 0))
        phase = (scene.get("productMotion") or {}).get("phase")
        offset = 0.0
        if phase in {"action", "detail"}:
            offset = min(1.15, max(0.0, float(scene.get("endSec", start)) - start) * 0.44)
        delay_ms = max(350 if scene_index == 0 else 0, round((start + offset) * 1000))
        input_index = len(audio_labels)
        inputs.extend(["-i", os.path.join(asset_dir, filename)])
        label = f"sfx{input_index}"
        filters.append(
            f"[{input_index}:a]adelay={delay_ms}|{delay_ms},volume=0.28[{label}]"
        )
        audio_labels.append(f"[{label}]")

    mix_chain = (
        "".join(audio_labels)
        + f"amix=inputs={len(audio_labels)}:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-2:LRA=7,aresample=48000,alimiter=limit=0.891:level=false:latency=true"
    )
    filters.append(mix_chain + "[master]")
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    subprocess.run(
        [
            *inputs,
            "-filter_complex", ";".join(filters),
            "-map", "[master]",
            "-t", str(max(1, duration_sec)),
            "-c:a", "libmp3lame",
            "-b:a", "192k",
            output_path,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )
    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("FFmpeg did not produce the mastered audio mix.")


_GENERIC_HEADLINE = re.compile(
    r"^(?:introduction|intro|the beginning|opening|overview|the hook|hook|"
    r"what is (?:this|it)|let'?s begin|welcome)\W*$",
    re.IGNORECASE,
)


def apply_hook_opening(scenes: list[dict], hook: str) -> list[dict]:
    """Make the first on-screen line carry the hook without rewriting narration."""
    if not scenes:
        return scenes
    cleaned = re.sub(r"\s+", " ", str(hook or "")).strip()
    if not cleaned:
        return scenes
    first = scenes[0]
    headline = re.sub(r"\s+", " ", str(first.get("headline", ""))).strip()
    if (not headline or _GENERIC_HEADLINE.match(headline)) and len(cleaned.split()) <= 12:
        first["headline"] = cleaned.rstrip(" .!?")
    first["hook"] = cleaned
    return scenes


def _media_hash(path: str) -> str | None:
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as media_file:
            for chunk in iter(lambda: media_file.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _scene_media_path(public_dir: str, relative: str) -> str:
    parts = relative.replace("\\", "/").split("/")
    return os.path.join(public_dir, *parts)


def dedupe_scene_media(scenes: list[dict], public_dir: str = "public") -> list[dict]:
    """Keep media distinct across scenes without silently reusing identical files.

    The render quality gate treats duplicate media as a critical defect. Prefer
    distinct provider results; if a scene can only produce a duplicate, leave
    it as a designed scene rather than reusing the same image bytes.
    """
    used_hashes: set[str] = set()
    for scene in scenes:
        if scene.get("mediaKind") not in {"image", "video"}:
            continue
        primary = scene.get("mediaFile")
        sequence = scene.get("mediaFiles") if isinstance(scene.get("mediaFiles"), list) else []
        candidates: list[str] = []
        if isinstance(primary, str) and primary.strip():
            candidates.append(primary.strip())
        for item in sequence:
            if isinstance(item, str) and item.strip():
                candidates.append(item.strip())
        kept: list[str] = []
        kept_hashes: set[str] = set()
        seen_paths: set[str] = set()
        for relative in candidates:
            if relative in seen_paths:
                continue
            seen_paths.add(relative)
            path = _scene_media_path(public_dir, relative)
            if not os.path.isfile(path):
                continue
            digest = _media_hash(path)
            if digest is None or digest in used_hashes or digest in kept_hashes:
                continue
            kept.append(relative)
            kept_hashes.add(digest)
        if not kept:
            scene["mediaFile"] = ""
            scene["mediaKind"] = "none"
            scene["mediaFiles"] = []
            scene.pop("mediaCredit", None)
        else:
            scene["mediaFile"] = kept[0]
            scene["mediaFiles"] = kept
            used_hashes.update(kept_hashes)
    return scenes


def sanitize_narration(text: str) -> str:
    cleaned = html.unescape(str(text or ""))
    cleaned = re.sub(r"```[\w-]*\s*([\s\S]*?)```", r"\1", cleaned)
    cleaned = re.sub(r"!?\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"\[[^\]]*\]|\([^)]*\)|\{[^}]*\}", " ", cleaned)
    cleaned = re.sub(r"(?m)^\s*(?:#{1,6}\s*|>\s*|[-*+]\s+)", "", cleaned)
    cleaned = re.sub(r"[*_`~#>|]", " ", cleaned)
    cleaned = "".join(
        character
        if unicodedata.category(character)[0] in {"L", "M", "N", "P", "Z"}
        else " "
        for character in cleaned
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not re.search(r"[\w\u0900-\u097f]", cleaned):
        raise ValueError("Narration contains no speakable text after sanitization.")
    return cleaned


def _audio_duration_seconds(path: str) -> float:
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            result = subprocess.run(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    path,
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                duration = float(result.stdout.strip())
                if math.isfinite(duration) and duration > 0:
                    return duration
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            print(f"ffprobe could not read TTS duration; trying mutagen: {error}")

    try:
        from mutagen.mp3 import MP3

        duration = float(MP3(path).info.length)
    except (ImportError, OSError, ValueError) as error:
        raise RuntimeError(
            "Could not read TTS duration; install ffprobe or the mutagen dependency."
        ) from error
    if not math.isfinite(duration) or duration <= 0:
        raise RuntimeError("The generated TTS file has an invalid audio duration.")
    return duration


def _estimated_word_timings(text: str, duration: float) -> list[dict]:
    tokens = text.split()
    interval = duration / len(tokens)
    return [
        {
            "word": word,
            "start": round(index * interval, 3),
            "end": round(duration if index == len(tokens) - 1 else (index + 1) * interval, 3),
        }
        for index, word in enumerate(tokens)
    ]


def synthesize_offline_voice_and_timings(text: str, out_mp3: str) -> tuple[list[dict], float]:
    duration = max(8.0, len(text.split()) / 2.5)
    os.makedirs(os.path.dirname(out_mp3) or ".", exist_ok=True)
    subprocess.run(
        [
            _ffmpeg_executable(), "-y",
            "-f", "lavfi", "-i", "anullsrc=channel_layout=mono:sample_rate=44100",
            "-t", str(duration),
            "-c:a", "libmp3lame", "-b:a", "96k",
            out_mp3,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return _estimated_word_timings(text, duration), duration


async def synthesize_voice_and_timings(text: str, voice: str, out_mp3: str):
    global VOICE_PROVIDER
    cleaned_text = sanitize_narration(text)
    if voice.startswith(("hi-IN-", "en-IN-")):
        fallback_voices = [
            "hi-IN-MadhurNeural",
            "hi-IN-SwaraNeural",
            "en-IN-PrabhatNeural",
        ]
    else:
        fallback_voices = [
            "en-US-AndrewMultilingualNeural",
            "en-US-GuyNeural",
            "en-US-ChristopherNeural",
            "en-GB-RyanNeural",
        ]
    voices = list(dict.fromkeys([voice, *fallback_voices]))
    temporary_path = f"{out_mp3}.tmp.mp3"
    os.makedirs(os.path.dirname(out_mp3) or ".", exist_ok=True)
    edge_errors = []

    try:
        kokoro_result = generate_kokoro_from_environment(
            cleaned_text,
            out_mp3,
            language="hi" if voice.startswith("hi-IN-") else "en",
        )
        if kokoro_result is not None:
            VOICE_PROVIDER = "kokoro-onnx"
            return kokoro_result
    except Exception as error:
        print(f"Optional Kokoro TTS route failed; continuing with Edge TTS: {error}")

    for candidate_voice in voices:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        words = []
        max_end = 0.0
        try:
            communicate = edge_tts.Communicate(
                cleaned_text,
                candidate_voice,
                rate=os.environ.get("CINEMA_VOICE_RATE") or VOICE_PROSODY.get(candidate_voice, ("+0%", "-1Hz"))[0],
                pitch=os.environ.get("CINEMA_VOICE_PITCH") or VOICE_PROSODY.get(candidate_voice, ("+0%", "-1Hz"))[1],
                boundary="WordBoundary",
            )
            with open(temporary_path, "wb") as audio_file:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_file.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start_sec = chunk["offset"] / 10_000_000.0
                        end_sec = start_sec + chunk["duration"] / 10_000_000.0
                        words.append(
                            {
                                "word": chunk["text"],
                                "start": round(start_sec, 3),
                                "end": round(end_sec, 3),
                            }
                        )
                        max_end = max(max_end, end_sec)
            if not os.path.isfile(temporary_path) or os.path.getsize(temporary_path) == 0:
                raise RuntimeError("Edge TTS returned no audio bytes.")
            if not words:
                raise RuntimeError("Edge TTS returned no word-boundary timings.")
            os.replace(temporary_path, out_mp3)
            print(f"Generated voiceover with Edge TTS ({candidate_voice}).")
            VOICE_PROVIDER = f"edge-tts:{candidate_voice}"
            return words, max(max_end + 0.8, 6.0)
        except Exception as error:
            error_detail = str(error).strip() or type(error).__name__
            edge_errors.append(f"{candidate_voice}: {error_detail}")
            print(
                f"Edge TTS voice failed ({candidate_voice}); "
                f"trying the next voice: {error_detail}"
            )
        finally:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)

    if os.path.exists(temporary_path):
        os.remove(temporary_path)
    try:
        language = "hi" if voice.startswith("hi-IN-") else "en"
        fallback_tts = gTTS(text=cleaned_text, lang=language)
        await asyncio.to_thread(fallback_tts.save, temporary_path)
        if not os.path.isfile(temporary_path) or os.path.getsize(temporary_path) == 0:
            raise RuntimeError("gTTS returned no audio bytes.")
        duration = await asyncio.to_thread(_audio_duration_seconds, temporary_path)
        os.replace(temporary_path, out_mp3)
        print(f"Generated voiceover with gTTS ({language}).")
        VOICE_PROVIDER = f"gtts:{language}"
        return _estimated_word_timings(cleaned_text, duration), duration
    except Exception as error:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        failures = "; ".join(edge_errors)
        raise RuntimeError(
            f"All Edge TTS voices and the gTTS fallback failed. "
            f"Edge errors: {failures}. gTTS error: {error}"
        ) from error

def enforce_explainer_visuals(
    scenes: list[dict[str, Any]], topic_kind: str, preserve_media: bool = False
) -> list[dict[str, Any]]:
    """Keep concrete explainer beats in live action; graphic only the abstract ones.

    Abstract topics have no honest stock footage: a search for "workflow" or
    "system" can return a random gramophone. Those beats should be authored
    graphics. But forcing *every* explainer scene to a designed card removed all
    real cinematography and made each explainer look like the same slide deck.
    Scenes whose visual query names a filmable subject now stay media-backed.
    """
    if topic_kind not in {"explainer", "technology"} or not scenes:
        return scenes
    animated = {"character_explain", "cartoon_story", "three_d_product"}
    graphic_cycle = ["data_viz", "process_diagram", "split_compare", "step_list"]
    shot_hint = re.compile(
        r"\b(?:wide|macro|closeup|close-up|overhead|aerial|silhouette|"
        r"reflection|low-angle|detail|establishing|footage|photograph|"
        r"texture|workbench|studio|location|exterior|interior|object)\b",
        re.IGNORECASE,
    )
    graphic_index = 0
    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict) or scene.get("type") in animated:
            continue
        query = str(scene.get("visualQuery", "")).strip()
        filmable = bool(CONCRETE_HINTS.search(query) or shot_hint.search(query))
        if index == 0 and scene.get("type") not in {"cinema_hero", "cinema_outro"}:
            scene["type"] = "cinema_hero"
        if index == len(scenes) - 1 and scene.get("type") not in {"cinema_hero", "cinema_outro"}:
            scene["type"] = "cinema_outro"
        if preserve_media and str(scene.get("mediaMode", "")).casefold() in {"image", "video"}:
            # A supplied script's authored media plan is already shot-specific.
            # Keep it media-first; preflight will convert only beats that truly
            # have no verified media to a designed graphic.
            continue
        if filmable and index not in (0, len(scenes) - 1):
            # A filmable beat keeps its authored scene type and receives real
            # footage or photography in the media loop.
            if str(scene.get("mediaMode", "")).casefold() in {"", "graphic", "still"}:
                scene["mediaMode"] = "video" if index % 2 else "image"
            continue
        if filmable:
            if str(scene.get("mediaMode", "")).casefold() in {"", "graphic", "still"}:
                scene["mediaMode"] = "video"
            continue
        scene["type"] = graphic_cycle[graphic_index % len(graphic_cycle)]
        graphic_index += 1
        scene["mediaMode"] = "graphic"
        scene["mediaFile"] = ""
        scene["mediaKind"] = "none"
        scene["mediaFiles"] = []
    return scenes


def main():
    offline_mode = os.environ.get("CINEMA_OFFLINE") == "1"
    allow_generated = os.environ.get("CINEMA_GENERATIVE_MEDIA", "").strip().casefold() in {
        "1", "true", "yes",
    }
    trending_context = ""
    agent_coordinator = AgentCoordinator(
        JOB_ID,
        build_department_plan(RAW_PROMPT),
        auto_flush=True,
    )

    route = agent_coordinator.run(
        "executive_producer",
        lambda: route_production_request(
            RAW_PROMPT,
            os.environ.get("FORMAT", "vertical"),
            research_enabled=not offline_mode,
        ),
    )
    if route.research_context:
        trending_context = route.research_context
    if not offline_mode and re.search(r"(?<!\S)--trending(?!\S)", RAW_PROMPT, re.IGNORECASE):
        try:
            extra_trends = fetch_trending_context()
            trending_context = "\n".join(part for part in (trending_context, extra_trends) if part)
        except requests.RequestException as error:
            print(f"Google Trends context unavailable; continuing without it: {error}")

    intent = agent_coordinator.run(
        "executive_producer",
        lambda: parse_prompt_intent(
            strip_viral_flags(route.prompt),
            route.format_hint,
            variation_key=JOB_ID,
        ),
    )
    if intent.brand == "" and intent.color == "#A8B2C0" and not re.search(
        r"--color=", RAW_PROMPT, re.IGNORECASE
    ):
        # Unbranded productions still get a deliberate, colourful art direction.
        intent = replace(intent, color=_vivid_accent_color(RAW_PROMPT, JOB_ID))
    workflow_contract = agent_coordinator.run(
        "software_product_architect",
        lambda: extract_workflow_contract(RAW_PROMPT),
    )
    if workflow_contract.get("is_workflow_promo"):
        print(
            "Software product contract: "
            f"{len(workflow_contract['labels'])} workflow labels, "
            f"CTA={'yes' if workflow_contract.get('cta') else 'no'}."
        )
    # Short-form films need trend awareness even when the operator forgets the
    # --trending flag. Keep the lookup bounded and optional so a blocked or slow
    # trends endpoint can never fail a render.
    if (
        not offline_mode
        and not trending_context
        and intent.mode == "shorts"
        and os.environ.get("CINEMA_TRENDS", "1").casefold() not in {"0", "false", "no"}
    ):
        try:
            trending_context = fetch_trending_context(timeout=4.0)
        except requests.RequestException as error:
            print(f"Google Trends context unavailable; continuing without it: {error}")
    orientation = intent.format
    subject_text = intent.script_text if intent.input_mode == "script" else intent.prompt
    topic_kind = infer_creative_intent(RAW_PROMPT).topic_kind

    request_mode = os.environ.get("CINEMA_REQUEST_MODE", "standard").strip().casefold()
    if request_mode not in {"standard", "news", "daily"}:
        request_mode = "standard"
    news_item: dict[str, Any] = {}
    raw_news_item = os.environ.get("CINEMA_NEWS_ITEM", "").strip()
    if raw_news_item:
        try:
            parsed_news = json.loads(raw_news_item)
            if isinstance(parsed_news, dict):
                news_item = parsed_news
        except ValueError:
            print("CINEMA_NEWS_ITEM was not valid JSON; continuing without a pinned wire item.")
    if request_mode in {"news", "daily"}:
        # A news or daily update reel is a market-update production even when a
        # short wire headline does not repeat enough finance keywords for the
        # generic topic classifier.
        topic_kind = "market_update"
    intent = with_default_language(intent, topic_kind, request_mode)
    set_active_topic_kind(topic_kind)

    # Format brainstorm tree: picks the directing playbook for this brief
    # (news highlight, explainer, product ad, day-wise tutorial, market,
    # story, travel or technology) and runs the matching format specialist.
    playbook = agent_coordinator.run(
        "format_playbook_architect",
        lambda: resolve_playbook(subject_text, topic_kind, request_mode),
    )
    format_specialists = {
        "news_highlight": "news_highlight_editor",
        "explainer": "explainer_curriculum_designer",
        "product_ad": "advertising_strategist",
        "tutorial_series": "tutorial_series_designer",
    }
    format_specialist_output = {"specialist": "general_format_director", "playbook": playbook.get("key", "")}
    for playbook_key, department_key in format_specialists.items():
        if playbook.get("key") == playbook_key:
            format_specialist_output = agent_coordinator.run(
                department_key,
                lambda department_key=department_key: specialist_brief(department_key, playbook, subject_text),
            )
        else:
            agent_coordinator.mark_skipped(
                department_key,
                f"not required for the {playbook.get('key', 'selected')} playbook",
            )
    os.makedirs("out", exist_ok=True)
    with open("out/format_playbook.json", "w", encoding="utf-8") as playbook_file:
        json.dump(playbook, playbook_file, indent=2, ensure_ascii=False)
    print(
        f"Format playbook: {playbook.get('title', playbook.get('key', ''))} "
        f"({len(playbook.get('beats', []))} beats, {len(playbook.get('vfxStack', []))} VFX cues)."
    )

    market_snapshot: dict[str, Any] = {}
    if request_mode in {"news", "daily"} or intent.brand == "IFXTRADES":
        market_snapshot = build_market_snapshot(
            subject_text,
            topic_kind,
            news_item=news_item or None,
        )
        if market_snapshot.get("available"):
            snapshot_context = str(market_snapshot.get("context", "") or "")
            trending_context = "\n".join(
                part for part in (trending_context, snapshot_context) if part
            )
            os.makedirs("out", exist_ok=True)
            with open("out/market_snapshot.json", "w", encoding="utf-8") as snapshot_file:
                json.dump(market_snapshot, snapshot_file, indent=2, ensure_ascii=False)
            print(
                "IFX market intelligence: "
                f"{len(market_snapshot.get('news', []))} wire items, "
                f"{len(market_snapshot.get('market', []))} quotes, "
                f"{len(market_snapshot.get('calendar', []))} calendar events."
            )
        else:
            print(
                "IFX market intelligence unavailable; continuing without a live snapshot: "
                + str(market_snapshot.get("reason", "unknown reason"))
            )

    creative_intelligence_report = {
        "enabled": False,
        "sync": {"feeds_checked": 0, "new_entries": 0, "sources": []},
        "summary": {"items": 0, "observations": 0, "sources": []},
    }
    if offline_mode:
        agent_coordinator.mark_skipped("research_librarian", "offline mode: external feed access is disabled")
    elif os.environ.get("CINEMA_INTELLIGENCE_ENABLED", "1").casefold() not in {"0", "false", "no"}:
        intelligence = agent_coordinator.run(
            "research_librarian",
            lambda: run_intelligence_sync(subject_text, enabled=True),
        )
        intelligence_context = str(intelligence.get("context", "") or "")
        if intelligence_context:
            trending_context = "\n".join(part for part in (trending_context, intelligence_context) if part)
        creative_intelligence_report = {
            "enabled": True,
            "sync": intelligence.get("sync", {}),
            "summary": intelligence.get("summary", {}),
            "context_items": len([line for line in intelligence_context.splitlines() if line.strip()]),
            "error": intelligence.get("error", ""),
        }
        with open("out/creative_intelligence_report.json", "w", encoding="utf-8") as intelligence_file:
            json.dump(intelligence, intelligence_file, indent=2, ensure_ascii=False)
    elif trending_context:
        agent_coordinator.run(
            "research_librarian",
            lambda: {"context_characters": len(trending_context), "research_mode": "existing_market_research"},
        )
        creative_intelligence_report["enabled"] = False
    else:
        agent_coordinator.mark_skipped("research_librarian", "external intelligence disabled by configuration")

    deep_research_report = {
        "schema_version": 2,
        "enabled": False,
        "mode": "skipped",
        "sourcesFound": 0,
        "sources": [],
        "sourceTypes": [],
        "sourceDomains": [],
        "confidence": "none",
        "depthScore": 0,
        "queries": [],
        "insightBrief": {},
        "notice": "No external deep research context was collected for this job.",
    }
    deep_research_planned = any(
        item["key"] == "deep_research_analyst" and item["status"] == "planned"
        for item in agent_coordinator.plan["departments"]
    )
    if deep_research_planned and not offline_mode:
        research_plan = agent_coordinator.run(
            "research_methodologist",
            lambda: build_research_plan(subject_text, playbook),
        )
        deep_research_report = agent_coordinator.run(
            "deep_research_analyst",
            lambda: collect_deep_research(
                subject_text,
                existing_context=trending_context,
                playbook=playbook,
                timeout=4.0,
                plan=research_plan,
            ),
        )
        # The synthesis agent turns retrieved notes into decisions the
        # director can use: findings, mechanism, risks, motifs and hook angles.
        synthesis = agent_coordinator.run(
            "research_synthesizer",
            lambda: synthesize_research(
                list(deep_research_report.get("sources", [])),
                research_plan,
                existing_context=trending_context,
                playbook=playbook,
            ),
        )
        deep_research_report["synthesis"] = synthesis
        deep_research_report["insightBrief"] = synthesis
        deep_research_report["confidence"] = synthesis.get("confidence", "none")
        deep_research_report["depthScore"] = synthesis.get("depthScore", 0)
        deep_research_report["sourceTypes"] = synthesis.get("sourceTypes", [])
        deep_research_report["sourceDomains"] = synthesis.get("sourceDomains", [])
        research_context_block = str(deep_research_report.get("context", "") or "")
        if research_context_block:
            trending_context = "\n".join(
                part for part in (trending_context, research_context_block) if part
            )
        write_deep_research_report("out/deep_research_report.json", deep_research_report)
        print(
            "Deep research: "
            f"{deep_research_report.get('sourcesFound', 0)} open source(s), "
            f"depth={deep_research_report.get('depthScore', 0)}/100, "
            f"confidence={deep_research_report.get('confidence')}, "
            f"mode={deep_research_report.get('mode')}."
        )
    else:
        skip_reason = (
            "offline mode: external deep research is disabled" if offline_mode
            else "not activated for this brief"
        )
        for research_department in (
            "research_methodologist", "deep_research_analyst", "research_synthesizer",
        ):
            agent_coordinator.mark_skipped(research_department, skip_reason)

    product_intelligence_report = {
        "targets_checked": 0,
        "successful_targets": 0,
        "pages": [],
        "context": "",
    }
    if any(
        item["key"] == "product_intelligence" and item["status"] == "planned"
        for item in agent_coordinator.plan["departments"]
    ):
        product_intelligence_report = agent_coordinator.run(
            "product_intelligence",
            lambda: audit_configured_products(),
        )
        product_context = str(product_intelligence_report.get("context", "") or "")
        if product_context:
            trending_context = "\n".join(part for part in (trending_context, product_context) if part)
        with open("out/product_intelligence_report.json", "w", encoding="utf-8") as product_file:
            json.dump(product_intelligence_report, product_file, indent=2, ensure_ascii=False)
    else:
        agent_coordinator.mark_skipped("product_intelligence", "this production is not a product campaign")

    evidence_review = agent_coordinator.run(
        "subject_fact_checker",
        lambda: evidence_preflight(subject_text, trending_context),
    )
    is_hinglish = intent.voice.startswith("hi-IN-")
    rotation_memory = _rotation_memory()
    identity = resolve_creative_identity(
        JOB_ID,
        avoid_editing_styles=rotation_memory.recent_values(
            "editing_style", job_id=JOB_ID
        ),
        avoid_story_shapes=rotation_memory.recent_values(
            "story_shape", job_id=JOB_ID
        ),
        avoid_motion_signatures=rotation_memory.recent_values(
            "motion_signature", job_id=JOB_ID
        ),
    )
    # Creative-director v2 step 1: understand the topic before writing or
    # designing anything. The brief grounds the story in the viewer's real
    # question, tension, concrete motifs and supplied/researched evidence.
    topic_brief = agent_coordinator.run(
        "story_architect",
        lambda: comprehend_topic(
            subject_text,
            topic_kind=topic_kind,
            research_context=trending_context,
            insight_brief=deep_research_report.get("insightBrief", {}),
            input_mode=intent.input_mode,
            duration_sec=route.duration_sec,
            playbook=playbook,
            seed=JOB_ID,
        ),
    )
    creative_direction = agent_coordinator.run(
        "story_architect",
        lambda: build_creative_direction(
            subject_text,
        topic_kind=topic_kind,
        input_mode=intent.input_mode,
        production_style={
            "market_update": "newsroom_editorial",
            "commercial": "cinematic_commercial",
            "explainer": "visual_explainer",
            "travel": "documentary_travel",
            "story": "character_led_story",
            "technology": "technical_documentary",
            "general": "subject_led_editorial",
        }.get(topic_kind, "subject_led_editorial"),
        seed=JOB_ID,
        research_context=trending_context,
        identity=identity,
        previous_scene_types=rotation_memory.previous_scene_types(JOB_ID),
        ),
    )

    viral_plan = agent_coordinator.run(
        "audience_psychologist",
        lambda: build_viral_plan(
        route.prompt,
        intent.mode,
        intent.duration_sec,
        trending_context=trending_context,
        variation_key=JOB_ID,
        ),
    )
    scene_count_instruction = f"exactly {viral_plan.scene_count}"

    # One authoritative direction object for script, psychology, 2D/3D, camera,
    # lens, lighting, mood, effects, keyframes, sound and marketing.
    master_direction = agent_coordinator.run(
        "executive_producer",
        lambda: build_master_direction(
            subject_text,
        identity,
        viral_plan,
        scene_count=viral_plan.scene_count,
            topic_kind=topic_kind,
            format_hint=orientation,
            input_mode=intent.input_mode,
            research_context=trending_context,
            brand=intent.brand,
            brand_color=intent.color,
            allow_gemini=not offline_mode,
        ),
    )

    # Creative-director v2 step 2: turn topic comprehension + recent-work
    # memory into one coherent, renderer-ready art direction. Consecutive jobs
    # avoid the previous family, palette, type pairing, layout, motif,
    # transition and caption treatment.
    explicit_brand_color = bool(
        re.search(r"(?<!\S)--color=#[0-9A-Fa-f]{6}(?=\s|$)", RAW_PROMPT)
    ) or (intent.brand == "IFXTRADES" and str(intent.color).upper() == "#D4AF37")
    art_direction = agent_coordinator.run(
        "story_architect",
        lambda: build_art_direction(
            topic_brief,
            seed=JOB_ID,
            identity=identity,
            master_direction=master_direction,
            playbook=playbook,
            brand=intent.brand,
            brand_color=intent.color if explicit_brand_color else "",
            format_hint=orientation,
            scene_count=viral_plan.scene_count,
            duration_sec=route.duration_sec,
            recent=rotation_memory.recent_art_direction(JOB_ID, limit=3),
        ),
    )
    print(
        "Art direction: "
        f"{art_direction.get('familyLabel')} | "
        f"{art_direction.get('palette', {}).get('name')} | "
        f"{art_direction.get('typography', {}).get('name')} | "
        f"{art_direction.get('layout', {}).get('system')} | "
        f"{art_direction.get('signature')}"
    )

    brand_style_instruction = (
        "IFXTRADES EDITORIAL STANDARD: This is a premium financial-technology explainer, not a hype ad. "
        "Keep IFX gold (#D4AF37) as a recognizable emphasis and cyan (#00D4FF) only for technical/data accents; "
        "use the scene's real or researched environment to determine background and lighting, including bright scenes when appropriate. "
        "Keep the logo, type system and a restrained gold accent consistent across the account, but vary visual treatment and palette balance by episode. "
        "Keep one clear message per scene. Headlines should be concise (ideally 3–6 words), kickers 1–3 words, "
        "and sublines one short explanatory sentence. Never layer two headlines, place captions over the title, "
        "or put essential text near the frame edges. Keep a generous top, side and bottom safe area. "
        "Use genuine trading interfaces, market structure, execution workflow, risk controls, VPS/server "
        "infrastructure and clearly labelled conceptual diagrams when relevant. Avoid casino imagery, "
        "money piles, luxury cars, rockets, fake profit dashboards, generic crypto visuals and decorative "
        "charts without sourced values. Explain technical terms in plain language. No profit promises, "
        "signal-selling language or unsupported performance claims."
        if intent.brand == "IFXTRADES" else ""
    )
    sys_prompt = SYSTEM_PROMPT.format(
        brand_style_instruction=brand_style_instruction,
        target_words=intent.target_words,
        min_narration_words=max(30, intent.min_narration_words),
        scene_count_instruction=scene_count_instruction,
        lang_instruction=intent.lang_instruction,
        style_instruction=viral_plan.system_instruction,
        creative_direction=creative_direction,
        brand=intent.brand,
        color=intent.color,
        mode=intent.mode,
    )
    sys_prompt += "\n\n" + direction_instruction(master_direction)
    sys_prompt += "\n\n" + topic_brief_instruction(topic_brief)
    sys_prompt += "\n\n" + art_direction_instruction(art_direction, topic_brief)
    sys_prompt += "\n\n" + playbook_instruction(playbook, viral_plan.scene_count)
    if re.search(r"\bday\s+(?:one|1)\s+(?:of\s+)?trading\s+gold\b", subject_text, re.I):
        sys_prompt += (
            "\n\nSERIES EPISODE: Open as Day One of learning to trade gold. "
            "Follow one chronological practice session: identify XAU/USD, inspect its quote and spread, "
            "check the calendar, define invalidation and risk before a simulated order, then journal the result. "
            "End by previewing the next episode. Use scene subjects that show these actions. "
            "Do not recast the episode as market news or claim a real trade, price or result without evidence."
        )
    if route.documentary:
        sys_prompt += "\n\n" + documentary_direction(
            route.duration_sec,
            route.research_context,
        )

    prompt_context = os.environ.get("PROMPT_CONTEXT", "").strip()
    reference_context = (
        reference_prompt_context("out/reference_style.json")
        if _reference_files_are_current("out/reference_style.json") else ""
    )
    if reference_context:
        prompt_context = "\n".join(part for part in (prompt_context, reference_context) if part)
    if trending_context and not route.research_context:
        prompt_context = "\n".join(
            part for part in (prompt_context, trending_context) if part
        )

    latest_brief = intent.script_text if intent.input_mode == "script" else intent.prompt
    full_prompt = enhance_story_prompt(
        compose_story_prompt(latest_brief, prompt_context),
        viral_plan,
    )
    full_prompt += (
        "\n\nCURRENT PRODUCTION: " + JOB_ID
        + "\nINPUT MODE: " + intent.input_mode
        + "\nTOPIC CLASS: " + topic_kind
        +         "\nUse a fresh angle and distinct shots for this production."
    )
    full_prompt += "\n\n" + topic_brief_instruction(topic_brief)
    full_prompt += "\n\n" + art_direction_instruction(art_direction, topic_brief)
    full_prompt += "\n\n" + playbook_instruction(playbook, viral_plan.scene_count)

    if market_snapshot.get("available"):
        # This is the grounding block. It must reach the storyboard model even
        # when the market router already supplied its own research context.
        full_prompt += (
            "\n\n" + str(market_snapshot.get("context", ""))
            + "\nUse only these exact values for market numbers. Attribute the wire, "
              "source and timestamp. Do not invent a price, cause or direction call."
        )

    if offline_mode:
        grounded = (
            build_news_storyboard(
                full_prompt,
                market_snapshot,
                brand=intent.brand,
                color=intent.color,
                mode=intent.mode,
                is_hinglish=is_hinglish,
                seed=JOB_ID,
            )
            if request_mode in {"news", "daily"} and market_snapshot.get("available")
            else {}
        )
        if grounded:
            storyboard = agent_coordinator.run(
                "scriptwriter",
                lambda: validate_storyboard(
                    grounded,
                    1 if intent.input_mode == "script" else min(35, intent.min_narration_words),
                    editorial_quality_check=intent.input_mode != "script",
                ),
            )
        elif intent.input_mode == "script":
            storyboard = agent_coordinator.run(
                "scriptwriter",
                lambda: build_script_storyboard(
                    latest_brief,
                    intent.brand,
                    intent.color,
                    intent.mode,
                    is_hinglish,
                    job_id=JOB_ID,
                ),
            )
        else:
            storyboard = agent_coordinator.run(
                "scriptwriter",
                lambda: build_fallback_storyboard(
                    full_prompt,
                    intent.brand,
                    intent.color,
                    intent.mode,
                    is_hinglish,
                    min_words=intent.min_narration_words,
                    max_words=round(intent.duration_sec * 2.7),
                ),
            )
    else:
        storyboard = agent_coordinator.run(
            "scriptwriter",
            lambda: generate_storyboard(
            full_prompt,
            sys_prompt,
            1 if intent.input_mode == "script" else intent.min_narration_words,
            brand=intent.brand,
            color=intent.color,
            mode=intent.mode,
            is_hinglish=is_hinglish,
            variation_key=JOB_ID,
            script_mode=intent.input_mode == "script",
            max_narration_words=(
                None if intent.input_mode == "script"
                else round(intent.duration_sec * 2.7)
            ),
            market_snapshot=market_snapshot,
            request_mode=request_mode,
            script_text=latest_brief if intent.input_mode == "script" else "",
            ),
        )

    if intent.input_mode == "script":
        # The supplied script is canonical; keep a media-capable scene plan.
        storyboard = agent_coordinator.run(
            "storyboard_director",
            lambda: harden_script_storyboard(
                storyboard,
                sanitize_narration(intent.script_text),
                brand=intent.brand,
                color=intent.color,
                mode=intent.mode,
                is_hinglish=is_hinglish,
                job_id=JOB_ID,
            ),
        )

    # Senior editor pass: a bounded critique of hooks, headlines and shot
    # specificity before any media is fetched. Gemini is used when configured;
    # the deterministic editor runs otherwise.
    storyboard = agent_coordinator.run(
        "hook_engineer",
        lambda: apply_editor_pass(
            storyboard,
            allow_gemini=not offline_mode,
            protect_visual_queries=intent.input_mode == "script",
        ),
    )
    storyboard = apply_master_direction(storyboard, master_direction)
    if intent.input_mode == "brief" and request_mode not in {"news", "daily"}:
        storyboard = ground_degraded_workflow(
            storyboard, RAW_PROMPT, topic_kind, is_hinglish=is_hinglish,
            target_seconds=route.duration_sec if intent.input_mode != "script" else None,
            min_words=intent.min_narration_words if intent.input_mode != "script" else None,
        )

    # A user-supplied script is the canonical voiceover. The model only directs its visuals.
    narration_source = (
        intent.script_text if intent.input_mode == "script" else storyboard["narration"]
    )
    narration = sanitize_narration(narration_source)
    hook = storyboard.get("hook")
    if intent.input_mode == "script":
        # The supplied script is canonical. The opening line is the real hook;
        # never let a model or instruction prefix replace it.
        hook = re.split(r"(?<=[.!?।])\s+", narration.strip(), maxsplit=1)[0]
        clean_title = derive_public_title(RAW_PROMPT, narration)
        if clean_title:
            storyboard["title"] = clean_title
        storyboard["hook"] = hook
    if not isinstance(hook, str) or not hook.strip():
        hook = re.split(r"(?<=[.!?])\s+", narration.strip(), maxsplit=1)[0]
    hook = re.sub(r"\s+", " ", hook).strip()[:180]
    hook_type = str(storyboard.get("hookType", "")).strip().casefold()
    if hook_type not in {"question", "contradiction", "stake", "reveal", "demo"}:
        hook_type = viral_plan.hook_type
    scenes = agent_coordinator.run(
        "storyboard_director",
        lambda: diversify_scenes(storyboard.get("scenes", [])),
    )
    scenes = apply_hook_opening(scenes, hook)
    if not offline_mode and intent.input_mode != "script":
        scenes = _refine_visual_queries(scenes, full_prompt)
    scenes = apply_shot_variety(scenes, JOB_ID)
    scenes = apply_motion_direction(scenes, topic_kind, JOB_ID)
    scenes = enforce_explainer_visuals(
        scenes, topic_kind, preserve_media=intent.input_mode == "script"
    )
    previous_treatments = rotation_memory.previous_treatments(JOB_ID, limit=1)
    scenes = agent_coordinator.run(
        "visual_art_director",
        lambda: assign_visual_language(
            scenes,
        topic_kind,
        JOB_ID,
        orientation,
            avoid_treatments=previous_treatments[0] if previous_treatments else None,
        ),
    )
    # VFX supervisor applies the playbook story tree, VFX cues, camera cycle,
    # transitions and caption style to every scene.
    scenes = agent_coordinator.run(
        "vfx_supervisor",
        lambda: apply_playbook_to_scenes(scenes, playbook, JOB_ID),
    )
    # Master editor-in-chief reviews and repairs the plan before assets,
    # narration timing and render work spend any time.
    approval_bundle = agent_coordinator.run(
        "master_approval_editor",
        lambda: approve_and_repair_storyboard(
            {**storyboard, "scenes": scenes, "hook": hook},
            playbook,
            narration,
            job_id=JOB_ID,
            input_mode=intent.input_mode,
            request_mode=request_mode,
        ),
    )
    master_approval = approval_bundle["approval"]
    scenes = approval_bundle["storyboard"].get("scenes", scenes)
    os.makedirs("out", exist_ok=True)
    with open("out/master_approval_report.json", "w", encoding="utf-8") as approval_file:
        json.dump(master_approval, approval_file, indent=2, ensure_ascii=False)
    print(
        f"Master approval: {master_approval.get('score')}/100 "
        f"({'approved' if master_approval.get('approved') else 'needs attention'}), "
        f"repairs={len(master_approval.get('repairsApplied', []))}."
    )

    # Four final-cut desks compete with complete per-scene directions. The
    # final-cut producer picks the winning desk and blends specialist scenes.
    cut_department_map = {
        "apple_product_film": "apple_product_film_director",
        "cinematic_vfx_trailer": "cinematic_vfx_director",
        "kinetic_editorial": "kinetic_editorial_director",
        "film_documentary_color": "film_color_director",
    }
    cut_proposals = {}
    for desk_key, department_key in cut_department_map.items():
        cut_proposals[desk_key] = agent_coordinator.run(
            department_key,
            lambda desk_key=desk_key: propose_final_cut(
                desk_key, scenes, playbook, subject_text, JOB_ID
            ),
        )
    selected_cut = agent_coordinator.run(
        "final_cut_producer",
        lambda: select_final_cut(
            cut_proposals, playbook, scenes, subject_text, JOB_ID
        ),
    )
    scenes, final_cut = apply_selected_cut(scenes, selected_cut)
    # Attach the production's per-scene design cues (composition, motif,
    # accent colour, transition, camera language) after the final-cut blend so
    # the renderer can execute one coherent visual identity.
    scenes = apply_art_direction_to_scenes(scenes, art_direction)
    print(
        f"Final cut winner: {final_cut.get('winnerTitle')} "
        f"({final_cut.get('winnerScore')} pts, blends={len(final_cut.get('blends', []))})."
    )
    news_media_assignments: dict[int, dict[str, str]] = {}
    if market_snapshot.get("available") and request_mode in {"news", "daily"}:
        try:
            market_snapshot = download_news_images(market_snapshot, "public")
            scenes = enrich_scenes_with_market_data(scenes, market_snapshot, topic_kind)
            news_media_assignments = market_media_assignments(scenes, market_snapshot)
            if news_media_assignments:
                print(
                    "IFX news visuals: attached live wire images to "
                    f"{len(news_media_assignments)} scene(s)."
                )
        except Exception as error:
            print(f"IFX market enrichment skipped after an error: {error}")
    SCENE_MEDIA_FILES.clear()
    SCENE_MEDIA_CREDITS.clear()
    if not scenes:
        raise RuntimeError("Creative director returned no usable scenes.")

    if offline_mode:
        words, total_duration = agent_coordinator.run(
            "audio_director",
            lambda: synthesize_offline_voice_and_timings(narration, "public/voiceover.mp3"),
        )
        alignment_report = {
            "selected": "offline_tts",
            "expected_words": len(words),
            "aligned_words": len(words),
            "coverage": 1.0 if words else 0.0,
            "reason": "offline TTS timing track retained",
        }
    else:
        words, total_duration = agent_coordinator.run(
            "audio_director",
            lambda: asyncio.run(
                synthesize_voice_and_timings(narration, intent.voice, "public/voiceover.mp3")
            ),
        )
        words, total_duration = trim_voiceover_silence(
            "public/voiceover.mp3", words
        )

        language_code = "hi" if is_hinglish else "en"
        aligned_words = align_with_whisperx(
            "public/voiceover.mp3",
            narration,
            language=language_code,
        )
        if not aligned_words:
            aligned_words = align_with_faster_whisper(
                "public/voiceover.mp3",
                narration,
                language=language_code,
            )
        words, alignment_report = select_word_alignment(words, aligned_words, narration)
        print(
            "Caption alignment: "
            f"{alignment_report['selected']} "
            f"({alignment_report['aligned_words']}/{alignment_report['expected_words']} words, "
            f"{alignment_report['coverage']:.0%}; {alignment_report['reason']})."
        )

    if intent.brand == "IFXTRADES" and trending_context:
        source_domains = sorted({
            match.group(1).lower()
            for match in re.finditer(r"https?://(?:www\.)?([^/\s)]+)", trending_context)
        })
        if source_domains:
            source_note = "RESEARCH LEADS · " + " · ".join(source_domains[:3])
            for scene in scenes:
                scene["sourceNote"] = source_note

    # A supplied reference video now produces a measured edit plan. Apply it
    # before scene timing so weights and typography affect both the Remotion
    # timeline and the already-synthesised narration duration.
    style_profile = (
        load_style_profile("out/reference_style_profile.json")
        if _reference_files_are_current("out/reference_style_profile.json") else {}
    )
    if style_profile.get("available"):
        scenes = apply_edit_plan(scenes, style_profile, total_duration)

    if request_mode not in {"news", "daily"}:
        product_brief = intent.script_text if intent.input_mode == "script" else RAW_PROMPT
        scenes = agent_coordinator.run(
            "motion_graphic_designer",
            lambda: direct_product_motion(scenes, product_brief, topic_kind),
        )

    asset_dir = os.environ.get("CINEMA_AUDIO_ASSET_DIR", "assets/audio")
    beat_track = os.path.join(
        asset_dir,
        "phonk_bed.mp3" if viral_plan.score_style == "phonk" else "cinema_bed.mp3",
    )
    beat_timestamps = analyze_beat_timestamps(beat_track, total_duration)

    total_weight = sum(float(scene.get("weight", 1.0)) for scene in scenes)
    cursor = 0.0
    timed_scenes = []
    video_scene_indexes = choose_video_scene_indexes(
        scenes,
        max_clips=max(0, min(8, int(os.environ.get("CINEMA_MAX_VIDEO_CLIPS", "5")))),
    )
    reference_scene_assets = (
        prepare_reference_images(
            scenes, "out/reference_manifest.json", orientation, "public"
        )
        if _reference_files_are_current("out/reference_manifest.json") else {}
    )

    for idx, scene in enumerate(scenes):
        duration = (
            total_duration / len(scenes)
            if viral_plan.fast_cuts
            else (float(scene.get("weight", 1.0)) / max(total_weight, 1e-6)) * total_duration
        )
        scene["startSec"] = round(cursor, 2)
        cursor = total_duration if idx == len(scenes) - 1 else cursor + duration
        scene["endSec"] = round(cursor, 2)

        query = str(scene.get("visualQuery", "")).strip()
        media_mode = str(scene.get("mediaMode", "")).strip().casefold()
        clip_path = f"public/media/scene_{idx}.mp4"
        news_assignment = news_media_assignments.get(idx)
        blender_video = (
            scene.get("type") == "three_d_product"
            and idx not in reference_scene_assets
            and not news_assignment
            and render_blender_clip(clip_path, duration, orientation)
        )
        generated_video = (
            not blender_video
            and allow_generated
            and not news_assignment
            and idx not in reference_scene_assets
            and not offline_mode
            and idx in video_scene_indexes
            and media_mode not in {"still", "graphic"}
            and try_generate_ai_video_clip(query, idx, orientation, clip_path)
        )
        if idx in reference_scene_assets:
            media_file, media_kind = reference_scene_assets[idx], "image"
            SCENE_MEDIA_FILES[idx] = [media_file]
            if scene.pop("productMotion", None):
                scene["mediaMode"] = "image"
                scene["visualTreatment"] = "editorial_split"
                scene.pop("graphicIntent", None)
        elif news_assignment:
            # The selected wire story carries its own current photograph. It is
            # stronger evidence than an unrelated stock clip, so it wins this
            # scene without being stretched beyond its native framing.
            media_file, media_kind = news_assignment["file"], "image"
            SCENE_MEDIA_FILES[idx] = [media_file]
            SCENE_MEDIA_CREDITS[idx] = news_assignment.get("credit", "")
        elif blender_video:
            media_file, media_kind = f"media/scene_{idx}.mp4", "video"
            scene["mediaMode"] = "video"
            scene["type"] = "editorial_montage"
            scene["visualTreatment"] = "hero_full_bleed"
            scene.pop("productMotion", None)
        elif media_mode == "graphic":
            # The director explicitly asked for a designed graphic beat. Do not
            # staple an unrelated CC0 photograph behind it to raise a coverage
            # number; an explainer's hero and end card are designed on purpose.
            media_file, media_kind = "", "none"
        elif generated_video:
            media_file, media_kind = f"media/scene_{idx}.mp4", "video"
        else:
            media_file, media_kind = agent_coordinator.run(
                "asset_researcher",
                lambda: fetch_broll_or_ai_visual(
                    query, idx, orientation, allow_generated=allow_generated,
                ),
            )

        scene["mediaFile"] = media_file
        scene["mediaKind"] = media_kind
        scene["mediaFiles"] = SCENE_MEDIA_FILES.get(
            idx, [media_file] if media_file else []
        )
        credit = SCENE_MEDIA_CREDITS.get(idx)
        if credit:
            scene["mediaCredit"] = credit
        scene["visualSeed"] = stable_visual_seed(JOB_ID, idx, query)
        if media_kind == "image" and media_file:
            media_on_disk = os.path.join("public", str(media_file).lstrip("/"))
            if os.path.isfile(media_on_disk):
                measured_track = focus_track(media_on_disk)
                if measured_track:
                    update_motion_track(scene, measured_track)
        scene["sceneIndex"] = idx
        timed_scenes.append(scene)

    beat_snaps = snap_scene_boundaries_to_beats(timed_scenes, beat_timestamps)
    if beat_snaps:
        print(f"Editor timing: snapped {beat_snaps} scene cuts to the music beat.")

    # Explicit keyframe choreography. The renderer reads scene["craft"], so a
    # cut, punch, camera drift and pattern interrupt are authored data rather
    # than invisible component-local guesses.
    edit_plan = agent_coordinator.run(
        "keyframe_choreographer",
        lambda: build_edit_plan(
            timed_scenes,
        job_id=JOB_ID,
        beats=beat_timestamps,
            total_duration=total_duration,
        ),
    )

    final_cut_timeline = build_edit_timeline(timed_scenes)
    final_cut["editTimeline"] = final_cut_timeline
    write_final_cut_report("out/final_cut_competition.json", final_cut, final_cut_timeline)
    print(
        f"Final cut timeline: {len(final_cut_timeline)} micro-beats across "
        f"{len(timed_scenes)} scenes."
    )

    # Visual audit is diagnostic: a weak asset is reported instead of being disguised as success.
    timed_scenes = dedupe_scene_media(timed_scenes, "public")
    rotation_memory.record(
        JOB_ID,
        editing_style=identity.editing_style,
        story_shape=identity.story_shape,
        motion_signature=identity.motion_signature,
        art_direction=art_direction,
        topic_brief=topic_brief,
        scenes=timed_scenes,
    )
    visual_report = agent_coordinator.run(
        "film_critic",
        lambda: audit_visual_plan(timed_scenes, "public"),
    )
    if visual_report.get("warnings"):
        for warning in visual_report["warnings"]:
            print(f"VISUAL QA WARNING: {warning}")

    score_source = (
        "audiocraft-musicgen"
        if try_audiocraft_score(full_prompt, "public/ambient_score.mp3", total_duration)
        else ""
    )
    score_credit = ""
    if not score_source:
        # Prefer a licensed instrumental when the catalogue answers.
        # The offline fallback is an original rhythmic instrumental.
        licensed_score = fetch_licensed_score(
            total_duration,
            "public/ambient_score.mp3",
            score_style=viral_plan.score_style,
            seed=f"{JOB_ID}|{viral_plan.archetype}",
            topic=subject_text,
        )
        if licensed_score is not None:
            score_source = f"openverse-{licensed_score.provider}"
            score_credit = licensed_score.credit
            print(f"Licensed background score: {score_credit}")
    if not score_source:
        synthesize_ambient_cinema_score(
            total_duration,
            "public/ambient_score.mp3",
            timed_scenes,
            score_style=viral_plan.score_style,
        )
        score_source = "synthesized-bed"
    boom_file, whoosh_file = synthesize_transition_sfx("public")
    reveal_times = []
    for craft in edit_plan["scenes"]:
        if craft.get("interrupt"):
            reveal_times.append(craft["interrupt"]["atSec"])
        for reset in craft.get("resets", []):
            reveal_times.append(reset["atSec"])
    mix_final_audio(
        "public/voiceover.mp3",
        "public/ambient_score.mp3",
        "public/master_audio.mp3",
        timed_scenes,
        total_duration,
        reveal_times=reveal_times,
    )

    output = {
        "title": storyboard.get("title", "Cinema AI Video"),
        "hook": hook,
        "hookType": hook_type,
        "narration": narration,
        "wordAnalysis": analyze_words(
            narration,
            words,
            max_online=16,
            resolve_online=(
                not offline_mode
                and os.environ.get("CINEMA_WORD_MEANING", "1").casefold() not in {"0", "false", "no"}
            ),
            timeout=4.0,
        ),
        "editorDirection": (style_profile.get("editor_rules") or [])[:5],
        "brandTag": intent.brand or storyboard.get("explicitWorkflowBrand", ""),
        "themeColor": intent.color,
        "mode": intent.mode,
        "viralMode": viral_plan.archetype,
        "topicKind": topic_kind,
        "editingStyle": identity.editing_style,
        "storyShape": identity.story_shape,
        "motionSignature": identity.motion_signature,
        "motionMotifs": list(identity.motifs),
        "inputMode": intent.input_mode,
        "jobId": JOB_ID,
        "storyboardProvider": storyboard.get("storyboardProvider", "topic-aware-fallback"),
        "editorNotes": storyboard.get("editorNotes", []),
        "editorScore": storyboard.get("editorScore"),
        "editorSource": storyboard.get("editorSource", "local-editor"),
        "masterDirection": master_direction,
        "topicBrief": topic_brief,
        "artDirection": art_direction,
        "artDirectionSignature": art_direction.get("signature", ""),
        "playbookKey": playbook.get("key", ""),
        "playbookTitle": playbook.get("title", ""),
        "playbook": {
            "key": playbook.get("key", ""),
            "title": playbook.get("title", ""),
            "summary": playbook.get("summary", ""),
            "beats": playbook.get("beats", []),
            "voice": playbook.get("voice", {}),
            "vfxStack": playbook.get("vfxStack", []),
            "captionStyle": playbook.get("captionStyle", "documentary"),
        },
        "masterApproval": master_approval,
        "finalCut": final_cut,
        "deepResearch": {
            "enabled": deep_research_report.get("enabled", False),
            "mode": deep_research_report.get("mode", "skipped"),
            "sourcesFound": deep_research_report.get("sourcesFound", 0),
            "sources": deep_research_report.get("sources", []),
            "sourceTypes": deep_research_report.get("sourceTypes", []),
            "sourceDomains": deep_research_report.get("sourceDomains", []),
            "confidence": deep_research_report.get("confidence", "none"),
            "depthScore": deep_research_report.get("depthScore", 0),
            "queries": deep_research_report.get("queries", []),
            "insightBrief": deep_research_report.get("insightBrief", {}),
        },
        "voiceProvider": VOICE_PROVIDER,
        "degradedMode": bool(storyboard.get("degradedMode", False)),
        "requestMode": request_mode,
        "marketData": (
            {
                "available": True,
                "source": market_snapshot.get("source", "IFXTrades Market Desk"),
                "asOf": market_snapshot.get("asOf", ""),
                "newsCount": len(market_snapshot.get("news", [])),
                "quoteCount": len(market_snapshot.get("market", [])),
                "calendarCount": len(market_snapshot.get("calendar", [])),
                "primarySymbols": market_snapshot.get("primarySymbols", []),
            }
            if market_snapshot.get("available")
            else {"available": False}
        ),
        "researchContext": trending_context,
        "visualQuality": visual_report,
        "beatSync": viral_plan.beat_sync,
        "beatTimestamps": beat_timestamps,
        "editPlan": edit_plan,
        "format": intent.format,
        "requestedDurationSec": (
            route.duration_sec if intent.input_mode != "script" else None
        ),
        "totalDurationSec": round(total_duration, 2),
        "scenes": timed_scenes,
        "words": words,
        "captionAlignment": alignment_report,
        "voiceoverFile": "voiceover.mp3",
        "ambientScoreFile": "ambient_score.mp3",
        "ambientScoreSource": score_source,
        "ambientScoreCredit": score_credit,
        "masterAudioFile": "master_audio.mp3",
        "sfxBoomFile": boom_file,
        "sfxWhooshFile": whoosh_file,
        "sfxPopFile": "sfx_pop.mp3",
        "sfxFiles": SFX_VARIANTS,
    }
    media_kind_counts: dict[str, int] = {}
    query_sources: dict[str, int] = {}
    for scene in timed_scenes:
        kind = str(scene.get("mediaKind", "none"))
        media_kind_counts[kind] = media_kind_counts.get(kind, 0) + 1
        source = str(scene.get("visualQuerySource", "storyboard"))
        query_sources[source] = query_sources.get(source, 0) + 1
    agent_manifest = agent_coordinator.write()
    production_diagnostics = {
        "jobId": JOB_ID,
        "evidencePreflight": evidence_review,
        "topicBrief": {
            "subject": topic_brief.get("subject", ""),
            "primaryDomain": topic_brief.get("primaryDomain", ""),
            "viewerQuestion": topic_brief.get("viewerQuestion", ""),
            "thesis": topic_brief.get("thesis", ""),
            "evidenceMode": (topic_brief.get("evidence") or {}).get("mode", ""),
            "comprehensionScore": topic_brief.get("comprehensionScore", 0),
        },
        "artDirection": {
            "signature": art_direction.get("signature", ""),
            "family": art_direction.get("family", ""),
            "familyLabel": art_direction.get("familyLabel", ""),
            "palette": (art_direction.get("palette") or {}).get("key", ""),
            "typography": (art_direction.get("typography") or {}).get("key", ""),
            "layout": (art_direction.get("layout") or {}).get("system", ""),
            "motif": (art_direction.get("graphics") or {}).get("motif", ""),
            "transition": (art_direction.get("motion") or {}).get("transition", ""),
            "caption": (art_direction.get("captions") or {}).get("key", ""),
            "recentContext": (art_direction.get("uniqueness") or {}).get("recentFamiliesAvoided", []),
        },
        "creativeIntelligence": creative_intelligence_report,
        "productIntelligence": {
            "targetsChecked": product_intelligence_report.get("targets_checked", 0),
            "successfulTargets": product_intelligence_report.get("successful_targets", 0),
            "pagesInspected": len(product_intelligence_report.get("pages", [])),
        },
        "agentManifest": "out/agent_manifest.json",
        "agentSummary": agent_manifest["summary"],
        "sceneCount": len(timed_scenes),
        "mediaBackedScenes": int(visual_report.get("media_backed_scenes", 0)),
        "mediaCoverage": round(
            int(visual_report.get("media_backed_scenes", 0)) / max(1, len(timed_scenes)),
            3,
        ),
        "openingMediaBacked": bool(
            timed_scenes
            and timed_scenes[0].get("mediaKind") in {"image", "video"}
        ),
        "mediaKinds": media_kind_counts,
        "visualTreatments": visual_report.get("visual_treatments", []),
        "visualQuerySources": query_sources,
        "editingStyle": identity.editing_style,
        "storyShape": identity.story_shape,
        "motionSignature": identity.motion_signature,
        "shotFamilies": [
            str(scene.get("shotFamily", "")) for scene in timed_scenes
        ],
        "playbookKey": playbook.get("key", ""),
        "finalCutWinner": final_cut.get("winner", ""),
        "finalCutScore": final_cut.get("winnerScore"),
        "finalCutTimelineEvents": len(final_cut_timeline),
        "deepResearchSources": deep_research_report.get("sourcesFound", 0),
        "formatSpecialist": format_specialist_output,
        "masterApprovalScore": master_approval.get("score"),
        "masterApprovalPassed": master_approval.get("approved"),
        "freeLlmProviders": free_llm_providers(),
        "freeLlmKeys": free_llm_diagnostics(),
        "providerState": {
            "aiImageCooling": time.time() < _AI_IMAGE_COOLDOWN_UNTIL,
            "aiVideoCooling": time.time() < _AI_VIDEO_COOLDOWN_UNTIL,
            "wikimediaApiCooling": time.time() < _WIKIMEDIA_COOLDOWN_UNTIL,
            "wikimediaUploadCooling": time.time() < _WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL,
        },
    }
    output["productionDiagnostics"] = production_diagnostics
    with open("public/video_data.json", "w", encoding="utf-8") as output_file:
        json.dump(output, output_file, indent=2)
    with open("out/production_report.json", "w", encoding="utf-8") as report_file:
        json.dump(
            {
                "diagnostics": production_diagnostics,
                "topicBrief": topic_brief,
                "artDirection": art_direction,
                "visualQuality": visual_report,
                "agentManifest": agent_manifest,
            },
            report_file,
            indent=2,
        )

    if os.environ.get("OTIO_EXPORT_ENABLED", "").casefold() in {"1", "true", "yes"}:
        try:
            if export_otio(output, "out/final.otio"):
                print("Exported OpenTimelineIO edit timeline to out/final.otio.")
        except Exception as error:
            print(f"Optional OpenTimelineIO export unavailable: {error}")

    print(
        f"Mastered {total_duration:.2f}s {intent.mode} film | "
        f"Topic: {topic_kind} | Input: {intent.input_mode} | "
        f"Scenes: {len(timed_scenes)} | AI video attempts: {len(video_scene_indexes)} | "
        f"Words: {len(words)} | Provider: {output['storyboardProvider']}"
    )

if __name__ == "__main__":
    main()
