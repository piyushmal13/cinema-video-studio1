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
    # Relative pronouns and helper words never belong in a subject phrase. Left
    # in, they produced titles such as "Lighthouse Keepers Who | Studio Film".
    "who", "whom", "whose", "which", "that", "this", "these", "those", "it",
    "its", "they", "their", "them", "we", "our", "you", "your", "his", "her",
    "he", "she", "i", "me", "my", "us", "be", "been", "being", "is", "are",
    "was", "were", "has", "have", "had", "will", "would", "can", "could",
    "should", "may", "might", "must", "do", "does", "did", "before", "after",
    "while", "when", "where", "from", "into", "over", "under", "through",
    "against", "because", "also", "only", "more", "most", "very", "just",
    "then", "than", "so", "if", "not", "no", "use", "using", "used",
    "a", "an", "and", "the", "for", "to", "of", "in", "on", "with", "about",
    "make", "create", "build", "generate", "produce", "video", "reel", "film",
    "short", "vertical", "landscape", "aaj", "abhi", "pane", "hisab", "se",
    "pura", "accha", "achha", "banao", "bana", "kar", "karo", "please",
    "how", "what", "why", "when", "explain", "samjhao", "ko", "ka", "ke",
    "ki", "is", "ye", "yeh", "hai", "aur", "par", "works", "work",
    "premium", "cinematic", "cinema", "hindi", "hinglish", "english", "explainer", "studio", "production",
    "professional", "high", "quality", "realistic", "realism", "ultra", "hd",
    "4k", "8k", "second", "seconds", "minute", "minutes", "sec", "resolution",
    "viral", "trending", "aesthetic", "luxury", "dramatic",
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


def _subject_tokens(brief: str, limit: int = 2) -> list[str]:
    tokens = [
        word for word in re.findall(r"[\w]+", brief, flags=re.UNICODE)
        if word.casefold() not in _IGNORED and len(word) > 1 and not word.isdigit()
    ]
    return tokens[:limit] or ["the", "requested", "subject"]


# Neutral referents for mentions after the first two. A writer names the subject
# once or twice and then says "the work", not the same label six times. Repeating
# the label also failed the studio's own narration quality gate, which rejected
# the fallback script and stopped the whole production.
_ALIASES = ("the subject", "this process", "the work", "the material", "this detail")


def _neutralise_repeats(narration: str, topic: str, keep: int = 2) -> str:
    """Limit how often the exact subject phrase appears in the narration."""
    if not topic.strip():
        return narration
    pattern = re.compile(
        r"\b" + r"\s+".join(re.escape(word) for word in topic.split()) + r"\b",
        re.IGNORECASE,
    )
    seen = 0

    def replace(match: "re.Match[str]") -> str:
        nonlocal seen
        seen += 1
        if seen <= keep:
            return match.group(0)
        alias = _ALIASES[(seen - keep - 1) % len(_ALIASES)]
        start = match.start()
        at_sentence_start = start == 0 or narration[:start].rstrip().endswith((".", "!", "?"))
        return alias[0].upper() + alias[1:] if at_sentence_start else alias

    return pattern.sub(replace, narration)


def _fit_narration_parts(parts: list[str], max_words: int) -> list[str]:
    """Keep fallback voiceover inside the requested runtime word budget.

    Preserve the opening and the closing caveat, then include as many ordered
    middle beats as fit. Never cut a sentence in half to meet the budget.
    """
    if not parts or max_words <= 0:
        return parts
    if sum(len(part.split()) for part in parts) <= max_words:
        return parts
    if len(parts) == 1:
        return parts if len(parts[0].split()) <= max_words else []

    first, last = parts[0], parts[-1]
    first_words = len(first.split())
    last_words = len(last.split())
    if first_words + last_words > max_words:
        return [first] if first_words <= max_words else []

    remaining = max_words - first_words - last_words
    middle: list[str] = []
    for part in parts[1:-1]:
        count = len(part.split())
        if count > remaining:
            break
        middle.append(part)
        remaining -= count
    return [first, *middle, last]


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



