"""Subject-led storyboard generation for productions without a live LLM.

The previous fallback was a fixed six-beat table per topic class. A keyless
production therefore produced the same narration, the same kickers and the
same visual queries every time, which is exactly the "same scenario again and
again" failure. This module builds a different, topic-specific beat plan for
every production key while staying honest: the result is still marked as a
degraded, authored fallback and never claims to be researched reporting.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

try:  # package import
    from .creative_director import classify_topic
except ImportError:  # direct script execution
    from creative_director import classify_topic


# Different narrative skeletons. The job seed selects one, so two reels on the
# same topic do not share a beat order.
_BEAT_SEQUENCES = (
    ("hook", "context", "mechanism", "evidence", "turn", "payoff"),
    ("hook", "contradiction", "process", "example", "stake", "payoff"),
    ("hook", "context", "detail", "evidence", "counterpoint", "payoff"),
    ("hook", "stake", "process", "example", "turn", "payoff"),
    ("hook", "contradiction", "mechanism", "detail", "stake", "payoff"),
)

# Each role has several independently written variants: kicker, short headline,
# concrete filming hint, camera motion, sound cue and scene family.
_SHOTS: dict[str, tuple[tuple[str, str, str, str, str, str], ...]] = {
    "hook": (
        ("THE MOMENT", "Where it begins", "establishing street market dawn light", "dolly_push", "boom", "cinema_hero"),
        ("THE QUESTION", "Look closer", "macro detail of subject surface texture", "zoom_in", "pulse", "cinema_hero"),
        ("THE SIGNAL", "The first clue", "hands interacting with physical object", "pan_left", "whoosh", "editorial_montage"),
        ("THE CLAIM", "What people assume", "crowd moving through city intersection", "drift_diagonal", "boom", "cinema_hero"),
    ),
    "context": (
        ("THE SETTING", "Where this happens", "wide documentary location establishing shot", "pan_right", "whoosh", "editorial_montage"),
        ("THE BASELINE", "Start from evidence", "overhead desk documents and tools layout", "tilt_down", "pulse", "editorial_montage"),
        ("THE SCALE", "See the whole system", "aerial pattern of urban infrastructure", "zoom_out", "whoosh", "editorial_montage"),
        ("THE HUMAN", "Who it affects", "close detail of hands at workbench", "zoom_in", "pulse", "editorial_montage"),
    ),
    "mechanism": (
        ("THE MECHANISM", "How it works", "machine components in controlled operation", "zoom_in", "pulse", "process_diagram"),
        ("THE STEPS", "Follow the order", "overhead sequence of physical process steps", "pan_left", "whoosh", "step_list"),
        ("THE INPUT", "What goes in", "macro detail of material before processing", "tilt_up", "pulse", "process_diagram"),
        ("THE ROUTE", "Trace the path", "worker moving through industrial interior", "drift_diagonal", "whoosh", "process_diagram"),
    ),
    "process": (
        ("THE WORKFLOW", "One step at a time", "operator following documented procedure", "pan_right", "pulse", "step_list"),
        ("THE ASSEMBLY", "Parts become whole", "close hands assembling physical components", "zoom_in", "whoosh", "process_diagram"),
        ("THE CHECK", "Where it is tested", "inspection of finished object under light", "tilt_up", "pulse", "process_diagram"),
        ("THE LOOP", "What repeats", "overhead repeating production line pattern", "pan_left", "whoosh", "step_list"),
    ),
    "detail": (
        ("THE DETAIL", "The small thing", "extreme closeup material texture detail", "zoom_in", "pulse", "editorial_montage"),
        ("THE TOOL", "The working instrument", "macro photograph of instrument surface", "pan_left", "whoosh", "editorial_montage"),
        ("THE MARK", "What leaves a trace", "close archival document and handwriting", "tilt_down", "pulse", "editorial_montage"),
        ("THE EDGE", "At the boundary", "side silhouette against window light", "drift_diagonal", "whoosh", "editorial_montage"),
    ),
    "evidence": (
        ("THE EVIDENCE", "Show the proof", " authentic measurement device reading", "zoom_in", "pulse", "data_viz"),
        ("THE RECORD", "What was measured", "archival paper report on desk surface", "pan_right", "whoosh", "editorial_montage"),
        ("THE COMPARISON", "Two different states", "split view of before and after object", "zoom_out", "pulse", "split_compare"),
        ("THE RESULT", "The visible outcome", "finished physical result under studio light", "dolly_push", "boom", "editorial_montage"),
    ),
    "example": (
        ("THE EXAMPLE", "One real case", "specific workplace example in natural light", "pan_left", "whoosh", "editorial_montage"),
        ("THE SCENE", "Watch it happen", "documentary action between two people", "handheld", "pulse", "editorial_montage"),
        ("THE OBJECT", "Hold it up", "close product detail in real environment", "zoom_in", "whoosh", "editorial_montage"),
        ("THE PLACE", "Go there", "establishing exterior of relevant location", "dolly_push", "boom", "cinema_hero"),
    ),
    "contradiction": (
        ("THE ASSUMPTION", "What you were told", "crowd and signage at busy public place", "pan_right", "boom", "split_compare"),
        ("THE GAP", "What it misses", "close detail behind the obvious surface", "zoom_in", "pulse", "split_compare"),
        ("THE OTHER VIEW", "Turn it around", "silhouette against bright window frame", "tilt_up", "whoosh", "split_compare"),
        ("THE TEST", "Check the claim", "hands comparing two physical samples", "pan_left", "pulse", "split_compare"),
    ),
    "counterpoint": (
        ("THE LIMIT", "Where it stops", "physical boundary and warning detail", "zoom_out", "pulse", "split_compare"),
        ("THE COST", "What it takes", "worker handling demanding physical task", "handheld", "whoosh", "split_compare"),
        ("THE TRADEOFF", "The other side", "two contrasting objects side by side", "pan_left", "pulse", "split_compare"),
        ("THE DOUBT", "Stay uncertain", "shadowed interior with single light source", "tilt_down", "whoosh", "split_compare"),
    ),
    "stake": (
        ("AT STAKE", "Why it matters", "close view of valuable physical object", "zoom_in", "boom", "cinema_hero"),
        ("THE COST", "What is lost", "empty workspace after real disruption", "pan_left", "pulse", "cinema_hero"),
        ("THE WINDOW", "Why now", "clock and activity in busy control room", "drift_diagonal", "whoosh", "cinema_hero"),
        ("THE RISK", "What can go wrong", "low angle of fragile structure in motion", "tilt_up", "boom", "cinema_hero"),
    ),
    "turn": (
        ("THE TURN", "What changes", "sudden physical change in the same place", "zoom_in", "boom", "split_compare"),
        ("THE REVERSAL", "The opposite", "contrasting environment after the turn", "pan_right", "whoosh", "split_compare"),
        ("THE REVEAL", "Now look again", "macro reveal of hidden physical detail", "zoom_in", "pulse", "cinema_hero"),
        ("THE SHIFT", "A different angle", "overhead pattern transformed by movement", "drift_diagonal", "whoosh", "split_compare"),
    ),
    "payoff": (
        ("THE TAKEAWAY", "What to keep", "calm architectural end frame at dusk", "dolly_push", "boom", "cinema_outro"),
        ("THE NEXT MOVE", "What comes next", "open path leading into working environment", "pan_right", "whoosh", "cinema_outro"),
        ("THE ANSWER", "Back to the question", "subject resolved in clear natural light", "zoom_out", "pulse", "cinema_outro"),
        ("THE STANDARD", "Set a benchmark", "details of finished work on display", "tilt_up", "boom", "cinema_outro"),
    ),
}

# Narration lines are editorial scaffolding, not invented facts. They describe
# what the film will show, so a degraded production stays honest.
_LINES: dict[str, dict[str, tuple[str, ...]]] = {
    "hook": {
        "en": (
            "The useful question about {topic} is not whether it is popular, but what actually changes because of it.",
            "Look closely at {topic}. The detail most people skip is the one that decides the story.",
            "Before any opinion about {topic}, there is a physical moment worth watching.",
        ),
        "hi": (
            "{topic} ke baare mein asli sawaal yeh hai ki isse kya badalta hai, sirf yeh nahi ki yeh famous hai.",
            "{topic} ko carefully dekhein. Jo detail log chhod dete hain, wahi asli kahani batati hai.",
        ),
    },
    "context": {
        "en": (
            "Start with what can be seen: the place, the tools and the conditions around {topic}.",
            "Context matters here, so the film first establishes where {topic} actually happens.",
            "Without a clear setting, {topic} is easy to misunderstand and easy to misrepresent.",
        ),
        "hi": (
            "Sabse pehle woh jagah, tools aur conditions dikhayein jahan {topic} actually hota hai.",
            "Context ke bina {topic} ko samajhna mushkil hota hai, isliye pehle setting clear karein.",
        ),
    },
    "mechanism": {
        "en": (
            "The mechanism behind {topic} is a sequence, not a single event. Follow it in order.",
            "Show the parts that make {topic} work, then show which part changes the outcome.",
            "Input, process and output belong together; that is how {topic} becomes understandable.",
        ),
        "hi": (
            "{topic} ke peeche ka mechanism ek sequence hai, ek event nahi. Isko order mein follow karein.",
            "Dikhayein ki {topic} ko chalane wale parts kaunse hain aur kaunsa part result badalta hai.",
        ),
    },
    "process": {
        "en": (
            "Walk through {topic} one step at a time, with each step visibly different from the last.",
            "The order of operations is the point: {topic} only makes sense when the steps are shown.",
            "A process is easiest to trust when the viewer can see the work between the claims.",
        ),
        "hi": (
            "{topic} ko ek step mein nahi, har step alag dikhakar samjhayein.",
            "{topic} ka order hi asli baat hai; steps dikhane se hi yeh samajh aata hai.",
        ),
    },
    "detail": {
        "en": (
            "The small physical detail often carries more information than a wide claim about {topic}.",
            "Move in close. A texture, a mark or a tool can make {topic} immediately concrete.",
            "Look at the surface of the thing itself before explaining what {topic} means.",
        ),
        "hi": (
            "Chhoti physical detail aksar {topic} ke bade daave se zyada batati hai.",
            "Close-up mein jayein. Ek texture ya tool {topic} ko turant samajhne layak bana deta hai.",
        ),
    },
    "evidence": {
        "en": (
            "Evidence in {topic} should be shown, not asserted: a readable result or a comparable object.",
            "Compare two visible states. The difference is more useful than another adjective.",
            "If a number cannot be sourced, the honest choice is to show the physical evidence instead.",
        ),
        "hi": (
            "{topic} ka evidence dikhana chahiye, sirf bolna nahi: ek clear result ya comparable cheez.",
            "Do visible situations ka comparison karein; antar adjective se zyada useful hota hai.",
        ),
    },
    "example": {
        "en": (
            "One real example of {topic} is worth more than a list of abstract possibilities.",
            "Put {topic} in an ordinary setting and the consequence becomes easy to see.",
            "The example is not the whole answer, but it gives the viewer something solid to hold.",
        ),
        "hi": (
            "{topic} ka ek real example abstract possibilities ki list se zyada kaam ka hai.",
            "{topic} ko normal situation mein rakhein toh consequence turant dikhne lagta hai.",
        ),
    },
    "contradiction": {
        "en": (
            "The common story about {topic} is incomplete. Here is the part it leaves out.",
            "Most people accept the first explanation of {topic}. Watch what happens when it is tested.",
            "Disagree with the easy version of {topic} only where the visible evidence allows it.",
        ),
        "hi": (
            "{topic} ke baare mein jo aam kahani hai woh adhoori hai. Jo chhodti hai, woh dekhein.",
            "Zyada log {topic} ki pehli wajah maan lete hain. Jab isko test karein toh kya hota hai.",
        ),
    },
    "counterpoint": {
        "en": (
            "Every explanation of {topic} has a limit. Naming it is more useful than hiding it.",
            "There is a cost and a tradeoff in {topic}; the film should not skip either.",
            "Keep the uncertainty visible. A confident claim without a boundary is not useful.",
        ),
        "hi": (
            "{topic} ki har explanation ki ek seema hoti hai. Usse chhupane se behtar hai batana.",
            "{topic} mein ek cost aur tradeoff hota hai; dono ko skip nahi karna chahiye.",
        ),
    },
    "stake": {
        "en": (
            "What is at stake with {topic} is concrete: time, money, safety or opportunity.",
            "The reason to pay attention to {topic} is the consequence, not the novelty.",
            "By the end of this beat, the viewer should know exactly what stands to change.",
        ),
        "hi": (
            "{topic} se kya khatarah hai yeh concrete hai: time, paise, safety ya mauqa.",
            "{topic} par dhyaan isliye dena hai kyunki iska asar hai, novelty se nahi.",
        ),
    },
    "turn": {
        "en": (
            "Then the view of {topic} changes, because one new detail reorganises everything before it.",
            "The turn in {topic} is not a twist for its own sake; it is the part that was always there.",
            "Watch the same subject again after the turn, and it reads differently.",
        ),
        "hi": (
            "Phir {topic} ka nazariya badalta hai, kyunki ek nayi detail pehle sab ko badal deti hai.",
            "{topic} ka turn sirf twist nahi hai; woh hissa pehle se tha, bas nazar nahi aata tha.",
        ),
    },
    "payoff": {
        "en": (
            "The takeaway from {topic} is one thing to remember, not a list to memorise.",
            "End where the film began in {topic}, but with a clearer question in hand.",
            "What remains after {topic} is a way of looking, not a slogan.",
        ),
        "hi": (
            "{topic} se yaad rakhne wali ek baat hai, list yaad karne ki nahi.",
            "{topic} ki shuruaat par wapas aayein, lekin ab sawaal aur clear hai.",
        ),
    },
}

_EXTENSIONS = {
    "en": (
        "A visible object is more persuasive than an unexplained adjective.",
        "Keep interpretation separate from what the camera can actually confirm.",
        "The sequence matters: each beat should add something the previous one could not.",
        "Where the evidence is incomplete, say so instead of filling the gap with confidence.",
        "A useful counterpoint makes the explanation stronger, not weaker.",
        "The final idea should answer the opening question without repeating its wording.",
        "Show the environment as carefully as the subject; both carry meaning.",
        "Concrete nouns and real actions hold attention longer than abstract labels.",
    ),
    "hi": (
        "Dikhti hui cheez bina samjhaaye adjective se zyada asardaar hoti hai.",
        "Interpretation ko usse alag rakhein jo camera really confirm kar sakta hai.",
        "Har beat pehle se kuch naya de, varna sequence ka matlab nahi.",
        "Jahan evidence adhura ho, wahan confidence se gap bharna sahi nahi.",
        "Ek useful counterpoint explanation ko kamzor nahi, mazboot banata hai.",
    ),
}

_IGNORED = frozenset({
    "a", "an", "and", "the", "for", "to", "of", "in", "on", "with", "about",
    "make", "create", "build", "generate", "produce", "video", "reel", "film",
    "short", "vertical", "landscape", "aaj", "abhi", "pane", "hisab", "se",
    "pura", "accha", "achha", "banao", "bana", "kar", "karo", "please",
    "how", "what", "why", "when", "explain", "samjhao", "ko", "ka", "ke",
    "ki", "is", "ye", "yeh", "hai", "aur", "par", "works", "work",
})
_PAD = ("documentary", "footage", "closeup", "detail", "real", "location", "work")


def _digest_int(*parts: object) -> int:
    return int(
        hashlib.sha256("\0".join(str(part) for part in parts).encode("utf-8")).hexdigest()[:8],
        16,
    )


def _brief_from_prompt(prompt: str) -> str:
    latest = re.search(
        r"Latest request:\s*(.*?)(?:\n\n|$)", prompt, re.IGNORECASE | re.DOTALL
    )
    brief = latest.group(1) if latest else prompt
    return re.sub(r"\s+", " ", brief).strip()


def _subject_tokens(brief: str, limit: int = 3) -> list[str]:
    tokens = [
        word for word in re.findall(r"[\w'-]+", brief, flags=re.UNICODE)
        if word.casefold() not in _IGNORED and len(word) > 1
    ]
    return tokens[:limit] or ["the", "requested", "subject"]


def _query(subject: list[str], hint: str, salt: str, seen: set[str]) -> str:
    words = [*subject, *hint.split()]
    query = " ".join(words[:7])
    while len(query.split()) < 4:
        query = " ".join((query + " " + _PAD[_digest_int(salt, len(query.split())) % len(_PAD)]).split()[:7])
    key = query.casefold()
    if key in seen:
        qualifier = ("wide establishing", "macro detail", "overhead layout", "low angle scale")[
            _digest_int(salt, "dedupe") % 4
        ]
        query = " ".join((query + " " + qualifier).split()[:7])
        key = query.casefold()
    if key in seen:
        query = " ".join((query + f" sequence {len(seen) + 1}").split()[:7])
    seen.add(query.casefold())
    return query


def build_varied_storyboard(
    prompt: str,
    brand: str,
    color: str,
    mode: str,
    is_hinglish: bool,
    min_words: int = 60,
    job_id: str = "",
) -> dict[str, Any]:
    """Build a degraded-but-distinct, subject-led storyboard for one job."""
    brief = _brief_from_prompt(prompt)
    kind = classify_topic(brief)
    lang = "hi" if is_hinglish else "en"
    subject = _subject_tokens(brief)
    topic = " ".join(_subject_tokens(brief, limit=5))
    seed = job_id or brief

    sequence = _BEAT_SEQUENCES[_digest_int(seed, kind, "sequence") % len(_BEAT_SEQUENCES)]
    shot_offset = _digest_int(seed, kind, "shots") % 4
    line_offset = _digest_int(seed, kind, "lines") % 3

    narration_parts: list[str] = []
    if kind == "market_update" and is_hinglish:
        narration_parts.append(f"Aaj ka market brief {topic} par focused hai. Pehle timestamp aur source ke saath available data dekhein.")
    elif kind == "market_update":
        narration_parts.append(f"This market briefing focuses on {topic}. Begin with data that has a timestamp and an identifiable source.")

    for role_index, role in enumerate(sequence):
        bank = _LINES[role][lang] or _LINES[role]["en"]
        narration_parts.append(bank[(line_offset + role_index) % len(bank)].format(topic=topic))

    extensions = _EXTENSIONS[lang] or _EXTENSIONS["en"]
    ext_offset = _digest_int(seed, "extensions") % len(extensions)
    extension_index = 0
    while len(" ".join(narration_parts).split()) < max(35, min_words):
        narration_parts.append(extensions[(ext_offset + extension_index) % len(extensions)])
        extension_index += 1
        if extension_index > len(extensions) * 3:
            break
    narration = " ".join(narration_parts)

    scenes: list[dict[str, Any]] = []
    seen_queries: set[str] = set()
    for index, role in enumerate(sequence):
        variants = _SHOTS[role]
        kicker, headline, hint, motion, cue, scene_type = variants[
            (shot_offset + index) % len(variants)
        ]
        scenes.append({
            "type": scene_type,
            "weight": 1.0,
            "kicker": kicker,
            "headline": headline,
            "subline": topic if index in {0, len(sequence) - 1} else "",
            "visualQuery": _query(subject, hint, f"{seed}:{index}", seen_queries),
            "cameraMotion": motion,
            "sfxCue": cue,
            "mediaMode": "video" if index % 3 != 2 else "image",
        })

    hook = re.split(r"(?<=[.!?])\s+", narration, maxsplit=1)[0][:180]
    hook_types = ("question", "contradiction", "stake", "reveal", "demo")
    return {
        "title": f"{topic.title()} | Studio Production",
        "brandTag": brand,
        "themeColor": color,
        "mode": mode,
        "narration": narration,
        "hook": hook,
        "hookType": hook_types[_digest_int(seed, "hook") % len(hook_types)],
        "scenes": scenes,
        "degradedMode": True,
        "storyboardProvider": "subject-led-fallback",
        "fallbackStoryShape": sequence[0],
    }


__all__ = ["build_varied_storyboard"]
