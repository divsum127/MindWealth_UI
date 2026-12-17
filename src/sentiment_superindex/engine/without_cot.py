"""SSI with and without COT, for display only (Rohit 2 Dec 2026: "Ask him for the
with-and-without-COT figure").

Read from the stored ``ssi_daily`` rows, so it never re-pulls an input and cannot move the score,
the signals or the sizing. Two cuts, each ranked against its own 5-year history:

* ``without_cot``    -- the three COT inputs out, RBSA kept at its 15% of Layer 3 (8 Oct rule), so
  the composite is 0.40 L1 + 0.35 L2 + 0.0375 RBSA over 0.7875.
* ``without_layer3`` -- all of Layer 3 out (RBSA too): 0.40 L1 + 0.35 L2 over 0.75. This is the
  "about -0.37" arithmetic in his message.

Same arithmetic as ``build_superindex``: numerator uses each layer's effective weight (weight x
layer_share), denominator the nominal weight, and a suppressed layer drops out of both.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from src.sentiment_superindex.config import db_path, load_config

logger = logging.getLogger(__name__)

MIN_HISTORY = 250
_CACHE: dict[tuple[str, int, str], dict[str, Any]] = {}

_SQL = """
SELECT date, ssi_level, ssi_percentile_5y,
       json_extract(payload_json, '$.layers.layer1.score'),
       json_extract(payload_json, '$.layers.layer1.effective_weight'),
       json_extract(payload_json, '$.layers.layer1.weight'),
       json_extract(payload_json, '$.layers.layer2.score'),
       json_extract(payload_json, '$.layers.layer2.effective_weight'),
       json_extract(payload_json, '$.layers.layer2.weight'),
       json_extract(payload_json, '$.layers.layer3.weight'),
       json_extract(payload_json, '$.layers.layer3.components.rbsa_cta.norm')
FROM ssi_daily WHERE date > ? AND date <= ? ORDER BY date
"""


def _rbsa_weight() -> float:
    weights = (load_config().get("ssi_score", {}) or {}).get("layer3_input_weights", {}) or {}
    return float(weights.get("rbsa_cta", 0.15))


def _cuts(row: tuple[Any, ...], rbsa_weight: float) -> tuple[float | None, float | None]:
    """(without COT, without Layer 3) for one stored row."""
    _, _, _, s1, e1, w1, s2, e2, w2, w3, rbsa = row
    num = den = 0.0
    for score, eff, weight in ((s1, e1, w1), (s2, e2, w2)):
        if score is None or not weight:
            return None, None
        num += float(eff) * float(score)
        den += float(weight)
    no_l3 = num / den
    if rbsa is None:
        return None, no_l3
    w = float(w3) * rbsa_weight
    return (num + w * float(rbsa)) / (den + w), no_l3


def _pctile(values: list[float], today: float) -> float | None:
    if len(values) < MIN_HISTORY:
        return None
    return round(sum(v <= today for v in values) / len(values) * 100, 2)


def without_cot_figures(as_of: str | None, *, path: Path | None = None) -> dict[str, Any] | None:
    """With / without COT for the stored row ``as_of``; None when that row is not stored."""
    if not as_of:
        return None
    db = path or db_path()
    if not db.exists():
        return None
    key = (str(db), db.stat().st_mtime_ns, as_of)
    if key in _CACHE:
        return _CACHE[key]
    end = date.fromisoformat(as_of)
    try:
        start = end.replace(year=end.year - 5)
    except ValueError:  # 29 Feb
        start = end - timedelta(days=5 * 365 + 1)
    try:
        # Read-only: this must never create, migrate or lock the job's database.
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            rows = con.execute(_SQL, (start.isoformat(), as_of)).fetchall()
        finally:
            con.close()
    except sqlite3.Error as exc:
        logger.warning("without-COT figures unavailable: %s", exc)
        return None
    if not rows or rows[-1][0] != as_of:
        return None

    rbsa_weight = _rbsa_weight()
    cuts = [_cuts(r, rbsa_weight) for r in rows]
    no_cot, no_l3 = cuts[-1]
    level, pctile = rows[-1][1], rows[-1][2]

    def block(today: float | None, i: int) -> dict[str, Any]:
        hist = [c[i] for c in cuts if c[i] is not None]
        return {
            "level": round(today, 4) if today is not None else None,
            "percentile_5y": _pctile(hist, today) if today is not None else None,
            "history_days": len(hist),
        }

    out = {
        "as_of": as_of,
        "with_cot": {"level": level, "percentile_5y": pctile},
        "without_cot": block(no_cot, 0),
        "without_layer3": block(no_l3, 1),
        "cot_effect_on_level": (
            round(float(level) - no_cot, 4) if level is not None and no_cot is not None else None
        ),
        "basis": (
            "Display only; signals and sizing use the figure with COT. Without COT keeps RBSA at "
            f"{rbsa_weight:.0%} of Layer 3; without Layer 3 removes RBSA too. Each is ranked "
            "against its own rolling 5-year history."
        ),
    }
    _CACHE.clear()
    _CACHE[key] = out
    return out
