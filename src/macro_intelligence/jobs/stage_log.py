"""Stage logging for the nightly macro report chain (Rohit 11 Dec point 11).

"Add stage logging to the Claude report chain so we can see why it varies (one night sent
nothing)." Each stage of a run (data pull, detection, the two Claude calls, rendering, email)
appends one JSON line to ``macro_intelligence/logs/nightly_stages.jsonl`` with its start time,
duration and outcome, so a late or missing email can be traced to the stage that ate the time
or failed. Logging must never break the run: every write is best effort.
"""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[3]
STAGE_LOG = Path(os.environ.get("MACRO_STAGE_LOG", _ROOT / "macro_intelligence" / "logs" / "nightly_stages.jsonl"))

_run_id: str | None = None


def start_run(label: str = "nightly", **extra: Any) -> str:
    """Begin a run; later stages carry its id. Returns the id."""
    global _run_id
    _run_id = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}"
    _write({"stage": f"{label}:start", "status": "ok", "pid": os.getpid(), **extra})
    return _run_id


def _write(row: dict[str, Any]) -> None:
    row = {"run_id": _run_id, "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **row}
    try:
        STAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
        with STAGE_LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, default=str) + "\n")
    except OSError as exc:  # pragma: no cover - disk problems must not stop the report
        logger.warning("stage log write failed: %s", exc)
    logger.info("stage %s %s %s", row.get("stage"), row.get("status"), row.get("seconds", ""))


def mark(stage: str, status: str = "ok", **extra: Any) -> None:
    """One-off event (e.g. email result) without timing."""
    _write({"stage": stage, "status": status, **extra})


@contextmanager
def stage(name: str, **extra: Any) -> Iterator[dict[str, Any]]:
    """Time a stage. The yielded dict can take extra fields (e.g. ``info["model"] = ...``)."""
    info: dict[str, Any] = dict(extra)
    t0 = time.monotonic()
    try:
        yield info
    except Exception as exc:
        _write({"stage": name, "status": "error", "seconds": round(time.monotonic() - t0, 2),
                "error": f"{type(exc).__name__}: {exc}"[:500], **info})
        raise
    _write({"stage": name, "status": info.pop("status", "ok"),
            "seconds": round(time.monotonic() - t0, 2), **info})
