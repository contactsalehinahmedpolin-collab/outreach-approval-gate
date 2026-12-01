#!/usr/bin/env python3
"""Secret initialization and loading for Sapphire Approval App.

Stores secrets with mode 0600 inside ~/.config/sapphire/.
NEVER prints or logs secret values.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "sapphire"
TOKEN_FILE = CONFIG_DIR / "approve_token"
PIN_FILE = CONFIG_DIR / "approve_pin"
SESSION_KEY_FILE = CONFIG_DIR / "approve_session_secret"


def _write_secret_600(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, (value.strip() + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    os.chmod(path, 0o600)


def _ensure_secret(path: Path, generator, min_len: int = 1) -> str:
    if path.is_file():
        val = path.read_text(encoding="utf-8").strip()
        if len(val) >= min_len:
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
            return val
    val = generator()
    _write_secret_600(path, val)
    return val


def load_secrets() -> dict[str, str]:
    """Return dict with keys: token, pin, session_key (creating them if absent)."""
    token = _ensure_secret(TOKEN_FILE, lambda: secrets.token_urlsafe(32), min_len=32)
    pin = _ensure_secret(PIN_FILE, lambda: f"{secrets.randbelow(1000000):06d}", min_len=6)
    session_key = _ensure_secret(SESSION_KEY_FILE, lambda: secrets.token_hex(32), min_len=32)
    return {"token": token, "pin": pin, "session_key": session_key}


def write_desktop_link(tunnel_base_url: str) -> Path:
    """Atomically write ~/Desktop/APPROVE_LINK.txt (chmod 600) with live link and PIN."""
    sec = load_secrets()
    base = tunnel_base_url.rstrip("/")
    full_url = f"{base}/{sec['token']}"
    out_path = Path.home() / "Desktop" / "APPROVE_LINK.txt"
    content = (
        "SAPPHIRE PRIVATE APPROVAL PAGE (Phone + Mac)\n"
        "Status-only: Approve/Skip/Edit updates CSVs only. NEVER sends email.\n"
        "\n"
        f"LIVE LINK: {full_url}\n"
        f"6-DIGIT PIN: {sec['pin']}\n"
    )
    tmp = out_path.with_name(f".{out_path.name}.tmp.{os.getpid()}")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, content.encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, out_path)
    os.chmod(out_path, 0o600)
    return out_path
