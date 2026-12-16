"""Runtime configuration. Everything optional; the app runs offline by default."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

VERSION = "1.0.0"
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
FIXTURES_DIR = BASE_DIR / "fixtures"
DEFAULT_DATA_DIR = BASE_DIR / "data"


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    db_path: Path
    images_dir: Path
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout: float = 45.0
    linkedin_token: str = ""
    linkedin_author_urn: str = ""
    linkedin_version: str = "202506"
    linkedin_api_base: str = "https://api.linkedin.com"

    @classmethod
    def from_env(cls, data_dir: str | Path | None = None) -> "Settings":
        raw_dir = data_dir or os.environ.get("PROFILEFORGE_DATA_DIR") or DEFAULT_DATA_DIR
        directory = Path(raw_dir).expanduser().resolve()
        try:
            llm_timeout = float(os.environ.get("PROFILEFORGE_LLM_TIMEOUT", "45"))
        except ValueError:
            llm_timeout = 45.0
        return cls(
            data_dir=directory,
            db_path=directory / "profileforge.db",
            images_dir=directory / "images",
            llm_base_url=os.environ.get("PROFILEFORGE_LLM_BASE_URL", "").strip(),
            llm_api_key=os.environ.get("PROFILEFORGE_LLM_API_KEY", "").strip(),
            llm_model=os.environ.get("PROFILEFORGE_LLM_MODEL", "").strip(),
            llm_timeout=llm_timeout,
            linkedin_token=os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip(),
            linkedin_author_urn=os.environ.get("LINKEDIN_AUTHOR_URN", "").strip(),
            linkedin_version=os.environ.get("LINKEDIN_VERSION", "202506").strip() or "202506",
            linkedin_api_base=os.environ.get("LINKEDIN_API_BASE", "https://api.linkedin.com").rstrip("/"),
        )

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir.mkdir(parents=True, exist_ok=True)

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_base_url and self.llm_model)

    @property
    def publisher_configured(self) -> bool:
        return bool(self.linkedin_token and self.linkedin_author_urn)
