"""Fetch a free, commercially usable background score.

The studio used to synthesise its own drone bed from sine stacks. It was
license-free but it was not music. This module asks the Openverse audio index
(no API key, Creative Commons catalogue) for a real instrumental track, keeps
only licences that permit commercial reuse with attribution (CC0 and CC BY),
rejects sound effects and previews, and normalises the winner into a loopable,
faded bed with FFmpeg.

Everything here is best-effort: a missing network, an empty result set or a
broken download returns ``None`` and the caller keeps the synthesised bed. A
render must never fail because a free catalogue was busy.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Iterable

import requests

OPENVERSE_AUDIO_ENDPOINT = "https://api.openverse.org/v1/audio/"
USER_AGENT = "cinema-studio/1.0 (+https://github.com/piyushmal13/cinema-video-studio1)"

# Instagram use is commercial. CC0 and CC BY are the only two licences in the
# catalogue that allow it without extra obligations beyond crediting the maker.
ALLOWED_LICENSES = {"cc0", "by"}

_LICENCE_LABELS = {
    "cc0": "CC0",
    "by": "CC BY",
}

_REJECT_TITLE = re.compile(
    r"\b(sfx|sound\s*effect|foley|notification|ringtone|alarm|beep|"
    r"sample\s*pack|loop\s*pack|stinger|trailer\s*hit|podcast|audiobook|"
    r"speech|interview|lecture|sermon|asmr|white noise|pink noise|brown noise|"
    r"vinyl crackle|tape hiss|field recording|ambient noise)\b",
    re.IGNORECASE,
)

_REJECT_VOCAL = re.compile(
    r"\b(vocal\s*mix|vocals?|feat\.?|lyrics?|sung|a\s*cappella|choir)\b",
    re.IGNORECASE,
)

_STYLE_QUERIES = {
    "cinema": (
        "ambient score",
        "cinematic",
        "downtempo instrumental",
        "neoclassical piano",
        "post rock instrumental",
    ),
    "phonk": (
        "phonk",
        "trap beat",
        "dark hip hop",
        "drill instrumental",
    ),
}

_STYLE_GENRES = {
    "cinema": {
        "ambient",
        "cinematic",
        "filmscore",
        "classical",
        "neoclassical",
        "soundtrack",
        "downtempo",
        "drone",
        "orchestral",
    },
    "phonk": {
        "hiphop",
        "hip-hop",
        "trap",
        "electronic",
        "beats",
        "phonk",
        "drill",
    },
}

_MIN_TRACK_MS = 45_000       # shorter clips are usually stings, not beds
_MAX_TRACK_MS = 12 * 60_000  # a reel is well under this; long tracks waste bytes
_MAX_DOWNLOAD_BYTES = 28 * 1024 * 1024


@dataclass(frozen=True)
class LicensedScore:
    """A downloaded, licensed bed plus the credit its licence requires."""

    path: str
    title: str
    creator: str
    licence: str
    landing_url: str
    provider: str

    @property
    def credit(self) -> str:
        label = _LICENCE_LABELS.get(self.licence, self.licence.upper())
        creator = self.creator or "Unknown artist"
        title = self.title or "Untitled"
        line = f'Music: "{title}" by {creator} ({label})'
        if self.landing_url:
            line = f"{line} — {self.landing_url}"
        return line


def _ffmpeg_executable() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _duration_ms(result: dict[str, Any]) -> int:
    for key in ("duration", "duration_ms"):
        try:
            value = int(result.get(key) or 0)
        except (TypeError, ValueError):
            continue
        if value > 0:
            return value
    return 0


def _is_usable(result: dict[str, Any]) -> bool:
    if str(result.get("license", "")).strip().casefold() not in ALLOWED_LICENSES:
        return False
    url = str(result.get("url") or "").strip()
    if not url.startswith("https://"):
        return False
    title = str(result.get("title") or "")
    if _REJECT_TITLE.search(title):
        return False
    length = _duration_ms(result)
    if not _MIN_TRACK_MS <= length <= _MAX_TRACK_MS:
        return False
    return True


def _score(result: dict[str, Any], score_style: str) -> int:
    """Rank a candidate. Higher is a better fit for an under-narration bed."""
    total = 0
    title = str(result.get("title") or "")
    genres = {
        str(genre).strip().casefold()
        for genre in (result.get("genres") or [])
        if isinstance(genre, str)
    }
    tags = {
        str(tag).strip().casefold()
        for tag in (result.get("tags") or [])
        if isinstance(tag, str)
    }
    wanted = _STYLE_GENRES.get(score_style, _STYLE_GENRES["cinema"])

    total += 3 * len(genres & wanted)
    total += 1 * len(tags & wanted)
    if re.search(r"\binstrumental\b", title, re.IGNORECASE):
        total += 2
    if _REJECT_VOCAL.search(title):
        total -= 4
    if re.search(r"\b(ambient|cinematic|score|underscore|bed|theme)\b", title, re.IGNORECASE):
        total += 1
    # A bed has to sit under speech: prefer calmer, longer material.
    length = _duration_ms(result)
    if length >= 90_000:
        total += 1
    # Jamendo indexes released music; Freesound is mostly sound design and
    # short previews of it. When both answer, take the song.
    if str(result.get("source") or "").strip().casefold() == "jamendo":
        total += 4
    if "phonk" in score_style and any(word in title.casefold() for word in ("phonk", "trap", "drill")):
        total += 2
    return total


def rank_candidates(results: Iterable[dict[str, Any]], score_style: str) -> list[dict[str, Any]]:
    """Filter to usable, commercially licensed tracks and sort best-first."""
    usable = [item for item in results if isinstance(item, dict) and _is_usable(item)]
    usable.sort(key=lambda item: (_score(item, score_style), _duration_ms(item)), reverse=True)
    return usable


def _query_terms(score_style: str) -> list[str]:
    """Style-level queries only.

    Wording the query with the reel's topic collapses recall to zero: the
    catalogue indexes music by genre, not by subject. ``topic`` is accepted by
    the public entry point for callers that want to log it, but it must not
    shape the search.
    """
    return list(_STYLE_QUERIES.get(score_style, _STYLE_QUERIES["cinema"]))


def _search(query: str, score_style: str) -> list[dict[str, Any]]:
    params = {
        "q": query,
        "license": ",".join(sorted(ALLOWED_LICENSES)),
        "category": "music",
        "page_size": 40,
    }
    for attempt in range(2):
        response = requests.get(
            OPENVERSE_AUDIO_ENDPOINT,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=25,
        )
        if response.status_code == 429 and attempt == 0:
            # The anonymous quota is per IP and shared runners can be hot.
            # One short backoff is cheaper than a silent music downgrade.
            time.sleep(6.0)
            continue
        response.raise_for_status()
        payload = response.json()
        results = payload.get("results") if isinstance(payload, dict) else None
        return rank_candidates(results or [], score_style)
    return []


def _download(url: str, destination: str) -> bool:
    try:
        with requests.get(
            url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=60
        ) as response:
            response.raise_for_status()
            written = 0
            with open(destination, "wb") as handle:
                for chunk in response.iter_content(chunk_size=256 * 1024):
                    if not chunk:
                        continue
                    written += len(chunk)
                    if written > _MAX_DOWNLOAD_BYTES:
                        raise RuntimeError("Licensed score exceeded the download budget.")
                    handle.write(chunk)
        return os.path.isfile(destination) and os.path.getsize(destination) > 0
    except (requests.RequestException, OSError, RuntimeError) as error:
        print(f"Licensed score download failed: {error}")
        return False


def _render_bed(source: str, destination: str, duration_sec: float) -> bool:
    """Loop or trim the track to the reel length with fades and a limiter."""
    duration = max(10.0, float(duration_sec) + 2.0)
    fade_out_start = max(1.0, duration - 3.0)
    ffmpeg = _ffmpeg_executable()
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-stream_loop", "-1",
            "-i", source,
            "-t", str(duration),
            "-af",
            f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start}:d=3,"
            "alimiter=limit=0.9",
            "-c:a",
            "libmp3lame",
            "-b:a", "96k",
            destination,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )
    return os.path.isfile(destination) and os.path.getsize(destination) > 0


def fetch_licensed_score(
    duration_sec: float,
    out_path: str,
    *,
    score_style: str = "cinema",
    seed: str = "",
    topic: str = "",
) -> LicensedScore | None:
    """Download a CC0/CC-BY bed and return its credit line, or ``None``."""
    if os.environ.get("CINEMA_LICENSED_SCORE", "1").casefold() in {"0", "false", "no"}:
        return None
    if os.environ.get("CINEMA_OFFLINE") == "1":
        return None

    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for query in _query_terms(score_style)[:3]:
        try:
            found = _search(query, score_style)
        except (requests.RequestException, ValueError) as error:
            print(f"Licensed score search unavailable for {query!r}: {error}")
            found = []
        for item in found:
            url = str(item.get("url") or "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                candidates.append(item)
        if sum(
            1 for item in candidates if str(item.get("source", "")).casefold() == "jamendo"
        ) >= 3:
            break
    if not candidates:
        return None

    ranked = sorted(
        candidates, key=lambda item: (_score(item, score_style), _duration_ms(item)), reverse=True
    )
    best = _score(ranked[0], score_style)
    # Rotate across the whole credible band, not just the single top result,
    # otherwise every reel opens on the same track.
    band = [item for item in ranked[:6] if _score(item, score_style) >= best - 3] or ranked[:1]
    digest = hashlib.sha256(f"{seed}|{score_style}".encode("utf-8")).digest()
    chosen = band[digest[0] % len(band)]

    raw_path = out_path + ".source"
    if not _download(str(chosen.get("url")), raw_path):
        return None
    try:
        if not _render_bed(raw_path, out_path, duration_sec):
            return None
    except (OSError, subprocess.SubprocessError, RuntimeError) as error:
        print(f"Licensed score could not be prepared: {error}")
        return None
    finally:
        if os.path.exists(raw_path):
            os.remove(raw_path)

    return LicensedScore(
        path=out_path,
        title=str(chosen.get("title") or "").strip(),
        creator=str(chosen.get("creator") or "").strip(),
        licence=str(chosen.get("license") or "").strip().casefold(),
        landing_url=str(chosen.get("foreign_landing_url") or "").strip(),
        provider=str(chosen.get("source") or "openverse").strip(),
    )
