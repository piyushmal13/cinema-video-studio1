"""Multi-provider free-first LLM router.

Features
- Ordered provider chain: primary + up to 3 fallbacks (all OpenAI-compatible).
- Per-provider retries with exponential backoff for 429/5xx/network errors.
- In-memory circuit breaker so a dead provider is skipped for a cool-down window.
- SQLite response cache (content-hash keyed, TTL limited) and daily call budget.
- Telemetry for every call in `llm_calls` (provider, model, status, latency, chars).
- Strict JSON extraction with one repair attempt; returns (None, reason) on failure.
- Never raises to the pipeline: deterministic fallback always remains available.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request
from typing import Any

from . import db, security
from .config import LLMProvider, Settings

_RUNTIME_LOCK = threading.Lock()
_CIRCUIT: dict[str, dict[str, float]] = {}


class LLMError(RuntimeError):
    def __init__(self, message: str, status: int | None = None, retryable: bool | None = None):
        super().__init__(message)
        self.status = status
        self.retryable = retryable if retryable is not None else status in (408, 409, 425, 429, 500, 502, 503, 504)


def reset_runtime_state() -> None:
    """Clear circuit breaker and caches. Used by tests and maintenance."""
    with _RUNTIME_LOCK:
        _CIRCUIT.clear()


def _provider_key(provider: LLMProvider) -> str:
    return f"{provider.base_url.rstrip('/')}|{provider.model}"


def _circuit_open(provider: LLMProvider, circuit_seconds: float) -> bool:
    if circuit_seconds <= 0:
        return False
    key = _provider_key(provider)
    with _RUNTIME_LOCK:
        state = _CIRCUIT.get(key)
    return bool(state and state.get("open_until", 0) > time.monotonic())


def _record_provider_result(provider: LLMProvider, ok: bool, circuit_seconds: float) -> None:
    if circuit_seconds <= 0:
        return
    key = _provider_key(provider)
    with _RUNTIME_LOCK:
        state = _CIRCUIT.setdefault(key, {"failures": 0, "open_until": 0.0})
        if ok:
            state["failures"] = 0
            state["open_until"] = 0.0
        else:
            state["failures"] = state.get("failures", 0) + 1
            if state["failures"] >= 2:
                state["open_until"] = time.monotonic() + circuit_seconds


def _extract_json(text: str) -> Any:
    cleaned = str(text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.S)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    if not starts:
        raise ValueError("no JSON object in model output")
    start = min(starts)
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    if end <= start:
        raise ValueError("incomplete JSON object in model output")
    return json.loads(cleaned[start : end + 1])


def _http_post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    """Low-level HTTP POST. Separated for test mocking."""
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
        return json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise LLMError(f"HTTP {exc.code}", status=exc.code) from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"network error: {type(exc.reason).__name__ if hasattr(exc, 'reason') else 'URL error'}", retryable=True) from exc
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise LLMError(f"{type(exc).__name__}", retryable=True) from exc


def _log_call(
    settings: Settings, provider: LLMProvider, *, purpose: str, status: str, cached: bool, latency_ms: int,
    prompt_chars: int, response_chars: int, error: str = "", profile_id: str = "", run_id: str = "",
) -> None:
    try:
        db.init_db(settings.db_path)
        with db.session(settings.db_path) as conn:
            db.record_llm_call(
                conn, profile_id=profile_id, run_id=run_id, provider=provider.name, model=provider.model,
                purpose=purpose, status=status, cached=cached, latency_ms=latency_ms,
                prompt_chars=prompt_chars, response_chars=response_chars, error=security.redact_secrets(error)[:300],
            )
    except Exception:
        pass


def _budget_exhausted(settings: Settings) -> int | None:
    """Return calls used today when the daily budget is exhausted, else None."""
    if settings.llm_daily_budget <= 0:
        return None
    try:
        db.init_db(settings.db_path)
        with db.session(settings.db_path) as conn:
            used = db.llm_calls_today(conn)
        return used if used >= settings.llm_daily_budget else None
    except Exception:
        return None


def _cache_key(provider: LLMProvider, system_prompt: str, user_prompt: str) -> str:
    return security.content_hash(provider.name, provider.base_url, provider.model, system_prompt, user_prompt)


def _cache_get(settings: Settings, key: str) -> str | None:
    try:
        db.init_db(settings.db_path)
        with db.session(settings.db_path) as conn:
            return db.get_llm_cache(conn, key, settings.llm_cache_ttl_seconds)
    except Exception:
        return None


def _cache_put(settings: Settings, key: str, provider: LLMProvider, response: str) -> None:
    try:
        db.init_db(settings.db_path)
        with db.session(settings.db_path) as conn:
            db.put_llm_cache(conn, key, provider.name, provider.model, response)
    except Exception:
        pass


def _headers(provider: LLMProvider) -> dict[str, str]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if provider.api_key:
        headers["Authorization"] = f"Bearer {provider.api_key}"
    return headers


def _complete_once(settings: Settings, provider: LLMProvider, messages: list[dict[str, str]]) -> str:
    payload = {
        "model": provider.model,
        "messages": messages,
        "temperature": 0.35,
        "max_tokens": 1800,
    }
    data = _http_post_json(provider.base_url.rstrip("/") + "/chat/completions", _headers(provider), payload, settings.llm_timeout)
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("unexpected provider response shape", retryable=False) from exc
    if not isinstance(content, str) or not content.strip():
        raise LLMError("empty model response", retryable=False)
    return content


def chat_json(
    settings: Settings,
    system_prompt: str,
    user_prompt: str,
    *,
    purpose: str = "generic",
    profile_id: str = "",
    run_id: str = "",
    allow_cache: bool = True,
) -> tuple[Any | None, str]:
    """Return (parsed_json, info). Never raises; parsed is None on any failure."""
    providers = settings.llm_providers
    if not providers:
        return None, "not configured"
    prompt_chars = len(system_prompt) + len(user_prompt)
    last_reason = "unavailable"

    exhausted = _budget_exhausted(settings)
    if exhausted is not None:
        return None, f"budget exhausted ({exhausted}/{settings.llm_daily_budget} calls today)"

    for provider in providers:
        if _circuit_open(provider, settings.llm_circuit_seconds):
            last_reason = f"circuit open: {provider.name}"
            continue
        key = _cache_key(provider, system_prompt, user_prompt)
        if allow_cache:
            cached_text = _cache_get(settings, key)
            if cached_text is not None:
                try:
                    parsed = _extract_json(cached_text)
                    _log_call(settings, provider, purpose=purpose, status="cached", cached=True, latency_ms=0,
                              prompt_chars=prompt_chars, response_chars=len(cached_text),
                              profile_id=profile_id, run_id=run_id)
                    return parsed, f"ok (provider={provider.name}, model={provider.model}, cached)"
                except Exception:
                    pass

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        for attempt in range(settings.llm_max_retries + 1):
            started = time.monotonic()
            try:
                content = _complete_once(settings, provider, messages)
            except LLMError as exc:
                latency = int((time.monotonic() - started) * 1000)
                last_reason = f"{provider.name}: {exc}"
                _log_call(settings, provider, purpose=purpose, status="error", cached=False, latency_ms=latency,
                          prompt_chars=prompt_chars, response_chars=0, error=str(exc), profile_id=profile_id, run_id=run_id)
                if exc.retryable and attempt < settings.llm_max_retries:
                    if settings.llm_backoff_seconds > 0:
                        time.sleep(settings.llm_backoff_seconds * (2 ** attempt))
                    continue
                _record_provider_result(provider, False, settings.llm_circuit_seconds)
                break
            latency = int((time.monotonic() - started) * 1000)
            try:
                parsed = security_safe_json(content)
            except ValueError as exc:
                # One repair attempt: ask the model to return strict JSON only.
                repaired = False
                try:
                    repair_messages = messages + [
                        {"role": "assistant", "content": content[:1500]},
                        {"role": "user", "content": "Return ONLY valid JSON. No markdown or explanation."},
                    ]
                    content = _complete_once(settings, provider, repair_messages)
                    parsed = security_safe_json(content)
                    repaired = True
                except Exception:
                    repaired = False
                if not repaired:
                    _log_call(settings, provider, purpose=purpose, status="invalid_json", cached=False, latency_ms=latency,
                              prompt_chars=prompt_chars, response_chars=len(content), error=str(exc),
                              profile_id=profile_id, run_id=run_id)
                    last_reason = f"{provider.name}: invalid JSON"
                    _record_provider_result(provider, False, settings.llm_circuit_seconds)
                    break
            _log_call(settings, provider, purpose=purpose, status="ok", cached=False, latency_ms=latency,
                      prompt_chars=prompt_chars, response_chars=len(content), profile_id=profile_id, run_id=run_id)
            _record_provider_result(provider, True, settings.llm_circuit_seconds)
            if allow_cache and settings.llm_cache_ttl_seconds > 0:
                _cache_put(settings, key, provider, content)
            return parsed, f"ok (provider={provider.name}, model={provider.model}, attempt={attempt + 1})"
    return None, f"unavailable: {last_reason}"


def security_safe_json(content: str) -> Any:
    parsed = _extract_json(content)
    if isinstance(parsed, str) or isinstance(parsed, (int, float, bool)):
        raise ValueError("JSON must be an object or array")
    return parsed


def health_summary(settings: Settings) -> dict[str, Any]:
    providers = settings.llm_providers
    used = 0
    try:
        db.init_db(settings.db_path)
        with db.session(settings.db_path) as conn:
            used = db.llm_calls_today(conn)
    except Exception:
        used = 0
    return {
        "configured": bool(providers),
        "providers": [{"name": provider.name, "model": provider.model, "base_url": provider.base_url} for provider in providers],
        "budget": settings.llm_daily_budget,
        "calls_today": used,
        "cache_ttl_seconds": settings.llm_cache_ttl_seconds,
        "max_retries": settings.llm_max_retries,
    }
