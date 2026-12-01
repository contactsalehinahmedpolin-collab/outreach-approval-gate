#!/usr/bin/env python3
"""Private, status-only approval web server bound strictly to 127.0.0.1.

Security:
- Requires 32+ char URL path token from ~/.config/sapphire/approve_token
- Rejects all other paths / wrong tokens with 404 + X-Robots-Tag: noindex
- Requires 6-digit PIN from ~/.config/sapphire/approve_pin with rate limiting
- NEVER prints or logs the token, PIN, or raw request path
- NEVER sends email (CSV status/subject/body updates only)
"""
from __future__ import annotations

import hashlib
import hmac
import http.cookies
import json
import os
import signal
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

from csv_store import load_all_drafts, now_dhaka_str, update_draft_row  # noqa: E402
from secrets_util import load_secrets  # noqa: E402
from ui import render_app_page, render_pin_page  # noqa: E402

HOST = "127.0.0.1"
DEFAULT_PORT = 8787
SESSION_COOKIE = "sapphire_approve_sess"
SESSION_TTL_SEC = 12 * 3600
MAX_BODY_BYTES = 128 * 1024
PIN_MAX_FAILS = 8
PIN_WINDOW_SEC = 15 * 60


def safe_log(msg: str) -> None:
    """Write sanitized operational log lines. Never include tokens, PINs, or paths."""
    sys.stderr.write(f"[{now_dhaka_str()}] {msg}\n")
    sys.stderr.flush()


