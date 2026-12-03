import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.telegram_master import prepare_telegram_master


class TelegramMasterTests(unittest.TestCase):
    def test_small_video_is_delivered_as_is(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "final.mp4"
            source.write_bytes(b"x" * 5000)
            with patch("scripts.telegram_master.subprocess.run") as run:
                report = prepare_telegram_master(source, limit_bytes=10_000)

        self.assertFalse(report["applied"])
        self.assertEqual(report["path"], str(source))
        run.assert_not_called()

    def test_oversized_video_gets_a_smaller_copy(self):
        limit = 20_000
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "final.mp4"
            source.write_bytes(b"x" * 50_000)
            output = Path(directory) / "telegram.mp4"

            def fake_run(command, **_kwargs):
                Path(command[-1]).write_bytes(b"y" * 15_000)
                return Mock(returncode=0)

            with (
                patch(
                    "scripts.telegram_master.probe_video",
                    return_value={"duration": 20.0, "width": 1080, "height": 1920},
                ),
                patch("scripts.telegram_master._ffmpeg", return_value="/usr/bin/ffmpeg"),
                patch("scripts.telegram_master.subprocess.run", side_effect=fake_run),
            ):
                report = prepare_telegram_master(source, output, limit_bytes=limit)

        self.assertTrue(report["applied"])
        self.assertEqual(report["path"], str(output))
        self.assertEqual(report["output_bytes"], 15_000)
        self.assertTrue(report["attempts"])

    def test_failed_encoding_keeps_the_original_path(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "final.mp4"
            source.write_bytes(b"x" * 50_000)
            output = Path(directory) / "telegram.mp4"

            with (
                patch(
                    "scripts.telegram_master.probe_video",
                    return_value={"duration": 20.0, "width": 1080, "height": 1920},
                ),
                patch("scripts.telegram_master._ffmpeg", return_value="/usr/bin/ffmpeg"),
                patch(
                    "scripts.telegram_master.subprocess.run",
                    return_value=Mock(returncode=1),
                ),
            ):
                report = prepare_telegram_master(source, output, limit_bytes=20_000)

        self.assertFalse(report["applied"])
        self.assertEqual(report["path"], str(source))
        self.assertIn("reason", report)


if __name__ == "__main__":
    unittest.main()
