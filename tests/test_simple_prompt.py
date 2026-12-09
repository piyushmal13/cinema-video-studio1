"""A short prompt must still produce a complete, renderable production plan.

This covers the no-key path: a user sends one or two words, providers are
unavailable, and the studio must still return a timed storyboard with a valid
keyframe plan instead of an empty or placeholder film.
"""

import unittest

from scripts.fallback_storyboard import build_varied_storyboard
from scripts.viral_craft import build_edit_plan, validate_edit_plan


def _plan_for(prompt: str, job_id: str) -> tuple[dict, dict, dict]:
    storyboard = build_varied_storyboard(
        prompt, "", "#D4AF37", "shorts", False, min_words=35, job_id=job_id
    )
    total = 0.0
    for index, scene in enumerate(storyboard["scenes"]):
        scene["startSec"] = round(total, 2)
        total += 3.5
        scene["endSec"] = round(total, 2)
    storyboard["totalDurationSec"] = total
    plan = build_edit_plan(
        storyboard["scenes"], job_id=job_id, total_duration=total
    )
    return storyboard, plan, {"totalDurationSec": total, "scenes": storyboard["scenes"]}


class SimplePromptTests(unittest.TestCase):
    def test_one_word_prompt_builds_a_complete_production_plan(self):
        storyboard, plan, data = _plan_for("gold", "simple-one-word")
        scenes = data["scenes"]
        self.assertGreaterEqual(len(scenes), 4)
        self.assertGreaterEqual(len(storyboard["narration"].split()), 35)
        self.assertTrue(all(str(scene.get("headline", "")).strip() for scene in scenes))
        queries = [str(scene.get("visualQuery", "")) for scene in scenes]
        self.assertTrue(all(queries))
        self.assertEqual(len(set(queries)), len(queries), "every scene must search a different subject")
        validation = validate_edit_plan(plan)
        self.assertTrue(validation["passed"], validation["problems"])
        for craft in plan["scenes"]:
            labels = {item["label"] for item in craft["keyframes"]}
            self.assertIn("entry", labels)
            opacity = [item for item in craft["keyframes"] if item["property"] == "opacity"]
            self.assertTrue(all(item["from"] > 0 for item in opacity))
            self.assertGreaterEqual(len(craft["typography"]["wordHits"]), 1)

    def test_two_short_prompts_produce_different_films(self):
        first, first_plan, _ = _plan_for("gold", "prompt-a")
        second, second_plan, _ = _plan_for("gold", "prompt-b")
        self.assertNotEqual(first["narration"], second["narration"])
        self.assertNotEqual(
            [scene["headline"] for scene in first["scenes"]],
            [scene["headline"] for scene in second["scenes"]],
        )
        self.assertNotEqual(first_plan["scenes"], second_plan["scenes"])

    def test_offline_fallback_is_marked_as_degraded(self):
        storyboard, _, _ = _plan_for("a short film about rain", "degraded-check")
        self.assertTrue(storyboard["degradedMode"])
        self.assertEqual(storyboard["storyboardProvider"], "subject-led-fallback")


if __name__ == "__main__":
    unittest.main()
