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


def _salient_center(image: Image.Image) -> tuple[float, float] | None:
    """Find the visually strongest area without a face or a model.

    The image is reduced to a small luminance grid. Cells with strong edges and
    local contrast (text, products, screens, people) receive more weight than
    empty sky or blurred background, and the weighted centre becomes the crop
    anchor. This is a framing heuristic, not object recognition.
    """
    try:
        from PIL import ImageFilter
        probe = ImageOps.grayscale(image.copy())
        probe.thumbnail((64, 64))
        edges = probe.filter(ImageFilter.FIND_EDGES)
        width, height = probe.size
        if width < 4 or height < 4:
            return None
        pixels = list(edges.getdata())
        total_weight = 0.0
        sum_x = 0.0
        sum_y = 0.0
        for y in range(1, height - 1):
            for x in range(1, width - 1):
                value = pixels[y * width + x]
                if value < 18:
                    continue
                # Centre-weighted so a busy corner cannot pull the crop away.
                edge_bias = 0.55 + 0.45 * (1.0 - abs(x / (width - 1) - 0.5) * 2.0)
                weight = (value - 12) * edge_bias
                total_weight += weight
                sum_x += weight * x
                sum_y += weight * y
        if total_weight <= 0:
            return None
        return (
            (sum_x / total_weight) / max(1, width - 1),
            (sum_y / total_weight) / max(1, height - 1),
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


def focus_track(path: str | Path) -> dict | None:
    """Estimate a start/end camera focus path from image saliency.

    Returns normalized focus anchors for the first and last third of a shot.
    The renderer uses this path for measured pan/tilt and crop tracking.
    """
    target_path = Path(path)
    if not target_path.is_file() or target_path.stat().st_size < 1000:
        return None
    try:
        with Image.open(target_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((640, 640))
            width, height = image.size
            if width < 60 or height < 60:
                return None
            regions = (
                (0, 0, int(width * 0.58), height),
                (int(width * 0.42), 0, width, height),
                (0, 0, width, int(height * 0.58)),
                (0, int(height * 0.42), width, height),
            )
            points: list[tuple[float, float]] = []
            for box in regions:
                point = _salient_center(image.crop(box))
                if point is None:
                    continue
                left = box[0] / max(1, width)
                top = box[1] / max(1, height)
                rw = (box[2] - box[0]) / max(1, width)
                rh = (box[3] - box[1]) / max(1, height)
                points.append((left + point[0] * rw, top + point[1] * rh))
            if len(points) < 2:
                return None
            start_x = _clamp((points[0][0] + points[2][0]) / 2, 0.15, 0.85)
            start_y = _clamp((points[0][1] + points[2][1]) / 2, 0.15, 0.85)
            end_x = _clamp((points[1][0] + points[3][0]) / 2, 0.15, 0.85)
            end_y = _clamp((points[1][1] + points[3][1]) / 2, 0.15, 0.85)
            spread = ((end_x - start_x) ** 2 + (end_y - start_y) ** 2) ** 0.5
            return {
                "start": {"x": round(start_x, 3), "y": round(start_y, 3)},
                "end": {"x": round(end_x, 3), "y": round(end_y, 3)},
                "confidence": round(_clamp(0.55 + min(0.35, spread * 2.2), 0.55, 0.9), 2),
                "source": "saliency_path",
            }
    except (OSError, ValueError, TypeError):
        return None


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
            face = _face_center(image)
            if face is not None:
                center_x, center_y = face
            else:
                salient = _salient_center(image)
                if salient is None:
                    center_x, center_y = 0.5, 0.5
                else:
                    # Blend with the centre so a single busy edge stays balanced.
                    center_x = _clamp(salient[0] * 0.72 + 0.5 * 0.28, 0.12, 0.88)
                    center_y = _clamp(salient[1] * 0.72 + 0.5 * 0.28, 0.12, 0.88)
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
