import itertools
import re
import unittest

from scripts.art_direction import (
    ATMOSPHERES,
    CAPTIONS,
    FAMILIES,
    FONT_PAIRS,
    FONTS,
    LAYOUTS,
    PALETTES,
    SUPPORTED_MOTIFS,
    apply_art_direction_to_scenes,
    art_direction_instruction,
    build_art_direction,
)
from scripts.topic_comprehension import comprehend_topic


def _luminance(value: str) -> float:
    channels = [int(value.lstrip("#")[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first: str, second: str) -> float:
    a, b = _luminance(first), _luminance(second)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def _brief(topic: str = "How does the forex bid-ask spread work for new traders?"):
    return comprehend_topic(topic, topic_kind="explainer", duration_sec=30, seed="job-base")


def _recent_from(direction: dict, *, only: bool = False) -> dict:
    """Build the memory contract from one art direction."""
    uniqueness = direction.get("uniqueness") or {}
    labels = {
        "signatures": direction["signature"],
        "families": direction["family"],
        "palettes": direction["palette"]["key"],
        "typography": direction["typography"]["key"],
        "layoutSystems": direction["layout"]["system"],
        "motifs": direction["graphics"]["motif"],
        "transitions": direction["motion"]["transition"],
        "captions": direction["captions"]["key"],
        "backgrounds": direction["background"]["kind"],
    }
    result = {key: [value] for key, value in labels.items()}
    if only:
        result["signatures"].extend(uniqueness.get("recentSignatures") or [])
    return result


class ArtDirectionContractTests(unittest.TestCase):
    def test_builds_complete_renderer_ready_contract(self):
        topic = _brief()
        ad = build_art_direction(
            topic,
            seed="job-contract",
            brand="Studio",
            format_hint="vertical",
            scene_count=6,
            duration_sec=30,
        )
        for field in (
            "version", "source", "signature", "family", "familyLabel", "concept",
            "palette", "typography", "layout", "background", "graphics", "motion",
            "atmosphere", "captions", "brand", "audio", "sceneDirections",
            "uniqueness", "rendererTokens",
        ):
            self.assertIn(field, ad)
        self.assertEqual(ad["version"], 2)
        self.assertEqual(ad["source"], "creative-director-v2")
        self.assertTrue(ad["signature"].startswith("ad2_"))
        self.assertIn(ad["family"], {family["key"] for family in FAMILIES})

        palette = ad["palette"]
        for key in (
            "background", "backgroundAlt", "surface", "surfaceStrong", "ink",
            "muted", "accent", "accent2", "highlight", "onAccent",
        ):
            self.assertRegex(palette[key], r"^#[0-9A-F]{6}$")
        # Text must stay readable on every surface, and on the accent.
        self.assertGreaterEqual(_contrast(palette["ink"], palette["surface"]), 4.5)
        self.assertGreaterEqual(_contrast(palette["ink"], palette["background"]), 4.5)
        self.assertGreaterEqual(_contrast(palette["onAccent"], palette["accent"]), 4.5)
        self.assertIn(palette["tone"], {"light", "dark", "vivid"})
        self.assertEqual(palette["key"], ad["uniqueness"]["paletteKey"])

        typo = ad["typography"]
        self.assertIn(typo["key"], FONT_PAIRS)
        self.assertTrue(typo["displayFamily"])
        self.assertIn(typo["displayWeight"], FONTS[FONT_PAIRS[typo["key"]]["display"]]["weights"])
        self.assertIn(typo["bodyWeight"], FONTS[FONT_PAIRS[typo["key"]]["body"]]["weights"])
        self.assertIn(typo["labelWeight"], FONTS[FONT_PAIRS[typo["key"]]["label"]]["weights"])

        layout = ad["layout"]
        self.assertIn(layout["system"], LAYOUTS)
        self.assertIn(layout["accentShape"], {"bar", "tape", "underline", "frame", "rule", "bracket", "dot", "none"})
        self.assertIn(layout["cardStyle"], {"none", "tinted", "solid", "ruled", "glass", "paper", "ribbon"})
        self.assertIn(layout["align"], {"left", "center", "right"})
        self.assertGreater(layout["paddingScale"], 0.5)
        self.assertGreater(layout["titleScale"], 0.5)

        self.assertIn(ad["graphics"]["motif"], SUPPORTED_MOTIFS)
        self.assertIn(ad["graphics"]["frame"], {"film_gate", "crop_marks", "inset", "none"})
        self.assertTrue(all(m in SUPPORTED_MOTIFS for m in ad["graphics"]["sceneMotifs"]))
        self.assertIn(ad["motion"]["transition"], {"cut", "dissolve", "push", "wipe", "flash"})
        self.assertIn(ad["motion"]["easing"], {"silky", "snap", "snappy", "spring", "crisp", "brisk", "linear"})
        self.assertEqual(ad["motion"]["pacing"], topic["pacing"]["energy"])
        self.assertIn(ad["atmosphere"]["key"], ATMOSPHERES)
        for channel in ("grain", "scanlines", "sweep", "vignette", "halftone", "lightLeak", "bloom"):
            self.assertGreaterEqual(ad["atmosphere"][channel], 0.0)
            self.assertLessEqual(ad["atmosphere"][channel], 1.0)
        self.assertIn(ad["captions"]["key"], CAPTIONS)
        self.assertIn(ad["captions"]["style"], {"clean", "documentary", "editorial", "karaoke", "ticker", "box"})
        self.assertIn(ad["captions"]["background"], {"shadow", "underline", "none", "pill", "bar"})
        self.assertIn(ad["captions"]["position"], {"low", "lower", "mid_low"})

        tokens = ad["rendererTokens"]
        self.assertEqual(tokens["backgroundColor"], palette["background"])
        self.assertEqual(tokens["textColor"], palette["ink"])
        self.assertEqual(tokens["accentColor"], palette["accent"])
        self.assertEqual(tokens["displayFont"], typo["displayFamily"])
        self.assertEqual(tokens["bodyFont"], typo["bodyFamily"])
        self.assertEqual(tokens["labelFont"], typo["labelFamily"])
        self.assertEqual(tokens["transition"], ad["motion"]["transition"])
        self.assertEqual(tokens["captionStyle"], ad["captions"]["style"])
        self.assertEqual(ad["brand"]["show"], True)
        self.assertEqual(ad["brand"]["text"], "Studio")

    def test_is_deterministic_for_the_same_seed(self):
        topic = _brief()
        first = build_art_direction(topic, seed="job-same", scene_count=6, duration_sec=30)
        second = build_art_direction(topic, seed="job-same", scene_count=6, duration_sec=30)
        self.assertEqual(first, second)
        self.assertEqual(first["signature"], second["signature"])

    def test_signatures_are_unique_across_many_seeds(self):
        topic = _brief()
        signatures = {
            build_art_direction(topic, seed=f"job-{index}", scene_count=5, duration_sec=30)["signature"]
            for index in range(60)
        }
        self.assertEqual(len(signatures), 60)
        for signature in signatures:
            self.assertRegex(signature, r"^ad2_[0-9a-f]{14}$")

    def test_domain_grounding_prefers_matching_family(self):
        finance = _brief("How does the forex bid-ask spread work for new traders?")
        travel = _brief("Best street food in Bangkok for curious travellers")
        finance_family = next(f for f in FAMILIES if f["key"] == build_art_direction(finance, seed="f1")["family"])
        travel_ad = build_art_direction(travel, seed="t1")
        travel_family = next(f for f in FAMILIES if f["key"] == travel_ad["family"])
        self.assertIn(finance["primaryDomain"], finance_family["domains"])
        self.assertIn(travel["primaryDomain"], travel_family["domains"])

    def test_light_and_dark_tone_follow_the_selected_palette(self):
        tones = set()
        for seed in ("tone-1", "tone-2", "tone-3", "tone-4", "tone-5", "tone-6"):
            ad = build_art_direction(_brief(), seed=seed)
            tones.add(ad["palette"]["tone"])
            if ad["palette"]["tone"] == "light":
                self.assertGreater(_contrast(ad["palette"]["ink"], ad["palette"]["background"]), 4.5)
        self.assertTrue(tones)
        light_keys = {key for key, palette in PALETTES.items() if palette["tone"] == "light"}
        dark_keys = {key for key, palette in PALETTES.items() if palette["tone"] == "dark"}
        self.assertTrue(light_keys and dark_keys)
        for key in ("paper_red", "paper_yellow", "editorial_ivory", "cobalt_cream"):
            self.assertIn(key, PALETTES)

    def test_scene_directions_rotate_within_the_production(self):
        topic = _brief()
        ad = build_art_direction(topic, seed="scene-dir", scene_count=6, duration_sec=30)
        directions = ad["sceneDirections"]
        self.assertEqual(len(directions), 6)
        self.assertEqual([item["index"] for item in directions], list(range(6)))
        self.assertEqual(directions[0]["role"], "hook")
        self.assertEqual(directions[-1]["role"], "resolution")
        self.assertTrue(all(item["motif"] in SUPPORTED_MOTIFS for item in directions))
        self.assertTrue(all(item["transition"] in {"cut", "dissolve", "push", "wipe", "flash"} for item in directions))
        self.assertGreater(len({item["composition"] for item in directions}), 1)
        self.assertTrue(all(item["emotion"] for item in directions))

    def test_apply_art_direction_to_scenes_attaches_cues_and_motion(self):
        ad = build_art_direction(_brief(), seed="scene-apply", scene_count=5, duration_sec=30)
        scenes = [
            {"type": "cinema_hero", "headline": "One"},
            {"type": "step_list", "headline": "Two", "cameraMotion": "locked_off"},
            {"type": "split_compare", "headline": "Three"},
            {"type": "data_stage", "headline": "Four"},
            {"type": "cinema_outro", "headline": "Five"},
        ]
        result = apply_art_direction_to_scenes(scenes, ad)
        self.assertIs(result, scenes)
        palette = ad["palette"]
        for index, scene in enumerate(scenes):
            cue = scene["designCue"]
            self.assertEqual(cue["index"], index)
            self.assertIn(cue["motif"], SUPPORTED_MOTIFS)
            self.assertIn(scene["accentColor"], {palette["accent"], palette["accent2"]})
            self.assertEqual(cue["accentColor"], scene["accentColor"])
            self.assertIn(scene["transitionStyle"], {"cut", "dissolve", "push", "wipe", "flash"})
        self.assertEqual(scenes[1]["cameraMotion"], "locked_off")
        self.assertIn(scenes[0]["cameraMotion"], ad["motion"]["cameraMotions"])
        # Input list shape is preserved even for invalid payloads.
        self.assertEqual(apply_art_direction_to_scenes([], ad), [])
        self.assertEqual(apply_art_direction_to_scenes([{"type": "x"}], None), [{"type": "x"}])

    def test_art_direction_instruction_states_the_contract(self):
        topic = _brief()
        ad = build_art_direction(topic, seed="instruction", scene_count=5, duration_sec=30)
        text = art_direction_instruction(ad, topic)
        self.assertIn("ART DIRECTION", text)
        self.assertIn(ad["palette"]["background"], text)
        self.assertIn(ad["typography"]["name"], text)
        self.assertIn(ad["graphics"]["motif"], text)
        self.assertIn("Banned clichés", text)
        self.assertIn(topic["thesis"], text)
        self.assertEqual(art_direction_instruction({}), "")
        self.assertEqual(art_direction_instruction(None, topic), "")


class ArtDirectionRotationTests(unittest.TestCase):
    def test_recent_memory_forces_a_fresh_family_and_visual_identity(self):
        topic = _brief()
        previous = build_art_direction(topic, seed="job-A", scene_count=6, duration_sec=30)
        recent = _recent_from(previous)
        following = build_art_direction(topic, seed="job-B", scene_count=6, duration_sec=30, recent=recent)
        self.assertNotEqual(following["family"], previous["family"])
        self.assertNotEqual(following["signature"], previous["signature"])
        self.assertNotEqual(following["palette"]["key"], previous["palette"]["key"])
        self.assertNotEqual(following["palette"]["background"], previous["palette"]["background"])
        self.assertNotEqual(following["typography"]["key"], previous["typography"]["key"])
        self.assertNotEqual(following["layout"]["system"], previous["layout"]["system"])
        self.assertNotEqual(following["graphics"]["motif"], previous["graphics"]["motif"])
        self.assertNotEqual(following["motion"]["transition"], previous["motion"]["transition"])
        self.assertNotEqual(following["captions"]["key"], previous["captions"]["key"])
        self.assertEqual(following["uniqueness"]["recentFamiliesAvoided"], [previous["family"]])
        self.assertEqual(following["uniqueness"]["recentPalettesAvoided"], [previous["palette"]["key"]])
        self.assertEqual(following["uniqueness"]["recentMotifsAvoided"], [previous["graphics"]["motif"]])

    def test_long_rotation_chain_never_repeats_consecutive_family_or_signature(self):
        topic = _brief()
        history: list[dict] = []
        recent = {
            "signatures": [], "families": [], "palettes": [], "typography": [],
            "layoutSystems": [], "motifs": [], "transitions": [], "captions": [],
            "backgrounds": [],
        }
        for index in range(10):
            ad = build_art_direction(topic, seed=f"chain-{index}", scene_count=5, duration_sec=30, recent=recent)
            if history:
                previous = history[-1]
                self.assertNotEqual(ad["signature"], previous["signature"])
                self.assertNotEqual(ad["family"], previous["family"])
                self.assertNotEqual(ad["palette"]["key"], previous["palette"]["key"])
                self.assertNotEqual(ad["palette"]["background"], previous["palette"]["background"])
                self.assertNotEqual(ad["typography"]["key"], previous["typography"]["key"])
                self.assertNotEqual(ad["layout"]["system"], previous["layout"]["system"])
                self.assertNotEqual(ad["graphics"]["motif"], previous["graphics"]["motif"])
                self.assertNotEqual(ad["motion"]["transition"], previous["motion"]["transition"])
                self.assertNotEqual(ad["captions"]["key"], previous["captions"]["key"])
                self.assertNotEqual(ad["background"]["kind"], previous["background"]["kind"])
            history.append(ad)
            current = _recent_from(ad)
            for key, values in current.items():
                merged = [values[0]] + [item for item in recent[key] if item != values[0]]
                recent[key] = merged[:3]

    def test_exhausted_memory_still_returns_a_valid_direction(self):
        all_keys = {
            "signatures": [],
            "families": [family["key"] for family in FAMILIES],
            "palettes": list(PALETTES),
            "typography": list(FONT_PAIRS),
            "layoutSystems": list(LAYOUTS),
            "motifs": list(SUPPORTED_MOTIFS),
            "transitions": ["cut", "dissolve", "push", "wipe", "flash"],
            "captions": list(CAPTIONS),
            "backgrounds": ["solid", "split", "wash", "grid"],
        }
        ad = build_art_direction(_brief(), seed="exhausted", recent=all_keys)
        self.assertIn(ad["palette"]["background"], {p["background"] for p in PALETTES.values()})
        self.assertIn(ad["graphics"]["motif"], SUPPORTED_MOTIFS)
        self.assertTrue(ad["signature"].startswith("ad2_"))

    def test_exhausted_memory_never_repeats_the_immediately_previous_identity(self):
        previous = build_art_direction(_brief(), seed="previous-identity")
        full_memory = {
            "signatures": [previous["signature"]],
            "families": [previous["family"]] + [f["key"] for f in FAMILIES],
            "palettes": [previous["palette"]["key"]] + list(PALETTES),
            "typography": [previous["typography"]["key"]] + list(FONT_PAIRS),
            "layoutSystems": [previous["layout"]["system"]] + list(LAYOUTS),
            "motifs": [previous["graphics"]["motif"]] + list(SUPPORTED_MOTIFS),
            "transitions": [previous["motion"]["transition"]] + ["cut", "dissolve", "push", "wipe", "flash"],
            # Also exercise legacy style-name memory for captions.
            "captions": [previous["captions"]["style"]],
            "backgrounds": [previous["background"]["kind"]] + ["solid", "split", "wash", "grid"],
        }
        following = build_art_direction(
            _brief(), seed="previous-identity", scene_count=5, duration_sec=30,
            recent=full_memory,
        )
        self.assertNotEqual(following["signature"], previous["signature"])
        self.assertNotEqual(following["family"], previous["family"])
        self.assertNotEqual(following["palette"]["key"], previous["palette"]["key"])
        self.assertNotEqual(following["typography"]["key"], previous["typography"]["key"])
        self.assertNotEqual(following["layout"]["system"], previous["layout"]["system"])
        self.assertNotEqual(following["graphics"]["motif"], previous["graphics"]["motif"])
        self.assertNotEqual(following["motion"]["transition"], previous["motion"]["transition"])
        self.assertNotEqual(following["captions"]["key"], previous["captions"]["key"])
        self.assertNotEqual(following["background"]["kind"], previous["background"]["kind"])

    def test_recent_signature_collision_gets_a_new_suffix(self):
        ad = build_art_direction(_brief(), seed="collision", scene_count=5, duration_sec=30)
        # Only the signature collides; the rest of the identity stays available.
        recent = {"signatures": [ad["signature"]]}
        same = build_art_direction(_brief(), seed="collision", scene_count=5, duration_sec=30, recent=recent)
        self.assertNotEqual(same["signature"], ad["signature"])
        self.assertEqual(same["family"], ad["family"])
        self.assertRegex(same["signature"], r"^ad2_[0-9a-f]{16}$")


class ArtDirectionBrandTests(unittest.TestCase):
    def test_valid_brand_colour_becomes_readable_accent(self):
        ad = build_art_direction(
            _brief("Launch film for a fintech product"),
            seed="brand-1",
            brand="IFXTRADES",
            brand_color="#D4AF37",
        )
        self.assertEqual(ad["palette"]["accent"], "#D4AF37")
        self.assertTrue(ad["palette"]["brandAccent"])
        self.assertEqual(ad["palette"]["onAccent"], "#05080F")
        self.assertGreaterEqual(_contrast(ad["palette"]["accent"], ad["palette"]["onAccent"]), 4.5)
        self.assertTrue(ad["rendererTokens"]["accentColor"] == "#D4AF37")
        self.assertEqual(ad["brand"]["text"], "IFXTRADES")
        self.assertTrue(ad["brand"]["show"])

    def test_dark_brand_colour_gets_white_ink_and_low_contrast_is_ignored(self):
        dark_brand = build_art_direction(
            _brief("Launch film for a fintech product"),
            seed="brand-2",
            brand_color="#151515",
        )
        self.assertEqual(dark_brand["palette"]["accent"], "#151515")
        self.assertEqual(dark_brand["palette"]["onAccent"], "#FFFFFF")

        base = build_art_direction(_brief("Launch film for a fintech product"), seed="brand-3")
        ignored = build_art_direction(
            _brief("Launch film for a fintech product"),
            seed="brand-3",
            brand_color=base["palette"]["background"],
        )
        self.assertFalse(ignored["palette"]["brandAccent"])
        self.assertEqual(ignored["palette"]["accent"], base["palette"]["accent"])
        invalid = build_art_direction(_brief(), seed="brand-4", brand_color="not-a-colour")
        self.assertFalse(invalid["palette"]["brandAccent"])

    def test_brand_is_hidden_without_a_brand_name(self):
        ad = build_art_direction(_brief(), seed="brand-none")
        self.assertFalse(ad["brand"]["show"])
        self.assertEqual(ad["brand"]["text"], "")


class CatalogIntegrityTests(unittest.TestCase):
    def test_every_family_references_valid_catalogue_entries(self):
        for family in FAMILIES:
            with self.subTest(family=family["key"]):
                self.assertTrue(all(key in PALETTES for key in family["palettes"]))
                self.assertTrue(all(key in FONT_PAIRS for key in family["type"]))
                self.assertTrue(all(key in LAYOUTS for key in family["layouts"]))
                self.assertTrue(all(item in SUPPORTED_MOTIFS for item in family["motifs"]))
                self.assertTrue(all(key in ATMOSPHERES for key in family["atmospheres"]))
                self.assertTrue(all(key in CAPTIONS for key in family["captions"]))
                transitions = set(family["transitions"])
                self.assertTrue(transitions.issubset({"cut", "dissolve", "push", "wipe", "flash"}))
                self.assertGreaterEqual(len(transitions), 3)
                self.assertGreaterEqual(len(family["palettes"]), 3)
                self.assertGreaterEqual(len(family["type"]), 3)
                self.assertGreaterEqual(len(family["layouts"]), 3)

    def test_every_palette_has_readable_ink_and_on_accent(self):
        for key, palette in PALETTES.items():
            with self.subTest(palette=key):
                self.assertGreaterEqual(_contrast(palette["ink"], palette["background"]), 4.5)
                self.assertGreaterEqual(_contrast(palette["ink"], palette["surface"]), 4.5)
                self.assertGreaterEqual(_contrast(palette["onAccent"], palette["accent"]), 4.5)
                self.assertRegex(palette["onAccent"], r"^#[0-9A-F]{6}$")

    def test_every_font_pair_has_valid_families_and_weights(self):
        for key, pair in FONT_PAIRS.items():
            with self.subTest(pair=key):
                for role in ("display", "body", "label"):
                    font = FONTS[pair[role]]
                    self.assertTrue(font["stack"])
                    self.assertIn(pair[f"{role}Weight"], font["weights"])

    def test_catalogue_size_is_enough_for_sustained_rotation(self):
        self.assertGreaterEqual(len(FAMILIES), 16)
        self.assertGreaterEqual(len(PALETTES), 24)
        self.assertGreaterEqual(len(FONT_PAIRS), 10)
        self.assertGreaterEqual(len(LAYOUTS), 8)
        self.assertGreaterEqual(len(CAPTIONS), 7)
        self.assertGreaterEqual(len(SUPPORTED_MOTIFS), 12)


if __name__ == "__main__":
    unittest.main()
