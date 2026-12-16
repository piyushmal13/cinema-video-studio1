import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.production_orchestrator import (ProductionOrchestrator, verify_agent_manifest, verify_video_data, verify_report, verify_social_package, verify_timing_contract)


def _write(root: Path, relative: str, payload):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _scenes():
    return [
        {"headline": f"Beat {index}", "craft": {"role": "setup"}, "startSec": index * 4, "endSec": (index + 1) * 4}
        for index in range(3)
    ]


def _good_runner(root: Path):
    def runner(command, env):
        joined = " ".join(command)
        if "generate_assets" in joined:
            _write(root, "public/video_data.json", {
                "scenes": _scenes(), "words": [{"word": "x"}], "totalDurationSec": 12,
                "jobId": env.get("CINEMA_JOB_ID", ""),
            })
            required = [
                "executive_producer", "story_architect", "audience_psychologist",
                "subject_fact_checker", "scriptwriter", "hook_engineer",
                "storyboard_director", "visual_art_director", "audio_director",
                "film_critic",
            ]
            _write(root, "out/agent_manifest.json", {
                "execution": [{"department": key, "status": "completed"} for key in required],
                "summary": {"failed": 0},
            })
        elif "render_selected_format.py" in joined or command[:1] == ["npm"]:
            path = root / "out" / "final.mp4"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"0" * 200_000)
        elif "media_preflight.py" in joined:
            _write(root, "out/media_preflight_report.json", {"passed": True})
        elif "enhance_master.py" in joined:
            _write(root, "out/enhancement_report.json", {"available": False, "reason": "disabled"})
        elif "render_quality_gate" in joined:
            _write(root, "out/render_quality_report.json", {"passed": True})
        elif "qc_team.py" in joined:
            _write(root, "out/frame_qa_report.json", {"passed": True})
            _write(root, "out/qc_team_report.json", {
                "passed": True, "specialists": 6, "failed": [],
            })
        elif "final_frame_verification" in joined:
            _write(root, "out/final_frame_report.json", {"passed": True})
        elif "post_production" in joined:
            caption = "A verified publishing caption"
            _write(root, "out/social_package.json", {
                "title": "Test production",
                "caption": caption,
                "platform_copy": {"instagram_reels": caption},
                "hashtags": ["#Test"],
            })
            (root / "out" / "telegram_caption.txt").write_text(caption, encoding="utf-8")
            (root / "out" / "social_caption.md").write_text("# Test production", encoding="utf-8")
            artifacts = {}
            for key, relative in {
                "video": "out/final.mp4",
                "telegram_caption": "out/telegram_caption.txt",
                "social_caption": "out/social_caption.md",
                "social_package": "out/social_package.json",
            }.items():
                artifact = root / relative
                artifacts[key] = {
                    "path": relative,
                    "size_bytes": artifact.stat().st_size,
                    "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                    "verified": True,
                }
            _write(root, "out/delivery_manifest.json", {
                "schema_version": 1, "delivery_ready": True, "artifacts": artifacts,
            })
        return 0, ""
    return runner


