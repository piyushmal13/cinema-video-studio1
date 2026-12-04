import unittest

from scripts.visual_director import (
    CAMERA_MOTIONS,
    VISUAL_TREATMENTS,
    assign_visual_language,
)


class VisualDirectorTests(unittest.TestCase):
    def test_scene_types_receive_semantically_appropriate_compositions(self):
        scenes = [
            {"type": "split_compare", "headline": "Two paths", "visualQuery": "two different workflows"},
            {"type": "step_list", "headline": "The sequence", "visualQuery": "hands assembling machine"},
            {"type": "process_diagram", "headline": "How it works", "visualQuery": "industrial process line"},
            {
                "type": "data_viz",
                "headline": "Measured change",
                "visualQuery": "research data display",
                "barValues": [{"label": "Before", "value": 4}, {"label": "After", "value": 9}],
            },
            {"type": "cinema_outro", "headline": "The conclusion", "visualQuery": "city lights at dusk"},
        ]
        result = assign_visual_language(scenes, "explainer", "job-1", "vertical")
        self.assertEqual(result[0]["visualTreatment"], "comparative_split")
        self.assertIn(result[1]["visualTreatment"], {"vertical_timeline", "kinetic_typography", "editorial_cover", "documentary_lower_third", "photo_essay"})
        self.assertIn(result[2]["visualTreatment"], {"process_blueprint", "kinetic_typography", "editorial_split", "documentary_lower_third", "editorial_cover"})
        self.assertIn(result[3]["visualTreatment"], {"data_stage", "market_chart"})
        self.assertEqual(result[4]["visualTreatment"], "cinema_end_frame")

    def test_repeated_hero_scenes_do_not_receive_one_repeated_template(self):
        scenes = [
            {"type": "cinema_hero", "headline": f"Beat {index}", "visualQuery": f"subject detail {index}"}
            for index in range(10)
        ]
        result = assign_visual_language(scenes, "general", "unique-production-7")
        treatments = [item["visualTreatment"] for item in result]
        self.assertGreaterEqual(len(set(treatments)), 5)
        self.assertTrue(all(item in VISUAL_TREATMENTS for item in treatments))
        self.assertTrue(all(a != b for a, b in zip(treatments, treatments[1:])))

    def test_camera_grammar_and_transitions_change_across_adjacent_scenes(self):
        scenes = [
            {"type": "editorial_montage", "headline": f"Beat {index}", "visualQuery": f"visual idea {index}", "cameraMotion": "zoom_in"}
            for index in range(8)
        ]
        result = assign_visual_language(scenes, "technology", "motion-job")
        motions = [item["cameraMotion"] for item in result]
        transitions = [item["transitionStyle"] for item in result]
        self.assertTrue(all(item in CAMERA_MOTIONS for item in motions))
        self.assertTrue(all(a != b for a, b in zip(motions, motions[1:])))
        self.assertTrue(all(a != b for a, b in zip(transitions, transitions[1:])))

    def test_data_scene_without_sourced_numbers_does_not_stage_an_empty_chart(self):
        scenes = [
            {
                "type": "data_viz",
                "headline": "No verified numbers",
                "visualQuery": "analyst desk without chart data",
            }
        ]

        result = assign_visual_language(scenes, "explainer", "no-data-job", "vertical")

        self.assertNotIn(result[0]["visualTreatment"], {"data_stage", "market_chart"})

    def test_previous_treatment_sequence_is_rotated(self):
        first_scenes = [
            {"type": "cinema_hero", "headline": f"Beat {index}", "visualQuery": f"subject {index}"}
            for index in range(6)
        ]
        first = assign_visual_language(first_scenes, "general", "rotation-job")
        previous = [item["visualTreatment"] for item in first]

        second_scenes = [
            {"type": "cinema_hero", "headline": f"Beat {index}", "visualQuery": f"subject {index}"}
            for index in range(6)
        ]
        second = assign_visual_language(
            second_scenes,
            "general",
            "rotation-job",
            avoid_treatments=previous,
        )

        self.assertNotEqual(
            [item["visualTreatment"] for item in second],
            previous,
        )

    def test_mixed_film_gets_layout_and_caption_variety(self):
        scene_types = [
            "cinema_hero",
            "documentary",
            "step_list",
            "split_compare",
            "data_viz",
            "editorial_montage",
            "cinema_hero",
            "process_diagram",
            "cinema_outro",
            "editorial_montage",
        ]
        scenes = [
            {
                "type": scene_type,
                "headline": f"Headline {index}",
                "visualQuery": f"query subject {index}",
            }
            for index, scene_type in enumerate(scene_types)
        ]
        result = assign_visual_language(scenes, "explainer", "variety-job", "vertical")
        treatments = [item["visualTreatment"] for item in result]
        caption_styles = [item["captionStyle"] for item in result]
        self.assertGreaterEqual(len(set(treatments)), 6)
        self.assertGreaterEqual(len(set(caption_styles)), 3)
        self.assertTrue(all(item in VISUAL_TREATMENTS for item in treatments))
        self.assertTrue(all(a != b for a, b in zip(treatments, treatments[1:])))

    def test_opening_scene_cannot_be_type_only(self):
        scenes = [
            {
                "type": "cinema_hero",
                "headline": "The hook",
                "visualQuery": "supermarket shelf price labels",
                "visualTreatment": "kinetic_typography",
            },
            {
                "type": "editorial_montage",
                "headline": "The evidence",
                "visualQuery": "grocery receipt closeup",
            },
        ]

        result = assign_visual_language(scenes, "explainer", "opening-media-job")

        self.assertNotIn(
            result[0]["visualTreatment"],
            {"kinetic_typography", "cinema_end_frame", "minimal_kinetic"},
        )

    def test_short_form_effect_treatments_are_in_the_grammar(self):
        scenes = [
            {
                "type": "data_viz",
                "headline": f"Signal {index}",
                "visualQuery": f"finance data {index}",
                "statValue": f"{index + 1}.2%",
            }
            for index in range(8)
        ]

        result = assign_visual_language(scenes, "technology", "short-form-effects-job")
        assigned = {scene["visualTreatment"] for scene in result}

        self.assertIn("glass_widgets", assigned)
        self.assertTrue(assigned.issubset(VISUAL_TREATMENTS))

    def test_hard_cuts_are_part_of_the_transition_grammar(self):
        scenes = [
            {"type": "editorial_montage", "headline": f"Beat {index}", "visualQuery": f"visual idea {index}"}
            for index in range(10)
        ]

        result = assign_visual_language(scenes, "documentary", "cut-language-job")

        self.assertIn("cut", [scene["transitionStyle"] for scene in result])

    def test_orientation_is_carried_to_every_scene(self):
        scenes = [{"type": "cinema_hero", "headline": "Wide image", "visualQuery": "city panorama"}]
        result = assign_visual_language(scenes, "travel", "wide-job", "landscape")
        self.assertEqual(result[0]["composition"], "widescreen")
        self.assertIn(result[0]["captionStyle"], {"ticker", "minimal", "documentary", "karaoke"})


if __name__ == "__main__":
    unittest.main()
