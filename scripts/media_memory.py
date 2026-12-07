from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any


_LEDGER_NAME = "used_media.json"
_DEFAULT_RECENT_JOBS = 12
_DEFAULT_MAX_AGE_DAYS = 21
_MAX_ENTRIES = 600


def _fingerprint(kind: str, identity: str) -> str:
    normalized = " ".join(str(identity or "").casefold().split())
    digest = hashlib.sha1(f"{kind}\0{normalized}".encode("utf-8")).hexdigest()
    return f"{kind}:{digest}"


class MediaUsageLedger:
    """Remember which source assets recent productions already used.

    The ledger lives inside the GitHub Actions media cache, so it survives
    between renders. Without it every finance brief selected the same handful
    of CC0 photographs (the same NYSE archive frame, the same central-bank
    facade) because search ranking is deterministic. The ledger lets the media
    picker skip recent assets and choose the next good candidate instead.

    It stores only small hashes and source labels, never image bytes.
    """

    def __init__(
        self,
        root: str | Path | None = None,
        max_entries: int = _MAX_ENTRIES,
    ) -> None:
        self.root = Path(
            root
            or os.environ.get("CINEMA_MEDIA_CACHE_DIR", ".cache/cinema-media")
        )
        self.path = self.root / _LEDGER_NAME
        self.max_entries = max(1, int(max_entries))
        self.entries: list[dict[str, Any]] = self._load()

    # ------------------------------------------------------------------ storage
    def _load(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        entries = payload.get("entries") if isinstance(payload, dict) else payload
        if not isinstance(entries, list):
            return []
        return [entry for entry in entries if isinstance(entry, dict) and entry.get("fingerprint")]

    def _save(self) -> None:
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(
                json.dumps({"version": 1, "entries": self.entries}, indent=0),
                encoding="utf-8",
            )
            temporary.replace(self.path)
        except OSError:
            # A render must never fail because a cache file is read-only.
            pass

    # ------------------------------------------------------------------ queries
    def _recent_jobs(self, before_job: str = "", limit: int = _DEFAULT_RECENT_JOBS) -> list[str]:
        jobs: list[str] = []
        for entry in reversed(self.entries):
            job = str(entry.get("job", "")).strip()
            if job and job != before_job and job not in jobs:
                jobs.append(job)
                if len(jobs) >= limit:
                    break
        return jobs

    def seen_recently(
        self,
        fingerprint: str,
        job_id: str = "",
        recent_jobs: int = _DEFAULT_RECENT_JOBS,
        max_age_days: float = _DEFAULT_MAX_AGE_DAYS,
    ) -> bool:
        if not fingerprint:
            return False
        cutoff = time.time() - max(0.0, float(max_age_days)) * 86400
        recent = set(self._recent_jobs(before_job=job_id, limit=recent_jobs))
        for entry in reversed(self.entries):
            if entry.get("fingerprint") != fingerprint:
                continue
            job = str(entry.get("job", "")).strip()
            try:
                used_at = float(entry.get("used_at", 0.0))
            except (TypeError, ValueError):
                used_at = 0.0
            if job and job != job_id and job in recent:
                return True
            if used_at and used_at >= cutoff:
                return True
        return False

    def remember(
        self,
        fingerprint: str,
        job_id: str = "",
        query: str = "",
        source: str = "",
    ) -> None:
        if not fingerprint:
            return
        now = time.time()
        kept = [
            entry for entry in self.entries
            if not (
                entry.get("fingerprint") == fingerprint
                and str(entry.get("job", "")) == str(job_id)
            )
        ]
        kept.append({
            "fingerprint": fingerprint,
            "job": str(job_id),
            "query": " ".join(str(query or "").split())[:160],
            "source": " ".join(str(source or "").split())[:80],
            "used_at": round(now, 3),
        })
        self.entries = kept[-self.max_entries:]
        self._save()

    def forget(self, fingerprint: str) -> int:
        before = len(self.entries)
        self.entries = [
            entry for entry in self.entries
            if entry.get("fingerprint") != fingerprint
        ]
        removed = before - len(self.entries)
        if removed:
            self._save()
        return removed

    def prune(self, max_age_days: float = _DEFAULT_MAX_AGE_DAYS) -> int:
        cutoff = time.time() - max(0.0, float(max_age_days)) * 86400
        before = len(self.entries)
        self.entries = [
            entry for entry in self.entries
            if float(entry.get("used_at", 0.0) or 0.0) >= cutoff
        ][-self.max_entries:]
        removed = before - len(self.entries)
        if removed:
            self._save()
        return removed

    # -------------------------------------------------------------- fingerprints
    @staticmethod
    def wikimedia_fingerprint(title: str) -> str:
        return _fingerprint("wikimedia", title)

    @staticmethod
    def openverse_fingerprint(identity: str) -> str:
        return _fingerprint("openverse", identity)

    @staticmethod
    def pexels_fingerprint(identifier: str) -> str:
        return _fingerprint("pexels", identifier)

    @staticmethod
    def pixabay_fingerprint(identifier: str) -> str:
        return _fingerprint("pixabay", identifier)

    @staticmethod
    def archive_fingerprint(identifier: str) -> str:
        return _fingerprint("archive", identifier)
