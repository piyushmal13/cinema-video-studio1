from __future__ import annotations

import unittest

from scripts.telegram_failure_report import failed_steps


class TelegramFailureReportTests(unittest.TestCase):
    def test_reports_actual_failed_job_and_step_names(self):
        report = failed_steps({
            "jobs": [{
                "name": "produce-and-deliver",
                "conclusion": "failure",
                "steps": [
                    {"name": "Install dependencies", "conclusion": "success"},
                    {"name": "Media preflight", "conclusion": "failure"},
                ],
            }]
        })
        self.assertEqual(report, ["produce-and-deliver → Media preflight"])

    def test_reports_job_level_failure_when_step_details_are_missing(self):
        report = failed_steps({
            "jobs": [{"name": "notify-production-failure", "conclusion": "failure"}]
        })
        self.assertEqual(report, ["notify-production-failure (failure)"])

    def test_ignores_successful_jobs(self):
        self.assertEqual(failed_steps({
            "jobs": [{"name": "test", "conclusion": "success", "steps": []}]
        }), [])


if __name__ == "__main__":
    unittest.main()
