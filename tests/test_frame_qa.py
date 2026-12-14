import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

try:
    import numpy  # noqa: F401
except ImportError:  # pragma: no cover
    numpy = None

from scripts import frame_qa
from scripts.qc_team import run_team


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, OSError):
        return ""


FFMPEG = _ffmpeg()
SKIP = "Frame QA needs FFmpeg and NumPy"


def _render(path: Path, source: str, with_audio: bool = False) -> bool:
    command = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
               "-f", "lavfi", "-i", source]
    if with_audio:
        command += [
            "-f", "lavfi", "-i",
            # Normalize the synthetic reference instead of relying on the
            # sine source's build-specific default amplitude.
            "sine=frequency=440:sample_rate=44100,loudnorm=I=-14:TP=-2:LRA=7",
        ]
    command += ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast"]
    if with_audio:
        command += ["-c:a", "aac", "-shortest"]
    command.append(str(path))
    result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    return result.returncode == 0 and path.is_file() and path.stat().st_size > 0


def _scenes(count: int = 3, seconds: float = 1.0) -> dict:
    return {
        "totalDurationSec": count * seconds,
        "scenes": [
            {
                "startSec": index * seconds,
                "endSec": (index + 1) * seconds,
                "headline": f"Scene {index + 1} headline",
                "craft": {
                    "role": "hook" if index == 0 else "proof",
                    "keyframes": [
                        {"atSec": index * seconds, "durationSec": 0.3, "property": "scale",
                         "from": 1.1, "to": 1.0, "easing": "easeOutCubic", "label": "entry"},
                    ],
                    "typography": {"mode": "word_by_word", "accentWord": 0,
                                   "wordHits": [index * seconds + 0.1] * 3},
                },
            }
            for index in range(count)
        ],
    }


@unittest.skipUnless(FFMPEG and numpy is not None, SKIP)
class FrameQaTests(unittest.TestCase):
    def test_moving_film_passes_and_measures_every_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "moving.mp4"
            self.assertTrue(_render(video, "testsrc2=size=240x426:rate=12:duration=3"))
            report = frame_qa.analyze(video, _scenes(), width=120)
            self.assertTrue(report["passed"], report["critical"])
            self.assertEqual(report["analysis"]["framesInspected"], 36)
            self.assertGreater(report["analysis"]["pixelsInspected"], 0)
            self.assertEqual(len(report["scenes"]), 3)
            self.assertTrue(all(scene["passed"] for scene in report["scenes"]))

    def test_static_card_fails_for_having_no_motion(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "static.mp4"
            self.assertTrue(_render(video, "color=c=0x203040:size=240x426:rate=12:duration=3"))
            report = frame_qa.analyze(video, _scenes(), width=120)
            self.assertFalse(report["passed"])
            joined = " ".join(report["critical"])
            self.assertIn("no visible motion", joined)
            self.assertTrue(all(not scene["passed"] for scene in report["scenes"]))

    def test_product_reading_hold_requires_in_scene_animation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "product-hold.mp4"
            storyboard = _scenes(1, 3.0)
            storyboard["scenes"][0]["productMotion"] = {
                "phase": "detail",
                "items": ["Edit the record", "Review the note"],
                "focus": 1,
            }

            self.assertTrue(_render(path, "testsrc2=size=240x426:rate=12:duration=0.6,tpad=stop_mode=clone:stop_duration=2.4"))
            animated = frame_qa.analyze(path, storyboard, width=120)
            self.assertTrue(animated["passed"], animated["critical"])
            self.assertGreater(animated["scenes"][0]["longestFrozenSec"], 1.0)

            self.assertTrue(_render(path, "color=c=0x203040:size=240x426:rate=12:duration=3"))
            static = frame_qa.analyze(path, storyboard, width=120)
            self.assertFalse(static["passed"])
            self.assertTrue(static["scenes"][0]["motionFailures"]["static"])

    def test_black_film_is_reported_with_a_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "black.mp4"
            self.assertTrue(_render(video, "color=c=black:size=240x426:rate=12:duration=2"))
            report = frame_qa.analyze(video, _scenes(2), width=120)
            self.assertFalse(report["passed"])
            self.assertTrue(report["blackFrames"])
            self.assertIn("black frame", " ".join(report["critical"]))

    def test_missing_video_reports_a_clear_error(self):
        report = frame_qa.analyze("does-not-exist.mp4", _scenes(), width=120)
        self.assertFalse(report["available"])
        self.assertFalse(report["passed"])
        self.assertTrue(report["errors"])


@unittest.skipUnless(FFMPEG and numpy is not None, SKIP)
class QcTeamTests(unittest.TestCase):
    def test_team_passes_a_clean_production_and_writes_named_verdicts(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "clean.mp4"
            self.assertTrue(_render(video, "testsrc2=size=240x426:rate=12:duration=3", with_audio=True))
            report = run_team(
                video,
                _scenes(),
                quality_report={"text_overlap": {"available": True, "passed": True, "collision_count": 0}},
                width=120,
            )
            self.assertTrue(report["passed"], report["checks"])
            self.assertEqual(report["specialists"], 6)
            keys = {check["key"] for check in report["checks"]}
            self.assertEqual(keys, {
                "pixel_inspector", "motion_continuity", "colour_supervisor",
                "typography_guardian", "audio_engineer", "contract_auditor",
            })
            self.assertTrue(all(check["status"] == "passed" for check in report["checks"]))

    def test_team_fails_when_audio_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "silent.mp4"
            self.assertTrue(_render(video, "testsrc2=size=240x426:rate=12:duration=3"))
            report = run_team(
                video, _scenes(),
                quality_report={"text_overlap": {"available": True, "passed": True}},
                width=120,
            )
            self.assertFalse(report["passed"])
            self.assertIn("audio_engineer", report["failed"])

    def test_team_fails_when_a_scene_has_no_craft(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "clean.mp4"
            self.assertTrue(_render(video, "testsrc2=size=240x426:rate=12:duration=3", with_audio=True))
            data = _scenes()
            data["scenes"][1]["craft"] = {}
            report = run_team(
                video, data,
                quality_report={"text_overlap": {"available": True, "passed": True}},
                width=120,
            )
            self.assertFalse(report["passed"])
            self.assertIn("contract_auditor", report["failed"])
            contract = next(check for check in report["checks"] if check["key"] == "contract_auditor")
            self.assertIn("no keyframes", contract["detail"])

    def test_team_fails_without_an_ocr_report(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "clean.mp4"
            self.assertTrue(_render(video, "testsrc2=size=240x426:rate=12:duration=3", with_audio=True))
            report = run_team(video, _scenes(), quality_report=None, width=120)
            self.assertFalse(report["passed"])
            self.assertIn("typography_guardian", report["failed"])


if __name__ == "__main__":
    unittest.main()
