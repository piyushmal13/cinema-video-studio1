from __future__ import annotations

import argparse
import json
import os
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import requests

try:
    from .telegram_master import prepare_telegram_master
except ImportError:
    from telegram_master import prepare_telegram_master


UPLOAD_TARGET_BYTES = 47 * 1024 * 1024
TELEGRAM_SAFE_BYTES = 40 * 1024 * 1024
PUBLIC_HOST_LIMIT_BYTES = 100_000_000
PUBLIC_HOST_EXPIRY_SECONDS = 172_800
PUBLIC_HOST_UPLOAD_URL = "https://tmpfiles.org/api/v1/upload"


def _compress_for_telegram(source: Path) -> Path:
    """Make a smaller local copy instead of immediately falling back to a link."""
    if source.stat().st_size <= TELEGRAM_SAFE_BYTES:
        return source
    try:
        report = prepare_telegram_master(source, limit_bytes=TELEGRAM_SAFE_BYTES)
    except (OSError, ValueError, TypeError) as error:
        print(f"Telegram-safe encoding skipped: {error}")
        return source
    if report.get("applied"):
        print(
            "Prepared Telegram-safe master: "
            f"{report['original_bytes'] / (1024 * 1024):.1f} MiB -> "
            f"{report['output_bytes'] / (1024 * 1024):.1f} MiB."
        )
        return Path(report["path"])
    print(f"Telegram-safe encoding unavailable: {report.get('reason', 'unknown reason')}")
    return source


def _valid_direct_url(url: str, hosts: set[str]) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in hosts:
        return None
    return url


def _upload_litterbox(video_path: Path, post: Callable) -> str | None:
    """Catbox Litterbox returns a plain direct URL with no advertising page."""
    try:
        with video_path.open("rb") as video_file:
            response = post(
                "https://litterbox.catbox.moe/resources/internals/api.php",
                data={"reqtype": "fileupload", "time": "72h"},
                files={"fileToUpload": (video_path.name, video_file, "video/mp4")},
                timeout=(15, 600),
            )
    except requests.RequestException:
        return None
    if getattr(response, "status_code", 500) >= 400:
        return None
    text = getattr(response, "text", "")
    if not isinstance(text, str):
        return None
    return _valid_direct_url(
        text.strip(),
        {"litterbox.catbox.moe", "files.catbox.moe"},
    )


def _upload_uguu(video_path: Path, post: Callable) -> str | None:
    try:
        with video_path.open("rb") as video_file:
            response = post(
                "https://uguu.se/upload.php",
                files={"files[]": (video_path.name, video_file, "video/mp4")},
                timeout=(15, 600),
            )
    except requests.RequestException:
        return None
    if getattr(response, "status_code", 500) >= 400:
        return None
    try:
        payload = response.json()
    except ValueError:
        return None
    files = payload.get("files") if isinstance(payload, dict) else None
    url = files[0].get("url") if isinstance(files, list) and files else None
    return _valid_direct_url(str(url or ""), {"n3.uguu.se", "uguu.se"})


def _upload_tmpfiles(video_path: Path, post: Callable) -> str | None:
    try:
        with video_path.open("rb") as video_file:
            response = post(
                PUBLIC_HOST_UPLOAD_URL,
                data={"expire": str(PUBLIC_HOST_EXPIRY_SECONDS)},
                files={"file": (video_path.name, video_file, "video/mp4")},
                timeout=(15, 600),
            )
    except requests.RequestException:
        return None
    if getattr(response, "status_code", 500) >= 400:
        return None
    try:
        payload = response.json()
    except ValueError:
        return None
    data = payload.get("data") if isinstance(payload, dict) else None
    url = data.get("url") if isinstance(data, dict) else None
    if not isinstance(url, str):
        return None
    # tmpfiles.org's returned URL is an advertiser-supported landing page.
    # /dl/ is the direct download route and must be used in Telegram.
    direct = url.replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
    return _valid_direct_url(direct, {"tmpfiles.org"})


