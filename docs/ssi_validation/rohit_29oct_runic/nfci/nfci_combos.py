"""Recommended NFCI rule: detail tables, plus Combo E and Combo A with old vs proposed NFCI leg.

Read-only. Needs results/nfci_weekly_panel.csv from nfci_study.py.
runic.db is opened with mode=ro. combo_detector helpers are imported only for the pure
_is_rare_or_extreme / _combo_a_direction_vote functions (no DB writes, no config edits).
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
from src.macro_intelligence.engine.episodes import collapse  # noqa: E402
from src.macro_intelligence.engine.combo_detector import (  # noqa: E402
    _combo_a_direction_vote, _is_rare_or_extreme)
from nfci_study import SUBPERIODS, base_rates, load_spx  # noqa: E402

RES = HERE / "results"
DB = REPO / "macro_intelligence" / "data" / "runic.db"

# ------------------------------------------------------------------ recommended rule (from the grid)
REC = {
    "window": "full history since 1973-01-01 (expanding, point in time)",
    "easy_rare_pctile_max": 15, "easy_extreme_pctile_max": 5,
    "tight_rare_pctile_min": 85, "tight_extreme_pctile_min": 95,
    "tight_rare_d4_min": 0.075, "tight_extreme_d4_min": 0.15,
    "easy_change_gate": None,
    "logic": "EASY = level only; TIGHT = level OR 4-week tightening",
}


def classify(p_full: float, d4: float) -> tuple[str, str | None]:
    if np.isnan(p_full):
        return "NORMAL", None
    d4 = 0.0 if d4 is None or np.isnan(d4) else d4
    if p_full >= REC["tight_extreme_pctile_min"] or d4 >= REC["tight_extreme_d4_min"]:
        return "EXTREME", "UP"
    if p_full >= REC["tight_rare_pctile_min"] or d4 >= REC["tight_rare_d4_min"]:
        return "RARE", "UP"
    if p_full <= REC["easy_extreme_pctile_max"]:
        return "EXTREME", "DOWN"
    if p_full <= REC["easy_rare_pctile_max"]:
        return "RARE", "DOWN"
    return "NORMAL", None


def ro():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def fwd_from(dates, spx, horizons=(("1M", 21), ("3M", 63), ("6M", 126), ("12M", 252)), lag_days=0):
    out = {}
    for d in dates:
        i = spx.index.searchsorted(d + pd.Timedelta(days=lag_days))
        out[d] = {k: (spx.iloc[i + h] / spx.iloc[i] - 1) * 100 if i + h < len(spx) else np.nan
                  for k, h in horizons}
    return pd.DataFrame.from_dict(out, orient="index")


def grade(first: pd.DatetimeIndex, fr: pd.DataFrame, base_df: pd.DataFrame, bull: bool, hs) -> dict:
    out = {"episodes": len(first)}
    base = base_rates(base_df) if len(base_df) else None
    for h in hs:
        r = fr.loc[first, h].dropna() if len(first) else pd.Series(dtype=float)
        hit = float(((r > 0) if bull else (r < 0)).mean()) if len(r) else np.nan
        b = base[h]["hit_bull" if bull else "hit_bear"] if base else np.nan
        out[h] = {"n": int(len(r)), "hit": None if np.isnan(hit) else round(hit * 100, 1),
                  "base_hit": round(b * 100, 1), "edge_pp": None if np.isnan(hit) else round((hit - b) * 100, 1),
                  "mean": round(float(r.mean()), 2) if len(r) else None,
                  "median": round(float(r.median()), 2) if len(r) else None,
                  "base_mean": round(base[h]["mean"], 2)}
    return out


# ------------------------------------------------------------------ 1. recommended rule detail
def rule_detail(panel: pd.DataFrame) -> dict:
    cls = [classify(p, d) for p, d in zip(panel.p_full, panel.d4)]
    panel = panel.assign(tier=[c[0] for c in cls], dirn=[c[1] for c in cls])
    out = {}
    for lbl, (a, b) in {"1990-2026 (graded)": ("1990-01-01", "2026-12-31"),
                        "1980-1989 (pre-sample check)": ("1980-01-01", "1989-12-31"),
                        **SUBPERIODS}.items():
        seg = panel.loc[a:b]
        ev = seg.dropna(subset=["6M"])
        row = {}
        for side, dirn, bull in (("easy", "DOWN", True), ("tight", "UP", False)):
            for tier_set, name in ((("RARE", "EXTREME"), "RARE+"), (("EXTREME",), "EXTREME")):
                on = (seg.dirn == dirn) & seg.tier.isin(tier_set)
                eps = collapse(list(seg.index[on]))
                first = pd.DatetimeIndex([e[0] for e in eps])
                g = grade(first, ev, ev, bull, ["1M", "3M", "6M"])
                g["share_on_pct"] = round(float(on.mean()) * 100, 1)
                g["first_dates"] = [d.strftime("%Y-%m-%d") for d in first]
                row[f"{side}_{name}"] = g
        out[lbl] = row
    last3 = panel.loc[panel.index[-1] - pd.DateOffset(years=3):]
    out["last_3y_share_on_pct"] = {
        "easy_RARE+": round(float(((last3.dirn == "DOWN")).mean()) * 100, 1),
        "tight_RARE+": round(float(((last3.dirn == "UP")).mean()) * 100, 1)}
    # old live rule for comparison (pctile only, 20/80, 5/95 on full)
    old_on_easy = panel.loc["1990":].p_full <= 20
    old_on_tight = panel.loc["1990":].p_full >= 80
    out["old_rule_share_on_pct_1990_2026"] = {"easy_RARE+": round(float(old_on_easy.mean()) * 100, 1),
                                              "tight_RARE+": round(float(old_on_tight.mean()) * 100, 1)}
    return out, panel


# ------------------------------------------------------------------ 2. Combo E
def weekly_store(var: str, field: str) -> pd.Series:
    with ro() as c:
        rows = c.execute(f"SELECT date, {field} AS v FROM daily_readings WHERE var_id=? AND {field} IS NOT NULL "
                         "ORDER BY date", (var,)).fetchall()
    s = pd.Series({pd.Timestamp(r["date"]): float(r["v"]) for r in rows}).sort_index()
    return s


def fridays(start, end):
    return pd.date_range(start, end, freq="W-FRI")


def asof(s: pd.Series, dates, max_age_days=14):
    idx = s.index.searchsorted(dates, side="right") - 1
    out = []
    for d, i in zip(dates, idx):
        out.append(s.iloc[i] if i >= 0 and (d - s.index[i]).days <= max_age_days else np.nan)
    return pd.Series(out, index=dates)


def nfci_features_on(panel: pd.DataFrame, dates) -> pd.DataFrame:
    """NFCI for obs Friday F is published Wednesday F+5, so on Friday D the latest usable obs is D-7."""
    shifted = panel[["nfci", "p_full", "d4", "d13"]].copy()
    shifted.index = shifted.index + pd.Timedelta(days=5)
    return pd.DataFrame({c: asof(shifted[c], dates, 10) for c in shifted.columns})


def combo_e(panel: pd.DataFrame, spx: pd.Series) -> dict:
    dates = fridays("2006-07-07", "2026-10-30")
    cape = asof(weekly_store("CAPE", "raw_value"), dates)
    cftc = asof(weekly_store("CFTC", "unconditional_pctile"), dates)
    nfci_store = asof(weekly_store("NFCI", "raw_value"), dates)
    nf = nfci_features_on(panel, dates)
    fr = fwd_from(dates, spx)
    base_df = fr.dropna(subset=["12M"])
    core = (cape >= 32) & (cftc >= 85)
    cls = [classify(p, d) for p, d in zip(nf.p_full, nf.d4)]
    tier = pd.Series([c[0] for c in cls], index=dates)
    dirn = pd.Series([c[1] for c in cls], index=dates)
    variants = {
        "E_old (stored NFCI raw <= -0.15, live rule)": core & (nfci_store <= -0.15),
        "E_old on FRED vintage (NFCI <= -0.15)": core & (nf.nfci <= -0.15),
        "E_no_NFCI_leg (CAPE>=32 & CFTC>=85 only)": core,
        "E_new_A: NFCI not RARE-tight (proposed rule: pctile<85 and 4wk change<+0.075)": core & (dirn != "UP"),
        "E_new_B: NFCI easier than median (full pctile <= 50)": core & (nf.p_full <= 50),
        "E_new_C: NFCI RARE-easy (full pctile <= 15)": core & (dirn == "DOWN"),
        "E_new_D: NFCI 13wk change <= 0 (still easing)": core & (nf.d13 <= 0),
        "E_new_E: NFCI 4wk change <= 0 (not tightening)": core & (nf.d4 <= 0),
    }
    out = {"sample": [dates[0].strftime("%Y-%m-%d"), dates[-1].strftime("%Y-%m-%d")],
           "note": "E is graded BEARISH (hit = SPX fwd < 0), primary 12M, secondary 6M; baseline = all Fridays "
                   "2006-07 .. last matured 12M.",
           "nfci_leg_pctile_equivalent_of_-0.15": round(float((panel.loc["1973":, "nfci"] <= -0.15).mean() * 100), 1),
           "variants": {}}
    for name, m in variants.items():
        m = m.fillna(False)
        eps = collapse(list(dates[m.values]))
        first = pd.DatetimeIndex([e[0] for e in eps])
        g = grade(first, fr, base_df, False, ["3M", "6M", "12M"])
        g["fire_weeks"] = int(m.sum())
        g["first_dates"] = [d.strftime("%Y-%m-%d") for d in first]
        g["live_today"] = bool(m.iloc[-1])
        # weeks lost vs core because of the NFCI leg
        g["weeks_blocked_by_nfci_leg"] = int((core.fillna(False) & ~m).sum())
        out["variants"][name] = g
    last = dates[-1]
    out["today"] = {"date": last.strftime("%Y-%m-%d"), "CAPE": round(float(cape.iloc[-1]), 2),
                    "CFTC_pctile": round(float(cftc.iloc[-1]), 1), "NFCI_stored": float(nfci_store.iloc[-1]),
                    "NFCI_p_full": round(float(nf.p_full.iloc[-1]), 1), "NFCI_d4": round(float(nf.d4.iloc[-1]), 3),
                    "proposed_tier": f"{tier.iloc[-1]} {dirn.iloc[-1] or ''}".strip()}
    return out


# ------------------------------------------------------------------ 3. Combo A
def stored_readings(var: str) -> pd.DataFrame:
    with ro() as c:
        rows = c.execute("SELECT date, raw_value, signal_tier, direction FROM daily_readings WHERE var_id=? "
                         "ORDER BY date", (var,)).fetchall()
    df = pd.DataFrame([dict(r) for r in rows])
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date")


def vote_new(readings: dict, nfci_dir: str | None) -> str:
    easy = tight = 0
    if nfci_dir == "DOWN":
        easy += 1
    elif nfci_dir == "UP":
        tight += 1
    for v, up_is in (("HY", "tight"), ("WALCL", "easy"), ("CNH", "tight")):
        d = (readings.get(v) or {}).get("direction")
        if d == "UP":
            easy += up_is == "easy"
            tight += up_is == "tight"
        elif d == "DOWN":
            easy += up_is == "tight"
            tight += up_is == "easy"
    return "EASY_MONEY" if easy > tight else "TIGHT_MONEY" if tight > easy else "CONTESTED"


def nfci_vote_dir(variant: str, raw: float | None, p_full: float, tier_dir: str | None) -> str | None:
    """Which way NFCI votes in the Combo A EASY/TIGHT tally under each tested variant."""
    if variant == "old":                      # live: raw < -0.3 easy, raw > +0.3 tight, even when NORMAL
        raw = raw or 0
        return "DOWN" if raw < -0.3 else "UP" if raw > 0.3 else None
    if variant == "tier":                     # votes only when RARE+ under the new rule
        return tier_dir
    if variant == "tier_else_median":         # RARE+ direction, else side of its own full-history median
        if tier_dir:
            return tier_dir
        if np.isnan(p_full):
            return None
        return "DOWN" if p_full < 50 else "UP" if p_full > 50 else None
    raise ValueError(variant)


A_VARIANTS = {
    # name: (NFCI leg tier source, NFCI vote variant)
    "old (live: stored percentile tier, vote raw +/-0.3)": ("stored", "old"),
    "new leg, old vote (+/-0.3)": ("new", "old"),
    "new leg, vote only when NFCI RARE+": ("new", "tier"),
    "new leg, vote RARE+ direction else side of full-history median": ("new", "tier_else_median"),
}


def combo_a(panel: pd.DataFrame, spx: pd.Series) -> dict:
    dates = fridays("2007-01-05", "2026-10-30")
    st = {v: stored_readings(v) for v in ("NFCI", "HY", "WALCL", "CNH")}
    nf = nfci_features_on(panel, dates)
    fr = fwd_from(dates, spx)
    rows = []
    for i, d in enumerate(dates):
        rd = {}
        for v, df in st.items():
            j = df.index.searchsorted(d, side="right") - 1
            if j >= 0 and (d - df.index[j]).days <= 14:
                rd[v] = {"var_id": v, **df.iloc[j].to_dict()}
        t, dirn = classify(nf.p_full.iloc[i], nf.d4.iloc[i])
        others = [v for v in ("HY", "WALCL", "CNH") if _is_rare_or_extreme(rd.get(v))]
        row = {"date": d, "nfci_store_tier": (rd.get("NFCI") or {}).get("signal_tier"),
               "nfci_new_tier": t, "nfci_new_dir": dirn}
        for k, (leg_src, vote_var) in enumerate(A_VARIANTS.values()):
            nfci_rare = _is_rare_or_extreme(rd.get("NFCI")) if leg_src == "stored" else t in ("RARE", "EXTREME")
            legs = (["NFCI"] if nfci_rare else []) + others
            fire = len(legs) >= 2
            vote = None
            if fire:
                if leg_src == "stored" and vote_var == "old":
                    vote = _combo_a_direction_vote(rd, ["NFCI", "HY", "WALCL", "CNH"])  # live function
                else:
                    raw = (rd.get("NFCI") or {}).get("raw_value")
                    vote = vote_new(rd, nfci_vote_dir(vote_var, raw, nf.p_full.iloc[i], dirn))
            row[f"v{k}_fire"], row[f"v{k}_vote"], row[f"v{k}_nfci_leg"] = fire, vote, nfci_rare
        rows.append(row)
    df = pd.DataFrame(rows).set_index("date")
    df.to_csv(RES / "combo_a_weekly_old_vs_new.csv")
    base_df = fr.dropna(subset=["6M"])
    with ro() as c:
        stored_rows = c.execute("SELECT COUNT(*) FROM combo_fires WHERE runic_combo='A'").fetchone()[0]
    out = {"sample": [dates[0].strftime("%Y-%m-%d"), dates[-1].strftime("%Y-%m-%d")],
           "stored_combo_fires_A_rows": stored_rows,
           "note": "Replayed on today's stored HY/WALCL/CNH tiers. BRAVE (EASY_MONEY) graded bullish, FEARFUL "
                   "(TIGHT_MONEY) graded bearish, primary 6M, secondary 3M; episodes per side with the shared "
                   "4-week rule; CONTESTED rows counted in neither.",
           "variants": {}}
    for k, name in enumerate(A_VARIANTS):
        fire, vote = df[f"v{k}_fire"], df[f"v{k}_vote"]
        res = {"fire_weeks": int(fire.sum()), "contested_weeks": int((vote == "CONTESTED").sum()),
               "weeks_where_nfci_is_a_leg": int((fire & df[f"v{k}_nfci_leg"]).sum())}
        for side, bull, lbl in (("EASY_MONEY", True, "BRAVE"), ("TIGHT_MONEY", False, "FEARFUL")):
            m = fire & (vote == side)
            eps = collapse(list(df.index[m]))
            first = pd.DatetimeIndex([e[0] for e in eps])
            g = grade(first, fr, base_df, bull, ["1M", "3M", "6M"])
            g["fire_weeks"] = int(m.sum())
            g["first_dates"] = [x.strftime("%Y-%m-%d") for x in first]
            res[lbl] = g
        res["live_today"] = {"fire": bool(fire.iloc[-1]), "vote": vote.iloc[-1]}
        out["variants"][name] = res
    return out


def main():
    panel = pd.read_csv(RES / "nfci_weekly_panel.csv", index_col=0, parse_dates=True)
    spx = load_spx()
    detail, panel_cls = rule_detail(panel)
    panel_cls[["nfci", "p_full", "p_10y", "p_3y", "d4", "d13", "tier", "dirn"]].to_csv(RES / "nfci_proposed_tiers_weekly.csv")
    e = combo_e(panel, spx)
    a = combo_a(panel, spx)
    out = {"recommended_rule": REC, "rule_detail": detail, "combo_E": e, "combo_A": a}
    (RES / "nfci_combos.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({"detail_1990": detail["1990-2026 (graded)"], "last3y": detail["last_3y_share_on_pct"]},
                     indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
