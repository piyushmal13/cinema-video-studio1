"""End-to-end production orchestrator with verification and bounded repair.

The studio has many independent providers and stages. A single failed model,
media request or render must not lose the production. This runner:

* executes each stage with an injectable command runner;
* verifies the artefact a stage was supposed to produce;
* retries a failed generation with a fresh production key (new creative
  identity, hook and keyframe track) instead of replaying the same failure;
* retries a failed render once with reduced concurrency;
* stops after a bounded number of repairs and writes a full report.

It does not replace GitHub Actions; the workflow can call it as one step, and
local operators can run it directly.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Callable

try:
    from .visual_quality import audit_render  # noqa: F401
except ImportError:
    from visual_quality import audit_render  # noqa: F401


Runner = Callable[[list[str], dict[str, str]], tuple[int, str]]

DEFAULT_STAGES = (
    "generate", "media_preflight", "render", "enhance", "quality_gate",
    "frame_qa", "final_frame", "publish",
)


def _default_runner(command: list[str], env: dict[str, str]) -> tuple[int, str]:
    result = subprocess.run(
        command,
        cwd=env.get("CINEMA_ROOT", os.getcwd()),
        env=env,
        capture_output=True,
        text=True,
        timeout=3600,
        check=False,
    )
    return result.returncode, (result.stdout + "\n" + result.stderr)[-4000:]


def verify_timing_contract(data: dict[str, Any]) -> tuple[bool, str]:
    """Validate scene and word timing before captions/audio are rendered."""
    try:
        duration = float(data.get("totalDurationSec", 0) or 0)
    except (TypeError, ValueError):
        return False, "storyboard duration is not numeric"
    if duration <= 0:
        return False, "storyboard duration must be positive"
    scenes = data.get("scenes", [])
    timed_scenes = [
        scene for scene in scenes
        if isinstance(scene, dict) and ("startSec" in scene or "endSec" in scene)
    ]
    previous_end = 0.0
    for index, scene in enumerate(timed_scenes):
        try:
            start = float(scene["startSec"])
            end = float(scene["endSec"])
        except (KeyError, TypeError, ValueError):
            return False, f"scene {index + 1} has incomplete or invalid timing"
        if start < 0 or end <= start or start + 0.05 < previous_end:
            return False, f"scene {index + 1} has overlapping, reversed or negative timing"
        if end > duration + 0.75:
            return False, f"scene {index + 1} extends beyond the production duration"
        previous_end = end
    words = data.get("words", [])
    timed_words = [
        word for word in words
        if isinstance(word, dict) and ("start" in word or "end" in word)
    ]
    narration = str(data.get("narration", "") or "")
    expected_spoken_words = len(re.findall(r"[\w]+(?:['’-][\w]+)*", narration))
    if expected_spoken_words:
        coverage = len(timed_words) / expected_spoken_words
        if coverage < 0.75:
            return False, (
                f"word-timed captions cover only {coverage:.0%} of narration "
                f"({len(timed_words)}/{expected_spoken_words} words)"
            )
    previous_word_end = 0.0
    for index, word in enumerate(timed_words):
        try:
            start = float(word["start"])
            end = float(word["end"])
        except (KeyError, TypeError, ValueError):
            return False, f"caption word {index + 1} has incomplete or invalid timing"
        if start < 0 or end <= start or start + 0.08 < previous_word_end:
            return False, f"caption word {index + 1} has overlapping, reversed or negative timing"
        if end > duration + 0.75:
            return False, f"caption word {index + 1} extends beyond the production duration"
        previous_word_end = end
    return True, f"{len(timed_scenes)} timed scenes; {len(timed_words)} word-timed captions"


def verify_video_data(root: Path) -> tuple[bool, str]:
    path = root / "public" / "video_data.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return False, f"video_data.json missing or invalid: {error}"
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return False, "storyboard has no scenes"
    if not all(isinstance(scene, dict) and scene.get("headline") for scene in scenes):
        return False, "a scene is missing its headline"
    if not all(isinstance(scene, dict) and scene.get("craft") for scene in scenes):
        return False, "a scene is missing its keyframe craft plan"
    if not data.get("words") or not data.get("totalDurationSec"):
        return False, "voice timings or duration are missing"
    # Provenance guard: the checked-in sample storyboard has no production id.
    # A real job always stamps one. Without this, a failed generation could fall
    # through to the sample file and be delivered as if it were the brief.
    job_id = str(data.get("jobId") or "").strip()
    if not job_id:
        return False, (
            "storyboard has no production id; the repository sample is not a "
            "deliverable production"
        )
    if data.get("sample") is True or str(data.get("productionKind", "")).casefold() == "sample":
        return False, "storyboard is marked as a sample; a real production is required"
    requested_duration = data.get("requestedDurationSec")
    if requested_duration is not None:
        try:
            requested = float(requested_duration)
            actual = float(data.get("totalDurationSec", 0) or 0)
        except (TypeError, ValueError):
            return False, "requested or actual production duration is not numeric"
        if requested <= 0 or actual <= 0:
            return False, "requested and actual production duration must be positive"
        tolerance = max(5.0, requested * 0.15)
        if abs(actual - requested) > tolerance:
            return False, (
                f"generated runtime {actual:.1f}s is outside the requested "
                f"{requested:.1f}s target (±{tolerance:.1f}s)"
            )
    timing_ok, timing_detail = verify_timing_contract(data)
    if not timing_ok:
        return False, timing_detail
    return True, f"{len(scenes)} scenes, craft present, duration {data['totalDurationSec']}s; {timing_detail}"


def verify_agent_manifest(root: Path) -> tuple[bool, str]:
    path = root / "out" / "agent_manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return False, f"agent_manifest.json missing or invalid: {error}"
    execution = manifest.get("execution")
    if not isinstance(execution, list):
        return False, "agent manifest has no execution ledger"
    completed = {
        str(item.get("department"))
        for item in execution
        if isinstance(item, dict) and item.get("status") == "completed"
    }
    required = {
        "executive_producer", "story_architect", "audience_psychologist",
        "subject_fact_checker", "scriptwriter", "hook_engineer",
        "storyboard_director", "visual_art_director", "audio_director",
        "film_critic",
    }
    missing = sorted(required - completed)
    if missing:
        return False, "required production departments did not complete: " + ", ".join(missing)
    summary = manifest.get("summary", {})
    if not isinstance(summary, dict) or int(summary.get("failed", 0) or 0) > 0:
        return False, "one or more production departments failed"
    return True, f"{len(completed)} departments completed; optional capability gaps remain explicit"


def verify_mp4(root: Path) -> tuple[bool, str]:
    path = root / "out" / "final.mp4"
    if not path.is_file() or path.stat().st_size < 100_000:
        return False, "out/final.mp4 missing or too small"
    return True, f"{path.stat().st_size} bytes"


def verify_report(name: str) -> Callable[[Path], tuple[bool, str]]:
    """Require an explicit positive QA verdict; missing passed is not success."""
    def check(root: Path) -> tuple[bool, str]:
        path = root / "out" / name
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            return False, f"{name} missing or invalid: {error}"
        if not isinstance(payload, dict) or payload.get("passed") is not True:
            return False, f"{name} did not explicitly pass"
        return True, f"{name} explicitly passed"
    return check


def verify_social_package(root: Path) -> tuple[bool, str]:
    """Verify the real post-production contract, not a QA passed flag."""
    package_path = root / "out" / "social_package.json"
    caption_path = root / "out" / "telegram_caption.txt"
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return False, f"social_package.json missing or invalid: {error}"
    required = ("title", "caption", "platform_copy", "hashtags")
    missing = [key for key in required if not package.get(key)]
    if missing:
        return False, "social package missing required fields: " + ", ".join(missing)
    try:
        caption = caption_path.read_text(encoding="utf-8").strip()
    except OSError as error:
        return False, f"Telegram caption missing: {error}"
    if not caption or caption != str(package["caption"]).strip():
        return False, "Telegram caption is empty or does not match the publishing package"
    manifest_path = root / "out" / "delivery_manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return False, f"delivery_manifest.json missing or invalid: {error}"
    if manifest.get("delivery_ready") is not True:
        return False, "delivery manifest does not confirm delivery readiness"
    artifacts = manifest.get("artifacts", {})
    for key, path in (("video", root / "out" / "final.mp4"),
                      ("telegram_caption", caption_path),
                      ("social_caption", root / "out" / "social_caption.md"),
                      ("social_package", package_path)):
        record = artifacts.get(key, {})
        if record.get("verified") is not True or not path.is_file():
            return False, f"delivery artifact is missing or unverified: {key}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record.get("sha256"):
            return False, f"delivery artifact hash mismatch: {key}"
    return True, "social package, Telegram caption and artifact hashes verified"


class ProductionOrchestrator:
    def __init__(
        self,
        root: Path,
        *,
        runner: Runner = _default_runner,
        max_repairs: int = 2,
        render_concurrency: str = "50%",
        stages: tuple[str, ...] = DEFAULT_STAGES,
        output_format: str = "vertical",
    ) -> None:
        self.root = Path(root).resolve()
        self.runner = runner
        self.max_repairs = max(0, max_repairs)
        self.render_concurrency = render_concurrency
        self.stages = stages
        self.output_format = output_format if output_format in {"vertical", "landscape"} else "vertical"
        self.repair_feedback: dict[str, Any] = {}
        self.report: dict[str, Any] = {
            "version": 1,
            "startedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "root": str(self.root),
            "stages": [],
            "repairs": [],
            "passed": False,
        }

    def _clear_stage_outputs(self, stage: str) -> None:
        """Delete stage-owned outputs before each attempt so stale files cannot pass QA."""
        outputs = {
            "generate": ("public/video_data.json", "out/agent_manifest.json"),
            "media_preflight": ("out/media_preflight_report.json",),
            "render": ("out/final.mp4", "out/final_16x9.mp4"),
            "enhance": ("out/enhancement_report.json",),
            "quality_gate": ("out/render_quality_report.json",),
            "frame_qa": ("out/frame_qa_report.json", "out/qc_team_report.json"),
            "final_frame": ("out/final_frame_report.json",),
            "publish": ("out/social_package.json", "out/telegram_caption.txt",
                        "out/social_caption.md", "out/cover.jpg", "out/delivery_manifest.json"),
        }
        for relative in outputs.get(stage, ()):
            try:
                (self.root / relative).unlink(missing_ok=True)
            except OSError as error:
                raise RuntimeError(f"Could not clear stale {relative}: {error}") from error

    def _environment(self, job_id: str) -> dict[str, str]:
        env = os.environ.copy()
        env["CINEMA_ROOT"] = str(self.root)
        env["CINEMA_JOB_ID"] = job_id
        if self.repair_feedback:
            env["CINEMA_REPAIR_FEEDBACK"] = json.dumps(self.repair_feedback, ensure_ascii=False)
        else:
            env.pop("CINEMA_REPAIR_FEEDBACK", None)
        return env

    def _commands(self, stage: str) -> list[list[str]]:
        python = sys.executable
        if stage == "generate":
            return [[python, "scripts/generate_assets.py"]]
        if stage == "media_preflight":
            base = [python, "scripts/media_preflight.py",
                    "--video-data", "public/video_data.json",
                    "--public-dir", "public",
                    "--report", "out/media_preflight_report.json"]
            # First demand real, licensed footage. If supply is genuinely unavailable,
            # make a second, explicit pass that authors Remotion graphics for only the
            # missing scenes; never silently label empty scenes as live action.
            return [base, [*base, "--rescue-graphics"]]
        if stage == "render":
            return [[python, "scripts/render_selected_format.py", "--format", self.output_format]]
        if stage == "enhance":
            return [[python, "scripts/enhance_master.py", "--video", "out/final.mp4",
                     "--report", "out/enhancement_report.json", "--fps", "60"]]
        if stage == "quality_gate":
            return [[python, "scripts/render_quality_gate.py",
                     "--video", "out/final.mp4",
                     "--report", "out/render_quality_report.json", "--ocr"]]
        if stage == "frame_qa":
            return [[python, "scripts/qc_team.py",
                     "--video", "out/final.mp4",
                     "--video-data", "public/video_data.json",
                     "--quality-report", "out/render_quality_report.json",
                     "--frame-report", "out/frame_qa_report.json",
                     "--report", "out/qc_team_report.json"]]
        if stage == "final_frame":
            return [[python, "scripts/final_frame_verification.py",
                     "--video", "out/final.mp4",
                     "--report", "out/final_frame_report.json"]]
        if stage == "publish":
            return [[python, "scripts/post_production.py",
                     "--data", "public/video_data.json",
                     "--video", "out/final.mp4",
                     "--output-dir", "out"]]
        raise ValueError(f"Unknown stage: {stage}")

    def _verify(self, stage: str) -> tuple[bool, str]:
        if stage == "generate":
            video_ok, video_detail = verify_video_data(self.root)
            if not video_ok:
                return video_ok, video_detail
            agents_ok, agents_detail = verify_agent_manifest(self.root)
            return agents_ok, f"{video_detail}; {agents_detail}"
        if stage == "media_preflight":
            return verify_report("media_preflight_report.json")(self.root)
        if stage == "render":
            return verify_mp4(self.root)
        if stage == "enhance":
            try:
                payload = json.loads((self.root / "out" / "enhancement_report.json").read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                return False, f"enhancement_report.json missing or invalid: {error}"
            return True, f"optional finishing pass reported: {payload.get('reason', payload.get('status', 'completed'))}"
        if stage == "quality_gate":
            return verify_report("render_quality_report.json")(self.root)
        if stage == "frame_qa":
            try:
                payload = json.loads((self.root / "out" / "qc_team_report.json").read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                return False, f"qc_team_report.json missing or invalid: {error}"
            if not isinstance(payload, dict):
                return False, "qc_team_report.json did not explicitly pass"
            failed = payload.get("failed")
            if payload.get("passed") is not True or failed:
                details: list[str] = []
                for check in payload.get("checks", []) or []:
                    if not isinstance(check, dict) or check.get("status") == "passed":
                        continue
                    key = str(check.get("key") or check.get("name") or "specialist")
                    message = str(check.get("detail") or "").strip()
                    details.append(f"{key} ({message[:240]})" if message else key)
                if not details and failed:
                    details = [str(item) for item in failed]
                if details:
                    return False, "QC specialists failed: " + "; ".join(details)[:700]
                return False, "qc_team_report.json did not explicitly pass"
            return True, f"{payload.get('specialists', 0)} QC specialists passed every frame check"
        if stage == "final_frame":
            return verify_report("final_frame_report.json")(self.root)
        if stage == "publish":
            return verify_social_package(self.root)
        return False, f"Unknown stage: {stage}"

    def run(self) -> dict[str, Any]:
        report = self._run_stages()
        return self._write_gate_summary(report)

    def _write_gate_summary(self, report: dict[str, Any]) -> dict[str, Any]:
        """Write one synchronized list of every gate and its verdict.

        The workflow verifies this file instead of re-reading each report, so a
        gate can not pass in one place and be ignored in another.
        """
        gates: list[dict[str, Any]] = []
        for stage in self.stages:
            attempts = [item for item in report.get("stages", []) if item.get("stage") == stage]
            final = attempts[-1] if attempts else None
            gates.append({
                "stage": stage,
                "passed": bool(final and final.get("exitCode") == 0 and final.get("verified") is True),
                "attempts": len(attempts),
                "detail": (final or {}).get("detail", "stage did not run"),
            })
        summary = {
            "schema_version": 1,
            "job_id": report.get("finalJobId"),
            "passed": bool(report.get("passed")) and all(gate["passed"] for gate in gates),
            "repairs": len(report.get("repairs", [])),
            "gates": gates,
            "failed_gates": [gate["stage"] for gate in gates if not gate["passed"]],
            "errors": report.get("errors", []),
            "finished_at": report.get("finishedAt"),
        }
        report["gate_summary"] = summary
        try:
            target = self.root / "out" / "production_gate_summary.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(".json.tmp")
            temporary.write_text(json.dumps(summary, indent=2), encoding="utf-8")
            temporary.replace(target)
        except OSError as error:
            report["errors"] = report.get("errors", []) + [f"Could not write gate summary: {error}"]
            report["passed"] = False
        return report

    def _run_stages(self) -> dict[str, Any]:
        job_id = os.environ.get("CINEMA_JOB_ID") or uuid.uuid4().hex
        repairs = 0
        for stage in self.stages:
            while True:
                self._clear_stage_outputs(stage)
                commands = self._commands(stage)
                if stage == "render" and repairs:
                    # Retry at reduced concurrency, then fall back to one worker
                    # within the same render recovery budget.
                    commands = [
                        [sys.executable, "scripts/render_selected_format.py",
                         "--format", self.output_format,
                         "--concurrency", self.render_concurrency],
                        [sys.executable, "scripts/render_selected_format.py",
                         "--format", self.output_format, "--concurrency", "1"],
                    ]
                attempts = []
                for command in commands:
                    code, output = self.runner(command, self._environment(job_id))
                    verified, detail = self._verify(stage)
                    attempts.append({
                        "command": command,
                        "exitCode": code,
                        "verified": verified,
                        "detail": detail,
                        "outputTail": output[-6000:],
                    })
                    self.report["stages"].append({"stage": stage, **attempts[-1]})
                    if code == 0 and verified:
                        break
                if attempts and attempts[-1]["exitCode"] == 0 and attempts[-1]["verified"]:
                    self._notify(stage)
                    break
                if repairs >= self.max_repairs:
                    self.report["errors"] = self.report.get("errors", []) + [
                        f"Stage {stage} failed after {repairs} repairs"
                    ]
                    self.report["passed"] = False
                    return self.report
                repairs += 1
                # A fresh key changes creative identity, hook and keyframes, so
                # a retry is a genuinely different production attempt.
                job_id = f"{job_id}-repair-{repairs}"
                self.report["repairs"].append({
                    "stage": stage,
                    "jobId": job_id,
                    "reason": attempts[-1]["detail"] if attempts else "unknown",
                })
                if stage == "generate":
                    detail = attempts[-1]["detail"] if attempts else "generation verification failed"
                    self.repair_feedback = {
                        "stage": stage,
                        "detail": detail[:600],
                    }
                    if "outside the requested" in detail:
                        try:
                            video_data = json.loads(
                                (self.root / "public" / "video_data.json").read_text(
                                    encoding="utf-8"
                                )
                            )
                        except (OSError, ValueError):
                            video_data = {}
                        if isinstance(video_data, dict):
                            requested = video_data.get("requestedDurationSec")
                            actual = video_data.get("totalDurationSec")
                            if (
                                isinstance(requested, (int, float))
                                and not isinstance(requested, bool)
                                and isinstance(actual, (int, float))
                                and not isinstance(actual, bool)
                                and math.isfinite(requested)
                                and math.isfinite(actual)
                                and requested > 0
                                and actual > 0
                            ):
                                self.repair_feedback.update({
                                    "requestedDurationSec": requested,
                                    "actualDurationSec": actual,
                                })
                if stage in {"media_preflight", "quality_gate", "frame_qa", "final_frame"}:
                    self.repair_feedback = {
                        "stage": stage,
                        "detail": (attempts[-1]["detail"] if attempts else "verification failed")[:600],
                    }
                    # Carry measured scene defects into the next director pass
                    # before downstream stages clear their old reports.
                    for name in ("frame_qa_report.json", "render_quality_report.json"):
                        try:
                            review = json.loads((self.root / "out" / name).read_text(encoding="utf-8"))
                        except (OSError, ValueError):
                            continue
                        issues = review.get("critical") or review.get("plan", {}).get("critical_warnings") or review.get("render", {}).get("errors") or []
                        self.repair_feedback[name] = [str(issue)[:240] for issue in issues[:6]]
                    # A visual/QA failure means regenerate and re-render.
                    recovered = self._retry_from("generate", job_id)
                    if not recovered:
                        self.report["errors"] = self.report.get("errors", []) + [
                            "Repair replay stopped because an upstream stage failed verification"
                        ]
                        self.report["passed"] = False
                        return self.report
                    self.report["passed"] = True
                    self.report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    self.report["finalJobId"] = job_id
                    return self.report
        self.report["passed"] = True
        self.report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.report["finalJobId"] = job_id
        return self.report

    def _notify(self, stage: str) -> None:
        """Best-effort user-visible stage telemetry; never fails the render."""
        if os.environ.get("CINEMA_PROGRESS_ENABLED", "").casefold() not in {"1", "true", "yes"}:
            return
        messages = {
            "generate": ("voice", "Narration, voice, music and scene assets are prepared."),
            "media_preflight": ("assets", "Scene footage passed the media admission gate."),
            "render": ("assembly", "The master video has rendered; running final quality checks."),
            "enhance": ("assembly", "Optional finishing pass complete; running final quality checks."),
            "quality_gate": ("quality", "Technical, visual and audio checks passed."),
            "frame_qa": ("quality", "Every frame passed the pixel, motion, colour, text and audio inspection."),
            "final_frame": ("quality", "The ending frame passed final inspection."),
            "publish": ("delivery", "Captions, cover and publishing package are verified."),
        }
        stage_info = messages.get(stage)
        if not stage_info:
            return
        status, message = stage_info
        try:
            subprocess.run(
                [sys.executable, "scripts/telegram_status.py", "--stage", status, "--message", message],
                cwd=self.root, env=os.environ.copy(), capture_output=True,
                text=True, timeout=20, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass

    def _retry_from(self, stage: str, job_id: str) -> bool:
        """Replay downstream stages, stopping immediately on any failed contract."""
        index = list(self.stages).index(stage)
        for replay in self.stages[index:]:
            stage_passed = False
            self._clear_stage_outputs(replay)
            commands = self._commands(replay)
            if replay == "render":
                # Retry rendering independently of upstream media repairs. The
                # fallback runs one browser worker to reduce memory pressure.
                commands = [
                    [sys.executable, "scripts/render_selected_format.py",
                     "--format", self.output_format, "--concurrency", self.render_concurrency],
                    [sys.executable, "scripts/render_selected_format.py",
                     "--format", self.output_format, "--concurrency", "1"],
                ]
            for command in commands:
                code, output = self.runner(command, self._environment(job_id))
                verified, detail = self._verify(replay)
                self.report["stages"].append({
                    "stage": replay,
                    "command": command,
                    "exitCode": code,
                    "verified": verified,
                    "detail": detail,
                    "outputTail": output[-6000:],
                    "repairPass": True,
                })
                if code == 0 and verified:
                    stage_passed = True
                    self._notify(replay)
                    break
            if not stage_passed:
                return False
        return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--report", default="out/production_orchestration_report.json")
    parser.add_argument("--max-repairs", type=int, default=2)
    parser.add_argument("--render-concurrency", default="50%")
    parser.add_argument("--format", choices=("vertical", "landscape"), default=os.environ.get("FORMAT", "vertical"))
    args = parser.parse_args()
    orchestrator = ProductionOrchestrator(
        Path(args.root),
        max_repairs=args.max_repairs,
        render_concurrency=args.render_concurrency,
        output_format=args.format,
    )
    report = orchestrator.run()
    path = Path(args.report)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("passed", "repairs", "errors") if k in report}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
