import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.blender_renderer import render_blender_clip


class BlenderRendererTests(unittest.TestCase):
    def test_unconfigured_blender_does_not_start_a_process(self):
        with patch.dict(os.environ, {"CINEMA_BLENDER_PROJECT": ""}), patch("subprocess.run") as run:
            self.assertFalse(render_blender_clip("public/media/test.mp4", 2))
            run.assert_not_called()

    def test_blender_failure_preserves_existing_asset(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "approved.blend"
            project.write_bytes(b"BLENDER")
            output = Path(directory) / "clip.mp4"
            output.write_bytes(b"existing")
            with (
                patch.dict(os.environ, {"CINEMA_BLENDER_PROJECT": str(project)}),
                patch("shutil.which", side_effect=lambda tool: "/usr/bin/" + tool),
                patch("subprocess.run", side_effect=subprocess.TimeoutExpired("blender", 1)),
            ):
                self.assertFalse(render_blender_clip(output, 2))
            self.assertEqual(output.read_bytes(), b"existing")
            self.assertEqual(list(Path(directory).glob(".blender-*")), [])

    def test_verified_render_uses_fixed_worker_and_atomic_output(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "approved.blend"
            project.write_bytes(b"BLENDER")
            output = Path(directory) / "clip.mp4"
            calls = []

            def run(command, **kwargs):
                calls.append(command)
                if command[0].endswith("blender"):
                    config = json.loads(Path(command[-1]).read_text())
                    self.assertEqual(config["frames"], 60)
                    self.assertEqual(config["scene"], "Demo")
                    Path(config["output"]).write_bytes(b"video")
                    return subprocess.CompletedProcess(command, 0)
                return subprocess.CompletedProcess(command, 0, json.dumps({
                    "streams": [{"width": 1920, "height": 1080, "duration": "2.0"}]
                }))

            with (
                patch.dict(os.environ, {"CINEMA_BLENDER_PROJECT": str(project), "CINEMA_BLENDER_SCENE": "Demo"}),
                patch("shutil.which", side_effect=lambda tool: "/usr/bin/" + tool),
                patch("subprocess.run", side_effect=run),
            ):
                self.assertTrue(render_blender_clip(output, 2, "landscape"))
            self.assertIn("--disable-autoexec", calls[0])
            self.assertEqual(output.read_bytes(), b"video")

    def test_invalid_duration_does_not_launch_blender(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "approved.blend"
            project.write_bytes(b"BLENDER")
            with (
                patch.dict(os.environ, {"CINEMA_BLENDER_PROJECT": str(project)}),
                patch("shutil.which", side_effect=lambda tool: "/usr/bin/" + tool),
                patch("subprocess.run") as run,
            ):
                for duration in (0, -1, 61, float("nan"), float("inf")):
                    self.assertFalse(render_blender_clip(Path(directory) / "out.mp4", duration))
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