class ProductionOrchestratorTests(unittest.TestCase):
    def test_full_pipeline_passes_with_all_artefacts(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            report = ProductionOrchestrator(path, runner=_good_runner(path)).run()
            self.assertTrue(report["passed"])
            self.assertEqual(report["repairs"], [])
            self.assertEqual(len(report["stages"]), 8)
            summary = report["gate_summary"]
            self.assertTrue(summary["passed"])
            self.assertEqual(summary["failed_gates"], [])
            self.assertEqual(len(summary["gates"]), 8)
            self.assertTrue((path / "out" / "production_gate_summary.json").is_file())


    def test_a_failed_qc_team_blocks_delivery(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            good = _good_runner(path)

            def runner(command, env):
                code, output = good(command, env)
                if "qc_team.py" in " ".join(command):
                    _write(path, "out/qc_team_report.json", {
                        "passed": False, "specialists": 6,
                        "failed": ["motion_continuity"],
                    })
                    return 1, "QC team failed"
                return code, output

            report = ProductionOrchestrator(
                path, runner=runner, max_repairs=0,
                stages=("generate", "render", "quality_gate", "frame_qa"),
            ).run()
            self.assertFalse(report["passed"])
            self.assertTrue(any("frame_qa" in error for error in report.get("errors", [])))

    def test_media_preflight_tries_explicit_graphic_rescue_after_real_media_gate_fails(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            commands = []

            def runner(command, env):
                joined = " ".join(command)
                commands.append(joined)
                if "media_preflight.py" in joined and "--rescue-graphics" not in joined:
                    _write(path, "out/media_preflight_report.json", {"passed": False})
                    return 1, "real media coverage insufficient"
                if "media_preflight.py" in joined and "--rescue-graphics" in joined:
                    _write(path, "out/media_preflight_report.json", {
                        "passed": True, "graphic_rescue": {"applied": True}
                    })
                    return 0, "unbacked scenes authored as motion graphics"
                return _good_runner(path)(command, env)

            report = ProductionOrchestrator(
                path, runner=runner, stages=("generate", "media_preflight")
            ).run()
            self.assertTrue(report["passed"])
            media_commands = [item for item in commands if "media_preflight.py" in item]
            self.assertEqual(len(media_commands), 2)
            self.assertNotIn("--rescue-graphics", media_commands[0])
            self.assertIn("--rescue-graphics", media_commands[1])

    def test_timing_contract_rejects_overlapping_word_captions(self):
        ok, detail = verify_timing_contract({
            "totalDurationSec": 10,
            "scenes": [{"startSec": 0, "endSec": 10}],
            "words": [
                {"word": "one", "start": 0.2, "end": 0.8},
                {"word": "two", "start": 0.7, "end": 1.1},
            ],
        })
        self.assertFalse(ok)
        self.assertIn("overlapping", detail)


    def test_timing_contract_rejects_caption_track_that_covers_only_part_of_narration(self):
        ok, detail = verify_timing_contract({
            "totalDurationSec": 10,
            "narration": "one two three four five six seven eight nine ten",
            "scenes": [{"startSec": 0, "endSec": 10}],
            "words": [
                {"word": "one", "start": 0.1, "end": 0.3},
                {"word": "two", "start": 0.4, "end": 0.6},
            ],
        })
        self.assertFalse(ok)
        self.assertIn("cover only 20%", detail)

    def test_timing_contract_accepts_aligned_scene_and_word_tracks(self):
        ok, detail = verify_timing_contract({
            "totalDurationSec": 10,
            "scenes": [
                {"startSec": 0, "endSec": 4},
                {"startSec": 4, "endSec": 10},
            ],
            "words": [
                {"word": "one", "start": 0.2, "end": 0.8},
                {"word": "two", "start": 0.9, "end": 1.4},
            ],
        })
        self.assertTrue(ok)
        self.assertIn("2 word-timed captions", detail)

    def test_generate_requires_completed_agent_manifest(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            ok, detail = verify_agent_manifest(path)
            self.assertFalse(ok)
            self.assertIn("missing or invalid", detail)

    def test_verify_rejects_storyboard_without_keyframe_plan(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "public/video_data.json", {
                "scenes": [{"headline": "Beat"}], "words": [], "totalDurationSec": 4,
            })
            ok, detail = verify_video_data(path)
            self.assertFalse(ok)
            self.assertIn("craft", detail)


    def test_verify_rejects_the_repository_sample_storyboard(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "public/video_data.json", {
                "scenes": _scenes(), "words": [{"word": "x", "start": 0, "end": 0.4}],
                "totalDurationSec": 12,
            })
            ok, detail = verify_video_data(path)
            self.assertFalse(ok)
            self.assertIn("production id", detail)

    def test_verify_accepts_a_stamped_production(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "public/video_data.json", {
                "jobId": "job-real-1", "scenes": _scenes(),
                "words": [{"word": "x", "start": 0, "end": 0.4}],
                "totalDurationSec": 12,
            })
            ok, detail = verify_video_data(path)
            self.assertTrue(ok, detail)
            self.assertIn("craft present", detail)

    def test_verify_rejects_a_runtime_that_exceeds_the_requested_tolerance(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "public/video_data.json", {
                "jobId": "job-runtime", "scenes": _scenes(),
                "words": [{"word": "x", "start": 0, "end": 0.4}],
                "requestedDurationSec": 30, "totalDurationSec": 74,
            })
            ok, detail = verify_video_data(path)
            self.assertFalse(ok)
            self.assertIn("outside the requested", detail)

    def test_verify_accepts_a_runtime_inside_the_requested_tolerance(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "public/video_data.json", {
                "jobId": "job-runtime", "scenes": _scenes(),
                "words": [{"word": "x", "start": 0, "end": 0.4}],
                "requestedDurationSec": 30, "totalDurationSec": 34,
            })
            ok, detail = verify_video_data(path)
            self.assertTrue(ok, detail)

    def test_verify_rejects_a_storyboard_marked_as_sample(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "public/video_data.json", {
                "jobId": "job-real-1", "sample": True, "scenes": _scenes(),
                "words": [{"word": "x", "start": 0, "end": 0.4}],
                "totalDurationSec": 12,
            })
            ok, detail = verify_video_data(path)
            self.assertFalse(ok)
            self.assertIn("sample", detail)

    def test_qa_report_requires_explicit_pass_true(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            _write(path, "out/render_quality_report.json", {"warnings": []})
            ok, detail = verify_report("render_quality_report.json")(path)
            self.assertFalse(ok)
            self.assertIn("explicitly pass", detail)

    def test_publish_verification_requires_caption_to_match_package(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            caption = "Caption A"
            _write(path, "out/social_package.json", {
                "title": "Film",
                "caption": caption,
                "platform_copy": {"instagram_reels": caption},
                "hashtags": ["#Film"],
            })
            (path / "out" / "telegram_caption.txt").parent.mkdir(parents=True, exist_ok=True)
            (path / "out" / "telegram_caption.txt").write_text("Caption B", encoding="utf-8")
            ok, detail = verify_social_package(path)
            self.assertFalse(ok)
            self.assertIn("does not match", detail)


    def test_repair_replay_stops_when_upstream_generation_fails(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            counts = {"generate": 0, "quality": 0}

            def runner(command, env):
                joined = " ".join(command)
                if "generate_assets.py" in joined:
                    counts["generate"] += 1
                    if counts["generate"] == 1:
                        return _good_runner(path)(command, env)
                    return 1, "repair generation unavailable"
                if "render_quality_gate.py" in joined:
                    counts["quality"] += 1
                    if counts["quality"] == 1:
                        _write(path, "out/render_quality_report.json", {"passed": False})
                        return 1, "visual quality rejected"
                    return _good_runner(path)(command, env)
                return _good_runner(path)(command, env)

            report = ProductionOrchestrator(
                path, runner=runner, max_repairs=1,
                stages=("generate", "render", "quality_gate"),
            ).run()
            self.assertFalse(report["passed"])
            self.assertEqual(counts["generate"], 2)
            self.assertTrue(any("upstream stage failed" in error for error in report["errors"]))

    def test_repair_replay_retries_render_with_single_worker_after_reduced_concurrency(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            render_calls = []

            def runner(command, env):
                joined = " ".join(command)
                if "generate_assets.py" in joined:
                    return _good_runner(path)(command, env)
                if "media_preflight.py" in joined:
                    _write(path, "out/media_preflight_report.json", {"passed": True})
                    return 0, "preflight passed"
                if "render_selected_format.py" in joined:
                    render_calls.append(command)
                    if len(render_calls) < 3:
                        return 1, "simulated browser concurrency failure with stack details"
                    output = path / "out" / "final.mp4"
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_bytes(b"0" * 200_000)
                    return 0, "rendered"
                return _good_runner(path)(command, env)

            report = ProductionOrchestrator(
                path, runner=runner, max_repairs=1,
                stages=("generate", "media_preflight", "render"),
            ).run()
            self.assertTrue(report["passed"])
            self.assertEqual(len(render_calls), 3)
            self.assertIn("50%", render_calls[1])
            self.assertIn("1", render_calls[2])
            render_reports = [stage for stage in report["stages"] if stage["stage"] == "render"]
            self.assertTrue(any("stack details" in stage["outputTail"] for stage in render_reports))

    def test_qc_repair_carries_measured_defects_into_regeneration(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            generation_feedback = []
            failed_once = False
            good = _good_runner(path)

            def runner(command, env):
                nonlocal failed_once
                if "generate_assets.py" in " ".join(command):
                    generation_feedback.append(env.get("CINEMA_REPAIR_FEEDBACK"))
                code, output = good(command, env)
                if "qc_team.py" in " ".join(command) and not failed_once:
                    failed_once = True
                    _write(path, "out/frame_qa_report.json", {
                        "passed": False, "critical": ["Scene 2 freezes for 4 seconds"],
                    })
                    _write(path, "out/qc_team_report.json", {
                        "passed": False, "failed": ["motion_continuity"],
                    })
                    return 1, "motion failed"
                return code, output

            report = ProductionOrchestrator(path, runner=runner, max_repairs=1).run()
            self.assertTrue(report["passed"], report)
            self.assertIsNone(generation_feedback[0])
            feedback = json.loads(generation_feedback[1])
            self.assertEqual(feedback["stage"], "frame_qa")
            self.assertIn("Scene 2 freezes", feedback["frame_qa_report.json"][0])

    def test_failed_generation_retries_with_a_fresh_job_id(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            seen = []

            def flaky(command, env):
                seen.append(env.get("CINEMA_JOB_ID"))
                if "generate_assets" in " ".join(command) and len(seen) == 1:
                    return 1, "provider unavailable"
                return _good_runner(path)(command, env)

            report = ProductionOrchestrator(
                path, runner=flaky, max_repairs=1,
                stages=("generate",),
            ).run()
            self.assertTrue(report["passed"])
            self.assertEqual(len(report["repairs"]), 1)
            self.assertNotEqual(seen[0], seen[1])

    def test_runtime_generation_retry_receives_measured_duration_feedback(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            generation_feedback = []
            good = _good_runner(path)

            def runner(command, env):
                if "generate_assets.py" not in " ".join(command):
                    return good(command, env)

                generation_feedback.append(env.get("CINEMA_REPAIR_FEEDBACK"))
                code, output = good(command, env)
                data_path = path / "public" / "video_data.json"
                data = json.loads(data_path.read_text(encoding="utf-8"))
                data["requestedDurationSec"] = 45
                data["totalDurationSec"] = (
                    33.7 if len(generation_feedback) == 1 else 42
                )
                data_path.write_text(json.dumps(data), encoding="utf-8")
                return code, output

            report = ProductionOrchestrator(
                path, runner=runner, max_repairs=1, stages=("generate",),
            ).run()

            self.assertTrue(report["passed"])
            self.assertIsNone(generation_feedback[0])
            feedback = json.loads(generation_feedback[1])
            self.assertEqual(feedback["stage"], "generate")
            self.assertEqual(feedback["requestedDurationSec"], 45)
            self.assertEqual(feedback["actualDurationSec"], 33.7)
            self.assertIn("outside the requested", feedback["detail"])


if __name__ == "__main__":
    unittest.main()
