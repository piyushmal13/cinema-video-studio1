import hashlib
import math
import os
import re
from dataclasses import dataclass, replace

try:
    from .creative_director import infer_creative_intent
except ImportError:
    from creative_director import infer_creative_intent


@dataclass(frozen=True)
class PromptIntent:
    prompt: str
    format: str
    mode: str
    duration_sec: int
    target_words: str
    min_narration_words: int
    voice: str
    lang_instruction: str
    brand: str
    color: str
    input_mode: str = "brief"
    script_text: str = ""


LANGUAGE_MENTION_RE = re.compile(r"\b(?:english|hindi|hinglish)\b", re.IGNORECASE)


def default_language_for_topic(topic_kind: str, request_mode: str = "standard") -> str:
    """House language when the operator did not name one.

    The IFX wire is published in English, so news reels stay English. Daily
    briefings and explainers use simple Hinglish because that is how the
    channel explains a concept to an Indian audience.
    """
    if request_mode == "news":
        return "English"
    if request_mode == "daily":
        return "Hinglish"
    if topic_kind in {"explainer", "market_update"}:
        return "Hinglish"
    return "English"


def with_default_language(
    intent: PromptIntent,
    topic_kind: str,
    request_mode: str = "standard",
) -> PromptIntent:
    """Apply the house language only when the brief never mentions one."""
    if LANGUAGE_MENTION_RE.search(intent.prompt):
        return intent
    language = default_language_for_topic(topic_kind, request_mode)
    if language == "Hinglish" and not intent.voice.startswith("hi-IN-"):
        return replace(
            intent,
            voice="hi-IN-MadhurNeural",
            lang_instruction=(
                "Write the narration in simple, confident Hinglish: English market "
                "terms and numbers, Hindi sentence flow. Keep names, numbers and "
                "technical terms clear for neural voice narration."
            ),
        )
    return intent


def _requested_duration(prompt: str):
    duration_flag = re.search(
        r"--duration(?:=|\s+)(\d+(?:\.\d+)?)[\s-]*(seconds?|secs?|s|minutes?|mins?|m)?\b",
        prompt,
        re.IGNORECASE,
    )
    natural_duration = re.search(
        r"\b(\d+(?:\.\d+)?)[\s-]*(seconds?|secs?|minutes?|mins?)\b",
        prompt,
        re.IGNORECASE,
    )
    match = duration_flag or natural_duration
    if not match:
        return None

    value = float(match.group(1))
    unit = (match.group(2) or "seconds").lower()
    seconds = value * 60 if unit.startswith("m") else value
    return max(10, min(300, round(seconds)))


VOICE_ROTATION = [
    "en-US-AndrewMultilingualNeural",
    "en-US-AvaMultilingualNeural",
    "en-US-EmmaMultilingualNeural",
    "en-US-BrianMultilingualNeural",
    "en-GB-SoniaNeural",
    "en-GB-RyanNeural",
]


def _voice_for(text: str, variation_key: str = "") -> str:
    """Pick a narrator deterministically so two films do not sound identical.

    The variation key is the production job ID. Without it, sending the same
    brief twice always selects the same narrator, which is one of the reasons
    repeated reels felt like the same film with a different render.
    """
    cleaned = " ".join(text.lower().split())[:400]
    score = sum((index + 1) * ord(char) for index, char in enumerate(cleaned))
    if variation_key:
        digest = hashlib.sha256(f"{variation_key}\0{cleaned}".encode("utf-8")).hexdigest()
        score += int(digest[:8], 16)
    return VOICE_ROTATION[score % len(VOICE_ROTATION)]


