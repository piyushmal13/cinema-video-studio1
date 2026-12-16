"""Runtime configuration for ProfileForge v2.

Everything is optional. With no environment variables the app runs offline on
the deterministic engine with manual-export publishing.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

VERSION = "2.0.0"
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
FIXTURES_DIR = BASE_DIR / "fixtures"
DEFAULT_DATA_DIR = BASE_DIR / "data"


@dataclass(frozen=True)
class LLMProvider:
    name: str
    base_url: str
    model: str
    api_key: str = ""


def _env_int(name: str, default: int, minimum: int = 0) -> int:
    try:
        value = int(os.environ.get(name, str(default)))
    except ValueError:
        return default
    return max(minimum, value)


def _env_float(name: str, default: float, minimum: float = 0.0) -> float:
    try:
        value = float(os.environ.get(name, str(default)))
    except ValueError:
        return default
    return max(minimum, value)


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    db_path: Path
    images_dir: Path
    # Primary optional OpenAI-compatible provider
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout: float = 45.0
    llm_max_retries: int = 2
    llm_backoff_seconds: float = 0.25
    llm_daily_budget: int = 200
    llm_cache_ttl_seconds: int = 86400
    llm_circuit_seconds: float = 120.0
    llm_fallbacks: tuple[LLMProvider, ...] = ()
    # Optional official LinkedIn publishing
    linkedin_token: str = ""
    linkedin_author_urn: str = ""
    linkedin_version: str = "202506"
    linkedin_api_base: str = "https://api.linkedin.com"
    publish_retries: int = 2
    publish_backoff_seconds: float = 0.5
    # Server hardening
    rate_limit_per_minute: int = 240
    max_body_bytes: int = 2_000_000

    @classmethod
    def from_env(cls, data_dir: str | Path | None = None) -> "Settings":
        raw_dir = data_dir or os.environ.get("PROFILEFORGE_DATA_DIR") or DEFAULT_DATA_DIR
        directory = Path(raw_dir).expanduser().resolve()
        fallbacks: list[LLMProvider] = []
        for slot in (1, 2, 3):
            base = os.environ.get(f"PROFILEFORGE_LLM_FALLBACK_{slot}_BASE_URL", "").strip()
            model = os.environ.get(f"PROFILEFORGE_LLM_FALLBACK_{slot}_MODEL", "").strip()
            key = os.environ.get(f"PROFILEFORGE_LLM_FALLBACK_{slot}_API_KEY", "").strip()
            if base and model:
                fallbacks.append(LLMProvider(name=f"fallback-{slot + 1}", base_url=base, model=model, api_key=key))
        return cls(
            data_dir=directory,
            db_path=directory / "profileforge.db",
            images_dir=directory / "images",
            llm_base_url=os.environ.get("PROFILEFORGE_LLM_BASE_URL", "").strip(),
            llm_api_key=os.environ.get("PROFILEFORGE_LLM_API_KEY", "").strip(),
            llm_model=os.environ.get("PROFILEFORGE_LLM_MODEL", "").strip(),
            llm_timeout=_env_float("PROFILEFORGE_LLM_TIMEOUT", 45.0, 0.1),
            llm_max_retries=_env_int("PROFILEFORGE_LLM_MAX_RETRIES", 2),
            llm_backoff_seconds=_env_float("PROFILEFORGE_LLM_BACKOFF_SECONDS", 0.25),
            llm_daily_budget=_env_int("PROFILEFORGE_LLM_DAILY_BUDGET", 200),
            llm_cache_ttl_seconds=_env_int("PROFILEFORGE_LLM_CACHE_TTL_SECONDS", 86400),
            llm_circuit_seconds=_env_float("PROFILEFORGE_LLM_CIRCUIT_SECONDS", 120.0),
            llm_fallbacks=tuple(fallbacks),
            linkedin_token=os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip(),
            linkedin_author_urn=os.environ.get("LINKEDIN_AUTHOR_URN", "").strip(),
            linkedin_version=os.environ.get("LINKEDIN_VERSION", "202506").strip() or "202506",
            linkedin_api_base=os.environ.get("LINKEDIN_API_BASE", "https://api.linkedin.com").rstrip("/"),
            publish_retries=_env_int("PROFILEFORGE_PUBLISH_RETRIES", 2),
            publish_backoff_seconds=_env_float("PROFILEFORGE_PUBLISH_BACKOFF_SECONDS", 0.5),
            rate_limit_per_minute=_env_int("PROFILEFORGE_RATE_LIMIT_PER_MINUTE", 240, 1),
            max_body_bytes=_env_int("PROFILEFORGE_MAX_BODY_BYTES", 2_000_000, 1024),
        )

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir.mkdir(parents=True, exist_ok=True)

    @property
    def llm_providers(self) -> list[LLMProvider]:
        providers: list[LLMProvider] = []
        if self.llm_base_url and self.llm_model:
            providers.append(LLMProvider("primary", self.llm_base_url, self.llm_model, self.llm_api_key))
        for index, fallback in enumerate(self.llm_fallbacks, start=2):
            if fallback.base_url and fallback.model:
                providers.append(
                    LLMProvider(fallback.name or f"fallback-{index}", fallback.base_url, fallback.model, fallback.api_key)
                )
        return providers

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_providers)

    @property
    def publisher_configured(self) -> bool:
        return bool(self.linkedin_token and self.linkedin_author_urn)
