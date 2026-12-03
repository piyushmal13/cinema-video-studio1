import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.speech_alignment import align_with_faster_whisper, align_with_whisperx


class SpeechAlignmentTests(unittest.TestCase):
    def test_faster_whisper_is_opt_in(self):
        with patch.dict(os.environ, {"FASTER_WHISPER_ENABLED": ""}, clear=False):
            self.assertIsNone(align_with_faster_whisper("missing.mp3", "hello world"))

    def test_faster_whisper_returns_word_timings(self):
        word = lambda text, start, end: types.SimpleNamespace(word=text, start=start, end=end)
        segment = types.SimpleNamespace(
            words=[word("Hello", 0.1, 0.4), word("world", 0.42, 0.8)]
        )
        model = Mock()
        model.transcribe.return_value = ([segment], {})
        fake_module = types.SimpleNamespace(WhisperModel=Mock(return_value=model))
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "voice.mp3"
            audio.write_bytes(b"x" * 1000)
            with (
                patch.dict(os.environ, {"FASTER_WHISPER_ENABLED": "1"}, clear=False),
                patch.dict(sys.modules, {"faster_whisper": fake_module}),
            ):
                words = align_with_faster_whisper(audio, "Hello world")

        self.assertEqual(words[0]["word"], "Hello")
        self.assertEqual(words[1]["end"], 0.8)

    def test_whisperx_success_returns_words_without_compute_type_error(self):
        fake_torch = types.SimpleNamespace(
            cuda=types.SimpleNamespace(is_available=lambda: False)
        )
        fake_whisperx = types.SimpleNamespace(
            load_audio=Mock(return_value=[0.0] * 16_000),
            load_align_model=Mock(return_value=(Mock(), {})),
            align=Mock(return_value={
                "segments": [{
                    "words": [
                        {"word": "Hello", "start": 0.1, "end": 0.4},
                        {"word": "world", "start": 0.42, "end": 0.8},
                    ]
                }]
            }),
        )
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "voice.mp3"
            audio.write_bytes(b"x" * 1000)
            with (
                patch.dict(os.environ, {"WHISPERX_ENABLED": "1"}, clear=False),
                patch.dict(
                    sys.modules,
                    {"torch": fake_torch, "whisperx": fake_whisperx},
                ),
            ):
                words = align_with_whisperx(audio, "Hello world")

        self.assertEqual([word["word"] for word in words], ["Hello", "world"])
        self.assertEqual(words[1]["start"], 0.42)


if __name__ == "__main__":
    unittest.main()
