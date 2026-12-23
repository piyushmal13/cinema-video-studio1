"""Topic comprehension for the creative-director pipeline.

Before a reel is designed, the studio has to understand *what it is really
about*: the subject behind the request, the question the viewer carries, the
tension that makes the topic worth watching, the concrete objects and evidence
that can carry the story, and the clichés that would turn it into generic
filler.

This module is deliberately deterministic and offline-safe. It combines domain
knowledge packs with the supplied brief, the supplied script, the deep-research
insight brief and retrieved context. It never invents numeric facts: evidence
is copied from supplied/researched material or marked as conceptual.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any, Iterable


_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "for", "of", "to", "in", "on", "at",
    "by", "with", "from", "into", "about", "as", "is", "are", "was", "were",
    "be", "been", "being", "this", "that", "these", "those", "it", "its", "we",
    "you", "your", "our", "their", "my", "me", "i", "they", "he", "she", "his",
    "her", "them", "what", "why", "how", "when", "where", "which", "who", "can",
    "could", "should", "would", "will", "make", "create", "produce", "generate",
    "build", "write", "tell", "show", "give", "need", "want", "please", "video",
    "reel", "short", "film", "clip", "vertical", "landscape", "second", "seconds",
    "minute", "minutes", "hinglish", "hindi", "english", "style", "using", "use",
    "explain", "explainer", "story", "about", "brief", "original", "series",
    "scene", "scenes", "visual", "visuals", "like", "really", "very", "just",
    "more", "most", "than", "then", "also", "not", "no", "does", "do", "did",
    "one", "two", "three", "some", "any", "all", "each", "every", "new", "best",
    "aaj", "aur", "hai", "hain", "ka", "ke", "ki", "ko", "se", "mein", "par",
    "ek", "yeh", "ye", "iska", "iske", "uska", "karo", "banao", "batao", "liye",
}

_COMMAND_PREFIX = re.compile(
    r"^(?:please\s+)?(?:can you\s+|could you\s+|i want(?: you)? to\s+|i need(?: you)? to\s+|help me\s+)?"
    r"(?:create|make|produce|generate|design|build|write|shoot|cut|edit|turn|give me|"
    r"explain|show|tell(?: me)?|teach(?: me)?|bana(?:o|do)|batao|samjhao|dikhao)\b"
    r"[\s,:;-]*",
    re.I,
)
_FILLER_TAIL = re.compile(
    r"\b(?:in|within|for)\s+\d+\s*(?:s|sec|secs|second|seconds|min|mins|minute|minutes)\b.*$"
    r"|\b(?:vertical|landscape|portrait|16:9|9:16)\b"
    r"|\b(?:reel|short|video|film|explainer|story|edit)\b\s*$",
    re.I,
)
_TRAILING_STYLE = re.compile(
    r"\b(?:with|using|in)\s+(?:a\s+)?(?:cinematic|premium|viral|colourful|colorful|"
    r"dark|bright|minimal|epic|documentary|kinetic|dynamic|high[- ]energy).*$",
    re.I,
)
_SCRIPT_HEAD = re.compile(
    r"(?is)(?:^|\s)(?:full\s+)?(?:script|voiceover|narration)\s*:\s*.*$"
)

_DOMAIN_ORDER = (
    "finance_markets", "technology_ai", "science_space", "biology_health",
    "history_culture", "travel_place", "sport_performance", "business_craft",
    "design_creative", "human_story", "everyday_mechanism",
)

DOMAIN_PROFILES: dict[str, dict[str, Any]] = {
    "finance_markets": {
        "label": "market mechanics",
        "pattern": (
            r"\b(?:market|markets|forex|fx|trading|trader|spread|bid|ask|broker|"
            r"liquidity|volatility|inflation|cpi|fomc|fed|interest[- ]rates?|yield|"
            r"bonds?|stocks?|equit(?:y|ies)|nifty|sensex|nasdaq|gold|xauusd|silver|"
            r"oil|crude|currency|currencies|crypto|bitcoin|btc|etf|portfolio|"
            r"leverage|margin|execution|slippage|order[- ]book|risk[- ]reward|"
            r"position[- ]siz(?:e|ing)|drawdown|hedg(?:e|ing)|valuation|revenue|profit)\b"
        ),
        "anchors": (
            "live bid/ask quote board", "order-book depth ladder",
            "execution ticket with a visible spread gap", "price path on a clean grid",
            "risk-reward ruler", "liquidity pool cross-section",
        ),
        "metaphors": (
            "the order book as a tide that widens and narrows",
            "execution as a narrowing funnel where every cost takes a slice",
            "liquidity as water depth: easy to move until it runs shallow",
            "risk as the width of a tightrope before the first step",
        ),
        "assumptions": (
            "the quoted price is the price you actually get",
            "one more indicator guarantees a better decision",
            "the headline number tells the whole story",
        ),
        "tensions": (
            "the visible quote hides the real cost of crossing the gap",
            "speed feels like an advantage until slippage takes the difference",
            "every confident position still has to survive the mechanics",
        ),
        "avoid": (
            "gold coin piles", "luxury cars", "fake profit dashboards",
            "rocket ships", "unlabelled candlestick confetti",
        ),
        "audience": "curious traders and self-directed investors",
        "register": "analytic, tense, evidence-led",
        "sound": "restrained low pulse, clean tick accents on reveals, airy gaps around numbers",
        "arc": ("curiosity", "skepticism", "tension", "proof", "clarity", "resolve"),
        "energy": "urgent",
        "cut_seconds": 1.25,
    },
    "technology_ai": {
        "label": "technology and systems",
        "pattern": (
            r"\b(?:technology|tech|software|saas|app|platform|ai|artificial intelligence|"
            r"machine learning|model|algorithm|code|coding|programming|api|cloud|data|"
            r"database|server|network|internet|robot|robotics|automation|chip|compute|"
            r"cyber|security|privacy|startup|workflow|dashboard|interface|product)\b"
        ),
        "anchors": (
            "minimal interface close-up", "input → process → output diagram",
            "single cursor click on a critical control", "layered system architecture",
            "before/after workflow split", "code or data packet in motion",
        ),
        "metaphors": (
            "the system as a relay race where one handoff decides the outcome",
            "an interface as a control room: every switch has a consequence",
            "data as a river: bottlenecks show up as pressure upstream",
            "automation as an invisible assembly line between two visible actions",
        ),
        "assumptions": (
            "the feature is the product", "more automation always means less work",
            "the interface is the whole system",
        ),
        "tensions": (
            "the effortless surface hides a chain of fragile handoffs",
            "the tool only matters if the human workflow around it changes",
            "one manual step quietly cancels the promised speed",
        ),
        "avoid": (
            "generic glowing brain", "binary rain wallpaper", "floating blue holograms",
            "fake dashboards with invented numbers", "robot hands shaking",
        ),
        "audience": "builders, operators and technology-curious professionals",
        "register": "clear, precise, quietly futuristic",
        "sound": "tight UI ticks, soft sub pulse, short whoosh on state changes",
        "arc": ("wonder", "friction", "mechanism", "evidence", "reveal", "possibility"),
        "energy": "kinetic",
        "cut_seconds": 1.15,
    },
    "science_space": {
        "label": "science and discovery",
        "pattern": (
            r"\b(?:science|scientific|physics|chemistry|quantum|space|universe|planet|"
            r"planets|star|stars|galaxy|orbit|gravity|light|energy|climate|ocean|"
            r"weather|volcano|earthquake|magnetism|atom|molecule|experiment|discovery|"
            r"telescope|nasa|isro|rocket|satellite|ecosystem)\b"
        ),
        "anchors": (
            "scale comparison: human beside the phenomenon", "clean orbit or field-line diagram",
            "single experiment in motion", "macro texture of the natural material",
            "before/after measurement", "night-sky or horizon wide shot",
        ),
        "metaphors": (
            "the phenomenon as a clockwork with one decisive gear",
            "scale as a staircase: each step changes what the viewer thought was big",
            "energy as water moving between visible reservoirs",
            "the universe as a room where light is the only witness",
        ),
        "assumptions": (
            "space is mostly empty and quiet", "bigger always means stronger",
            "the textbook picture is what it really looks like",
        ),
        "tensions": (
            "the calm picture hides forces large enough to bend everything around them",
            "the smallest detail decides whether the whole system holds",
            "what looks empty is actually where the rules are written",
        ),
        "avoid": (
            "random stock astronaut", "purple nebula wallpaper with no link to the claim",
            "exploding lab glassware", "unlabelled equations",
        ),
        "audience": "curious minds who want proof without jargon",
        "register": "awe, precision, patient reveal",
        "sound": "wide ambient bed, soft impacts on scale shifts, clean silence before the reveal",
        "arc": ("wonder", "question", "hypothesis", "evidence", "reveal", "perspective"),
        "energy": "measured",
        "cut_seconds": 1.7,
    },
    "biology_health": {
        "label": "body and living systems",
        "pattern": (
            r"\b(?:biology|body|human|brain|heart|cell|cells|dna|gene|evolution|"
            r"plant|plants|tree|forest|animal|animals|bird|insect|medicine|health|"
            r"sleep|nutrition|food|diet|exercise|muscle|immune|virus|bacteria|"
            r"doctor|hospital|mental health|stress|habit|cat|cats|dog|dogs|pet|pets|"
            r"purr|heartbeat|breathing|digestion|metabolism|skin|bones?)\b"
        ),
        "anchors": (
            "macro view of the living texture", "cross-section of the system",
            "one continuous process shown step by step", "daily-life scale comparison",
            "hands or face in natural light", "growth cycle time-lapse",
        ),
        "metaphors": (
            "the body as a city with traffic, gates and night shifts",
            "a living system as a garden: conditions matter more than commands",
            "the cell as a workshop where every signal is a work order",
            "health as a balance scale that moves one small weight at a time",
        ),
        "assumptions": (
            "one miracle fix can override the whole system",
            "the symptom is the problem", "the body works like a simple machine",
        ),
        "tensions": (
            "the everyday feeling comes from millions of tiny negotiations happening unseen",
            "the smallest habit lands on the whole system", "what helps in the short term can cost later",
        ),
        "avoid": (
            "cartoon germs with faces", "fear-based hospital imagery",
            "fake medical scans", "generic wellness stock smiles",
        ),
        "audience": "people who want practical understanding of their own body",
        "register": "warm, intimate, precise",
        "sound": "organic low pulse, soft breath-like swells, delicate clicks",
        "arc": ("curiosity", "intimacy", "mechanism", "revelation", "awe", "care"),
        "energy": "measured",
        "cut_seconds": 1.6,
    },
    "history_culture": {
        "label": "history and culture",
        "pattern": (
            r"\b(?:history|historical|ancient|empire|dynasty|king|queen|war|revolution|"
            r"independence|civilization|culture|tradition|festival|religion|myth|"
            r"mythology|archive|museum|heritage|monument|art|artist|music|literature|"
            r"language|cinema|architecture|colonial|medieval)\b"
        ),
        "anchors": (
            "archival photograph with crop marks", "map with one moving route",
            "artifact close-up", "timeline strip with dates", "portrait in available light",
            "contrast of then and now",
        ),
        "metaphors": (
            "history as a letter opened centuries later",
            "a turning point as a hinge: one push moves the whole door",
            "culture as a river with layers of sediment", "the archive as a room where evidence speaks",
        ),
        "assumptions": (
            "the winners' version is the whole story", "history moves in straight lines",
            "the past is distant and unrelated to now",
        ),
        "tensions": (
            "the detail left out of the headline is the one that changes the meaning",
            "a single ordinary choice echoed far beyond its moment",
            "the artifact survives, but the argument around it never stops",
        ),
        "avoid": (
            "tasteless war reenactment", "random vintage filter over unrelated footage",
            "static textbook pages", "uncited dates presented as fact",
        ),
        "audience": "viewers who love context and a story behind the fact",
        "register": "reflective, vivid, grounded in evidence",
        "sound": "room-tone hum, paper and stone textures, restrained piano or drone",
        "arc": ("intrigue", "context", "conflict", "turning point", "consequence", "meaning"),
        "energy": "measured",
        "cut_seconds": 1.65,
    },
    "travel_place": {
        "label": "place and journey",
        "pattern": (
            r"\b(?:travel|trip|journey|destination|city|town|village|street|country|"
            r"island|beach|mountain|river|desert|forest|hotel|restaurant|food|cuisine|"
            r"market|monsoon|sunset|road|train|flight|backpack|itinerary)\b"
        ),
        "anchors": (
            "street-level wide shot with local movement", "doorway or window framing",
            "hands preparing local food", "map route between two real places",
            "texture of stone, water or fabric", "train window or road perspective",
        ),
        "metaphors": (
            "the journey as a series of doorways, each changing the light",
            "a city as a living body with streets for arteries",
            "travel as a conversation between the map and the senses",
            "the route as a sentence: every stop is punctuation",
        ),
        "assumptions": (
            "a place is its postcard", "the fastest route sees the most",
            "the landmark is the whole experience",
        ),
        "tensions": (
            "the famous frame is one street away from the life that explains it",
            "the itinerary promises coverage while the place rewards attention",
            "what looks ordinary on arrival becomes the memory that stays",
        ),
        "avoid": (
            "generic drone flyovers disconnected from the place", "tourist clichés",
            "fake map pins", "unattributed luxury-resort gloss",
        ),
        "audience": "curious travellers and people who want to feel a place",
        "register": "sensory, unhurried, immersive",
        "sound": "location-flavoured ambience, soft percussion, breath between scenes",
        "arc": ("wanderlust", "arrival", "immersion", "surprise", "connection", "afterglow"),
        "energy": "steady",
        "cut_seconds": 1.9,
    },
    "sport_performance": {
        "label": "performance and competition",
        "pattern": (
            r"\b(?:sport|sports|race|racing|f1|formula (?:one|1)|motorsport|pit stop|"
            r"tyre|tire|driver|football|cricket|tennis|athlete|training|fitness|"
            r"olympic|match|tournament|championship|coach|team|record|lap|sprint|goal)\b"
        ),
        "anchors": (
            "split-second mechanical close-up", "body or machine under pressure",
            "trackside timing graphic", "pit crew choreography",
            "slow-motion release", "before/after split of technique",
        ),
        "metaphors": (
            "performance as a bridge built in the half-second before impact",
            "the team as a single machine with many hands",
            "pressure as a narrowing track: every decision tightens the line",
            "training as compounding deposits into a small account",
        ),
        "assumptions": (
            "speed is only about raw power", "one star carries the whole result",
            "the visible moment is where the win was decided",
        ),
        "tensions": (
            "the crowd sees the finish; the result was decided long before it",
            "a tenth of a second is built from a hundred quiet preparations",
            "one smooth motion depends on everyone around it being exactly on time",
        ),
        "avoid": (
            "generic gym stock footage", "unlicensed team logos", "fake medals or scoreboards",
            "slow motion without a purpose",
        ),
        "audience": "fans of competition and people who love craft under pressure",
        "register": "electric, physical, precise",
        "sound": "punchy percussion, sharp mechanical accents, a breath before the release",
        "arc": ("anticipation", "pressure", "split-second", "execution", "release", "triumph"),
        "energy": "urgent",
        "cut_seconds": 1.0,
    },
    "business_craft": {
        "label": "business and craft",
        "pattern": (
            r"\b(?:business|startup|founder|entrepreneur|company|brand|customer|"
            r"customer|marketing|sales|strategy|growth|pricing|product|service|"
            r"team|leadership|management|supply chain|factory|craft|craftsman|"
            r"workshop|manufactur|logistics|shipping|port|cargo|process|workflow)\b"
        ),
        "anchors": (
            "workbench or workshop close-up", "one process step under the hands",
            "before/after of the customer experience", "simple system map",
            "real material changing shape", "person making one decisive choice",
        ),
        "metaphors": (
            "the business as a workshop where every finished object tells you how it was made",
            "a process as a relay: the slowest hand sets the pace",
            "a craftsperson as an editor: removing until only the necessary remains",
            "a port as a heartbeat: arrivals and departures keep the whole body alive",
        ),
        "assumptions": (
            "the best product sells itself", "busyness equals progress",
            "the customer sees the org chart",
        ),
        "tensions": (
            "the polished result hides the unglamorous step that makes it reliable",
            "what feels efficient internally can be friction outside",
            "one clear trade-off separates a lucky moment from a repeatable craft",
        ),
        "avoid": (
            "empty boardroom handshakes", "generic upward arrow", "fake revenue charts",
            "stock handshake close-ups",
        ),
        "audience": "operators, founders and professionals who value how things actually get made",
        "register": "grounded, observant, quietly confident",
        "sound": "tactile work sounds, warm low pulse, clean transitional clicks",
        "arc": ("friction", "recognition", "turn", "mechanism", "proof", "resolve"),
        "energy": "steady",
        "cut_seconds": 1.5,
    },
    "design_creative": {
        "label": "design and visual culture",
        "pattern": (
            r"\b(?:design|designer|typography|type|colour|color|palette|layout|"
            r"branding|logo|illustration|photography|architecture|interior|fashion|"
            r"texture|pattern|motion|animation|graphic|print|editorial|poster|craft)\b"
        ),
        "anchors": (
            "grid with one deliberate exception", "swatch and material study",
            "type specimen in motion", "before/after composition",
            "macro paper or ink texture", "split of two design choices",
        ),
        "metaphors": (
            "design as a conversation between order and surprise",
            "a grid as a stage: the exception is the performance",
            "colour as temperature: every shift changes the emotional reading",
            "type as architecture for the voice",
        ),
        "assumptions": (
            "good design is decoration", "more elements means more value",
            "the first version is the idea",
        ),
        "tensions": (
            "every removed element makes the remaining choice louder",
            "the grid is only felt when one thing is allowed to break it",
            "what looks effortless is the result of repeated subtraction",
        ),
        "avoid": (
            "random colour splashes", "unreadable thin type over busy imagery",
            "generic moodboard collage", "borrowed logo shapes",
        ),
        "audience": "visual thinkers and people who notice craft",
        "register": "playful, exacting, tactile",
        "sound": "paper, ink and soft mechanical ticks, light rhythmic bed",
        "arc": ("provocation", "curiosity", "tension", "choice", "delight", "clarity"),
        "energy": "kinetic",
        "cut_seconds": 1.3,
    },
    "human_story": {
        "label": "human story",
        "pattern": (
            r"\b(?:story|true story|life|person|people|family|mother|father|friend|"
            r"child|woman|man|hero|journey|struggle|dream|fear|hope|love|loss|"
            r"courage|memory|home|biography|profile|portrait|character|founder)\b"
        ),
        "anchors": (
            "portrait in natural light", "hands doing the work",
            "one object that carries memory", "doorway or window threshold",
            "empty space where a person used to stand", "small gesture, held",
        ),
        "metaphors": (
            "a life as a room: one door opens, and every object changes meaning",
            "courage as a small step repeated in the dark",
            "memory as light falling through an old window",
            "the turning point as a letter finally sent",
        ),
        "assumptions": (
            "a big life is the only one worth telling", "the loudest moment is the real story",
            "the ending explains the person",
        ),
        "tensions": (
            "the smallest ordinary detail carries the whole stake",
            "the moment that looked like an ending became the decision",
            "what stayed unsaid shaped the room more than any speech",
        ),
        "avoid": (
            "melodramatic slow-motion rain", "generic stock families",
            "invented quotes or fake tears", "poverty or struggle as decoration",
        ),
        "audience": "viewers who stay for feeling, specificity and a real turn",
        "register": "intimate, specific, unsentimental",
        "sound": "single instrument or room tone, breath-length pauses, one restrained accent",
        "arc": ("curiosity", "empathy", "tension", "turn", "insight", "meaning"),
        "energy": "gentle",
        "cut_seconds": 1.9,
    },
    "everyday_mechanism": {
        "label": "how everyday things work",
        "pattern": (
            r"\b(?:how|works|working|mechanism|inside|behind|why|process|system|"
            r"machine|tool|device|engine|bridge|building|city|traffic|water|electricity|"
            r"internet|memory|habit|routine|everyday|life)\b"
        ),
        "anchors": (
            "cutaway of the everyday object", "three-step mechanism in motion",
            "recognisable real-world context shot", "one moving part isolated",
            "cause-and-effect chain", "scale comparison to the human body",
        ),
        "metaphors": (
            "the mechanism as a relay of small causes",
            "the system as plumbing: pressure finds the narrowest path",
            "the everyday object as a clock with one hidden spring",
            "cause and effect as a row of falling dominoes",
        ),
        "assumptions": (
            "the result happens automatically", "the visible part does all the work",
            "there is only one cause",
        ),
        "tensions": (
            "the thing you use every day hides a chain of tiny decisions",
            "one overlooked step explains why the obvious fix fails",
            "the result feels instant, but the mechanism is a sequence",
        ),
        "avoid": (
            "generic gears turning", "random stock footage of the object",
            "unlabelled arrows", "invented statistics",
        ),
        "audience": "curious viewers who love the hidden logic of ordinary things",
        "register": "clear, curious, satisfying",
        "sound": "clean mechanical ticks, soft pulse, small reveal hits",
        "arc": ("recognition", "question", "mechanism", "proof", "clarity", "wonder"),
        "energy": "steady",
        "cut_seconds": 1.4,
    },
}

_TOPIC_TO_DOMAINS = {
    "market_update": ("finance_markets", "everyday_mechanism"),
    "commercial": ("business_craft", "design_creative", "technology_ai"),
    "explainer": ("everyday_mechanism", "science_space", "technology_ai", "finance_markets"),
    "travel": ("travel_place", "history_culture", "human_story"),
    "story": ("human_story", "history_culture", "business_craft"),
    "technology": ("technology_ai", "science_space", "design_creative"),
    "general": ("everyday_mechanism", "design_creative", "human_story"),
}

_DOMAIN_TO_ENERGY = {
    "market_update": "urgent",
    "commercial": "kinetic",
    "explainer": "steady",
    "travel": "measured",
    "story": "gentle",
    "technology": "kinetic",
    "general": "steady",
}


def _digest(text: str) -> int:
    return int(hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:12], 16)


def _clean_source(text: str) -> str:
    source = str(text or "").strip()
    source = re.sub(r"(?<!\S)--[a-z][\w-]*(?:=\S+)?", " ", source, flags=re.I)
    source = _SCRIPT_HEAD.sub(" ", source)
    source = re.sub(r"\s+", " ", source)
    return source.strip()


def _extract_subject(text: str, topic_kind: str) -> str:
    clean = _clean_source(text)
    if not clean:
        return "an untitled idea"
    explicit = re.search(
        r"\b(?:about|on|explaining|explains|explain|covering|cover(?:s|ing)?|around)\s+"
        r"(.{3,100}?)(?=(?:\s+in\s+\d+\s*(?:s|sec|seconds?|min|minutes?)\b)|[.!?;]|$)",
        clean,
        re.I,
    )
    candidate = explicit.group(1).strip() if explicit else clean
    if not explicit:
        candidate = _COMMAND_PREFIX.sub("", candidate, count=1).strip()
        # "how X works" is already a strong subject; keep the whole clause.
        candidate = re.split(
            r"\b(?:for|with|using)\s+(?:a\s+|an\s+|the\s+)?(?:beginners?|traders?|"
            r"students?|newbies|instagram|reels?|shorts?|audience)\b",
            candidate,
            maxsplit=1,
            flags=re.I,
        )[0]
    candidate = _FILLER_TAIL.sub("", candidate).strip(" ,:;-–—")
    candidate = _TRAILING_STYLE.sub("", candidate).strip(" ,:;-–—")
    candidate = re.sub(r"^(?:a|an|the)\s+", "", candidate, flags=re.I).strip()
    candidate = re.sub(r"\s+", " ", candidate)
    if len(candidate) > 84:
        candidate = candidate[:81].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    if not candidate:
        return {
            "market_update": "today's market move",
            "commercial": "the product's core promise",
            "explainer": "how the idea works",
            "travel": "a place worth seeing",
            "story": "a human turning point",
            "technology": "the technology behind the change",
        }.get(topic_kind, "an untitled idea")
    if candidate.islower() and len(candidate.split()) <= 8:
        # Keep acronyms/proper nouns intact but give normal sentences a capital.
        words = candidate.split()
        if words and not re.search(r"[A-Z]{2,}", words[0]):
            candidate = " ".join([candidate[0].upper() + candidate[1:]] + [])
    return candidate


def _title_case_subject(subject: str) -> str:
    text = subject.strip()
    if not text:
        return "this subject"
    if re.match(r"(?i)^(how|why|what|when|where|who|can|does|is|are)\b", text):
        return text[0].lower() + text[1:] if text else text
    return text[0].upper() + text[1:]


def _keyword_tokens(text: str, limit: int = 14) -> list[str]:
    seen: set[str] = set()
    words: list[str] = []
    for word in re.findall(r"[A-Za-z][A-Za-z0-9'’-]{2,}|[\u0900-\u097f]{3,}", text):
        key = word.casefold().strip("'’-")
        if len(key) < 3 or key in _STOPWORDS or key in seen:
            continue
        seen.add(key)
        words.append(word)
        if len(words) >= limit:
            break
    return words


def _strings(value: Any, limit: int = 8, min_length: int = 18) -> list[str]:
    if isinstance(value, str):
        items: Iterable[Any] = re.split(r"(?<=[.!?])\s+|\n+", value)
    elif isinstance(value, (list, tuple)):
        items = value
    else:
        items = []
    cleaned: list[str] = []
    for item in items:
        if isinstance(item, dict):
            text = item.get("text") or item.get("finding") or item.get("note") or ""
        else:
            text = str(item or "")
        text = re.sub(r"\s+", " ", text).strip(" -*•\t")
        if len(text) < min_length or text in cleaned:
            continue
        cleaned.append(text[:320])
        if len(cleaned) >= limit:
            break
    return cleaned


def _overlap_score(text: str, tokens: set[str]) -> int:
    words = {word.casefold() for word in re.findall(r"[A-Za-z][A-Za-z0-9'-]{2,}", text)}
    return len(words & tokens)


def _research_sentences(research_context: str, subject_tokens: set[str], limit: int = 4) -> list[str]:
    text = re.sub(r"https?://\S+", " ", str(research_context or ""))
    text = re.sub(r"[#*_`>|]+", " ", text)
    sentences = [
        re.sub(r"\s+", " ", part).strip(" -\t")
        for part in re.split(r"(?<=[.!?])\s+|\n+", text)
    ]
    scored: list[tuple[int, int, str]] = []
    seen: set[str] = set()
    for order, sentence in enumerate(sentences):
        if len(sentence) < 35 or len(sentence) > 320:
            continue
        lower = sentence.casefold()
        if lower.startswith(("http", "source", "title", "url", "published")):
            continue
        key = re.sub(r"\W+", " ", lower)[:100]
        if key in seen:
            continue
        score = _overlap_score(sentence, subject_tokens) * 2
        score += sum(1 for cue in ("because", "means", "when", "causes", "leads", "shows", "result", "process", "while", "but") if cue in lower)
        if re.search(r"\d", sentence):
            score += 1
        if score <= 0:
            continue
        seen.add(key)
        scored.append((score, -order, sentence))
    scored.sort(reverse=True)
    return [item[2] for item in scored[:limit]]


def _extract_concrete_terms(text: str) -> list[str]:
    terms: list[str] = []
    for match in re.finditer(
        r"(?:\$|₹|€|£)\s?\d[\d,.]*(?:\s?(?:%|bn|billion|million|trillion|crore|lakh|bps))?"
        r"|\b\d[\d,.]*\s?(?:%|percent|bps|pips?|seconds?|minutes?|hours?|days?|years?|km|kg|metres?|meters?|million|billion|crore)\b",
        text,
        re.I,
    ):
        value = match.group(0).strip()
        if value not in terms:
            terms.append(value)
    return terms[:8]


def _extract_audience(text: str, profile: dict[str, Any]) -> str:
    match = re.search(
        r"\bfor\s+((?:absolute\s+|complete\s+)?(?:beginners?|new\s+\w+|traders?|investors?|"
        r"students?|founders?|developers?|designers?|travellers?|travelers?|fans?|"
        r"professionals?|kids?|children|parents?|coaches?|operators?|marketers?)[\w\s-]{0,40})",
        text,
        re.I,
    )
    if match:
        audience = re.sub(r"\s+", " ", match.group(1)).strip(" ,.;:-")[:70]
        # Drop production tail words after the audience noun phrase.
        audience = re.split(r"\b(?:in|with|using|about|on|for)\b", audience, maxsplit=1)[0].strip()
        if audience:
            return audience
    return str(profile.get("audience") or "curious viewers who want clarity")


def _viewer_question(subject: str, raw: str, profile: dict[str, Any], digest: int) -> str:
    lower = subject.casefold()
    # Only treat a question word as a real question when it opens the brief or a
    # sentence. A declarative like "AI agents are changing software" must not
    # become the nonsense question "Are changing software".
    asked = re.search(
        r"(?:^|[?.!]\s+)((?:how|why|what|when|which|who|can|does|do|is|are)\b[^.!?]{4,90})",
        raw,
        re.I,
    )
    if asked and re.match(r"(?i)^(how|why|what|when|which|who|can|does|do|is|are)\b", asked.group(1).strip()):
        question = asked.group(1).strip(" .,:;-").split(" in ")[0].strip()
        if len(question) <= 88 and question.casefold() not in {"how to make", "what is this"}:
            return question[0].upper() + question[1:] + "?"
    if lower.startswith(("how ", "why ", "what ", "when ", "which ", "who ")):
        question = _title_case_subject(subject).rstrip("?")
        return question[0].upper() + question[1:] + "?"
    templates = (
        "What is really going on inside {subject}?",
        "Why does {subject} work the way it does?",
        "How does {subject} actually work?",
        "What makes {subject} worth understanding?",
    )
    template = templates[digest % len(templates)]
    rendered = template.format(subject=_title_case_subject(subject))
    return rendered[0].upper() + rendered[1:]


def _score_domains(subject: str, brief: str, research: str) -> list[tuple[str, int]]:
    haystack = " ".join([subject, subject, brief[:1800], research[:2200]])
    scores: list[tuple[str, int]] = []
    for key in _DOMAIN_ORDER:
        pattern = DOMAIN_PROFILES[key]["pattern"]
        matches = re.findall(pattern, haystack, flags=re.I)
        scores.append((key, len(matches)))
    best = max(score for _, score in scores)
    if best == 0:
        return []
    return sorted([item for item in scores if item[1] > 0], key=lambda item: (-item[1], _DOMAIN_ORDER.index(item[0])))


def comprehend_topic(
    brief: str,
    *,
    topic_kind: str = "general",
    research_context: str = "",
    insight_brief: dict[str, Any] | None = None,
    input_mode: str = "brief",
    duration_sec: int = 30,
    playbook: dict[str, Any] | None = None,
    seed: str = "",
) -> dict[str, Any]:
    """Return a compact, renderer-usable understanding of the topic."""
    insight = insight_brief if isinstance(insight_brief, dict) else {}
    raw = str(brief or "").strip()
    clean = _clean_source(raw)
    subject = _extract_subject(raw, topic_kind)
    digest = _digest(f"{seed}\0{subject}\0{topic_kind}")
    subject_tokens = {
        word.casefold() for word in _keyword_tokens(f"{subject} {clean}") if len(word) > 2
    }

    scored = _score_domains(subject, clean, str(research_context or ""))
    if scored:
        primary = scored[0][0]
        secondary = scored[1][0] if len(scored) > 1 else ""
    else:
        fallback = _TOPIC_TO_DOMAINS.get(topic_kind, _TOPIC_TO_DOMAINS["general"])
        primary, secondary = fallback[0], (fallback[1] if len(fallback) > 1 else "")
    profile = DOMAIN_PROFILES[primary]
    secondary_profile = DOMAIN_PROFILES.get(secondary, {})

    audience = _extract_audience(clean, profile)
    viewer_question = _viewer_question(subject, clean, profile, digest)
    pick = lambda values, offset=0: values[(digest + offset) % len(values)]  # noqa: E731
    assumption = pick(profile["assumptions"])
    tension = pick(profile["tensions"])
    metaphor = pick(profile["metaphors"])
    angle_options = _strings(insight.get("hookAngles"), limit=4, min_length=12)
    if not angle_options:
        angle_options = [
            f"Open on the moment that makes {subject} feel counter-intuitive, then earn the explanation with one concrete proof object.",
            f"Start with the cost of misunderstanding {subject}; reveal the mechanism before offering the takeaway.",
            f"Show {subject} through one specific human-scale decision, then widen to the system behind it.",
        ]
    creative_angle = angle_options[digest % len(angle_options)]
    # Avoid reusing the same hook angle verbatim between consecutive seeds.
    if len(angle_options) > 1 and seed:
        creative_angle = angle_options[(digest // 7) % len(angle_options)]

    findings = _strings(insight.get("keyFindings"), limit=4)
    mechanism = _strings(insight.get("mechanismNotes"), limit=3)
    risks = _strings(insight.get("riskNotes"), limit=3)
    context_sentences = _research_sentences(research_context, subject_tokens, limit=4)
    if not findings:
        findings = context_sentences[:4]
    elif context_sentences:
        for sentence in context_sentences:
            if sentence not in findings:
                findings.append(sentence)
            if len(findings) >= 4:
                break

    research_motifs = _strings(insight.get("visualMotifs"), limit=6, min_length=2)
    anchors = list(profile["anchors"])
    for motif in research_motifs:
        motif = motif.strip()
        if 2 <= len(motif) <= 60 and motif not in anchors:
            anchors.append(motif)
    # Prefer concrete nouns the writer actually used when they are filmable.
    brief_terms = _keyword_tokens(subject, limit=5)
    motifs = anchors[:10]
    concrete_terms = _extract_concrete_terms(f"{clean}\n{research_context[:1200]}")

    evidence_mode = (
        "researched" if findings and str(research_context or "").strip()
        else "script" if input_mode == "script"
        else "conceptual"
    )
    confidence = str(insight.get("confidence") or ("supplied-script" if evidence_mode == "script" else "unverified"))
    narrative_beats: list[dict[str, str]] = []
    source_beats = (playbook or {}).get("beats") if isinstance(playbook, dict) else None
    if isinstance(source_beats, list) and source_beats:
        for item in source_beats[:8]:
            if not isinstance(item, dict):
                continue
            role = str(item.get("role") or item.get("storyRole") or "beat").replace("_", " ").strip()
            visual = str(item.get("visual") or item.get("purpose") or item.get("intent") or "").strip()
            narrative_beats.append({"role": role, "intent": visual or f"advance the {role} beat with one concrete visual"})
    if not narrative_beats:
        arc = list(profile["arc"])
        roles = ("hook", "context", "mechanism", "proof", "turn", "resolution")
        for index, role in enumerate(roles):
            narrative_beats.append({
                "role": role,
                "intent": f"{arc[index % len(arc)]}: one specific, visible idea that moves the viewer question forward",
            })

    arc = list(profile["arc"])
    if secondary_profile.get("arc") and digest % 3 == 0:
        # A subtle blend keeps related topics from sharing the same emotional shape.
        other = list(secondary_profile["arc"])
        arc = [arc[0], other[1], arc[2], other[3], arc[4], arc[5]]

    energy = str(profile.get("energy") or "steady")
    if topic_kind == "market_update":
        energy = "urgent"
    elif topic_kind == "story":
        energy = "gentle"
    elif topic_kind == "commercial":
        energy = "kinetic"
    cut_seconds = float(profile.get("cut_seconds") or 1.4)
    if duration_sec and duration_sec <= 20:
        cut_seconds = max(0.9, cut_seconds * 0.82)
    elif duration_sec and duration_sec >= 60:
        cut_seconds = min(2.4, cut_seconds * 1.12)

    thesis_subject = _title_case_subject(subject)
    thesis = (
        f"{thesis_subject[0].upper() + thesis_subject[1:]} is not really about {assumption}; "
        f"it is {metaphor}. Make the viewer feel the tension — {tension} — "
        f"and resolve the opening question with visible proof, not adjectives."
    )
    keywords = _keyword_tokens(f"{subject} {clean}", limit=12)
    comprehension_score = min(
        100,
        26
        + (18 if scored else 0)
        + min(20, len(keywords) * 2)
        + (18 if findings else 0)
        + min(12, len(anchors))
        + (6 if creative_angle else 0),
    )
    tone = str(profile.get("register") or "clear and cinematic")
    avoid = list(dict.fromkeys([
        *profile.get("avoid", ()),
        "dark glass cards with coloured left borders",
        "the same lower-third template as the previous reel",
        "unlabelled decorative charts",
    ]))
    brief_out = {
        "schemaVersion": 2,
        "subject": subject,
        "topicKind": topic_kind,
        "inputMode": input_mode,
        "viewerQuestion": viewer_question,
        "audience": audience,
        "primaryDomain": primary,
        "secondaryDomain": secondary,
        "domainLabel": profile.get("label", primary.replace("_", " ")),
        "domains": [name for name, score in scored[:3]] or [primary],
        "keywords": keywords,
        "concreteTerms": concrete_terms,
        "visualMetaphors": list(profile["metaphors"]),
        "motifs": motifs,
        "assumption": assumption,
        "tension": tension,
        "thesis": thesis,
        "creativeAngle": creative_angle,
        "emotionalArc": arc,
        "narrativeBeats": narrative_beats,
        "evidence": {
            "mode": evidence_mode,
            "confidence": confidence,
            "findings": findings,
            "mechanism": mechanism,
            "risks": risks,
            "sourcesCount": int(insight.get("sourceCount") or 0) if str(insight.get("sourceCount") or "").isdigit() else 0,
            "sourceDomains": _strings(insight.get("sourceDomains"), limit=6, min_length=2),
            "rules": _strings(insight.get("accuracyRules"), limit=5) or [
                "Never invent a statistic, price, quote or source.",
                "Label illustrative diagrams; keep claims supported by supplied or researched context.",
            ],
        },
        "pacing": {
            "energy": energy,
            "cutEverySeconds": round(cut_seconds, 2),
            "arc": "fast-cut" if energy == "urgent" else "kinetic" if energy == "kinetic" else "measured",
            "holdRule": (
                "Hold a proof object long enough to read, then change the frame when the idea changes."
            ),
        },
        "tone": tone,
        "sound": str(profile.get("sound") or "clean rhythmic bed with accents only on meaningful reveals"),
        "clicheAvoid": avoid,
        "comprehensionScore": comprehension_score,
        "seed": str(seed or ""),
    }
    return brief_out


def topic_brief_instruction(topic_brief: dict[str, Any]) -> str:
    """Compact prompt contract for the writer/director models."""
    if not isinstance(topic_brief, dict) or not topic_brief.get("subject"):
        return ""
    evidence = topic_brief.get("evidence") or {}
    beats = topic_brief.get("narrativeBeats") or []
    beat_line = " → ".join(str(item.get("role", "")) for item in beats[:6] if isinstance(item, dict))
    lines = [
        "TOPIC COMPREHENSION (authoritative; do not replace with generic filler):",
        f"- Subject: {topic_brief.get('subject', '')}",
        f"- Viewer question: {topic_brief.get('viewerQuestion', '')}",
        f"- Audience: {topic_brief.get('audience', '')}",
        f"- Domain: {topic_brief.get('domainLabel', '')} | Tone: {topic_brief.get('tone', '')}",
        f"- Assumption to unsettle: {topic_brief.get('assumption', '')}",
        f"- Core tension: {topic_brief.get('tension', '')}",
        f"- Thesis: {topic_brief.get('thesis', '')}",
        f"- Creative angle: {topic_brief.get('creativeAngle', '')}",
        f"- Emotional arc: {' → '.join(str(x) for x in topic_brief.get('emotionalArc', [])[:6])}",
        f"- Concrete visual motifs: {', '.join(str(x) for x in topic_brief.get('motifs', [])[:8])}",
        f"- Sound direction: {topic_brief.get('sound', '')}",
        f"- Beat plan: {beat_line}",
    ]
    findings = [str(item) for item in evidence.get("findings", []) if str(item).strip()]
    if findings:
        lines.append("- Grounded evidence notes (use only these specifics; never invent values): " + " | ".join(findings[:3]))
    else:
        lines.append("- No external evidence was attached: keep specifics general and label illustrative diagrams. Never invent numbers, quotes or sources.")
    avoid = [str(item) for item in topic_brief.get("clicheAvoid", [])[:4]]
    if avoid:
        lines.append("- Avoid clichés: " + "; ".join(avoid))
    return "\n".join(lines)


__all__ = ["DOMAIN_PROFILES", "comprehend_topic", "topic_brief_instruction"]
