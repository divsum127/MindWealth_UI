"""Code-built analog table (macro_tasks 5d; Rohit 11 Jun "Analog Finder", 23 Apr spec, 15 Oct 5d).

An analog is a past fire of the SAME combo -- never a model-written comparison. Up to 5 past
episodes (shared 4-week episode rule, dated at first fire, matured 1M return), each with the combo's
leg variables on that date from ``daily_readings``, SPX 1M / 3M / 6M forward returns from
``forward_returns`` (^GSPC), and its source; plus a summary row (median 3M, worst, best, hit rate).

* CFTC before 13 Jun 2006 is shown as n/a: the TFF Fast Money / Real Money split does not exist
  earlier, and legacy COT lumps the two together (Rohit 4 Apr, 24 Aug).
* No active combo -> no analog table; the brief prints the code-built no-combo line instead.
"""

from __future__ import annotations

import statistics
from typing import Any

import pandas as pd

from src.macro_intelligence.engine.episodes import RULE_TEXT, combo_episodes

LEGS = {
    "A": ["NFCI", "HY", "WALCL", "CNH"],
    "B": ["VIX", "HY", "CFTC"],
    "C": ["WTI", "CPI", "WALCL"],
    "D": ["VXTS", "CFTC", "VIX"],
    "E": ["CAPE", "NFCI", "CFTC"],
    "F": ["CFTC"],
    "G": ["VXTS", "HY", "VIX"],
}
TFF_START = pd.Timestamp("2006-06-13")
SOURCE = "runic.db combo_fires (first fire of each episode) + forward_returns (^GSPC closes) + daily_readings"


def _leg_values(date: str, legs: list[str]) -> dict[str, Any]:
    from src.macro_intelligence.db.connection import get_connection

    out: dict[str, Any] = {}
    with get_connection() as conn:
        for v in legs:
            if v == "CFTC" and pd.Timestamp(date) < TFF_START:
                out[v] = "n/a (no TFF data before 13 Jun 2006)"
                continue
            row = conn.execute(
                "SELECT date, raw_value, unconditional_pctile FROM daily_readings WHERE var_id=? "
                "AND date <= ? ORDER BY date DESC LIMIT 1",
                (v, date),
            ).fetchone()
            if not row or row["raw_value"] is None or (pd.Timestamp(date) - pd.Timestamp(row["date"])).days > 45:
                out[v] = None
                continue
            val = float(row["raw_value"])
            if v == "CFTC":
                p = row["unconditional_pctile"]
                out[v] = f"{p:.1f}th pctile" if p is not None else f"{val:,.0f} (no full 156-week rank)"
            elif v == "HY":
                out[v] = f"{val * 100:.0f}bps" if val < 50 else f"{val:.0f}bps"
            else:
                out[v] = round(val, 3)
    return out


def _history_through() -> str | None:
    """Last date the combo detector was run over (any combo, any state) in ``combo_fires``."""
    from src.macro_intelligence.db.connection import get_connection

    with get_connection() as conn:
        row = conn.execute("SELECT MAX(date) AS d FROM combo_fires").fetchone()
    return row["d"] if row and row["d"] else None


def analog_table(combo: str | None, as_of: str | None = None, limit: int = 5) -> dict[str, Any] | None:
    """Past episodes of ``combo`` before the current one, newest first, with a summary row."""
    if not combo:
        return None
    combo = combo.upper()
    eps = combo_episodes(combo)
    cutoff = pd.Timestamp(as_of) if as_of else pd.Timestamp.today()
    past = [e for e in eps if e.get("spx_1m") is not None and pd.Timestamp(e["end"]) < cutoff - pd.Timedelta(days=28)]
    rows = []
    for e in reversed(past[-limit:]):
        rows.append({
            "date": e["start"],
            "episode_end": e["end"],
            "fire_weeks": e["fire_rows"],
            "variables": _leg_values(e["start"], LEGS.get(combo, [])),
            "spx_1m": e.get("spx_1m"),
            "spx_3m": e.get("spx_3m"),
            "spx_6m": e.get("spx_6m"),
            "spx_9m": e.get("spx_9m"),
            "spx_12m": e.get("spx_12m"),
            "source": SOURCE,
        })
    r3 = [r["spx_3m"] for r in rows if r["spx_3m"] is not None]
    bearish = combo in ("C", "D", "E")
    summary = {
        "n": len(rows),
        "median_3m": round(statistics.median(r3), 2) if r3 else None,
        "worst_3m": min(r3) if r3 else None,
        "best_3m": max(r3) if r3 else None,
        "hit_rate_3m": (round(sum((v < 0) if bearish else (v > 0) for v in r3) / len(r3), 4) if r3 else None),
        "hit_definition": "SPX down at 3M" if bearish else "SPX up at 3M",
    }
    return {
        "combo": combo,
        "rows": rows,
        "summary": summary,
        "episodes_available": len(past),
        # Rohit 16 Oct call T352: "nothing after November 2024?" -- an empty recent stretch means the
        # combo did not fire, not a gap in the data; say both dates so the table cannot be misread.
        "last_fire": eps[-1]["end"] if eps else None,
        "history_through": _history_through(),
        "rule": RULE_TEXT,
        "note": "Analogs are past fires of the same combo, from our database; none are written by the model.",
    }


# ---------------------------------------------------------------------------------------------
# Closest-conditions analogs (Rohit 29 Oct on 5d: "do the analogs identify situations such as
# single or multi variable time series relationships as originally intended? Or is it as of now
# still the One and Done analysis of what constitutes Analog combos?").
#
# The combo table above only answers "what happened after past fires of this combo". The
# original sample brief also named the closest past *setups* across variables ("closest to 2008
# in energy velocity but 2022 in valuation"). This finds those from stored data, every day,
# whether or not a combo is active: each Friday is a vector of the variables' stored
# percentiles, today's vector is compared with every matured past Friday, and the nearest dates
# from distinct episodes (26 weeks apart) are returned with the variables side by side.
# ---------------------------------------------------------------------------------------------

