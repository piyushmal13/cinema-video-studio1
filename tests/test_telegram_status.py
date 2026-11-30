from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TelegramStatusReporterTests(unittest.TestCase):
    def test_missing_optional_callback_configuration_is_non_fatal(self) -> None:
        env = os.environ.copy()
        for key in ("CINEMA_WORKER_URL", "PIPELINE_CALLBACK_SECRET", "CINEMA_JOB_ID"):
            env.pop(key, None)
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "telegram_status.py"),
             "--stage", "planning", "--message", "test"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("callback skipped", result.stdout)

    def test_stage_allowlist_is_enforced(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "telegram_status.py"),
             "--stage", "arbitrary", "--message", "test"],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
