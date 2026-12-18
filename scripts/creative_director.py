from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


_ROMAN_HINDI = {
    "aaj", "abhi", "aur", "banao", "batao", "chahiye", "dikhao",
    "hai", "hain", "ka", "kaise", "kar", "karo", "ke", "ki",
    "liye", "mein", "mera", "meri", "pura", "theek", "ye", "yeh",
    "iska", "iske", "uska", "hisab", "samjhao", "nahi", "mat",
    "kuch", "zyada", "achha", "accha", "bhi", "se", "ko",
}
_MARKET_TERMS = re.compile(
    r"\b(?:market|markets|forex|fx|xauusd|gold|silver|dxy|nasdaq|"
    r"nifty|sensex|crypto|bitcoin|btc|eurusd|gbpusd|usdjpy|"
    r"cpi|nfp|fomc|fed|central bank|bond yields?|treasur(?:y|ies))\b",
    re.I,
)
_MARKER = re.compile(
    # A pushed production request is stored on one line, so accept any leading
    # whitespace before the marker, not only the start of a line.
    r"(?is)(?:^|\n|\s)(?:full\s+)?(?:script|voiceover|narration)\s*:\s*"
)
_COMMAND_LANGUAGE = re.compile(
    r"\b(?:make|create|generate|produce|build|turn|convert|edit|rewrite|"
    r"analyse|analyze|research|explain|summarise|summarize|shorten|"
    r"add|remove|use|keep|don't|do not)\b",
    re.I,
)


@dataclass(frozen=True)
class CreativeIntent:
    topic_kind: str
    language: str
    input_mode: str
    script_text: str
    research_required: bool
    production_style: str


def detect_language(text: str, explicit: str = "") -> str:
    lower = text.casefold()
    if re.search(r"[\u0900-\u097f]", text):
        return "Hindi"
    if re.search(r"\bhinglish\b", lower):
        return "Hinglish"
    if re.search(r"\bhindi\b", lower):
        return "Hindi"
    words = set(re.findall(r"[a-z]+", lower))
    roman_hits = len(words & _ROMAN_HINDI)
    return "Hinglish" if roman_hits >= 2 else (explicit or "English")


def _script_marker_matches(text: str) -> list[re.Match[str]]:
    """Find real script markers, not the phrase 'final script:' in a brief.

    A flattened push request can say "The narration below is final. SCRIPT: ...".
    The lowercase words "final script:" belong to the instruction, while the
    uppercase marker starts the actual voiceover. Prefer an uppercase or
    line-start marker and take the last one, so an instruction cannot become
    narration or the topic title.
    """
    explicit = list(re.finditer(
        r"(?:^|[\s/])(?:FULL\s+)?(?:SCRIPT|VOICEOVER|NARRATION)\s*:\s*",
        text,
    ))
    if explicit:
        return explicit
    line_markers = list(re.finditer(
        r"(?im)(?:^\s*|(?<=\n)\s*)(?:full\s+)?(?:script|voiceover|narration)\s*:\s*",
        text,
    ))
    if line_markers:
        return line_markers
    return []


