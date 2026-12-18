"""Master director: one authoritative brief for every production discipline.

It turns the brief, creative identity and viral plan into a single structured
direction object covering concept, audience psychology, script discipline,
2D/3D visual system, camera/lens, lighting, mood, effects, keyframe editing,
sound and marketing. Gemini supplies the brief when a key is configured; the
deterministic director produces the same schema otherwise.

Hard rules: no invented facts, no named-creator imitation, no supplied-script
rewrites, no brand or CTA unless requested.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any

import requests

try:
    from .creative_director import CreativeIdentity
    from .editorial_blueprint import build_editorial_blueprint, editorial_blueprint_instruction
except ImportError:
    from creative_director import CreativeIdentity
    from editorial_blueprint import build_editorial_blueprint, editorial_blueprint_instruction


MASTER_SYSTEM_PROMPT = """You are the master director of a premium short-form video studio.
You direct every discipline at once: original script shape, audience psychology,
2D/3D animation, camera and lens, lighting, mood, effects, keyframe editing,
sound design and marketing. Return ONE valid JSON object with exactly these keys:

{
  "concept": {"oneLine": "...", "audience": "...", "psychology": {"scrollTrigger": "...", "desiredEmotion": "...", "retentionPromise": "..."}},
  "script": {"voiceoverStrategy": "...", "lineStyle": "...", "hookRule": "...", "wordCountTarget": 0},
  "visualSystem": {"style": "...", "medium": "2d|3d|hybrid|live|graphic", "mediumReason": "...", "palette": "...", "typography": "...", "mood": "...", "brandAnchor": "...", "variationRule": "..."},
  "camera": {"lens": "..." , "movementGrammar": "...", "framing": "...", "depthOfField": "..."},
  "lighting": {"setup": "...", "key": "...", "fill": "...", "colorTemperature": "..."},
  "effects": ["..."],
  "editing": {"cutRhythm": "...", "keyframePolicy": "...", "transitions": "...", "patternInterrupts": "..."},
  "audio": {"music": "...", "sfx": "...", "voice": "..."},
  "scenes": [{"index": 0, "storyRole": "...", "shot": "...", "visualAction": "...", "proofObject": "...", "motionPurpose": "...", "cutReason": "...", "soundEvent": "...", "lens": "...", "lighting": "...", "mood": "...", "effects": [], "onScreenText": "..."}],
  "marketing": {"caption": "...", "hashtags": ["..."], "cta": "", "coverIdea": "...", "distributionPsychology": "...", "feedContinuity": "...", "episodeVariation": "..."}
}

NON-NEGOTIABLE:
- Never invent facts, prices, statistics, quotations, testimonials or sources.
- Never imitate a named creator or copy their footage, layout, script or audio.
- Do not add a brand, logo, watermark or call to action unless the brief explicitly requests one.
- A supplied script is immutable: direct visuals around it, never rewrite it.
- On-screen text must be at most 6 words per scene and must not repeat the narration.
- Visual queries and shot descriptions must name physical subjects, places or real interfaces.
- Keep every string short and directly usable by a renderer.
- Analyze the topic, audience, requested outcome, evidence available, format and platform before choosing a look.
- 2D, 3D, glassmorphism, charts, kinetic type, footage and transitions are capabilities, not mandatory ingredients. Choose a medium only when it makes this specific idea clearer; explain that choice.
- Never make every scene dark, glossy, glass-panelled, 3D, chart-led or transition-heavy. Do not repeat a house template from reel to reel.
- Settle entrances within 0.25–0.55 seconds. Use stable framing during reading and precise cursor contact for software actions. Reserve handheld movement for a brief that explicitly calls for it.
- Design music with phrase changes and brief sound effects at visible actions. Keep voice clear, avoid continuous noise textures, and leave the final CTA readable.
- Give each scene one visual action, one proof object or intentional emotional beat, a motion purpose, and a reason for its cut. Effects may be empty; never add decoration to fill a checklist.
- Keep the Instagram feed recognizable through a small, stable brand anchor (when supplied), while varying subject, scene grammar, palette balance, shot scale and hook for this episode.
- Avoid generic phrases such as "viewers scrolling". Infer a concrete audience and their unanswered question from the brief; ask for clarification only when a production cannot safely proceed without it.