def _market_narration(
    subject: list[str], is_hinglish: bool, variation_key: str = ""
) -> list[str]:
    """Write a useful evergreen market explainer when live research is unavailable."""
    terms = {word.casefold() for word in subject}
    variant = _digest_int(variation_key, "market-intro") % 4
    if "gold" in terms:
        if is_hinglish:
            openings = [
                "Aaj ka market brief gold market ke structure par focused hai; yeh live quote ya direction call nahi, instrument ko sahi tarah samajhne ka framework hai.",
                "Aaj ka market brief ek clear instrument-check se shuru hota hai; price guess karne se pehle quote aur data source pehchanein.",
                "Aaj ka market brief gold ke spot, futures aur ETF exposure ko alag rakhta hai; teeno ko ek hi price na samjhein.",
                "Aaj ka market brief kisi directional call se pehle contract, benchmark aur timeframe ka farq samjhata hai.",
            ]
            return [
                openings[variant],
                "Chart kholne se pehle instrument identify karein: XAU/USD spot, COMEX futures aur gold ETF alag exposures hain; inke prices ko ek jaisa mat samjhein.",
                "Gold khud coupon ya yield nahi deta, isliye US real yields ka badlav uski opportunity cost ko affect kar sakta hai. Yeh ek factor hai, one-way forecast nahi.",
                "Demand ke channels alag hain: jewellery, investment products, central-bank purchases aur safe-haven positioning. In sabka timing aur behaviour ek jaisa nahi hota.",
                "Kisi headline ko price move ka reason bolne se pehle publication time ko quote timestamp se match karein. Actual release ko consensus aur previous reading ke saath compare karein.",
                "Trading session, spread aur liquidity bhi check karein. Thin market mein move exaggerated dikh sakta hai, aur delayed feed se do screens par alag price aa sakta hai.",
                "Spot quote ko futures contract month aur settlement rules se alag rakhein; ticker similar ho sakta hai lekin product same nahi hota.",
                "Verified live feed na ho toh current price, target ya bullish-bearish direction claim nahi karna chahiye. Yeh explanation market structure ke liye hai, personalized trade signal nahi.",
                "Independent sources se quote cross-check karein, phir daily chart aur intraday movement ko alag timeframes par padhein.",
                "Upcoming calendar events ko mark karein, taaki scheduled volatility ko unexpected news samajhne ki galti na ho.",
            ]
        openings = [
            "This market brief explains how to read gold; it is not a live quote or a forecast of the next move.",
            "Gold analysis starts with the instrument being quoted, not a prediction about the next candle.",
            "A careful gold-market read separates the product, the benchmark and the evidence before discussing direction.",
            "The first question in gold analysis is what is being priced: spot metal, a futures contract or an investment product.",
        ]
        return [
            openings[variant],
            "Identify the instrument before opening a chart: XAU/USD spot, COMEX futures and a gold ETF are different exposures, not interchangeable prices.",
            "Gold pays no coupon or yield of its own, so changes in US real yields can alter its opportunity cost. That is one pressure point, not a one-factor forecast.",
            "Demand comes through several channels: jewellery, investment products, central-bank purchases and defensive positioning. Their timing and behaviour are not the same.",
            "Before linking a headline to a price move, match its publication time with the quote timestamp, then compare the actual release with consensus and the previous reading.",
            "Check the trading session, spread and liquidity too. Thin conditions can exaggerate a move, while a delayed feed can make two screens disagree.",
            "Keep spot pricing separate from the futures contract month and settlement rules; similar-looking tickers do not guarantee the same instrument.",
            "Without a verified live feed, do not invent a current price, target or bullish or bearish call. This is a market-structure explainer, not a trade signal.",
            "Cross-check the quote with an independent source, then read the daily context separately from intraday movement.",
            "Mark scheduled calendar events so that expected volatility is not mistaken for an unexpected catalyst.",
        ]

    if (
        terms.intersection({"forex", "currency", "currencies", "fx"})
        and terms.intersection({"spread", "spreads", "bid", "ask", "execution"})
    ):
        if is_hinglish:
            return [
                "Bid woh quote hai jahan buyers kharidte hain; ask woh quote hai jahan sellers bechte hain.",
                "Spread ask aur bid ka farq hai. Buy ask par, sell bid par hoti hai, isliye gap execution cost banata hai.",
                "Active session mein liquidity zyada ho toh spread aksar tight hota hai; thin market ya news ke waqt widen ho sakta hai.",
                "Mid-price chart yeh cost nahi dikhata. Broker ka quote, commission aur slippage check karein; spread direction predict nahi karta.",
            ]
        return [
            "The bid is the price buyers offer; the ask is the price sellers want.",
            "The spread is ask minus bid. Buying at the ask and selling at the bid means crossing that gap.",
            "In liquid sessions it is often tighter; thin markets and news can widen it. Conditions vary by pair and broker.",
            "A mid-price chart hides this cost. Check the quote, commission and slippage; the spread does not predict direction.",
        ]

    if terms.intersection({"forex", "currency", "currencies", "fx"}):
        if is_hinglish:
            openings = [
                "Forex ko samajhne ke liye pehle base currency aur quote currency identify karein; pair ka rate isi relationship ko dikhata hai.",
                "Currency pair mein pehla naam base aur doosra quote hota hai; price ka matlab isi order se nikalta hai.",
                "Aaj ka FX explainer pair convention se shuru hota hai: base currency ek unit hoti hai aur quote currency uski cost.",
                "Forex chart ko interpret karne se pehle pair ka order padhein, warna move ka meaning ulta samajh aa sakta hai.",
            ]
            return [
                openings[variant],
                "Central-bank expectations, inflation data aur bond yields exchange rates ko influence kar sakte hain, lekin ek headline se poora move explain nahi hota.",
                "Interest-rate difference important context hai, par policy path, market positioning aur risk sentiment bhi saath mein kaam karte hain.",
                "Economic release ko timestamp, actual reading, consensus aur previous reading ke saath verify karein; revision bhi interpretation badal sakta hai.",
                "London, New York aur Asia sessions mein liquidity aur spreads alag ho sakte hain. Session overlap ke waqt activity badhne ka matlab guaranteed direction nahi hai.",
                "Bid, ask aur spread ko dekhe bina sirf mid-price par decision lena execution cost ko chhupa sakta hai.",
                "Spot quote, futures contract aur broker CFD ko ek instrument na samjhein; trading hours aur contract conditions alag ho sakti hain.",
                "Live feed verify na ho toh exact exchange rate ya buy-sell call mat banayein. Is brief ka focus pair convention aur market drivers samjhana hai.",
                "Independent quotes compare karein aur daily trend ko intraday volatility se alag rakhein.",
                "Agle catalyst ko economic calendar se check karein, phir dekhein ki source aur timing market reaction ko support karte hain ya nahi.",
            ]
        openings = [
            "Read a currency pair by identifying its base and quote currencies; the price states how much quote currency buys one unit of the base.",
            "A currency quote is meaningful only after the base and quote sides of the pair are identified.",
            "The first step in FX analysis is pair convention: one unit of the base currency is priced in the quote currency.",
            "Before reading an FX chart, establish the pair order; reversing it reverses the meaning of the quoted rate.",
        ]
        return [
            openings[variant],
            "Central-bank expectations, inflation releases and bond yields can influence exchange rates, but one headline rarely explains an entire move.",
            "Rate differentials matter, yet policy expectations, positioning and broader risk sentiment operate at the same time.",
            "Verify each economic release against its timestamp, actual reading, consensus and previous figure; revisions can change the interpretation.",
            "Liquidity and spreads differ across the Asia, London and New York sessions. More activity during an overlap does not guarantee direction.",
            "Bid, ask and spread matter: a mid-price alone can hide the execution cost a trader would actually face.",
            "Do not treat spot quotes, futures contracts and broker CFDs as identical instruments; trading hours and contract conditions can differ.",
            "Without a verified feed, do not invent an exchange rate or a buy-or-sell call. This explainer focuses on pair convention and market drivers.",
            "Compare independent quotes and keep the daily trend separate from intraday volatility.",
            "Use the economic calendar to identify the next catalyst, then check whether source and timing support the market explanation.",
        ]

    if terms.intersection({"crypto", "bitcoin", "ethereum", "cryptocurrency", "blockchain"}):
        if is_hinglish:
            openings = [
                "Crypto market ko samajhne se pehle asset aur venue identify karein; ek exchange ka spot quote poore market ka universal price nahi hota.",
                "Crypto chart se pehle yeh check karein ki asset kis venue par aur kis product mein trade ho raha hai.",
                "Aaj ka crypto brief spot market aur leveraged derivatives ko alag rakhne se shuru hota hai.",
                "Digital asset ka ticker poori kahani nahi batata; venue, custody aur contract type bhi pehchanna zaroori hai.",
            ]
            return [
                openings[variant],
                "Spot holdings aur perpetual futures alag products hain. Leverage, funding rate aur liquidation mechanics futures move ko tez kar sakte hain.",
                "Open interest aur funding rate positioning ka context dete hain, lekin inhe akela bullish ya bearish signal nahi samajhna chahiye.",
                "Exchange liquidity, custody, stablecoin rails aur withdrawal conditions execution risk ko affect karte hain; sirf chart dekhna kaafi nahi.",
                "On-chain activity useful evidence ho sakti hai, par wallet labels aur estimated flows ki methodology source ke saath verify karni zaroori hai.",
                "Protocol update ya regulatory headline ko price reaction se jodne se pehle event ka timestamp aur original source check karein.",
                "Spot, futures aur token supply data ko mix na karein; har metric ka unit aur timeframe alag ho sakta hai.",
                "Verified live feed na ho toh current level, target ya guaranteed direction publish na karein. Yeh market mechanics ka explainer hai, trade call nahi.",
                "Independent venues par quote compare karein aur thin liquidity ke waqt price gaps ko dhyan se padhein.",
                "Risk ko samajhne ke liye leverage, custody aur counterparty exposure ko chart ke saath evaluate karein.",
            ]
        openings = [
            "Start by identifying the asset and venue; one exchange's spot quote is not a universal price for the entire crypto market.",
            "A crypto ticker alone does not define the market: venue, product type and custody matter too.",
            "This crypto explainer begins by separating spot exposure from leveraged derivatives.",
            "Before reading a digital-asset chart, identify the asset, exchange and contract being quoted.",
        ]
        return [
            openings[variant],
            "Spot holdings and perpetual futures are different products. Leverage, funding rates and liquidation mechanics can amplify futures moves.",
            "Open interest and funding describe positioning, but neither is a standalone bullish or bearish signal.",
            "Exchange liquidity, custody, stablecoin rails and withdrawal conditions affect execution risk; a chart alone is not enough.",
            "On-chain activity can provide evidence, but wallet labels and estimated flows need a source and a documented methodology.",
            "Before linking a protocol or regulatory headline to price action, verify the event timestamp and the original source.",
            "Keep spot, futures and token-supply data separate; each metric has its own unit and timeframe.",
            "Without a verified live feed, do not publish a current level, target or guaranteed direction. This is a market-mechanics explainer, not a trade call.",
            "Compare quotes across independent venues and treat price gaps carefully when liquidity is thin.",
            "Assess leverage, custody and counterparty exposure alongside the chart rather than after the trade.",
        ]

    if is_hinglish:
        openings = [
            "Sabse pehle instrument aur benchmark identify karein. Spot, futures, ETF aur index ko ek hi price series na samjhein.",
            "Kisi market ka chart dekhne se pehle yeh tay karein ki quote kis instrument aur benchmark ka hai.",
            "Market move ka analysis instrument, source aur timeframe ko alag karke hi shuru hota hai.",
            "Reliable market brief ka pehla step price guess nahi, quote ki identity aur timestamp verify karna hai.",
        ]
        return [
            openings[variant],
            "Quote ka timestamp, source aur active trading session verify karein; delayed feed ko current market update mat present karein.",
            "Dollar, bond yields, policy expectations aur risk appetite ek saath move kar sakte hain. Correlation akela cause prove nahi karta.",
            "Economic release ko actual reading, consensus, previous figure aur release time ke saath compare karein.",
            "Liquidity, spreads, trading hours aur contract specifications execution ko affect karte hain; headline ke saath ye conditions bhi zaroori hain.",
            "Price chart ek observation hai, explanation nahi. Catalyst ka claim tabhi karein jab source aur timing support kare.",
            "Live data unverified ho toh exact level, direction ya trading call avoid karein. Conditional scenarios ko facts se alag label karein.",
            "Do independent vendors ke quotes alag hon toh instrument, currency, venue aur session compare karein; sabse recent-looking number automatically best nahi hota.",
            "Long-term trend aur intraday volatility ko alag timeframes par dekhein, warna ek candle ko broader trend samajhne ka risk rahega.",
            "Ek reliable brief source, timestamp, instrument aur uncertainty ko openly show karta hai.",
        ]
    openings = [
        "Start by identifying the instrument and benchmark. Spot, futures, ETFs and indices should not be treated as one price series.",
        "A market chart is only useful after the quoted instrument and benchmark are clearly identified.",
        "A sound market read begins with the source, instrument and timeframe rather than an immediate directional opinion.",
        "Before explaining a market move, establish what is being quoted and when that information was published.",
    ]
    return [
        openings[variant],
        "Verify the quote timestamp, source and active trading session; a delayed feed must not be presented as a live market update.",
        "The dollar, bond yields, policy expectations and risk appetite can move together. Correlation alone does not prove a cause.",
        "Compare an economic release with its actual reading, consensus, previous figure and publication time.",
        "Liquidity, spreads, trading hours and contract specifications affect execution; those conditions belong beside the headline.",
        "A price chart is an observation, not an explanation. Attribute a catalyst only when source and timing support the claim.",
        "When live data is unverified, avoid exact levels, direction calls and trade signals. Label conditional scenarios separately from facts.",
        "When independent vendors disagree, compare the instrument, currency, venue and session; the newest-looking number is not automatically the best one.",
        "Read longer-term direction and intraday volatility on separate timeframes so one candle is not mistaken for the broader trend.",
        "A useful market brief makes its source, timestamp, instrument and remaining uncertainty visible.",
    ]


