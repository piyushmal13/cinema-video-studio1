"""Optional OpenAI-compatible LLM client (Ollama, Groq, OpenRouter, Cerebras, Mistral, ...).

If no provider is configured, or the call fails, ProfileForge falls back to its
deterministic engine. The pipeline never fails because of an LLM error.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from .config import Settings


def _extract_json(text: str) -> Any:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.S)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    start_candidates = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    if not start_candidates:
        raise ValueError("no JSON object in model output")
    start = min(start_candidates)
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    if end <= start:
        raise ValueError("incomplete JSON object in model output")
    return json.loads(cleaned[start : end + 1])


def chat_json(settings: Settings, system_prompt: str, user_prompt: str) -> tuple[Any | None, str]:
    """Call an OpenAI-compatible /chat/completions endpoint and parse JSON.

    Returns (parsed, info). parsed is None on any failure; info is a short,
    safe status string for the agent log (never contains credentials).
    """
    if not settings.llm_configured:
        return None, "not configured"
    endpoint = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 1800,
    }
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"
    request = urllib.request.Request(
        endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.llm_timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            return None, "unavailable: empty model response"
        return _extract_json(content), "ok"
    except urllib.error.HTTPError as exc:
        return None, f"unavailable: HTTP {exc.code}"
    except urllib.error.URLError as exc:
        return None, f"unavailable: {type(exc.reason).__name__ if hasattr(exc, 'reason') else 'URL error'}"
    except Exception as exc:  # noqa: BLE001 - never fail the pipeline on LLM issues
        return None, f"unavailable: {type(exc).__name__}"