class RateLimiter:
    def __init__(self, max_fails: int = PIN_MAX_FAILS, window_sec: int = PIN_WINDOW_SEC):
        self._max = max_fails
        self._window = window_sec
        self._lock = threading.Lock()
        self._fails: dict[str, list[float]] = {}

    def is_blocked(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            arr = [t for t in self._fails.get(key, []) if now - t < self._window]
            self._fails[key] = arr
            return len(arr) >= self._max

    def record_fail(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            arr = [t for t in self._fails.get(key, []) if now - t < self._window]
            arr.append(now)
            self._fails[key] = arr

    def clear(self, key: str) -> None:
        with self._lock:
            self._fails.pop(key, None)


class ApproveServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address, handler_cls, secrets_dict: dict[str, str]):
        super().__init__(server_address, handler_cls)
        self.app_token: str = secrets_dict["token"]
        self.app_pin: str = secrets_dict["pin"]
        self.session_key: bytes = secrets_dict["session_key"].encode("utf-8")
        self.pin_limiter = RateLimiter()


class ApproveHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "SapphireApprove"
    sys_version = ""

    # Suppress default stdlib logging so request URLs (with token) are NEVER printed.
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def log_request(self, code="-", size="-") -> None:
        return

    def _client_ip(self) -> str:
        cf = (self.headers.get("CF-Connecting-IP") or "").strip()
        if cf:
            return cf
        xff = (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
        if xff:
            return xff
        return self.client_address[0] if self.client_address else "local"

    def _is_https(self) -> bool:
        proto = (self.headers.get("X-Forwarded-Proto") or "").lower()
        host = (self.headers.get("Host") or "").lower()
        return proto == "https" or host.endswith(".trycloudflare.com")

    def _send_headers_common(self) -> None:
        self.send_header("X-Robots-Tag", "noindex, nofollow, noarchive")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str = "text/plain; charset=utf-8",
        extra_headers: list[tuple[str, str]] | None = None,
    ) -> None:
        self.send_response(status)
        self._send_headers_common()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra_headers or []):
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_404(self) -> None:
        self._send_bytes(404, b"Not Found\n")

    def _send_json(self, status: int, obj: dict) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _send_html(self, status: int, html_str: str, extra_headers=None) -> None:
        self._send_bytes(status, html_str.encode("utf-8"), "text/html; charset=utf-8", extra_headers)

    def _parse_token_route(self) -> str | None:
        """Validate leading /<token> segment in constant time. Return subpath or None (404)."""
        parsed = urllib.parse.urlsplit(self.path)
        raw_path = parsed.path
        if not raw_path.startswith("/"):
            return None
        parts = raw_path.split("/", 2)
        # parts[0] == "", parts[1] == candidate token, parts[2] == rest (optional)
        if len(parts) < 2 or not parts[1]:
            return None
        candidate = parts[1]
        if not hmac.compare_digest(candidate, self.server.app_token):
            return None
        rest = "/" + parts[2] if len(parts) == 3 else "/"
        return rest

    def _make_session_value(self) -> str:
        exp = int(time.time()) + SESSION_TTL_SEC
        payload = f"polin:{exp}"
        sig = hmac.new(self.server.session_key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{payload}:{sig}"

    def _is_authenticated(self) -> bool:
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return False
        c = http.cookies.SimpleCookie()
        try:
            c.load(raw_cookie)
        except Exception:
            return False
        morsel = c.get(SESSION_COOKIE)
        if not morsel:
            return False
        val = morsel.value
        parts = val.split(":")
        if len(parts) != 3 or parts[0] != "polin":
            return False
        try:
            exp = int(parts[1])
        except ValueError:
            return False
        if exp < int(time.time()):
            return False
        payload = f"{parts[0]}:{parts[1]}"
        expected = hmac.new(self.server.session_key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        return hmac.compare_digest(parts[2], expected)

    def _cookie_header(self, value: str, max_age: int) -> tuple[str, str]:
        base_path = f"/{self.server.app_token}"
        flags = [
            f"{SESSION_COOKIE}={value}",
            f"Path={base_path}",
            f"Max-Age={max_age}",
            "HttpOnly",
            "SameSite=Strict",
        ]
        if self._is_https():
            flags.append("Secure")
        return ("Set-Cookie", "; ".join(flags))

    def _read_body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length < 0 or length > MAX_BODY_BYTES:
            return None
        return self.rfile.read(length) if length else b""

    def do_HEAD(self) -> None:
        sub = self._parse_token_route()
        if sub is None:
            self._send_404()
            return
        if sub in ("/", ""):
            self._send_bytes(200, b"", "text/html; charset=utf-8")
        else:
            self._send_404()

    def do_GET(self) -> None:
        sub = self._parse_token_route()
        if sub is None:
            self._send_404()
            return

        base_path = f"/{self.server.app_token}"
        if sub in ("/", ""):
            if not self._is_authenticated():
                self._send_html(200, render_pin_page(base_path))
                return
            self._send_html(200, render_app_page(base_path))
            return

        if sub == "/api/data":
            if not self._is_authenticated():
                self._send_json(401, {"error": "PIN authentication required"})
                return
            try:
                data = load_all_drafts()
                self._send_json(200, data)
            except Exception as exc:
                safe_log(f"500 api/data error={type(exc).__name__}")
                self._send_json(500, {"error": str(exc)})
            return

        self._send_404()

    def do_POST(self) -> None:
        sub = self._parse_token_route()
        if sub is None:
            self._send_404()
            return

        base_path = f"/{self.server.app_token}"

        if sub == "/auth":
            ip = self._client_ip()
            if self.server.pin_limiter.is_blocked(ip):
                safe_log("429 auth rate_limited")
                self._send_html(429, render_pin_page(base_path, "Too many PIN attempts. Wait 15 minutes."))
                return
            raw = self._read_body()
            if raw is None:
                self._send_bytes(400, b"Bad Request\n")
                return
            ct = (self.headers.get("Content-Type") or "").lower()
            pin = ""
            if "application/json" in ct:
                try:
                    pin = str((json.loads(raw.decode("utf-8")) or {}).get("pin", "")).strip()
                except Exception:
                    pin = ""
            else:
                form = urllib.parse.parse_qs(raw.decode("utf-8", errors="ignore"))
                pin = (form.get("pin") or [""])[0].strip()

            if hmac.compare_digest(pin, self.server.app_pin):
                self.server.pin_limiter.clear(ip)
                cookie_hdr = self._cookie_header(self._make_session_value(), SESSION_TTL_SEC)
                safe_log("200 auth ok")
                if "application/json" in ct:
                    self._send_bytes(
                        200,
                        json.dumps({"ok": True}).encode("utf-8"),
                        "application/json; charset=utf-8",
                        [cookie_hdr],
                    )
                else:
                    self.send_response(303)
                    self._send_headers_common()
                    self.send_header(cookie_hdr[0], cookie_hdr[1])
                    self.send_header("Location", base_path)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
            else:
                self.server.pin_limiter.record_fail(ip)
                safe_log("401 auth bad_pin")
                if "application/json" in ct:
                    self._send_json(401, {"error": "Invalid PIN"})
                else:
                    self._send_html(401, render_pin_page(base_path, "Incorrect PIN. Try again."))
            return

        if sub == "/logout":
            cookie_hdr = self._cookie_header("", 0)
            self.send_response(303)
            self._send_headers_common()
            self.send_header(cookie_hdr[0], cookie_hdr[1])
            self.send_header("Location", base_path)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if sub == "/api/action":
            if not self._is_authenticated():
                self._send_json(401, {"error": "PIN authentication required"})
                return
            if self.headers.get("X-Requested-With") != "SapphireApprove":
                self._send_json(403, {"error": "Missing CSRF header"})
                return
            raw = self._read_body()
            if raw is None:
                self._send_json(400, {"error": "Invalid body"})
                return
            try:
                req = json.loads(raw.decode("utf-8"))
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            source_id = str(req.get("source_id") or "").strip()
            row_key = str(req.get("row_key") or "").strip()
            action = str(req.get("action") or "").strip().lower()
            subject = req.get("subject")
            body = req.get("body")

            try:
                res = update_draft_row(source_id, row_key, action, subject=subject, body=body)
                safe_log(f"200 action={action} source={res['source_file']} row={row_key} status={res['status']}")
                self._send_json(200, res)
            except KeyError as exc:
                self._send_json(404, {"error": str(exc)})
            except PermissionError as exc:
                self._send_json(409, {"error": str(exc)})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except TimeoutError as exc:
                self._send_json(503, {"error": str(exc)})
            except Exception as exc:
                safe_log(f"500 action_error={type(exc).__name__}")
                self._send_json(500, {"error": "Internal server error"})
            return

        self._send_404()


def main() -> int:
    port = int(os.environ.get("APPROVE_PORT", str(DEFAULT_PORT)))
    sec = load_secrets()
    httpd = ApproveServer((HOST, port), ApproveHandler, sec)

    def _stop(signum, _frame):
        safe_log(f"received signal {signum}, shutting down")
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    safe_log(f"approve_app listening on http://{HOST}:{port} (token+PIN protected)")
    try:
        httpd.serve_forever(poll_interval=0.5)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
