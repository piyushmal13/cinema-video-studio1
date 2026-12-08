from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any



def select_word_alignment(
    fallback_words: list[dict[str, Any]],
    aligned_words: list[dict[str, Any]] | None,
    narration: str,
    minimum_coverage: float = 0.65,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Use ASR alignment only when it covers enough of the spoken script.

    Short/partial ASR output must never replace a complete TTS timing track,
    otherwise captions silently disappear for most of the narration.
    """
    expected = len(re.findall(r"[\\w]+(?:['’-][\\w]+)*", str(narration or "")))
    if not aligned_words:
        return fallback_words, {
            "selected": "tts_fallback",
            "expected_words": expected,
            "aligned_words": 0,
            "coverage": 0.0,
            "reason": "no usable ASR alignment",
        }
    valid = [
        word for word in aligned_words
        if isinstance(word, dict)
        and str(word.get("word", "")).strip()
        and isinstance(word.get("start"), (int, float))
        and isinstance(word.get("end"), (int, float))
        and float(word["start"]) >= 0
        and float(word["end"]) > float(word["start"])
    ]
    coverage = len(valid) / max(1, expected)
    if expected and coverage >= max(0.0, min(1.0, minimum_coverage)):
        return valid, {
            "selected": "asr_aligned",
            "expected_words": expected,
            "aligned_words": len(valid),
            "coverage": round(coverage, 3),
            "reason": "alignment coverage threshold met",
        }
    return fallback_words, {
        "selected": "tts_fallback",
        "expected_words": expected,
        "aligned_words": len(valid),
        "coverage": round(coverage, 3),
        "reason": "partial ASR alignment rejected to preserve complete captions",
    }


def _words_from_segments(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    for segment in segments:
        for word in segment.get("words", []):
            token = str(word.get("word", "")).strip()
            start, end = word.get("start"), word.get("end")
            if token and isinstance(start, (int, float)) and isinstance(end, (int, float)):
                words.append({
                    "word": token,
                    "start": round(float(start), 3),
                    "end": round(float(end), 3),
                })
    return words


def align_with_whisperx(
    audio_path: str | Path,
    narration: str,
    language: str = "en",
) -> list[dict[str, Any]] | None:
    """Return forced-aligned word timings when optional WhisperX is installed and enabled."""
    if os.environ.get("WHISPERX_ENABLED", "").casefold() not in {"1", "true", "yes"}:
        return None
    try:
        import torch
        import whisperx
    except ImportError as error:
        print(f"WhisperX alignment skipped; optional dependencies are not installed: {error}")
        return None

    path = Path(audio_path)
    if not path.is_file() or not narration.strip():
        return None

    device = "cuda" if torch.cuda.is_available() else "cpu"
    try:
        audio = whisperx.load_audio(str(path))
        model_a, metadata = whisperx.load_align_model(
            language_code=language, device=device
        )
        duration = float(len(audio)) / 16_000
        result = whisperx.align(
            [{"start": 0.0, "end": duration, "text": narration.strip()}],
            model_a,
            metadata,
            audio,
            device,
            return_char_alignments=False,
        )
        del model_a
        words = _words_from_segments(result.get("segments", []))
        if words:
            print(f"WhisperX aligned {len(words)} words on {device}.")
            return words
    except Exception as error:
        print(f"WhisperX alignment failed; retaining TTS timing fallback: {error}")
    return None


def align_with_faster_whisper(
    audio_path: str | Path,
    narration: str,
    language: str = "en",
) -> list[dict[str, Any]] | None:
    """Word-level ASR alignment through SYSTRAN/faster-whisper.

    This is the lighter alternative to WhisperX: it needs no separate alignment
    model download and runs on CPU with int8 quantization. It is opt-in because
    the first transcription still costs time and a model download.
    """
    if os.environ.get("FASTER_WHISPER_ENABLED", "").casefold() not in {"1", "true", "yes"}:
        return None
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        print(f"faster-whisper alignment skipped; optional package missing: {error}")
        return None

    path = Path(audio_path)
    if not path.is_file() or not narration.strip():
        return None
    model_name = os.environ.get("FASTER_WHISPER_MODEL", "base.en" if language == "en" else "base")
    device = os.environ.get("FASTER_WHISPER_DEVICE", "cpu")
    compute_type = os.environ.get("FASTER_WHISPER_COMPUTE_TYPE", "int8")
    try:
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
        segments, _ = model.transcribe(
            str(path),
            language=language,
            word_timestamps=True,
            vad_filter=True,
            initial_prompt=narration[:400],
        )
        serializable = []
        for segment in segments:
            serializable.append({
                "words": [
                    {
                        "word": getattr(word, "word", ""),
                        "start": getattr(word, "start", None),
                        "end": getattr(word, "end", None),
                    }
                    for word in (getattr(segment, "words", None) or [])
                ]
            })
        words = _words_from_segments(serializable)
        del model
        if words:
            print(
                f"faster-whisper aligned {len(words)} words "
                f"({model_name}, {device}, {compute_type})."
            )
            return words
    except Exception as error:
        print(f"faster-whisper alignment failed; retaining TTS timing fallback: {error}")
    return None
