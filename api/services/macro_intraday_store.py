"""Storage for the 15-minute intraday macro scan (Rohit 11 Dec 2026, point 7).

  "Store every snapshot, so we can later answer questions like 'did VXTS go below 1.00 on 2 Nov?'"

This is its own SQLite file, never runic.db. Runic's ``daily_readings`` hold closes; everything in
``intraday_snapshots`` is an INTRADAY print (enforced by a CHECK) and the previous settled close sits
beside it in its own ``prior_close`` / ``prior_close_date`` columns. No engine, card, analog or test
reads this file as if it were a close.

Tables
  intraday_snapshots    one row per scan slot and variable (VIX, VIX3M, VXTS, HYG_LQD, SPX)
  intraday_leg_touches  one row per session, combo and leg met intraday: first time and value
  intraday_events       every flash (and every repeat held back by the 60-minute rule)
  intraday_close_checks HELD / FADED against the settled close, one row per session and subject

Path: ``MACRO_INTRADAY_DB``, default macro_intelligence/output/intraday_scan.db (gitignored folder).
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

_REPO = Path(__file__).resolve().parents[2]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS intraday_snapshots (
    session_date     TEXT NOT NULL,
    slot_at          TEXT NOT NULL,               -- scan slot, New York time, ISO
    var_id           TEXT NOT NULL,
    reading_type     TEXT NOT NULL DEFAULT 'INTRADAY' CHECK (reading_type = 'INTRADAY'),
    value            REAL NOT NULL,
    value_at         TEXT NOT NULL,               -- end of the 5-minute bar the value comes from
    session_low      REAL, session_low_at  TEXT,  -- so far in the cash session
    session_high     REAL, session_high_at TEXT,
    pctile           REAL,                        -- of the intraday value, same window as the close
    band             TEXT,                        -- NORMAL / RARE HIGH / EXTREME INVERTED ...
    prior_close      REAL, prior_close_date TEXT, -- last settled close, for comparison only
    source           TEXT NOT NULL,               -- SCAN | BACKFILL_5M
    created_at       TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (session_date, slot_at, var_id)
);
CREATE TABLE IF NOT EXISTS intraday_leg_touches (
    session_date     TEXT NOT NULL,
    combo            TEXT NOT NULL,
    leg              TEXT NOT NULL,
    gate             TEXT NOT NULL,
    first_at         TEXT NOT NULL, first_value TEXT,
    last_at          TEXT NOT NULL, last_value  TEXT,
    met_at_prior_close INTEGER NOT NULL,          -- 1 = already met at the last close
    PRIMARY KEY (session_date, combo, leg)
);
CREATE TABLE IF NOT EXISTS intraday_events (
    event_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    session_date TEXT NOT NULL,
    event_at     TEXT NOT NULL,
    event_key    TEXT NOT NULL,                   -- e.g. ENTER:VIX:RARE, the 60-minute dedupe key
    kind         TEXT NOT NULL,                   -- ENTER | BACK | COMBO_FULL | COMBO_BACK
    subject      TEXT NOT NULL,                   -- VIX, VXTS or COMBO:<id>
    rank         INTEGER NOT NULL,                -- band rank after the event (0 = normal)
    band         TEXT,
    value        REAL,
    text         TEXT NOT NULL,
    status       TEXT NOT NULL                    -- SENT | DRY_RUN | EMAIL_OFF | REPEAT_HELD | ERROR
);
CREATE INDEX IF NOT EXISTS idx_intraday_events_subject ON intraday_events (subject, event_at);
CREATE TABLE IF NOT EXISTS intraday_close_checks (
    session_date TEXT NOT NULL,
    subject      TEXT NOT NULL,
    verdict      TEXT NOT NULL CHECK (verdict IN ('HELD', 'FADED')),
    flashed_at   TEXT NOT NULL,
    close_value  REAL,
    line         TEXT NOT NULL,
    PRIMARY KEY (session_date, subject)
);
"""

# Events the reader has been told about. A failed send is not "told", so the next slot retries it.
TOLD = ("SENT", "DRY_RUN", "EMAIL_OFF")


def db_path() -> Path:
    return Path(os.environ.get("MACRO_INTRADAY_DB", str(_REPO / "macro_intelligence" / "output" / "intraday_scan.db")))


