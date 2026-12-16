"""Publish approved posts through the official LinkedIn REST API, or return a manual export.

v2 hardening: transient failures (429/5xx/network) retry with exponential backoff,
every HTTP error carries a status and retryable flag, commentary is control-character
sanitised, and publish attempts are recorded by the engine for idempotency tracking.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

from . import security
from .config import Settings

MAX_COMMENTARY = 3000
RETRYABLE_STATUS = (408, 425, 429, 500, 502, 503, 504)


class PublishError(RuntimeError):
    """A publishing error with a safe, user-facing message."""

    def __init__(self, message: str, status: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


def build_commentary(post: dict[str, Any]) -> str:
    body = security.strip_control(str(post.get("body") or "")).strip()
    tags: list[str] = []
    for raw in post.get("hashtags") or []:
        tag = security.sanitize_tag(raw)
        if tag and tag not in tags:
            tags.append(tag)
    text = body + ("\n\n" + " ".join("#" + tag for tag in tags[:8]) if tags else "")
    if len(text) > MAX_COMMENTARY:
        text = text[: MAX_COMMENTARY - 1].rstrip() + "…"
    return text


def _auth_headers(settings: Settings) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {settings.linkedin_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
        "LinkedIn-Version": settings.linkedin_version,
    }


def _http(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    timeout: float = 30,
) -> dict[str, Any]:
    request = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return {
                "status": response.status,
                "headers": {key.lower(): value for key, value in response.headers.items()},
                "body": response.read(),
            }
    except urllib.error.HTTPError as exc:
        snippet = exc.read()[:300].decode("utf-8", errors="replace")
        raise PublishError(
            f"LinkedIn API error {exc.code}: {snippet}", status=exc.code, retryable=exc.code in RETRYABLE_STATUS
        ) from exc
    except urllib.error.URLError as exc:
        raise PublishError(f"Network error: {exc.reason}", status=None, retryable=True) from exc


def _with_retry(action: Callable[[], dict[str, Any]], settings: Settings) -> dict[str, Any]:
    attempts = 1 + max(0, settings.publish_retries)
    for attempt in range(attempts):
        try:
            return action()
        except PublishError as exc:
            if not exc.retryable or attempt >= attempts - 1:
                raise
            if settings.publish_backoff_seconds > 0:
                time.sleep(settings.publish_backoff_seconds * (2 ** attempt))
    raise PublishError("Publishing failed after retries.")


def _upload_image(settings: Settings, png_bytes: bytes) -> str:
    headers = _auth_headers(settings)
    init = _with_retry(
        lambda: _http(
            "POST",
            f"{settings.linkedin_api_base}/rest/images?action=initializeUpload",
            headers=headers,
            data=json.dumps({"initializeUploadRequest": {"owner": settings.linkedin_author_urn}}).encode("utf-8"),
        ),
        settings,
    )
    try:
        value = json.loads(init["body"].decode("utf-8", errors="replace") or "{}").get("value") or {}
    except json.JSONDecodeError as exc:
        raise PublishError("LinkedIn image upload initialization returned invalid JSON.") from exc
    upload_url = value.get("uploadUrl")
    image_urn = value.get("image")
    if not upload_url or not image_urn:
        raise PublishError("LinkedIn image upload initialization returned no uploadUrl or image URN.")
    uploaded = _http("PUT", upload_url, headers={"Content-Type": "image/png"}, data=png_bytes, timeout=60)
    if uploaded["status"] not in (200, 201, 202, 204):
        raise PublishError(f"LinkedIn image upload failed with HTTP {uploaded['status']}.")
    # Best effort: wait briefly for the image to become AVAILABLE before posting.
    encoded = urllib.parse.quote(image_urn, safe="")
    for attempt in range(5):
        try:
            probe = _http("GET", f"{settings.linkedin_api_base}/rest/images/{encoded}", headers=headers)
            info = json.loads(probe["body"].decode("utf-8", errors="replace") or "{}")
            if info.get("status") == "AVAILABLE":
                break
        except (PublishError, json.JSONDecodeError):
            break
        if attempt < 4:
            time.sleep(0.6)
    return image_urn


def publish(settings: Settings, post: dict[str, Any]) -> dict[str, Any]:
    """Publish one approved post. Returns a result dict; never raises for normal failures."""
    commentary = build_commentary(post)
    export = {
        "text": commentary,
        "hook": post.get("hook", ""),
        "image_file": post.get("image_file", ""),
        "image_png": post.get("image_png", ""),
    }
    if not settings.publisher_configured:
        return {
            "published": False,
            "mode": "manual",
            "message": "LinkedIn API credentials are not configured. Copy the text and download the visual to post it manually.",
            "export": export,
        }
    try:
        image_urn = ""
        png_name = str(post.get("image_png") or "")
        send_image = os.environ.get("PROFILEFORGE_PUBLISH_IMAGE", "1").strip().lower() not in ("0", "false", "no")
        if send_image and png_name:
            png_path = settings.images_dir / png_name
            if png_path.is_file():
                image_urn = _with_retry(lambda: {"image_urn": _upload_image(settings, png_path.read_bytes())}, settings)["image_urn"]
        payload: dict[str, Any] = {
            "author": settings.linkedin_author_urn,
            "commentary": commentary,
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
        }
        if image_urn:
            payload["content"] = {
                "media": {
                    "id": image_urn,
                    "altText": security.sanitize_model_text(post.get("image_prompt") or post.get("hook") or "Post visual", 120),
                }
            }
        response = _with_retry(
            lambda: _http(
                "POST",
                f"{settings.linkedin_api_base}/rest/posts",
                headers=_auth_headers(settings),
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            ),
            settings,
        )
        if response["status"] not in (200, 201):
            return {"published": False, "mode": "error", "message": f"LinkedIn returned HTTP {response['status']}.", "export": export}
        urn = response["headers"].get("x-restli-id", "")
        url = f"https://www.linkedin.com/feed/update/{urn}/" if urn else ""
        return {
            "published": True,
            "mode": "linkedin",
            "message": "Published to LinkedIn.",
            "post_urn": urn,
            "external_url": url,
            "export": None,
        }
    except PublishError as exc:
        return {"published": False, "mode": "error", "message": str(exc), "export": export}
    except Exception as exc:  # noqa: BLE001 - keep API responses safe
        return {"published": False, "mode": "error", "message": f"Publishing failed: {type(exc).__name__}", "export": export}