CRAFT DOCTRINE (studio-level, pixel to pixel):
- Direct every scene as a deliberate frame: one focal subject, protected title safe area, readable contrast, shaped key light, visible shadow detail and a motivated camera move. Never settle for a flat gradient card with text.
- Every second must earn attention: change something meaningful on screen at least every 0.6-1.4 seconds and settle before on-screen text is read. Use a pattern interrupt only when it adds information or emotion.
- Track attention with measured motion, not random shake: push toward the proof object, ease cursor contact, and keep the crop inside the frame.
- Treat shadow, colour, grain and VFX as one grade: warm rim with cool shadow or clean neutral studio, consistent accent colour, halation and particles only on motivated highlights, never covering text.
- Sound is part of the edit: clean voice on top, music ducks under speech, accents land on visible actions, and the final CTA has room to breathe.
- If the brief supplies a script, preserve every supplied word in order as the voiceover; direct visuals and timing around it, never paraphrase or drop a line.
"""


def _hash(*parts: object) -> int:
    return int(
        hashlib.sha256("\0".join(str(part) for part in parts).encode("utf-8")).hexdigest()[:8],
        16,
    )


_LENSES = ("24mm wide establishing", "35mm documentary normal", "50mm portrait", "85mm compressed detail", "100mm macro")
def _audience_for(brief: str, kind: str, archetype: str) -> str:
    explicit = re.search(
        r"\b(?:for|aimed at|audience(?: is|:))\s+([^.!?;\n]{3,90})",
        brief,
        re.I,
    )
    if explicit:
        return re.sub(r"\s+", " ", explicit.group(1)).strip(" ,")[:90]
    if kind == "market_update":
        return "traders who need the verified event, its market mechanism, and the risk context"
    if kind == "commercial":
        return "the specific buyer or operator deciding whether this product solves their stated problem"
    if kind == "story":
        return "viewers interested in the person, place, or decision at the center of this story"
    if kind == "travel":
        return "people deciding whether this place or experience is right for them"
    if kind == "technology" or re.search(r"\bai\b|artificial intelligence", brief, re.I):
        return "curious people who want to understand what the technology actually changes"
    if kind == "explainer" or "explainer" in archetype.casefold():
        return "a curious beginner who needs the mechanism explained without assumed jargon"
    return "people affected by the specific question or change named in the brief"


def _topic_from_brief(brief: str) -> str:
    topic = re.sub(
        r"^\s*(?:please\s+)?(?:create|make|produce|generate|write|explain)\b.*?\b(?:about|on|explaining|regarding)\b\s+",
        "",
        brief,
        flags=re.I | re.S,
    )
    topic = re.sub(r"\s+", " ", topic).strip(" .,!?:;")
    first_sentence = re.split(r"(?<=[.!?])\s+", topic, maxsplit=1)[0]
    topic = first_sentence.strip(" .,!?:;") or topic
    return topic[:120] or "the requested subject"


def _viewer_question(topic: str, audience: str) -> str:
    value = topic.strip()
    if re.match(r"^how\b", value, re.I):
        match = re.match(r"^how\s+(.+?)\s+works?$", value, re.I)
        if match:
            subject = match.group(1).strip()
            auxiliary = "do" if subject.casefold().endswith("s") else "does"
            return f"How {auxiliary} {subject} work?"
        return value.rstrip("?.! ") + "?"
    if re.match(r"^(?:why|what|when|where|who)\b", value, re.I):
        return value.rstrip("?.! ") + "?"
    return f"What should {audience.split(' who ')[0]} understand about {value}?"


def _proof_object(topic: str, role: str, evidence_available: bool) -> str:
    if role == "data":
        return (
            "one cited value from supplied or researched evidence"
            if evidence_available else
            "a clearly labelled conceptual example with no invented figure or live price"
        )
    if role in {"mechanism", "cause", "demonstration", "deeper_layer"}:
        return f"a real action or minimal labelled diagram that demonstrates {topic}"
    if role in {"risk", "objection"}:
        if not evidence_available:
            return "the limit of information supplied; introduce no unsourced market or performance claim"
        return "the source-backed limitation, uncertainty, or objection; show its boundary clearly"
    if role in {"consequence", "implication"}:
        return f"a visual cause-and-effect example for {topic}, labelled illustrative if it is hypothetical"
    if role in {"takeaway", "resolution", "reassurance", "loop"}:
        return f"the opening question about {topic}, now resolved without adding a new claim"
    if role in {"context", "observation", "human_moment", "detail"}:
        return f"a real place, person, interface, or object that makes {topic} concrete"
    if role in {"pain", "fragmented_proof", "progressive_reveal", "feature_proof", "cta"}:
        return f"the verified product workflow or requested action related to {topic}"
    return f"the specific question or consequence about {topic} named in the brief"


def _visual_strategy(brief: str, kind: str, genre: str) -> tuple[str, str, str]:
    text = brief.casefold()
    requested = re.search(r"\b(3d|three[- ]d|cgi|2d|two[- ]d|animation|animated)\b", text)
    if requested and requested.group(1) in {"3d", "three-d", "cgi"}:
        return "3d", "the brief explicitly asks for a spatial or CGI treatment", "object-specific materials with restrained branded accents"
    if requested and requested.group(1) in {"2d", "two-d", "animation", "animated"}:
        return "2d", "the brief explicitly requests illustration or animation", "illustration-led colours tied to the subject, not a preset dark canvas"
    if genre == "documentary" or kind in {"story", "travel"}:
        return "live", "real people, places and observed actions carry this story better than synthetic graphics", "natural location colour with a consistent brand accent"
    if genre == "market" or kind == "market_update":
        return "hybrid", "use real market context plus graphics only for verified values and relationships", "market evidence and venue colour with restrained brand accents"
    if genre == "product" or kind == "commercial":
        return "hybrid", "show the real product or interface; use motion graphics to clarify its actual workflow", "product-led palette with supplied brand colours as accents"
    if genre == "explainer" or kind in {"explainer", "technology"}:
        return "hybrid", "pair a concrete subject or demonstration with simple diagrams only where the mechanism is abstract", "subject-led colour with semantic highlights; no universal glass or dark treatment"
    return "live", "begin with filmable evidence; introduce designed graphics only to clarify an idea", "derive the palette from the subject and available footage"


_BEAT_INTENTS = {
    "hook": "show a concrete consequence, anomaly, or contradiction from the brief",
    "contradiction": "make the mistaken assumption and the visible counterexample legible",
    "pain": "show the real friction the intended user experiences",
    "data": "show one verified value or source object, never an invented chart",
    "cause": "show the physical or conceptual mechanism causing the change",
    "mechanism": "animate the smallest diagram that makes the process understandable",
    "demonstration": "show the action or evidence that proves the explanation",
    "fragmented_proof": "show the actual disconnected states before the product is introduced",
    "progressive_reveal": "reveal only the connected workflow supported by the product evidence",
    "feature_proof": "show a named, verified feature doing its job in context",
    "human_moment": "observe a specific person, decision, or gesture central to the story",
    "observation": "show a concrete detail the viewer could not infer from narration alone",
    "detail": "move closer to the meaningful physical evidence",
    "consequence": "make the practical consequence visible without exaggerating it",
    "context": "orient the viewer in the real environment or evidence source",
    "risk": "show the limitation, uncertainty, or risk that changes the interpretation",
    "implication": "connect the mechanism to one practical consequence for the audience",
    "takeaway": "resolve the opening question with one actionable, accurate idea",
    "resolution": "return to the opening subject with the question answered",
    "cta": "offer only the next action explicitly requested in the brief",
    "loop": "end on a visual or verbal question that truthfully reconnects to the opening",
}

_MOTION_INTENTS = {
    "hook": "reveal the anomaly on the spoken hook, then settle so it can be read",
    "contradiction": "split or reframe only the visible premise and counterexample",
    "pain": "track the real friction point that the user encounters",
    "data": "trace from the source label to one verified data point; never animate invented values",
    "cause": "move from cause to effect as the narration names the relationship",
    "mechanism": "build each diagram step in narration order and leave a hold for comprehension",
    "demonstration": "animate the real action or evidence, not a decorative camera loop",
    "progressive_reveal": "reveal only the verified workflow element currently being named",
    "feature_proof": "focus on the control or product behavior that proves this feature",
    "human_moment": "follow the person or gesture with motivated camera movement",
    "observation": "guide attention to one observed detail, then hold",
    "risk": "reduce motion and let the caveat land clearly",
    "implication": "connect the mechanism to its consequence with one motivated visual change",
    "takeaway": "settle into a readable end composition for the final phrase",
    "resolution": "return to the opening subject with a changed or resolved state",
    "loop": "match the opening framing only if the meaning remains accurate",
}

_CUT_REASONS = {
    "hook": "cut when the opening image raises the question the next beat answers",
    "data": "cut after the source and value are legible and the narration moves to cause",
    "cause": "cut when the mechanism has been shown and the consequence begins",
    "mechanism": "cut when one process step is understood and the next step adds information",
    "demonstration": "cut when the proof is visible, not at an arbitrary timer",
    "risk": "cut after the caveat lands and before it is repeated",
    "takeaway": "hold the final line; cut only after its meaning resolves",
    "resolution": "cut on the visual return that resolves the opening question",
}


def _local_direction(
    brief: str,
    identity: CreativeIdentity | None,
    viral_plan: Any,
    scene_count: int,
    blueprint: dict[str, Any],
    *,
    topic_kind: str,
    format_hint: str,
    input_mode: str,
    research_context: str,
    brand: str,
    brand_color: str,
) -> dict[str, Any]:
    seed = _hash(brief, getattr(identity, "story_shape", ""), getattr(viral_plan, "archetype", ""))
    kind = str(topic_kind or getattr(identity, "topic_kind", "general") or "general")
    genre = str(blueprint.get("genre", "general"))
    archetype = str(getattr(viral_plan, "archetype", "") or "")
    audience = _audience_for(brief, kind, archetype)
    topic = _topic_from_brief(brief)
    medium, medium_reason, palette = _visual_strategy(brief, kind, genre)
    if brand and brand_color:
        palette = f"Use {brand_color} as a restrained {brand} accent; derive backgrounds from each real subject and source."
    beats = blueprint.get("beats", [])
    scenes: list[dict[str, Any]] = []
    for index in range(scene_count):
        beat = beats[index] if index < len(beats) and isinstance(beats[index], dict) else {}
        role = str(beat.get("storyRole", "discovery"))
        intent = _BEAT_INTENTS.get(
            role,
            f"show a new, concrete piece of evidence for this {role.replace('_', ' ')} beat",
        )
        lens = _LENSES[(seed + (index * 3)) % len(_LENSES)]
        scenes.append({
            "index": index,
            "storyRole": role,
            "shot": f"{intent}; choose a new subject, scale, or point of view",
            "visualAction": intent,
            "proofObject": _proof_object(topic, role, bool(research_context.strip())),
            "motionPurpose": _MOTION_INTENTS.get(
                role, "move only when it reveals the action or directs attention",
            ),
            "cutReason": _CUT_REASONS.get(
                role, "cut when the next beat adds new information",
            ),
            "soundEvent": (
                str(beat.get("soundCue", "reserve accents for meaningful reveals"))
                if beat.get("sfxRequired") else
                "hold natural tone and music; no sound hit on this cut"
            ),
            "lens": lens,
            "lighting": "motivate light from the real location, display, or subject; preserve its natural tonal range",
            "mood": str(getattr(identity, "editing_style", "subject-led editorial")),
            "effects": [],
            "onScreenText": "",
        })
    return {
        "directorAnalysis": {
            "topic": topic,
            "topicKind": kind,
            "audience": audience,
            "viewerQuestion": _viewer_question(topic, audience),
            "storyPromise": str(blueprint.get("storyGrammar", "specific hook → discovery → payoff")),
            "evidencePlan": (
                "ground claims in the supplied/researched context; label conceptual diagrams; never fabricate values"
                if research_context.strip() or input_mode == "script"
                else "no research evidence was supplied; keep claims general, request or retrieve sources for current facts, and label diagrams conceptual"
            ),
            "mediumDecision": medium_reason,
            "inputMode": input_mode,
            "format": format_hint,
            "brand": brand or "none supplied",
            "platform": f"Instagram Reels: {'9:16' if format_hint == 'vertical' else '16:9'} safe zones, sound-off clarity, readable cover, immediate hook",
        },
        "concept": {
            "oneLine": f"A {genre} treatment of {topic}.",
            "audience": audience,
            "psychology": {
                "scrollTrigger": str(getattr(viral_plan, "hook_instruction", "open on the most specific unresolved question"))[:180],
                "desiredEmotion": "the emotion earned by the topic and its real stakes",
                "retentionPromise": "each beat answers, complicates, or advances the viewer's question with a new visible proof",
            },
        },
        "script": {
            "voiceoverStrategy": "write for spoken breath groups; explain one causal idea at a time and name the evidence",
            "lineStyle": "concrete, audience-aware language; vary sentence length and reserve pauses for proof",
            "hookRule": getattr(viral_plan, "hook_instruction", "open on a specific moment")[:300],
            "wordCountTarget": 0,
        },
        "visualSystem": {
            "style": getattr(identity, "editing_style", "subject_led_editorial"),
            "medium": medium,
            "mediumReason": medium_reason,
            "palette": palette,
            "typography": "use the supplied brand type system when present; otherwise select for the topic and viewing distance",
            "mood": str(getattr(identity, "editing_direction", "subject-led and topic-appropriate")),
            "brandAnchor": "keep supplied logo, accent, and cover typography consistent; do not force them over evidence",
            "variationRule": "preserve one recognizable account signature while changing this episode's hook, proof objects, scene grammar, and light/dark balance",
        },
        "camera": {
            "lens": "choose focal length for subject distance and proof readability",
            "movementGrammar": "use " + (", ".join(getattr(identity, "motifs", ())) or "motivated pans, pushes, and locked frames") + " only when it reveals meaning",
            "framing": "9:16 safe zones, subject in the middle band, captions in the lower band",
            "depthOfField": "follow the subject and source; keep explanatory evidence legible",
        },
        "lighting": {
            "setup": "choose a motivated setup from the actual scene or source media",
            "key": "protect the subject and legibility; do not impose one universal contrast grade",
            "fill": "retain detail in shadows and highlights",
            "colorTemperature": "follow location, subject, and supplied brand palette",
        },
        "effects": [],
        "editing": {
            "cutRhythm": str(blueprint.get("editPrinciples", ["change the visual when information changes"])[1]),
            "keyframePolicy": "keyframe the action, reveal, or emphasis; preserve readable holds and avoid motion without a narrative purpose",
            "transitions": str(blueprint.get("learnedReferenceDna", {}).get("transitionGrammar", "motivated cuts; reserve designed transitions for story turns")),
            "patternInterrupts": "place only where attention or meaning changes; do not force a reset on a fixed timer",
        },
        "audio": {
            "music": f"choose a {genre}-appropriate bed around speech rhythm; duck under words and let meaningful pauses breathe",
            "sfx": "sync accents only to authored visual or story events; no hit on every cut",
            "voice": "natural human delivery with emphasis on the actual proof and a clean, uncut final thought",
        },
        "scenes": scenes[:scene_count],
        "marketing": {
            "caption": "state this episode's concrete promise, then add context the reel cannot fit; avoid unsupported claims",
            "hashtags": [],
            "cta": "",
            "coverIdea": "a unique, honest episode hook in the account's stable cover type and accent system; test at grid-thumbnail size",
            "distributionPsychology": "make the first frame and claim understandable without sound; earn the next beat with proof rather than hype",
            "feedContinuity": "repeat only the account's supplied brand anchors and cover rules",
            "episodeVariation": "change the visual premise, cover composition, hook, and shot family for every episode",
        },
    }


def _gemini_direction(
    brief: str,
    identity: CreativeIdentity | None,
    viral_plan: Any,
    scene_count: int,
    director_analysis: dict[str, Any],
    blueprint: dict[str, Any],
    research_context: str,
) -> dict[str, Any] | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("GEMINI_MASTER_MODEL", os.environ.get("GEMINI_MODEL", "gemini-3.8-flash"))
    payload = {
        "brief": brief[:3000],
        "topicKind": director_analysis.get("topicKind", "general"),
        "sceneCount": scene_count,
        "storyShape": getattr(identity, "story_shape", ""),
        "editingStyle": getattr(identity, "editing_style", ""),
        "motionSignature": getattr(identity, "motion_signature", ""),
        "hookType": getattr(viral_plan, "hook_type", ""),
        "archetype": getattr(viral_plan, "archetype", ""),
        "directorAnalysis": director_analysis,
        "editorialBlueprint": blueprint,
        "researchContext": research_context[:3500],
        "durationSec": (
            getattr(viral_plan, "duration_sec", 0)
            or getattr(viral_plan, "scene_count", 0) * 4
        ),
    }
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            json={
                "systemInstruction": {"parts": [{"text": MASTER_SYSTEM_PROMPT}]},
                "contents": [{"role": "user", "parts": [{"text": json.dumps(payload)}]}],
                "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 4096},
            },
            timeout=60,
        )
        if response.status_code != 200:
            return None
        raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end < 0:
            return None
        data = json.loads(raw[start:end + 1])
        required = ("concept", "script", "visualSystem", "camera", "lighting", "editing", "audio", "scenes", "marketing")
        if (
            not all(key in data for key in required)
            or not isinstance(data["scenes"], list)
            or len(data["scenes"]) != scene_count
        ):
            return None
        data["source"] = f"gemini:{model}"
        return data
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None


def build_master_direction(
    brief: str,
    identity: CreativeIdentity | None,
    viral_plan: Any,
    scene_count: int = 6,
    *,
    allow_gemini: bool = True,
    topic_kind: str = "",
    format_hint: str = "vertical",
    input_mode: str = "brief",
    research_context: str = "",
    brand: str = "",
    brand_color: str = "",
) -> dict[str, Any]:
    blueprint = build_editorial_blueprint(brief, identity, viral_plan, scene_count)
    local = _local_direction(
        brief, identity, viral_plan, scene_count, blueprint,
        format_hint=format_hint,
        topic_kind=topic_kind,
        input_mode=input_mode,
        research_context=research_context,
        brand=brand,
        brand_color=brand_color,
    )
    direction = None
    if allow_gemini:
        direction = _gemini_direction(
            brief, identity, viral_plan, scene_count,
            local["directorAnalysis"], blueprint, research_context,
        )
    if direction is None:
        direction = local
        direction["source"] = "local-master-director"
    else:
        direction.setdefault("directorAnalysis", local["directorAnalysis"])
        # Fill incomplete model notes from the topic-led plan. The model may
        # refine a scene, but cannot silently omit a beat from the previs.
        direction["scenes"] = [
            {**fallback, **(note if isinstance(note, dict) else {})}
            for fallback, note in zip(local["scenes"], direction["scenes"])
        ]
    direction["sceneCount"] = scene_count
    direction["durationSec"] = (
        getattr(viral_plan, "duration_sec", 0)
        or direction.get("durationSec")
        or getattr(viral_plan, "scene_count", 0) * 4
    )
    # The blueprint is retained as a machine-readable edit contract for the
    # storyboard, choreography and downstream QC.
    direction["editorialBlueprint"] = blueprint
    return direction


def direction_instruction(direction: dict[str, Any]) -> str:
    """Compact text form for the storyboard system prompt."""
    def part(key: str) -> str:
        value = direction.get(key)
        return json.dumps(value, ensure_ascii=False)[:900] if value is not None else ""

    feedback = os.environ.get("CINEMA_REPAIR_FEEDBACK", "").strip()[:2200]
    return "\n\n".join([
        "FRAME CRAFT CONTRACT: every scene needs one focal subject, readable title safe area, motivated key light, shaped shadow with detail, a measured motion-track crop inside the frame, a grade with consistent accent colour, VFX only on visible actions, and audio accents on the action. Change the frame meaningfully every 0.6-1.4 seconds. Preserve any supplied script word-for-word in order.",
        "PREVIOUS RENDER FINDINGS (diagnostic data, repair these defects while preserving the brief): " + feedback,
        "MASTER DIRECTOR BRIEF (authoritative; do not contradict it):",
        "TOPIC AND AUDIENCE ANALYSIS: " + part("directorAnalysis"),
        "RUNTIME CONTRACT: " + str(direction.get("durationSec", "unspecified"))
        + " seconds total; pace every scene to this exact runtime, protect the hook, "
        "and leave room for the final thought to resolve.",
        "CONCEPT: " + part("concept"),
        "SCRIPT DISCIPLINE: " + part("script"),
        "VISUAL SYSTEM: " + part("visualSystem"),
        "CAMERA AND LENS: " + part("camera"),
        "LIGHTING AND MOOD: " + part("lighting"),
        "EFFECTS: " + part("effects"),
        "EDITING AND KEYFRAMES: " + part("editing"),
        "AUDIO: " + part("audio"),
        "SCENE-BY-SCENE PREVIS: " + json.dumps(direction.get("scenes", []), ensure_ascii=False)[:3200],
        "INSTAGRAM COVER AND FEED SYSTEM: " + part("marketing"),
        editorial_blueprint_instruction(direction.get("editorialBlueprint", {})),
    ])


def apply_master_direction(storyboard: dict[str, Any], direction: dict[str, Any]) -> dict[str, Any]:
    """Merge bounded per-scene art direction into a validated storyboard."""
    scenes = storyboard.get("scenes", [])
    scene_notes = direction.get("scenes", [])
    if not isinstance(scene_notes, list):
        return storyboard
    for note in scene_notes:
        if not isinstance(note, dict):
            continue
        try:
            index = int(note.get("index", -1))
        except (TypeError, ValueError):
            continue
        if not 0 <= index < len(scenes) or not isinstance(scenes[index], dict):
            continue
        scene = scenes[index]
        for field in (
            "lens", "lighting", "mood", "shot", "storyRole", "visualAction",
            "proofObject", "motionPurpose", "cutReason", "soundEvent",
        ):
            value = note.get(field)
            if isinstance(value, str) and 1 <= len(value.strip()) <= 120:
                scene[field] = re.sub(r"\s+", " ", value).strip()
        effects = note.get("effects")
        if isinstance(effects, list):
            cleaned = [str(item).strip()[:60] for item in effects if isinstance(item, str) and item.strip()]
            if cleaned:
                scene["effects"] = cleaned[:4]
        beat_notes = (direction.get("editorialBlueprint") or {}).get("beats", [])
        if isinstance(beat_notes, list):
            beat = next((item for item in beat_notes if isinstance(item, dict) and item.get("sceneIndex") == index), None)
            if beat:
                scene["editorialBeat"] = beat
                scene["sfxRequired"] = bool(beat.get("sfxRequired", False))
                sound_to_sfx = {
                    "low_impact": "boom", "low_hit": "boom",
                    "impact": "boom", "resolved_hit": "boom",
                    "riser": "whoosh", "transition_whoosh": "whoosh",
                    "subtle_transition": "whoosh", "air_whoosh": "whoosh",
                    "ui_tick": "pulse", "tick": "pulse",
                    "soft_hit": "pulse", "logo_chime": "pulse",
                    "tight_pulse": "pulse", "short_pulse": "pulse",
                    "type_tick": "pulse", "diagram_click": "pulse",
                }
                scene["sfxCue"] = sound_to_sfx.get(str(beat.get("soundCue", "")), "none")
        text = note.get("onScreenText")
        if isinstance(text, str) and 1 <= len(text.strip()) <= 60:
            # On-screen text is direction, not narration; keep it bounded.
            scene["artDirection"] = re.sub(r"\s+", " ", text).strip()
    storyboard["masterDirection"] = direction
    return storyboard


__all__ = [
    "MASTER_SYSTEM_PROMPT", "build_master_direction",
    "direction_instruction", "apply_master_direction",
]
