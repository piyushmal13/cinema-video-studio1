"""Deterministic post visual renderer. SVG always; PNG when Pillow is installed."""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path
from typing import Any

WIDTH, HEIGHT = 1200, 627

PALETTES = [
    {"a": "#0b1220", "b": "#0f3d3e", "accent": "#f2b84b", "text": "#fdfcf7", "muted": "#b9c6c9"},
    {"a": "#1b1230", "b": "#3b1c4a", "accent": "#ffb86b", "text": "#fff8f2", "muted": "#d6c6dc"},
    {"a": "#0f1f33", "b": "#123b5c", "accent": "#6ee7d8", "text": "#f4fbff", "muted": "#b6cbdd"},
    {"a": "#25150f", "b": "#5b2c1d", "accent": "#ffd166", "text": "#fff9ef", "muted": "#e0c8b8"},
    {"a": "#101613", "b": "#1f3d2b", "accent": "#c6f26b", "text": "#f7fbf2", "muted": "#bfd1c2"},
]


def _palette(seed: str) -> dict[str, str]:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
    return PALETTES[int(digest, 16) % len(PALETTES)]


def _one_line(value: Any) -> str:
    return " ".join(str(value or "").split())


def truncate(value: Any, limit: int) -> str:
    text = _one_line(value)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def format_label(value: str | None) -> str:
    return (value or "post").replace("_", " ").replace("-", " ").title()


def wrap_lines(text: Any, max_chars: int = 26, max_lines: int = 4) -> list[str]:
    words = _one_line(text).split()
    if not words:
        return ["Untitled post"]
    lines: list[str] = []
    current = ""
    i = 0
    truncated = False
    while i < len(words) and len(lines) < max_lines:
        word = words[i]
        candidate = (current + " " + word).strip()
        if len(candidate) <= max_chars:
            current = candidate
            i += 1
        elif current:
            lines.append(current)
            current = ""
        else:
            lines.append(word[: max_chars - 1] + "…")
            i = len(words)
            truncated = False
            break
    if current:
        if len(lines) < max_lines:
            lines.append(current)
        else:
            truncated = True
    if i < len(words):
        truncated = True
    if truncated and lines:
        last = lines[-1]
        lines[-1] = (last[: max_chars - 2].rstrip() + "…") if len(last) >= max_chars - 1 else last + "…"
    return lines[:max_lines]


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))  # type: ignore[return-value]


