#!/usr/bin/env python3
"""Rohit 30 Nov 2026, DECISION 6 -- Combo F reads only the COT report public at that week's close.

Re-derives Combo F's entry fires and episodes on two CFTC read rules and compares both with the
stored ``combo_fires`` F rows (runic.db opened read-only):

  CURRENT  what the engine does today: the latest report whose *position date* (Tuesday) is on or
           before the Friday-labelled week (pull_all._reading_for_var: ``s.loc[:as_of_ts]``).
  PUBLIC   the latest report whose *release* (15:30 ET) is on or before the week's last close
           (16:00 ET on the last trading day of the W-FRI week).

Release model (CFTC Release Schedule page, checked 3 Dec 2026): reports are released Friday 15:30 ET
with Tuesday's positions; a federal holiday on Wed/Thu/Fri of the release week (or a Tuesday holiday
that moves the position date to Monday) delays release to the next business day (Monday). Checked
against the published 2026 schedule (Jan 5*, Jun 22*, Jul 6*, Nov 16*, Nov 30*, Dec 28*; Monday
holidays not delayed): all match. Government shutdowns (Oct 2013, Dec 2018-Jan 2019, Oct-Nov 2025)
delayed releases by weeks; their exact catch-up dates are not modelled, so any F decision week inside
those windows is listed separately.

F entry gate (combo_detector.py:266-292): SPX weekly close above its 50-week MA, the prior week below,
weekly gain >= +3%, CFTC Fast Money net/OI 3-year rank <= 50. Episodes: episodes.collapse() with the
4-week gap and the F 26-week window. Hit rate: 6M (26 Fridays) SPX up on the episode first fire,
CONFIG combo_hit_rates.F (primary spx_6m, secondary spx_3m). Base: every Friday in the same sample.

    .venv/bin/python docs/ssi_validation/rohit_30nov_runic/vxts_cot/decision6_f_cot_public.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from src.macro_intelligence.config import load_config  # noqa: E402
from src.macro_intelligence.data.cftc_pull import fetch_cftc_net_oi  # noqa: E402
from src.macro_intelligence.engine.episodes import F_WINDOW_WEEKS, GAP_WEEKS, collapse  # noqa: E402
from src.macro_intelligence.engine.percentiles import compute_unconditional_pctile  # noqa: E402

RES = HERE / "results"
DB = ROOT / "macro_intelligence" / "data" / "runic.db"
SHUTDOWNS = [("2013-09-24", "2013-11-15"), ("2018-12-18", "2019-03-08"), ("2025-09-23", "2026-01-23")]
HOLIDAYS = set(USFederalHolidayCalendar().holidays("2006-01-01", "2027-12-31").date)


def release_date(pos: pd.Timestamp) -> pd.Timestamp:
    """Model release date for a report with position date ``pos`` (normally Tuesday)."""
    fri = pos + pd.Timedelta(days=(4 - pos.weekday()) % 7)
    days = pd.date_range(pos + pd.Timedelta(days=1), fri)
    if any(d.date() in HOLIDAYS for d in days):
        nxt = fri + pd.Timedelta(days=3)
        while nxt.date() in HOLIDAYS:
            nxt += pd.Timedelta(days=1)
        return nxt
    return fri


def in_shutdown(ts: pd.Timestamp) -> bool:
    return any(pd.Timestamp(a) <= ts <= pd.Timestamp(b) for a, b in SHUTDOWNS)


def check_2026_schedule() -> dict:
    published = ["2026-01-05", "2026-01-09", "2026-01-16", "2026-01-23", "2026-01-30", "2026-02-06", "2026-02-13",
                 "2026-02-20", "2026-02-27", "2026-03-06", "2026-03-13", "2026-03-20", "2026-03-27", "2026-04-03",
                 "2026-04-10", "2026-04-17", "2026-04-24", "2026-05-01", "2026-05-08", "2026-05-15", "2026-05-22",
                 "2026-05-29", "2026-06-05", "2026-06-12", "2026-06-22", "2026-06-26", "2026-07-06", "2026-07-10",
                 "2026-07-17", "2026-07-24", "2026-07-31", "2026-08-07", "2026-08-14", "2026-08-21", "2026-08-28",
                 "2026-09-04", "2026-09-11", "2026-09-18", "2026-09-25", "2026-10-02", "2026-10-09", "2026-10-16",
                 "2026-10-23", "2026-10-30", "2026-11-06", "2026-11-16", "2026-11-20", "2026-11-30", "2026-12-04",
                 "2026-12-11", "2026-12-18", "2026-12-28"]
    tuesdays = pd.date_range("2025-12-30", "2026-12-22", freq="W-TUE")
    model = [release_date(t).date().isoformat() for t in tuesdays]
    miss = sorted(set(model) ^ set(published))
    return {"published_2026": len(published), "modelled": len(model), "mismatches": miss}


def main() -> None:
    cfg = load_config()
    var_cfg = next(v for v in cfg["variables"] if v["id"] == "CFTC")
    f_cfg = cfg.get("named_combos", {}).get("F", {})
    gain_min = float(f_cfg.get("spx_50wma_reclaim_weekly_pct", 3.0))
    cftc_max = float(f_cfg.get("cftc_max_pctile", 50))

    ratio = fetch_cftc_net_oi(2006).sort_index()
    rel = pd.Series([release_date(t) for t in ratio.index], index=ratio.index)

    spx_d = pd.read_csv(HERE / "data" / "spx_daily.csv", index_col=0, parse_dates=True)["spx"]
    last_day = spx_d.groupby(pd.Grouper(freq="W-FRI")).apply(lambda s: s.index.max()).dropna()
    weekly = spx_d.resample("W-FRI").last().dropna()
    wk = pd.DataFrame({"close": weekly, "wma50": weekly.rolling(50).mean()})
    wk["above"] = wk["close"] > wk["wma50"]
    wk["gain"] = wk["close"].pct_change() * 100
    wk["last_session"] = last_day.reindex(wk.index)
    wk["r3m"] = (wk["close"].shift(-13) / wk["close"] - 1) * 100
    wk["r6m"] = (wk["close"].shift(-26) / wk["close"] - 1) * 100

    def cur_read(fri: pd.Timestamp):
        h = ratio.loc[:fri]
        if h.empty:
            return None, None, None
        return h.index[-1], compute_unconditional_pctile(ratio, var_cfg, fri), rel[h.index[-1]]

    def pub_read(fri: pd.Timestamp, last_session: pd.Timestamp):
        ok = rel[rel <= last_session].index
        if len(ok) == 0:
            return None, None, None
        sub = ratio.loc[: ok[-1]]
        return ok[-1], compute_unconditional_pctile(sub, var_cfg, fri), rel[ok[-1]]

    rows = []
    for i in range(51, len(wk)):
        fri, prev = wk.index[i], wk.iloc[i - 1]
        r = wk.iloc[i]
        if fri < pd.Timestamp("2007-01-01") or pd.isna(r["wma50"]):
            continue
        reclaim = bool(r["above"] and not prev["above"] and r["gain"] >= gain_min)
        if not reclaim:
            continue
        c_pos, c_pct, c_rel = cur_read(fri)
        p_pos, p_pct, p_rel = pub_read(fri, r["last_session"])
        rows.append({
            "week": fri.date().isoformat(), "last_session": r["last_session"].date().isoformat(),
            "weekly_gain_pct": round(float(r["gain"]), 2),
            "current_report": c_pos.date().isoformat() if c_pos is not None else None,
            "current_report_release": c_rel.date().isoformat() if c_rel is not None else None,
            "current_pctile_3y": None if c_pct is None else round(c_pct, 1),
            "public_report": p_pos.date().isoformat() if p_pos is not None else None,
            "public_report_release": p_rel.date().isoformat() if p_rel is not None else None,
            "public_pctile_3y": None if p_pct is None else round(p_pct, 1),
            "report_differs": c_pos != p_pos,
            "fires_current": c_pct is not None and c_pct <= cftc_max,
            "fires_public": p_pct is not None and p_pct <= cftc_max,
            "in_shutdown_window": in_shutdown(fri),
            "spx_3m": None if pd.isna(r["r3m"]) else round(float(r["r3m"]), 2),
            "spx_6m": None if pd.isna(r["r6m"]) else round(float(r["r6m"]), 2),
        })
    cand = pd.DataFrame(rows)
    cand.to_csv(RES / "decision6_f_reclaim_weeks.csv", index=False)

    # Stored F rows (read-only)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    stored = pd.read_sql(
        """SELECT cf.date, cf.status, cf.duration_weeks, fr.spx_3m, fr.spx_6m FROM combo_fires cf
           LEFT JOIN forward_returns fr ON cf.combo_id = fr.combo_id
           WHERE cf.runic_combo='F' AND cf.status IN ('ACTIVE','CONFIRMED','CONFIRMED_3_OF_3','ESCALATION_ALERT')
           ORDER BY cf.date""", con)
    stored_cftc = pd.read_sql("SELECT date, unconditional_pctile, meta_json FROM daily_readings WHERE var_id='CFTC'", con)
    stored["date"] = pd.to_datetime(stored["date"])
    stored = stored.drop_duplicates("date")
    stored_eps = collapse(list(stored["date"]), GAP_WEEKS, F_WINDOW_WEEKS)
    stored_first = [g[0] for g in stored_eps]
    stored_entries = sorted(set(stored.loc[stored["duration_weeks"] == 1, "date"]))

    def episodes_for(col: str) -> list[pd.Timestamp]:
        dates = [pd.Timestamp(w) for w in cand.loc[cand[col], "week"]]
        return [g[0] for g in collapse(dates, GAP_WEEKS, F_WINDOW_WEEKS)]

    cur_eps, pub_eps = episodes_for("fires_current"), episodes_for("fires_public")

    def stats(first: list[pd.Timestamp], label: str) -> dict:
        out = {"rule": label, "episodes": len(first), "first_fires": [d.date().isoformat() for d in first]}
        for hz, col, wks in (("6M", "r6m", 26), ("3M", "r3m", 13)):
            vals = [wk.loc[d, col] for d in first if d in wk.index and not pd.isna(wk.loc[d, col])]
            hits = int(sum(v > 0 for v in vals))
            if not vals:
                continue
            s0, s1 = first[0], [d for d in first if d in wk.index and not pd.isna(wk.loc[d, col])][-1]
            base_s = wk.loc[s0:s1, col].dropna()
            base = float((base_s > 0).mean())
            p = binomtest(hits, len(vals), base, alternative="greater").pvalue
            out[f"spx_up_{hz}"] = {"n_graded": len(vals), "hits": hits, "hit_rate": round(hits / len(vals), 4),
                                   "base_rate": round(base, 4), "edge_pp": round((hits / len(vals) - base) * 100, 1),
                                   "p_value": round(float(p), 4), "avg_return": round(float(np.mean(vals)), 2),
                                   "sample": [s0.date().isoformat(), s1.date().isoformat()],
                                   "low_n": len(vals) < 8}
        return out

    stored_stats = stats(stored_first, "stored combo_fires table")
    cur_stats = stats(cur_eps, "CURRENT read rule, replayed")
    pub_stats = stats(pub_eps, "PUBLIC-at-close rule (Rohit 12 Nov / 30 Nov decision 6)")
    # Same, restricted to the stored table's span (from July 2010), so the 2009 fire the stored
    # backfill never wrote does not colour the rule's effect.
    pub_from_2010 = stats([d for d in pub_eps if d >= stored_first[0]], "PUBLIC rule, from stored table start (2010-07-23)")

    s_set = {d.date().isoformat() for d in stored_first}
    c_set = {d.date().isoformat() for d in cur_eps}
    p_set = {d.date().isoformat() for d in pub_eps}
    stored_entry_set = {d.date().isoformat() for d in stored_entries}
    flips = cand[cand["fires_current"] != cand["fires_public"]]

    # Does the stored daily_readings CFTC rank on F entry dates match the CURRENT replay? (attribution)
    sc = stored_cftc.set_index("date")
    attrib = []
    for _, r in cand.iterrows():
        st = sc["unconditional_pctile"].get(r["week"])
        attrib.append({"week": r["week"], "stored_daily_readings_pctile": None if st is None or pd.isna(st) else round(float(st), 1),
                       "replay_current_pctile": r["current_pctile_3y"], "public_pctile": r["public_pctile_3y"]})
    pd.DataFrame(attrib).to_csv(RES / "decision6_f_pctile_attribution.csv", index=False)

    april = cand[cand["week"].str.startswith("2026-04")].to_dict("records")
    out = {
        "release_model_check_2026": check_2026_schedule(),
        "reclaim_weeks_tested": len(cand),
        "reclaim_weeks_where_report_differs": int(cand["report_differs"].sum()),
        "reclaim_weeks_where_decision_flips": flips[["week", "current_report", "current_pctile_3y", "public_report",
                                                     "public_pctile_3y", "fires_current", "fires_public"]].to_dict("records"),
        "reclaim_weeks_in_shutdown_windows": cand.loc[cand["in_shutdown_window"], "week"].tolist(),
        "stored": stored_stats, "current_replay": cur_stats, "public_rule": pub_stats, "public_rule_from_2010": pub_from_2010,
        "stored_entry_rows_duration1": sorted(stored_entry_set),
        "vs_stored": {"added": sorted(p_set - s_set), "removed": sorted(s_set - p_set)},
        "vs_current_replay": {"added": sorted(p_set - c_set), "removed": sorted(c_set - p_set)},
        "current_replay_vs_stored": {"in_replay_not_stored": sorted(c_set - s_set), "in_stored_not_replay": sorted(s_set - c_set)},
        "april_2026": april,
        "stored_last_f_row": stored["date"].max().date().isoformat(),
    }
    (RES / "decision6_f_results.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({k: v for k, v in out.items() if k not in ("stored", "current_replay", "public_rule", "public_rule_from_2010")}, indent=2, default=str))
    for s in (stored_stats, cur_stats, pub_stats, pub_from_2010):
        print(s["rule"], s["episodes"], s.get("spx_up_6M"), s.get("spx_up_3M"))
    print(cand.to_string())


if __name__ == "__main__":
    main()
