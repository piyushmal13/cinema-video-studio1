from __future__ import annotations

import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class _LegacyWorkerHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - stdlib handler name
        self.server.seen_user_agents.append(self.headers.get("User-Agent", ""))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, *args) -> None:
        pass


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

    def test_legacy_worker_response_falls_back_without_failing_the_render(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _LegacyWorkerHandler)
        server.seen_user_agents = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            env = os.environ.copy()
            env.update({
                "CINEMA_WORKER_URL": f"http://127.0.0.1:{server.server_port}",
                "PIPELINE_CALLBACK_SECRET": "test-secret",
                "CINEMA_JOB_ID": "test-job",
            })
            env.pop("TELEGRAM_BOT_TOKEN", None)
            env.pop("TELEGRAM_CHAT_ID", None)
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "telegram_status.py"),
                 "--stage", "planning", "--message", "test"],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=10,
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Coordinator did not confirm progress", result.stderr)
        self.assertIn("Direct Telegram fallback skipped", result.stderr)
        self.assertEqual(server.seen_user_agents, ["cinema-telegram-progress/1.0"])

    def test_stage_allowlist_is_enforced(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "telegram_status.py"),
             "--stage", "arbitrary", "--message", "test"],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
