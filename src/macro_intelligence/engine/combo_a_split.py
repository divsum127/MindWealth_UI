"""Combo A scored as two separate directional fires (Rohit 15 Oct 3a.4 / 5e, 4 Jun cheat row).

A fires on 2 of 4 variables at RARE+ and can be BRAVE (easy money, bullish) or FEARFUL (tight money,
bearish). The old single number (83.3% / +6.7% at 6M, n=174) scored every weekly row as bullish and
had no source. This module scores each side on its own, collapsed into episodes, with a base rate.

Episode rule (Rohit 4 Aug "collapse consecutive weeks into episodes, dated at first fire"). His
break-length question (3a.1) is still open, so the rule used here is stated, not assumed: rows on
consecutive Fridays (gap <= 10 days) with the same side are one episode; a missed week or a change of
side starts a new episode. Everything is PROVISIONAL until Rohit signs the rule and the sample.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

import pandas as pd

from src.macro_intelligence.db.connection import get_connection
from src.macro_intelligence.engine.hit_rates import spx_base_rate

SPLIT_PATH = Path(__file__).resolve().parents[3] / "macro_intelligence" / "data" / "combo_a_split.json"
from src.macro_intelligence.engine.episodes import GAP_WEEKS

GAP_DAYS = GAP_WEEKS * 7 + 10
RULE_TEXT = (
    "Episodes: fires on the same side within 4 weeks of the previous one are one episode, dated at "
    "its first fire (shared 4-week rule, macro_tasks 3a.1); a change of side starts a new one. Side = "
    "Combo A leg vote on the stored readings of the fire date (NFCI +/-0.3, HY, WALCL, CNH directions); "
    "ties are CONTESTED and counted in neither side."
)


def _vote_for(readings: dict[str, dict[str, Any]]) -> str:
    from src.macro_intelligence.engine.combo_detector import _combo_a_direction_vote

    return _combo_a_direction_vote(readings, ["NFCI", "HY", "WALCL", "CNH"])


def _a_rows() -> pd.DataFrame:
    from src.macro_intelligence.data.hy_release import known_at_close_enabled, reading_known_at_close

    with get_connection() as conn:
        rows = conn.execute(
            """SELECT cf.combo_id, cf.date, fr.spx_3m, fr.spx_6m
               FROM combo_fires cf LEFT JOIN forward_returns fr ON cf.combo_id = fr.combo_id
               WHERE cf.runic_combo = 'A' ORDER BY cf.date"""
        ).fetchall()
        df = pd.DataFrame([dict(r) for r in rows])
        votes = []
        for d in df["date"]:
            rd = conn.execute(
                "SELECT * FROM daily_readings WHERE date = ? AND var_id IN ('NFCI','HY','WALCL','CNH')", (d,)
            ).fetchall()
            readings = {r["var_id"]: dict(r) for r in rd}
            if "HY" in readings and known_at_close_enabled("A"):
                readings["HY"] = reading_known_at_close(conn, d) or readings["HY"]
            votes.append(_vote_for(readings))
    df["side"] = votes
    df["date"] = pd.to_datetime(df["date"])
    return df


def _side_stats(df: pd.DataFrame, close: pd.Series | None, side: str, bullish: bool) -> dict[str, Any]:
    d = df[df["side"] == side].sort_values("date")
    out: dict[str, Any] = {"rows": int(len(d)), "label": "BRAVE" if bullish else "FEARFUL"}
    if d.empty:
        return {**out, "episodes": 0}
    ep_id = ((d["date"].diff().dt.days > GAP_DAYS) | d["date"].diff().isna()).cumsum()
    first = d.groupby(ep_id).first()
    out["episodes"] = int(len(first))
    out["period"] = [d["date"].min().strftime("%Y-%m-%d"), d["date"].max().strftime("%Y-%m-%d")]
    out["episode_first_dates"] = [x.strftime("%Y-%m-%d") for x in first["date"]]
    for h in ("spx_6m", "spx_3m"):
        r = first[h].dropna()
        hit = (r > 0) if bullish else (r < 0)
        res: dict[str, Any] = {"n": int(len(r))}
        if len(r):
            res.update(hit_rate=round(float(hit.mean()), 4), avg_return=round(float(r.mean()), 2),
                       median_return=round(float(r.median()), 2))
            if close is not None:
                base = spx_base_rate(close, h, bullish, d["date"].min().strftime("%Y-%m-%d"),
                                     d["date"].max().strftime("%Y-%m-%d"))
                res.update(base_rate=base.get("base_rate"), base_avg_return=base.get("base_avg_return"),
                           base_n=base.get("base_n"))
                if base.get("base_rate") is not None:
                    res["edge_pp"] = round((res["hit_rate"] - base["base_rate"]) * 100, 1)
        out[h] = res
    return out


def build_combo_a_split(close: pd.Series | None = None) -> dict[str, Any]:
    df = _a_rows()
    return {
        "status": "PROVISIONAL",
        "rule": RULE_TEXT,
        "total_rows": int(len(df)),
        "contested_rows": int((df["side"] == "CONTESTED").sum()),
        "BRAVE": _side_stats(df, close, "EASY_MONEY", True),
        "FEARFUL": _side_stats(df, close, "TIGHT_MONEY", False),
        "superseded": "Old single figure 83.3% / +6.7% (6M, n=174 weekly rows, all scored bullish) had no source.",
    }


def write_combo_a_split(close: pd.Series | None = None) -> dict[str, Any]:
    data = build_combo_a_split(close)
    SPLIT_PATH.write_text(json.dumps(data, indent=1))
    return data


def load_combo_a_split() -> dict[str, Any] | None:
    try:
        return json.loads(SPLIT_PATH.read_text())
    except (OSError, ValueError):
        return None


def split_summary_text(split: dict[str, Any] | None) -> str | None:
    """One-sentence provisional summary used in the card description and the brief."""
    if not split:
        return None

    def one(key: str) -> str:
        s = split.get(key) or {}
        h = s.get("spx_6m") or {}
        if not s.get("episodes") or h.get("hit_rate") is None:
            return f"{key}: no matured episodes"
        base = f", base rate {h['base_rate']:.0%}" if h.get("base_rate") is not None else ""
        return (f"{key} {h['hit_rate']:.0%} at 6M ({h['avg_return']:+.1f}% avg, {h['n']} matured of "
                f"{s['episodes']} episodes{base}, {s['period'][0][:4]} to {s['period'][1][:4]})")

    return f"Two sides scored separately: {one('BRAVE')}; {one('FEARFUL')}."