SIMILARITY_VARS = ["NFCI", "HY", "WALCL", "WTI", "VIX", "VXTS", "CFTC", "CURVE", "GSR", "CAPE"]
SIMILARITY_MIN_COMMON = 6
SIMILARITY_EPISODE_GAP_WEEKS = 26
SIMILARITY_SOURCE = "runic.db daily_readings (stored percentile of each variable, Fridays) + ^GSPC weekly closes"
SIMILARITY_METHOD = (
    "Each Friday is the stored percentile (0-100) of each variable, in that variable's own window. "
    "Distance = root mean square gap in percentile points over the variables both dates have "
    f"(at least {SIMILARITY_MIN_COMMON}, and no more than 2 fewer than today). Nearest dates are taken from distinct episodes "
    f"({SIMILARITY_EPISODE_GAP_WEEKS} weeks apart) whose 3-month return has matured."
)


def _friday_pctile_frame(as_of: str) -> pd.DataFrame:
    from src.macro_intelligence.db.connection import get_connection

    marks = ",".join("?" for _ in SIMILARITY_VARS)
    with get_connection() as conn:
        rows = conn.execute(
            f"SELECT date, var_id, raw_value, unconditional_pctile FROM daily_readings "
            f"WHERE var_id IN ({marks}) AND date <= ?",
            (*SIMILARITY_VARS, as_of),
        ).fetchall()
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame([dict(r) for r in rows])
    df["date"] = pd.to_datetime(df["date"])
    return df


def similar_conditions(
    as_of: str,
    spx_close: pd.Series | None,
    limit: int = 5,
) -> dict[str, Any] | None:
    """Closest past Fridays to the ``as_of`` reading across the stored variables."""
    df = _friday_pctile_frame(as_of)
    if df.empty:
        return None
    pct = df.pivot_table(index="date", columns="var_id", values="unconditional_pctile", aggfunc="last")
    raw = df.pivot_table(index="date", columns="var_id", values="raw_value", aggfunc="last")
    today_ts = pct.index.max()
    today = pct.loc[today_ts]
    fridays = pct[pct.index.weekday == 4]
    matured_cut = today_ts - pd.Timedelta(days=95)
    cands = fridays[fridays.index <= matured_cut]
    if cands.empty or today.dropna().size < SIMILARITY_MIN_COMMON:
        return None
    gaps = cands.sub(today, axis=1)
    common = gaps.notna().sum(axis=1)
    rms = (gaps.pow(2).sum(axis=1) / common.where(common > 0)).pow(0.5)
    # Fewer shared variables means a smaller distance by construction, so a date must share
    # nearly everything today has (within 2), not just the floor.
    required = max(SIMILARITY_MIN_COMMON, int(today.dropna().size) - 2)
    rms = rms[common >= required].sort_values()

    chosen: list[pd.Timestamp] = []
    for ts in rms.index:
        if all(abs((ts - c).days) > SIMILARITY_EPISODE_GAP_WEEKS * 7 for c in chosen):
            chosen.append(ts)
        if len(chosen) >= limit:
            break

    spx = None
    if spx_close is not None and not spx_close.empty:
        spx = spx_close.sort_index()

    def fwd(ts: pd.Timestamp, days: int) -> float | None:
        if spx is None:
            return None
        start = spx.loc[:ts]
        end = spx.loc[: ts + pd.Timedelta(days=days)]
        if start.empty or end.empty or end.index[-1] <= start.index[-1] or ts + pd.Timedelta(days=days) > spx.index[-1]:
            return None
        return round((float(end.iloc[-1]) / float(start.iloc[-1]) - 1) * 100, 2)

    rows = []
    for ts in chosen:
        per_var = {}
        for v in SIMILARITY_VARS:
            then_p, now_p = cands.at[ts, v] if v in cands.columns else None, today.get(v)
            if pd.isna(then_p) or now_p is None or pd.isna(now_p):
                continue
            per_var[v] = {
                "then_pctile": round(float(then_p), 1),
                "now_pctile": round(float(now_p), 1),
                "then_value": None if pd.isna(raw.at[ts, v]) else round(float(raw.at[ts, v]), 3),
                "gap": round(abs(float(then_p) - float(now_p)), 1),
            }
        ordered = sorted(per_var, key=lambda k: per_var[k]["gap"])
        rows.append({
            "date": ts.strftime("%Y-%m-%d"),
            "distance": round(float(rms[ts]), 1),
            "variables_compared": len(per_var),
            "closest_on": ordered[:3],
            "most_different_on": ordered[-2:][::-1],
            "variables": per_var,
            "spx_1m": fwd(ts, 30),
            "spx_3m": fwd(ts, 91),
            "spx_6m": fwd(ts, 182),
            "source": SIMILARITY_SOURCE,
        })
    r3 = [r["spx_3m"] for r in rows if r["spx_3m"] is not None]
    return {
        "as_of": today_ts.strftime("%Y-%m-%d"),
        "rows": rows,
        "summary": {
            "n": len(rows),
            "median_3m": round(statistics.median(r3), 2) if r3 else None,
            "worst_3m": min(r3) if r3 else None,
            "best_3m": max(r3) if r3 else None,
            "up_3m": sum(v > 0 for v in r3),
        },
        "method": SIMILARITY_METHOD,
        "note": (
            "Closest past setups across variables, whether or not a combo fired. Context only: "
            "similar readings are not a forecast, and n is small."
        ),
    }
