"""Idempotent ingestion of TED notices into SQLite.

The messy-data problems this handles, each covered by a test:

- Re-runs and overlapping windows: the same notice is fetched many times.
  Upserts are keyed by publication number and a content hash, so a re-run
  changes nothing and the audit log says "unchanged".
- Late and out-of-order records: an award notice can arrive before (or
  without) the contract notice it closes. Procedures are keyed by TED's
  procedure identifier, and status is derived from every notice seen so far,
  whatever order they arrived in.
- Schema drift: TED fields come and go between notice types and versions.
  Missing expected fields are recorded per notice instead of failing the run,
  and unknown notice types are stored and flagged, never dropped silently.
- Audit trail: every ingest run has an id, and every notice decision in it is
  logged with a reason.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable

from .ted import FIELDS

OPEN_TYPES = {"cn-standard", "cn-social", "cn-desg", "pin-cfc-standard", "pin-cfc-social"}
AWARD_TYPES = {"can-standard", "can-social", "can-desg", "veat"}
CHANGE_TYPES = {"can-modif", "corr"}
# Prior information notices announce future procedures; they open nothing yet.
# pin-only and pin-rtl were found by the first live run, flagged as unknown.
INFO_TYPES = {"pin-only", "pin-rtl", "pin-buyer"}
KNOWN_TYPES = OPEN_TYPES | AWARD_TYPES | CHANGE_TYPES | INFO_TYPES
EXPECTED = ("publication-number", "notice-type", "procedure-identifier", "publication-date")

SCHEMA = """
CREATE TABLE IF NOT EXISTS notices (
    publication_number TEXT PRIMARY KEY,
    procedure_id TEXT,
    notice_type TEXT,
    notice_version INTEGER,
    published TEXT,
    deadline TEXT,
    content_hash TEXT NOT NULL,
    missing_fields TEXT NOT NULL,
    unknown_type INTEGER NOT NULL,
    raw TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS notices_procedure ON notices(procedure_id);
CREATE TABLE IF NOT EXISTS ingest_log (
    run_id TEXT NOT NULL,
    at TEXT NOT NULL,
    publication_number TEXT,
    action TEXT NOT NULL,
    reason TEXT
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def content_hash(notice: dict[str, Any]) -> str:
    clean = {k: v for k, v in notice.items() if k != "links"}
    return hashlib.sha256(json.dumps(clean, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@dataclass
class RunReport:
    run_id: str
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    rejected: int = 0
    flagged_unknown_type: int = 0
    with_missing_fields: int = 0

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


class NoticeStore:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def _log(self, run_id: str, number: str | None, action: str, reason: str | None = None) -> None:
        self.db.execute(
            "INSERT INTO ingest_log(run_id, at, publication_number, action, reason) VALUES (?,?,?,?,?)",
            (run_id, _now(), number, action, reason),
        )

    def ingest(self, notices: Iterable[dict[str, Any]], run_id: str | None = None) -> RunReport:
        report = RunReport(run_id=run_id or uuid.uuid4().hex[:12])
        with self.db:  # one transaction per run: a crash leaves the store as it was
            for notice in notices:
                self._ingest_one(notice, report)
        return report

    def _ingest_one(self, notice: dict[str, Any], report: RunReport) -> None:
        number = notice.get("publication-number")
        if not isinstance(number, str) or not number:
            report.rejected += 1
            self._log(report.run_id, None, "rejected", "no publication-number")
            return
        missing = [f for f in EXPECTED if notice.get(f) in (None, "", [])]
        ntype = notice.get("notice-type")
        unknown = ntype not in KNOWN_TYPES
        deadlines = sorted(d for d in notice.get("deadline-receipt-tender-date-lot") or [] if d)
        row = {
            "publication_number": number,
            "procedure_id": notice.get("procedure-identifier"),
            "notice_type": ntype,
            "notice_version": notice.get("notice-version"),
            "published": (notice.get("publication-date") or "")[:10] or None,
            "deadline": deadlines[0][:10] if deadlines else None,
            "content_hash": content_hash(notice),
            "missing_fields": json.dumps(missing),
            "unknown_type": int(unknown),
            "raw": json.dumps({k: v for k, v in notice.items() if k != "links"}, ensure_ascii=False),
        }
        existing = self.db.execute(
            "SELECT content_hash FROM notices WHERE publication_number = ?", (number,)
        ).fetchone()
        now = _now()
        if existing is None:
            self.db.execute(
                """INSERT INTO notices VALUES (:publication_number, :procedure_id, :notice_type, :notice_version,
                   :published, :deadline, :content_hash, :missing_fields, :unknown_type, :raw, :now, :now)""",
                {**row, "now": now},
            )
            report.inserted += 1
            action = "inserted"
        elif existing["content_hash"] == row["content_hash"]:
            self.db.execute("UPDATE notices SET last_seen = ? WHERE publication_number = ?", (now, number))
            report.unchanged += 1
            action = "unchanged"
        else:
            self.db.execute(
                """UPDATE notices SET procedure_id=:procedure_id, notice_type=:notice_type,
                   notice_version=:notice_version, published=:published, deadline=:deadline,
                   content_hash=:content_hash, missing_fields=:missing_fields, unknown_type=:unknown_type,
                   raw=:raw, last_seen=:now WHERE publication_number=:publication_number""",
                {**row, "now": now},
            )
            report.updated += 1
            action = "updated"
        reasons = []
        if missing:
            report.with_missing_fields += 1
            reasons.append("missing " + ",".join(missing))
        if unknown:
            report.flagged_unknown_type += 1
            reasons.append(f"unknown notice-type {ntype!r}")
        self._log(report.run_id, number, action, "; ".join(reasons) or None)

    def procedure_status(self, procedure_id: str) -> dict[str, Any] | None:
        """Status from every notice of a procedure, independent of arrival order."""
        rows = self.db.execute(
            "SELECT * FROM notices WHERE procedure_id = ? ORDER BY published, publication_number", (procedure_id,)
        ).fetchall()
        if not rows:
            return None
        types = {r["notice_type"] for r in rows}
        if types & AWARD_TYPES:
            status = "awarded"
        elif types & OPEN_TYPES:
            status = "open"
        else:
            status = "unknown"
        calls = [r for r in rows if r["notice_type"] in OPEN_TYPES | {"corr"}]
        deadline = next((r["deadline"] for r in reversed(calls) if r["deadline"]), None)
        return {
            "procedure_id": procedure_id,
            "status": status,
            "deadline": deadline,
            "has_contract_notice": bool(types & OPEN_TYPES),
            "notices": [r["publication_number"] for r in rows],
        }

    def open_procedures(self) -> list[dict[str, Any]]:
        ids = [r[0] for r in self.db.execute(
            "SELECT DISTINCT procedure_id FROM notices WHERE procedure_id IS NOT NULL")]
        out = [self.procedure_status(i) for i in ids]
        return [p for p in out if p and p["status"] == "open"]

    def audit(self, run_id: str) -> list[dict[str, Any]]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM ingest_log WHERE run_id = ? ORDER BY rowid", (run_id,))]


assert set(EXPECTED) <= set(FIELDS)
