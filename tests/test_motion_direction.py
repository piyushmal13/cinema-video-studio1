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
    def test_general_explainer_never_gets_injected_characters(self):
        scenes = _scenes(6)
        result = apply_motion_direction(scenes, "explainer", "job-animation-1")
        self.assertTrue(all(scene["type"] not in ANIMATED_SCENE_TYPES for scene in result))
        self.assertTrue(all(scene["mediaMode"] == "video" for scene in result))

    def test_existing_character_scene_is_reclassified_for_real_media(self):
        scenes = [
            {
                "type": "character_explain",
                "headline": "A growth idea",
                "visualQuery": "gold bullion bars in a secure vault",
                "visualTreatment": "character_stage",
                "characterAction": "present",
                "characterStyle": "stickman",
                "characterCount": 1,
                "mediaMode": "graphic",
            },
            {"type": "cinema_outro", "headline": "Close", "visualQuery": "skyline"},
        ]
        result = apply_motion_direction(scenes, "general", "job-existing")
        scene = result[0]
        self.assertEqual(scene["type"], "editorial_montage")
        self.assertEqual(scene["visualTreatment"], "immersive_photo")
        self.assertEqual(scene["mediaMode"], "video")
        self.assertNotIn("characterAction", scene)
        self.assertNotIn("characterStyle", scene)
        self.assertNotIn("characterCount", scene)
        self.assertEqual(scene["visualQuery"], "gold bullion bars in a secure vault")

    def test_explicit_character_story_is_preserved_only_when_opted_in(self):
        scenes = [{
            "type": "cartoon_story",
            "headline": "A character story",
            "visualQuery": "person at a desk",
            "characterStoryRequested": True,
        }]
        result = apply_motion_direction(scenes, "story", "job-explicit")
        self.assertEqual(result[0]["type"], "cartoon_story")

    def test_character_opt_in_does_not_apply_to_non_story_topics(self):
        scenes = [{
            "type": "cartoon_story",
            "headline": "A character story",
            "visualQuery": "person at a desk",
            "characterStoryRequested": True,
        }]
        result = apply_motion_direction(scenes, "explainer", "job-not-explicit")
        self.assertEqual(result[0]["type"], "editorial_montage")
        self.assertEqual(result[0]["mediaMode"], "video")

    def test_newsroom_subjects_keep_their_live_action_grammar(self):
        scenes = _scenes(6)
        result = apply_motion_direction(scenes, "market_update", "job-market")
        self.assertTrue(all(scene["type"] not in ANIMATED_SCENE_TYPES for scene in result))

    def test_empty_scene_list_is_safe(self):
        self.assertEqual(apply_motion_direction([], "general", "job-empty"), [])


if __name__ == "__main__":
    unittest.main()
