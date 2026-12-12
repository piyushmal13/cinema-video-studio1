import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.qc_team import audio_engineer


class AudioEngineerTests(unittest.TestCase):
    def test_audio_engineer_rejects_unsafe_delivery_loudness_and_true_peak(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "film.mp4"
            video.write_bytes(b"video")
            with (
                patch("scripts.qc_team._ffmpeg", return_value="/usr/bin/ffmpeg"),
                patch(
                    "scripts.qc_team.subprocess.run",
                    return_value=Mock(stderr="Audio: AAC"),
                ),
                patch(
                    "scripts.qc_team.inspect_audio_levels",
                    return_value={
                        "available": True,
                        "mean_volume_db": -20.0,
                        "max_volume_db": -0.2,
                        "integrated_lufs": -21.0,
                        "true_peak_dbtp": -0.2,
                    },
                ),
            ):
                report = audio_engineer(video)

        self.assertEqual(report["status"], "failed")
        self.assertIn("integrated loudness", report["detail"])
        self.assertIn("true peak", report["detail"])

    def test_audio_engineer_accepts_platform_ready_loudness_headroom(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "film.mp4"
            video.write_bytes(b"video")
            with (
                patch("scripts.qc_team._ffmpeg", return_value="/usr/bin/ffmpeg"),
                patch(
                    "scripts.qc_team.subprocess.run",
                    return_value=Mock(stderr="Audio: AAC"),
                ),
                patch(
                    "scripts.qc_team.inspect_audio_levels",
                    return_value={
                        "available": True,
                        "mean_volume_db": -15.0,
                        "max_volume_db": -2.0,
                        "integrated_lufs": -14.2,
                        "true_peak_dbtp": -1.4,
                    },
                ),
            ):
                report = audio_engineer(video)

        self.assertEqual(report["status"], "passed", report["detail"])
        self.assertIn("-14.2 LUFS", report["detail"])


if __name__ == "__main__":
    unittest.main()
