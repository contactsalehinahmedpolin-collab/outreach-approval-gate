#!/usr/bin/env python3
"""Safe CSV reader/writer with file locking and one-time .bak-approvepage backups.

NEVER sends email. Only reads CSVs/logs and writes status/subject/body updates.
"""
from __future__ import annotations

import csv
import fcntl
import json
import os
import re
import shutil
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

DHAKA_TZ = ZoneInfo("Asia/Dhaka")
BRAIN = Path(os.environ.get("APPROVE_DATA_DIR", str(Path.home() / "sapphire-brain")))

DEFAULT_ENGINE_CSV = BRAIN / "engine" / "out" / "APPROVE_HERE.csv"
DEFAULT_CAMPAIGN_DIR = BRAIN / "campaign"
DEFAULT_ENGINE_OUT_DIR = BRAIN / "engine" / "out"
DEFAULT_MV_CACHE = BRAIN / "verify" / "mv_cache.json"
DEFAULT_SHANGHAI_LOG = BRAIN / "campaign" / "shanghai_gigs_log.csv"
DEFAULT_ENGINE_SENT_LOG = BRAIN / "outbox" / "sent.log"

ENGINE_SEND_LOCK = BRAIN / "engine" / "state" / "send_approved.lock"
SHANGHAI_SEND_LOCK = BRAIN / "campaign" / "logs" / "shanghai_send.lock"
APP_LOCK_DIR = BRAIN / "approve_app" / "logs" / "locks"

SHANGHAI_CSV_RE = re.compile(r"^shanghai_drafts_\d{4}-\d{2}-\d{2}\.csv$")
DAILY_CSV_RE = re.compile(r"^daily_list_\d{4}-\d{2}-\d{2}\.csv$")
LINKEDIN_CSV_RE = re.compile(r"^linkedin_approval_\d{4}-\d{2}-\d{2}\.csv$")
IMMUTABLE_STATUSES = {"sent", "sent_by_polin", "replied", "bounced", "stopped"}


def now_dhaka() -> datetime:
    return datetime.now(DHAKA_TZ)


def now_dhaka_str() -> str:
    return now_dhaka().strftime("%Y-%m-%d %H:%M:%S +06:00")


def today_dhaka_str() -> str:
    return now_dhaka().strftime("%Y-%m-%d")


def _engine_csv_path() -> Path:
    override = os.environ.get("APPROVE_ENGINE_CSV", "").strip()
    return Path(override).expanduser() if override else DEFAULT_ENGINE_CSV


def _campaign_dir() -> Path:
    override = os.environ.get("APPROVE_CAMPAIGN_DIR", "").strip()
    return Path(override).expanduser() if override else DEFAULT_CAMPAIGN_DIR


def _lock_path_for_csv(csv_path: Path) -> Path:
    resolved = csv_path.resolve()
    try:
        if resolved == DEFAULT_ENGINE_CSV.resolve():
            return ENGINE_SEND_LOCK
    except OSError:
        pass
    try:
        if resolved.parent == DEFAULT_CAMPAIGN_DIR.resolve() and SHANGHAI_CSV_RE.match(resolved.name):
            return SHANGHAI_SEND_LOCK
    except OSError:
        pass
    APP_LOCK_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", resolved.name)
    return APP_LOCK_DIR / f"{safe}.lock"


@contextmanager
def csv_lock(csv_path: Path, timeout_sec: float = 6.0):
    lock_file = _lock_path_for_csv(csv_path)
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock_file, "a+", encoding="utf-8")
    deadline = time.monotonic() + timeout_sec
    acquired = False
    try:
        while True:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timed out waiting for lock on {csv_path.name}")
                time.sleep(0.1)
        yield
    finally:
        if acquired:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        fh.close()


