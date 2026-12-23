import tempfile
import unittest
from pathlib import Path

from scripts.production_memory import ProductionRotationMemory


class ProductionRotationMemoryTests(unittest.TestCase):
    def _scenes(self):
        return [
            {"type": "cinema_hero", "visualTreatment": "hero_full_bleed"},
            {"type": "step_list", "visualTreatment": "feature_stack"},
            {"type": "cinema_outro", "visualTreatment": "cinema_end_frame"},
        ]

    def test_records_identity_and_treatment_sequence(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            memory.record(
                "job-1",
                editing_style="kinetic_editorial",
                story_shape="case_file",
                motion_signature="night_signal",
                scenes=self._scenes(),
            )

            reopened = ProductionRotationMemory(temp_dir)
            self.assertEqual(reopened.recent_values("story_shape"), ["case_file"])
            self.assertEqual(
                reopened.recent_values("motion_signature"), ["night_signal"]
            )
            self.assertEqual(
                reopened.previous_treatments("job-2"),
                [["hero_full_bleed", "feature_stack", "cinema_end_frame"]],
            )
            self.assertEqual(
                reopened.previous_scene_types("job-2"),
                ["cinema_hero", "step_list", "cinema_outro"],
            )

    def test_current_job_is_not_used_as_its_own_rotation_memory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            memory.record(
                "job-current",
                editing_style="premium_minimal",
                story_shape="myth_bust",
                motion_signature="quiet_luxury",
                scenes=self._scenes(),
            )

            self.assertEqual(memory.recent_values("story_shape", job_id="job-current"), [])
            self.assertEqual(memory.previous_treatments("job-current"), [])

    def test_recent_values_are_unique_and_ordered_newest_first(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            for job, shape in (
                ("job-1", "case_file"),
                ("job-2", "countdown"),
                ("job-3", "case_file"),
                ("job-4", "field_notes"),
            ):
                memory.record(
                    job,
                    editing_style="cinematic_documentary",
                    story_shape=shape,
                    motion_signature="editorial_grid",
                    scenes=self._scenes(),
                )

            self.assertEqual(
                memory.recent_values("story_shape", limit=3),
                ["field_notes", "case_file", "countdown"],
            )

    def test_forget_removes_one_production(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            memory.record(
                "job-1",
                editing_style="kinetic_editorial",
                story_shape="case_file",
                motion_signature="night_signal",
                scenes=self._scenes(),
            )

            self.assertEqual(memory.forget("job-1"), 1)
            self.assertEqual(
                ProductionRotationMemory(temp_dir).recent_values("story_shape"), []
            )

    def test_corrupt_memory_file_does_not_break_a_render(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "production_rotations.json"
            path.write_text("{not json", encoding="utf-8")

            memory = ProductionRotationMemory(temp_dir)

            self.assertEqual(memory.entries, [])

    def _art_direction(self, **overrides):
        direction = {
            "signature": "ad2_abcdef01234567",
            "family": "editorial_ivory",
            "familyLabel": "Editorial Ivory",
            "palette": {"key": "editorial_cream", "name": "Editorial Cream"},
            "typography": {"key": "playfair_inter"},
            "layout": {"system": "side_editorial"},
            "graphics": {"motif": "contour"},
            "motion": {"transition": "dissolve"},
            "captions": {"key": "editorial_serif", "style": "editorial"},
            "background": {"kind": "split"},
            "concept": {"mood": "considered, literary, warm"},
        }
        direction.update(overrides)
        return direction

    def test_records_art_direction_identity_for_rotation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            memory.record(
                "job-ad",
                editing_style="premium_minimal",
                story_shape="field_notes",
                motion_signature="quiet_luxury",
                scenes=self._scenes(),
                art_direction=self._art_direction(),
                topic_brief={
                    "primaryDomain": "history_culture",
                    "subject": "The history of the Roman aqueducts",
                },
            )

            reopened = ProductionRotationMemory(temp_dir)
            recent = reopened.recent_art_direction("job-next", limit=3)
            self.assertEqual(
                set(recent),
                {
                    "signatures", "families", "palettes", "typography", "layoutSystems",
                    "motifs", "transitions", "captions", "backgrounds",
                },
            )
            self.assertEqual(recent["signatures"], ["ad2_abcdef01234567"])
            self.assertEqual(recent["families"], ["editorial_ivory"])
            self.assertEqual(recent["palettes"], ["editorial_cream"])
            self.assertEqual(recent["typography"], ["playfair_inter"])
            self.assertEqual(recent["layoutSystems"], ["side_editorial"])
            self.assertEqual(recent["motifs"], ["contour"])
            self.assertEqual(recent["transitions"], ["dissolve"])
            self.assertEqual(recent["captions"], ["editorial_serif"])
            self.assertEqual(recent["backgrounds"], ["split"])
            entry = reopened.entries[0]
            self.assertEqual(entry["topic_domain"], "history_culture")
            self.assertIn("Roman aqueducts", entry["topic_subject"])
            self.assertEqual(entry["art_direction"]["paletteName"], "Editorial Cream")
            self.assertEqual(entry["art_direction"]["mood"], "considered, literary, warm")

    def test_current_job_art_direction_is_not_its_own_rotation_memory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            memory.record(
                "job-current-ad",
                editing_style="premium_minimal",
                story_shape="field_notes",
                motion_signature="quiet_luxury",
                scenes=self._scenes(),
                art_direction=self._art_direction(),
            )
            recent = memory.recent_art_direction("job-current-ad", limit=3)
            self.assertTrue(all(values == [] for values in recent.values()))
            self.assertEqual(memory.recent_art_direction("job-next")["families"], ["editorial_ivory"])

    def test_recent_art_direction_is_newest_first_and_respects_limit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            for index, family in enumerate(("editorial_ivory", "terminal_amber", "solar_optimist")):
                memory.record(
                    f"job-{index}",
                    editing_style="premium_minimal",
                    story_shape="field_notes",
                    motion_signature="quiet_luxury",
                    scenes=self._scenes(),
                    art_direction=self._art_direction(
                        family=family,
                        signature=f"ad2_sig{index}",
                    ),
                )
            recent = memory.recent_art_direction("job-next", limit=2)
            self.assertEqual(recent["families"], ["solar_optimist", "terminal_amber"])
            self.assertEqual(recent["signatures"], ["ad2_sig2", "ad2_sig1"])
            self.assertEqual(memory.recent_art_direction("job-next", limit=5)["families"][0], "solar_optimist")

    def test_recording_without_art_direction_keeps_legacy_behaviour(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory = ProductionRotationMemory(temp_dir)
            memory.record(
                "job-legacy",
                editing_style="kinetic_editorial",
                story_shape="case_file",
                motion_signature="night_signal",
                scenes=self._scenes(),
            )
            recent = memory.recent_art_direction("job-next")
            self.assertTrue(all(values == [] for values in recent.values()))
            self.assertNotIn("art_direction", memory.entries[0])


if __name__ == "__main__":
    unittest.main()