def _market_scene_plan(subject: list[str]) -> list[tuple[str, str, str]]:
    terms = {word.casefold() for word in subject}
    if (
        terms.intersection({"forex", "currency", "currencies", "fx"})
        and terms.intersection({"spread", "spreads", "bid", "ask", "execution"})
    ):
        return [
            ("THE BID", "What buyers offer", "forex bid quote interface closeup"),
            ("THE ASK", "What sellers want", "currency ask quote display detail"),
            ("THE SPREAD", "Ask minus bid", "currency pair spread graphic"),
            ("LIQUIDITY", "Conditions can change the gap", "forex session liquidity chart"),
            ("TOTAL COST", "Fees and slippage add up", "order execution cost breakdown"),
            ("CHECK THE QUOTE", "A spread is not a signal", "trader reviewing broker quote"),
        ]
    if "gold" in terms:
        return [
            ("GOLD IN FOCUS", "Identify the instrument", "gold bullion bars vault macro closeup"),
            ("SPOT VS FUTURES", "Three different exposures", "COMEX gold futures trading screen"),
            ("THE RATE CHANNEL", "Dollar and real yields", "US Treasury real yield chart terminal"),
            ("WHO IS BUYING", "Demand has several sources", "central bank gold reserves vault storage"),
            ("CHECK THE RELEASE", "Read the data in context", "economic data release calendar monitor"),
            ("NO PRICE GUESS", "Separate evidence from a call", "gold trader reviewing market data terminal"),
        ]
    if terms.intersection({"forex", "currency", "currencies", "fx"}):
        return [
            ("READ THE PAIR", "Base and quote currency", "currency pair bank trading desk"),
            ("POLICY EXPECTATIONS", "Central banks set the context", "central bank interest rate meeting"),
            ("SESSION LIQUIDITY", "Activity changes by session", "forex liquidity order book terminal"),
            ("DATA RELEASE", "Actual versus consensus", "economic data calendar release screen"),
            ("EXECUTION COST", "Bid ask and spread", "foreign exchange dealer quote board"),
            ("VERIFY THE QUOTE", "Source and timestamp first", "currency index chart analyst desk"),
        ]
    if terms.intersection({"crypto", "bitcoin", "ethereum", "cryptocurrency", "blockchain"}):
        return [
            ("THE VENUE", "One quote is not the whole market", "bitcoin spot exchange order book terminal"),
            ("SPOT VS PERPETUAL", "Different products different risks", "perpetual futures funding rate chart"),
            ("POSITIONING", "Funding and open interest", "crypto derivatives exchange data screen"),
            ("CUSTODY", "Where assets are held", "crypto custody cold wallet hardware"),
            ("ON-CHAIN DATA", "Read the methodology", "blockchain activity data analyst screen"),
            ("CHECK THE SOURCE", "Event timing matters", "crypto exchange liquidity trading desk"),
        ]
    return [
        ("THE INSTRUMENT", "Know what is being quoted", "financial market trading desk monitors"),
        ("THE BENCHMARK", "Use a comparable reference", "government bond yield chart screen"),
        ("THE CATALYST", "Verify the original release", "economic calendar release monitor terminal"),
        ("THE REACTION", "Separate fact from inference", "currency index market data terminal"),
        ("THE CONDITIONS", "Liquidity and execution matter", "fund manager reviewing company reports"),
        ("THE LIMIT", "Do not invent a live level", "global asset allocation office market"),
    ]