def parse_prompt_intent(
    prompt: str,
    format_hint: str = "vertical",
    variation_key: str = "",
) -> PromptIntent:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("A non-empty Telegram prompt is required.")
    if format_hint not in {"vertical", "landscape"}:
        raise ValueError("Format must be 'vertical' or 'landscape'.")

    original = prompt.strip()
    lower = original.lower()
    creative_intent = infer_creative_intent(original)
    movie_command = bool(re.match(r"^/(?:movie|cinema)(?:@\w+)?\b", lower))
    is_landscape = bool(
        movie_command
        or re.search(r"--(?:movie|cinema|landscape)\b", lower)
        or re.search(r"\b(?:landscape|widescreen|horizontal|16\s*:\s*9)\b", lower)
    )
    is_vertical = bool(
        re.search(r"--(?:portrait|vertical|reel)\b", lower)
        or re.search(r"\b(?:portrait|vertical|9\s*:\s*16|reel|shorts?)\b", lower)
    )
    video_command = bool(re.match(r"^/(?:video|reel)(?:@\w+)?\b", lower))
    cinematic_request = bool(
        re.search(r"\b(?:movie|documentary|mini[- ]film|cinema film|featurette)\b", lower)
    )

    if is_landscape:
        video_format = "landscape"
    elif is_vertical:
        video_format = "vertical"
    elif video_command:
        video_format = format_hint
    else:
        video_format = format_hint

    mode = "cinema" if video_format == "landscape" or movie_command or cinematic_request else "shorts"
    default_duration = 75 if video_format == "landscape" else 45
    duration_sec = _requested_duration(original) or default_duration

    if re.search(r"\bhinglish\b", lower) or creative_intent.language == "Hinglish":
        language = "Hinglish"
        voice = "hi-IN-MadhurNeural"
    elif re.search(r"\bhindi\b", lower) or creative_intent.language == "Hindi":
        language = "Hindi"
        voice = "hi-IN-MadhurNeural"
    else:
        language = "English"
        voice = _voice_for(original, variation_key)

    if re.search(r"\b(?:female|woman|women)\s+(?:voice|voiceover|narrator|narration)\b|\b(?:voice|voiceover|narrator|narration)\s+(?:female|woman)\b|--female\b", lower):
        voice = "hi-IN-SwaraNeural" if language != "English" else "en-US-AvaMultilingualNeural"

    brand = ""
    brand_match = re.search(
        r"--brand(?:=|\s+)(?:\"([^\"]+)\"|'([^']+)'|([A-Za-z0-9_-]+))",
        original,
        re.IGNORECASE,
    )
    if brand_match:
        brand = next(group for group in brand_match.groups() if group).strip().upper()
        if len(brand) > 32:
            raise ValueError("Brand names must be 32 characters or fewer.")
    else:
        configured_brand = os.environ.get("CINEMA_BRAND_PROFILE", "").strip().upper()
        if configured_brand == "IFXTRADES":
            brand = "IFXTRADES"
        ifx_mentioned = bool(
            re.search(r"\b(?:IFX\s*Trades|IndiaFXTrades|India\s*FX\s*Trades)\b", original, re.IGNORECASE)
        )
        ifx_explicitly_excluded = bool(
            re.search(
                r"(?:\b(?:no|not|without|exclude|excluding|omit|remove|don't|do not)\b.{0,48}\b(?:IFX\s*Trades|IndiaFXTrades|India\s*FX\s*Trades)\b)"
                r"|(?:\b(?:IFX\s*Trades|IndiaFXTrades|India\s*FX\s*Trades)\b.{0,32}\b(?:not|off|excluded|omitted)\b)",
                original,
                re.IGNORECASE,
            )
        )
        if ifx_mentioned and not ifx_explicitly_excluded:
            brand = "IFXTRADES"
        if ifx_explicitly_excluded:
            brand = ""

    # IFX's gold is a brand treatment, not the global default for unrelated videos.
    color = "#D4AF37" if brand == "IFXTRADES" else "#A8B2C0"
    color_match = re.search(r"--color=([^\s]+)", original, re.IGNORECASE)
    if color_match:
        requested_color = color_match.group(1)
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", requested_color):
            raise ValueError("Color must use the #RRGGBB format.")
        color = requested_color.upper()

    cleaned = re.sub(r"^/(?:video|movie|cinema|reel)(?:@\w+)?\s*", "", original, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"--(?:movie|cinema|landscape|portrait|vertical|reel|hindi|hinglish|female|phonk|viral|meme|trending)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"--brand(?:=|\s+)(?:\"[^\"]+\"|'[^']+'|[A-Za-z0-9_-]+)",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"--color=[^\s]+", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"--duration(?:=|\s+)\d+(?:\.\d+)?\s*(?:seconds?|secs?|s|minutes?|mins?|m)?\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        raise ValueError("Add a topic, story, or script after the video settings.")

    word_count = round(duration_sec * 2.4)
    # The previous 45-second floor produced a 33.5-second voiceover in production.
    min_words = max(30, math.ceil(duration_sec * 2.55))
    max_words = max(min_words + 5, round(word_count * 1.12))
    target_words = (
        f"{min_words} to {max_words} words (approximately {duration_sec} seconds)"
    )

    return PromptIntent(
        prompt=cleaned,
        format=video_format,
        mode=mode,
        duration_sec=duration_sec,
        target_words=target_words,
        min_narration_words=min_words,
        voice=voice,
        lang_instruction=(
            f"Write the narration in dramatic, authoritative, cinematic {language}. "
            "Keep names, numbers, and technical terms clear for neural voice narration."
        ),
        brand=brand,
        color=color,
        input_mode=creative_intent.input_mode,
        script_text=creative_intent.script_text,
    )


ANIMATED_SCENE_TYPES = {"character_explain", "cartoon_story", "three_d_product"}

STORYBOARD_SCENE_TYPES = {
    "cinema_hero",
    "three_d_globe",
    "three_d_bars",
    "candlestick_chart",
    "split_compare",
    "step_list",
    "cinema_outro",
    "kinetic_type",
    "process_diagram",
    "editorial_montage",
    "data_viz",
    *ANIMATED_SCENE_TYPES,
}


def _nearest_scene_type(raw_type: str) -> str:
    """Map a model's free-form scene label onto a type the renderer owns."""
    label = re.sub(r"[^a-z0-9]+", "_", raw_type.strip().casefold()).strip("_")
    if label in STORYBOARD_SCENE_TYPES:
        return label
    if any(word in label for word in ("character", "cartoon", "actor", "animation")):
        return "character_explain"
    if any(word in label for word in ("3d", "product", "object")):
        return "three_d_product"
    if any(word in label for word in ("chart", "data", "graph", "stat")):
        return "data_viz"
    if any(word in label for word in ("compare", "versus", "comparison", "split")):
        return "split_compare"
    if any(word in label for word in ("step", "list", "timeline", "sequence")):
        return "step_list"
    if any(word in label for word in ("process", "diagram", "flow", "how")):
        return "process_diagram"
    if any(word in label for word in ("type", "kinetic", "quote", "text")):
        return "kinetic_type"
    if any(word in label for word in ("outro", "end", "closing", "cta")):
        return "cinema_outro"
    if any(word in label for word in ("globe", "map", "world")):
        return "three_d_globe"
    if any(word in label for word in ("bar", "column")):
        return "three_d_bars"
    return "editorial_montage"


def _first_text(scene: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        value = scene.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _fit_visual_query(query: str, fallback: str) -> str:
    """Keep a visual query filmable: four to seven concrete words."""
    filler = ["detail", "in", "natural", "light"]
    words = re.findall(r"[A-Za-z0-9'\-]+", query or "")
    if not words:
        words = re.findall(r"[A-Za-z0-9'\-]+", fallback or "")[:4]
    if len(words) < 4:
        words = (words + filler)[:4]
    return " ".join(words[:7])


def repair_storyboard_scene(scene: dict, index: int, narration: str) -> dict:
    """Repair small model deviations instead of discarding a whole script.

    Providers occasionally rename a scene type, drop a field, or write a long
    visual query. Losing the entire storyboard over one such detail forced the
    studio back to its generic fallback, which is how reels ended up with
    context-free stock. Repair the field, keep the writing.
    """
    scene = dict(scene)
    scene["type"] = _nearest_scene_type(str(scene.get("type", "")))

    headline = _first_text(scene, ("headline", "title", "heading", "text"))
    if not headline:
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", narration) if part.strip()]
        headline = sentences[min(index, len(sentences) - 1)] if sentences else "The story"
    scene["headline"] = headline[:90]
    scene["kicker"] = _first_text(scene, ("kicker", "label", "eyebrow"))[:40] or scene["type"].replace("_", " ").upper()

    query = _first_text(scene, ("visualQuery", "visual_query", "query", "visual"))
    scene["visualQuery"] = _fit_visual_query(query, headline)

    motion = str(scene.get("cameraMotion", "")).strip().casefold()
    valid_motions = {
        "zoom_in", "zoom_out", "pan_left", "pan_right", "dolly_push",
        "tilt_up", "tilt_down", "drift_diagonal", "handheld", "static",
    }
    if motion not in valid_motions:
        scene["cameraMotion"] = (
            "drift_diagonal"
            if str(scene.get("mediaMode", "")).strip().casefold() == "graphic"
            else "zoom_in"
        )
    cue = str(scene.get("sfxCue", "")).strip().casefold()
    scene["sfxCue"] = cue if cue in {"boom", "whoosh", "riser", "pulse"} else "whoosh"
    return scene



_SCRIPT_TITLE_NOISE = frozenset({
    "a", "an", "and", "the", "for", "to", "of", "in", "on", "with",
    "premium", "cinematic", "cinema", "hindi", "english", "video", "film",
    "reel", "short", "shorts", "studio", "production", "explainer",
    "documentary", "professional", "high", "quality", "realistic", "ultra",
    "hd", "4k", "8k", "seconds", "second", "minutes", "minute", "sec",
    "ifxtrades", "ifx", "trades", "test", "prompt", "topic",
    "requested", "subject", "today", "daily", "brief", "update",
})


def narration_quality_issue(narration: str, title: str = "") -> str:
    """Reject title-pasted and mechanically repeated voiceover before rendering."""
    words = [
        token.casefold()
        for token in re.findall(r"[^\W_]+", narration, flags=re.UNICODE)
    ]
    # The normal minimum-length contract handles short scripts. Keep this
    # editorial check focused on phrase repetition in a real voiceover.
    if len(words) < 20:
        return ""

    sentence_forms = [
        re.sub(r"[^\w]+", " ", sentence.casefold()).strip()
        for sentence in re.split(r"(?<=[.!?।])\s+", narration)
    ]
    sentence_forms = [sentence for sentence in sentence_forms if sentence]
    if len(sentence_forms) != len(set(sentence_forms)):
        return "Narration repeats a complete sentence."

    fourgrams: dict[tuple[str, ...], int] = {}
    for index in range(max(0, len(words) - 3)):
        phrase = tuple(words[index:index + 4])
        fourgrams[phrase] = fourgrams.get(phrase, 0) + 1
    repeated = next((phrase for phrase, count in fourgrams.items() if count >= 3), None)
    if repeated:
        return "Narration repeats the same four-word phrase multiple times."

    title_words = [
        token.casefold()
        for token in re.findall(r"[^\W_]+", title, flags=re.UNICODE)
        if token.casefold() not in _SCRIPT_TITLE_NOISE and not token.isdigit()
    ]
    for size in (3, 2):
        for start in range(0, len(title_words) - size + 1):
            phrase = tuple(title_words[start:start + size])
            count = sum(
                tuple(words[index:index + size]) == phrase
                for index in range(0, len(words) - size + 1)
            )
            if count >= 4:
                return "Narration repeats the title phrase instead of developing the subject."
    return ""



def validate_storyboard(
    storyboard: dict,
    min_narration_words: int,
    *,
    editorial_quality_check: bool = True,
) -> dict:
    if not isinstance(storyboard, dict):
        raise ValueError("The AI response must be a JSON object.")

    narration = storyboard.get("narration")
    scenes = storyboard.get("scenes")
    if not isinstance(narration, str) or not narration.strip():
        raise ValueError("The AI response is missing narration.")
    word_count = len(narration.split())
    if word_count < min_narration_words:
        raise ValueError(
            f"Narration is too short: {word_count} words; "
            f"at least {min_narration_words} are required."
        )
    if editorial_quality_check:
        quality_issue = narration_quality_issue(
            narration, str(storyboard.get("title", ""))
        )
        if quality_issue:
            raise ValueError(quality_issue)
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("The AI response must contain at least one scene.")
    scenes = [
        repair_storyboard_scene(scene, index, narration) if isinstance(scene, dict) else scene
        for index, scene in enumerate(scenes[:14])
    ]

    valid_types = STORYBOARD_SCENE_TYPES
    valid_motions = {
        "zoom_in", "zoom_out", "pan_left", "pan_right", "dolly_push",
        "tilt_up", "tilt_down", "drift_diagonal", "handheld", "static",
    }
    valid_cues = {"boom", "whoosh", "riser", "pulse"}
    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            raise ValueError(f"Scene {index + 1} must be a JSON object.")
        if scene.get("type") not in valid_types:
            raise ValueError(f"Scene {index + 1} has an unsupported scene type.")
        for field in ("headline", "kicker", "visualQuery"):
            if not isinstance(scene.get(field), str) or not scene[field].strip():
                raise ValueError(f"Scene {index + 1} is missing {field}.")
        query_words = scene["visualQuery"].split()
        if not 4 <= len(query_words) <= 7:
            raise ValueError(f"Scene {index + 1} visualQuery must contain 4 to 7 words.")
        if scene.get("cameraMotion") not in valid_motions:
            raise ValueError(f"Scene {index + 1} has an unsupported camera motion.")
        if scene.get("sfxCue") not in valid_cues:
            raise ValueError(f"Scene {index + 1} has an unsupported sound cue.")
        weight = scene.get("weight")
        try:
            weight = float(weight) if not isinstance(weight, bool) else 0.0
        except (TypeError, ValueError, OverflowError):
            weight = 0.0
        scene["weight"] = weight if math.isfinite(weight) and weight > 0 else 1.0

        bars = scene.get("barValues")
        if bars is not None:
            if not isinstance(bars, list) or not bars:
                raise ValueError(f"Scene {index + 1} barValues must be a non-empty list.")
            for bar in bars:
                if (
                    not isinstance(bar, dict)
                    or not isinstance(bar.get("label"), str)
                    or isinstance(bar.get("value"), bool)
                    or not isinstance(bar.get("value"), (int, float))
                    or not math.isfinite(bar["value"])
                    or bar["value"] < 0
                ):
                    raise ValueError(f"Scene {index + 1} contains invalid chart data.")

    while len(scenes) < 3:
        split_index = max(
            range(len(scenes)),
            key=lambda index: scenes[index]["weight"],
        )
        original = scenes[split_index]
        split_weight = original["weight"] / 2
        original["weight"] = split_weight
        duplicate = dict(original)
        duplicate["weight"] = split_weight
        scenes.insert(split_index + 1, duplicate)

    weights = [scene["weight"] for scene in scenes]
    max_weight = max(weights)
    scaled_weights = [weight / max_weight for weight in weights]
    total_weight = math.fsum(scaled_weights)
    normalized_weights = [round(weight / total_weight, 12) for weight in scaled_weights]
    normalized_weights[max(range(len(weights)), key=weights.__getitem__)] += (
        1.0 - sum(normalized_weights)
    )
    for scene, weight in zip(scenes, normalized_weights):
        scene["weight"] = weight

    storyboard["scenes"] = scenes
    return storyboard


def compose_story_prompt(prompt: str, previous_context: str = "") -> str:
    if not previous_context.strip():
        return prompt
    return (
        "Earlier requests from this Telegram chat are included only as context. "
        "Use them only when the latest request clearly refers back to them. "
        "The latest request is authoritative and overrides conflicting earlier details.\n\n"
        f"Earlier requests:\n{previous_context.strip()}\n\n"
        f"Latest request:\n{prompt}"
    )
