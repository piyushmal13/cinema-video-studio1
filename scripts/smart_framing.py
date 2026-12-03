"""Human-like framing for real stills.

Stock search engines return whatever aspect ratio the photographer uploaded.
A vertical reel then crops a landscape photo blindly and can cut a face in
half. This module crops downloaded stills to the final delivery aspect ratio,
choosing the crop window around the largest detected face (when OpenCV is
available), with sensible headroom and a centre fallback.

Pillow is the only required dependency. OpenCV is optional; without it the
module still produces a clean centre-weighted crop instead of leaving the
framing to the renderer.
"""
from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageOps

_TARGETS = {
    "vertical": (1080, 1920),
    "portrait": (1080, 1920),
    "shorts": (1080, 1920),
    "landscape": (1920, 1080),
    "widescreen": (1920, 1080),
}


def target_size(orientation: str) -> tuple[int, int]:
    return _TARGETS.get(str(orientation).casefold(), (1080, 1920))


def _face_center(image: Image.Image) -> tuple[float, float] | None:
    """Return the largest face centre as normalized coordinates, if OpenCV exists."""
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
    except Exception:
        return None
    try:
        probe = image.copy()
        probe.thumbnail((720, 720))
        array = np.asarray(probe.convert("RGB"))[:, :, ::-1]
        gray = cv2.cvtColor(array, cv2.COLOR_BGR2GRAY)
        cascade_path = os.path.join(
            getattr(cv2, "data", None).haarcascades
            if getattr(cv2, "data", None)
            else "",
            "haarcascade_frontalface_default.xml",
        )
        cascade = cv2.CascadeClassifier(cascade_path)
        if cascade.empty():
            return None
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(max(24, gray.shape[1] // 18), max(24, gray.shape[0] // 18)),
        )
        if len(faces) == 0:
            return None
        x, y, width, height = max(faces, key=lambda box: int(box[2]) * int(box[3]))
        return (
            (x + width / 2) / max(1, probe.width),
            (y + height / 2) / max(1, probe.height),
        )
    except Exception:
        return None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _save_format(path: Path) -> tuple[str, dict]:
    suffix = path.suffix.casefold()
    if suffix == ".png":
        return "PNG", {"optimize": True}
    if suffix == ".webp":
        return "WEBP", {"quality": 92, "method": 4}
    return "JPEG", {"quality": 92, "optimize": True, "progressive": True}


def frame_image(path: str | Path, orientation: str = "vertical") -> bool:
    """Crop/resize an image in place to the delivery aspect ratio.

    Returns True when the file was rewritten. Images already within two percent
    of the target aspect ratio are left untouched to avoid needless recompression.
    """
    target_path = Path(path)
    if not target_path.is_file() or target_path.stat().st_size < 1000:
        return False
    target_width, target_height = target_size(orientation)
    target_ratio = target_width / target_height
    temporary: Path | None = None
    try:
        with Image.open(target_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            width, height = image.size
            if width < 320 or height < 320:
                return False
            source_ratio = width / height
            if abs(source_ratio - target_ratio) / target_ratio <= 0.02:
                return False
            center_x, center_y = _face_center(image) or (0.5, 0.5)
            if source_ratio > target_ratio:
                crop_width = max(1, round(height * target_ratio))
                crop_height = height
                desired_x = center_x * width - crop_width / 2
                left = int(round(_clamp(desired_x, 0, width - crop_width)))
                box = (left, 0, left + crop_width, crop_height)
            else:
                crop_width = width
                crop_height = max(1, round(width / target_ratio))
                # Keep a little more space above the eyes than below the chin.
                desired_y = center_y * height - crop_height * 0.42
                top = int(round(_clamp(desired_y, 0, height - crop_height)))
                box = (0, top, crop_width, top + crop_height)
            framed = image.crop(box).resize(
                (target_width, target_height), Image.Resampling.LANCZOS
            )
            image_format, save_options = _save_format(target_path)
            temporary = target_path.with_name(
                f".{target_path.stem}.framed{target_path.suffix}"
            )
            framed.save(temporary, format=image_format, **save_options)
            os.replace(temporary, target_path)
            return True
    except (OSError, ValueError, TypeError):
        try:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        except OSError:
            pass
        return False
