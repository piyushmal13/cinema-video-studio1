import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import open_stack


class OpenStackTests(unittest.TestCase):
    def test_interpolation_is_disabled_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "final.mp4"
            source.write_bytes(b"x" * 20_000)
            with patch.dict(os.environ, {"CINEMA_POST_INTERPOLATE": ""}, clear=False):
                report = open_stack.interpolate_video(source, 60, work_dir=directory)

        self.assertFalse(report["applied"])

    def test_high_fps_render_is_left_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "final.mp4"
            source.write_bytes(b"x" * 20_000)
            with (
                patch.dict(os.environ, {"CINEMA_POST_INTERPOLATE": "1"}, clear=False),
                patch.object(open_stack, "video_fps", return_value=60.0),
                patch.object(open_stack.subprocess, "run") as run,
            ):
                report = open_stack.interpolate_video(source, 60, work_dir=directory)

        self.assertFalse(report["applied"])
        run.assert_not_called()

    def test_rife_template_is_used_and_audio_is_remuxed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "final.mp4"
            source.write_bytes(b"x" * 20_000)
            silent = root / "interpolated_silent.mp4"
            final = root / "interpolated.mp4"

            def fake_remux(_silent, _original, destination):
                Path(destination).write_bytes(b"y" * 20_000)
                return True

            def fake_template(_template, _replacements, **_kwargs):
                silent.write_bytes(b"y" * 20_000)
                return True

            with (
                patch.dict(
                    os.environ,
                    {"CINEMA_POST_INTERPOLATE": "1", "CINEMA_RIFE_CMD": "rife {input} {output} {fps}"},
                    clear=False,
                ),
                patch.object(open_stack, "video_fps", side_effect=[30.0, 60.0]),
                patch.object(open_stack, "_run_template", side_effect=fake_template),
                patch.object(open_stack, "_remux_audio", side_effect=fake_remux),
            ):
                report = open_stack.interpolate_video(source, 60, work_dir=directory)

                self.assertTrue(report["applied"])
                self.assertEqual(report["method"], "rife")
                self.assertEqual(report["previous_fps"], 30.0)
                self.assertEqual(source.stat().st_size, 20_000)

    def test_upscaling_is_disabled_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "still.jpg"
            image.write_bytes(b"x" * 2_000)
            with patch.dict(os.environ, {"CINEMA_UPSCALE_STILLS": ""}, clear=False):
                report = open_stack.upscale_still(image, 2)

        self.assertFalse(report["applied"])

    def test_audiocraft_requires_a_command_template(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "score.mp3"
            with patch.dict(
                os.environ,
                {"CINEMA_AUDIOCRAFT": "1", "CINEMA_AUDIOCRAFT_CMD": ""},
                clear=False,
            ):
                self.assertFalse(open_stack.try_audiocraft_score("rainy city", output, 20))

            def fake_template(_template, replacements, **_kwargs):
                Path(replacements["output"]).write_bytes(b"audio" * 4_000)
                return True

            with (
                patch.dict(
                    os.environ,
                    {
                        "CINEMA_AUDIOCRAFT": "1",
                        "CINEMA_AUDIOCRAFT_CMD": "musicgen {prompt} {output} {duration}",
                    },
                    clear=False,
                ),
                patch.object(open_stack, "_run_template", side_effect=fake_template),
            ):
                self.assertTrue(open_stack.try_audiocraft_score("rainy city", output, 20))


if __name__ == "__main__":
    unittest.main()