_SCRIPT_FILLER = frozenset({
    "ek", "har", "yeh", "ye", "wo", "woh", "aapka", "aapki", "hamari", "mera",
    "mein", "ke", "ki", "ka", "ko", "se", "par", "aur", "bhi", "sirf", "ab",
    "hai", "hain", "tha", "the", "thi", "jaata", "jaate", "jaati", "karta",
    "karti", "karte", "hota", "hoti", "hote", "liye", "saath", "sab", "jo",
    "phir", "pehle", "pehla", "agla", "next", "then", "kadam", "step", "steps",
    "isliye", "yahi", "ek", "do", "ko", "bana", "ban", "milta",
})
_SCRIPT_QUERY_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("pneumatic", "nut"), "pneumatic wheel gun removing wheel nut closeup"),
    (("temperature", "tyre", "ready"), "Formula 1 tyre blanket temperature closeup"),
    (("mechanics", "body", "team"), "Formula 1 mechanics team working closeup"),
    (("magic", "drilled", "system"), "Formula 1 garage mechanics working closeup"),
    (("race", "tenth"), "Formula 1 race car speeding closeup"),
    (("discipline", "tenth", "jeetne"), "wide Formula 1 race start pit lane"),
    (("formula", "pit", "tyre", "tire", "wheel", "gun"), "Formula 1 pit crew tyre change closeup"),
    (("brief", "idea", "direction"), "creative brief storyboard desk closeup"),
    (("storyboard", "scene", "hook", "visual"), "film storyboard director planning desk closeup"),
    (("render", "motion", "colour", "color", "sound", "frame"), "cinema editing timeline monitor closeup"),
    (("quality", "review", "voice", "graphics", "stable"), "video quality review monitor closeup"),
    (("telegram", "send", "message", "smartphone"), "smartphone telegram message closeup hand"),
    (("race", "team", "mechanic", "crew"), "wide Formula 1 pit crew practice garage"),
)


