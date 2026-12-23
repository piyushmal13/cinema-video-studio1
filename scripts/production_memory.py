from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any


_MEMORY_NAME = "production_rotations.json"
_DEFAULT_RECENT_JOBS = 3
_DEFAULT_MAX_AGE_DAYS = 60
_MAX_ENTRIES = 24


class ProductionRotationMemory:
    """Remember the creative identity of recent productions.

    The media ledger stops the same photograph from returning. This ledger does
    the same job for the *edit itself*: story shape, editing style, motion
    signature and the per-scene treatment sequence. Two consecutive reels on the
    same topic can no longer open the same way, use the same narrative skeleton
    and repeat the same treatment rotation.

    It stores only small labels inside the GitHub Actions media cache and never
    touches narration, source media or rendered files.
    """

    def __init__(
        self,
        root: str | Path | None = None,
        max_entries: int = _MAX_ENTRIES,
        max_age_days: float = _DEFAULT_MAX_AGE_DAYS,
    ) -> None:
        self.root = Path(
            root
            or os.environ.get("CINEMA_MEDIA_CACHE_DIR", ".cache/cinema-media")
        )
        self.path = self.root / _MEMORY_NAME
        self.max_entries = max(1, int(max_entries))
        self.max_age_days = max(0.0, float(max_age_days))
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
        return [entry for entry in entries if isinstance(entry, dict) and entry.get("job")]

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

    def _prune(self) -> None:
        cutoff = time.time() - self.max_age_days * 86400
        kept: list[dict[str, Any]] = []
        for entry in reversed(self.entries):
            try:
                recorded_at = float(entry.get("at", 0.0))
            except (TypeError, ValueError):
                recorded_at = 0.0
            if recorded_at and recorded_at < cutoff:
                continue
            kept.append(entry)
            if len(kept) >= self.max_entries:
                break
        self.entries = list(reversed(kept))

    # ------------------------------------------------------------------ queries
    def _recent_entries(
        self,
        job_id: str = "",
        limit: int = _DEFAULT_RECENT_JOBS,
    ) -> list[dict[str, Any]]:
        recent: list[dict[str, Any]] = []
        for entry in reversed(self.entries):
            job = str(entry.get("job", "")).strip()
            if not job or job == str(job_id or "").strip():
                continue
            recent.append(entry)
            if len(recent) >= max(1, int(limit)):
                break
        return recent

    def recent_values(
        self,
        field: str,
        job_id: str = "",
        limit: int = _DEFAULT_RECENT_JOBS,
    ) -> list[str]:
        values: list[str] = []
        for entry in self._recent_entries(job_id, limit):
            value = str(entry.get(field, "")).strip()
            if value and value not in values:
                values.append(value)
        return values

    def previous_treatments(
        self,
        job_id: str = "",
        limit: int = 1,
    ) -> list[list[str]]:
        sequences: list[list[str]] = []
        for entry in self._recent_entries(job_id, limit):
            treatments = entry.get("treatments")
            if not isinstance(treatments, list):
                continue
            cleaned = [str(item).strip() for item in treatments if str(item).strip()]
            if cleaned:
                sequences.append(cleaned)
        return sequences

    def previous_scene_types(
        self,
        job_id: str = "",
        limit: int = 1,
    ) -> list[str]:
        for entry in self._recent_entries(job_id, limit):
            scene_types = entry.get("scene_types")
            if isinstance(scene_types, list):
                cleaned = [str(item).strip() for item in scene_types if str(item).strip()]
                if cleaned:
                    return cleaned
        return []

    def recent_art_direction(
        self,
        job_id: str = "",
        limit: int = _DEFAULT_RECENT_JOBS,
    ) -> dict[str, list[str]]:
        """Return recent visual-identity labels for the art-direction guard.

        Keys mirror the ``recent`` contract consumed by ``build_art_direction``
        so consecutive productions cannot repeat the same family, palette,
        type pairing, layout, motif, transition or caption treatment.
        """
        mapping = {
            "signatures": "art_direction_signature",
            "families": "art_direction_family",
            "palettes": "art_direction_palette",
            "typography": "art_direction_typography",
            "layoutSystems": "art_direction_layout",
            "motifs": "art_direction_motif",
            "transitions": "art_direction_transition",
            "captions": "art_direction_caption",
            "backgrounds": "art_direction_background",
        }
        return {
            key: self.recent_values(field, job_id=job_id, limit=limit)
            for key, field in mapping.items()
        }

    # ------------------------------------------------------------------ record
    def record(
        self,
        job_id: str,
        *,
        editing_style: str,
        story_shape: str,
        motion_signature: str,
        scenes: list[dict[str, Any]],
        art_direction: dict[str, Any] | None = None,
        topic_brief: dict[str, Any] | None = None,
    ) -> None:
        job = str(job_id or "").strip()
        if not job:
            return
        treatments = [
            str(scene.get("visualTreatment", "")).strip()
            for scene in scenes
            if isinstance(scene, dict)
        ]
        scene_types = [
            str(scene.get("type", "")).strip()
            for scene in scenes
            if isinstance(scene, dict)
        ]
        entry: dict[str, Any] = {
            "job": job,
            "at": time.time(),
            "editing_style": str(editing_style or "").strip(),
            "story_shape": str(story_shape or "").strip(),
            "motion_signature": str(motion_signature or "").strip(),
            "treatments": [item for item in treatments if item],
            "scene_types": [item for item in scene_types if item],
        }
        direction = art_direction if isinstance(art_direction, dict) else None
        if direction:
            palette = direction.get("palette") or {}
            typography = direction.get("typography") or {}
            layout = direction.get("layout") or {}
            graphics = direction.get("graphics") or {}
            motion = direction.get("motion") or {}
            captions = direction.get("captions") or {}
            background = direction.get("background") or {}
            concept = direction.get("concept") or {}
            entry.update({
                "art_direction_signature": str(direction.get("signature") or "").strip(),
                "art_direction_family": str(direction.get("family") or "").strip(),
                "art_direction_palette": str(palette.get("key") or "").strip(),
                "art_direction_typography": str(typography.get("key") or "").strip(),
                "art_direction_layout": str(layout.get("system") or "").strip(),
                "art_direction_motif": str(graphics.get("motif") or "").strip(),
                "art_direction_transition": str(motion.get("transition") or "").strip(),
                "art_direction_caption": str(captions.get("key") or captions.get("style") or "").strip(),
                "art_direction_background": str(background.get("kind") or "").strip(),
                "art_direction": {
                    "signature": str(direction.get("signature") or "").strip(),
                    "family": str(direction.get("family") or "").strip(),
                    "familyLabel": str(direction.get("familyLabel") or "").strip(),
                    "palette": str(palette.get("key") or "").strip(),
                    "paletteName": str(palette.get("name") or "").strip(),
                    "typography": str(typography.get("key") or "").strip(),
                    "layout": str(layout.get("system") or "").strip(),
                    "motif": str(graphics.get("motif") or "").strip(),
                    "transition": str(motion.get("transition") or "").strip(),
                    "caption": str(captions.get("key") or captions.get("style") or "").strip(),
                    "mood": str(concept.get("mood") or "").strip(),
                },
            })
        if isinstance(topic_brief, dict):
            entry["topic_domain"] = str(topic_brief.get("primaryDomain") or "").strip()
            entry["topic_subject"] = str(topic_brief.get("subject") or "").strip()[:160]
        self.entries = [existing for existing in self.entries if existing.get("job") != job]
        self.entries.append(entry)
        self._prune()
        self._save()

    def forget(self, job_id: str) -> int:
        target = str(job_id or "").strip()
        if not target:
            return 0
        before = len(self.entries)
        self.entries = [entry for entry in self.entries if entry.get("job") != target]
        removed = before - len(self.entries)
        if removed:
            self._save()
        return removed
