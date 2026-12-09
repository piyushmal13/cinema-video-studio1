"""Cinema Studio - Advanced Stock Video & B-Roll Retrieval Engine.

Integrates free, open-source and API-driven high-definition real video sources:
1. Pexels Video API (Free tier: 200 requests/hour, high-definition real cinematography)
2. Pixabay Video API (Free tier: 100 requests/minute, 1080p/4K real MP4 clips)
3. Wikimedia Commons Open Video (CC0 / Public Domain documentary footage)
4. Internet Archive Open Movies (Public Domain historical & documentary clips)
5. Topic-to-Concrete-Subject Resolution (converts abstract topics to physical cinematography queries)

Ensures every generated scene can receive REAL, understandable, broadcast-quality video footage
instead of defaulting to static still photos.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any, Optional

import requests

if __package__:
    from .key_rotation import KeyPool, keys_from_env, split_keys
    from .media_relevance import score_media_candidate
else:
    from key_rotation import KeyPool, keys_from_env, split_keys
    from media_relevance import score_media_candidate

_USER_AGENT = "CinemaVideoStudio/3.0 (Production House Engine; +https://github.com/piyushmal13/cinema-video-studio1)"
_STOCK_POOLS: dict[tuple[str, tuple[str, ...]], KeyPool] = {}


def _stock_pool(provider: str, api_key: Optional[str] = None) -> KeyPool:
    keys = tuple(split_keys(api_key)) if api_key else tuple(
        keys_from_env(f"{provider}_API_KEY")
    )
    cache_key = (provider, keys)
    pool = _STOCK_POOLS.get(cache_key)
    if pool is None:
        pool = KeyPool(list(keys))
        _STOCK_POOLS[cache_key] = pool
    return pool


def has_stock_video_keys() -> bool:
    """True when at least one Pexels or Pixabay key is configured."""
    return bool(keys_from_env("PEXELS_API_KEY") or keys_from_env("PIXABAY_API_KEY"))


def _rotated(items: list, variation: str) -> list:
    """Start from a job-scoped offset instead of always taking result number one."""
    if not variation or len(items) <= 1:
        return list(items)
    offset = int(hashlib.sha256(variation.encode("utf-8")).hexdigest()[:8], 16) % len(items)
    return list(items[offset:] + items[:offset])


def _recently_used(ledger, fingerprint: str, job_id: str) -> bool:
    return bool(ledger and fingerprint and ledger.seen_recently(fingerprint, job_id=job_id))


def _remember(ledger, fingerprint: str, job_id: str, query: str, source: str) -> None:
    if ledger and fingerprint:
        ledger.remember(fingerprint, job_id=job_id, query=query, source=source)

# Concrete physical visual mapping for abstract topics
# Prevents generic "girl/portrait" or confusing abstract visuals
_ABSTRACT_TO_CONCRETE_MAP = {
    "market": "stock exchange trading floor electronic ticker screen",
    "markets": "financial district skyscrapers illuminated at dusk",
    "economy": "cargo container shipping port crane logistics",
    "finance": "bank building architecture marble columns vault",
    "inflation": "currency banknotes counting machine cash economy",
    "trading": "multi monitor workstation financial charts glowing",
    "algorithm": "server rack blinking green and blue led lights datacenter",
    "ai": "semiconductor silicon microchip glowing circuit traces",
    "artificial intelligence": "neural network server room high tech datacenter",
    "crypto": "hardware cryptocurrency mining rigs cooling fans",
    "cryptocurrency": "hardware cryptocurrency mining rigs cooling fans",
    "bitcoin": "gold physical commemorative bitcoin coin macro studio",
    "gold": "pure gold bullion bars stacked in secure vault lighting",
    "xauusd": "gold bullion bars reflections dramatic cinematic studio",
    "technology": "high tech laboratory cleanroom robotic arm movement",
    "software": "software engineer screen dark mode code compilation",
    "growth": "modern architectural skyline time lapse clouds moving",
    "success": "metropolitan city highway traffic long exposure lights",
    "security": "digital padlock encryption binary data stream monitor",
    "cloud": "hyper scale cloud datacenter corridor servers humming",
    "network": "fiber optic glowing glass cables data transmission macro",
    "database": "high performance database server rack optical drives",
    "science": "scientific laboratory glassware amber liquids macro",
    "nature": "aerial drone mountain forest landscape sunrise mist",
    "travel": "scenic coastal highway aerial view ocean waves",
}


def resolve_concrete_subject(query: str) -> str:
    """Transform abstract concepts into concrete, physical objects and scenes."""
    cleaned = re.sub(r"[^\w\s-]", " ", query.lower()).strip()
    words = cleaned.split()
    
    # Prefer specific market instruments before broad category words.
    # Otherwise "gold market" is incorrectly rewritten as generic stock-exchange footage.
    specific_subjects = (
        (("xauusd",), "gold bullion bars reflections dramatic cinematic studio"),
        (("gold",), "pure gold bullion bars stacked in secure vault lighting"),
        (("bitcoin",), _ABSTRACT_TO_CONCRETE_MAP["bitcoin"]),
        (("crypto", "cryptocurrency"), _ABSTRACT_TO_CONCRETE_MAP["cryptocurrency"]),
    )
    for needles, mapped in specific_subjects:
        if any(needle in words for needle in needles):
            return mapped

    # Check multi-word mappings before broad single-word fallbacks.
    for i in range(len(words) - 1):
        bigram = f"{words[i]} {words[i+1]}"
        if bigram in _ABSTRACT_TO_CONCRETE_MAP:
            return _ABSTRACT_TO_CONCRETE_MAP[bigram]
    for word in words:
        if word in _ABSTRACT_TO_CONCRETE_MAP:
            return _ABSTRACT_TO_CONCRETE_MAP[word]

    # Filter out stop words and portrait-inducing terms
    rejected_terms = {
        "girl", "woman", "man", "person", "human", "face", "portrait", "headshot",
        "model", "posing", "activity", "hands", "closeup", "shot", "cinematic",
        "documentary", "footage", "wide", "angle", "photorealistic", "realistic",
    }
    filtered = [w for w in words if w not in rejected_terms and len(w) > 2]
    
    if filtered:
        return " ".join(filtered[:4])
    return "cinematic cityscape architecture metropolitan lights"


def _ffmpeg_path() -> str:
    path = shutil.which("ffmpeg")
    if not path:
        try:
            import imageio_ffmpeg
            path = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            pass
    return path or "ffmpeg"


def trim_and_scale_clip(
    source_path: str,
    output_path: str,
    orientation: str = "portrait",
    target_duration: float = 6.0,
) -> bool:
    """Scale, crop, and transcode video clip to exact aspect ratio and safe fast-start MP4."""
    width, height = (1080, 1920) if orientation == "portrait" else (1920, 1080)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    ffmpeg = _ffmpeg_path()
    
    try:
        cmd = [
            ffmpeg, "-y",
            "-i", source_path,
            "-t", str(target_duration),
            "-map", "0:v:0",
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-an",
            "-movflags", "+faststart",
            output_path,
        ]
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=45,
        )
        return os.path.isfile(output_path) and os.path.getsize(output_path) > 10_000
    except (subprocess.SubprocessError, OSError, subprocess.TimeoutExpired) as err:
        print(f"[StockVideo] FFmpeg trim failed: {err}")
        return False


def fetch_pexels_video(
    query: str,
    output_path: str,
    orientation: str = "portrait",
    api_key: Optional[str] = None,
    variation: str = "",
    job_id: str = "",
    ledger=None,
) -> bool:
    """Search and download real B-roll video from Pexels Video API."""
    pool = _stock_pool("PEXELS", api_key)
    if not pool:
        return False

    concrete = resolve_concrete_subject(query)
    pex_orientation = "portrait" if orientation == "portrait" else "landscape"
    url = f"https://api.pexels.com/videos/search?query={urllib.parse.quote(concrete)}&orientation={pex_orientation}&per_page=5"

    try:
        payload = None
        for key in pool.candidates():
            res = requests.get(
                url,
                headers={"Authorization": key, "User-Agent": _USER_AGENT},
                timeout=(5, 12),
            )
            if res.status_code == 200:
                pool.mark_success(key)
                payload = res.json()
                break
            print(
                f"[StockVideo] Pexels key {key[:4]}… returned HTTP "
                f"{res.status_code}; rotating."
            )
            if res.status_code in {401, 403, 402, 429, 500, 502, 503, 504}:
                pool.mark_failure(key, res.status_code)
                continue
            break
        if payload is None:
            return False

        videos = payload.get("videos", [])
        if not videos:
            return False

        # Pick the best resolution file, rotating the candidate order per job so
        # the same brief does not receive the same top-ranked clip every time.
        for video in _rotated(videos, variation):
            fingerprint = ""
            if ledger is not None:
                fingerprint = ledger.pexels_fingerprint(str(video.get("id", "")))
                if _recently_used(ledger, fingerprint, job_id):
                    continue
            files = video.get("video_files", [])
            if not files:
                continue
            # Sort by resolution, preference for 720p to 1080p
            sorted_files = sorted(
                files,
                key=lambda f: abs((f.get("width", 0) or 0) * (f.get("height", 0) or 0) - (1080 * 1920)),
            )
            download_url = sorted_files[0].get("link")
            if not download_url:
                continue

            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                tmp_path = tmp.name

            try:
                dl_res = requests.get(
                    download_url,
                    headers={"User-Agent": _USER_AGENT},
                    stream=True,
                    timeout=(5, 25),
                )
                if dl_res.status_code == 200:
                    with open(tmp_path, "wb") as f:
                        for chunk in dl_res.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                    if trim_and_scale_clip(tmp_path, output_path, orientation):
                        _remember(ledger, fingerprint, job_id, concrete, "pexels")
                        print(f"[StockVideo] Downloaded and formatted Pexels video clip for '{concrete}'")
                        return True
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
    except Exception as err:
        print(f"[StockVideo] Pexels query error: {err}")
    return False


def fetch_pixabay_video(
    query: str,
    output_path: str,
    orientation: str = "portrait",
    api_key: Optional[str] = None,
    variation: str = "",
    job_id: str = "",
    ledger=None,
) -> bool:
    """Search and download real B-roll video from Pixabay Video API."""
    pool = _stock_pool("PIXABAY", api_key)
    if not pool:
        return False

    concrete = resolve_concrete_subject(query)
    base_url = (
        f"https://pixabay.com/api/videos/?q={urllib.parse.quote(concrete)}"
        f"&video_type=film&safesearch=true&per_page=5"
    )

    try:
        payload = None
        for key in pool.candidates():
            res = requests.get(
                f"{base_url}&key={urllib.parse.quote(key)}",
                headers={"User-Agent": _USER_AGENT},
                timeout=(5, 12),
            )
            if res.status_code == 200:
                pool.mark_success(key)
                payload = res.json()
                break
            print(
                f"[StockVideo] Pixabay key {key[:4]}… returned HTTP "
                f"{res.status_code}; rotating."
            )
            if res.status_code in {401, 403, 402, 429, 500, 502, 503, 504}:
                pool.mark_failure(key, res.status_code)
                continue
            break
        if payload is None:
            return False

        hits = payload.get("hits", [])
        if not hits:
            return False

        ranked_hits = []
        for hit in hits:
            relevance = score_media_candidate(
                query, title=hit.get("tags", ""), description=hit.get("pageURL", ""),
                topic_kind=os.environ.get("CINEMA_TOPIC_KIND", ""),
            )
            if relevance["accepted"]:
                ranked_hits.append((relevance["score"], hit))
        ranked_hits.sort(key=lambda item: item[0], reverse=True)
        for _, hit in _rotated([item[1] for item in ranked_hits], variation):
            fingerprint = ""
            if ledger is not None:
                fingerprint = ledger.pixabay_fingerprint(str(hit.get("id", "")))
                if _recently_used(ledger, fingerprint, job_id):
                    continue
            videos = hit.get("videos", {})
            # Prefer 'medium' or 'large'
            choice = videos.get("medium") or videos.get("large") or videos.get("small")
            if not choice or not choice.get("url"):
                continue

            download_url = choice["url"]
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                tmp_path = tmp.name

            try:
                dl_res = requests.get(download_url, stream=True, timeout=(5, 25))
                if dl_res.status_code == 200:
                    with open(tmp_path, "wb") as f:
                        for chunk in dl_res.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                    if trim_and_scale_clip(tmp_path, output_path, orientation):
                        _remember(ledger, fingerprint, job_id, concrete, "pixabay")
                        print(f"[StockVideo] Downloaded and formatted Pixabay video clip for '{concrete}'")
                        return True
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
    except Exception as err:
        print(f"[StockVideo] Pixabay query error: {err}")
    return False


def _archive_license(meta: dict[str, Any]) -> dict[str, str] | None:
    """Return provenance only for explicitly reusable commercial licenses."""
    record = meta.get("metadata", {}) if isinstance(meta, dict) else {}
    if not isinstance(record, dict):
        return None
    license_url = str(record.get("licenseurl") or record.get("license_url") or "").strip()
    rights = str(record.get("rights") or "").strip()
    normalized_url = license_url.casefold().replace("http://", "https://")
    normalized_rights = re.sub(r"[^a-z0-9]+", "", rights.casefold())
    allowed = (
        "creativecommons.org/publicdomain/zero/" in normalized_url
        or "creativecommons.org/licenses/by/" in normalized_url
        or "creativecommons.org/licenses/by-sa/" in normalized_url
        or "publicdomain" in normalized_rights
        or normalized_rights in {"cc0", "creativecommonszero"}
    )
    if not allowed or "/by-nc" in normalized_url or "/by-nd" in normalized_url:
        return None
    label = (
        "CC0" if "publicdomain/zero" in normalized_url or normalized_rights in {"cc0", "creativecommonszero"}
        else "PUBLIC DOMAIN" if "publicdomain" in normalized_rights
        else "CC BY-SA" if "/by-sa/" in normalized_url
        else "CC BY"
    )
    return {
        "license": label,
        "license_url": license_url or "https://creativecommons.org/publicdomain/mark/1.0/",
        "attribution": str(record.get("creator") or record.get("contributor") or "Internet Archive contributor"),
        "title": str(record.get("title") or ""),
    }


def fetch_archive_org_clip(
    query: str,
    output_path: str,
    orientation: str = "portrait",
    variation: str = "",
    job_id: str = "",
    ledger=None,
) -> bool:
    """Search Internet Archive for public domain movie footage matching the concrete subject."""
    concrete = resolve_concrete_subject(query)
    terms = [t for t in concrete.split() if len(t) > 2][:3]
    if not terms:
        return False
        
    search_q = " OR ".join(f"title:{t} OR subject:{t}" for t in terms)
    try:
        res = requests.get(
            "https://archive.org/advancedsearch.php",
            params={
                "q": f"mediatype:movies AND ({search_q})",
                "fl[]": ["identifier", "title", "description", "subject"],
                "rows": 4,
                "page": 1,
                "output": "json",
            },
            headers={"User-Agent": _USER_AGENT},
            timeout=(5, 10),
        )
        if res.status_code != 200:
            return False
            
        docs = res.json().get("response", {}).get("docs", [])
        ranked_docs = []
        for doc in docs:
            relevance = score_media_candidate(
                query, title=doc.get("title", ""),
                description=doc.get("description", ""),
                tags=doc.get("subject", ""),
                topic_kind=os.environ.get("CINEMA_TOPIC_KIND", ""),
            )
            if relevance["accepted"]:
                ranked_docs.append((relevance["score"], doc))
        ranked_docs.sort(key=lambda item: item[0], reverse=True)
        # _rotated returns the documents themselves; unpacking a dict here raised
        # "too many values to unpack" and silently disabled this source.
        for doc in _rotated([item[1] for item in ranked_docs], variation):
            identifier = doc.get("identifier", "")
            if not identifier:
                continue
            fingerprint = ledger.archive_fingerprint(identifier) if ledger is not None else ""
            if _recently_used(ledger, fingerprint, job_id):
                continue
            meta_res = requests.get(
                f"https://archive.org/metadata/{identifier}",
                headers={"User-Agent": _USER_AGENT},
                timeout=(5, 10),
            )
            if meta_res.status_code != 200:
                continue
            meta = meta_res.json()
            rights = _archive_license(meta)
            if not rights:
                continue
            files = meta.get("files", [])
            mp4_candidates = [
                f for f in files
                if str(f.get("name", "")).lower().endswith(".mp4")
                and 0 < int(f.get("size", 0) or 0) <= 25 * 1024 * 1024
            ]
            for candidate in sorted(mp4_candidates, key=lambda x: int(x.get("size", 0))):
                enc_name = urllib.parse.quote(candidate["name"], safe="")
                dl_url = f"https://archive.org/download/{identifier}/{enc_name}"
                with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                    tmp_path = tmp.name
                try:
                    dl_res = requests.get(dl_url, stream=True, timeout=(5, 25))
                    if dl_res.status_code == 200:
                        with open(tmp_path, "wb") as f:
                            for chunk in dl_res.iter_content(chunk_size=65536):
                                if chunk:
                                    f.write(chunk)
                        if trim_and_scale_clip(tmp_path, output_path, orientation):
                            provenance = {
                                "provider": "Internet Archive",
                                "source_url": dl_url,
                                "file_page": f"https://archive.org/details/{identifier}",
                                **rights,
                                "commercial_use_screened": True,
                            }
                            Path(output_path + ".license.json").write_text(
                                json.dumps(provenance, ensure_ascii=False, indent=2),
                                encoding="utf-8",
                            )
                            _remember(ledger, fingerprint, job_id, concrete, "archive.org")
                            print(f"[StockVideo] Licensed Archive.org footage retrieved for '{concrete}' ({rights['license']})")
                            return True
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
    except Exception as err:
        print(f"[StockVideo] Archive.org query error: {err}")
    return False




def fetch_wikimedia_commons_clip(
    query: str,
    output_path: str,
    orientation: str = "portrait",
    variation: str = "",
    job_id: str = "",
    ledger=None,
) -> bool:
    """Retrieve a commercially reusable Commons video and preserve its attribution.

    Only public-domain, CC0, CC-BY and CC-BY-SA assets are accepted. Non-commercial
    and no-derivatives licenses are deliberately excluded for brand campaigns.
    """
    concrete = resolve_concrete_subject(query)
    terms = [term for term in re.findall(r"[\w-]+", concrete) if len(term) > 2][:5]
    if not terms:
        return False

    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": "filetype:video " + " ".join(terms),
        "gsrnamespace": 6,
        "gsrlimit": 10,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|mime",
    }
    try:
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params=params,
            headers={"User-Agent": _USER_AGENT},
            timeout=(5, 12),
        )
        if response.status_code != 200:
            return False
        payload = response.json()
        query_payload = payload.get("query", {}) if isinstance(payload, dict) else {}
        pages = query_payload.get("pages", {}) if isinstance(query_payload, dict) else {}
        candidates = [page for page in pages.values() if isinstance(page, dict)] if isinstance(pages, dict) else []
        candidates = _rotated(candidates, variation)
        ranked_pages = []
        for page in candidates:
            info_rows = page.get("imageinfo") or []
            if not isinstance(info_rows, list) or not info_rows or not isinstance(info_rows[0], dict):
                continue
            metadata = info_rows[0].get("extmetadata") or {}
            if not isinstance(metadata, dict):
                metadata = {}
            def candidate_meta(key: str) -> str:
                value = metadata.get(key, {})
                if isinstance(value, dict):
                    return re.sub(r"<[^>]+>", "", html.unescape(str(value.get("value", ""))))
                return str(value or "")
            relevance = score_media_candidate(
                query, title=page.get("title", ""),
                description=candidate_meta("ImageDescription"),
                tags=candidate_meta("Categories"),
                topic_kind=os.environ.get("CINEMA_TOPIC_KIND", ""),
            )
            # Commons search already constrains results with the concrete query.
            # Retain a candidate with an exact subject-token match even when its
            # long descriptive metadata lowers the blended precision score.
            print(
                f"[StockVideo] Commons relevance {relevance['score']:.3f} "
                f"for {page.get('title', 'untitled')}: matched={relevance['matched_terms']}"
            )
            if relevance["accepted"] or relevance["matched_terms"]:
                ranked_pages.append((relevance["score"], page))
        ranked_pages.sort(key=lambda item: item[0], reverse=True)
        if not ranked_pages:
            print(f"[StockVideo] Commons found {len(candidates)} candidate(s) but none matched the subject '{query}'.")
        for page in _rotated([item[1] for item in ranked_pages], variation):
            info_rows = page.get("imageinfo") or []
            if not isinstance(info_rows, list) or not info_rows or not isinstance(info_rows[0], dict):
                continue
            info = info_rows[0]
            mime = str(info.get("mime", "")).lower()
            source_url = str(info.get("url", ""))
            if not mime.startswith("video/") or not source_url.startswith("https://upload.wikimedia.org/"):
                print(f"[StockVideo] Commons skipped non-video or non-Commons source: {mime or 'unknown mime'}.")
                continue
            try:
                size = int(info.get("size", 0) or 0)
            except (TypeError, ValueError):
                size = 0
            if size <= 0 or size > 100 * 1024 * 1024:
                print(f"[StockVideo] Commons skipped asset outside size limits ({size} bytes).")
                continue

            metadata = info.get("extmetadata") or {}
            if not isinstance(metadata, dict):
                continue
            def meta_value(key: str) -> str:
                value = metadata.get(key, {})
                if isinstance(value, dict):
                    return re.sub(r"<[^>]+>", "", html.unescape(str(value.get("value", "")))).strip()
                return str(value or "").strip()

            license_name = meta_value("LicenseShortName")
            license_url = meta_value("LicenseUrl")
            normalized = re.sub(r"[^a-z0-9]+", "", license_name.casefold())
            allowed = (
                normalized in {"cc0", "cc01", "publicdomain", "pd"}
                or normalized.startswith("ccby")
                or normalized.startswith("ccbysa")
            )
            if not allowed or "nc" in normalized or "nd" in normalized:
                print(f"[StockVideo] Commons skipped unapproved licence: {license_name or 'missing licence'}.")
                continue

            title = str(page.get("title", ""))
            artist = meta_value("Artist")
            credit = meta_value("Credit")
            attribution = artist or credit or "Wikimedia Commons contributor"
            description = meta_value("ImageDescription")
            fingerprint = hashlib.sha256(source_url.encode("utf-8")).hexdigest()
            if _recently_used(ledger, fingerprint, job_id):
                continue

            with tempfile.NamedTemporaryFile(suffix=Path(source_url).suffix or ".video", delete=False) as tmp:
                tmp_path = tmp.name
            try:
                download = requests.get(
                    source_url,
                    headers={"User-Agent": _USER_AGENT},
                    stream=True,
                    timeout=(5, 30),
                )
                if download.status_code != 200:
                    print(f"[StockVideo] Commons download returned HTTP {download.status_code}.")
                    continue
                total = 0
                with open(tmp_path, "wb") as target:
                    for chunk in download.iter_content(chunk_size=65536):
                        if not chunk:
                            continue
                        total += len(chunk)
                        if total > 100 * 1024 * 1024:
                            break
                        target.write(chunk)
                if total <= 0 or total > 100 * 1024 * 1024:
                    print(f"[StockVideo] Commons download was empty or exceeded the size limit ({total} bytes).")
                    continue
                if not trim_and_scale_clip(tmp_path, output_path, orientation):
                    print("[StockVideo] Commons clip could not be trimmed into the requested format.")
                    continue

                provenance = {
                    "provider": "Wikimedia Commons",
                    "source_url": source_url,
                    "file_page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":/"),
                    "title": title,
                    "license": license_name,
                    "license_url": license_url,
                    "attribution": attribution,
                    "description": description,
                    "commercial_use_screened": True,
                }
                Path(output_path + ".license.json").write_text(
                    json.dumps(provenance, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                _remember(ledger, fingerprint, job_id, concrete, "wikimedia-commons")
                print(f"[StockVideo] Licensed Wikimedia Commons footage retrieved for '{concrete}' ({license_name})")
                return True
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
    except Exception as error:
        print(f"[StockVideo] Wikimedia Commons query error: {type(error).__name__}: {error}")
    return False


def fetch_best_real_video(
    query: str,
    output_path: str,
    orientation: str = "portrait",
    variation: str = "",
    job_id: str = "",
    ledger=None,
) -> bool:
    """Waterfall across paid-key-free and configured providers for genuine video footage."""
    options = {
        "variation": variation,
        "job_id": job_id,
        "ledger": ledger,
    }
    # 1. Pexels
    if fetch_pexels_video(query, output_path, orientation, **options):
        return True
    # 2. Pixabay
    if fetch_pixabay_video(query, output_path, orientation, **options):
        return True
    # 3. Wikimedia Commons: public API, license screened, attribution preserved.
    if fetch_wikimedia_commons_clip(query, output_path, orientation, **options):
        return True
    # 4. Internet Archive: last-resort historical/public-domain footage.
    if fetch_archive_org_clip(query, output_path, orientation, **options):
        return True
    return False
