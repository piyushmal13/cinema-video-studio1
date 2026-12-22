from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

try:
    from .visual_quality import audit_render
except ImportError:
    from visual_quality import audit_render


HASHTAGS = {
    "market_update": ["#MarketUpdate", "#GoldMarket", "#ForexMarkets", "#MacroNews"],
    "commercial": ["#BrandFilm", "#ProductStory", "#CreativeCampaign"],
    "explainer": ["#LearnSomething", "#Explained", "#VisualLearning"],
    "technology": ["#Technology", "#Innovation", "#TechExplained"],
    "travel": ["#TravelFilm", "#Explore", "#TravelStories"],
    "story": ["#Documentary", "#Storytelling", "#ShortFilm"],
    "general": ["#VideoStory", "#CreativeStudio", "#WatchAndLearn"],
}


def _safe_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _public_narration(value: Any) -> str:
    """Remove prompt instructions and script markers from public copy."""
    text = _safe_text(value)
    matches = list(re.finditer(
        r"(?:^|[\s/])(?:FULL\s+)?(?:SCRIPT|VOICEOVER|NARRATION)\s*:\s*",
        text,
    ))
    if matches:
        text = text[matches[-1].end():].strip()
    text = re.sub(r"(?is)\s*(?:END\s+SCRIPT|/ENDSCRIPT)\s*$", "", text).strip()
    text = re.sub(
        r"(?is)^\s*(?:use|read|speak)\b[^.!?]{0,80}\b(?:exact order|word for word)\b[.!?]?\s*",
        "",
        text,
    ).strip()
    return text


_DIRECTIVE_COPY_RE = re.compile(
    r"(?:^\s*(?:state|add|make|show|use|write|describe|create|include|avoid|keep|focus|open|tell|explain|highlight|mention|offer|close|end|repeat|change|provide|recommend|prompt)\b|"
    r"this episode's\b|\bavoid unsupported claims\b|\breel cannot fit\b|\bthen add context\b|"
    r"\bin the brief\b|\bexplicitly requested\b)",
    re.IGNORECASE,
)


def _public_directed_copy(value: Any) -> str:
    """Keep internal director instructions out of public captions and CTAs."""
    text = _safe_text(value)
    if not text or _DIRECTIVE_COPY_RE.search(text):
        return ""
    return text


def _hashtags(data: dict[str, Any]) -> list[str]:
    kind = _safe_text(data.get("topicKind")) or "general"
    tags = list(HASHTAGS.get(kind, HASHTAGS["general"]))
    if _safe_text(data.get("brandTag")).upper() == "IFXTRADES":
        tags.append("#IFXTrades")
    return tags[:6]


def build_social_package(data: dict[str, Any]) -> dict[str, Any]:
    title = _safe_text(data.get("title")) or "New video"
    if re.search(r"\b(?:use every word|exact order|SCRIPT\s*:)", title, re.I):
        title = "New video"
    elif title.casefold().startswith("every word"):
        title = title.split("|", 1)[-1].strip() or "New video"
    narration = _public_narration(data.get("narration"))
    if not narration:
        narration = "Watch the complete video for the full explanation."
    description = narration[:1200]
    kind = _safe_text(data.get("topicKind")) or "general"
    format_name = "9:16 vertical" if data.get("format") == "vertical" else "16:9 widescreen"
    hashtags = _hashtags(data)
    marketing = data.get("masterDirection", {}).get("marketing", {}) if isinstance(data.get("masterDirection"), dict) else {}
    directed_tags = [
        _safe_text(tag).lstrip("#")
        for tag in marketing.get("hashtags", [])
        if isinstance(tag, str) and _safe_text(tag)
    ]
    if directed_tags:
        hashtags = ["#" + tag for tag in dict.fromkeys(directed_tags)][:8]

    notes = []
    public_notes = []
    if kind == "market_update":
        disclaimer = (
            "Market information is time-sensitive and may be delayed. "
            "This is general information, not a personalised trading recommendation."
        )
        notes.append(disclaimer)
        public_notes.append(disclaimer)
    if data.get("degradedMode"):
        notes.append(
            "This version used the studio's degraded fallback because the primary script provider was unavailable."
        )
    provider = _safe_text(data.get("storyboardProvider"))
    if provider:
        notes.append(f"Production engine: {provider}")
    score_credit = _safe_text(data.get("ambientScoreCredit"))
    if score_credit:
        # CC BY (and politeness for CC0) requires the music credit to ship with
        # the reel, not just sit in the JSON.
        notes.append(score_credit)

    directed_caption = _public_directed_copy(marketing.get("caption"))
    directed_cta = _public_directed_copy(marketing.get("cta"))
    caption_parts = [directed_caption or title, description]
    if directed_cta and directed_cta.casefold() not in " ".join(caption_parts).casefold():
        caption_parts.append(directed_cta)
    for note in public_notes:
        if note not in " ".join(caption_parts):
            caption_parts.append(note)
    if score_credit and score_credit not in " ".join(caption_parts):
        caption_parts.append(score_credit)
    caption_parts.append(" ".join(hashtags))
    caption = "\n\n".join(part for part in caption_parts if part)
    caption = caption[:1000]

    source_text = _safe_text(data.get("researchContext"))
    source_urls = list(dict.fromkeys(re.findall(r"https?://[^\s,)]+", source_text)))[:10]
    source_suffix = ("\\n\\nSources: " + " ".join(source_urls)) if source_urls else ""
    youtube_description = (description + source_suffix).strip()
    public_tail = [*public_notes, *([score_credit] if score_credit else [])]
    if public_tail:
        youtube_description += "\\n\\n" + "\\n".join(dict.fromkeys(public_tail))
    platform_copy = {
        "instagram_reels": caption,
        "youtube_shorts": {
            "title": title[:100],
            "description": youtube_description[:5000],
        },
        "tiktok": (title + "\\n\\n" + " ".join(hashtags))[:2200],
    }
    return {
        "title": title,
        "description": description,
        "caption": caption,
        "hashtags": hashtags,
        "platform": ["Instagram Reels", "YouTube Shorts", "TikTok"],
        "platform_copy": platform_copy,
        "aspect_ratio": format_name,
        "topic_kind": kind,
        "brand": _safe_text(data.get("brandTag")),
        "input_mode": _safe_text(data.get("inputMode")),
        "storyboard_provider": provider,
        "degraded_mode": bool(data.get("degradedMode")),
        "notes": notes,
        "sources": source_urls,
    }


