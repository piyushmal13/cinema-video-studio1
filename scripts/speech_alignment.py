from __future__ import annotations

import difflib
import os
import re
from pathlib import Path
from typing import Any


def _norm_token(value: Any) -> str:
    return re.sub(r"[^\w]+", "", str(value or "").casefold(), flags=re.UNICODE)


def reconcile_partial_alignment(
    fallback_words: list[dict[str, Any]],
    aligned_words: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """Anchor partial ASR matches onto the complete TTS timing track.

    ASR can miss words (numbers, names, Hinglish words), but it is more accurate
    than estimated timing on the words it does hear. Match those words to the
    script, then interpolate the gaps inside the surrounding anchors. Every
    script word keeps a timing, so captions never disappear.
    """
    base = [
        word for word in fallback_words
        if isinstance(word, dict) and str(word.get("word", "")).strip()
        and isinstance(word.get("start"), (int, float))
        and isinstance(word.get("end"), (int, float))
    ]
    if not base or not aligned_words:
        return fallback_words, 0
    base_tokens = [_norm_token(word["word"]) for word in base]
    asr_tokens = [_norm_token(word.get("word")) for word in aligned_words]
    matcher = difflib.SequenceMatcher(None, base_tokens, asr_tokens, autojunk=False)
    anchors: dict[int, tuple[float, float]] = {}
    last_end = -1.0
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            source = block.a + offset
            target = block.b + offset
            asr = aligned_words[target]
            start = float(asr.get("start", -1))
            end = float(asr.get("end", -1))
            if start < 0 or end <= start or start < last_end - 0.05:
                continue
            anchors[source] = (start, end)
            last_end = end
    if len(anchors) < 2:
        return fallback_words, len(anchors)

    reconciled = [dict(word) for word in base]
    base_start = float(base[0]["start"])
    base_end = max(float(word["end"]) for word in base)
    first_anchor = min(anchors)
    last_anchor = max(anchors)
    anchor_indexes = sorted(anchors)

    def fallback_span(start_index: int, end_index: int) -> tuple[float, float]:
        begin = float(base[start_index]["start"])
        finish = float(base[end_index]["end"])
        return begin, max(begin + 0.01, finish)

    # Prefix before the first confident ASR word.
    first_start, _ = anchors[first_anchor]
    for index in range(0, first_anchor):
        source_start, source_end = fallback_span(index, index)
        span = max(0.001, base_end - base_start)
        factor = max(0.05, (first_start - base_start) / span) if first_start > base_start else 0.0
        start = base_start + (source_start - base_start) * factor
        end = base_start + (source_end - base_start) * factor
        reconciled[index]["start"] = round(max(0.0, start), 3)
        reconciled[index]["end"] = round(max(start + 0.02, end), 3)

    # Interior gaps: scale TTS relative timing into the anchor gap.
    for left, right in zip(anchor_indexes, anchor_indexes[1:]):
        reconciled[left]["start"], reconciled[left]["end"] = (
            round(anchors[left][0], 3), round(anchors[left][1], 3)
        )
        if right - left <= 1:
            continue
        gap_start = anchors[left][1]
        gap_end = anchors[right][0]
        rel_start = float(base[left]["end"])
        rel_end = float(base[right]["start"])
        if gap_end <= gap_start + 0.02 or rel_end <= rel_start:
            continue
        for index in range(left + 1, right):
            local_start = float(base[index]["start"])
            local_end = float(base[index]["end"])
            start = gap_start + (local_start - rel_start) / (rel_end - rel_start) * (gap_end - gap_start)
            end = gap_start + (local_end - rel_start) / (rel_end - rel_start) * (gap_end - gap_start)
            reconciled[index]["start"] = round(start, 3)
            reconciled[index]["end"] = round(max(start + 0.02, end), 3)

    last_start, last_end_asr = anchors[last_anchor]
    reconciled[last_anchor]["start"] = round(last_start, 3)
    reconciled[last_anchor]["end"] = round(last_end_asr, 3)
    tail_end = max(last_end_asr + 0.6, base_end)
    rel_tail_start = float(base[last_anchor]["end"])
    rel_span = max(0.01, base_end - rel_tail_start)
    for index in range(last_anchor + 1, len(base)):
        local_start = float(base[index]["start"])
        local_end = float(base[index]["end"])
        start = last_end_asr + (local_start - rel_tail_start) / rel_span * max(0.01, tail_end - last_end_asr)
        end = last_end_asr + (local_end - rel_tail_start) / rel_span * max(0.01, tail_end - last_end_asr)
        reconciled[index]["start"] = round(start, 3)
        reconciled[index]["end"] = round(max(start + 0.02, end), 3)

    # Enforce monotonic timing so a later fix can never overlap an earlier word.
    previous_end = 0.0
    for index, word in enumerate(reconciled):
        start = max(float(word["start"]), previous_end)
        end = max(float(word["end"]), start + 0.02)
        if index + 1 < len(reconciled):
            next_start = float(reconciled[index + 1].get("start", end))
            if end > next_start and next_start > start:
                end = next_start
        word["start"] = round(start, 3)
        word["end"] = round(max(end, start + 0.02), 3)
        previous_end = float(word["end"])
    return reconciled, len(anchors)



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
    expected = len(re.findall(r"[\w]+(?:['’-][\w]+)*", str(narration or "")))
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
    if fallback_words and valid:
        reconciled, matched = reconcile_partial_alignment(fallback_words, valid)
        if matched >= max(2, int(expected * 0.2)):
            return reconciled, {
                "selected": "asr_hybrid",
                "expected_words": expected,
                "aligned_words": len(reconciled),
                "coverage": 1.0,
                "asr_coverage": round(coverage, 3),
                "matched_words": matched,
                "reason": "partial ASR anchors were reconciled with the full TTS timing track",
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
    enabled = os.environ.get("FASTER_WHISPER_ENABLED", "").casefold() in {"1", "true", "yes"}
    # On the free GitHub runner the package is installed by requirements.txt.
    # Turn CPU alignment on by default there unless the operator disables it;
    # local runs stay opt-in so tests and quick previews never download a model.
    if (
        not enabled
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("CINEMA_ASR_AUTO", "1").casefold() not in {"0", "false", "no"}
    ):
        enabled = True
    if not enabled:
        return None
    try:
        # Keep the downloaded model inside the cached media directory so the
        # next Actions run restores it instead of downloading it again.
        os.environ.setdefault(
            "HF_HOME",
            str((Path.cwd() / ".cache" / "cinema-media" / "huggingface").resolve()),
        )
        from faster_whisper import WhisperModel
    except ImportError as error:
        print(f"faster-whisper alignment skipped; optional package missing: {error}")
        return None

    path = Path(audio_path)
    if not path.is_file() or not narration.strip():
        return None
    model_name = os.environ.get("FASTER_WHISPER_MODEL", "tiny.en" if language == "en" else "tiny")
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
