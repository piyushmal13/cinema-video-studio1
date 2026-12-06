import unittest

from scripts.visual_director import ANIMATED_SCENE_TYPES, apply_motion_direction


def _scenes(count=6):
    types = ["cinema_hero", "editorial_montage", "process_diagram", "split_compare", "data_viz", "cinema_outro"]
    return [
        {
            "type": types[index % len(types)],
            "kicker": f"BEAT {index}",
            "headline": f"Headline {index}",
            "visualQuery": "concrete subject detail",
            "mediaMode": "video",
        }
        for index in range(count)
    ]


class MotionDirectionTests(unittest.TestCase):
    def test_explainer_gains_animated_scenes_between_open_and_close(self):
        scenes = _scenes(6)
        result = apply_motion_direction(scenes, "explainer", "job-animation-1")
        animated = [
            index for index, scene in enumerate(result)
            if scene["type"] in ANIMATED_SCENE_TYPES
        ]
        self.assertTrue(animated)
        self.assertNotIn(0, animated)
        self.assertNotIn(len(result) - 1, animated)
        for index in animated:
            scene = result[index]
            self.assertEqual(scene["mediaMode"], "graphic")
            self.assertIn(scene["visualTreatment"], {"character_stage", "walk_cycle", "product_stage"})
            self.assertIn(scene["characterAction"], {"present", "point", "think", "celebrate"})
            self.assertIn(scene["characterStyle"], {"toon", "stickman"})

    def test_same_job_produces_the_same_edit(self):
        first = apply_motion_direction(_scenes(7), "technology", "job-stable")
        second = apply_motion_direction(_scenes(7), "technology", "job-stable")
        self.assertEqual(
            [scene["type"] for scene in first],
            [scene["type"] for scene in second],
        )
        self.assertEqual(first[2].get("motif"), second[2].get("motif"))

    def test_newsroom_subjects_keep_their_live_action_grammar(self):
        scenes = _scenes(6)
        result = apply_motion_direction(scenes, "market_update", "job-market")
        self.assertTrue(all(scene["type"] not in ANIMATED_SCENE_TYPES for scene in result))

    def test_an_existing_animated_scene_is_completed_not_moved(self):
        scenes = [
            {"type": "character_explain", "headline": "A growth idea", "visualQuery": "arrow"},
            {"type": "cinema_outro", "headline": "Close", "visualQuery": "skyline"},
        ]
        result = apply_motion_direction(scenes, "general", "job-existing")
        self.assertEqual(result[0]["type"], "character_explain")
        self.assertEqual(result[0]["characterAction"], "present")
        self.assertEqual(result[0]["characterStyle"], "toon")
        self.assertEqual(result[0]["characterCount"], 1)
        self.assertEqual(result[0]["motif"], "growth")
        self.assertEqual(result[0]["mediaMode"], "graphic")

    def test_motifs_follow_the_line(self):
        scenes = [
            {"type": "cinema_hero", "headline": "Open", "visualQuery": "street"},
            {"type": "editorial_montage", "headline": "Context", "visualQuery": "desk"},
            {"type": "process_diagram", "headline": "Profit doubles this year", "visualQuery": "chart"},
            {"type": "split_compare", "headline": "The tradeoff", "visualQuery": "two paths"},
            {"type": "cinema_outro", "headline": "Close", "visualQuery": "skyline"},
        ]
        result = apply_motion_direction(scenes, "general", "job-motif")
        animated = [scene for scene in result if scene["type"] in ANIMATED_SCENE_TYPES]
        self.assertTrue(animated)
        self.assertEqual(animated[0]["motif"], "growth")


if __name__ == "__main__":
    unittest.main()
