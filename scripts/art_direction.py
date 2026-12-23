"""Per-production art direction for the renderer.

The creative director already rotates labels such as editing style, story shape
and motion signature. This module turns topic comprehension plus rotation memory
into a complete, renderer-ready design system: palette, typography, layout
grammar, accents, background treatment, procedural graphics motif, camera and
transition grammar, atmosphere, captions and brand placement.

Every choice is deterministic for a job seed, coherent with the topic, and
checked against the recent-work ledger so consecutive reels cannot share a
visual identity. The Remotion renderer consumes these tokens directly.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any


# ---------------------------------------------------------------------------
# Colour and font catalogues


def _digest(text: str) -> int:
    return int(hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:12], 16)


def _rgb(value: str) -> tuple[int, int, int]:
    clean = value.lstrip("#")
    return int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)


def _luminance(value: str) -> float:
    def channel(raw: int) -> float:
        c = raw / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = _rgb(value)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _contrast(a: str, b: str) -> float:
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _readable_on(color: str) -> str:
    return "#05080F" if _contrast(color, "#05080F") >= _contrast(color, "#FFFFFF") else "#FFFFFF"


def _hex(value: str) -> str:
    text = str(value or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        return text.upper()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", text):
        return ("#" + "".join(ch * 2 for ch in text[1:])).upper()
    return ""


def _palette(
    key: str, name: str, bg: str, bg_alt: str, surface: str, ink: str,
    muted: str, accent: str, accent2: str, highlight: str, tone: str,
) -> dict[str, Any]:
    return {
        "key": key, "name": name, "background": bg, "backgroundAlt": bg_alt,
        "surface": surface, "surfaceStrong": surface, "ink": ink, "muted": muted,
        "accent": accent, "accent2": accent2, "highlight": highlight,
        "onAccent": _readable_on(accent), "tone": tone,
    }


PALETTES: dict[str, dict[str, Any]] = {
    p["key"]: p for p in (
        _palette("paper_red", "Paper & Signal Red", "#F2EFE6", "#E4DED0", "#FFFFFF", "#111111", "#57534E", "#E63329", "#1D4ED8", "#FACC15", "light"),
        _palette("paper_yellow", "Newsprint & Taxi Yellow", "#F4F1E8", "#E8DFB8", "#FFFFFF", "#141414", "#5A554A", "#F4B400", "#E63329", "#111111", "light"),
        _palette("cobalt_cream", "Cobalt & Warm Cream", "#173BFF", "#0F2BD1", "#2450FF", "#FFF8EC", "#C7D2FF", "#FFD447", "#FF5D73", "#FFF3C4", "vivid"),
        _palette("emerald_cream", "Emerald & Apricot", "#0C4A3E", "#083A30", "#10594B", "#FFF6E6", "#B9D9CE", "#F4B860", "#F26B4E", "#FFE3A8", "vivid"),
        _palette("editorial_ivory", "Editorial Ivory", "#F5EFE3", "#E9DFCE", "#FBF8F1", "#20201D", "#6B6258", "#9F3A2D", "#3E5C4B", "#D9A441", "light"),
        _palette("botanical_sage", "Botanical Sage", "#EEF2E6", "#D9E5CF", "#F8FAF3", "#152A20", "#526B5C", "#C2410C", "#2F6F4E", "#D9A441", "light"),
        _palette("solar_peach", "Solar Cream & Persimmon", "#FFF4DC", "#FFDDA8", "#FFFBF2", "#2B1A12", "#74594A", "#F25C2A", "#1E8C7A", "#FFC83D", "light"),
        _palette("arctic_mist", "Arctic Mist", "#EEF5FA", "#D6E6F2", "#FFFFFF", "#0F2433", "#536B7C", "#0E7490", "#F97316", "#38BDF8", "light"),
        _palette("broadsheet", "Broadsheet Ink", "#EDE7DA", "#DDD6C7", "#F7F2E7", "#171513", "#5B554E", "#B91C1C", "#1F2937", "#D97706", "light"),
        _palette("bone_minimal", "Bone & Graphite", "#F4F2ED", "#E7E4DC", "#FFFFFF", "#1C1C1A", "#77736B", "#C2643F", "#3F6C64", "#D97757", "light"),
        _palette("blossom_ink", "Blossom Paper", "#FFF1F2", "#FBD8DE", "#FFF9F9", "#3B1725", "#8C5263", "#BE123C", "#7C3AED", "#F59E0B", "light"),
        _palette("desert_sand", "Desert Sand & Indigo", "#F7EBD7", "#EAD4B4", "#FFF8ED", "#2E1D11", "#7A5A42", "#B45309", "#0F766E", "#F4B860", "light"),
        _palette("citrus_studio", "Studio Citrus", "#F6FFE8", "#E2F7C4", "#FCFFF5", "#13210D", "#54634A", "#3F6212", "#EA580C", "#FACC15", "light"),
        _palette("lavender_paper", "Lavender Proof", "#F4F0FF", "#E4DBFF", "#FCFAFF", "#211833", "#665E80", "#6D28D9", "#DB2777", "#F59E0B", "light"),
        _palette("nocturnal_navy", "Nocturnal Navy & Brass", "#080B12", "#121A26", "#131C2A", "#F3F1EA", "#A9B4C2", "#E0B65C", "#4EA1C7", "#F6E7C1", "dark"),
        _palette("midnight_crimson", "Midnight Crimson", "#0D0A0C", "#1E1214", "#1A1113", "#F6EFE6", "#B9A8A0", "#E63946", "#D4AF37", "#F5E6C8", "dark"),
        _palette("oxblood_gold", "Oxblood & Old Gold", "#100C0D", "#231416", "#1C1415", "#F6EFE6", "#B9A8A0", "#D4AF37", "#B91C1C", "#F5E6C8", "dark"),
        _palette("terminal_olive", "Terminal Olive & Acid Lime", "#0B0F0A", "#11180F", "#131B11", "#E8F3D6", "#93A37B", "#C7F464", "#5EEAD4", "#FDE68A", "dark"),
        _palette("terminal_amber", "Terminal Amber", "#0D0B08", "#16120A", "#1A140C", "#FFF1D0", "#B39A76", "#FFB000", "#38BDF8", "#FFE08A", "dark"),
        _palette("neon_blueprint", "Neon Blueprint", "#071426", "#0B2140", "#0D213A", "#E6F4FF", "#86A8C8", "#22D3EE", "#A78BFA", "#F0ABFC", "dark"),
        _palette("deep_forest", "Deep Forest & Brass", "#081612", "#10241D", "#122A22", "#F0F7EE", "#9DB5A8", "#E9C46A", "#2A9D8F", "#FFE8A3", "dark"),
        _palette("charcoal_lime", "Charcoal & Lime", "#10110F", "#1A1C18", "#1D201B", "#F4F5EE", "#A7AD9C", "#D4FF4F", "#FF6B6B", "#FAFFD6", "dark"),
        _palette("ink_cyan", "Deep Ink & Cyan", "#071018", "#0B1B26", "#0F2230", "#EAF6FF", "#8FA8B8", "#42D3D8", "#F4A261", "#FFE8C2", "dark"),
        _palette("plum_rose", "Plum Nocturne", "#140B1A", "#25122F", "#211329", "#FAF1FF", "#B9A6C4", "#F472B6", "#FBBF24", "#FFE4F1", "dark"),
        _palette("rust_ember", "Rust & Ember", "#1B110D", "#2B1B14", "#2A1A13", "#FDF3EA", "#C2AA9A", "#FF7A45", "#F2C14E", "#FFE2B8", "dark"),
        _palette("slate_sky", "Slate & Sky", "#111827", "#1F2937", "#1B2534", "#F8FAFC", "#A9B7C9", "#38BDF8", "#FBBF24", "#E0F2FE", "dark"),
        _palette("brutal_black", "Brutal Black & Acid Yellow", "#0B0B0B", "#171717", "#1A1A1A", "#FAFAFA", "#A3A3A3", "#FFE600", "#FF3D81", "#22D3EE", "dark"),
        _palette("midnight_orange", "Midnight & Tangerine", "#0A0E14", "#111A24", "#121D2A", "#F5F7FA", "#9FB0C0", "#FF6B35", "#3A86FF", "#FFD166", "dark"),
        _palette("wine_ivory", "Wine Cellar & Ivory", "#1F0A12", "#34101D", "#2A0E18", "#FFF4EA", "#D2B4AE", "#F2C078", "#E85D75", "#FFE6C7", "dark"),
        _palette("ocean_ink", "Ocean Ink & Sand", "#061821", "#0B2B36", "#0D2F3B", "#ECF8FA", "#98B8C0", "#FFCC66", "#5AD1E6", "#FFE9B5", "dark"),
        _palette("monochrome_steel", "Steel Monochrome", "#15171A", "#23272D", "#1D2126", "#F4F5F7", "#A5ADB8", "#E5E7EB", "#F87171", "#FFFFFF", "dark"),
        _palette("night_chartreuse", "Night Chartreuse", "#101300", "#1B2100", "#1A2004", "#F7FFE0", "#B3BC8E", "#DFFF4F", "#FF8A5B", "#FFF7B8", "dark"),
    )
}

FONTS: dict[str, dict[str, Any]] = {
    "montserrat": {"name": "Montserrat", "stack": '"Montserrat", "Arial Black", system-ui, sans-serif', "weights": (700, 800, 900), "kind": "sans"},
    "inter": {"name": "Inter", "stack": '"Inter", system-ui, sans-serif', "weights": (400, 500, 600, 700), "kind": "sans"},
    "space_grotesk": {"name": "Space Grotesk", "stack": '"Space Grotesk", "Inter", system-ui, sans-serif', "weights": (500, 600, 700), "kind": "sans"},
    "oswald": {"name": "Oswald", "stack": '"Oswald", "Arial Narrow", sans-serif', "weights": (500, 600, 700), "kind": "condensed"},
    "bebas_neue": {"name": "Bebas Neue", "stack": '"Bebas Neue", "Oswald", "Arial Narrow", sans-serif', "weights": (400,), "kind": "condensed"},
    "jetbrains_mono": {"name": "JetBrains Mono", "stack": '"JetBrains Mono", "SFMono-Regular", monospace', "weights": (400, 700, 800), "kind": "mono"},
    "noto_serif": {"name": "Noto Serif", "stack": '"Noto Serif", Georgia, "Times New Roman", serif', "weights": (500, 700), "kind": "serif"},
    "playfair_display": {"name": "Playfair Display", "stack": '"Playfair Display", Georgia, "Times New Roman", serif', "weights": (600, 700, 800, 900), "kind": "serif"},
    "fraunces": {"name": "Fraunces", "stack": '"Fraunces", Georgia, "Times New Roman", serif', "weights": (600, 700, 800, 900), "kind": "serif"},
}

FONT_PAIRS: dict[str, dict[str, Any]] = {
    "grotesk_editorial": {"name": "Space Grotesk + Inter", "display": "space_grotesk", "body": "inter", "label": "jetbrains_mono", "displayWeight": 700, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "sans", "displayUppercase": False, "displayItalic": False, "tracking": "-0.035em", "lineHeight": 0.98, "labelTracking": "0.2em"},
    "brutalist_grotesk": {"name": "Space Grotesk Caps + Inter", "display": "space_grotesk", "body": "inter", "label": "jetbrains_mono", "displayWeight": 700, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "sans", "displayUppercase": True, "displayItalic": False, "tracking": "-0.02em", "lineHeight": 0.93, "labelTracking": "0.24em"},
    "playfair_inter": {"name": "Playfair Display + Inter", "display": "playfair_display", "body": "inter", "label": "jetbrains_mono", "displayWeight": 800, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "serif", "displayUppercase": False, "displayItalic": True, "tracking": "-0.02em", "lineHeight": 1.03, "labelTracking": "0.2em"},
    "fraunces_soft": {"name": "Fraunces + Space Grotesk", "display": "fraunces", "body": "space_grotesk", "label": "jetbrains_mono", "displayWeight": 800, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "serif", "displayUppercase": False, "displayItalic": True, "tracking": "-0.025em", "lineHeight": 1.02, "labelTracking": "0.18em"},
    "noto_serif_doc": {"name": "Noto Serif + Inter", "display": "noto_serif", "body": "inter", "label": "jetbrains_mono", "displayWeight": 700, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "serif", "displayUppercase": False, "displayItalic": True, "tracking": "-0.02em", "lineHeight": 1.05, "labelTracking": "0.18em"},
    "bebas_condensed": {"name": "Bebas Neue + Space Grotesk", "display": "bebas_neue", "body": "space_grotesk", "label": "jetbrains_mono", "displayWeight": 400, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "condensed", "displayUppercase": True, "displayItalic": False, "tracking": "0.005em", "lineHeight": 0.9, "labelTracking": "0.22em"},
    "oswald_swiss": {"name": "Oswald + Inter", "display": "oswald", "body": "inter", "label": "jetbrains_mono", "displayWeight": 600, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "condensed", "displayUppercase": True, "displayItalic": False, "tracking": "0.005em", "lineHeight": 0.94, "labelTracking": "0.22em"},
    "mono_terminal": {"name": "JetBrains Mono + Inter", "display": "jetbrains_mono", "body": "inter", "label": "jetbrains_mono", "displayWeight": 800, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "mono", "displayUppercase": True, "displayItalic": False, "tracking": "-0.03em", "lineHeight": 1.0, "labelTracking": "0.14em"},
    "playfair_space": {"name": "Playfair Display + Space Grotesk", "display": "playfair_display", "body": "space_grotesk", "label": "jetbrains_mono", "displayWeight": 700, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "serif", "displayUppercase": False, "displayItalic": True, "tracking": "-0.02em", "lineHeight": 1.04, "labelTracking": "0.18em"},
    "fraunces_inter": {"name": "Fraunces + Inter", "display": "fraunces", "body": "inter", "label": "jetbrains_mono", "displayWeight": 800, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "serif", "displayUppercase": False, "displayItalic": False, "tracking": "-0.03em", "lineHeight": 1.0, "labelTracking": "0.2em"},
    "oswald_grotesk": {"name": "Oswald + Space Grotesk", "display": "oswald", "body": "space_grotesk", "label": "jetbrains_mono", "displayWeight": 600, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "condensed", "displayUppercase": True, "displayItalic": False, "tracking": "0.005em", "lineHeight": 0.93, "labelTracking": "0.2em"},
    "bebas_grotesk": {"name": "Bebas Neue + Space Grotesk", "display": "bebas_neue", "body": "space_grotesk", "label": "jetbrains_mono", "displayWeight": 400, "bodyWeight": 500, "labelWeight": 700, "headingStyle": "condensed", "displayUppercase": True, "displayItalic": False, "tracking": "0.01em", "lineHeight": 0.9, "labelTracking": "0.24em"},
}


LAYOUTS: dict[str, dict[str, Any]] = {
    "bottom_anchor": {"label": "Bottom-anchored cinema block", "align": "left", "paddingScale": 1.0, "titleScale": 1.08, "compositions": ("bottom_left", "bottom_wide", "bottom_right")},
    "side_editorial": {"label": "Side editorial caption", "align": "alternate_side", "paddingScale": 0.94, "titleScale": 1.02, "compositions": ("left_block", "right_block", "left_wide")},
    "center_stage": {"label": "Centered poster stage", "align": "center", "paddingScale": 1.06, "titleScale": 1.16, "compositions": ("center_poster", "center_lower", "center_hero")},
    "split_counterweight": {"label": "Split counterweight", "align": "alternate_side", "paddingScale": 0.9, "titleScale": 1.0, "compositions": ("left_counter", "right_counter", "lower_split")},
    "magazine_stack": {"label": "Magazine stack", "align": "left", "paddingScale": 0.92, "titleScale": 1.04, "compositions": ("magazine_left", "magazine_wide", "magazine_top")},
    "lower_third": {"label": "Documentary lower third", "align": "left", "paddingScale": 0.9, "titleScale": 0.98, "compositions": ("lower_third", "lower_wide", "lower_corner")},
    "full_type": {"label": "Full-frame type choreography", "align": "left", "paddingScale": 1.0, "titleScale": 1.26, "compositions": ("type_left", "type_center", "type_split")},
    "floating_cards": {"label": "Floating card stage", "align": "left", "paddingScale": 0.94, "titleScale": 1.0, "compositions": ("cards_top", "cards_side", "cards_center")},
}

ATMOSPHERES: dict[str, dict[str, Any]] = {
    "clean_air": {"label": "Clean gallery air", "grain": 0.03, "scanlines": 0.0, "sweep": 0.08, "vignette": 0.12, "halftone": 0.0, "lightLeak": 0.06, "bloom": 0.08, "signatureLayer": False},
    "paper_grain": {"label": "Paper grain", "grain": 0.14, "scanlines": 0.0, "sweep": 0.12, "vignette": 0.15, "halftone": 0.08, "lightLeak": 0.08, "bloom": 0.05, "signatureLayer": False},
    "print_halftone": {"label": "Halftone print", "grain": 0.16, "scanlines": 0.0, "sweep": 0.05, "vignette": 0.08, "halftone": 0.34, "lightLeak": 0.0, "bloom": 0.0, "signatureLayer": False},
    "riso_overprint": {"label": "Risograph overprint", "grain": 0.2, "scanlines": 0.0, "sweep": 0.04, "vignette": 0.06, "halftone": 0.42, "lightLeak": 0.06, "bloom": 0.04, "signatureLayer": False},
    "film_bloom": {"label": "Film bloom & leak", "grain": 0.16, "scanlines": 0.04, "sweep": 0.3, "vignette": 0.42, "halftone": 0.0, "lightLeak": 0.22, "bloom": 0.3, "signatureLayer": True},
    "celluloid": {"label": "Celluloid grain", "grain": 0.22, "scanlines": 0.05, "sweep": 0.16, "vignette": 0.34, "halftone": 0.0, "lightLeak": 0.12, "bloom": 0.1, "signatureLayer": True},
    "scanline_lab": {"label": "Scanline lab", "grain": 0.08, "scanlines": 0.3, "sweep": 0.16, "vignette": 0.3, "halftone": 0.0, "lightLeak": 0.0, "bloom": 0.24, "signatureLayer": True},
    "glass_bloom": {"label": "Liquid glass bloom", "grain": 0.05, "scanlines": 0.0, "sweep": 0.24, "vignette": 0.16, "halftone": 0.0, "lightLeak": 0.24, "bloom": 0.32, "signatureLayer": True},
    "studio_air": {"label": "Studio air & soft light", "grain": 0.02, "scanlines": 0.0, "sweep": 0.18, "vignette": 0.1, "halftone": 0.0, "lightLeak": 0.1, "bloom": 0.16, "signatureLayer": True},
    "broadcast_grit": {"label": "Broadcast grit", "grain": 0.14, "scanlines": 0.18, "sweep": 0.28, "vignette": 0.26, "halftone": 0.0, "lightLeak": 0.08, "bloom": 0.12, "signatureLayer": True},
}

CAPTIONS: dict[str, dict[str, Any]] = {
    "clean_lower": {"label": "Clean lower caption", "style": "clean", "font": "body", "weight": 700, "uppercase": False, "activeColorMode": "accent", "background": "shadow", "position": "low", "boxRadius": 4, "letterSpacing": "0.01em"},
    "doc_underline": {"label": "Documentary underline", "style": "documentary", "font": "body", "weight": 600, "uppercase": False, "activeColorMode": "highlight", "background": "underline", "position": "lower", "boxRadius": 0, "letterSpacing": "0.01em"},
    "editorial_serif": {"label": "Editorial serif captions", "style": "editorial", "font": "display", "weight": 600, "uppercase": False, "activeColorMode": "accent", "background": "none", "position": "lower", "boxRadius": 0, "letterSpacing": "0em"},
    "karaoke_block": {"label": "Karaoke block", "style": "karaoke", "font": "body", "weight": 800, "uppercase": True, "activeColorMode": "onAccent", "background": "pill", "position": "low", "boxRadius": 8, "letterSpacing": "0.01em"},
    "ticker_strip": {"label": "Ticker strip", "style": "ticker", "font": "label", "weight": 700, "uppercase": False, "activeColorMode": "onAccent", "background": "bar", "position": "low", "boxRadius": 2, "letterSpacing": "0.02em"},
    "boxed_caption": {"label": "Boxed caption", "style": "box", "font": "body", "weight": 700, "uppercase": True, "activeColorMode": "highlight", "background": "pill", "position": "lower", "boxRadius": 12, "letterSpacing": "0.02em"},
    "stacked_bold": {"label": "Stacked bold caption", "style": "clean", "font": "display", "weight": 800, "uppercase": True, "activeColorMode": "accent", "background": "shadow", "position": "mid_low", "boxRadius": 0, "letterSpacing": "0.02em"},
}

SUPPORTED_MOTIFS = (
    "grid", "diagonal", "orbit", "halftone", "contour", "ribbon", "blueprint",
    "rays", "constellation", "pulse", "papercut", "brackets", "scan", "none",
)

FAMILIES: tuple[dict[str, Any], ...] = (
    {
        "key": "swiss_brutalist", "label": "Swiss Brutalist", "mood": "direct, rational, confident",
        "domains": ("everyday_mechanism", "technology_ai", "business_craft", "design_creative"),
        "topicKinds": ("explainer", "technology", "commercial", "general"),
        "palettes": ("paper_red", "paper_yellow", "brutal_black"),
        "type": ("brutalist_grotesk", "oswald_swiss", "grotesk_editorial"),
        "layouts": ("magazine_stack", "bottom_anchor", "split_counterweight"),
        "accents": ("bar", "underline", "frame"), "cards": ("solid", "ruled", "none"),
        "kickers": ("index", "bracket", "highlight"), "bullets": ("dash", "number", "line"),
        "rules": ("solid", "double", "none"),
        "motifs": ("grid", "diagonal", "orbit", "halftone", "brackets"),
        "frames": ("crop_marks", "inset", "none"),
        "transitions": ("cut", "wipe", "push"), "reveals": ("mask", "rise", "wipe"),
        "easing": "snap",
        "atmospheres": ("clean_air", "paper_grain", "broadcast_grit"),
        "captions": ("clean_lower", "boxed_caption", "karaoke_block"),
        "brands": ("top_left", "top_right"), "backgrounds": ("solid", "wash", "split"),
    },
    {
        "key": "editorial_ivory", "label": "Editorial Ivory", "mood": "considered, literary, warm",
        "domains": ("human_story", "history_culture", "design_creative", "biology_health"),
        "topicKinds": ("story", "explainer", "travel", "general"),
        "palettes": ("editorial_ivory", "bone_minimal", "broadsheet"),
        "type": ("playfair_inter", "noto_serif_doc", "fraunces_soft"),
        "layouts": ("side_editorial", "lower_third", "magazine_stack"),
        "accents": ("rule", "underline", "bracket"), "cards": ("none", "ruled", "paper"),
        "kickers": ("index", "plain", "bracket"), "bullets": ("line", "dot", "dash"),
        "rules": ("solid", "double", "none"),
        "motifs": ("contour", "papercut", "pulse", "brackets"),
        "frames": ("inset", "crop_marks", "none"),
        "transitions": ("dissolve", "cut", "push"), "reveals": ("rise", "blur", "tracking"),
        "easing": "silky",
        "atmospheres": ("paper_grain", "celluloid", "clean_air"),
        "captions": ("editorial_serif", "doc_underline", "clean_lower"),
        "brands": ("top_left", "bottom_left"), "backgrounds": ("solid", "wash", "split"),
    },
    {
        "key": "nocturne_cinema", "label": "Nocturne Cinema", "mood": "mysterious, cinematic, restrained",
        "domains": ("science_space", "human_story", "history_culture", "technology_ai"),
        "topicKinds": ("story", "technology", "general", "explainer"),
        "palettes": ("nocturnal_navy", "wine_ivory", "ocean_ink", "oxblood_gold"),
        "type": ("playfair_space", "fraunces_soft", "fraunces_inter"),
        "layouts": ("bottom_anchor", "center_stage", "side_editorial"),
        "accents": ("underline", "frame", "bar"), "cards": ("tinted", "glass", "none"),
        "kickers": ("mono", "index", "plain"), "bullets": ("line", "dot", "dash"),
        "rules": ("gradient", "none", "solid"),
        "motifs": ("rays", "constellation", "contour", "ribbon"),
        "frames": ("film_gate", "inset", "none"),
        "transitions": ("dissolve", "cut", "push"), "reveals": ("blur", "rise", "scale"),
        "easing": "silky",
        "atmospheres": ("film_bloom", "celluloid", "studio_air"),
        "captions": ("doc_underline", "editorial_serif", "clean_lower", "boxed_caption"),
        "brands": ("top_left", "top_right", "bottom_left"), "backgrounds": ("wash", "split", "solid"),
    },
    {
        "key": "solar_optimist", "label": "Solar Optimist", "mood": "bright, generous, optimistic",
        "domains": ("biology_health", "travel_place", "business_craft", "design_creative", "human_story"),
        "topicKinds": ("travel", "commercial", "explainer", "story", "general"),
        "palettes": ("solar_peach", "blossom_ink", "desert_sand"),
        "type": ("fraunces_soft", "fraunces_inter", "playfair_space"),
        "layouts": ("center_stage", "magazine_stack", "split_counterweight"),
        "accents": ("dot", "underline", "tape"), "cards": ("paper", "none", "ribbon"),
        "kickers": ("pill", "highlight", "index"), "bullets": ("dot", "dash", "line"),
        "rules": ("gradient", "none", "solid"),
        "motifs": ("orbit", "rays", "ribbon", "halftone"),
        "frames": ("none", "inset"),
        "transitions": ("push", "dissolve", "wipe"), "reveals": ("scale", "rise", "tracking"),
        "easing": "spring",
        "atmospheres": ("studio_air", "glass_bloom", "paper_grain"),
        "captions": ("boxed_caption", "karaoke_block", "clean_lower"),
        "brands": ("top_center", "top_left", "bottom_left"), "backgrounds": ("wash", "split", "solid"),
    },
    {
        "key": "botanical_atlas", "label": "Botanical Atlas", "mood": "organic, patient, observant",
        "domains": ("biology_health", "travel_place", "science_space", "history_culture"),
        "topicKinds": ("explainer", "travel", "story", "general"),
        "palettes": ("botanical_sage", "editorial_ivory", "deep_forest", "desert_sand"),
        "type": ("fraunces_soft", "noto_serif_doc", "fraunces_inter"),
        "layouts": ("lower_third", "magazine_stack", "side_editorial"),
        "accents": ("bracket", "underline", "rule"), "cards": ("ruled", "paper", "none"),
        "kickers": ("index", "plain", "bracket"), "bullets": ("number", "line", "dash"),
        "rules": ("double", "solid", "none"),
        "motifs": ("contour", "papercut", "halftone", "orbit"),
        "frames": ("inset", "crop_marks", "none"),
        "transitions": ("dissolve", "cut", "wipe"), "reveals": ("tracking", "rise", "blur"),
        "easing": "silky",
        "atmospheres": ("paper_grain", "print_halftone", "clean_air"),
        "captions": ("editorial_serif", "doc_underline", "clean_lower"),
        "brands": ("top_left", "bottom_left"), "backgrounds": ("solid", "wash", "split"),
    },
    {
        "key": "terminal_amber", "label": "Terminal Lab", "mood": "precise, technical, electric",
        "domains": ("technology_ai", "finance_markets", "science_space", "everyday_mechanism"),
        "topicKinds": ("technology", "market_update", "explainer", "general"),
        "palettes": ("terminal_olive", "terminal_amber", "ink_cyan", "night_chartreuse"),
        "type": ("mono_terminal", "oswald_grotesk", "brutalist_grotesk"),
        "layouts": ("full_type", "lower_third", "split_counterweight", "bottom_anchor"),
        "accents": ("bracket", "bar", "underline"), "cards": ("glass", "solid", "ruled"),
        "kickers": ("bracket", "tick", "mono"), "bullets": ("dash", "number", "line"),
        "rules": ("solid", "dashed", "none"),
        "motifs": ("blueprint", "scan", "grid", "pulse"),
        "frames": ("crop_marks", "none", "inset"),
        "transitions": ("cut", "flash", "wipe"), "reveals": ("tracking", "mask", "wipe"),
        "easing": "snap",
        "atmospheres": ("scanline_lab", "broadcast_grit", "clean_air"),
        "captions": ("ticker_strip", "karaoke_block", "boxed_caption"),
        "brands": ("top_left", "top_right"), "backgrounds": ("wash", "split", "grid"),
    },
    {
        "key": "bauhaus_primary", "label": "Bauhaus Primary", "mood": "graphic, playful, bold",
        "domains": ("design_creative", "technology_ai", "business_craft", "everyday_mechanism"),
        "topicKinds": ("explainer", "commercial", "technology", "general"),
        "palettes": ("cobalt_cream", "emerald_cream", "paper_red", "brutal_black"),
        "type": ("oswald_swiss", "bebas_condensed", "brutalist_grotesk"),
        "layouts": ("split_counterweight", "magazine_stack", "center_stage", "full_type"),
        "accents": ("frame", "dot", "tape", "bar"), "cards": ("solid", "ribbon", "paper"),
        "kickers": ("pill", "highlight", "index", "tick"), "bullets": ("number", "box", "dash", "line"),
        "rules": ("solid", "none"),
        "motifs": ("orbit", "pulse", "rays", "grid", "halftone"),
        "frames": ("none", "crop_marks"),
        "transitions": ("wipe", "push", "cut", "flash"), "reveals": ("scale", "mask", "wipe"),
        "easing": "spring",
        "atmospheres": ("clean_air", "print_halftone", "studio_air"),
        "captions": ("karaoke_block", "boxed_caption", "ticker_strip"),
        "brands": ("top_left", "top_right", "top_center"), "backgrounds": ("solid", "split", "wash"),
    },
    {
        "key": "neon_blueprint", "label": "Neon Blueprint", "mood": "sleek, futuristic, kinetic",
        "domains": ("technology_ai", "finance_markets", "science_space", "everyday_mechanism"),
        "topicKinds": ("technology", "market_update", "explainer", "commercial", "general"),
        "palettes": ("neon_blueprint", "ink_cyan", "slate_sky", "plum_rose"),
        "type": ("grotesk_editorial", "mono_terminal", "oswald_grotesk", "brutalist_grotesk"),
        "layouts": ("full_type", "side_editorial", "split_counterweight", "floating_cards"),
        "accents": ("bracket", "bar", "tape", "frame"), "cards": ("glass", "solid", "tinted"),
        "kickers": ("tick", "bracket", "mono"), "bullets": ("line", "dash", "number"),
        "rules": ("gradient", "solid", "none"),
        "motifs": ("blueprint", "grid", "scan", "pulse", "constellation"),
        "frames": ("crop_marks", "none", "inset"),
        "transitions": ("flash", "wipe", "cut", "push"), "reveals": ("tracking", "mask", "scale"),
        "easing": "snap",
        "atmospheres": ("scanline_lab", "glass_bloom", "broadcast_grit"),
        "captions": ("karaoke_block", "ticker_strip", "boxed_caption"),
        "brands": ("top_left", "top_right"), "backgrounds": ("wash", "grid", "split"),
    },
    {
        "key": "risograph_zine", "label": "Risograph Zine", "mood": "irreverent, handmade, loud",
        "domains": ("design_creative", "human_story", "travel_place", "business_craft"),
        "topicKinds": ("story", "travel", "commercial", "general"),
        "palettes": ("lavender_paper", "blossom_ink", "citrus_studio", "paper_yellow"),
        "type": ("bebas_grotesk", "bebas_condensed", "oswald_swiss"),
        "layouts": ("magazine_stack", "split_counterweight", "full_type"),
        "accents": ("tape", "bar", "frame", "dot"), "cards": ("paper", "ribbon", "solid"),
        "kickers": ("highlight", "pill", "bracket"), "bullets": ("dash", "box", "number"),
        "rules": ("solid", "double", "dashed"),
        "motifs": ("halftone", "papercut", "orbit", "ribbon", "diagonal"),
        "frames": ("crop_marks", "none", "inset"),
        "transitions": ("cut", "wipe", "push"), "reveals": ("mask", "scale", "rise"),
        "easing": "snap",
        "atmospheres": ("riso_overprint", "print_halftone", "paper_grain"),
        "captions": ("boxed_caption", "karaoke_block", "clean_lower"),
        "brands": ("top_left", "top_right", "top_center"), "backgrounds": ("solid", "split", "wash"),
    },
    {
        "key": "midnight_luxe", "label": "Midnight Luxe", "mood": "elegant, intimate, nocturnal",
        "domains": ("finance_markets", "history_culture", "business_craft", "human_story"),
        "topicKinds": ("market_update", "commercial", "story", "general"),
        "palettes": ("oxblood_gold", "midnight_crimson", "wine_ivory", "monochrome_steel"),
        "type": ("playfair_space", "playfair_inter", "noto_serif_doc"),
        "layouts": ("center_stage", "bottom_anchor", "side_editorial"),
        "accents": ("rule", "frame", "underline"), "cards": ("tinted", "glass", "none"),
        "kickers": ("index", "mono", "plain"), "bullets": ("line", "dot", "dash"),
        "rules": ("gradient", "double", "none"),
        "motifs": ("constellation", "rays", "contour", "ribbon"),
        "frames": ("film_gate", "inset", "none"),
        "transitions": ("dissolve", "cut", "push"), "reveals": ("blur", "rise", "tracking"),
        "easing": "silky",
        "atmospheres": ("film_bloom", "celluloid", "studio_air"),
        "captions": ("doc_underline", "editorial_serif", "boxed_caption", "clean_lower"),
        "brands": ("top_center", "top_left", "bottom_left"), "backgrounds": ("wash", "split", "solid"),
    },
    {
        "key": "arctic_glass", "label": "Arctic Glass", "mood": "cool, airy, modern",
        "domains": ("technology_ai", "science_space", "biology_health", "design_creative"),
        "topicKinds": ("explainer", "technology", "commercial", "general"),
        "palettes": ("arctic_mist", "bone_minimal", "lavender_paper", "nocturnal_navy"),
        "type": ("grotesk_editorial", "playfair_space", "fraunces_inter"),
        "layouts": ("side_editorial", "bottom_anchor", "floating_cards"),
        "accents": ("underline", "bar", "dot"), "cards": ("glass", "paper", "none"),
        "kickers": ("pill", "plain", "tick"), "bullets": ("line", "dot", "dash"),
        "rules": ("gradient", "solid", "none"),
        "motifs": ("ribbon", "contour", "pulse", "orbit"),
        "frames": ("inset", "none"),
        "transitions": ("push", "dissolve", "wipe"), "reveals": ("blur", "rise", "scale"),
        "easing": "smooth",
        "atmospheres": ("glass_bloom", "studio_air", "clean_air"),
        "captions": ("clean_lower", "boxed_caption", "doc_underline"),
        "brands": ("top_left", "top_right", "top_center"), "backgrounds": ("wash", "grid", "solid"),
    },
    {
        "key": "broadsheet_ink", "label": "Broadsheet Ink", "mood": "urgent, editorial, public",
        "domains": ("finance_markets", "history_culture", "human_story", "travel_place"),
        "topicKinds": ("market_update", "story", "general"),
        "palettes": ("broadsheet", "paper_red", "monochrome_steel", "bone_minimal"),
        "type": ("playfair_inter", "oswald_swiss", "noto_serif_doc", "bebas_condensed"),
        "layouts": ("magazine_stack", "lower_third", "split_counterweight"),
        "accents": ("rule", "bar", "underline", "bracket"), "cards": ("ruled", "none", "paper"),
        "kickers": ("bracket", "index", "highlight"), "bullets": ("number", "dash", "line"),
        "rules": ("double", "solid", "dashed"),
        "motifs": ("halftone", "grid", "diagonal", "brackets"),
        "frames": ("crop_marks", "inset", "none"),
        "transitions": ("cut", "wipe", "dissolve"), "reveals": ("mask", "wipe", "rise"),
        "easing": "snap",
        "atmospheres": ("print_halftone", "paper_grain", "broadcast_grit"),
        "captions": ("ticker_strip", "editorial_serif", "doc_underline", "boxed_caption"),
        "brands": ("top_left", "top_right"), "backgrounds": ("solid", "split", "wash"),
    },
    {
        "key": "chromatic_swiss", "label": "Chromatic Poster", "mood": "vivid, rhythmic, poster-like",
        "domains": ("sport_performance", "design_creative", "business_craft", "technology_ai", "human_story"),
        "topicKinds": ("commercial", "technology", "explainer", "story", "general"),
        "palettes": ("cobalt_cream", "emerald_cream", "brutal_black", "solar_peach", "midnight_orange"),
        "type": ("bebas_condensed", "bebas_grotesk", "oswald_swiss", "brutalist_grotesk"),
        "layouts": ("full_type", "split_counterweight", "center_stage", "magazine_stack"),
        "accents": ("tape", "frame", "bar", "dot"), "cards": ("solid", "ribbon", "paper"),
        "kickers": ("pill", "highlight", "tick", "index"), "bullets": ("box", "number", "dash", "line"),
        "rules": ("solid", "none"),
        "motifs": ("orbit", "rays", "ribbon", "grid", "halftone"),
        "frames": ("none", "crop_marks"),
        "transitions": ("push", "wipe", "flash", "cut"), "reveals": ("scale", "wipe", "mask"),
        "easing": "spring",
        "atmospheres": ("studio_air", "print_halftone", "glass_bloom"),
        "captions": ("karaoke_block", "boxed_caption", "stacked_bold"),
        "brands": ("top_left", "top_right", "top_center"), "backgrounds": ("solid", "split", "grid"),
    },
    {
        "key": "documentary_field", "label": "Documentary Field", "mood": "honest, observational, grounded",
        "domains": ("travel_place", "biology_health", "history_culture", "business_craft", "human_story"),
        "topicKinds": ("travel", "story", "explainer", "general"),
        "palettes": ("botanical_sage", "desert_sand", "ocean_ink", "deep_forest", "terminal_amber"),
        "type": ("noto_serif_doc", "fraunces_soft", "playfair_inter", "grotesk_editorial"),
        "layouts": ("lower_third", "side_editorial", "bottom_anchor"),
        "accents": ("bracket", "bar", "underline"), "cards": ("none", "tinted", "ruled"),
        "kickers": ("index", "mono", "plain"), "bullets": ("line", "number", "dot"),
        "rules": ("solid", "none", "dashed"),
        "motifs": ("contour", "papercut", "constellation", "scan"),
        "frames": ("film_gate", "inset", "none"),
        "transitions": ("dissolve", "cut", "wipe"), "reveals": ("rise", "blur", "tracking"),
        "easing": "silky",
        "atmospheres": ("celluloid", "paper_grain", "film_bloom"),
        "captions": ("doc_underline", "editorial_serif", "clean_lower"),
        "brands": ("top_left", "top_right", "bottom_left"), "backgrounds": ("wash", "split", "solid"),
    },
    {
        "key": "kinetic_tabloid", "label": "Kinetic Tabloid", "mood": "loud, fast, unmissable",
        "domains": ("sport_performance", "finance_markets", "travel_place", "technology_ai", "human_story"),
        "topicKinds": ("market_update", "commercial", "story", "general"),
        "palettes": ("brutal_black", "paper_yellow", "midnight_crimson", "terminal_amber", "cobalt_cream"),
        "type": ("bebas_condensed", "bebas_grotesk", "oswald_grotesk", "oswald_swiss"),
        "layouts": ("full_type", "split_counterweight", "center_stage"),
        "accents": ("tape", "bar", "frame"), "cards": ("ribbon", "solid", "paper"),
        "kickers": ("highlight", "pill", "bracket"), "bullets": ("dash", "number", "box"),
        "rules": ("solid", "dashed", "none"),
        "motifs": ("rays", "halftone", "diagonal", "pulse", "brackets"),
        "frames": ("crop_marks", "none"),
        "transitions": ("flash", "wipe", "cut", "push"), "reveals": ("scale", "mask", "wipe"),
        "easing": "snap",
        "atmospheres": ("broadcast_grit", "print_halftone", "scanline_lab"),
        "captions": ("karaoke_block", "ticker_strip", "stacked_bold"),
        "brands": ("top_left", "top_right", "top_center"), "backgrounds": ("solid", "split", "grid"),
    },
    {
        "key": "quiet_minimal", "label": "Quiet Minimal", "mood": "calm, certain, spacious",
        "domains": ("human_story", "science_space", "biology_health", "design_creative", "business_craft"),
        "topicKinds": ("story", "explainer", "travel", "commercial", "general"),
        "palettes": ("bone_minimal", "arctic_mist", "editorial_ivory", "nocturnal_navy", "monochrome_steel"),
        "type": ("grotesk_editorial", "fraunces_inter", "playfair_space", "noto_serif_doc"),
        "layouts": ("center_stage", "bottom_anchor", "side_editorial", "magazine_stack"),
        "accents": ("none", "underline", "rule", "dot"), "cards": ("none", "ruled", "tinted"),
        "kickers": ("plain", "index", "tick"), "bullets": ("line", "dot"),
        "rules": ("none", "solid", "gradient"),
        "motifs": ("contour", "pulse", "ribbon", "orbit", "none"),
        "frames": ("none", "inset"),
        "transitions": ("dissolve", "cut", "push"), "reveals": ("blur", "rise", "tracking"),
        "easing": "silky",
        "atmospheres": ("clean_air", "studio_air", "paper_grain"),
        "captions": ("clean_lower", "editorial_serif", "doc_underline", "stacked_bold"),
        "brands": ("top_left", "top_center", "bottom_left"), "backgrounds": ("solid", "wash", "split"),
    },
)

_FAMILY_BY_KEY = {family["key"]: family for family in FAMILIES}

_MOTION_CAMERAS = {
    "urgent": ("dolly_push", "zoom_in", "pan_right", "drift_diagonal", "handheld", "pan_left"),
    "kinetic": ("dolly_push", "drift_diagonal", "zoom_in", "tilt_up", "pan_left", "zoom_out"),
    "steady": ("dolly_push", "pan_right", "zoom_in", "tilt_up", "pan_left", "drift_diagonal"),
    "measured": ("pan_right", "dolly_push", "tilt_down", "zoom_in", "drift_diagonal", "pan_left"),
    "gentle": ("dolly_push", "drift_diagonal", "zoom_in", "pan_right", "tilt_up", "static"),
}

_CARD_STYLES = {"none", "tinted", "solid", "ruled", "glass", "paper", "ribbon"}
_EMPHASIS_CYCLE = ("proof", "contrast", "emotion", "mechanism", "evidence", "payoff")


def _pick(
    options: tuple[str, ...] | list[str],
    avoid: set[str] | None = None,
    seed: int = 0,
    recent_order: list[str] | None = None,
) -> str:
    avoid = avoid or set()
    fresh = [option for option in options if option not in avoid]
    if fresh:
        return str(fresh[seed % len(fresh)])
    # When the whole option list is in recent memory, at least never repeat
    # the immediately previous choice.
    last = recent_order[0] if recent_order else ""
    alternatives = [option for option in options if option != last]
    pool = alternatives or list(options)
    return str(pool[seed % len(pool)])


def _weight(options: tuple[int, ...], preferred: int) -> int:
    return min(options, key=lambda value: (abs(value - preferred), -value))


def _expand_typography(pair_key: str) -> dict[str, Any]:
    pair = FONT_PAIRS[pair_key]
    display = FONTS[pair["display"]]
    body = FONTS[pair["body"]]
    label = FONTS[pair["label"]]
    return {
        "key": pair_key,
        "name": pair["name"],
        "headingStyle": pair["headingStyle"],
        "displayName": display["name"],
        "displayFamily": display["stack"],
        "displayWeight": _weight(display["weights"], int(pair["displayWeight"])),
        "displayUppercase": bool(pair["displayUppercase"]),
        "displayItalic": bool(pair["displayItalic"]),
        "displayTracking": pair["tracking"],
        "displayLineHeight": pair["lineHeight"],
        "bodyName": body["name"],
        "bodyFamily": body["stack"],
        "bodyWeight": _weight(body["weights"], int(pair["bodyWeight"])),
        "bodyLineHeight": 1.34,
        "labelName": label["name"],
        "labelFamily": label["stack"],
        "labelWeight": _weight(label["weights"], int(pair["labelWeight"])),
        "labelTracking": pair["labelTracking"],
        "labelTransform": "uppercase",
    }


def _copy_palette(palette: dict[str, Any]) -> dict[str, Any]:
    return dict(palette)


def _brand_palette(palette: dict[str, Any], brand_color: str) -> tuple[dict[str, Any], bool]:
    brand_hex = _hex(brand_color)
    if not brand_hex or brand_hex in {palette["background"], palette["backgroundAlt"]}:
        return palette, False
    if _contrast(brand_hex, palette["background"]) < 1.45:
        return palette, False
    adjusted = _copy_palette(palette)
    if brand_hex != adjusted["accent"]:
        # Preserve the family's second accent unless it collides with the brand.
        if adjusted["accent2"] == brand_hex:
            adjusted["accent2"] = adjusted["accent"]
    adjusted["accent"] = brand_hex
    adjusted["onAccent"] = _readable_on(brand_hex)
    return adjusted, True


def _recent_set(recent: dict[str, Any] | None, key: str) -> set[str]:
    if not isinstance(recent, dict):
        return set()
    value = recent.get(key)
    if isinstance(value, str):
        return {value}
    if isinstance(value, (list, tuple, set)):
        return {str(item) for item in value if str(item)}
    return set()


def _recent_any(recent: dict[str, Any] | None, *keys: str) -> set[str]:
    merged: set[str] = set()
    for key in keys:
        merged |= _recent_set(recent, key)
    return merged


def _recent_order(recent: dict[str, Any] | None, *keys: str) -> list[str]:
    """Newest-first memory list across aliases, used to avoid the last pick."""
    if not isinstance(recent, dict):
        return []
    order: list[str] = []
    for key in keys:
        value = recent.get(key)
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple, set)):
            continue
        for item in value:
            text = str(item or "")
            if text and text not in order:
                order.append(text)
    return order


def _rotate(items: tuple[str, ...] | list[str], shift: int) -> list[str]:
    values = list(items)
    if not values:
        return []
    shift %= len(values)
    return values[shift:] + values[:shift]


def _family_score(
    family: dict[str, Any],
    topic_brief: dict[str, Any],
    seed: str,
    recent_families: set[str],
    last_family: str = "",
) -> float:
    primary = str(topic_brief.get("primaryDomain") or "")
    secondary = str(topic_brief.get("secondaryDomain") or "")
    topic_kind = str(topic_brief.get("topicKind") or "")
    score = 0.0
    if primary in family["domains"]:
        score += 9.0
    if secondary and secondary in family["domains"]:
        score += 3.5
    if topic_kind and topic_kind in family["topicKinds"]:
        score += 2.5
    energy = str((topic_brief.get("pacing") or {}).get("energy") or "")
    if energy == "urgent" and family["key"] in {"kinetic_tabloid", "chromatic_swiss", "terminal_amber", "nocturne_cinema"}:
        score += 1.4
    if energy == "gentle" and family["key"] in {"quiet_minimal", "editorial_ivory", "documentary_field", "botanical_atlas"}:
        score += 1.4
    if family["key"] in recent_families:
        score -= 100.0
    # Even if memory is full of every family, never repeat the immediately
    # previous one.
    if last_family and family["key"] == last_family:
        score -= 50.0
    jitter = (_digest(f"{seed}:family:{family['key']}") % 1000) / 1000.0
    return score + jitter


def _clamp01(value: float) -> float:
    return round(max(0.0, min(1.0, value)), 3)


def build_art_direction(
    topic_brief: dict[str, Any] | None,
    *,
    seed: str = "",
    identity: Any = None,
    master_direction: dict[str, Any] | None = None,
    playbook: dict[str, Any] | None = None,
    brand: str = "",
    brand_color: str = "",
    format_hint: str = "vertical",
    scene_count: int = 6,
    duration_sec: int = 30,
    recent: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a coherent, renderer-ready art direction for one production."""
    topic = topic_brief if isinstance(topic_brief, dict) else {}
    recent = recent if isinstance(recent, dict) else {}
    subject = str(topic.get("subject") or "untitled production")
    topic_kind = str(topic.get("topicKind") or getattr(identity, "topic_kind", "general") or "general")
    n_scenes = max(1, int(scene_count or 6))
    base_seed = f"{seed}|{subject}|{topic_kind}"

    recent_families = _recent_any(recent, "families", "familyKeys")
    recent_family_order = _recent_order(recent, "families", "familyKeys")
    last_family = recent_family_order[0] if recent_family_order else ""
    family = max(
        FAMILIES,
        key=lambda item: (
            _family_score(item, topic, base_seed, recent_families, last_family),
            -FAMILIES.index(item),
        ),
    )
    fseed = _digest(f"{base_seed}|{family['key']}")

    # Palette: stay inside the family's coherent colour world, avoid recent
    # palettes, and respect an explicit brand colour as the accent.
    recent_palettes = _recent_any(recent, "palettes", "paletteKeys")
    palette_key = _pick(
        family["palettes"], recent_palettes, fseed,
        _recent_order(recent, "palettes", "paletteKeys"),
    )
    palette = _copy_palette(PALETTES[palette_key])
    palette, brand_applied = _brand_palette(palette, brand_color)
    palette["key"] = palette_key
    palette["brandAccent"] = bool(brand_applied)

    pair_key = _pick(
        family["type"], _recent_any(recent, "typography", "typographyKeys"), fseed // 7,
        _recent_order(recent, "typography", "typographyKeys"),
    )
    typography = _expand_typography(pair_key)

    layout_system = _pick(
        family["layouts"], _recent_any(recent, "layoutSystems", "layouts"), fseed // 11,
        _recent_order(recent, "layoutSystems", "layouts"),
    )
    layout_base = LAYOUTS[layout_system]
    accent_shape = _pick(family["accents"], set(), fseed // 13)
    card_style = _pick(family["cards"], set(), fseed // 17)
    kicker_style = _pick(family["kickers"], set(), fseed // 19)
    bullet_style = _pick(family["bullets"], set(), fseed // 23)
    rule_style = _pick(family["rules"], set(), fseed // 29)
    align_base = layout_base["align"]
    if align_base == "alternate_side":
        align_first = "left" if (fseed // 31) % 2 == 0 else "right"
    else:
        align_first = align_base

    recent_motifs = _recent_any(recent, "motifs", "motifKeys")
    motif = _pick(
        family["motifs"], recent_motifs, fseed // 37,
        _recent_order(recent, "motifs", "motifKeys"),
    )
    if motif not in SUPPORTED_MOTIFS:
        motif = "contour"
    motif_order = [motif] + [item for item in _rotate(family["motifs"], (fseed // 41) % len(family["motifs"])) if item != motif]
    motif_order = [item for item in motif_order if item in SUPPORTED_MOTIFS]
    frame = _pick(family["frames"], set(), fseed // 43)

    recent_transitions = _recent_any(recent, "transitions", "transitionKeys")
    primary_transition = _pick(
        family["transitions"], recent_transitions, fseed // 47,
        _recent_order(recent, "transitions", "transitionKeys"),
    )
    transition_order = [primary_transition] + [
        item for item in _rotate(family["transitions"], (fseed // 53) % len(family["transitions"]))
        if item != primary_transition
    ]
    reveal = _pick(family["reveals"], set(), fseed // 59)
    easing = str(family["easing"])

    energy = str((topic.get("pacing") or {}).get("energy") or "steady")
    cameras = _rotate(_MOTION_CAMERAS.get(energy, _MOTION_CAMERAS["steady"]), (fseed // 61) % 6)

    atmosphere_key = _pick(family["atmospheres"], set(), fseed // 67)
    atmosphere_base = ATMOSPHERES[atmosphere_key]
    jitter = lambda offset: ((fseed // offset) % 11) / 10.0  # noqa: E731
    atmosphere = {
        "key": atmosphere_key,
        "name": atmosphere_base["label"],
        "grain": _clamp01(atmosphere_base["grain"] + jitter(71) * 0.035),
        "scanlines": _clamp01(atmosphere_base["scanlines"] + jitter(73) * 0.03),
        "sweep": _clamp01(atmosphere_base["sweep"] + jitter(79) * 0.05),
        "vignette": _clamp01(atmosphere_base["vignette"] + jitter(83) * 0.04),
        "halftone": _clamp01(atmosphere_base["halftone"] + jitter(89) * 0.04),
        "lightLeak": _clamp01(atmosphere_base["lightLeak"] + jitter(97) * 0.04),
        "bloom": _clamp01(atmosphere_base["bloom"] + jitter(101) * 0.04),
        "signatureLayer": bool(atmosphere_base["signatureLayer"]),
    }

    caption_options = family["captions"]
    recent_captions = _recent_any(recent, "captions", "captionStyles")
    # Memory may store either caption keys or caption style names; avoid both.
    avoid_captions = {
        key for key in caption_options
        if key in recent_captions or CAPTIONS[key]["style"] in recent_captions
    }
    caption_key = _pick(
        caption_options, avoid_captions, fseed // 103,
        _recent_order(recent, "captions", "captionStyles"),
    )
    captions = dict(CAPTIONS[caption_key])
    captions["key"] = caption_key

    recent_backgrounds = _recent_any(recent, "backgrounds", "backgroundKinds")
    background_kind = _pick(
        family["backgrounds"], recent_backgrounds, fseed // 107,
        _recent_order(recent, "backgrounds", "backgroundKinds"),
    )
    background = {
        "kind": background_kind,
        "angle": 110 + (fseed // 109) % 90,
        "glow": _clamp01(0.24 + jitter(113) * 0.24),
        "grid": background_kind == "grid",
        "texture": atmosphere_key in {"paper_grain", "print_halftone", "riso_overprint", "celluloid"},
    }

    brand_placement = _pick(family["brands"], set(), fseed // 127)
    brand_style = _pick(("plain", "tracked", "pill", "rule", "badge"), set(), fseed // 131)
    brands = {
        "text": str(brand or ""),
        "placement": brand_placement,
        "style": brand_style,
        "show": bool(brand),
    }

    # Scene-level direction: rotate composition, motif, accent and transition
    # inside the production's grammar so no two adjacent scenes match and the
    # next production gets a different sequence from its own seed + memory.
    beats = topic.get("narrativeBeats") if isinstance(topic.get("narrativeBeats"), list) else []
    comps = _rotate(layout_base["compositions"], (fseed // 137) % len(layout_base["compositions"]))
    arc = topic.get("emotionalArc") if isinstance(topic.get("emotionalArc"), list) else []
    scene_directions: list[dict[str, Any]] = []
    alt_side = layout_system in {"split_counterweight", "full_type"} and (fseed // 139) % 2 == 0
    for index in range(n_scenes):
        beat = beats[index % len(beats)] if beats and isinstance(beats[index % len(beats)], dict) else {}
        if align_base == "alternate_side" or alt_side:
            scene_align = "left" if (index % 2 == 0) == (align_first == "left") else "right"
        else:
            scene_align = align_first
        accent_role = "accent2" if index % 3 == 1 and palette["accent2"] != palette["accent"] else "accent"
        scene_directions.append({
            "index": index,
            "role": str(beat.get("role") or ("hook" if index == 0 else "resolution" if index == n_scenes - 1 else "beat")),
            "intent": str(beat.get("intent") or ""),
            "emphasis": _EMPHASIS_CYCLE[index % len(_EMPHASIS_CYCLE)],
            "emotion": str(arc[index % len(arc)]) if arc else "",
            "composition": comps[index % len(comps)],
            "align": scene_align,
            "motif": motif_order[index % len(motif_order)] if motif_order else "none",
            "accentRole": accent_role,
            "transition": transition_order[index % len(transition_order)],
            "cameraMotion": cameras[index % len(cameras)],
            "reveal": _rotate(family["reveals"], index)[0] if family["reveals"] else reveal,
        })

    concept = {
        "title": subject,
        "familyLabel": family["label"],
        "mood": family["mood"],
        "thesis": str(topic.get("thesis") or ""),
        "tension": str(topic.get("tension") or ""),
        "metaphor": str((topic.get("visualMetaphors") or [""])[(fseed // 149) % max(1, len(topic.get("visualMetaphors") or [""]))] or ""),
        "emotionalArc": list(arc),
        "creativeAngle": str(topic.get("creativeAngle") or ""),
        "avoid": list(topic.get("clicheAvoid") or [])[:5],
    }

    signature_tokens = [
        family["key"], palette_key, "brand" if brand_applied else "",
        pair_key, layout_system, accent_shape, card_style, kicker_style,
        motif, frame, primary_transition, reveal, atmosphere_key, caption_key,
        background_kind,
    ]
    signature = "ad2_" + hashlib.sha256("|".join(signature_tokens).encode("utf-8")).hexdigest()[:14]
    # A seed-specific suffix keeps signatures unique even after all catalogues
    # have been used, without making the readable tokens ambiguous.
    if signature in _recent_set(recent, "signatures"):
        signature = "ad2_" + hashlib.sha256(
            ("|".join(signature_tokens) + f"|{base_seed}").encode("utf-8")
        ).hexdigest()[:16]

    layout = {
        "system": layout_system,
        "label": layout_base["label"],
        "align": align_first,
        "accentShape": accent_shape,
        "cardStyle": card_style if card_style in _CARD_STYLES else "none",
        "cardRadius": 0 if layout_system in {"full_type", "magazine_stack"} and card_style in {"solid", "paper", "ruled"} else 18,
        "kickerStyle": kicker_style,
        "bulletStyle": bullet_style,
        "ruleStyle": rule_style,
        "paddingScale": round(float(layout_base["paddingScale"]) + (jitter(151) - 0.5) * 0.06, 3),
        "titleScale": round(float(layout_base["titleScale"]) + (jitter(157) - 0.5) * 0.08, 3),
    }
    graphics = {
        "motif": motif,
        "signature": motif != "none",
        "frame": frame,
        "intensity": _clamp01((0.46 if atmosphere_base["grain"] < 0.06 else 0.62) + jitter(163) * 0.2),
        "sceneMotifs": motif_order,
    }
    motion = {
        "transition": primary_transition,
        "transitions": transition_order,
        "easing": easing,
        "reveal": reveal,
        "pacing": energy,
        "cameraMotions": cameras,
        "cutEverySeconds": float((topic.get("pacing") or {}).get("cutEverySeconds") or 1.4),
    }
    audio = {
        "energy": energy,
        "sound": str(topic.get("sound") or ""),
        "cutEverySeconds": float((topic.get("pacing") or {}).get("cutEverySeconds") or 1.4),
    }
    art_direction = {
        "version": 2,
        "source": "creative-director-v2",
        "signature": signature,
        "family": family["key"],
        "familyLabel": family["label"],
        "seed": str(seed or ""),
        "format": format_hint,
        "concept": concept,
        "palette": palette,
        "typography": typography,
        "layout": layout,
        "background": background,
        "graphics": graphics,
        "motion": motion,
        "atmosphere": atmosphere,
        "captions": captions,
        "brand": brands,
        "audio": audio,
        "sceneDirections": scene_directions,
        "uniqueness": {
            "signature": signature,
            "family": family["key"],
            "paletteKey": palette_key,
            "typographyKey": pair_key,
            "layoutKey": layout_system,
            "motifKey": motif,
            "transitionKey": primary_transition,
            "captionKey": caption_key,
            "recentFamiliesAvoided": sorted(recent_families),
            "recentPalettesAvoided": sorted(recent_palettes),
            "recentLayoutsAvoided": sorted(_recent_set(recent, "layoutSystems")),
            "recentMotifsAvoided": sorted(recent_motifs),
        },
        "rendererTokens": {
            "backgroundColor": palette["background"],
            "backgroundAlt": palette["backgroundAlt"],
            "textColor": palette["ink"],
            "mutedColor": palette["muted"],
            "accentColor": palette["accent"],
            "secondaryAccent": palette["accent2"],
            "displayFont": typography["displayFamily"],
            "bodyFont": typography["bodyFamily"],
            "labelFont": typography["labelFamily"],
            "transition": primary_transition,
            "captionStyle": captions["style"],
        },
    }
    return art_direction


def apply_art_direction_to_scenes(
    scenes: list[dict[str, Any]],
    art_direction: dict[str, Any],
) -> list[dict[str, Any]]:
    """Attach per-scene design cues and apply the production's motion grammar."""
    if not isinstance(scenes, list) or not isinstance(art_direction, dict):
        return scenes
    palette = art_direction.get("palette") or {}
    directions = art_direction.get("sceneDirections") or []
    transitions = (art_direction.get("motion") or {}).get("transitions") or []
    valid_transitions = {"cut", "dissolve", "push", "wipe", "flash"}
    for index, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            continue
        if directions:
            cue = dict(directions[index % len(directions)])
        else:
            cue = {"index": index, "motif": (art_direction.get("graphics") or {}).get("motif", "none")}
        accent_role = cue.get("accentRole", "accent")
        accent = palette.get("accent2") if accent_role == "accent2" else palette.get("accent")
        if accent:
            cue["accentColor"] = accent
            scene["accentColor"] = accent
        cue.setdefault("index", index)
        scene["designCue"] = cue
        transition = str(cue.get("transition") or "")
        if transition in valid_transitions:
            scene["transitionStyle"] = transition
        elif transitions and str(transitions[index % len(transitions)]) in valid_transitions:
            scene["transitionStyle"] = transitions[index % len(transitions)]
        if not scene.get("cameraMotion") and cue.get("cameraMotion"):
            scene["cameraMotion"] = cue["cameraMotion"]
    return scenes


def art_direction_instruction(
    art_direction: dict[str, Any] | None,
    topic_brief: dict[str, Any] | None = None,
) -> str:
    """Compact prompt contract so the storyboard serves the design system."""
    if not isinstance(art_direction, dict) or not art_direction.get("palette"):
        return ""
    palette = art_direction.get("palette") or {}
    typography = art_direction.get("typography") or {}
    layout = art_direction.get("layout") or {}
    graphics = art_direction.get("graphics") or {}
    motion = art_direction.get("motion") or {}
    captions = art_direction.get("captions") or {}
    atmosphere = art_direction.get("atmosphere") or {}
    concept = art_direction.get("concept") or {}
    lines = [
        "ART DIRECTION (renderer contract for this production; do not revert to generic dark glass cards):",
        f"- Visual family: {art_direction.get('familyLabel', '')} — {concept.get('mood', '')}",
        f"- Palette: background {palette.get('background')}, surface {palette.get('surface')}, ink {palette.get('ink')}, accent {palette.get('accent')}, secondary {palette.get('accent2')}, highlight {palette.get('highlight')} ({palette.get('tone')} tone)",
        f"- Typography: {typography.get('name', '')}; display {typography.get('displayName')} ({typography.get('displayWeight')}), body {typography.get('bodyName')}, labels {typography.get('labelName')}",
        f"- Layout: {layout.get('label', layout.get('system'))}; align {layout.get('align')}; accent shape {layout.get('accentShape')}; card style {layout.get('cardStyle')}; kicker {layout.get('kickerStyle')}",
        f"- Graphics motif: {graphics.get('motif')} | frame: {graphics.get('frame')} | atmosphere: {atmosphere.get('name')}",
        f"- Motion: {motion.get('transition')} transitions, {motion.get('reveal')} reveals, {motion.get('easing')} easing, {motion.get('pacing')} pace; camera: {', '.join(motion.get('cameraMotions', [])[:4])}",
        f"- Captions: {captions.get('label', captions.get('style'))}",
        f"- Visual metaphor: {concept.get('metaphor', '')}",
    ]
    if topic_brief:
        lines.append(f"- Topic thesis: {topic_brief.get('thesis', '')}")
    avoid = concept.get("avoid") or []
    if avoid:
        lines.append("- Banned clichés for this reel: " + "; ".join(str(item) for item in avoid[:5]))
    lines.append(
        "- Write scene visuals around real subjects/materials from the topic and these palette accents. "
        "Every scene must show a different composition, proof object and motion beat; never repeat the same card layout."
    )
    return "\n".join(lines)


__all__ = [
    "PALETTES", "FONTS", "FONT_PAIRS", "LAYOUTS", "ATMOSPHERES", "CAPTIONS",
    "FAMILIES", "SUPPORTED_MOTIFS", "build_art_direction",
    "apply_art_direction_to_scenes", "art_direction_instruction",
]