def _script_sentences(script: str) -> list[str]:
    parts = re.split(r"(?<=[.!?।])\s+|\n+", str(script or "").strip())
    return [re.sub(r"\s+", " ", part).strip() for part in parts if part.strip()]


def _partition_script(sentences: list[str], count: int) -> list[list[str]]:
    if len(sentences) <= 1:
        words = sentences[0].split() if sentences else []
        if not words:
            return [[""]]
        chunks = []
        size = max(3, len(words) // max(1, count))
        for start in range(0, len(words), size):
            chunks.append([" ".join(words[start:start + size])])
        return chunks[:count]
    if len(sentences) <= count:
        groups = [[sentence] for sentence in sentences]
        while len(groups) < min(3, count):
            longest = max(range(len(groups)), key=lambda i: len(groups[i][0].split()))
            words = groups[longest][0].split()
            if len(words) < 8:
                break
            middle = len(words) // 2
            groups[longest:longest + 1] = [[" ".join(words[:middle])], [" ".join(words[middle:])]]
        return groups
    if count >= 4 and len(sentences) >= count:
        middle_count = count - 2
        middle = sentences[1:-1]
        groups: list[list[str]] = [[sentences[0]]]
        cursor = 0
        for slot in range(middle_count):
            remaining_sentences = len(middle) - cursor
            remaining_slots = middle_count - slot
            take = max(1, round(remaining_sentences / max(1, remaining_slots)))
            take = min(take, max(1, remaining_sentences - (remaining_slots - 1)))
            groups.append(middle[cursor:cursor + take])
            cursor += take
        groups.append([sentences[-1]])
        return groups
    groups = []
    cursor = 0
    for slot in range(count):
        remaining_sentences = len(sentences) - cursor
        remaining_slots = count - slot
        take = max(1, round(remaining_sentences / max(1, remaining_slots)))
        take = min(take, max(1, remaining_sentences - (remaining_slots - 1)))
        groups.append(sentences[cursor:cursor + take])
        cursor += take
    return groups


def _script_step_phrase(text: str) -> str:
    match = re.search(
        r"\b(?:step|kadam)\s*[:\-–]\s*([A-Za-z0-9][^.!?।]{1,42})",
        text,
        re.I,
    )
    if match:
        return match.group(1).strip()
    match = re.search(r"\b(?:phir|next|then|agla)\s*:\s*([^.!?।]{1,42})", text, re.I)
    if match:
        return match.group(1).strip()
    return ""


_LEADING_EDGE_FILLERS = _SCRIPT_FILLER | {"pehle", "phir", "isliye", "aur", "yahi", "lekin", "toh"}
_TRAILING_EDGE_WORDS = frozenset({
    "aur", "and", "mein", "ke", "ki", "ka", "ko", "se", "par", "of", "to",
    "for", "with", "bhi", "sirf",
})
_AUX_END_WORDS = frozenset({
    "hai", "hain", "tha", "the", "thi", "hota", "hoti", "hote", "karta",
    "karti", "karte", "jaata", "jaati", "jaate", "banati", "banata", "banate",
})
_VERB_MARKERS = frozenset({
    "matter", "matters", "karta", "karti", "karte", "hota", "hoti", "hote",
    "hai", "hain", "tha", "the", "thi", "rukta", "rukti", "rukte", "badalta",
    "badalti", "badalte", "kholta", "kholti", "kholte", "banata", "banati",
    "banate", "jaata", "jaati", "jaate", "works", "work", "changes", "starts",
    "stops", "takes", "makes", "helps", "means", "comes", "goes", "is", "are",
    "was", "were",
})
_WORD_RE = re.compile(r"[A-Za-z0-9\u0900-\u097F][A-Za-z0-9\u0900-\u097F'’.-]*")


def _clean_clause(text: str) -> str:
    words = [
        token.strip(".,;:!?।\"'()[]{}")
        for token in _WORD_RE.findall(text or "")
    ]
    words = [word for word in words if word]
    while words and words[0].casefold() in _LEADING_EDGE_FILLERS:
        words.pop(0)
    words = [word for word in words if word.casefold() not in {"sirf", "bhi"}]
    while words and words[-1].casefold() in _TRAILING_EDGE_WORDS:
        words.pop()
    return " ".join(words).strip(" .,;:!?।")


def _script_clauses(group: list[str]) -> list[str]:
    clauses: list[str] = []
    for sentence in group:
        for raw in re.split(r"[,;:!?।]+|(?<!\d)\.(?!\d)", sentence):
            cleaned = _clean_clause(raw)
            if len(cleaned.split()) >= 2:
                clauses.append(cleaned)
    return clauses


def _compact_label(text: str) -> str:
    words = _clean_clause(text).split()
    while len(words) > 2 and words[-1].casefold() in _AUX_END_WORDS:
        words.pop()
    return " ".join(words)


def _headline_from_group(group: list[str]) -> str:
    step = next(
        (_script_step_phrase(sentence) for sentence in group if _script_step_phrase(sentence)),
        "",
    )
    candidates = _script_clauses(group)
    if step:
        step_clean = _clean_clause(step)
        if len(step_clean.split()) >= 2:
            candidates.insert(0, step_clean)
    if not candidates:
        candidates = [_clean_clause(" ".join(group))]
    chosen = ""
    for low, high in ((4, 7), (8, 10), (2, 3)):
        for candidate in candidates:
            if low <= len(candidate.split()) <= high:
                chosen = candidate
                break
        if chosen:
            break
    if not chosen:
        chosen = candidates[0]
    return chosen[:1].upper() + chosen[1:] if chosen else ""


def _short_chunk(text: str, limit: int = 5) -> str:
    words = [
        word.strip("()[]{}.,;:!?।\"'")
        for word in text.split()
        if word.strip("()[]{}.,;:!?।\"'")
    ]
    while words and words[0].casefold() in _SCRIPT_FILLER:
        words.pop(0)
    while words and words[-1].casefold() in _SCRIPT_FILLER:
        words.pop()
    if not words:
        return ""
    return " ".join(words[:limit]).strip()


def _bullet_fragments(clause: str) -> list[str]:
    words = clause.split()
    if len(words) <= 7:
        return [clause]
    lower = [word.casefold() for word in words]
    # Split coordinated clauses first ("X aur Y").
    for index, token in enumerate(lower):
        if token in {"aur", "and"} and index >= 2 and len(words) - index - 1 >= 2:
            left = _clean_clause(" ".join(words[:index]))
            right = _clean_clause(" ".join(words[index + 1:]))
            if len(left.split()) >= 2 and len(right.split()) >= 2:
                return [left, right]
    # Split after a preposition when both sides stay readable.
    for preposition in ("mein", "par", "ko"):
        for index, token in enumerate(lower):
            if token == preposition:
                left = _clean_clause(" ".join(words[:index + 1]))
                right = _clean_clause(" ".join(words[index + 1:]))
                if len(left.split()) >= 3 and len(right.split()) >= 3:
                    return [left, right]
    # Split before the first clear verb when the subject phrase is complete.
    for index, token in enumerate(lower):
        if index >= 3 and token in _VERB_MARKERS:
            left = _clean_clause(" ".join(words[:index]))
            right = _clean_clause(" ".join(words[index:]))
            if len(left.split()) >= 3 and len(right.split()) >= 3:
                return [left, right]
    return [clause]


def _bullets_from_group(group: list[str], headline: str, step_phrase: str) -> list[str]:
    bullets: list[str] = []
    seen = {headline.casefold()} if headline else set()

    def add(value: str) -> None:
        cleaned = _clean_clause(value)
        key = cleaned.casefold()
        if len(cleaned.split()) < 2 or not cleaned or key in seen:
            return
        seen.add(key)
        bullets.append(cleaned[:1].upper() + cleaned[1:])

    if step_phrase:
        add(step_phrase)
    for clause in _script_clauses(group):
        if len(bullets) >= 3:
            break
        for fragment in _bullet_fragments(clause):
            add(fragment)
            if len(bullets) >= 3:
                break
    if len(bullets) < 2 and headline:
        compact = _compact_label(headline)
        if compact.casefold() not in seen and len(compact.split()) >= 2:
            add(compact)
    if not bullets:
        bullets = [headline]
    return bullets[:4]


def _script_query(group: list[str], subject: list[str], salt: str, seen: set[str]) -> str:
    text = " ".join(group)
    lower = text.casefold()
    query = ""
    for triggers, hint in _SCRIPT_QUERY_HINTS:
        hits = sum(1 for trigger in triggers if trigger in lower)
        needed = 1 if len(triggers) == 1 else 2
        if hits >= needed:
            query = hint
            break
    if not query:
        words = []
        for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text):
            key = token.casefold()
            if key in _IGNORED or key in _SCRIPT_FILLER or len(key) < 3 or token.isdigit():
                continue
            if key not in [word.casefold() for word in words]:
                words.append(token)
            if len(words) >= 4:
                break
        joined = " ".join([*subject[:2], *words[:4]])
        query = joined
    words = query.split()[:7]
    pads = ("cinematic", "closeup", "detail", "location")
    pad_index = _digest_int(salt, "query-pad") % len(pads)
    while len(words) < 4:
        pad = pads[pad_index % len(pads)]
        pad_index += 1
        if pad.casefold() not in [word.casefold() for word in words]:
            words.append(pad)
    query = " ".join(words[:7])
    shot_words = ("wide", "macro", "closeup", "close-up", "overhead", "aerial", "detail", "establishing", "location", "studio", "texture")
    if not any(shot in query.casefold().split() for shot in shot_words):
        words = query.split()
        words[-1] = "closeup"
        query = " ".join(words)
    if query.casefold() in seen:
        qualifiers = ("wide establishing", "macro detail", "overhead layout", "low angle")
        extra = qualifiers[_digest_int(salt, "dedupe") % len(qualifiers)].split()
        query = " ".join([*query.split()[:5], *extra][:7])
    seen.add(query.casefold())
    return query