def discover_sources() -> list[dict]:
    """Return active CSV sources in priority order (agency + all shanghai_drafts_<date>.csv)."""
    sources: list[dict] = []
    eng = _engine_csv_path()
    if eng.is_file():
        sources.append({
            "source_id": "agency:APPROVE_HERE.csv",
            "kind": "agency",
            "label": "Agency (APPROVE_HERE.csv)",
            "path": eng,
        })
    cdir = _campaign_dir()
    if cdir.is_dir():
        daily_files = sorted(
            [p for p in cdir.iterdir() if p.is_file() and DAILY_CSV_RE.match(p.name)],
            key=lambda p: p.name,
            reverse=True,
        )
        for p in daily_files:
            sources.append({
                "source_id": f"daily:{p.name}",
                "kind": "daily",
                "label": f"Daily List ({p.name})",
                "path": p,
            })

        linkedin_files = sorted(
            [p for p in cdir.iterdir() if p.is_file() and LINKEDIN_CSV_RE.match(p.name)],
            key=lambda p: p.name,
            reverse=True,
        )
        for p in linkedin_files:
            sources.append({
                "source_id": f"linkedin:{p.name}",
                "kind": "linkedin",
                "label": f"LinkedIn ({p.name})",
                "path": p,
            })

        shanghai_files = sorted(
            [p for p in cdir.iterdir() if p.is_file() and SHANGHAI_CSV_RE.match(p.name)],
            key=lambda p: p.name,
            reverse=True,
        )
        for p in shanghai_files:
            sources.append({
                "source_id": f"shanghai:{p.name}",
                "kind": "shanghai",
                "label": f"Shanghai ({p.name})",
                "path": p,
            })
    return sources


def _load_mv_cache() -> dict[str, dict]:
    if not DEFAULT_MV_CACHE.is_file():
        return {}
    try:
        data = json.loads(DEFAULT_MV_CACHE.read_text(encoding="utf-8"))
        return {k.strip().lower(): v for k, v in data.items() if isinstance(v, dict)}
    except Exception:
        return {}


def _load_engine_enrichment() -> dict[str, dict]:
    """Read-only lookup of dm_title and mv_result from engine/out/fresh_leads_*.csv."""
    enrichment: dict[str, dict] = {}
    if not DEFAULT_ENGINE_OUT_DIR.is_dir():
        return enrichment
    for p in sorted(DEFAULT_ENGINE_OUT_DIR.glob("fresh_leads_*.csv")):
        try:
            with p.open(newline="", encoding="utf-8", errors="replace") as f:
                for row in csv.DictReader(f):
                    info = {
                        "title": (row.get("dm_title") or row.get("title") or "").strip(),
                        "mv_result": (row.get("mv_result") or row.get("verification_result") or "").strip(),
                        "mv_catch_all": (row.get("mv_catch_all") or "").strip().lower(),
                    }
                    rid = (row.get("row_id") or row.get("lead_id") or "").strip()
                    em = (row.get("email") or "").strip().lower()
                    if rid:
                        enrichment[f"id:{rid}"] = info
                    if em:
                        enrichment[f"em:{em}"] = info
        except Exception:
            continue
    return enrichment


def _split_urls(*raw_values: str) -> list[dict[str, str]]:
    """Parse labeled URL strings (supporting semicolon-separated URLs)."""
    return []


def _extract_evidence_urls(kind: str, row: dict) -> list[dict[str, str]]:
    pairs = []
    if kind == "agency":
        fields = [
            ("DM Proof", row.get("dm_proof_url", "")),
            ("Gap Evidence", row.get("gap_verified_url", "")),
            ("Hook Source", row.get("hook_source_url", "")),
        ]
    elif kind == "daily":
        fields = [
            ("Source URL", row.get("source", "")),
        ]
    elif kind == "linkedin":
        fields = [
            ("LinkedIn", row.get("linkedin_url", "")),
        ]
    else:
        fields = [
            ("Source URL", row.get("source_url", "")),
            ("Intent Evidence", row.get("intent_evidence_url", "")),
        ]
    seen = set()
    for label, raw in fields:
        if not raw:
            continue
        parts = [p.strip() for p in re.split(r"\s*;\s*|\s+\|\s+", raw) if p.strip()]
        for idx, url in enumerate(parts):
            if not (url.startswith("http://") or url.startswith("https://")):
                continue
            if url in seen:
                continue
            seen.add(url)
            tag = label if len(parts) == 1 else f"{label} {idx + 1}"
            pairs.append({"label": tag, "url": url})
    return pairs


def _infer_title_from_quote(quote: str, name: str) -> str:
    if not quote or not name:
        return ""
    m = re.search(re.escape(name) + r"\s*\(([^)]{2,60})\)", quote)
    if m:
        return m.group(1).strip()
    return ""


def _format_mv(raw_mv: str, catch_all_flag: str, mv_cache_rec: dict | None) -> dict[str, str]:
    res = (raw_mv or "").strip().lower()
    ca = catch_all_flag in {"true", "1", "yes"}
    if mv_cache_rec:
        if not res:
            res = str(mv_cache_rec.get("result") or "").strip().lower()
        if mv_cache_rec.get("catch_all"):
            ca = True
    if not res:
        return {"text": "unknown", "ok": False}
    if ca:
        return {"text": f"{res} (catch-all)", "ok": False}
    return {"text": res, "ok": res == "ok"}


