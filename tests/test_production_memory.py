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


if __name__ == "__main__":
    unittest.main()