def build_script_storyboard(
    script: str,
    brand: str = "",
    color: str = "#A8B2C0",
    mode: str = "shorts",
    is_hinglish: bool = False,
    job_id: str = "",
    max_words: int | None = None,
) -> dict[str, Any]:
    """Build a rich storyboard that follows a supplied script word for word."""
    sentences = _script_sentences(script)
    narration = " ".join(sentences)
    if max_words is not None and max_words > 0:
        narration = " ".join(narration.split()[:max_words])
        sentences = _script_sentences(narration)
    word_count = len(narration.split())
    count = 6 if word_count >= 45 else 5 if word_count >= 30 else 4 if word_count >= 16 else 3
    groups = _partition_script(sentences, count)
    subject = [
        token for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", narration)
        if token.casefold() not in _IGNORED and token.casefold() not in _SCRIPT_FILLER
        and len(token) > 2 and not token.isdigit()
    ][:3] or ["story", "detail"]
    seed = job_id or narration
    seen_queries: set[str] = set()
    has_steps = any(_script_step_phrase(sentence) for sentence in sentences)
    scenes: list[dict[str, Any]] = []
    for index, group in enumerate(groups):
        text = " ".join(group)
        step_phrase = next((_script_step_phrase(sentence) for sentence in group if _script_step_phrase(sentence)), "")
        headline = _headline_from_group(group)
        bullets = _bullets_from_group(group, headline, step_phrase)
        lower = text.casefold()
        if index == 0:
            scene_type, kicker, motion, cue, role = "cinema_hero", "THE HOOK", "dolly_push", "boom", "hook"
        elif index == len(groups) - 1:
            scene_type, kicker, motion, cue, role = "cinema_outro", "THE TAKEAWAY", "zoom_in", "pulse", "payoff"
        elif has_steps or step_phrase:
            scene_type, kicker, motion, cue, role = "step_list", f"STEP {index:02d}", "pan_right", "whoosh", "mechanism"
        elif any(word in lower for word in ("versus", " vs ", "compare", "farq", "different")):
            scene_type, kicker, motion, cue, role = "split_compare", f"PART {index + 1:02d}", "pan_left", "pulse", "turn"
        else:
            scene_type, kicker, motion, cue, role = "process_diagram", f"PART {index + 1:02d}", "zoom_in", "pulse", "context"
        media_mode = "video" if index % 3 == 1 else "image"
        scene = {
            "type": scene_type,
            "weight": 1.0,
            "kicker": kicker,
            "headline": headline,
            "subline": bullets[0] if bullets and bullets[0].casefold() != headline.casefold() else "",
            "bullets": bullets,
            "visualQuery": _script_query(group, subject, f"{seed}:{index}", seen_queries),
            "cameraMotion": motion,
            "sfxCue": cue,
            "mediaMode": media_mode,
        }
        if step_phrase:
            scene["stepLabel"] = _short_chunk(step_phrase, 4)
        scenes.append(scene)
    for index, scene in enumerate(scenes):
        scene["subline"] = ""
    hook = sentences[0][:180] if sentences else narration[:180]
    hook_types = ("question", "contradiction", "stake", "reveal", "demo")
    return {
        "title": " ".join(subject[:4]).strip().title() or "Studio Film",
        "brandTag": brand,
        "themeColor": color,
        "mode": mode,
        "narration": narration,
        "hook": hook,
        "hookType": hook_types[_digest_int(seed, "hook") % len(hook_types)],
        "scenes": scenes,
        "degradedMode": True,
        "storyboardProvider": "script-derived-fallback",
        "fallbackStoryShape": "script_order",
    }