def _upload_temporary_video(video_path: Path, post: Callable) -> str:
    errors = []
    for name, uploader in (
        ("Litterbox", _upload_litterbox),
        ("Uguu", _upload_uguu),
        ("Tmpfiles", _upload_tmpfiles),
    ):
        link = uploader(video_path, post)
        if link:
            print(f"Temporary direct video link hosted by {name}.")
            return link
        errors.append(name)
    raise RuntimeError(
        "No temporary host returned a valid direct download link "
        f"({', '.join(errors)})."
    )



def _telegram_message_fields(payload: dict[str, Any]) -> dict[str, Any]:
    message = payload.get("result")
    if not isinstance(message, dict):
        return {}
    video = message.get("video")
    video = video if isinstance(video, dict) else {}
    chat = message.get("chat")
    chat = chat if isinstance(chat, dict) else {}
    return {
        "telegram_message_id": message.get("message_id"),
        "telegram_message_date": message.get("date"),
        "telegram_video_file_id": video.get("file_id"),
        "telegram_video_file_unique_id": video.get("file_unique_id"),
        "telegram_chat_id": chat.get("id"),
    }


def _write_delivery_report(path: str | Path, payload: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(target)



def _send_public_host_link(
    video_path: Path,
    bot_token: str,
    chat_id: str,
    post: Callable,
    caption: str = "",
) -> dict[str, Any]:
    if video_path.stat().st_size > PUBLIC_HOST_LIMIT_BYTES:
        raise RuntimeError(
            "The video exceeds the temporary host's 100 MB file limit; "
            "render a smaller video to use this fallback."
        )

    link = _upload_temporary_video(video_path, post)
    telegram_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    message = (
        (caption.strip() + "\n\n") if caption.strip() else ""
    ) + "Telegram could not accept this large video. Direct download (no ad page): " + link
    try:
        message_response = post(
            telegram_url,
            data={"chat_id": chat_id, "text": message},
            timeout=(15, 30),
        )
    except requests.RequestException:
        raise RuntimeError(
            "The video was uploaded, but Telegram could not deliver its download link."
        ) from None

    if getattr(message_response, "status_code", 500) >= 400:
        raise RuntimeError(
            "The video was uploaded, but Telegram rejected the download-link message "
            f"(HTTP {message_response.status_code})."
        )
    try:
        message_result = message_response.json()
    except ValueError:
        message_result = {}
    if not isinstance(message_result, dict) or message_result.get("ok") is not True:
        raise RuntimeError(
            "The video was uploaded, but Telegram did not confirm the download-link message."
        )
    print("Sent a direct temporary video download link.")
    return {
        "method": "temporary_download_link",
        "download_host": urlparse(link).hostname,
        "delivered_bytes": video_path.stat().st_size,
        **_telegram_message_fields(message_result),
    }


def deliver_video(
    video_path: str | Path,
    bot_token: str,
    chat_id: str,
    *,
    post: Callable = requests.post,
    caption: str = "Your finished cinema film is ready.",
    thumbnail_path: str | Path | None = None,
) -> dict[str, Any]:
    original = Path(video_path)
    if not bot_token or not chat_id:
        raise ValueError("TELEGRAM_BOT_TOKEN and Telegram chat ID are required.")
    if not original.is_file() or original.stat().st_size == 0:
        raise FileNotFoundError(f"Rendered video is missing or empty: {original}")

    original_bytes = original.stat().st_size
    source = _compress_for_telegram(original)
    compression_applied = source.resolve() != original.resolve()

    if source.stat().st_size > UPLOAD_TARGET_BYTES:
        receipt = _send_public_host_link(source, bot_token, chat_id, post, caption)
        return {
            "confirmed": True,
            "original_file_name": original.name,
            "original_bytes": original_bytes,
            "delivered_file_name": source.name,
            "compression_applied": compression_applied,
            **receipt,
        }

    url = f"https://api.telegram.org/bot{bot_token}/sendVideo"
    files: dict[str, tuple] = {}
    with ExitStack() as stack:
        video_file = stack.enter_context(source.open("rb"))
        files["video"] = (source.name, video_file, "video/mp4")
        thumb = Path(thumbnail_path) if thumbnail_path else None
        if thumb and thumb.is_file() and 0 < thumb.stat().st_size <= 200_000:
            thumbnail_file = stack.enter_context(thumb.open("rb"))
            files["thumbnail"] = (thumb.name, thumbnail_file, "image/jpeg")
        try:
            response = post(
                url,
                data={
                    "chat_id": chat_id,
                    "caption": caption[:1024],
                    "supports_streaming": "true",
                },
                files=files,
                timeout=(15, 300),
            )
        except requests.RequestException:
            print("Telegram video upload was interrupted; switching to a temporary download link.")
            receipt = _send_public_host_link(source, bot_token, chat_id, post, caption)
            return {
                "confirmed": True,
                "original_file_name": original.name,
                "original_bytes": original_bytes,
                "delivered_file_name": source.name,
                "compression_applied": compression_applied,
                **receipt,
            }

    try:
        result = response.json()
    except ValueError:
        result = {}

    if response.status_code == 413 or (
        response.status_code >= 400
        and "request entity too large" in str(result).lower()
    ):
        receipt = _send_public_host_link(source, bot_token, chat_id, post, caption)
        return {
            "confirmed": True,
            "original_file_name": original.name,
            "original_bytes": original_bytes,
            "delivered_file_name": source.name,
            "compression_applied": compression_applied,
            **receipt,
        }

    if response.status_code >= 400:
        description = result.get("description") if isinstance(result, dict) else None
        raise RuntimeError(
            f"Telegram sendVideo failed with HTTP {response.status_code}"
            + (f": {description}" if description else ".")
        )
    if not isinstance(result, dict) or result.get("ok") is not True:
        description = result.get("description") if isinstance(result, dict) else None
        raise RuntimeError(
            "Telegram did not confirm delivery"
            + (f": {description}" if description else ".")
        )

    print(f"Telegram accepted the video ({source.stat().st_size / (1024 * 1024):.1f} MiB).")
    return {
        "confirmed": True,
        "method": "telegram_video",
        "original_file_name": original.name,
        "original_bytes": original_bytes,
        "delivered_file_name": source.name,
        "delivered_bytes": source.stat().st_size,
        "compression_applied": compression_applied,
        **_telegram_message_fields(result),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Send a rendered MP4 to Telegram or provide a temporary download link "
            "for large videos without transcoding."
        )
    )
    parser.add_argument("--video", default="out/final.mp4")
    parser.add_argument("--caption-file", default="")
    parser.add_argument("--thumbnail", default="out/cover.jpg")
    parser.add_argument("--report", default="out/telegram_delivery_report.json")
    args = parser.parse_args()
    caption = "Your finished cinema film is ready."
    if args.caption_file:
        caption_path = Path(args.caption_file)
        if caption_path.is_file():
            caption = caption_path.read_text(encoding="utf-8").strip() or caption
    thumbnail = Path(args.thumbnail)
    # Support both naming conventions: render-video.yml sets BOT_TOKEN/CHAT_ID
    # while full-production.yml sets TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID.
    bot_token = (
        os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        or os.environ.get("BOT_TOKEN", "").strip()
    )
    chat_id = (
        os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        or os.environ.get("CHAT_ID", "").strip()
    )
    try:
        receipt = deliver_video(
            args.video,
            bot_token,
            chat_id,
            caption=caption,
            thumbnail_path=thumbnail if thumbnail.is_file() else None,
        )
        report = {
            "schema_version": 1,
            "status": "confirmed",
            "confirmed": True,
            "confirmed_at_utc": datetime.now(timezone.utc).isoformat(),
            **receipt,
        }
    except Exception as error:
        _write_delivery_report(args.report, {
            "schema_version": 1,
            "status": "failed",
            "confirmed": False,
            "failed_at_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(error).__name__,
            "error": str(error)[:1200],
        })
        raise
    _write_delivery_report(args.report, report)
    print(f"Telegram delivery confirmation saved to {args.report}.")


if __name__ == "__main__":
    main()
