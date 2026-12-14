"""Regression checks for clean stems and a complete mastered ending."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from scripts import generate_assets, setup_real_audio
from scripts.licensed_score import rank_candidates


ROOT = Path(__file__).resolve().parents[1]


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(path),
    ]))["format"]


class CleanAudioTests(unittest.TestCase):
    def test_ui_transients_finish_within_a_third_of_a_second(self):
        for filename in setup_real_audio.SFX_VARIANTS["whoosh"]:
            self.assertLess(float(probe(ROOT / "assets/audio" / filename)["duration"]), 0.34)

    def test_bed_contains_notes_and_a_quiet_high_band(self):
        decoded = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", str(ROOT / "assets/audio/cinema_bed.mp3"),
            "-t", "4", "-ac", "1", "-ar", "22050", "-f", "f32le", "-",
        ])
        signal = np.frombuffer(decoded, dtype="<f4")
        spectrum = np.abs(np.fft.rfft(signal)) ** 2
        frequencies = np.fft.rfftfreq(len(signal), 1 / 22050)
        # A continuous hiss should never compete with the tonal underscore.
        self.assertLess(spectrum[frequencies > 7000].sum() / spectrum.sum(), 0.001)
        self.assertGreater(np.std(signal), 0.005)

    def test_short_voiceover_does_not_truncate_the_final_hold(self):
        with tempfile.TemporaryDirectory() as directory:
            voice = Path(directory) / "voice.wav"
            master = Path(directory) / "master.mp3"
            subprocess.run([
                "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                "sine=frequency=330:duration=1", str(voice),
            ], check=True)
            with patch.dict(os.environ, {"CINEMA_AUDIO_ASSET_DIR": str(ROOT / "assets/audio")}):
                generate_assets.mix_final_audio(
                    str(voice), str(ROOT / "assets/audio/cinema_bed.mp3"),
                    str(master), [], 4,
                )
            self.assertAlmostEqual(float(probe(master)["duration"]), 4, delta=0.1)
            tail = subprocess.check_output([
                "ffmpeg", "-v", "error", "-ss", "2", "-i", str(master),
                "-t", "0.5", "-ac", "1", "-f", "f32le", "-",
            ])
            self.assertGreater(np.std(np.frombuffer(tail, dtype="<f4")), 0.001)
            measured = subprocess.run([
                "ffmpeg", "-hide_banner", "-i", str(master), "-af", "ebur128=peak=true",
                "-f", "null", "-",
            ], capture_output=True, text=True, check=True)
            self.assertIn("True peak:", measured.stderr)

    def test_noise_recordings_are_rejected_as_music(self):
        for title in ("White noise ambience", "Piano and vinyl crackle", "Tape hiss loop", "Field recording ocean"):
            candidates = [{"title": title, "license": "cc0", "duration": 180000, "url": "https://example.com/audio.mp3"}]
            self.assertEqual(rank_candidates(candidates, "cinema"), [])


if __name__ == "__main__":
    unittest.main()
