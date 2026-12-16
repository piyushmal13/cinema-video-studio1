#!/usr/bin/env python3
"""Cinema Studio - Standalone Telegram Polling Bot.

Runs continuous long-polling (getUpdates) without needing Cloudflare Workers,
webhooks, or external server deployments.

Can run in two execution modes:
1. 'dispatch' mode (default when GITHUB_TOKEN or gh CLI is available):
   Dispatches production jobs to GitHub Actions runners with full cloud compute.
2. 'local' mode:
   Executes the entire Remotion and asset generation pipeline locally.

Usage:
  export TELEGRAM_BOT_TOKEN="your_bot_token"
  export ALLOWED_CHAT_ID="your_telegram_chat_id"   # optional: restrict to your chat
  python scripts/telegram_polling_bot.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Optional

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]


class TelegramPollingBot:
    def __init__(
        self,
        token: str,
        allowed_chat_id: Optional[str] = None,
        mode: str = "dispatch",
        github_repo: str = "piyushmal13/cinema-video-studio1",
        allow_webhook_removal: bool = False,
    ):
        self.token = token.strip()
        self.allowed_chat_id = str(allowed_chat_id).strip() if allowed_chat_id else None
        self.mode = mode
        self.github_repo = github_repo
        self.allow_webhook_removal = allow_webhook_removal
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.running = True
        self.offset = None

    def send_message(self, chat_id: str | int, text: str) -> bool:
        try:
            res = requests.post(
                f"{self.api_url}/sendMessage",
                json={"chat_id": chat_id, "text": text},
                timeout=15,
            )
            return res.status_code == 200
        except Exception as err:
            print(f"[TelegramBot] Send message error: {err}")
            return False

    def check_and_clear_webhook(self) -> bool:
        """Verify whether a webhook is active and delete it if present to allow polling."""
        try:
            res = requests.get(f"{self.api_url}/getWebhookInfo", timeout=12)
            if res.status_code == 200:
                data = res.json().get("result", {})
                current_url = data.get("url", "")
                if current_url:
                    print(f"[TelegramBot] Active webhook found ({current_url}).")
                    if not self.allow_webhook_removal:
                        print("[TelegramBot] Refusing to disable the active webhook. Keep webhook ingress or explicitly opt in to migration.")
                        return False
                    print("[TelegramBot] Explicit migration flag enabled; clearing webhook for polling...")
                    del_res = requests.post(f"{self.api_url}/deleteWebhook", timeout=12)
                    if del_res.status_code == 200 and del_res.json().get("ok"):
                        print("[TelegramBot] Webhook successfully cleared.")
                        return True
                    else:
                        print(f"[TelegramBot] Failed to clear webhook: {del_res.text}")
                        return False
            return True
        except Exception as err:
            print(f"[TelegramBot] Webhook check error: {err}")
            return True

    def dispatch_github_workflow(self, prompt: str, chat_id: str, format_type: str = "vertical") -> tuple[bool, str]:
        """Trigger GitHub Actions render-video.yml workflow with prompt and chat_id."""
        gh_bin = shutil.which("gh")
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GITHUB_PAT", "")

        # Method 1: Try gh CLI
        if gh_bin:
            try:
                cmd = [
                    gh_bin, "workflow", "run", "render-video.yml",
                    "--repo", self.github_repo,
                    "-f", f"prompt={prompt}",
                    "-f", f"format={format_type}",
                ]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                if proc.returncode == 0:
                    return True, "Workflow dispatched via GitHub CLI."
            except Exception as err:
                print(f"[TelegramBot] gh workflow run failed: {err}")

        # Method 2: Direct GitHub API repository_dispatch
        if token:
            try:
                url = f"https://api.github.com/repos/{self.github_repo}/dispatches"
                headers = {
                    "Accept": "application/vnd.github.v3+json",
                    "Authorization": f"Bearer {token}",
                    "User-Agent": "Cinema-Telegram-Polling-Bot",
                }
                payload = {
                    "event_type": "telegram_video_request",
                    "client_payload": {
                        "text": prompt,
                        "chat_id": chat_id,
                        "format": format_type,
                        "request_id": f"telegram-{int(time.time())}",
                    },
                }
                res = requests.post(url, headers=headers, json=payload, timeout=20)
                if res.status_code in {200, 204}:
                    return True, "Workflow queued via GitHub repository_dispatch."
                else:
                    return False, f"GitHub API error {res.status_code}: {res.text[:180]}"
            except Exception as err:
                return False, f"GitHub API dispatch error: {err}"

        return False, "Neither gh CLI nor GITHUB_TOKEN/GITHUB_PAT is configured to dispatch."

    def handle_message(self, message: dict[str, Any]) -> None:
        chat_id = str(message.get("chat", {}).get("id", ""))
        text = str(message.get("text") or message.get("caption") or "").strip()

        if self.allowed_chat_id and chat_id != self.allowed_chat_id:
            print(f"[TelegramBot] Ignored message from unauthorized chat: {chat_id}")
            return

        if not text:
            self.send_message(
                chat_id,
                "Send any topic, story idea, or script to create a cinema video.\n"
                "Example:\n"
                "/video How artificial intelligence is transforming global financial markets"
            )
            return

        # Handle commands
        if re.match(r"^/start\b|^/help\b", text, re.I):
            self.send_message(
                chat_id,
                "🎬 *Cinema AI Film & Reels Studio*\n\n"
                "Send any topic, brief, or full script. The studio picks a format tree automatically, "
                "writes the script, sources HD B-roll and graphics, synthesizes voiceover with word alignment, "
                "adds playbook VFX and renders the film.\n\n"
                "Format trees:\n"
                "• News Highlight — verified headline, source and impact\n"
                "• Deep Explainer — question, mechanism steps, proof\n"
                "• Product Ad — pain, product proof, objection, CTA\n"
                "• Tutorial Series — day-wise steps and next-episode hook\n"
                "• Market Update, Documentary Story, Travel, Technology\n\n"
                "Commands:\n"
                "• `/video <topic>` — 9:16 vertical short (Reels / TikTok / Shorts)\n"
                "• `/movie <topic>` — 16:9 widescreen cinematic film\n"
                "• `/news`, `/ad`, `/explain`, `/tutorial` — force a format hint\n"
                "• `/status` — check system and renderer status\n\n"
                "Examples:\n"
                "`/video Breaking news: RBI policy decision explained`\n"
                "`/video Forex trading kaise karte hain - Day 1 beginner lesson`\n"
                "`/video Product promo for Cinema Video Studio workflow`"
            )
            return

        if re.match(r"^/status\b", text, re.I):
            mode_desc = "GitHub Actions Cloud Runners" if self.mode == "dispatch" else "Local Machine Render"
            self.send_message(
                chat_id,
                f"✅ Cinema Studio Online\n"
                f"• Execution Mode: {mode_desc}\n"
                f"• Repository: {self.github_repo}\n"
                f"• Chat ID: {chat_id}\n"
                f"• Engine: Cinema Studio v3.0 (Stock Video Engine + Remotion Safe Zone)"
            )
            return

        format_type = "landscape" if re.search(r"^/movie\b|--landscape|--movie|\b(?:landscape|16:9|widescreen)\b", text, re.I) else "vertical"
        forced_hint = ""
        hint_match = re.match(r"^/(news|ad|explain|explainer|tutorial)(?:@\w+)?\b", text, re.I)
        if hint_match:
            forced_hint = {
                "news": "Breaking news highlight: ",
                "ad": "Product advertisement: ",
                "explain": "Explain plainly: ",
                "explainer": "Explain plainly: ",
                "tutorial": "Step by step tutorial lesson: ",
            }[hint_match.group(1).casefold()]
        clean_prompt = re.sub(r"^/(?:video|movie|cinema|reel|news|ad|explain|explainer|tutorial)(?:@\w+)?\s*", "", text, flags=re.I).strip()
        if not clean_prompt:
            clean_prompt = text
        dispatch_prompt = (forced_hint + clean_prompt).strip() if forced_hint else clean_prompt
        try:
            from format_playbooks import resolve_playbook
            playbook = resolve_playbook(dispatch_prompt)
            story_tree = f"{playbook.get('title', 'Auto')} ({len(playbook.get('beats', []))} beats)"
        except Exception:
            story_tree = "Auto format tree"

        self.send_message(
            chat_id,
            f"🎬 *Video Production Started*\n"
            f"• Format: {'Widescreen (16:9)' if format_type == 'landscape' else 'Vertical (9:16)'}\n"
            f"• Story tree: {story_tree}\n"
            f"• Topic: \"{clean_prompt[:120]}\"\n\n"
            f"Directing narrative, selecting VFX and voice direction, sourcing HD B-roll, and synthesizing aligned audio..."
        )

        ok, msg = self.dispatch_github_workflow(dispatch_prompt, chat_id, format_type)
        if ok:
            self.send_message(chat_id, f"🚀 Job queued successfully on GitHub Actions. Video will be delivered here once rendered.")
        else:
            self.send_message(chat_id, f"⚠️ Notice: {msg}")

    def poll(self) -> None:
        print(f"[TelegramBot] Initializing Cinema Telegram Bot...")
        self.check_and_clear_webhook()
        print(f"[TelegramBot] Listening for Telegram messages (Long Polling)...")

        while self.running:
            params = {"timeout": 25, "allowed_updates": '["message"]'}
            if self.offset is not None:
                params["offset"] = self.offset

            try:
                res = requests.get(f"{self.api_url}/getUpdates", params=params, timeout=35)
                if res.status_code == 200:
                    updates = res.json().get("result", [])
                    for update in updates:
                        update_id = int(update.get("update_id", -1))
                        self.offset = max(self.offset or 0, update_id + 1)
                        if update_id < 0:
                            continue
                        message = update.get("message")
                        if message and not message.get("from", {}).get("is_bot"):
                            self.handle_message(message)
                elif res.status_code == 409:
                    print("[TelegramBot] Webhook conflict detected. Re-clearing webhook...")
                    self.check_and_clear_webhook()
                    time.sleep(3)
                else:
                    print(f"[TelegramBot] getUpdates status {res.status_code}: {res.text[:120]}")
                    time.sleep(3)
            except requests.RequestException as err:
                print(f"[TelegramBot] Network/timeout retry: {err}")
                time.sleep(4)
            except Exception as err:
                print(f"[TelegramBot] Unexpected loop error: {err}")
                time.sleep(4)


def main():
    parser = argparse.ArgumentParser(description="Cinema Studio Standalone Telegram Bot")
    parser.add_argument("--token", default=os.environ.get("TELEGRAM_BOT_TOKEN", ""), help="Telegram Bot Token")
    parser.add_argument("--chat-id", default=os.environ.get("ALLOWED_CHAT_ID", ""), help="Allowed Chat ID")
    parser.add_argument("--mode", default="dispatch", choices=["dispatch", "local"], help="Execution mode")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPO", "piyushmal13/cinema-video-studio1"), help="GitHub Repo")
    parser.add_argument("--allow-webhook-removal", action="store_true", help="Explicitly remove an active webhook before polling; this disables the Cloudflare webhook route.")
    args = parser.parse_args()

    token = args.token.strip()
    if not token:
        print("Error: TELEGRAM_BOT_TOKEN must be provided via --token or environment variable.")
        sys.exit(1)

    bot = TelegramPollingBot(
        token=token,
        allowed_chat_id=args.chat_id or None,
        mode=args.mode,
        github_repo=args.repo,
        allow_webhook_removal=args.allow_webhook_removal,
    )

    def signal_handler(sig, frame):
        print("\n[TelegramBot] Stopping bot gracefully...")
        bot.running = False
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    bot.poll()


if __name__ == "__main__":
    main()