class IntradayStore:
    """Thin wrapper around one connection. Use ``open_store``."""

    def __init__(self, conn: sqlite3.Connection):
        conn.row_factory = sqlite3.Row
        conn.executescript(_SCHEMA)
        self.conn = conn

    # snapshots ------------------------------------------------------------------------------
    def save_snapshots(self, rows: Iterable[Mapping[str, Any]]) -> int:
        """Insert snapshot rows. A live SCAN row is never overwritten by a backfill."""
        n = 0
        for r in rows:
            verb = "INSERT OR IGNORE" if r["source"] != "SCAN" else "INSERT OR REPLACE"
            n += self.conn.execute(
                f"""{verb} INTO intraday_snapshots
                (session_date, slot_at, var_id, value, value_at, session_low, session_low_at, session_high,
                 session_high_at, pctile, band, prior_close, prior_close_date, source)
                VALUES (:session_date, :slot_at, :var_id, :value, :value_at, :session_low, :session_low_at,
                 :session_high, :session_high_at, :pctile, :band, :prior_close, :prior_close_date, :source)""",
                dict(r),
            ).rowcount
        self.conn.commit()
        return n

    def last_slot(self, session_date: str) -> str | None:
        return self.conn.execute(
            "SELECT MAX(slot_at) FROM intraday_snapshots WHERE session_date=? AND source='SCAN'", (session_date,)
        ).fetchone()[0]

    def session_range(self, var_id: str, session_date: str) -> dict[str, Any] | None:
        """Lowest and highest intraday print of one session ("did VXTS go below 1.00 on 2 Nov?")."""
        rows = self.conn.execute(
            "SELECT * FROM intraday_snapshots WHERE var_id=? AND session_date=? ORDER BY slot_at",
            (var_id, session_date),
        ).fetchall()
        if not rows:
            return None
        lo = min(rows, key=lambda r: r["session_low"])
        hi = max(rows, key=lambda r: r["session_high"])
        return {"var_id": var_id, "session_date": session_date, "reading_type": "INTRADAY", "snapshots": len(rows),
                "low": lo["session_low"], "low_at": lo["session_low_at"],
                "high": hi["session_high"], "high_at": hi["session_high_at"],
                "prior_close": rows[-1]["prior_close"], "prior_close_date": rows[-1]["prior_close_date"]}

    # leg touches ----------------------------------------------------------------------------
    def touch_leg(self, row: Mapping[str, Any]) -> None:
        self.conn.execute(
            """INSERT INTO intraday_leg_touches
            (session_date, combo, leg, gate, first_at, first_value, last_at, last_value, met_at_prior_close)
            VALUES (:session_date, :combo, :leg, :gate, :at, :value, :at, :value, :met_at_prior_close)
            ON CONFLICT(session_date, combo, leg) DO UPDATE SET last_at=excluded.last_at, last_value=excluded.last_value""",
            dict(row),
        )

    def legs_touched(self, session_date: str) -> dict[str, list[dict[str, Any]]]:
        """{combo: [touches]} for a session; this is what a card's "legs touched today" reads."""
        out: dict[str, list[dict[str, Any]]] = {}
        for r in self.conn.execute(
            "SELECT * FROM intraday_leg_touches WHERE session_date=? ORDER BY combo, first_at, leg", (session_date,)
        ):
            d = dict(r)
            d["met_at_prior_close"] = bool(d["met_at_prior_close"])
            out.setdefault(d["combo"], []).append(d)
        return out

    # events ---------------------------------------------------------------------------------
    def add_event(self, row: Mapping[str, Any]) -> None:
        self.conn.execute(
            """INSERT INTO intraday_events (session_date, event_at, event_key, kind, subject, rank, band, value, text, status)
            VALUES (:session_date, :event_at, :event_key, :kind, :subject, :rank, :band, :value, :text, :status)""",
            dict(row),
        )

    def events(self, session_date: str, *, told_only: bool = False) -> list[dict[str, Any]]:
        rows = [dict(r) for r in self.conn.execute(
            "SELECT * FROM intraday_events WHERE session_date=? ORDER BY event_id", (session_date,))]
        return [r for r in rows if r["status"] in TOLD] if told_only else rows

    def last_told(self, *, subject: str | None = None, event_key: str | None = None) -> dict[str, Any] | None:
        col, val = ("subject", subject) if subject is not None else ("event_key", event_key)
        row = self.conn.execute(
            f"SELECT * FROM intraday_events WHERE {col}=? AND status IN (?,?,?) ORDER BY event_at DESC, event_id DESC LIMIT 1",
            (val, *TOLD),
        ).fetchone()
        return dict(row) if row else None

    # close checks ---------------------------------------------------------------------------
    def save_close_checks(self, rows: Iterable[Mapping[str, Any]]) -> None:
        for r in rows:
            self.conn.execute(
                """INSERT OR REPLACE INTO intraday_close_checks (session_date, subject, verdict, flashed_at, close_value, line)
                VALUES (:session_date, :subject, :verdict, :flashed_at, :close_value, :line)""", dict(r))
        self.conn.commit()

    def close_checks(self, session_date: str) -> list[dict[str, Any]]:
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM intraday_close_checks WHERE session_date=? ORDER BY flashed_at, subject", (session_date,))]


@contextmanager
def open_store(path: Path | None = None, *, scratch: bool = False) -> Iterator[IntradayStore]:
    """Open the store. ``scratch=True`` works on a throwaway copy, so a dry run writes nothing."""
    p = Path(path or db_path())
    tmp: tempfile.TemporaryDirectory | None = None
    if scratch:
        tmp = tempfile.TemporaryDirectory(prefix="intraday_dry_")
        copy = Path(tmp.name) / "intraday_scan.db"
        if p.exists():
            src, dst = sqlite3.connect(f"file:{p}?mode=ro", uri=True), sqlite3.connect(copy)
            src.backup(dst)
            src.close()
            dst.close()
        p = copy
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p, timeout=30)
    try:
        yield IntradayStore(conn)
        conn.commit()
    finally:
        conn.close()
        if tmp is not None:
            tmp.cleanup()