def build_varied_storyboard(
    prompt: str,
    brand: str,
    color: str,
    mode: str,
    is_hinglish: bool,
    min_words: int = 60,
    job_id: str = "",
    max_words: int | None = None,
) -> dict[str, Any]:
    """Build a degraded-but-distinct, subject-led storyboard for one job."""
    brief = _brief_from_prompt(prompt)
    kind = classify_topic(brief)
    subject = _subject_tokens(brief)
    market_subjects = {
        "gold", "forex", "currency", "currencies", "fx", "crypto",
        "bitcoin", "ethereum", "cryptocurrency", "blockchain", "stock",
        "stocks", "equity", "equities", "nifty", "nasdaq", "oil",
        "crude", "silver", "commodity", "commodities",
    }
    if kind in {"general", "explainer"} and set(subject).intersection(market_subjects):
        kind = "market_update"
    gold_day_one = bool(re.search(r"\bday\s+(?:one|1)\s+(?:of\s+)?trading\s+gold\b", brief, re.I))
    lang = "hi" if is_hinglish else "en"
    topic = " ".join(subject[:5])
    seed = job_id or brief

    sequence = _BEAT_SEQUENCES[_digest_int(seed, kind, "sequence") % len(_BEAT_SEQUENCES)]
    shot_offset = _digest_int(seed, kind, "shots") % 4

    narration_parts: list[str] = []
    if gold_day_one:
        narration_parts = (
            [
                "Aaj gold trading ka Day One hai. Pehla goal hai quote samajhna.",
                "Demo terminal par XAU/USD kholo. Gold ka dollar quote dekho.",
                "Bid aur ask compare karo. Dono ka gap spread hai.",
                "Calendar check karo. Scheduled release ke aas paas liquidity badal sakti hai.",
                "Demo order se pehle decide karo idea kab invalid hoga aur kitna risk loge.",
                "Journal mein reason aur exit likho. Day Two mein execution review karenge.",
            ] if is_hinglish else [
                "Day One of trading gold. Start with the quote and a demo account.",
                "Open XAU/USD and identify what one quote represents.",
                "Compare bid and ask. The gap is the spread.",
                "Check the calendar for releases that can change trading conditions.",
                "Define your risk and invalidation before placing a simulated order.",
                "Journal the entry, exit and reason. On Day Two, review execution.",
            ]
        )
        extensions = (
            [
                "Platform ki contract details se position size aur tick value check karo.",
                "Journal mein expected spread aur demo fill alag alag record karo.",
                "Agar setup clear nahi hai, screenshot save karo aur demo order skip karo.",
            ] if is_hinglish else [
                "Use the platform's contract details to check position size and tick value.",
                "Record the displayed spread and the simulated fill separately in the journal.",
                "If the setup is unclear, save a screenshot and skip the simulated order.",
            ]
        )
    elif kind == "market_update":
        narration_parts = _market_narration(subject, is_hinglish, seed)
        extensions = _EXTENSIONS["hi"] if is_hinglish else _EXTENSIONS["en"]
    else:
        for role_index, role in enumerate(sequence):
            bank = _LINES[role][lang] or _LINES[role]["en"]
            # A per-role pick mixes the line banks freely, so two jobs on the same
            # topic no longer share one global rotation offset.
            pick = _digest_int(seed, role, "line") % len(bank)
            narration_parts.append(bank[pick].format(topic=topic))
        extensions = _EXTENSIONS[lang] or _EXTENSIONS["en"]
    ext_offset = _digest_int(seed, "extensions") % max(1, len(extensions))
    extension_index = 0
    while extensions and len(" ".join(narration_parts).split()) < max(35, min_words):
        extra = extensions[(ext_offset + extension_index) % len(extensions)]
        if gold_day_one:
            if extension_index >= len(extensions):
                break
            narration_parts.insert(-1, extra)
        else:
            narration_parts.append(extra)
        extension_index += 1
        if extension_index > len(extensions) * 3:
            break
    if max_words is not None and max_words > 0:
        narration_parts = _fit_narration_parts(narration_parts, max_words)
    narration = " ".join(narration_parts)
    if kind != "market_update":
        narration = _neutralise_repeats(narration, topic)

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
            # A degraded production is an authored explainer, so every scene is a
            # designed graphic. Asking stock libraries for "lighthouse keepers
            # overhead" returned an empty coffee cup and an unrelated skyline, and
            # the media admission gate rightly rejected them. Graphics always match
            # the sentence they illustrate.
            "mediaMode": "graphic",
            "graphicIntent": "fallback",
        })

    if gold_day_one:
        lesson_beats = [
            ("DAY ONE", "Read the gold quote", "XAU/USD gold quote on demo trading terminal"),
            ("XAU/USD", "Know the instrument", "gold spot symbol in trading watchlist"),
            ("THE SPREAD", "Compare bid and ask", "gold bid and ask quote panel"),
            ("THE CALENDAR", "Check scheduled releases", "economic release calendar on trading desk"),
            ("RISK FIRST", "Plan the demo order", "simulated gold order ticket with risk controls"),
            ("DAY TWO", "Review your execution", "trade journal with entry exit and reason columns"),
        ]
        for scene, (kicker, headline, visual_query) in zip(scenes, lesson_beats):
            scene.update(kicker=kicker, headline=headline, visualQuery=visual_query)
    elif kind == "market_update":
        market_beats = _market_scene_plan(subject)
        if len(market_beats) > 2:
            inner = market_beats[1:-1]
            offset = _digest_int(seed, "market-order") % len(inner)
            market_beats = [market_beats[0], *inner[offset:] + inner[:offset], market_beats[-1]]
        for scene, (kicker, headline, visual_query) in zip(scenes, market_beats):
            scene["kicker"] = kicker
            scene["headline"] = headline
            scene["visualQuery"] = visual_query

    hook = re.split(r"(?<=[.!?])\s+", narration, maxsplit=1)[0][:180]
    hook_types = ("question", "contradiction", "stake", "reveal", "demo")
    return {
        "title": (
            "Day One of Trading Gold" if gold_day_one
            else f"{topic.title()} | Market Explainer" if kind == "market_update"
            else f"{topic.title()} | Studio Film"
        ),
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


__all__ = ["build_varied_storyboard", "build_script_storyboard"]
