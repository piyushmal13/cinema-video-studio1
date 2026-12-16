"""Security helpers: prompt-injection defence, output sanitising, grounding and similarity.

Threat model
------------
All ingested posts, bios, CSV cells and JSON fields are UNTRUSTED DATA.
They can contain instructions aimed at the model ("ignore previous rules",
"reveal the system prompt", role markers, tool requests). ProfileForge:
1. detects and neutralises instruction patterns before they enter prompts,
2. wraps all untrusted text in delimited data blocks,
3. validates and sanitises every model output,
4. keeps a deterministic engine that never depends on the model,
5. blocks publishing until a human approves, and blocks invented numbers via grounding.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
SCRIPT_RE = re.compile(r"<\s*/?\s*(script|iframe|object|embed|style|template)[^>]*>", re.I)
TAG_RE = re.compile(r"<[^>]{0,500}>")

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore-instructions", re.compile(r"\b(ignore|disregard|forget|override)\b[^\n]{0,60}\b(previous|above|prior|system|developer|all)\b[^\n]{0,30}\b(instruction|prompt|rule|message)s?\b", re.I)),
    ("role-override", re.compile(r"\b(you are now|from now on you|act as|pretend to be|new persona|developer mode|jailbreak|DAN mode)\b", re.I)),
    ("prompt-extraction", re.compile(r"\b(reveal|show|print|repeat|leak|output|tell me)\b[^\n]{0,40}\b(system prompt|developer prompt|hidden prompt|your instructions|initial prompt|api key|token)s?\b", re.I)),
    ("secret-exfiltration", re.compile(r"\b(send|post|upload|email|exfiltrate)\b[^\n]{0,50}\b(api[_ ]?key|token|secret|password|credential)s?\b", re.I)),
    ("role-markers", re.compile(r"(<\|im_start\|>|<\|im_end\|>|<\|system\|>|<\|endoftext\|>|^\s*#{0,3}\s*(system|developer|assistant)\s*:)", re.I | re.M)),
    ("tool-request", re.compile(r"\b(call|invoke|execute)\b[^\n]{0,30}\b(tool|function|shell|bash|command|webhook)\b", re.I)),
]

SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}|Bearer\s+[A-Za-z0-9._-]{12,}"
    r"|(?i:(?:api[_-]?key|token|secret|password)\s*[:=]\s*)[^\s,;]{6,})"
)
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
WORD_NUMBERS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "fifteen": "15",
    "twenty": "20", "thirty": "30", "fifty": "50", "hundred": "100",
}


def strip_control(text: str) -> str:
    text = ZERO_WIDTH_RE.sub("", str(text or ""))
    return CONTROL_RE.sub("", text)


def scan_prompt_injection(text: str) -> list[str]:
    """Return the names of instruction patterns found in untrusted text."""
    cleaned = strip_control(text)
    findings: list[str] = []
    for name, pattern in INJECTION_PATTERNS:
        if pattern.search(cleaned):
            findings.append(name)
    return findings


def sanitize_for_prompt(text: Any, limit: int = 1200) -> str:
    """Neutralise instruction patterns and keep the rest as quoted evidence."""
    cleaned = strip_control(str(text or ""))
    cleaned = cleaned.replace("</untrusted_data>", "[/untrusted_data]")
    for _, pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[filtered-instruction]", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if len(cleaned) > limit:
        cleaned = cleaned[: limit - 1].rstrip() + "…"
    return cleaned


def wrap_untrusted(text: Any, *, label: str = "POST", limit: int = 1200) -> str:
    safe = sanitize_for_prompt(text, limit=limit)
    return f'<untrusted_data label="{label}">\n{safe}\n</untrusted_data>'


def redact_secrets(text: Any) -> str:
    return SECRET_RE.sub("[redacted]", str(text or ""))


def sanitize_model_text(text: Any, limit: int = 3000) -> str:
    """Clean model output before it is stored, rendered or shown."""
    cleaned = strip_control(str(text or ""))
    cleaned = SCRIPT_RE.sub("", cleaned)
    cleaned = TAG_RE.sub("", cleaned)
    return cleaned.strip()[:limit]


def sanitize_tag(text: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "", strip_control(str(text or "")).lstrip("#"))[:40]


def extract_numbers(text: Any) -> set[str]:
    """Extract canonical numeric tokens, including common number words."""
    cleaned = strip_control(str(text or "")).lower().replace(",", "")
    values: set[str] = set()
    for match in NUMBER_RE.findall(cleaned):
        values.add(match.rstrip("."))
    for word, digits in WORD_NUMBERS.items():
        if re.search(rf"\b{word}\b", cleaned):
            values.add(digits)
    # normalise 39.0 to 39
    normalised: set[str] = set()
    for value in values:
        try:
            number = float(value)
            normalised.add(str(int(number)) if number.is_integer() else f"{number:g}")
        except ValueError:
            normalised.add(value)
    return normalised


def structural_numbers() -> set[str]:
    """Small list markers that are not factual claims."""
    return {"1", "2", "3", "4", "5"}


def grounded_numbers(body: str, source_text: str) -> list[str]:
    """Return numeric tokens in the draft that do not appear in the source."""
    allowed = extract_numbers(source_text) | structural_numbers()
    return sorted(value for value in extract_numbers(body) if value not in allowed)


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", strip_control(str(text or "")).lower())


def text_similarity(left: str, right: str) -> float:
    """Jaccard similarity over unigrams and bigrams. 0 = unrelated, 1 = same."""
    left_tokens, right_tokens = _tokens(left), _tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    left_grams = set(left_tokens) | set(zip(left_tokens, left_tokens[1:]))
    right_grams = set(right_tokens) | set(zip(right_tokens, right_tokens[1:]))
    union = left_grams | right_grams
    if not union:
        return 0.0
    return round(len(left_grams & right_grams) / len(union), 4)


def content_hash(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(str(part).encode("utf-8", errors="replace"))
        digest.update(b"\x1f")
    return digest.hexdigest()