def _svg(post: dict[str, Any], profile: dict[str, Any], palette: dict[str, str]) -> str:
    hook = post.get("hook") or "Untitled post"
    lines = wrap_lines(hook, 26, 4)
    font_size = 56 if len(lines) <= 3 else 46
    line_height = round(font_size * 1.18)
    first_y = 216
    author = truncate(profile.get("name") or "Your Name", 36)
    headline = truncate(profile.get("headline") or "", 64)
    label = f"AUTHORITY SERIES · {format_label(post.get('format'))}".upper()
    esc = html.escape
    line_nodes = "\n".join(
        f'    <text x="72" y="{first_y + i * line_height}" font-family="Inter, Helvetica Neue, Arial, sans-serif"'
        f' font-size="{font_size}" font-weight="700" fill="{palette["text"]}">{esc(line)}</text>'
        for i, line in enumerate(lines)
    )
    bar_y = first_y + len(lines) * line_height - round(font_size * 0.25)
    bar_y = min(bar_y, 486)
    grid = "\n".join(
        f'    <line x1="0" y1="{y}" x2="{WIDTH}" y2="{y}" stroke="#ffffff" stroke-opacity="0.045" stroke-width="1"/>'
        for y in range(0, HEIGHT, 72)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{esc(truncate(hook, 100))}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{palette['a']}"/>
      <stop offset="1" stop-color="{palette['b']}"/>
    </linearGradient>
  </defs>
  <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#bg)"/>
  <circle cx="1080" cy="70" r="280" fill="{palette['accent']}" fill-opacity="0.10"/>
  <circle cx="980" cy="560" r="190" fill="{palette['accent']}" fill-opacity="0.06"/>
{grid}
  <rect x="72" y="64" width="{min(660, 34 + len(label) * 11)}" height="38" rx="19" fill="#ffffff" fill-opacity="0.10"/>
  <text x="92" y="88" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="15" font-weight="700" letter-spacing="2" fill="{palette['text']}">{esc(label)}</text>
{line_nodes}
  <rect x="72" y="{bar_y}" width="96" height="6" rx="3" fill="{palette['accent']}"/>
  <text x="72" y="556" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="26" font-weight="700" fill="{palette['text']}">{esc(author)}</text>
  <text x="72" y="590" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="18" fill="{palette['muted']}">{esc(headline)}</text>
  <text x="1128" y="590" text-anchor="end" font-family="Inter, Helvetica Neue, Arial, sans-serif" font-size="15" font-weight="700" letter-spacing="2" fill="{palette['muted']}">PROFILEFORGE</text>
</svg>
"""


def _load_font(size: int, bold: bool = True):
    from PIL import ImageFont

    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except Exception:
            continue
    return ImageFont.load_default(size=size)


def _wrap_px(draw: Any, text: Any, font: Any, max_width: int, max_lines: int) -> list[str]:
    words = _one_line(text).split()
    if not words:
        return ["Untitled post"]
    lines: list[str] = []
    current = ""
    i = 0
    while i < len(words) and len(lines) < max_lines:
        candidate = (current + " " + words[i]).strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
            i += 1
        elif current:
            lines.append(current)
            current = ""
        else:
            lines.append(words[i])
            i += 1
            break
    if current and len(lines) < max_lines:
        lines.append(current)
    if i < len(words) and lines:
        last = lines[-1]
        while len(last) > 1 and draw.textlength(last + "…", font=font) > max_width:
            last = last[:-1].rstrip()
        lines[-1] = last + "…"
    return lines[:max_lines]


def _render_png(post: dict[str, Any], profile: dict[str, Any], palette: dict[str, str], out_path: Path) -> bool:
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return False
    width, height = WIDTH, HEIGHT
    top = _hex_to_rgb(palette["a"])
    bottom = _hex_to_rgb(palette["b"])
    accent = _hex_to_rgb(palette["accent"])
    text_rgb = _hex_to_rgb(palette["text"])
    muted_rgb = _hex_to_rgb(palette["muted"])
    image = Image.new("RGB", (width, height), top)
    draw = ImageDraw.Draw(image, "RGBA")
    for y in range(height):
        draw.line([(0, y), (width, y)], fill=_mix(top, bottom, y / (height - 1)))
    draw.ellipse((800, -210, 1360, 350), fill=(*accent, 26))
    draw.ellipse((790, 370, 1170, 750), fill=(*accent, 15))
    for y in range(0, height, 72):
        draw.line([(0, y), (width, y)], fill=(255, 255, 255, 11))

    bold_small = _load_font(15, True)
    label = f"AUTHORITY SERIES · {format_label(post.get('format'))}".upper()
    pill_w = min(660, 34 + int(draw.textlength(label, font=bold_small)) + 26)
    draw.rounded_rectangle((72, 64, 72 + pill_w, 102), radius=19, fill=(255, 255, 255, 26))
    draw.text((92, 73), label, font=bold_small, fill=text_rgb)

    hook = post.get("hook") or "Untitled post"
    font_size = 56
    font = _load_font(font_size, True)
    lines = _wrap_px(draw, hook, font, 1056, 4)
    if len(lines) > 3:
        font_size = 46
        font = _load_font(font_size, True)
        lines = _wrap_px(draw, hook, font, 1056, 4)
    line_height = round(font_size * 1.18)
    y = 196
    for line in lines:
        draw.text((72, y), line, font=font, fill=text_rgb)
        y += line_height
    bar_y = min(486, y - round(font_size * 0.25))
    draw.rounded_rectangle((72, bar_y, 168, bar_y + 6), radius=3, fill=accent)

    draw.text((72, 532), truncate(profile.get("name") or "Your Name", 36), font=_load_font(26, True), fill=text_rgb)
    draw.text((72, 570), truncate(profile.get("headline") or "", 64), font=_load_font(18, False), fill=muted_rgb)
    brand = "PROFILEFORGE"
    brand_font = _load_font(15, True)
    brand_w = draw.textlength(brand, font=brand_font)
    draw.text((width - 72 - brand_w, 570), brand, font=brand_font, fill=muted_rgb)
    image.save(out_path, "PNG", optimize=True)
    return True


def render_post_image(post: dict[str, Any], profile: dict[str, Any], images_dir: Path) -> dict[str, str]:
    """Write post-<id>.svg (always) and post-<id>.png (if Pillow exists)."""
    images_dir.mkdir(parents=True, exist_ok=True)
    post_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(post.get("id") or "post")) or "post"
    palette = _palette((profile.get("name") or "ProfileForge") + post_id)
    svg_name = f"post-{post_id}.svg"
    png_name = f"post-{post_id}.png"
    (images_dir / svg_name).write_text(_svg(post, profile, palette), encoding="utf-8")
    result = {"image_file": svg_name, "image_png": ""}
    try:
        if _render_png(post, profile, palette, images_dir / png_name):
            result["image_png"] = png_name
    except Exception:
        result["image_png"] = ""
    return result