def _row_identifier(kind: str, row: dict, idx: int) -> str:
    if kind == "agency":
        rid = (row.get("row_id") or "").strip()
        if rid:
            return rid
    elif kind in {"daily", "linkedin"}:
        rid = (row.get("lead_id") or row.get("row_id") or "").strip()
        if rid:
            return rid
    else:
        rid = (row.get("id") or row.get("row_id") or "").strip()
        if rid:
            return rid
    em = (row.get("email") or row.get("name") or "").strip().lower()
    return f"idx:{idx}:{em}"


def load_all_drafts() -> dict:
    """Load all drafts across discovered CSVs, plus counts and today's sent log."""
    sources = discover_sources()
    mv_cache = _load_mv_cache()
    eng_enrich = _load_engine_enrichment()

    drafts: list[dict] = []
    source_meta: list[dict] = []

    for src in sources:
        path: Path = src["path"]
        kind = src["kind"]
        sid = src["source_id"]
        src_counts = {"pending": 0, "approved": 0, "skip": 0, "sent": 0, "other": 0}
        try:
            with path.open(newline="", encoding="utf-8", errors="replace") as f:
                rows = list(csv.DictReader(f))
        except Exception as exc:
            source_meta.append({
                "source_id": sid,
                "label": src["label"],
                "filename": path.name,
                "error": str(exc),
                "counts": src_counts,
            })
            continue

        for idx, row in enumerate(rows):
            row_key = _row_identifier(kind, row, idx)
            raw_status = (row.get("status") or "pending_approval").strip().lower()
            if raw_status in {"awaiting_polin_approval", "pending_approval", "backup", ""}:
                status = "pending_approval"
            else:
                status = raw_status

            email = (row.get("email") or "").strip()
            email_l = email.lower()
            company = (row.get("company") or "").strip()

            if kind == "agency":
                lane = "agency"
                contact_name = (row.get("decision_maker") or row.get("first_name") or "").strip()
                extra = eng_enrich.get(f"id:{row_key}") or eng_enrich.get(f"em:{email_l}") or {}
                contact_title = extra.get("title") or _infer_title_from_quote(
                    row.get("dm_proof_quote", ""), contact_name
                )
                mv_info = _format_mv(
                    row.get("mv_result") or extra.get("mv_result", ""),
                    extra.get("mv_catch_all", ""),
                    mv_cache.get(email_l),
                )
                extra_meta = {
                    "country": (row.get("country") or "").strip(),
                    "score": (row.get("score") or "").strip(),
                    "batch_date": (row.get("batch_date") or "").strip(),
                    "dm_proof_quote": (row.get("dm_proof_quote") or "").strip(),
                }
                subject = row.get("subject") or ""
                body = row.get("body") or ""
            elif kind == "daily":
                lane = "daily"
                contact_name = (row.get("lead") or row.get("name") or "").strip()
                contact_title = ""
                raw_mv = (row.get("mv_status") or "").strip()
                mv_ok = "ok" in raw_mv.lower() and "catch-all" not in raw_mv.lower()
                mv_info = {"text": raw_mv or "ok (MillionVerifier)", "ok": mv_ok}
                extra_meta = {
                    "country": "US/UK/AU",
                    "score": "",
                    "batch_date": path.name.replace("daily_list_", "").replace(".csv", ""),
                    "dm_proof_quote": (row.get("release_condition") or "").strip(),
                }
                subject = row.get("subject") or ""
                body = row.get("body") or ""
            elif kind == "linkedin":
                lane = "linkedin"
                contact_name = (row.get("name") or "").strip()
                contact_title = (row.get("title") or "").strip()
                score = (row.get("score") or "").strip()
                mv_info = {"text": f"PASS {score}" if score else "PASS", "ok": True}
                extra_meta = {
                    "country": (row.get("location") or "US").strip(),
                    "score": score,
                    "batch_date": path.name.replace("linkedin_approval_", "").replace(".csv", ""),
                    "dm_proof_quote": (row.get("hook") or "").strip(),
                }
                subject = f"LinkedIn Note — {contact_name} ({company})"
                body = (row.get("connection_note") or row.get("body") or "").strip()
            else:
                raw_lane = (row.get("lane") or "").strip().lower()
                lane = raw_lane if raw_lane in {"manufacturer", "job", "gig"} else (raw_lane or "shanghai")
                contact_name = (row.get("name") or row.get("decision_maker") or "").strip()
                contact_title = (row.get("title") or "").strip()
                ca_raw = (
                    row.get("catch_all")
                    or row.get("is_catch_all")
                    or row.get("mv_catch_all")
                    or ""
                ).strip().lower()
                mv_info = _format_mv(
                    row.get("mv_result") or "",
                    ca_raw,
                    mv_cache.get(email_l),
                )
                extra_meta = {
                    "country": "CN",
                    "score": "",
                    "batch_date": path.name.replace("shanghai_drafts_", "").replace(".csv", ""),
                    "dm_proof_quote": "",
                }
                subject = row.get("subject") or ""
                body = row.get("body") or ""

            if status in {"pending_approval", "backup", ""}:
                src_counts["pending"] += 1
            elif status == "approved":
                src_counts["approved"] += 1
            elif status == "skip":
                src_counts["skip"] += 1
            elif status in {"sent", "sent_by_polin"}:
                src_counts["sent"] += 1
            else:
                src_counts["other"] += 1

            drafts.append({
                "source_id": sid,
                "source_file": path.name,
                "kind": kind,
                "row_key": row_key,
                "row_index": idx,
                "lane": lane,
                "company": company,
                "contact_name": contact_name,
                "contact_title": contact_title,
                "email": email,
                "mv_result": mv_info["text"],
                "mv_ok": mv_info["ok"],
                "evidence_urls": _extract_evidence_urls(kind, row),
                "subject": subject,
                "body": body,
                "status": status or "pending_approval",
                "approved_by": (row.get("approved_by") or "").strip(),
                "approved_at": (row.get("approved_at") or "").strip(),
                "sent_at": (row.get("sent_at") or "").strip(),
                "immutable": status in IMMUTABLE_STATUSES,
                **extra_meta,
            })

        source_meta.append({
            "source_id": sid,
            "label": src["label"],
            "filename": path.name,
            "counts": src_counts,
        })

    counts = {
        "total": len(drafts),
        "pending": sum(1 for d in drafts if d["status"] in {"pending_approval", "backup"}),
        "pending_primary": sum(1 for d in drafts if d["status"] == "pending_approval"),
        "backup": sum(1 for d in drafts if d["status"] == "backup"),
        "approved": sum(1 for d in drafts if d["status"] == "approved"),
        "skip": sum(1 for d in drafts if d["status"] == "skip"),
        "sent": sum(1 for d in drafts if d["status"] in {"sent", "sent_by_polin"}),
        "by_lane": {},
    }
    for d in drafts:
        if d["status"] in {"pending_approval", "backup"}:
            counts["by_lane"][d["lane"]] = counts["by_lane"].get(d["lane"], 0) + 1

    sent_log = load_sent_logs()
    return {
        "as_of_dhaka": now_dhaka_str(),
        "today_dhaka": today_dhaka_str(),
        "sources": source_meta,
        "counts": counts,
        "drafts": drafts,
        "sent_log": sent_log,
    }


