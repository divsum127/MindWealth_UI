"""G1 / G2 study for Rohit's 30 Nov 2026 email, tests 1, 2 and 3.

Read-only: opens macro_intelligence/data/runic.db with ?mode=ro and reads the SPX cache CSV and the
nightly JSON exports. Writes only into this folder (results/).

Run from the repo root:
    .venv/bin/python docs/ssi_validation/rohit_30nov_runic/g/g_study.py

Same data and conventions as docs/ssi_validation/rohit_29oct_runic/combos_dg/combos_dg_study.py:
  * VIX, VXTS (VIX3M / VIX) and HY OAS from daily_readings, SPX closes from the yahoo cache;
  * checked every trading day at the close, sample from 2007-01-03 (first VXTS) to the latest close;
  * HY 4w / 13w widening = today's OAS minus the OAS 28 / 91 calendar days earlier (as the engine's
    _hy_4wk_change_bps does), in bps;
  * episodes: fire days within 4 weeks (+10 days slack, 38 calendar days) of the previous fire day join
    one episode dated at the first fire (src/macro_intelligence/engine/episodes.py collapse()).
The input frame is frozen to results/inputs_snapshot.csv on the first run (pass --refresh to re-read).
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
RES = HERE / "results"
RES.mkdir(exist_ok=True)
DB = ROOT / "macro_intelligence/data/runic.db"
SPX_CSV = ROOT / "macro_intelligence/data/ssi/yahoo/gspc.csv"
EXPORTS = ROOT / "macro_intelligence/output/daily_export"
OLD_SNAPSHOT = ROOT / "docs/ssi_validation/rohit_29oct_runic/combos_dg/inputs_snapshot.csv"
SNAPSHOT = RES / "inputs_snapshot.csv"

GAP_DAYS = 4 * 7 + 10          # engine/episodes.collapse, gap_weeks=4
REFIRE_DAYS = 56               # Rohit test 1: fired again within 8 weeks of the first fire
HORIZON_12M = 252              # trading days
MONTH = 21                     # trading days per month
EDGE_PP = 10.0                 # Rohit: "beats the base by 10 points or more"

RULES = {
    "G1": {"name": "Fast credit jump", "vxts_max": 1.00, "hy": "hy_4w_bps", "hy_min": 30, "vix_max": 20,
           "legs_text": {"VXTS": "< 1.00", "HY 4w": ">= +30bps", "VIX": "<= 20"}},
    "G2": {"name": "Slow credit deterioration", "vxts_max": 1.05, "hy": "hy_13w_bps", "hy_min": 40, "vix_max": 20,
           "legs_text": {"VXTS": "< 1.05", "HY 13w": ">= +40bps", "VIX": "<= 20"}},
}


# ----------------------------------------------------------------------------------------- data
def load() -> pd.DataFrame:
    if SNAPSHOT.exists() and "--refresh" not in sys.argv:
        return pd.read_csv(SNAPSHOT, parse_dates=["date"], index_col="date")
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    q = "SELECT date, raw_value FROM daily_readings WHERE var_id=? AND raw_value IS NOT NULL ORDER BY date"
    ser = {v: pd.read_sql(q, conn, params=(v,), parse_dates=["date"]).set_index("date")["raw_value"]
           for v in ("VIX", "VXTS", "HY")}
    conn.close()
    spx = pd.read_csv(SPX_CSV, parse_dates=["date"]).set_index("date")["close"].astype(float)
    spx = spx[~spx.index.duplicated(keep="last")].sort_index()
    idx = spx.index[spx.index >= "2006-01-01"]
    d = pd.DataFrame(index=idx)
    d["spx"] = spx.reindex(idx)
    d["vix"] = ser["VIX"].reindex(idx).ffill(limit=3)
    d["vxts"] = ser["VXTS"].reindex(idx).ffill(limit=3)
    hy = ser["HY"]
    hy = hy.where(hy < 50, hy / 100.0)  # a few legacy rows stored in bps
    hy_daily = hy.reindex(hy.index.union(idx)).ffill()
    for name, days in (("hy_4w_bps", 28), ("hy_13w_bps", 91)):
        lag = hy_daily.reindex(idx - pd.Timedelta(days=days), method="ffill").to_numpy()
        d[name] = (hy_daily.reindex(idx).to_numpy() - lag) * 100.0
    d["hy"] = hy_daily.reindex(idx)
    d = d[(d.index >= "2007-01-03") & d["vxts"].notna() & d["vix"].notna()]
    d.to_csv(SNAPSHOT, index_label="date")
    return d


def fire_series(d: pd.DataFrame, r: dict) -> np.ndarray:
    hy = np.nan_to_num(d[r["hy"]].to_numpy(), nan=-999)
    return (d["vxts"].to_numpy() < r["vxts_max"]) & (hy >= r["hy_min"]) & (d["vix"].to_numpy() <= r["vix_max"])


def episodes(fire: np.ndarray, dates: pd.DatetimeIndex) -> list[list[int]]:
    eps: list[list[int]] = []
    for i in np.flatnonzero(fire):
        if eps and (dates[i] - dates[eps[-1][-1]]).days <= GAP_DAYS:
            eps[-1].append(i)
        else:
            eps.append([i])
    return eps


# ------------------------------------------------------------------------------- SPX outcomes
def barrier(px: np.ndarray, i: int, down: float, up: float, horizon: int = HORIZON_12M) -> str:
    """'down' if SPX closes `down`% below px[i] before closing `up`% above it within `horizon` days,
    'up' if the reverse, 'neither' if the full window passed with no touch, 'pending' if unresolved."""
    seg = px[i + 1: i + 1 + horizon] / px[i]
    dn = np.flatnonzero(seg <= 1 - down / 100)
    upi = np.flatnonzero(seg >= 1 + up / 100)
    a = dn[0] if len(dn) else None
    b = upi[0] if len(upi) else None
    if a is not None and (b is None or a < b):
        return "down"
    if b is not None:
        return "up"
    return "neither" if len(seg) == horizon else "pending"


def base_rates(d: pd.DataFrame) -> dict:
    px = d["spx"].to_numpy()
    out = {}
    for lab, down in (("fell5", 5.0), ("fell10", 10.0)):
        # complete 12M forward windows only (verifier, lead 3 Dec): days whose 252-day window has fully passed
        full = len(px) - 1 - HORIZON_12M
        o = np.array([barrier(px, i, down, 5.0) for i in range(full)])
        out[lab] = {"days": int(len(o)), "hits": int((o == "down").sum()), "rate": float((o == "down").mean()),
                    "last_resolved_day": str(d.index[full - 1].date()), "window": "complete 12M windows only"}
    return out


# ------------------------------------------------------------------------------------ test 1
def episode_table(d: pd.DataFrame, fire: np.ndarray, rule: dict) -> list[dict]:
    dates, px = d.index, d["spx"].to_numpy()
    n = len(px)
    prev = np.concatenate([[False], fire[:-1]])
    starts = np.flatnonzero(fire & ~prev)  # a fresh fire: condition off the previous trading day
    rows = []
    for ep in episodes(fire, dates):
        a, b = ep[0], ep[-1]
        r = d.iloc[a]
        refires = [s for s in starts if a < s and (dates[s] - dates[a]).days <= REFIRE_DAYS]
        rec = {
            "first_fire": str(dates[a].date()), "last_fire": str(dates[b].date()), "fire_days": len(ep),
            "legs_first": {"VXTS": round(float(r.vxts), 3), rule["hy"].replace("_bps", "").replace("hy_", "HY ") + " bps":
                           round(float(r[rule["hy"]]), 0), "VIX": round(float(r.vix), 2), "HY OAS %": round(float(r.hy), 2)},
            "spx_at_fire": round(float(px[a]), 2),
        }
        for k in range(1, 13):
            j = a + k * MONTH
            rec[f"spx_{k}m"] = round(float(px[j] / px[a] * 100 - 100), 2) if j < n else None
        seg = px[a + 1: a + 1 + HORIZON_12M]
        rec["max_fall_12m"] = round(float(min(seg.min() / px[a] * 100 - 100, 0.0)), 2) if len(seg) else None
        rec["max_fall_12m_complete"] = len(seg) == HORIZON_12M
        rec["matured_12m"] = len(seg) == HORIZON_12M
        o5, o10 = barrier(px, a, 5, 5), barrier(px, a, 10, 5)
        rec["fell5_before_up5"] = None if o5 == "pending" else (o5 == "down")
        rec["fell10_before_up5"] = None if o10 == "pending" else (o10 == "down")
        rec["outcome5"] = o5
        rec["outcome10"] = o10
        rec["refired"] = bool(refires)
        rec["refire_dates"] = [str(dates[s].date()) for s in refires]
        rows.append(rec)
    return rows


def evidence(rows: list[dict], base: dict, key: str = "fell5_before_up5", base_key: str = "fell5") -> dict:
    res = [r for r in rows if r["matured_12m"]]  # matured episodes only; unmatured counted separately
    hits = sum(bool(r[key]) for r in res)
    n = len(res)
    br = base[base_key]["rate"]
    unm = [r for r in rows if not r["matured_12m"]]
    return {"episodes": n, "episodes_total": len(rows), "hits": hits,
            "unmatured": len(unm), "unmatured_already_hit": sum(bool(r[key]) for r in unm), "hit_rate": hits / n if n else None,
            "base_rate": br, "edge_pp": (hits / n - br) * 100 if n else None,
            "p_value": float(binomtest(hits, n, br, alternative="greater").pvalue) if n else None}


# ------------------------------------------------------------------------------------ test 2
def simulate(d: pd.DataFrame, fire: np.ndarray, pct: float = 5.0, months: int = 3, resolved_weeks: int = 4):
    """Rohit's G lifecycle, day by day on closes.

    ACTIVE on a fire; CONFIRMED when SPX closes pct% below the trigger close before pct% above; FAILED
    (-> RECENTLY_RESOLVED at once) when it closes pct% above first; ACTIVE or CONFIRMED end `months`
    after the LAST fire day (any fire day while lit resets the clock; a fresh fire counts as a re-fire);
    RECENTLY_RESOLVED lasts resolved_weeks or until G fires again. Trigger close = first fire of the card.
    """
    dates, px = d.index, d["spx"].to_numpy()
    prev = np.concatenate([[False], fire[:-1]])
    state, card, cards, states = "INACTIVE", None, [], []
    rr_until = None
    for i, t in enumerate(dates):
        f = bool(fire[i])
        if state in ("INACTIVE", "RECENTLY_RESOLVED") and f:
            card = {"start": i, "trigger": px[i], "last_fire": i, "refires": 0, "outcome": None,
                    "confirm_day": None, "end": None, "max_fall": 0.0}
            cards.append(card)
            state = "ACTIVE"
        elif state in ("ACTIVE", "CONFIRMED") and f:
            card["last_fire"] = i
            if not prev[i]:
                card["refires"] += 1
        if state in ("ACTIVE", "CONFIRMED"):
            chg = px[i] / card["trigger"] * 100 - 100
            card["max_fall"] = min(card["max_fall"], chg)
            expiry = dates[card["last_fire"]] + pd.DateOffset(months=months)
            if state == "ACTIVE" and i > card["start"]:
                if chg <= -pct:
                    state, card["confirm_day"] = "CONFIRMED", i
                elif chg >= pct:
                    state, card["outcome"], card["end"] = "RECENTLY_RESOLVED", "FAILED", i
                    rr_until = t + pd.Timedelta(weeks=resolved_weeks)
            if state in ("ACTIVE", "CONFIRMED") and t > expiry:
                card["outcome"] = "CONFIRMED" if state == "CONFIRMED" else "EXPIRED"
                card["end"] = i
                state, rr_until = "RECENTLY_RESOLVED", t + pd.Timedelta(weeks=resolved_weeks)
        elif state == "RECENTLY_RESOLVED" and t > rr_until:
            state = "INACTIVE"
        states.append(state)
    return cards, np.array(states)


def card_summary(d: pd.DataFrame, cards: list[dict], states: np.ndarray) -> dict:
    dates = d.index
    done = [c for c in cards if c["outcome"] is not None]
    oc = pd.Series([c["outcome"] for c in done]).value_counts().to_dict()
    lit_td = [c["end"] - c["start"] for c in done]
    lit_cd = [(dates[c["end"]] - dates[c["start"]]).days for c in done]
    to_conf = [(dates[c["confirm_day"]] - dates[c["start"]]).days for c in done if c["confirm_day"] is not None]
    n = len(done)
    st = pd.Series(states).value_counts()
    return {
        "cards": len(cards), "cards_finished": n,
        "confirmed": int(oc.get("CONFIRMED", 0)), "failed": int(oc.get("FAILED", 0)), "expired": int(oc.get("EXPIRED", 0)),
        "confirmed_share": oc.get("CONFIRMED", 0) / n if n else None,
        "failed_share": oc.get("FAILED", 0) / n if n else None,
        "expired_share": oc.get("EXPIRED", 0) / n if n else None,
        "lit_days_median_calendar": float(np.median(lit_cd)) if lit_cd else None,
        "lit_days_mean_calendar": float(np.mean(lit_cd)) if lit_cd else None,
        "lit_days_max_calendar": int(max(lit_cd)) if lit_cd else None,
        "lit_trading_days_median": float(np.median(lit_td)) if lit_td else None,
        "days_to_confirm_median_calendar": float(np.median(to_conf)) if to_conf else None,
        "share_of_all_days": {s: round(float(st.get(s, 0) / len(states) * 100), 2)
                              for s in ("INACTIVE", "ACTIVE", "CONFIRMED", "RECENTLY_RESOLVED")},
        "refires_total": int(sum(c["refires"] for c in cards)),
    }


def lifecycle_base(d: pd.DataFrame, pct: float, months: int) -> float:
    """Context only: the same single-trigger card started on every trading day (no re-fires)."""
    dates, px = d.index, d["spx"].to_numpy()
    out = []
    for i in range(len(px)):
        exp = dates[i] + pd.DateOffset(months=months)
        j_end = dates.searchsorted(exp, side="right")
        if j_end >= len(px):
            break
        seg = px[i + 1: j_end + 1] / px[i] * 100 - 100
        dn = np.flatnonzero(seg <= -pct)
        upi = np.flatnonzero(seg >= pct)
        a = dn[0] if len(dn) else 10 ** 9
        b = upi[0] if len(upi) else 10 ** 9
        out.append("C" if a < b else ("F" if b < a else "E"))
    out = np.array(out)
    return float((out == "C").mean())


def cards_table(d: pd.DataFrame, cards: list[dict]) -> list[dict]:
    dates, px = d.index, d["spx"].to_numpy()
    return [{"activated": str(dates[c["start"]].date()), "trigger_close": round(float(c["trigger"]), 2),
             "last_fire": str(dates[c["last_fire"]].date()), "refires": c["refires"],
             "confirmed_on": None if c["confirm_day"] is None else str(dates[c["confirm_day"]].date()),
             "ended": None if c["end"] is None else str(dates[c["end"]].date()),
             "outcome": c["outcome"] or "STILL LIT",
             "calendar_days_lit": (dates[c["end"] if c["end"] is not None else len(dates) - 1] - dates[c["start"]]).days,
             "largest_fall_while_lit_pct": round(float(c["max_fall"]), 2)} for c in cards]


# ------------------------------------------------------------------------------------ test 3
def test3(d: pd.DataFrame) -> dict:
    out: dict = {}
    # what the nightly JSONs showed (they are written mid-session, ~18:00 UTC = 13:00 ET in November)
    rows = []
    for f in sorted(EXPORTS.glob("runic_output_2026-1*.json")):
        day = f.stem.split("_")[-1]
        j = json.loads(f.read_text())
        g_rows = [r for r in j.get("combo_leg_table", []) if str(r.get("combo", "")).startswith("G")]
        status = [r for r in j.get("combo_status_rows", []) if str(r.get("combo", "")).startswith("G")]
        legs = {l["leg"]: l for l in (g_rows[0]["legs"] if g_rows else [])}
        mtime = pd.Timestamp(f.stat().st_mtime, unit="s")
        rec = {"export": day, "written_utc": str(mtime.floor("s")),
               "g_rows_in_json": [r["combo"] for r in g_rows], "g_status": [s["status"] for s in status],
               "has_g_signals_block": "g_signals" in j,
               "json_vxts": legs.get("VXTS", {}).get("value"), "json_vxts_gate": legs.get("VXTS", {}).get("gate"),
               "json_vix": legs.get("VIX", {}).get("value"), "json_hy_4w": legs.get("HY 4-week widening", {}).get("value")}
        t = pd.Timestamp(day)
        if t in d.index:
            r = d.loc[t]
            rec.update({"close_vxts": round(float(r.vxts), 4), "close_vix": round(float(r.vix), 2),
                        "close_hy_4w": round(float(r.hy_4w_bps), 0), "close_hy_13w": round(float(r.hy_13w_bps), 0)})
            rec["G1_on_close"] = bool(r.vxts < 1.00 and r.hy_4w_bps >= 30 and r.vix <= 20)
            rec["G2_on_close"] = bool(r.vxts < 1.05 and r.hy_13w_bps >= 40 and r.vix <= 20)
            if rec["json_vxts"] is not None:
                rec["G2_on_json_values"] = bool(rec["json_vxts"] < 1.05 and r.hy_13w_bps >= 40 and rec["json_vix"] <= 20)
                rec["oldG_on_json_values"] = bool(rec["json_vxts"] < 1.00 and (rec["json_hy_4w"] or -99) >= 30 and rec["json_vix"] <= 20)
        rows.append(rec)
    out["nightly_exports"] = rows
    # the 29 Oct study snapshot (frozen 4 Nov ~19:25 UTC, before the closes were restated)
    old = pd.read_csv(OLD_SNAPSHOT, parse_dates=["date"], index_col="date")
    o = old.loc["2026-11-02"]
    out["old_snapshot_2026_11_02"] = {"vxts": float(o.vxts), "vix": float(o.vix), "hy_4w_bps": float(o.hy_4w_bps),
                                      "hy_13w_bps": float(o.hy_13w_bps),
                                      "G2_fires": bool(o.vxts < 1.05 and o.hy_13w_bps >= 40 and o.vix <= 20),
                                      "oldG_fires": bool(o.vxts < 1.00 and o.hy_4w_bps >= 30 and o.vix <= 20)}
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    out["combo_fires_G_rows"] = [dict(zip(("date", "runic_combo", "status", "created_at"), r)) for r in conn.execute(
        "SELECT date, runic_combo, status, created_at FROM combo_fires WHERE runic_combo LIKE 'G%' ORDER BY date")]
    out["db_2026_11_02"] = [dict(zip(("var_id", "raw_value", "meta_json"), r)) for r in conn.execute(
        "SELECT var_id, raw_value, meta_json FROM daily_readings WHERE date='2026-11-02' AND var_id IN ('VIX','VXTS','HY')")]
    conn.close()
    cfg = (ROOT / "macro_intelligence/CONFIG.yaml").read_text()
    out["config_has_G1_or_G2"] = ("G1:" in cfg) or ("G2:" in cfg)
    return out


# -------------------------------------------------------------------------------------- main
def main() -> None:
    d = load()
    dates = d.index
    base = base_rates(d)
    sample = [str(dates[0].date()), str(dates[-1].date())]
    out: dict = {"sample": sample, "trading_days": len(d), "base": base}
    decisions: dict = {}
    grid_rows, cards_csv, ep_csv = [], [], []
    for g, rule in RULES.items():
        fire = fire_series(d, rule)
        rows = episode_table(d, fire, rule)
        ev5 = evidence(rows, base)
        ev10 = evidence(rows, base, "fell10_before_up5", "fell10")
        ref = [r for r in rows if r["refired"] and r["matured_12m"]]
        one = [r for r in rows if not r["refired"] and r["matured_12m"]]
        ref_rate = sum(r["fell5_before_up5"] for r in ref) / len(ref) if ref else None
        one_rate = sum(r["fell5_before_up5"] for r in one) / len(one) if one else None
        esc_pp = None if ref_rate is None or one_rate is None else round((ref_rate - one_rate) * 100, 1)
        escalate = esc_pp is not None and esc_pp >= EDGE_PP
        label = "provisional" if ev5["edge_pp"] is not None and round(ev5["edge_pp"], 1) >= EDGE_PP else "context only, no edge shown"

        # test 2: default lifecycle + grid
        cards, states = simulate(d, fire, 5, 3, 4)
        summ = card_summary(d, cards, states)
        for c in cards_table(d, cards):
            cards_csv.append({"signal": g, **c})
        grid = []
        for pct in (3, 5, 7):
            for m in (2, 3, 6):
                cc, ss = simulate(d, fire, pct, m, 4)
                s = card_summary(d, cc, ss)
                rec = {"signal": g, "pct": pct, "months": m, "cards_finished": s["cards_finished"],
                       "confirmed": s["confirmed"], "failed": s["failed"], "expired": s["expired"],
                       "confirmed_share": s["confirmed_share"], "lit_days_median": s["lit_days_median_calendar"],
                       "all_days_base_confirmed_share": lifecycle_base(d, pct, m)}
                grid.append(rec)
        dflt = next(r for r in grid if r["pct"] == 5 and r["months"] == 3)
        for r in grid:
            r["confirmed_share_change_pp"] = round((r["confirmed_share"] - dflt["confirmed_share"]) * 100, 1)
            r["clears_10pp"] = r["confirmed_share_change_pp"] >= EDGE_PP
            r["passes_8_episode_reading"] = r["clears_10pp"] and r["cards_finished"] >= 8
            r["passes_3_episode_low_n_reading"] = r["clears_10pp"] and r["cards_finished"] >= 3
        grid_rows += grid

        def pick(key):
            c = [r for r in grid if r[key] and not (r["pct"] == 5 and r["months"] == 3)]
            if not c:
                return None
            best = max(c, key=lambda r: (r["confirmed_share_change_pp"], -abs(r["pct"] - 5) - abs(r["months"] - 3)))
            return {"pct": best["pct"], "months": best["months"]}

        pick8, pick3 = pick("passes_8_episode_reading"), pick("passes_3_episode_low_n_reading")

        # today
        last = cards[-1] if cards else None
        today = {"date": str(dates[-1].date()), "state": str(states[-1]), "fired_today": bool(fire[-1]),
                 "legs_today": {"VXTS": round(float(d.vxts.iloc[-1]), 3),
                                rule["hy"]: round(float(d[rule["hy"]].iloc[-1]), 0), "VIX": round(float(d.vix.iloc[-1]), 2)}}
        if last is not None:
            today["last_card"] = cards_table(d, [last])[0]
            if last["outcome"] is None:
                px_now = float(d.spx.iloc[-1])
                today["spx_now"] = round(px_now, 2)
                today["spx_vs_trigger_pct"] = round(px_now / float(last["trigger"]) * 100 - 100, 2)
                today["expiry_date"] = str((dates[last["last_fire"]] + pd.DateOffset(months=3)).date())
                today["up_level"] = round(float(last["trigger"]) * 1.05, 2)
                today["down_level"] = round(float(last["trigger"]) * 0.95, 2)

        for r in rows:
            ep_csv.append({"signal": g, **{k: v for k, v in r.items() if k != "legs_first"},
                           **{f"first_fire_{k}": v for k, v in r["legs_first"].items()}})
        # state outcome for history: the card activated on (or containing) the episode's first fire
        for r in rows:
            a = dates.get_loc(pd.Timestamp(r["first_fire"]))
            c = next((c for c in cards if c["start"] <= a and (c["end"] is None or a <= c["end"])), None)
            r["state_outcome"] = None if c is None else (c["outcome"] or "STILL LIT")

        out[g] = {"rule": rule, "fire_days": int(fire.sum()), "episodes": rows, "evidence_fell5": ev5,
                  "evidence_fell10": ev10, "refired": {"n": len(ref), "rate": ref_rate}, "one_off": {"n": len(one), "rate": one_rate},
                  "escalated_badge": escalate, "escalation_gap_pp": esc_pp, "label": label, "lifecycle_default": summ, "grid": grid,
                  "grid_pick_8": pick8, "grid_pick_3_low_n": pick3, "today": today}

    out["test3"] = test3(d)

    # ----------------------------------------------------------------- decisions.json
    p8 = {g: out[g]["grid_pick_8"] for g in RULES}
    p3 = {g: out[g]["grid_pick_3_low_n"] for g in RULES}
    conflicts = []
    cells = lambda g, key: [f"{r['pct']}%/{r['months']}m" for r in out[g]["grid"] if r[key] and not (r["pct"] == 5 and r["months"] == 3)]
    for g in RULES:
        c8, c3 = cells(g, "passes_8_episode_reading"), cells(g, "passes_3_episode_low_n_reading")
        out[g]["grid_cells_pass_8"], out[g]["grid_cells_pass_3"] = c8, c3
        if p8[g] != p3[g]:
            f = lambda p: "the default 5%/3m" if p is None else f"{p['pct']}%/{p['months']}m"
            conflicts.append(
                f"Test 2, {g}: the 30 Nov '>= 8 episodes' reading passes {c8 or 'no cell'} (largest rise {f(p8[g])}); "
                f"the 7 Nov '>= 3 episodes, LOW-N' reading also passes {sorted(set(c3) - set(c8)) or 'nothing more'} "
                f"(largest rise {f(p3[g])}). The two readings pick different cells, so the default 5%/3m is kept; question for Rohit.")
    if p8["G1"] != p8["G2"] or p3["G1"] != p3["G2"]:
        conflicts.append(
            f"Test 2, shared lifecycle: G1 passes no cell under either reading (its CONFIRMED share falls at 3% and 7%), "
            f"while G2 passes some. The lifecycle is one rule for both cards, so the default 5%/3m is kept; question for Rohit "
            f"whether G2 may run on its own lifecycle.")
    agreed = None
    if all(p8[g] == p3[g] for g in RULES) and p8["G1"] == p8["G2"] and p8["G1"] is not None:
        agreed = p8["G1"]
    lifecycle = {"confirm_pct": 5, "fail_pct": 5, "active_months": 3, "resolved_weeks": 4, "source": "default"}
    if agreed:
        lifecycle.update(confirm_pct=agreed["pct"], fail_pct=agreed["pct"], active_months=agreed["months"], source="test2")

    def hist(rows):
        keys = ["first_fire", "last_fire", "legs_first"] + [f"spx_{k}m" for k in range(1, 13)] + \
               ["max_fall_12m", "fell5_before_up5", "fell10_before_up5", "refired", "state_outcome"]
        return [{k: r[k] for k in keys} | {"fire_days": r["fire_days"], "spx_at_fire": r["spx_at_fire"],
                                             "max_fall_12m_complete": r["max_fall_12m_complete"]} for r in rows]

    decisions.update({
        "g1_label": out["G1"]["label"], "g2_label": out["G2"]["label"],
        "escalated_badge": bool(out["G1"]["escalated_badge"] or out["G2"]["escalated_badge"]),
        "escalated_badge_by_signal": {g: bool(out[g]["escalated_badge"]) for g in RULES},
        "lifecycle": lifecycle,
        **{f"{g.lower()}_evidence": {**{k: out[g]["evidence_fell5"][k] for k in ("episodes", "hits", "hit_rate", "base_rate", "p_value")},
                                     "episodes_total_incl_unmatured": out[g]["evidence_fell5"]["episodes_total"],
                                     "unmatured_episodes": out[g]["evidence_fell5"]["unmatured"],
                                     "unmatured_already_hit": out[g]["evidence_fell5"]["unmatured_already_hit"],
                                     "base_days": base["fell5"]["days"], "window": "complete 12M forward windows only",
                                     "measure": "SPX fell 5% before rising 5% within 12M",
                                     "sample_start": sample[0], "sample_end": sample[1],
                                     "base_sample_end_resolved": base["fell5"]["last_resolved_day"]} for g in RULES},
        "g1_history": hist(out["G1"]["episodes"]), "g2_history": hist(out["G2"]["episodes"]),
        "conflicts": conflicts,
        "today_state": {g: out[g]["today"] for g in RULES},
        "source": "docs/ssi_validation/rohit_30nov_runic/g/g_study.py",
    })
    (RES / "results.json").write_text(json.dumps(out, indent=2, default=str))
    (RES / "decisions.json").write_text(json.dumps(decisions, indent=2, default=str))
    pd.DataFrame(ep_csv).to_csv(RES / "g_episodes.csv", index=False)
    pd.DataFrame(cards_csv).to_csv(RES / "g_lifecycle_cards.csv", index=False)
    pd.DataFrame(grid_rows).to_csv(RES / "g_lifecycle_grid.csv", index=False)
    pd.DataFrame(out["test3"]["nightly_exports"]).to_csv(RES / "test3_nightly_exports.csv", index=False)
    for g in RULES:
        print(g, out[g]["label"], out[g]["evidence_fell5"], "esc", out[g]["refired"], out[g]["one_off"])
        print("  lifecycle", out[g]["lifecycle_default"])
        print("  pick8", out[g]["grid_pick_8"], "pick3", out[g]["grid_pick_3_low_n"], "today", out[g]["today"])
    print("base", base)
    print("conflicts", conflicts, "lifecycle", lifecycle)


if __name__ == "__main__":
    main()
