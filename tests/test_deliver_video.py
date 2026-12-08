from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import deliver_video as deliver_module
from scripts.deliver_video import (
    _upload_tmpfiles,
    PUBLIC_HOST_LIMIT_BYTES,
    UPLOAD_TARGET_BYTES,
    deliver_video,
)


class TelegramDeliveryTests(unittest.TestCase):
    def test_sends_small_video_without_transcoding(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"small video")
            response = Mock(status_code=200, json=lambda: {"ok": True})
            post = Mock(return_value=response)

            deliver_video(video, "test-token", "123", post=post)

        post.assert_called_once()
        self.assertEqual(post.call_args.args[0], "https://api.telegram.org/bottest-token/sendVideo")
        self.assertEqual(post.call_args.kwargs["data"]["chat_id"], "123")

    def test_oversized_video_is_linked_when_encoding_is_unavailable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"x" * (UPLOAD_TARGET_BYTES + 1))
            direct_url = "https://litterbox.catbox.moe/resources/internals/files/abc123.mp4"
            post = Mock(
                side_effect=[
                    Mock(status_code=200, text=direct_url),
                    Mock(status_code=200, json=lambda: {"ok": True}),
                ]
            )
            deliver_video(video, "test-token", "123", post=post)

        self.assertEqual(post.call_count, 2)
        self.assertEqual(
            post.call_args_list[0].args[0],
            "https://litterbox.catbox.moe/resources/internals/api.php",
        )
        self.assertEqual(
            post.call_args.args[0],
            "https://api.telegram.org/bottest-token/sendMessage",
        )
        self.assertIn(direct_url, post.call_args.kwargs["data"]["text"])

    def test_tmpfiles_link_is_converted_to_direct_download(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"x" * 1000)
            response = Mock(
                status_code=200,
                json=lambda: {
                    "status": "success",
                    "data": {"url": "https://tmpfiles.org/123/final.mp4"},
                },
            )
            post = Mock(return_value=response)

            link = _upload_tmpfiles(video, post)

        self.assertEqual(link, "https://tmpfiles.org/dl/123/final.mp4")

    def test_oversized_video_is_compressed_and_sent_inline(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"x" * (UPLOAD_TARGET_BYTES + 1))
            compressed = Path(temp_dir) / "final_telegram.mp4"
            compressed.write_bytes(b"y" * 1000)
            response = Mock(status_code=200, json=lambda: {"ok": True})
            post = Mock(return_value=response)
            report = {
                "applied": True,
                "path": str(compressed),
                "original_bytes": video.stat().st_size,
                "output_bytes": compressed.stat().st_size,
            }
            with patch.object(
                deliver_module, "prepare_telegram_master", return_value=report
            ) as prepare:
                deliver_video(video, "test-token", "123", post=post)

        prepare.assert_called_once()
        self.assertEqual(
            post.call_args.args[0],
            "https://api.telegram.org/bottest-token/sendVideo",
        )
        self.assertEqual(post.call_args.kwargs["files"]["video"][0], "final_telegram.mp4")

    def test_telegram_413_sends_original_direct_link_without_retrying(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"small but rejected")
            post = Mock(
                side_effect=[
                    Mock(
                        status_code=413,
                        json=lambda: {
                            "ok": False,
                            "description": "Request Entity Too Large",
                        },
                    ),
                    Mock(
                        status_code=200,
                        text="https://litterbox.catbox.moe/resources/internals/files/abc123.mp4",
                    ),
                    Mock(status_code=200, json=lambda: {"ok": True}),
                ]
            )
            deliver_video(video, "test-token", "123", post=post)

        self.assertEqual(post.call_count, 3)
        self.assertEqual(post.call_args_list[0].args[0], "https://api.telegram.org/bottest-token/sendVideo")
        self.assertEqual(
            post.call_args_list[1].args[0],
            "https://litterbox.catbox.moe/resources/internals/api.php",
        )
        self.assertEqual(
            post.call_args.args[0],
            "https://api.telegram.org/bottest-token/sendMessage",
        )
        self.assertIn("Direct download", post.call_args.kwargs["data"]["text"])

    def test_public_link_uses_original_file_and_expiry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"x" * (UPLOAD_TARGET_BYTES + 1))
            post = Mock(
                side_effect=[
                    Mock(
                        status_code=200,
                        text="https://litterbox.catbox.moe/resources/internals/files/abc123.mp4",
                    ),
                    Mock(status_code=200, json=lambda: {"ok": True}),
                ]
            )
            deliver_video(video, "test-token", "123", post=post)

        upload_call = post.call_args_list[0]
        self.assertEqual(
            upload_call.args[0],
            "https://litterbox.catbox.moe/resources/internals/api.php",
        )
        self.assertEqual(upload_call.kwargs["files"]["fileToUpload"][0], "final.mp4")

    def test_public_host_rejects_files_over_its_documented_limit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "too-large.mp4"
            with video.open("wb") as file:
                file.truncate(PUBLIC_HOST_LIMIT_BYTES + 1)

            with self.assertRaisesRegex(RuntimeError, "100 MB file limit"):
                deliver_video(
                    video,
                    "test-token",
                    "123",
                    post=Mock(),
                )

    def test_uses_custom_caption_and_thumbnail_for_telegram_delivery(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"small video")
            thumbnail = Path(temp_dir) / "cover.jpg"
            thumbnail.write_bytes(bytes([255, 216]) + b"x" * 6000)
            response = Mock(status_code=200, json=lambda: {"ok": True})
            post = Mock(return_value=response)

            deliver_video(
                video,
                "test-token",
                "123",
                post=post,
                caption="A subject-specific update #MarketUpdate",
                thumbnail_path=thumbnail,
            )

        self.assertEqual(post.call_args.kwargs["data"]["caption"], "A subject-specific update #MarketUpdate")
        self.assertIn("thumbnail", post.call_args.kwargs["files"])

    def test_413_fallback_keeps_generated_caption_in_download_message(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"small but rejected")
            post = Mock(side_effect=[
                Mock(status_code=413, json=lambda: {"ok": False, "description": "Request Entity Too Large"}),
                Mock(status_code=200, text="https://litterbox.catbox.moe/resources/internals/files/abc123.mp4"),
                Mock(status_code=200, json=lambda: {"ok": True}),
            ])
            deliver_video(video, "test-token", "123", post=post, caption="A subject-specific market update")
        message = post.call_args.kwargs["data"]["text"]
        self.assertIn("A subject-specific market update", message)
        self.assertIn("Direct download", message)

    def test_returns_a_verifiable_telegram_video_receipt(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"small video")
            response = Mock(status_code=200, json=lambda: {
                "ok": True,
                "result": {
                    "message_id": 987,
                    "date": 1765000000,
                    "chat": {"id": 123},
                    "video": {
                        "file_id": "telegram-file-id",
                        "file_unique_id": "telegram-file-unique",
                    },
                },
            })
            receipt = deliver_video(video, "test-token", "123", post=Mock(return_value=response))

        self.assertTrue(receipt["confirmed"])
        self.assertEqual(receipt["method"], "telegram_video")
        self.assertEqual(receipt["telegram_message_id"], 987)
        self.assertEqual(receipt["telegram_video_file_id"], "telegram-file-id")
        self.assertEqual(receipt["telegram_chat_id"], 123)
        self.assertEqual(receipt["delivered_bytes"], len(b"small video"))

    def test_main_writes_a_confirmed_delivery_report(self):
        import json
        import sys

        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"video")
            report = Path(temp_dir) / "telegram_delivery_report.json"
            with (
                patch.dict("os.environ", {"BOT_TOKEN": "test-token", "CHAT_ID": "123"}),
                patch.object(sys, "argv", [
                    "deliver_video.py", "--video", str(video), "--report", str(report),
                ]),
                patch.object(deliver_module, "deliver_video", return_value={
                    "confirmed": True,
                    "method": "telegram_video",
                    "telegram_message_id": 456,
                }),
            ):
                deliver_module.main()

            payload = json.loads(report.read_text(encoding="utf-8"))

        self.assertTrue(payload["confirmed"])
        self.assertEqual(payload["status"], "confirmed")
        self.assertEqual(payload["telegram_message_id"], 456)
        self.assertIn("confirmed_at_utc", payload)

    def test_main_records_failed_delivery_without_claiming_success(self):
        import json
        import sys

        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"video")
            report = Path(temp_dir) / "telegram_delivery_report.json"
            with (
                patch.dict("os.environ", {"BOT_TOKEN": "test-token", "CHAT_ID": "123"}),
                patch.object(sys, "argv", [
                    "deliver_video.py", "--video", str(video), "--report", str(report),
                ]),
                patch.object(deliver_module, "deliver_video", side_effect=RuntimeError("Telegram refused delivery")),
            ):
                with self.assertRaisesRegex(RuntimeError, "refused delivery"):
                    deliver_module.main()

            payload = json.loads(report.read_text(encoding="utf-8"))

        self.assertFalse(payload["confirmed"])
        self.assertEqual(payload["status"], "failed")
        self.assertEqual(payload["error_type"], "RuntimeError")

    def test_reports_telegram_api_rejection(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"small video")
            response = Mock(
                status_code=400,
                json=lambda: {"ok": False, "description": "Chat not found"},
            )

            with self.assertRaisesRegex(RuntimeError, "Chat not found"):
                deliver_video(
                    video,
                    "test-token",
                    "123",
                    post=Mock(return_value=response),
                )


    def test_network_failure_falls_back_to_temporary_link(self):
        import requests
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "final.mp4"
            video.write_bytes(b"video after interrupted Telegram upload")
            post = Mock(side_effect=[
                requests.ConnectionError("Telegram connection interrupted"),
                Mock(status_code=200, text="https://litterbox.catbox.moe/resources/internals/files/abc123.mp4"),
                Mock(status_code=200, json=lambda: {"ok": True}),
            ])
            deliver_video(video, "test-token", "123", post=post)
        self.assertEqual(post.call_count, 3)
        self.assertEqual(
            post.call_args_list[1].args[0],
            "https://litterbox.catbox.moe/resources/internals/api.php",
        )
        self.assertEqual(post.call_args.args[0], "https://api.telegram.org/bottest-token/sendMessage")


if __name__ == "__main__":
    unittest.main()
