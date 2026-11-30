#!/usr/bin/env python3
"""Small offline tests for Telegram polling safety and dispatch identity."""
import unittest
from unittest.mock import Mock, patch

from scripts.telegram_polling_bot import TelegramPollingBot


class TelegramPollingBotTests(unittest.TestCase):
    def test_refuses_to_remove_active_webhook_by_default(self):
        bot = TelegramPollingBot("token")
        info = Mock(status_code=200)
        info.json.return_value = {"ok": True, "result": {"url": "https://worker.example/"}}
        with patch("scripts.telegram_polling_bot.requests.get", return_value=info), patch(
            "scripts.telegram_polling_bot.requests.post"
        ) as post:
            self.assertFalse(bot.check_and_clear_webhook())
        post.assert_not_called()

    def test_explicit_migration_can_remove_active_webhook(self):
        bot = TelegramPollingBot("token", allow_webhook_removal=True)
        info = Mock(status_code=200)
        info.json.return_value = {"ok": True, "result": {"url": "https://worker.example/"}}
        deleted = Mock(status_code=200)
        deleted.json.return_value = {"ok": True}
        with patch("scripts.telegram_polling_bot.requests.get", return_value=info), patch(
            "scripts.telegram_polling_bot.requests.post", return_value=deleted
        ) as post:
            self.assertTrue(bot.check_and_clear_webhook())
        post.assert_called_once()

    def test_group_command_mentions_are_parsed(self):
        bot = TelegramPollingBot("token")
        with patch.object(bot, "send_message", return_value=True) as send, patch.object(
            bot, "dispatch_github_workflow", return_value=(True, "queued")
        ) as dispatch:
            bot.handle_message({"chat": {"id": -123}, "text": "/movie@Ifxreelsm_bot Ocean documentary"})
        dispatch.assert_called_once_with("Ocean documentary", "-123", "landscape")
        self.assertGreaterEqual(send.call_count, 2)


if __name__ == "__main__":
    unittest.main()
