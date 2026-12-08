import json
import tempfile
import unittest
from pathlib import Path

from scripts.production_orchestrator import ProductionOrchestrator, verify_agent_manifest, verify_video_data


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
        elif command[:1] == ["npm"]:
            path = root / "out" / "final.mp4"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"0" * 200_000)
        elif "render_quality_gate" in joined:
            _write(root, "out/render_quality_report.json", {"passed": True})
        elif "final_frame_verification" in joined:
            _write(root, "out/final_frame_report.json", {"passed": True})
        elif "post_production" in joined:
            _write(root, "out/social_package.json", {"passed": True})
        return 0, ""
    return runner


class ProductionOrchestratorTests(unittest.TestCase):
    def test_full_pipeline_passes_with_all_artefacts(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            report = ProductionOrchestrator(path, runner=_good_runner(path)).run()
            self.assertTrue(report["passed"])
            self.assertEqual(report["repairs"], [])
            self.assertEqual(len(report["stages"]), 5)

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


if __name__ == "__main__":
    unittest.main()
