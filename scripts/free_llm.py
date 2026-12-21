"""Free-tier OpenAI-compatible text providers with automatic key rotation.

This is the free "second brain" path for the studio. It uses only
user-supplied keys and officially free endpoints:

* GitHub Models (the workflow's GITHUB_TOKEN with ``models: read``)
* Groq free tier
* OpenRouter free models
* Mistral free tier
* Cerebras free tier
* any custom OpenAI-compatible endpoint

No key is scraped from a public repository and no key is ever printed. If no
provider is configured, callers fall back to Pollinations or the local
topic-aware storyboard exactly as before.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

import requests

if __package__:
    from .key_rotation import KeyPool, keys_from_env
else:
    from key_rotation import KeyPool, keys_from_env

_DEFAULT_ORDER = (
    "github",
    "groq",
    "openrouter",
    "mistral",
    "cerebras",
    "custom",
)
_POOLS: dict[tuple[str, tuple[str, ...]], KeyPool] = {}


@dataclass(frozen=True)
class Provider:
    name: str
    label: str
    base_url: str
    models: tuple[str, ...]
    key_names: tuple[str, ...]


def _models(env_name: str, default: str) -> tuple[str, ...]:
    raw = os.environ.get(env_name, default)
    return tuple(dict.fromkeys(part.strip() for part in raw.split(",") if part.strip()))


def _provider_configs() -> list[Provider]:
    """Build the enabled provider chain in priority order."""
    configured: list[Provider] = []

    github_enabled = bool(os.environ.get("GITHUB_MODELS_TOKEN")) or (
        os.environ.get("CINEMA_USE_GITHUB_MODELS", "").casefold() in {"1", "true", "yes"}
        and bool(os.environ.get("GITHUB_TOKEN"))
    )
    if github_enabled:
        configured.append(
            Provider(
                name="github",
                label="GitHub Models",
                base_url=os.environ.get(
                    "GITHUB_MODELS_BASE_URL", "https://models.github.ai/inference"
                ).rstrip("/"),
                models=_models("GITHUB_MODELS_MODEL", "openai/gpt-4o-mini"),
                key_names=("GITHUB_MODELS_TOKEN", "GITHUB_TOKEN"),
            )
        )

    configured.extend(
        [
            Provider(
                name="groq",
                label="Groq",
                base_url=os.environ.get(
                    "GROQ_BASE_URL", "https://api.groq.com/openai/v1"
                ).rstrip("/"),
                models=_models(
                    "GROQ_MODEL", "llama-3.3-70b-versatile,llama-3.1-8b-instant"
                ),
                key_names=("GROQ_API_KEY",),
            ),
            Provider(
                name="openrouter",
                label="OpenRouter",
                base_url=os.environ.get(
                    "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
                ).rstrip("/"),
                models=_models(
                    "OPENROUTER_MODEL",
                    "meta-llama/llama-3.3-70b-instruct:free,"
                    "deepseek/deepseek-chat-v3-0324:free",
                ),
                key_names=("OPENROUTER_API_KEY",),
            ),
            Provider(
                name="mistral",
                label="Mistral",
                base_url=os.environ.get(
                    "MISTRAL_BASE_URL", "https://api.mistral.ai/v1"
                ).rstrip("/"),
                models=_models("MISTRAL_MODEL", "mistral-small-latest"),
                key_names=("MISTRAL_API_KEY",),
            ),
            Provider(
                name="cerebras",
                label="Cerebras",
                base_url=os.environ.get(
                    "CEREBRAS_BASE_URL", "https://api.cerebras.ai/v1"
                ).rstrip("/"),
                models=_models("CEREBRAS_MODEL", "llama-3.3-70b"),
                key_names=("CEREBRAS_API_KEY",),
            ),
        ]
    )

    custom_base = os.environ.get("OPENAI_COMPATIBLE_BASE_URL", "").strip().rstrip("/")
    custom_model = os.environ.get("OPENAI_COMPATIBLE_MODEL", "").strip()
    if custom_base and custom_model:
        configured.append(
            Provider(
                name="custom",
                label="Custom OpenAI-compatible",
                base_url=custom_base,
                models=(custom_model,),
                key_names=("OPENAI_COMPATIBLE_API_KEY", "OPENAI_API_KEY"),
            )
        )

    requested = os.environ.get("FREE_LLM_PROVIDERS", "").strip()
    if requested:
        order = [part.strip().casefold() for part in requested.split(",") if part.strip()]
        by_name = {provider.name: provider for provider in configured}
        configured = [by_name[name] for name in order if name in by_name]
    else:
        by_name = {provider.name: provider for provider in configured}
        configured = [by_name[name] for name in _DEFAULT_ORDER if name in by_name]
    return configured


def _pool_for(provider: Provider) -> KeyPool:
    keys = tuple(keys_from_env(*provider.key_names))
    cache_key = (provider.name, keys)
    pool = _POOLS.get(cache_key)
    if pool is None:
        pool = KeyPool(list(keys))
        _POOLS[cache_key] = pool
    return pool


def available_providers() -> list[str]:
    """Labels of providers that currently have at least one key."""
    labels = []
    for provider in _provider_configs():
        if _pool_for(provider):
            labels.append(provider.label)
    return labels


def provider_diagnostics() -> list[dict[str, Any]]:
    """Safe provider/key state for production reports."""
    rows: list[dict[str, Any]] = []
    for provider in _provider_configs():
        pool = _pool_for(provider)
        rows.append(
            {
                "name": provider.name,
                "label": provider.label,
                "models": list(provider.models),
                "keys": pool.snapshot(),
            }
        )
    return rows


def _response_content(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    message = choices[0].get("message") if isinstance(choices[0], dict) else None
    if not isinstance(message, dict):
        return ""
    content = message.get("content")
    return content.strip() if isinstance(content, str) else ""


def generate_json(
    system_prompt: str,
    user_prompt: str,
    *,
    timeout: float = 75.0,
    temperature: float = 0.82,
    max_tokens: int = 8192,
) -> tuple[str, str] | None:
    """Ask the free provider chain for JSON and return ``(content, label)``.

    A 401/403 disables that key. A 402/429/5xx cools it down for the rest of
    the production. A 400/404 is treated as a model problem and moves to the
    next provider without punishing the key.
    """
    for provider in _provider_configs():
        pool = _pool_for(provider)
        if not pool:
            continue
        for model in provider.models:
            for key in pool.candidates():
                try:
                    response = requests.post(
                        f"{provider.base_url}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {key}",
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                        },
                        json={
                            "model": model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                            "temperature": temperature,
                            "max_tokens": max_tokens,
                        },
                        timeout=(5, timeout),
                    )
                except requests.RequestException as error:
                    print(f"{provider.label} request failed: {error}")
                    pool.mark_failure(key, None)
                    continue
                if response.status_code == 200:
                    try:
                        content = _response_content(response.json())
                    except ValueError:
                        # Some retired gateways respond 200 with a plain-text health banner.
                        print(f"{provider.label} returned invalid JSON. Trying the next provider.")
                        pool.mark_failure(key, 502)
                        continue
                    if content:
                        pool.mark_success(key)
                        print(f"Free LLM used {provider.label} ({model}).")
                        return content, f"{provider.name}:{model}"
                    print(f"{provider.label} returned an empty completion.")
                    continue
                print(
                    f"{provider.label} {model} returned HTTP "
                    f"{response.status_code}; trying the next key/provider."
                )
                if response.status_code in {401, 403, 402, 429, 500, 502, 503, 504}:
                    pool.mark_failure(key, response.status_code)
                    continue
                # 400/404 usually means the model is unavailable on this
                # account. Retrying the same provider with another key is
                # pointless, but the key itself is still healthy.
                break
    return None


def json_payload(content: str) -> dict[str, Any] | None:
    """Best-effort JSON object parser for provider completions."""
    text = (content or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.casefold().startswith("json"):
            text = text[4:].lstrip()
    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            payload = json.loads(text[start:end + 1])
        except (TypeError, ValueError):
            return None
    return payload if isinstance(payload, dict) else None
