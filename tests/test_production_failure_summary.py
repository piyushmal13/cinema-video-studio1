import json
import tempfile
import unittest
from pathlib import Path

from scripts.production_failure_summary import diagnose, main


def _report():
    return {
        "passed": False,
        "repairs": [{"stage": "frame_qa", "jobId": "job-repair-1", "reason": "x"}],
        "errors": ["Stage frame_qa failed after 2 repairs"],
        "gate_summary": {
            "gates": [
                {"stage": "generate", "passed": True, "attempts": 1, "detail": "9 scenes"},
                {"stage": "frame_qa", "passed": False, "attempts": 3,
                 "detail": "QC specialists failed: motion_specialist"},
            ]
        },
        "stages": [
            {"stage": "frame_qa", "exitCode": 1, "verified": False,
             "detail": "QC specialists failed: motion_specialist",
             "outputTail": "frame 212: motion blur below threshold"},
        ],
    }


class FailureSummaryTests(unittest.TestCase):
    def test_names_the_failed_gate_and_its_output(self):
        markdown, reason = diagnose(_report())
        self.assertIn("frame_qa", markdown)
        self.assertIn("motion_specialist", markdown)
        self.assertIn("frame 212: motion blur below threshold", markdown)
        self.assertIn("generate", markdown)
        self.assertIn("frame_qa", reason)

    def test_missing_report_is_explained(self):
        markdown, reason = diagnose({})
        self.assertIn("No orchestration report", markdown)
        self.assertEqual(reason, "orchestration report missing")

    def test_green_report_says_so(self):
        report = _report()
        report["gate_summary"]["gates"] = [
            {"stage": "generate", "passed": True, "attempts": 1, "detail": "ok"}
        ]
        report["errors"] = []
        markdown, _ = diagnose(report)
        self.assertIn("No failed gate", markdown)

    def test_main_writes_the_reason_file(self):
        with tempfile.TemporaryDirectory() as directory:
            report_path = Path(directory) / "report.json"
            report_path.write_text(json.dumps(_report()), encoding="utf-8")
            reason_path = Path(directory) / "reason.txt"
            summary_path = Path(directory) / "summary.md"
            import os
            os.environ["GITHUB_STEP_SUMMARY"] = str(summary_path)
            try:
                self.assertEqual(main(["--report", str(report_path),
                                       "--reason-file", str(reason_path)]), 0)
            finally:
                os.environ.pop("GITHUB_STEP_SUMMARY", None)
            self.assertIn("frame_qa", reason_path.read_text(encoding="utf-8"))
            self.assertIn("Production gate diagnosis", summary_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
