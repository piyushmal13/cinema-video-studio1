import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.senior_editor import apply_edit_plan, audit_edit


class SeniorEditorTests(unittest.TestCase):
    def test_no_profile_is_a_no_op(self):
        scenes = [{"headline": "A very long headline that should remain untouched for now"}]

        result = apply_edit_plan(scenes, {"available": False}, 20.0)

        self.assertEqual(result, scenes)

    def test_regular_reference_rebalances_weights_and_tightens_type(self):
        profile = {
            "available": True,
            "cadence": {"average_shot_sec": 4.6, "regularity": 0.98},
            "typography": {"available": True, "dominant_zone": "lower_third"},
        }
        scenes = [
            {"headline": "Global markets move on one clear signal today", "subline": "A", "weight": 3.0},
            {"headline": "Liquidity rotates", "weight": 1.0},
        ]

        result = apply_edit_plan(scenes, profile, 9.2)

        self.assertEqual([scene["weight"] for scene in result], [1.0, 1.0])
        self.assertEqual(result[0]["headline"], "Global markets move on one clear signal")
        self.assertEqual(result[0]["captionStyle"], "documentary")
        self.assertIn("Reference cadence: 4.60s regular beats", result[0]["editNote"])

    def test_non_matching_pacing_preserves_authored_weights(self):
        profile = {"available": True, "cadence": {"average_shot_sec": 10.0, "regularity": 0.98}}
        scenes = [{"headline": "One", "weight": 3.0}, {"headline": "Two", "weight": 1.0}]

        result = apply_edit_plan(scenes, profile, 8.0)

        self.assertEqual([scene["weight"] for scene in result], [3.0, 1.0])

    def test_hard_cut_reference_sets_cut_language_and_tightens_the_hook(self):
        profile = {
            "available": True,
            "cadence": {
                "average_shot_sec": 4.6,
                "regularity": 0.98,
                "transition_bias": "hard_cut",
            },
            "typography": {"available": False},
        }
        scenes = [
            {"headline": f"Beat {index}", "weight": 1.0, "visualTreatment": "hero_full_bleed"}
            for index in range(6)
        ]

        result = apply_edit_plan(scenes, profile, 27.6)

        self.assertTrue(all(scene["transitionStyle"] == "cut" for scene in result))
        self.assertAlmostEqual(result[0]["weight"], 0.75)
        self.assertAlmostEqual(result[1]["weight"], 0.9)
        self.assertIn("hard cuts", result[0]["editNote"])

    def test_audit_is_advisory_and_reports_real_issues(self):
        data = {
            "scenes": [
                {"headline": "One two three four five six seven eight"},
                {"headline": "Fine", "mediaFile": "media/a.jpg"},
            ]
        }

        report = audit_edit(data, {"available": True})

        self.assertTrue(report["passed"] is False)
        self.assertTrue(any("headline" in warning for warning in report["warnings"]))
        self.assertTrue(any("no real media" in warning for warning in report["warnings"]))

    def test_cli_writes_edited_video_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "video_data.json"
            style = root / "style.json"
            data.write_text(json.dumps({
                "totalDurationSec": 4.6,
                "scenes": [{"headline": "One two three four five six seven eight", "weight": 2.0}],
            }), encoding="utf-8")
            style.write_text(json.dumps({
                "available": True,
                "cadence": {"average_shot_sec": 4.6, "regularity": 0.98},
                "typography": {"available": False},
                "editor_rules": ["Keep one message per shot."],
            }), encoding="utf-8")

            result = subprocess.run([
                sys.executable, "scripts/senior_editor.py",
                "--data", str(data), "--style", str(style),
                "--output", str(root / "edited.json"),
            ], capture_output=True, text=True)

            self.assertEqual(result.returncode, 0, result.stderr)
            edited = json.loads((root / "edited.json").read_text(encoding="utf-8"))
            self.assertEqual(edited["scenes"][0]["weight"], 1.0)
            self.assertEqual(edited["scenes"][0]["headline"], "One two three four five six seven")
            self.assertEqual(edited["editorDirection"], ["Keep one message per shot."])


if __name__ == "__main__":
    unittest.main()