def create_cover(video_path: Path, output_path: Path, aspect: str) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            return False
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                ffmpeg, "-y", "-ss", "0.5", "-i", str(video_path),
                "-frames:v", "1",
                "-vf",
                "scale=320:320:force_original_aspect_ratio=decrease,"
                "pad=320:320:(ow-iw)/2:(oh-ih)/2",
                "-q:v", "5", str(output_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Cover-frame extraction failed: {error}")
        return False
    if not output_path.is_file() or output_path.stat().st_size > 200_000:
        output_path.unlink(missing_ok=True)
        return False
    return True


def run(video_path: str | Path, data_path: str | Path, output_dir: str | Path) -> dict[str, Any]:
    video = Path(video_path)
    video_data_path = Path(data_path)
    output = Path(output_dir)
    if not video.is_file() or not video.stat().st_size:
        raise FileNotFoundError(f"Rendered MP4 is missing: {video}")
    render_quality = audit_render(video)
    if not render_quality.get("passed"):
        raise RuntimeError(
            "Rendered MP4 failed delivery QA: "
            + "; ".join(render_quality.get("errors", []))
        )
    data = json.loads(video_data_path.read_text(encoding="utf-8"))
    package = build_social_package(data)
    package["render_quality"] = render_quality
    enhancement_path = output / "enhancement_report.json"
    if enhancement_path.is_file():
        try:
            package["master_enhancement"] = json.loads(
                enhancement_path.read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            package["master_enhancement"] = {"available": False}
    output.mkdir(parents=True, exist_ok=True)
    (output / "social_caption.md").write_text(
        f"# {package['title']}\n\n{package['description']}\n\n"
        + " ".join(package["hashtags"]) + "\n",
        encoding="utf-8",
    )
    (output / "telegram_caption.txt").write_text(package["caption"], encoding="utf-8")
    cover_path = output / "cover.jpg"
    if create_cover(video, cover_path, package["aspect_ratio"]):
        package["cover"] = str(cover_path)
    else:
        package["cover"] = None
    package["render_quality"] = render_quality
    package_path = output / "social_package.json"
    package["delivery_manifest"] = str(output / "delivery_manifest.json")
    package_path.write_text(
        json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    # Create a verifiable hand-off manifest for Telegram and downstream schedulers.
    required_artifacts = {
        "video": video,
        "telegram_caption": output / "telegram_caption.txt",
        "social_caption": output / "social_caption.md",
        "social_package": package_path,
    }
    artifacts = {}
    for name, artifact_path in required_artifacts.items():
        if artifact_path.is_file() and artifact_path.stat().st_size > 0:
            digest = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
            artifacts[name] = {
                "path": str(artifact_path),
                "size_bytes": artifact_path.stat().st_size,
                "sha256": digest,
                "verified": True,
            }
        else:
            artifacts[name] = {"path": str(artifact_path), "verified": False}
    if cover_path.is_file() and cover_path.stat().st_size > 0:
        artifacts["cover"] = {
            "path": str(cover_path),
            "size_bytes": cover_path.stat().st_size,
            "sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
            "verified": True,
        }
    manifest = {
        "schema_version": 1,
        "delivery_ready": all(artifacts[name]["verified"] for name in required_artifacts),
        "artifacts": artifacts,
    }
    (output / "delivery_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"Prepared social package: {package['title']} | "
        f"{len(package['hashtags'])} tags | cover={'yes' if package['cover'] else 'no'}"
    )
    return package


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate platform post copy and a cover frame.")
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--data", default="public/video_data.json")
    parser.add_argument("--output-dir", default="out")
    args = parser.parse_args()
    run(args.video, args.data, args.output_dir)


if __name__ == "__main__":
    main()