def load_sent_logs() -> dict:
    """Read today's sent items (and recent fallback) from Shanghai + engine send logs."""
    today = today_dhaka_str()
    shanghai_today: list[dict] = []
    shanghai_recent: list[dict] = []

    if DEFAULT_SHANGHAI_LOG.is_file():
        try:
            with DEFAULT_SHANGHAI_LOG.open(newline="", encoding="utf-8", errors="replace") as f:
                for row in csv.DictReader(f):
                    st = (row.get("status") or "").strip().lower()
                    if not (st == "sent" or st.startswith("sent") or st == "sent_by_polin"):
                        continue
                    item = {
                        "channel": "shanghai",
                        "date": (row.get("date") or "").strip(),
                        "company": (row.get("company") or "").strip(),
                        "email": (row.get("email") or "").strip(),
                        "status": (row.get("status") or "").strip(),
                        "message_id": (row.get("message_id") or "").strip(),
                    }
                    shanghai_recent.append(item)
                    if item["date"] == today:
                        shanghai_today.append(item)
        except Exception:
            pass

    engine_today: list[dict] = []
    engine_recent: list[dict] = []
    if DEFAULT_ENGINE_SENT_LOG.is_file():
        try:
            lines = DEFAULT_ENGINE_SENT_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
            for line in lines:
                s = line.strip()
                if not s:
                    continue
                parts = s.split()
                ts = parts[0] if parts else ""
                rid = parts[1] if len(parts) > 1 else ""
                em_m = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", s)
                em = em_m.group(0) if em_m else ""
                mid_m = re.search(r"(msg-id=\S+|<[^>]+>)", s)
                mid = mid_m.group(1) if mid_m else ""
                item = {
                    "channel": "agency",
                    "date": ts[:10],
                    "timestamp": ts,
                    "company": rid,
                    "email": em,
                    "status": "sent",
                    "message_id": mid,
                }
                engine_recent.append(item)
                if ts.startswith(today):
                    engine_today.append(item)
        except Exception:
            pass

    return {
        "today_date": today,
        "today_total": len(shanghai_today) + len(engine_today),
        "shanghai_today": list(reversed(shanghai_today)),
        "engine_today": list(reversed(engine_today)),
        "shanghai_recent": list(reversed(shanghai_recent[-10:])),
        "engine_recent": list(reversed(engine_recent[-10:])),
    }


