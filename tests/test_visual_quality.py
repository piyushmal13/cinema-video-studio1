import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.visual_quality import audit_audio_timing, audit_visual_plan, detect_cuts, inspect_audio_levels, measure_motion


class VisualQualityTests(unittest.TestCase):

    def test_audio_timing_flags_large_narration_duration_mismatch(self):
        report = audit_audio_timing([
            {"codec_type": "video", "duration": "30.0"},
            {"codec_type": "audio", "duration": "27.5", "sample_rate": "48000", "channels": 2},
        ], 30.0)
        self.assertTrue(report["available"])
        self.assertFalse(report["passed"])
        self.assertTrue(report["warnings"])


    def test_audio_level_inspection_reports_quiet_mix_and_silence(self):
        scan = Mock(returncode=0, stdout="", stderr=(
            "[Parsed_volumedetect] mean_volume: -49.0 dB\\n"
            "[Parsed_volumedetect] max_volume: -1.0 dB\\n"
            "[silencedetect] silence_start: 12.0\\n"
        ))
        with (
            patch("scripts.visual_quality.shutil.which", return_value="/usr/bin/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan),
        ):
            report = inspect_audio_levels("film.mp4")
        self.assertTrue(report["available"])
        self.assertEqual(report["long_silence_intervals"], 1)
        self.assertTrue(any("very low" in warning for warning in report["warnings"]))
        self.assertTrue(any("silence interval" in warning for warning in report["warnings"]))

    def test_audio_level_inspection_fails_silent_audio(self):
        scan = Mock(returncode=0, stdout="", stderr=(
            "[Parsed_volumedetect] mean_volume: -inf dB\\n"
            "[Parsed_volumedetect] max_volume: -inf dB\\n"
        ))
        with (
            patch("scripts.visual_quality.shutil.which", return_value="/usr/bin/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan),
        ):
            report = inspect_audio_levels("silent.mp4")
        self.assertFalse(report["passed"])
        self.assertEqual(report["mean_volume_db"], "-inf")

    def test_audio_inspection_measures_integrated_loudness_and_true_peak(self):
        scan = Mock(returncode=0, stdout="", stderr=(
            "[Parsed_volumedetect] mean_volume: -15.0 dB\n"
            "[Parsed_volumedetect] max_volume: -2.0 dB\n"
            "[Parsed_ebur128] Summary:\n"
            "Integrated loudness:\n    I: -14.2 LUFS\n"
            "True peak:\n    Peak: -1.4 dBFS\n"
        ))
        with (
            patch("scripts.visual_quality.shutil.which", return_value="/usr/bin/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan),
        ):
            report = inspect_audio_levels("film.mp4")
        self.assertTrue(report["passed"])
        self.assertEqual(report["integrated_lufs"], -14.2)
        self.assertEqual(report["true_peak_dbtp"], -1.4)

    def test_audio_inspection_fails_long_silence_even_when_loudness_is_valid(self):
        scan = Mock(returncode=0, stdout="", stderr=(
            "[Parsed_volumedetect] mean_volume: -15.0 dB\n"
            "[Parsed_volumedetect] max_volume: -2.0 dB\n"
            "Integrated loudness:\n    I: -14.0 LUFS\n"
            "True peak:\n    Peak: -2.0 dBFS\n"
            "[silencedetect] silence_start: 7.5\n"
        ))
        with (
            patch("scripts.visual_quality.shutil.which", return_value="/usr/bin/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan),
        ):
            report = inspect_audio_levels("film.mp4")
        self.assertFalse(report["passed"])
        self.assertEqual(report["long_silence_intervals"], 1)

    def test_audio_inspection_uses_bundled_ffmpeg_when_not_on_path(self):
        scan = Mock(returncode=0, stdout="", stderr=(
            "[Parsed_volumedetect] mean_volume: -14.0 dB\n"
            "[Parsed_volumedetect] max_volume: -3.0 dB\n"
            "Integrated loudness:\n    I: -14.0 LUFS\n"
            "True peak:\n    Peak: -3.0 dBFS\n"
        ))
        with (
            patch("scripts.visual_quality.shutil.which", return_value=None),
            patch("imageio_ffmpeg.get_ffmpeg_exe", return_value="/bundled/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan) as run,
        ):
            report = inspect_audio_levels("film.mp4")
        self.assertTrue(report["passed"])
        self.assertEqual(run.call_args.args[0][0], "/bundled/ffmpeg")

    def test_audio_inspection_fails_when_mix_is_too_quiet_or_true_peak_is_unsafe(self):
        scan = Mock(returncode=0, stdout="", stderr=(
            "[Parsed_volumedetect] mean_volume: -30.0 dB\n"
            "[Parsed_volumedetect] max_volume: -0.2 dB\n"
            "Integrated loudness:\n    I: -21.0 LUFS\n"
            "True peak:\n    Peak: -0.2 dBFS\n"
        ))
        with (
            patch("scripts.visual_quality.shutil.which", return_value="/usr/bin/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan),
        ):
            report = inspect_audio_levels("film.mp4")
        self.assertFalse(report["passed"])
        self.assertTrue(any("Integrated loudness" in warning for warning in report["warnings"]))
        self.assertTrue(any("True peak" in warning for warning in report["warnings"]))

    def test_audio_timing_accepts_aligned_streams(self):
        report = audit_audio_timing([
            {"codec_type": "video", "duration": "30.0"},
            {"codec_type": "audio", "duration": "30.2"},
        ], 30.0)
        self.assertTrue(report["passed"])
        self.assertEqual(report["audio_minus_video_sec"], 0.2)


    def test_cinematic_plan_requires_a_minimum_share_of_real_video(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("a.jpg", "b.jpg", "c.jpg", "d.mp4"):
                (root / name).write_bytes(name.encode())
            scenes = [
                {"mediaKind": "video", "mediaFile": "d.mp4"},
                {"mediaKind": "image", "mediaFile": "a.jpg"},
                {"mediaKind": "image", "mediaFile": "b.jpg"},
                {"mediaKind": "image", "mediaFile": "c.jpg"},
            ]
            report = audit_visual_plan(scenes, root)
            self.assertEqual(report["video_backed_scenes"], 1)
            self.assertEqual(report["video_coverage"], 0.25)
            self.assertFalse(report["critical_warnings"])

    def test_cinematic_plan_blocks_zero_real_video(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("a.jpg", "b.jpg", "c.jpg"):
                (root / name).write_bytes(name.encode())
            scenes = [
                {"mediaKind": "image", "mediaFile": name}
                for name in ("a.jpg", "b.jpg", "c.jpg")
            ]
            report = audit_visual_plan(scenes, root)
            self.assertTrue(any("Real video footage coverage" in item for item in report["critical_warnings"]))

    def test_detects_reused_media_across_scene_sequences(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            asset = root / "shared.jpg"
            asset.write_bytes(b"same visual asset")
            scenes = [
                {"mediaKind": "image", "mediaFiles": ["shared.jpg"], "visualTreatment": "hero_full_bleed"},
                {"mediaKind": "image", "mediaFile": "shared.jpg", "visualTreatment": "editorial_split"},
            ]
            report = audit_visual_plan(scenes, root)
            self.assertTrue(any("Duplicate media files are reused" in item for item in report["warnings"]))
            self.assertEqual(report["media_backed_scenes"], 2)

    def test_dedupe_scene_media_removes_identical_files_across_scenes(self):
        from scripts.generate_assets import dedupe_scene_media

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            public = root / "public"
            media = public / "media"
            media.mkdir(parents=True)
            (media / "a.jpg").write_bytes(b"\xff\xd8" + b"x" * 6000)
            (media / "b.jpg").write_bytes(b"\xff\xd8" + b"y" * 6000)
            scenes = [
                {"mediaKind": "image", "mediaFile": "media/a.jpg", "mediaFiles": ["media/a.jpg"]},
                {"mediaKind": "image", "mediaFile": "media/a.jpg", "mediaFiles": ["media/a.jpg"]},
                {"mediaKind": "image", "mediaFile": "media/b.jpg", "mediaFiles": ["media/b.jpg"]},
            ]

            result = dedupe_scene_media(scenes, str(public))

            report = audit_visual_plan(result, public)
            self.assertNotIn("Duplicate media files are reused", " ".join(report["warnings"]))
            self.assertEqual(result[0]["mediaFile"], "media/a.jpg")
            self.assertEqual(result[1]["mediaKind"], "none")
            self.assertEqual(result[1]["mediaFiles"], [])
            self.assertEqual(result[2]["mediaFile"], "media/b.jpg")

    def test_missing_opening_media_is_a_critical_warning(self):
        scenes = [
            {"mediaKind": "none", "visualTreatment": "hero_full_bleed"},
            {"mediaKind": "none", "visualTreatment": "documentary_lower_third"},
        ]

        report = audit_visual_plan(scenes, tempfile.gettempdir())

        self.assertFalse(report["opening_media_backed"])
        self.assertTrue(
            any("Opening scene has no real media" in item for item in report["critical_warnings"])
        )

    def test_media_coverage_below_half_is_critical(self):
        scenes = [
            {"mediaKind": "image", "mediaFile": "media/one.jpg"},
            *[
                {"mediaKind": "none", "visualTreatment": "documentary_lower_third"}
                for _ in range(5)
            ],
        ]

        report = audit_visual_plan(scenes, tempfile.gettempdir())

        self.assertLess(report["media_coverage"], 0.75)
        self.assertTrue(
            any("Media coverage is below 75%" in item for item in report["critical_warnings"])
        )

    def test_plain_graphic_cards_are_not_substantive_visuals(self):
        scenes = [
            {
                "type": "kinetic_type",
                "headline": f"Card {index}",
                "mediaKind": "none",
                "mediaMode": "graphic",
                "graphicIntent": "rescue",
                "visualTreatment": "minimal_kinetic",
            }
            for index in range(6)
        ]

        report = audit_visual_plan(scenes, tempfile.gettempdir())

        self.assertEqual(report["substantive_visual_scenes"], 0)
        self.assertEqual(report["rescued_graphic_scenes"], 6)
        self.assertTrue(any(
            "Substantive visual coverage" in item
            for item in report["critical_warnings"]
        ))

    def test_semantic_graphics_count_as_substantive_without_invented_media(self):
        scenes = [
            {"type": "cinema_hero", "headline": "Hook", "mediaMode": "graphic", "graphicIntent": "fallback"},
            {"type": "process_diagram", "headline": "Flow", "mediaMode": "graphic", "graphicIntent": "fallback"},
            {"type": "split_compare", "headline": "Compare", "mediaMode": "graphic", "graphicIntent": "fallback"},
            {"type": "data_viz", "headline": "Evidence", "mediaMode": "graphic", "graphicIntent": "fallback"},
        ]

        report = audit_visual_plan(scenes, tempfile.gettempdir())

        self.assertEqual(report["substantive_visual_coverage"], 1.0)
        self.assertTrue(report["opening_substantive"])
        self.assertFalse(any(
            "Substantive visual coverage" in item
            for item in report["critical_warnings"]
        ))

    def test_cut_detection_parses_ffmpeg_scene_changes(self):
        scan = Mock(
            returncode=0,
            stderr=(
                "[Parsed_showinfo_0] n:0 pts:36 pts_time:1.20 type:video\n"
                "[Parsed_showinfo_0] n:1 pts:37 pts_time:1.21 type:video\n"
                "[Parsed_showinfo_0] n:2 pts:174 pts_time:5.80 type:video\n"
            ),
        )
        with (
            patch("scripts.visual_quality.shutil.which", return_value="/usr/bin/ffmpeg"),
            patch("scripts.visual_quality.subprocess.run", return_value=scan),
        ):
            report = detect_cuts("fake.mp4")

        self.assertTrue(report["available"])
        self.assertEqual(report["cuts"], 2)
        self.assertEqual(report["shot_count"], 3)
        self.assertEqual(report["cut_times"], [1.2, 5.8])

    def test_motion_measurement_is_optional_without_ffmpeg(self):
        with patch("scripts.visual_quality.shutil.which", return_value=None):
            report = measure_motion("render.mp4")

        self.assertEqual(report, {"available": False})

    def test_counts_media_backed_scenes_not_number_of_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("a.jpg", "b.jpg"):
                (root / name).write_bytes(name.encode())
            scenes = [
                {"mediaKind": "image", "mediaFiles": ["a.jpg", "b.jpg"]},
                {"mediaKind": "none"},
            ]
            report = audit_visual_plan(scenes, root)
            self.assertEqual(report["media_backed_scenes"], 1)


if __name__ == "__main__":
    unittest.main()
