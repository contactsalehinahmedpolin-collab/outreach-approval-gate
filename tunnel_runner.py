#!/usr/bin/env python3
"""Keep a Cloudflare quick tunnel alive for approve_app and re-capture its URL.

When the tunnel URL appears or changes:
1. Writes full live link (with token) + 6-digit PIN to ~/Desktop/APPROVE_LINK.txt (chmod 600)
2. Shows a macOS notification (passed via osascript stdin so token is never in argv or logs)
3. Saves ONLY the base tunnel host (no token) to logs/tunnel_url.txt

NEVER prints the token or PIN to stdout, stderr, or any log file.
"""
from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

from secrets_util import load_secrets, write_desktop_link  # noqa: E402

DHAKA_TZ = ZoneInfo("Asia/Dhaka")
PORT = int(os.environ.get("APPROVE_PORT", "8787"))
CLOUDFLARED = os.environ.get("CLOUDFLARED_BIN", "/opt/homebrew/bin/cloudflared")
LOG_DIR = APP_DIR / "logs"
TUNNEL_URL_FILE = LOG_DIR / "tunnel_url.txt"
URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def safe_log(msg: str) -> None:
    ts = datetime.now(DHAKA_TZ).strftime("%Y-%m-%d %H:%M:%S +06:00")
    sys.stderr.write(f"[{ts}] {msg}\n")
    sys.stderr.flush()


def _esc_as(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")


def notify_macos(full_url: str, pin: str) -> None:
    """Display macOS notification via osascript stdin (never exposes token in argv)."""
    script = (
        f'display notification "{_esc_as(full_url)} | PIN: {_esc_as(pin)}" '
        'with title "Sapphire Approval Page LIVE" '
        'subtitle "Saved to Desktop/APPROVE_LINK.txt"'
    )
    try:
        subprocess.run(
            ["/usr/bin/osascript", "-"],
            input=script,
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
    except Exception as exc:
        safe_log(f"macos notification non-fatal error: {type(exc).__name__}")


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    sec = load_secrets()
    token = sec["token"]
    pin = sec["pin"]

    cmd = [
        CLOUDFLARED,
        "tunnel",
        "--url",
        f"http://127.0.0.1:{PORT}",
        "--protocol",
        "http2",
        "--no-autoupdate",
    ]
    safe_log(f"starting cloudflared quick tunnel -> http://127.0.0.1:{PORT}")
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    def _forward_sig(signum, _frame):
        safe_log(f"received signal {signum}, stopping cloudflared")
        try:
            proc.terminate()
        except Exception:
            pass

    signal.signal(signal.SIGTERM, _forward_sig)
    signal.signal(signal.SIGINT, _forward_sig)

    last_base = ""
    assert proc.stdout is not None
    for raw_line in proc.stdout:
        line = raw_line.rstrip("\r\n")
        # Redact defensively (cloudflared should never emit token/pin, but guarantee it)
        clean = line.replace(token, "[REDACTED]")
        if "INF" in clean or "WRN" in clean or "ERR" in clean or "trycloudflare.com" in clean:
            safe_log(f"cf: {clean}")
        m = URL_RE.search(line)
        if m:
            base_url = m.group(0)
            if base_url != last_base:
                last_base = base_url
                TUNNEL_URL_FILE.write_text(base_url + "\n", encoding="utf-8")
                write_desktop_link(base_url)
                full_url = f"{base_url}/{token}"
                notify_macos(full_url, pin)
                safe_log(f"captured live tunnel host {base_url} (link+PIN updated in ~/Desktop/APPROVE_LINK.txt)")

    rc = proc.wait()
    safe_log(f"cloudflared exited with code {rc}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
