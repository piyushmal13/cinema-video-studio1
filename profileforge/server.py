#!/usr/bin/env python3
"""ProfileForge HTTP server: JSON API + static single-page UI.

Run:
    python3 -m profileforge.server --host 0.0.0.0 --port 8765
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from . import engine
from .config import STATIC_DIR, VERSION, Settings

MAX_BODY = 2_000_000
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}


class Handler(BaseHTTPRequestHandler):
    settings: Settings
    server_version = "ProfileForge/" + VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        sys.stderr.write("profileforge: " + format % args + "\n")

    # ---- response helpers ----
    def _send(self, status: int, body: bytes | str = b"", content_type: str = "application/json; charset=utf-8", extra: dict[str, str] | None = None) -> None:
        payload = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if payload and self.command != "HEAD":
            self.wfile.write(payload)

    def _json(self, status: int, payload: object) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False), extra={"Cache-Control": "no-store"})

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"error": message})

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if length < 0 or length > MAX_BODY:
            raise ValueError("Request body is too large (limit 2 MB).")
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")
        return data

    def _handle(self, callback) -> None:
        try:
            callback()
        except engine.NotFoundError as exc:
            self._error(404, str(exc))
        except engine.InvalidStateError as exc:
            self._error(409, str(exc))
        except ValueError as exc:
            self._error(400, str(exc))
        except Exception:
            traceback.print_exc()
            self._error(500, "Internal server error.")

    # ---- static and images ----
    def _static(self, name: str) -> None:
        base = STATIC_DIR.resolve()
        target = (base / unquote(name)).resolve()
        try:
            target.relative_to(base)
        except ValueError:
            self._error(404, "Not found.")
            return
        if not target.is_file():
            self._error(404, "Not found.")
            return
        self._send(200, target.read_bytes(), CONTENT_TYPES.get(target.suffix, "application/octet-stream"), extra={"Cache-Control": "no-cache"})

    def _image(self, name: str) -> None:
        name = unquote(name)
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.(svg|png)", name):
            self._error(404, "Image not found.")
            return
        target = (self.settings.images_dir / name).resolve()
        try:
            target.relative_to(self.settings.images_dir.resolve())
        except ValueError:
            self._error(404, "Image not found.")
            return
        if not target.is_file():
            self._error(404, "Image not found.")
            return
        self._send(200, target.read_bytes(), CONTENT_TYPES.get(target.suffix, "application/octet-stream"), extra={"Cache-Control": "public, max-age=3600"})

    # ---- routes ----
    def do_GET(self) -> None:  # noqa: N802
        self._handle(self._route_get)

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle(self._route_get)

    def _route_get(self) -> None:
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._static("index.html")
            return
        if path.startswith("/static/"):
            self._static(path[len("/static/") :])
            return
        if path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
            return
        if path == "/api/health":
            self._json(200, engine.health(self.settings))
            return
        if path == "/api/demo":
            self._json(200, engine.get_demo(self.settings))
            return
        if path == "/api/profiles":
            self._json(200, {"profiles": engine.list_profiles(self.settings)})
            return
        match = re.fullmatch(r"/api/profiles/([A-Za-z0-9_-]+)", path)
        if match:
            self._json(200, engine.get_bundle(self.settings, match.group(1)))
            return
        match = re.fullmatch(r"/api/images/([A-Za-z0-9_.-]+)", path)
        if match:
            self._image(match.group(1))
            return
        self._error(404, "Not found.")

    def do_POST(self) -> None:  # noqa: N802
        self._handle(self._route_post)

    def _route_post(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/profiles":
            payload = self._read_json()
            self._json(200, engine.create_profile_and_run(self.settings, payload))
            return
        match = re.fullmatch(r"/api/profiles/([A-Za-z0-9_-]+)/run", path)
        if match:
            self._read_json()
            self._json(200, engine.run_pipeline(self.settings, match.group(1)))
            return
        match = re.fullmatch(r"/api/posts/([A-Za-z0-9_-]+)/(approve|reject|edit|publish)", path)
        if match:
            post_id, action = match.groups()
            payload = self._read_json()
            if action == "approve":
                self._json(200, {"bundle": engine.approve_post(self.settings, post_id)})
            elif action == "reject":
                self._json(200, {"bundle": engine.reject_post(self.settings, post_id, str(payload.get("reason") or ""))})
            elif action == "edit":
                self._json(
                    200,
                    {"bundle": engine.edit_post(
                        self.settings, post_id,
                        hook=payload.get("hook"), body=payload.get("body"), hashtags=payload.get("hashtags"),
                    )},
                )
            else:
                self._json(200, engine.publish_post(self.settings, post_id))
            return
        self._error(404, "Not found.")


def create_server(settings: Settings, host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    engine.health(settings)

    class BoundHandler(Handler):
        pass

    BoundHandler.settings = settings
    server = ThreadingHTTPServer((host, port), BoundHandler)
    server.daemon_threads = True
    return server


def main() -> int:
    parser = argparse.ArgumentParser(description="ProfileForge — LinkedIn Authority Engine")
    parser.add_argument("--host", default=os.environ.get("PROFILEFORGE_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PROFILEFORGE_PORT", "8765")))
    parser.add_argument("--data-dir", default=None)
    args = parser.parse_args()
    settings = Settings.from_env(args.data_dir)
    server = create_server(settings, args.host, args.port)
    mode = "LLM + deterministic" if settings.llm_configured else "local deterministic"
    publisher_mode = "LinkedIn API" if settings.publisher_configured else "manual export"
    print(f"ProfileForge {VERSION}")
    print(f"  Engine:    {mode}")
    print(f"  Publisher: {publisher_mode}")
    print(f"  Data:      {settings.data_dir}")
    print(f"  UI:        http://{'localhost' if args.host in ('0.0.0.0', '127.0.0.1') else args.host}:{args.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping ProfileForge.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
