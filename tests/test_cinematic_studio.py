import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import cinematic_studio, deep_research
from scripts.format_playbooks import resolve_playbook


def _scenes():
    roles = ["hook", "problem", "feature_proof_1", "key_detail", "cta"]
    return [
        {
            "headline": f"Scene {index}",
            "storyRole": role,
            "visualQuery": "studio workflow interface closeup macro" if index == 2 else "cinematic studio workspace",
            "cameraMotion": ("zoom_in", "pan_right", "dolly_push", "pan_left", "zoom_out")[index],
            "effects": ["cinematic_polish"],
        }
        for index, role in enumerate(roles)
    ]


class CinematicStudioTests(unittest.TestCase):
    def test_four_distinct_desks_and_competition(self):
        playbook = resolve_playbook("Create an Apple-style product film for Cinema Video Studio", "product", "product")
        scenes = _scenes()
        proposals = {
            key: cinematic_studio.propose_final_cut(key, scenes, playbook, "cinematic product film", "job-1")
            for key in cinematic_studio.FINAL_CUT_DESKS
        }
        self.assertEqual(len(proposals), 4)
        shot_sequences = {
            tuple(direction["shotSize"] for direction in proposals[key]["directions"])
            for key in proposals
        }
        self.assertGreaterEqual(len(shot_sequences), 2)
        for proposal in proposals.values():
            self.assertEqual(proposal["directionCount"], len(scenes))
            for direction in proposal["directions"]:
                self.assertTrue(direction["lens"])
                self.assertTrue(direction["shadowStyle"])
                self.assertTrue(direction["colorGrade"])
                self.assertGreaterEqual(len(direction["microBeats"]), 1)
                self.assertEqual(direction["motionTrack"]["source"], "camera_direction")
        selected = cinematic_studio.select_final_cut(proposals, playbook, scenes, "cinematic product film", "job-1")
        self.assertEqual(selected["winner"], "apple_product_film")
        self.assertEqual(len(selected["directions"]), len(scenes))
        self.assertEqual(len(selected["desks"]), 4)
        scores = [item["score"] for item in selected["desks"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_apply_selected_cut_and_per_second_timeline(self):
        playbook = resolve_playbook("Fast news explainer video", "news", "news")
        scenes = _scenes()
        proposals = {
            key: cinematic_studio.propose_final_cut(key, scenes, playbook, "news reel", "job-2")
            for key in cinematic_studio.FINAL_CUT_DESKS
        }
        selected = cinematic_studio.select_final_cut(proposals, playbook, scenes, "news reel", "job-2")
        self.assertEqual(selected["winner"], "kinetic_editorial")
        scenes, cut = cinematic_studio.apply_selected_cut(scenes, selected)
        for index, scene in enumerate(scenes):
            self.assertIn("finalCut", scene)
            self.assertEqual(scene["shotSize"], scene["finalCut"]["shotSize"])
            scene["startSec"] = index * 2.5
            scene["endSec"] = (index + 1) * 2.5
        timeline = cinematic_studio.build_edit_timeline(scenes)
        self.assertEqual(cut["sceneCount"], len(scenes))
        self.assertGreaterEqual(len(timeline), len(scenes))
        self.assertEqual([item["atSec"] for item in timeline], sorted(item["atSec"] for item in timeline))
        for item in timeline:
            self.assertIn(item["event"], {"light_pulse", "punch_in", "caption_pop", "speed_ramp", "shadow_shift", "particle_burst", "glitch_hit"})
            self.assertLess(item["atSec"], scenes[item["sceneIndex"]]["endSec"])
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "final_cut_competition.json"
            cinematic_studio.write_final_cut_report(target, cut, timeline)
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["winner"], "kinetic_editorial")
            self.assertEqual(payload["timelineEventCount"], len(timeline))

    def test_measured_focus_track_replaces_direction_track(self):
        playbook = resolve_playbook("Product promo", "product", "product")
        scenes = _scenes()
        proposals = {
            key: cinematic_studio.propose_final_cut(key, scenes, playbook, "product", "job-3")
            for key in cinematic_studio.FINAL_CUT_DESKS
        }
        selected = cinematic_studio.select_final_cut(proposals, playbook, scenes, "product", "job-3")
        scenes, _ = cinematic_studio.apply_selected_cut(scenes, selected)
        cinematic_studio.update_motion_track(
            scenes[0],
            {"start": {"x": 0.3, "y": 0.4}, "end": {"x": 0.65, "y": 0.5}, "confidence": 0.84, "source": "saliency_path"},
        )
        track = scenes[0]["finalCut"]["motionTrack"]
        self.assertEqual(track["start"], {"x": 0.3, "y": 0.4})
        self.assertEqual(track["end"], {"x": 0.65, "y": 0.5})
        self.assertEqual(track["source"], "saliency_path")
        self.assertEqual(track["confidence"], 0.84)

    def test_unknown_desk_raises(self):
        with self.assertRaises(KeyError):
            cinematic_studio.propose_final_cut("missing", [], {}, "", "")


class DeepResearchTests(unittest.TestCase):
    def test_fallback_without_network(self):
        with patch.object(deep_research, "_wikipedia_summary", return_value=None), patch.object(
            deep_research, "_duckduckgo_instant", return_value=None
        ):
            report = deep_research.collect_deep_research(
                "Create a 24 second product promo for Cinema Video Studio",
                existing_context="Existing brief context",
                playbook={"key": "product_ad"},
                timeout=0.1,
            )
        self.assertEqual(report["sourcesFound"], 0)
        self.assertEqual(report["mode"], "existing_context_only")
        self.assertIn("Existing brief context", report["context"])
        self.assertIn("Research questions", report["context"])
        self.assertEqual(len(report["researchQuestions"]), 4)
        self.assertFalse(report["enabled"] is False)

    def test_external_sources_keep_urls_and_are_bounded(self):
        source = {
            "source": "wikipedia",
            "title": "Product film",
            "extract": "A product film presents a product.",
            "url": "https://en.wikipedia.org/wiki/Product_film",
            "fetched": True,
        }
        with patch.object(deep_research, "_wikipedia_summary", return_value=source), patch.object(
            deep_research, "_duckduckgo_instant", return_value=None
        ):
            report = deep_research.collect_deep_research("product film", timeout=0.1)
        self.assertEqual(report["sourcesFound"], 1)
        self.assertEqual(report["mode"], "external_open_sources")
        self.assertIn("https://en.wikipedia.org/wiki/Product_film", report["context"])
        self.assertEqual(report["sources"][0]["url"], source["url"])
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "deep_research_report.json"
            deep_research.write_deep_research_report(str(target), report)
            self.assertTrue(target.is_file())

    def test_disabled_research_makes_no_calls(self):
        with patch.object(deep_research, "_wikipedia_summary") as wiki, patch.object(
            deep_research, "_duckduckgo_instant"
        ) as ddg:
            report = deep_research.collect_deep_research("product film", enabled=False)
        wiki.assert_not_called()
        ddg.assert_not_called()
        self.assertEqual(report["mode"], "research_questions_only")


if __name__ == "__main__":
    unittest.main()
