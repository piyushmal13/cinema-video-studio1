import unittest

from scripts.viral_craft import (
    _ease,
    build_edit_plan,
    build_scene_craft,
    keyframe_value,
    validate_edit_plan,
)


def _scenes(count=6):
    return [
        {
            "headline": f"Headline {index}",
            "kicker": "BEAT",
            "cameraMotion": "zoom_in",
            "startSec": index * 4.0,
            "endSec": (index + 1) * 4.0,
            "shotSize": "wide",
        }
        for index in range(count)
    ]


class ViralCraftTests(unittest.TestCase):
    def test_plan_is_deterministic_per_job_but_differs_between_jobs(self):
        first = build_edit_plan(_scenes(), job_id="job-a", beats=[2.0, 5.0, 9.0], total_duration=24)
        second = build_edit_plan(_scenes(), job_id="job-a", beats=[2.0, 5.0, 9.0], total_duration=24)
        third = build_edit_plan(_scenes(), job_id="job-b", beats=[2.0, 5.0, 9.0], total_duration=24)
        self.assertEqual(first, second)
        self.assertNotEqual(first, third)

    def test_every_scene_gets_entry_drift_and_exit_keyframes(self):
        plan = build_edit_plan(_scenes(), job_id="job-k")
        for scene in plan["scenes"]:
            labels = {item["label"] for item in scene["keyframes"]}
            self.assertIn("entry", labels)
            self.assertIn("camera_drift", labels)
            self.assertIn("exit", labels)
            self.assertEqual(scene["typography"]["mode"] in {
                "word_by_word", "stagger_burst", "resolve"
            }, True)
            self.assertTrue(scene["captionInterrupt"]["line"])
            self.assertGreater(scene["captionInterrupt"]["durationSec"], 0)

    def test_hook_entry_is_already_moving_and_loop_rhymes(self):
        craft = build_scene_craft(
            _scenes()[0], 0, count=6, job_id="job-hook"
        )
        self.assertEqual(craft["role"], "hook")
        entry = next(item for item in craft["keyframes"] if item["label"] == "entry")
        self.assertGreater(entry["from"], 1.0)
        self.assertEqual(craft["typography"]["mode"], "stagger_burst")
        self.assertFalse(craft["loopRhyme"])
        payoff = build_scene_craft(_scenes()[-1], 5, count=6, job_id="job-hook")
        self.assertTrue(payoff["loopRhyme"])

    def test_punch_lands_on_nearest_musical_beat(self):
        scenes = [{
            "headline": "A three word headline",
            "cameraMotion": "static",
            "startSec": 0.0,
            "endSec": 8.0,
        }]
        craft = build_scene_craft(scenes[0], 1, count=4, job_id="punch-job", beats=[1.0, 4.0, 7.0])
        labels = {item["label"] for item in craft["keyframes"]}
        self.assertIn("punch_in", labels)
        punch = next(item for item in craft["keyframes"] if item["label"] == "punch_in")
        self.assertIn(round(punch["atSec"] + 0.10, 3), (1.0, 4.0, 7.0))

    def test_one_pattern_interrupt_in_the_middle_of_the_reel(self):
        plan = build_edit_plan(_scenes(8), job_id="interrupt-job")
        middle = plan["patternInterruptScenes"]
        self.assertEqual(len(middle), 1)
        self.assertTrue(0 < middle[0] < 7)
        self.assertEqual(plan["loopRhyme"], True)

    def test_multiple_retention_resets_follow_the_interrupt_explain_prove_reset_rhythm(self):
        plan = build_edit_plan(
            _scenes(8), job_id="reset-job", total_duration=32, beats=[2, 6, 11, 16, 21, 27]
        )
        self.assertEqual(plan["version"], 2)
        self.assertGreaterEqual(plan["resetCount"], 3)
        all_events = []
        for craft in plan["scenes"]:
            all_events.extend(craft.get("resets", []))
            if craft.get("interrupt"):
                all_events.append(craft["interrupt"])
        self.assertEqual(len(all_events), plan["resetCount"])
        self.assertEqual(
            len({round(float(item["atSec"]), 2) for item in all_events}),
            len(all_events),
        )
        self.assertTrue(all(
            item["style"] in {
                "flash", "wipe", "shake", "hold", "scale_pop",
                "object_pop", "particle_wipe", "whip_pan", "masked_reveal",
            }
            for item in all_events
        ))

    def test_scene_entry_never_starts_on_a_black_frame(self):
        plan = build_edit_plan(_scenes(6), job_id="no-black-entry")
        for scene in plan["scenes"]:
            opacity = [item for item in scene["keyframes"] if item["property"] == "opacity"]
            self.assertTrue(
                all(item["from"] > 0 for item in opacity),
                "a scene tween must not open at zero opacity",
            )
        self.assertTrue(validate_edit_plan(plan)["passed"], validate_edit_plan(plan)["problems"])

    def test_keyframe_interpolation_respects_named_easing(self):
        craft = {
            "keyframes": [
                {"atSec": 0.0, "durationSec": 1.0, "property": "scale",
                 "from": 1.1, "to": 1.0, "easing": "easeOutCubic", "label": "entry"},
            ]
        }
        self.assertAlmostEqual(keyframe_value(craft, "scale", 0.0), 1.1)
        self.assertAlmostEqual(keyframe_value(craft, "scale", 1.0), 1.0)
        middle = keyframe_value(craft, "scale", 0.5)
        self.assertGreater(middle, 1.0)
        self.assertLess(middle, 1.05)
        self.assertEqual(keyframe_value(craft, "x", 0.5, default=0.25), 0.25)

    def test_generated_plan_passes_its_own_validation(self):
        plan = build_edit_plan(
            _scenes(6), job_id="valid-job", beats=[2, 6, 10], total_duration=24
        )
        report = validate_edit_plan(plan)
        self.assertTrue(report["passed"], report["problems"])
        self.assertEqual(report["problems"], [])

    def test_validation_reports_broken_keyframes(self):
        plan = build_edit_plan(_scenes(4), job_id="broken-job")
        plan["scenes"][1]["keyframes"][0]["durationSec"] = 0
        plan["scenes"][1]["keyframes"][1]["easing"] = "wobble"
        plan["scenes"][1]["keyframes"].append({
            "atSec": 5.0, "durationSec": 0.2, "property": "opacity",
            "from": 0.0, "to": 3.0, "easing": "linear", "label": "bad_opacity",
        })
        plan["scenes"][2]["typography"]["mode"] = "explode"
        report = validate_edit_plan(plan)
        self.assertFalse(report["passed"])
        joined = " | ".join(report["problems"])
        self.assertIn("duration must be positive", joined)
        self.assertIn("unknown easing", joined)
        self.assertIn("opacity to is outside 0..1", joined)
        self.assertIn("invalid typography mode", joined)

    def test_validation_rejects_an_empty_plan(self):
        report = validate_edit_plan({"scenes": []})
        self.assertFalse(report["passed"])
        self.assertTrue(report["problems"])

    def test_easing_helpers_are_bounded(self):
        for easing in ("easeOutCubic", "easeInCubic", "easeInOutCubic",
                       "easeOutExpo", "easeOutBack", "snap", "linear"):
            self.assertAlmostEqual(_ease(0.0, easing), 0.0, places=4)
            self.assertAlmostEqual(_ease(1.0, easing), 1.0, places=4)
            self.assertGreaterEqual(_ease(0.5, easing), -0.2)


if __name__ == "__main__":
    unittest.main()