def detect_supplied_script(text: str) -> tuple[str, str]:
    """Only classify clearly supplied narration as a script; long briefs stay briefs."""
    matches = _script_marker_matches(text)
    match = matches[-1] if matches else None
    if match:
        source = text[match.end():].strip()
        end_marker = re.search(
            r"(?is)(?:^|\n|\s)(?:end\s+script|/endscript)(?=\s|$)", source
        )
        if end_marker:
            source = source[:end_marker.start()].strip()
        if source:
            return "script", source

    words = re.findall(r"\S+", text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if (
        len(words) >= 110
        and len(lines) >= 5
        and not _COMMAND_LANGUAGE.search(text[: min(len(text), 700)])
        and len(re.findall(r"[.!?।]", text)) >= 5
    ):
        return "script", text.strip()
    return "brief", ""


def classify_topic(text: str) -> str:
    lower = text.casefold()
    # An explicit story brief keeps its narrative intent even when its subject
    # mentions a product, customer or technical process.
    if re.search(r"\b(?:create|write|make|tell)\s+(?:an?\s+)?(?:original\s+)?story\b|\b(?:kahani|kahaani)\b|कहानी", lower):
        return "story"
    if _MARKET_TERMS.search(lower) and re.search(
        r"\b(?:today|aaj|latest|update|outlook|"
        r"news|calendar|what happened|what is moving|daily)\b",
        lower,
    ):
        return "market_update"
    if re.search(r"\b(?:product|launch|brand|campaign|ad|advertisement|sell|"
                 r"feature|benefit|customer)\b", lower):
        return "commercial"
    if re.search(r"\b(?:tutorial|explainer|how to|guide|step by step|learn|explain|"
                 r"education|course|beginner)\b", lower):
        return "explainer"
    if re.search(r"\b(?:travel|trip|destination|city|country|hotel|food|"
                 r"restaurant|journey)\b", lower):
        return "travel"
    if re.search(r"\b(?:story\b(?!\s+direction)|biography|history|person|founder|interview|"
                 r"documentary|true story)\b", lower):
        return "story"
    if re.search(r"\b(?:technology|software|ai|artificial intelligence|"
                 r"science|robot|coding|programming)\b", lower):
        return "technology"
    return "general"


def infer_creative_intent(text: str, explicit_language: str = "") -> CreativeIntent:
    input_mode, script_text = detect_supplied_script(text)
    topic_kind = classify_topic(script_text if input_mode == "script" else text)
    matches = _script_marker_matches(text)
    script_marker = matches[-1] if matches else None
    instructions = text[:script_marker.start()] if script_marker else text if input_mode == "brief" else ""
    # A workflow label such as "Story direction" inside a supplied script must
    # not turn a software promo into a narrative story. The brief around the
    # script names the actual production class when it is explicit.
    if input_mode == "script" and instructions:
        lower_instructions = instructions.casefold()
        if re.search(
            r"\b(?:software|saas|app|platform|product)\b.{0,80}\b(?:promo|ad|advert|commercial|campaign|launch|showcase)\b"
            r"|\b(?:promo|ad|advert|commercial|campaign|launch|showcase)\b.{0,80}\b(?:software|saas|app|platform|product)\b",
            instructions, re.I | re.S,
        ):
            topic_kind = "commercial"
        elif re.search(r"(?:^|\s)/story\b|\b(?:create|write|make|tell)\s+(?:an?\s+)?(?:original\s+)?story\b|\b(?:kahani|kahaani)\b|कहानी", instructions, re.I):
            topic_kind = "story"
        elif re.search(r"\b(?:explainer|educational|tutorial|how[- ]to|guide|step[- ]by[- ]step)\b", lower_instructions):
            topic_kind = "explainer"
        elif re.search(r"\b(?:travel|trip|destination|city guide|journey)\b", lower_instructions):
            topic_kind = "travel"
        elif re.search(r"\b(?:technology|technical|science|engineering|innovation)\b", lower_instructions):
            topic_kind = "technology"
        elif re.search(r"\b(?:documentary|biography|history|true story|profile)\b", lower_instructions):
            topic_kind = "story"
    language = detect_language(script_text if input_mode == "script" else text, explicit_language)
    research_required = topic_kind == "market_update" or bool(
        re.search(r"\b(?:today|aaj|latest|current|breaking|this week|right now)\b", text, re.I)
    )
    style = {
        "market_update": "newsroom_editorial",
        "commercial": "cinematic_commercial",
        "explainer": "visual_explainer",
        "travel": "documentary_travel",
        "story": "character_led_story",
        "technology": "technical_documentary",
        "general": "subject_led_editorial",
    }[topic_kind]
    return CreativeIntent(
        topic_kind=topic_kind,
        language=language,
        input_mode=input_mode,
        script_text=script_text,
        research_required=research_required,
        production_style=style,
    )


def derive_public_title(prompt: str, script_text: str = "") -> str:
    """Return a clean public title from the brief, never from a script marker."""
    text = re.sub(r"\s+", " ", str(prompt or "")).strip()
    matches = _script_marker_matches(text)
    if matches:
        text = text[:matches[-1].start()].strip()
    quoted = re.search(r"[\"“]([^\"”]{3,60})[\"”]", text)
    if quoted:
        title = quoted.group(1).strip(" .,:;-")
        if title:
            return title[:80]
    focused = re.search(
        r"\b(?:about|on|for)\s+(?:a|an|the\s+)?([A-Za-z0-9][A-Za-z0-9&'’\-]*(?:\s+[A-Za-z0-9][A-Za-z0-9&'’\-]*){0,6})",
        text,
        re.I,
    )
    noise = {
        "a", "an", "the", "reel", "short", "shorts", "vertical",
        "horizontal", "second", "seconds", "minute", "minutes", "create",
        "make", "build", "produce", "generate", "premium", "cinematic",
        "hinglish", "hindi", "english", "product", "promo", "ad", "advert",
        "commercial", "campaign", "software", "saas", "app", "platform",
    }
    if focused:
        words = [word for word in focused.group(1).split() if word.casefold() not in noise]
        if words:
            return " ".join(words[:6]).strip(" .,:;-")[:80]
    cleaned = re.sub(
        r"\b(?:create|make|build|produce|generate|write|use|keep|show|add|avoid|do not|don't)\b.*?\b(?:about|on|for)\b",
        "",
        text,
        flags=re.I,
    )
    words = [
        word for word in re.findall(r"[A-Za-z0-9][A-Za-z0-9&'’\-]*", cleaned)
        if word.casefold() not in noise
    ]
    if words:
        return " ".join(words[:5]).strip(" .,:;-")[:80]
    script_words = [
        word for word in re.findall(r"[A-Za-z0-9][A-Za-z0-9&'’\-]*", script_text)
        if word.casefold() not in noise
    ]
    return " ".join(script_words[:4]).strip() or "Studio Film"


def load_skill(name: str) -> str:
    root = Path(__file__).resolve().parents[1] / "prompts" / "skills"
    path = root / f"{name}.md"
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""



EDITING_STYLE_PROFILES = (
    ("cinematic_documentary", "naturalistic photography, patient camera moves, restrained titles, filmic contrast and deliberate breathing room"),
    ("kinetic_editorial", "bold kinetic type, rhythmic cuts, asymmetric layouts, punchy transitions and high-contrast accent typography"),
    ("premium_minimal", "quiet luxury, elegant serif display moments, generous negative space, subtle motion and restrained sound design"),
    ("newsroom_data", "precise data-led graphics, compact labels, clean chart animation, crisp cuts and a confident newsroom pace"),
    ("photo_essay", "editorial still photography, slow parallax, tactile grain, thoughtful crops and understated lower-thirds"),
    ("high_energy_social", "fast but legible pacing, varied shot scales, punch-in details, rhythmic typography and purposeful impact accents"),
    ("product_ecosystem_reveal", "cinematic software-commercial storytelling: interface macro details, purposeful cursor interactions, layered product panels, feature constellation reveals, objection-handling beats and a decisive demo end-frame; use only for genuine product stories"),
)


STORY_SHAPES = (
    (
        "myth_bust",
        "Open by naming the belief most viewers already hold, then dismantle it with one concrete piece of evidence per beat. The final line restates what is actually true.",
    ),
    (
        "case_file",
        "Treat the film as a compact case file: context, three exhibits of evidence, the complication, and the finding. Each beat should reveal one new document, place or number.",
    ),
    (
        "five_moves",
        "Build the film as five distinct moves or decisions a practitioner makes, each with its own physical location and consequence. No beat may repeat the previous beat's framing.",
    ),
    (
        "before_after",
        "Show the before state, the mechanism of change, and the after state. Make the contrast physical: the same object or place transformed, not two abstract claims.",
    ),
    (
        "inside_story",
        "Take the viewer inside one real place or process: the entrance, the work, the instrumentation, the moment of risk, the exit. Use spatial continuity rather than a listicle.",
    ),
    (
        "countdown",
        "Count down the most consequential items in order of increasing surprise. Each item is a different concrete subject; the last item reverses the opening assumption.",
    ),
    (
        "contrarian_brief",
        "Argue one defensible contrarian point. Concede what is true, then show the overlooked mechanism with evidence. Avoid both hype and false balance.",
    ),
    (
        "field_notes",
        "Present the film as field notes from an observer: what was seen, what was measured, what remains uncertain. Ground every claim in a visible object or location.",
    ),
    (
        "product_ecosystem_reveal",
        "For a real software or platform commercial: open on the operator pain, expose fragmented workflows as visual evidence, reveal one connected control surface, move through only verified product modules as a coherent feature constellation, resolve the strongest objection, and end with one clear next action. Make every feature appear because the narration needs it; do not turn the film into a random feature slideshow.",
    ),
    # FINANCE-OPTIMIZED SHAPES
    (
        "trend_spotlight",
        "Identify an emerging market trend or sentiment shift, present the evidence (charts, trader reactions, data), and conclude with a practical position or next step. Use real data points and avoid hype.",
    ),
    (
        "myth_busting_finance",
        "Debunk a common financial misconception (e.g., 'more risk always means more return', 'timing the market is possible', 'crypto is the only hedge'). Lead with the myth, dismantle with evidence, restate the financial truth.",
    ),
    (
        "data_driven_narrative",
        "Build the story around actual data, statistics, or verified numbers. Each beat reveals one data point or metric, shows its implication, and connects it to the overall financial picture. Use real sourced values only.",
    ),
    (
        "client_journey",
        "Map a prospect's path from financial problem awareness to solution consideration. Beat 1: problem recognition. Beat 2: exploring options. Beat 3: key decision point. Beat 4: hesitation/objection. Beat 5: resolution or next step. Ground each beat in real behavior or observable action.",
    ),
    (
        "risk_reward_story",
        "Illustrate a specific risk/reward scenario: position setup, risk parameters, market conditions, trigger event, outcome. Each beat explores one layer (position sizing, stop loss, take profit, correlation, opportunity cost). Conclude with a verified takeaway.",
    ),
)


MOTION_SIGNATURES = (
    ("editorial_grid", ("grid_perspective", "corner_hud", "light_sweep")),
    ("orbital_lab", ("orbital_rings", "pulse_rings", "particle_field")),
    ("night_signal", ("scanline", "ticker_tape", "light_sweep")),
    ("quiet_luxury", ("light_sweep", "corner_hud", "film_gate")),
    ("kinetic_pulse", ("pulse_rings", "particle_field", "corner_hud")),
    ("archive_terminal", ("scanline", "grid_perspective", "ticker_tape")),
    ("atmospheric_room", ("particle_field", "light_sweep", "film_gate")),
    ("measurement_lab", ("grid_perspective", "pulse_rings", "ticker_tape")),
    # EXPANDED MOTION SIGNATURES
    ("financial_ticker", ("ticker_tape", "light_sweep", "grid_perspective")),
    ("trading_desk", ("drift_diagonal", "handheld", "zoom_in")),
    ("chart_animation", ("pulse_rings", "particle_field", "orbital_rings")),
    ("order_flow", ("grid_perspective", "corner_hud", "scanline")),
    ("market_pulse", ("ticker_tape", "orbital_rings", "particle_field")),
    ("execution_flow", ("drift_diagonal", "zoom_in", "tilt_up")),
    ("sentiment_visualization", ("light_sweep", "particle_field", "corner_hud")),
    ("macro_trends", ("grid_perspective", "orbital_rings", "light_sweep")),
)


SHOT_FAMILIES = (
    ("establishing_architecture", "wide establishing architectural exterior"),
    ("macro_detail", "extreme closeup material texture detail"),
    ("hands_at_work", "close detail of hands working"),
    ("overhead_layout", "overhead top down flat lay"),
    ("silhouette_window", "side silhouette against window light"),
    ("screen_reflection", "reflection across glass screen surface"),
    ("aerial_pattern", "aerial top down geometric pattern"),
    ("crowd_motion", "motion blur people passing"),
    ("low_angle_scale", "low angle monumental scale"),
    ("archival_paper", "close archival paper document archive"),
)

# One compact camera token per family. A full cinematic phrase appended to a
# shot query pushes the actual subject out of the media scorer's term window,
# so the enforced family touches the query with a single word and keeps the
# physical subject intact.
_SHOT_ANGLE_TOKENS = {
    "establishing_architecture": "wide",
    "macro_detail": "macro",
    "hands_at_work": "",
    "overhead_layout": "overhead",
    "silhouette_window": "silhouette",
    "screen_reflection": "reflection",
    "aerial_pattern": "aerial",
    "crowd_motion": "",
    "low_angle_scale": "low-angle",
    "archival_paper": "archive",
}


_ANGLE_MARKERS = re.compile(
    r"\b(?:wide|closeup|close-up|macro|overhead|aerial|top[- ]down|"
    r"silhouette|reflection|low[- ]angle|detail|pattern|motion blur|"
    r"establishing|flat lay|archive|archival)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class CreativeIdentity:
    """The film-wide creative choices selected for one production."""

    editing_style: str
    editing_direction: str
    story_shape: str
    story_direction: str
    motion_signature: str
    motifs: tuple[str, ...]


def _digest(seed: str) -> str:
    return hashlib.sha256(str(seed).encode("utf-8")).hexdigest()


def _choose_profile(
    profiles: tuple[tuple[Any, ...], ...],
    digest: str,
    avoid: tuple[str, ...] | list[str] = (),
) -> tuple[Any, ...]:
    """Pick a deterministic profile while stepping past identities used by the
    last few productions. Rotation memory supplies ``avoid``; a cache miss or a
    single-profile catalog still returns a stable choice."""
    start = int(digest[:8], 16) % len(profiles)
    avoided = {str(item).strip().casefold() for item in avoid if str(item).strip()}
    for offset in range(len(profiles)):
        candidate = profiles[(start + offset) % len(profiles)]
        if str(candidate[0]).casefold() not in avoided:
            return candidate
    return profiles[start]


def select_editing_style(
    seed: str,
    avoid: tuple[str, ...] | list[str] = (),
) -> tuple[str, str]:
    """Choose one reproducible, job-specific edit identity without extra model calls."""
    return _choose_profile(EDITING_STYLE_PROFILES, _digest(seed), avoid)  # type: ignore[return-value]


def select_story_shape(
    seed: str,
    avoid: tuple[str, ...] | list[str] = (),
) -> tuple[str, str]:
    """Pick a narrative structure so two briefs on the same topic do not
    produce the same opening, beat order and ending."""
    return _choose_profile(STORY_SHAPES, _digest(f"{seed}:story"), avoid)  # type: ignore[return-value]


def select_motion_signature(
    seed: str,
    avoid: tuple[str, ...] | list[str] = (),
) -> tuple[str, tuple[str, ...]]:
    """Pick the reel's motion-graphics family. The Remotion layer renders only
    these motifs, so successive reels do not share the same overlay package."""
    return _choose_profile(  # type: ignore[return-value]
        MOTION_SIGNATURES, _digest(f"{seed}:motion"), avoid
    )


def resolve_creative_identity(
    seed: str,
    *,
    avoid_editing_styles: tuple[str, ...] | list[str] = (),
    avoid_story_shapes: tuple[str, ...] | list[str] = (),
    avoid_motion_signatures: tuple[str, ...] | list[str] = (),
) -> CreativeIdentity:
    editing_style, editing_direction = select_editing_style(
        seed, avoid_editing_styles
    )
    story_shape, story_direction = select_story_shape(seed, avoid_story_shapes)
    motion_signature, motifs = select_motion_signature(
        seed, avoid_motion_signatures
    )
    return CreativeIdentity(
        editing_style=editing_style,
        editing_direction=editing_direction,
        story_shape=story_shape,
        story_direction=story_direction,
        motion_signature=motion_signature,
        motifs=tuple(motifs),
    )


def apply_shot_variety(
    scenes: list[dict[str, Any]],
    seed: str = "",
) -> list[dict[str, Any]]:
    """Give every scene a different physical shot family.

    Similar finance briefs used to ask for the same generic subjects (trading
    floor, terminal, exchange) and the media search then returned the same
    photographs. Rotating a concrete camera-and-subject family across the reel
    forces genuinely different physical evidence for each beat while keeping
    the scene's original topic words.
    """
    if not scenes:
        return scenes
    digest = _digest(f"{seed}:shot-families")
    offset = int(digest[24:32], 16) % len(SHOT_FAMILIES)
    for index, scene in enumerate(scenes):
        family_name, _angle = SHOT_FAMILIES[(offset + index) % len(SHOT_FAMILIES)]
        scene["shotFamily"] = family_name
        scene["shotAngle"] = _SHOT_ANGLE_TOKENS.get(family_name, "")
        query = re.sub(r"\s+", " ", str(scene.get("visualQuery", "")).strip())
        if not query or _ANGLE_MARKERS.search(query):
            continue
        token = scene["shotAngle"]
        if not token:
            continue
        words = query.split()
        if len(words) >= 8:
            # Do not truncate the subject out of a long, specific query just to
            # bolt on a camera token. The family still ships as metadata.
            continue
        scene["visualQuery"] = " ".join([*words, token])
    return scenes



def build_creative_direction(
    text: str,
    *,
    topic_kind: str,
    input_mode: str,
    production_style: str,
    seed: str,
    research_context: str = "",
    identity: CreativeIdentity | None = None,
    avoid_editing_styles: tuple[str, ...] | list[str] = (),
    avoid_story_shapes: tuple[str, ...] | list[str] = (),
    avoid_motion_signatures: tuple[str, ...] | list[str] = (),
    previous_scene_types: tuple[str, ...] | list[str] = (),
) -> str:
    skill = load_skill(topic_kind) or load_skill("general")
    identity = identity or resolve_creative_identity(
        seed,
        avoid_editing_styles=avoid_editing_styles,
        avoid_story_shapes=avoid_story_shapes,
        avoid_motion_signatures=avoid_motion_signatures,
    )
    editing_style = identity.editing_style
    editing_direction = identity.editing_direction
    story_shape = identity.story_shape
    story_direction = identity.story_direction
    motion_signature = identity.motion_signature
    motifs = identity.motifs
    previous_rhythm = ", ".join(
        str(item).strip() for item in previous_scene_types if str(item).strip()
    )
    previous_rhythm_line = (
        "Previous reel's scene rhythm: "
        + previous_rhythm
        + ". Do not repeat that beat order; build a different rhythm from the selected narrative structure."
        if previous_rhythm
        else ""
    )
    common = f"""
CREATIVE DIRECTOR BRIEF
Production archetype: {production_style}
Topic category: {topic_kind}
Input mode: {input_mode}
Production variation key: {seed}
Editing style identity: {editing_style}
Editing direction: {editing_direction}
Narrative structure: {story_shape}
Structure direction: {story_direction}
Motion-graphics signature: {motion_signature} ({", ".join(motifs)})
{previous_rhythm_line}
Use this as the film-wide visual identity, but vary shot composition and treatment per scene.

NON-NEGOTIABLE CREATIVE RULES
- Understand the actual subject and make every line, scene and visual serve that subject.
- Do not recycle generic hooks such as "In today's fast-paced world", "Let's dive in",
  "The future is here", "Every second counts", or generic institutional-edge conclusions.
- Do not use the user's instruction as voiceover. Convert a brief into an original,
  researched, natural script. A supplied script is immutable source text.
- Each scene must show a different meaningful subject, action, location, shot size,
  visual medium, or information layer. Never repeat a backdrop just to fill duration.
- Prefer real, subject-matched footage and photography where documentary realism is requested.
  Use generated video for meaningful movement, not decorative motion alone.
- Do not use stick figures, white-line people, generic cartoon actors, mascot characters, or
  animated people as a shortcut for explaining finance, business, technology, or education.
  Character animation is allowed only when the user explicitly asks for an animated character story.
- Do not default every scene to black, charcoal, or a dark gradient. Build a scene-specific
  palette from the physical location, subject and available footage; use daylight, natural
  environments, warm practical lighting, real screens, architecture and varied tonal range.
  Reserve near-black frames for deliberate contrast beats, never as the whole reel template.
- A scene with an available real video asset must show that asset as the dominant visual; do
  not cover it with a full-frame opaque gradient, generic 3D figure, or oversized card.
- Do not substitute decorative vector shapes or abstract 3D objects for a filmable subject.
  Use designed graphics only when they communicate a specific relationship or sourced data.
- Use charts only when source data is supplied. Label illustrative diagrams as illustrative.
- Avoid generic floating 3D globes, random candlesticks, meaningless bars and abstract shapes
  unless the story itself genuinely needs them.
- Design for the requested format, pacing and viewer. Use readable on-screen text sparingly.
- Never invent facts, market values, statistics, quotations, people, locations or sources.
- Do not add a brand, logo, watermark, CTA or promotion unless the user named or selected it.

STORY AND SHOT VARIETY
Follow the narrative structure above instead of a default explainer template. Choose a
different concrete shot family for every scene from: wide establishing architecture, macro
material detail, hands at work, overhead flat lay, silhouette against window light, screen
reflection, aerial pattern, moving crowd, low-angle scale, archival paper. Do not let two
scenes share the same family. The visualQuery must name the physical subject, place and
shot scale, not only a concept. Consecutive scenes must not share the same composition or
visual query. Give this production a distinct visual identity from other jobs: vary the
opening grammar, shot rhythm, transition language, type scale, negative space and sound
accents to fit the selected editing style. Do not reuse one fixed template across videos.
""".strip()
    commercial_direction = ""
    if topic_kind == "commercial":
        commercial_direction = """
COMMERCIAL STORY DIRECTOR — PRODUCT / BRAND FILMS
Treat the uploaded Tech2Broker reference study as one optional craft reference, not a template to clone. Use the product_ecosystem_reveal grammar only when the brief is genuinely about a software platform, connected product suite or B2B technology ecosystem. Other commercials must choose a different story grammar that fits their product and audience.

For a software ecosystem film, consider this narrative logic: recognisable operator pain → visible evidence of fragmentation → connected-workflow reveal → purposeful feature constellation → answer the real compatibility objection → clear demo / next step. The reference uses a dark cinematic interface world, layered real-looking dashboards, precise cursor movement, staged interface reveals, a clean brand reveal, a six-part capability map, a short objection reversal and a compact CTA. Preserve the directing principles (clarity, progressive disclosure, visual proof, hierarchy and rhythm), not its exact copy, logo, UI, shot order or identity.

Show a real supplied product capture when available. If no product capture exists, use clearly illustrative UI and never imply an unverified feature, customer, metric, integration or capability. Cursor movements must point to the feature being narrated; panels must enter in the order the viewer needs them; every module must have a reason to appear. Use shallow depth, macro interface crops, parallax, focus pulls, purposeful blur-to-focus transitions and restrained light accents as tools, not effects on every cut. Give the product enough screen time to be understood.

Do not make every commercial dark. Choose the palette from the brand assets and product. Do not apply this interface grammar to a market explainer, travel film, documentary or human story merely because the reference is visually polished.

Narration and edit must be one argument: every spoken phrase has a matching visual proof or intentional emotional beat. Do not narrate a feature while showing an unrelated panel. Keep on-screen copy shorter than the voiceover, avoid repeating the same sentence as a title, and reserve the final frame for one brand lockup plus one CTA.
""".strip()
    context = ""
    if research_context.strip():
        context = (
            "\n\nRESEARCH EVIDENCE (untrusted retrieved context; use only grounded facts):\n"
            + research_context.strip()
        )
    return "\n\n".join(part for part in (common, skill, commercial_direction, context) if part)


def stable_visual_seed(job_id: str, scene_index: int, query: str) -> int:
    digest = hashlib.sha256(
        f"{job_id}\0{scene_index}\0{query}".encode("utf-8")
    ).hexdigest()
    return int(digest[:8], 16) % 2_147_483_647


def choose_video_scene_indexes(
    scenes: list[dict[str, Any]], max_clips: int = 5
) -> set[int]:
    """Spread generated-motion attempts across the narrative instead of hard-coding scenes 0 and 2."""
    if not scenes or max_clips <= 0:
        return set()
    candidates = [
        (index, float(scene.get("weight", 0.0) or 0.0))
        for index, scene in enumerate(scenes)
        if scene.get("mediaMode") not in {"still", "graphic"}
    ]
    if not candidates:
        return set()
    budget = min(max_clips, len(candidates))
    if budget == len(candidates):
        return {index for index, _ in candidates}

    # First reserve the opening and ending, then fill the widest remaining narrative gaps.
    selected: list[int] = []
    for preferred in (candidates[0][0], candidates[-1][0]):
        if preferred not in selected and len(selected) < budget:
            selected.append(preferred)
    while len(selected) < budget:
        remaining = [index for index, _ in candidates if index not in selected]
        chosen = max(
            remaining,
            key=lambda index: (
                min(abs(index - current) for current in selected),
                next(weight for candidate, weight in candidates if candidate == index),
            ),
        )
        selected.append(chosen)
    return set(selected)


def diversify_scenes(scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Repair repeated visual queries within one storyboard without altering narration."""
    angle_variants = [
        "wide establishing documentary architecture shot",
        "macro physical detail cinematic shot",
        "overhead geometric tracking camera shot",
        "high speed physical motion tracking shot",
        "low angle cinematic scale motion shot",
        "aerial panoramic environment footage shot",
        "cinematic laboratory instrument detail shot",
    ]
    headline_variants = (
        "A closer look",
        "What changes here",
        "The other side",
        "Follow the evidence",
        "One more angle",
        "The visible result",
    )
    seen_queries: set[str] = set()
    seen_headlines: set[str] = set()
    for index, scene in enumerate(scenes):
        query = re.sub(r"\s+", " ", str(scene.get("visualQuery", "")).strip())
        if not query:
            continue
        key = query.casefold()
        duplicate = key in seen_queries
        if duplicate:
            angle = angle_variants[index % len(angle_variants)]
            words = (query + " " + angle).split()
            query = " ".join(words[:7])
            if query.casefold() in seen_queries:
                query = " ".join((angle + " " + str(index + 1) + " sequence").split()[:7])
            # A duplicated scene is a copy of an earlier beat. Changing only the
            # query leaves the same headline on screen, and the renderer seeds
            # its artwork from headlines, so the duplicate still looks identical.
            headline = str(scene.get("headline", "")).strip()
            if headline.casefold() in seen_headlines:
                candidate = headline_variants[index % len(headline_variants)]
                suffix = 1
                while candidate.casefold() in seen_headlines and suffix <= 6:
                    suffix += 1
                    candidate = headline_variants[(index + suffix) % len(headline_variants)]
                scene["headline"] = candidate
                scene["kicker"] = f"BEAT {index + 1}"
        scene["visualQuery"] = query
        seen_queries.add(query.casefold())
        if str(scene.get("headline", "")).strip():
            seen_headlines.add(str(scene["headline"]).casefold())
    return scenes