def _ensure_backup(csv_path: Path) -> Path:
    """Create <filename>.bak-approvepage once before the first write."""
    bak = csv_path.with_name(csv_path.name + ".bak-approvepage")
    if not bak.exists():
        shutil.copy2(csv_path, bak)
    return bak


def update_draft_row(
    source_id: str,
    row_key: str,
    action: str,
    subject: str | None = None,
    body: str | None = None,
) -> dict:
    """Apply approve / skip / edit / pending action to a single CSV row under file lock.

    NEVER triggers any email send.
    """
    if action not in {"approve", "skip", "edit", "pending"}:
        raise ValueError(f"Unsupported action: {action}")

    sources = {s["source_id"]: s for s in discover_sources()}
    if source_id not in sources:
        raise KeyError("Unknown source CSV")

    src = sources[source_id]
    path: Path = src["path"]
    kind = src["kind"]

    with csv_lock(path):
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fieldnames = list(reader.fieldnames or [])
            rows = list(reader)

        target_idx = None
        for idx, row in enumerate(rows):
            if _row_identifier(kind, row, idx) == row_key:
                target_idx = idx
                break

        if target_idx is None:
            raise KeyError("Row not found")

        row = rows[target_idx]
        cur_status = (row.get("status") or "").strip().lower()
        if cur_status in IMMUTABLE_STATUSES:
            raise PermissionError(f"Row is already '{cur_status}' and cannot be changed")

        # Ensure one-time backup before first write
        _ensure_backup(path)

        # Ensure audit columns exist when approving (or keep existing if already there)
        for col in ("status",):
            if col not in fieldnames:
                fieldnames.append(col)

        ts = now_dhaka_str()
        if action == "approve":
            for col in ("approved_by", "approved_at"):
                if col not in fieldnames:
                    fieldnames.append(col)
            row["status"] = "approved"
            row["approved_by"] = "polin_web"
            row["approved_at"] = ts
        elif action == "skip":
            row["status"] = "skip"
            if "approved_by" in fieldnames:
                row["approved_by"] = ""
            if "approved_at" in fieldnames:
                row["approved_at"] = ""
        elif action == "pending":
            row["status"] = "pending_approval"
            if "approved_by" in fieldnames:
                row["approved_by"] = ""
            if "approved_at" in fieldnames:
                row["approved_at"] = ""
        elif action == "edit":
            if subject is None or body is None:
                raise ValueError("Edit requires subject and body")
            clean_subject = subject.strip()
            clean_body = body.strip()
            if not clean_subject or not clean_body:
                raise ValueError("Subject and body cannot be empty")
            if kind == "linkedin":
                if "connection_note" in fieldnames:
                    row["connection_note"] = clean_body
                if "body" in fieldnames:
                    row["body"] = clean_body
            else:
                if "subject" in fieldnames:
                    row["subject"] = clean_subject
                if "body" in fieldnames:
                    row["body"] = clean_body
            # Edited drafts always still require explicit Approve
            if cur_status not in {"pending_approval", "backup"}:
                row["status"] = "pending_approval"
            if "approved_by" in fieldnames:
                row["approved_by"] = ""
            if "approved_at" in fieldnames:
                row["approved_at"] = ""

        # Atomic write with fsync
        tmp = path.with_name(f".{path.name}.approve.tmp.{os.getpid()}")
        with tmp.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for r in rows:
                writer.writerow(r)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

        return {
            "ok": True,
            "source_id": source_id,
            "source_file": path.name,
            "row_key": row_key,
            "status": row.get("status", ""),
            "approved_by": row.get("approved_by", ""),
            "approved_at": row.get("approved_at", ""),
            "subject": row.get("subject", ""),
            "body": row.get("body", ""),
        }
