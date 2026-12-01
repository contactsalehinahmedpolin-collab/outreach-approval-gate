# Outreach Approval Gate

Zero-trust, human-in-the-loop approval server for autonomous AI outbound agents — built with pure Python 3 standard library (zero external dependencies).

## Security Architecture

- **Loopback-only binding**: Strictly binds to `127.0.0.1` (never exposes an open LAN port).
- **Constant-time URL token**: Requires a 32+ character path token stored at `0600` permissions; rejects all other paths with `404` + `X-Robots-Tag: noindex`.
- **Rate-limited 6-digit PIN + HMAC sessions**: Protects review sessions against brute force without leaking tokens or paths in logs.
- **Strict Separation of Duties**: This server **never sends email** — it only updates CSV approval states (`pending_approval` → `approved` / `rejected`) with atomic file locking (`fcntl`) and one-time backups.

## Quickstart

```bash
export APPROVE_DATA_DIR="./sample-data"
python3 server.py
```

### Optional Private Cloudflare Tunnel

```bash
python3 tunnel_runner.py
```

## File Overview

| File | Role |
| :--- | :--- |
| `server.py` | Threaded HTTP server, constant-time token routing, PIN auth, HMAC cookies |
| `csv_store.py` | Locked CSV reader/writer with immutable status guards (`sent`, `replied`, `bounced`) |
| `ui.py` | Mobile-friendly review & approval web UI |
| `secrets_util.py` | `0600` local secret generator & loader (never prints secrets) |
| `tunnel_runner.py` | Safe ephemeral tunnel launcher with secret redaction |

## License

MIT © Salehin Ahmed Polin
