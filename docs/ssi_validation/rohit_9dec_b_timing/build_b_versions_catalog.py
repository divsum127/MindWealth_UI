"""Catalog of every B fix version tried (10-16 Dec 2026), with logic, inspiration and one consistent set of metrics.

Every version is re-scored here from its saved entry dates with ONE scorer (b_fix_versions_round2.evaluate),
so all rows are comparable, including the 10 Dec S7 versions that originally used the 6-month T1 test.

Writes, in results/:
  b_versions_catalog.csv          one row per version: logic, inspiration, numbers used, fitting check,
                                  headline metrics for the 4 samples, verdict
  b_versions_metrics_long.csv     one row per version x sample, every metric
  b_versions_metric_definitions.csv  what each metric means

Run from repo root:  .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/build_b_versions_catalog.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
spec = importlib.util.spec_from_file_location("r2", HERE / "b_fix_versions_round2.py")
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
idx = r2.idx
SPLIT = pd.Timestamp("2009-06-12")
SAMPLES = ["live_1997_2026", "live_1997_2009", "live_2009_2026", "test4_2009_2026"]
EPISODES = {"live_1997_2026": 20, "live_1997_2009": 12, "live_2009_2026": 8, "test4_2009_2026": 12}

# id, round, date, name, logic, inspiration, numbers used, fitting check, files (prefix per source)
V = [
 ("V0", "baseline", "2026-12-10", "Today's B (buy all at first fire)",
  "Buy the whole position on the first fire day of each episode.",
  "The live rule; reference for every other version.",
  "none", "n/a",
  {"r1": "V0_BASE", "r2": "V0"}),
 ("S7-TREND", "S7 (10 Dec)", "2026-12-10", "Trend filter (skip)",
  "Count a B fire only if SPX's 200-day average is higher than 63 sessions ago.",
  "Textbook idea that corrections happen inside rising long-term trends while bear markets have a falling one.",
  "200-day, 63 sessions (standard)", "Written down before the run; standard numbers",
  {"s7": "B_trend"}),
 ("S7-VOLTURN", "S7 (10 Dec)", "2026-12-10", "Wait for VIX to ease 20%",
  "After the first fire, buy on the first close with VIX at least 20% below its highest close since.",
  "Capitulation is the volatility peak, so buy once fear starts falling rather than into a rising VIX.",
  "20% (round)", "Written down before the run; round number",
  {"s7": "B_volturn"}),
 ("S7-CREDITTURN", "S7 (10 Dec)", "2026-12-10", "Wait for credit to ease 10%",
  "After the first fire, buy on the first close with the HY spread at least 10% below its widest since.",
  "Credit leads equity: bear bottoms come after spreads stop widening.",
  "10% (round)", "Written down before the run; round number",
  {"s7": "B_creditturn"}),
 ("V1", "1", "2026-12-16", "Falling-market guard (skip)",
  "Skip the episode if SPX at the first fire is >5% below the first fire of a B episode in the last 12 months.",
  "15 Dec episode table: all 10 wrong episodes came in 2000-02 and 2007-08, mostly as repeat panics below an earlier failed B buy.",
  "5%, 12 months (same as the scoring band and horizon)", "Idea drawn from the same history it is tested on (in-sample)",
  {"r1": "V1_FALLING"}),
 ("V2", "1", "2026-12-16", "Credit-crisis guard (NFCI > 0)",
  "Skip the episode if the Chicago Fed NFCI is above 0 at the first fire.",
  "NFCI above 0 means financial conditions are tighter than average, i.e. the system itself is stressed (2008), not just stock prices.",
  "0 = the index's own average", "No tuned number; idea seen in 2007-08 data (in-sample)",
  {"r1": "V2_NFCI"}),
 ("V3", "1", "2026-12-16", "V1 or V2 guard (skip)",
  "Skip the episode if either guard is on.",
  "The two guards catch different bear-market episodes.",
  "as V1, V2", "In-sample combination",
  {"r1": "V3_FALL_OR_NFCI"}),
 ("V4", "1", "2026-12-16", "Price turn (2-week high)",
  "After the first fire, buy on the first close above the highest close of the previous 10 sessions (within 6 months).",
  "Panic marks the area; a close above the 2-week range shows buyers are back.",
  "10 sessions, 6 months (standard)", "Written down before the run",
  {"r1": "V4_TURN10"}),
 ("V5", "1", "2026-12-16", "Price turn (20-day average)",
  "After the first fire, buy on the first close above the 20-day moving average (within 6 months).",
  "Same as V4 with the standard 1-month average.",
  "20 days (standard)", "Written down before the run",
  {"r1": "V5_MA20"}),
 ("V6", "1", "2026-12-16", "Credit stopped widening",
  "Buy on the first B fire day on which the HY spread is not wider than 5 sessions earlier.",
  "Lenders' fear has stopped growing while stock fear is still extreme.",
  "5 sessions (1 week)", "Written down before the run",
  {"r1": "V6_CREDIT5"}),
 ("V7", "1", "2026-12-16", "Staged thirds",
  "1/3 at the first fire, 1/3 at the first later fire >=5% lower, 1/3 at >=10% lower; unfilled thirds at the last fire.",
  "15 Dec per-fire study: in good episodes ~80% of later fires sat at a local bottom, and in 2020 and 1998 the low came 19 and 6 days after the first fire, so later fires were better entries.",
  "5% and 10% (scoring band and correction size)", "Written down before the run; numbers reused, not searched",
  {"r1": None, "r2": "V7"}),
 ("V8", "1", "2026-12-16", "Falling market then wait for turn",
  "Buy at the first fire normally; when the V1 guard is on, use the V4 price-turn entry instead of skipping.",
  "Only wait for confirmation in a falling market, where buying the panic failed.",
  "as V1, V4", "Combination written down before the run",
  {"r1": "V8_FALL_THEN_TURN"}),
 ("W1", "2", "2026-12-16", "Staged thirds, keep cash",
  "As V7, but unfilled thirds are never bought; that money stays in cash.",
  "Round 1 output: V7 bought its unfilled thirds at a higher last fire in Aug 2011 and Dec 2018 (averaging up).",
  "as V7", "Fixes a weakness seen in round 1 output",
  {"r2": "W1_STAGED_CASH"}),
 ("W2", "2", "2026-12-16", "Staged by time",
  "1/3 at the first fire, 1/3 one month later, 1/3 two months later.",
  "Panic bottoms usually take weeks to form; spread the buy over time (dollar-cost averaging).",
  "21 and 42 sessions (1 and 2 months)", "Written down before the run",
  {"r2": "W2_STAGED_TIME"}),
 ("W3", "2", "2026-12-16", "Staged thirds + guard (skip)",
  "V7, but skip the episode when the V3 guard is on.",
  "Round 1: V7 helps after 2009 but not in 2000-02 / 2007-08; the guards only help there.",
  "as V3, V7", "Combination of two round-1 ideas",
  {"r2": "W3_STAGED_GUARD"}),
 ("W4", "2", "2026-12-16", "Staged keep-cash + guard",
  "W1 and the V3 guard together.",
  "Both round-1/2 weaknesses at once.",
  "as W1, V3", "Combination",
  {"r2": "W4_STAGED_CASH_GUARD"}),
 ("W5", "2", "2026-12-16", "Half and half",
  "1/2 at the first fire, 1/2 at the first later fire >=10% lower (else at the last fire).",
  "Checks whether the thirds split matters or staging itself does (robustness check).",
  "10%", "Robustness check of V7",
  {"r2": "W5_HALF_HALF"}),
 ("W6", "2", "2026-12-16", "Only after 10% damage",
  "Buy at the first fire only if SPX is >=10% below its 52-week high.",
  "Common rule of thumb: buy panics only after real damage (a correction). Depth was looked at before writing; it did not look like it would separate.",
  "10% (correction size)", "Disclosed: depth inspected before the run",
  {"r2": "W6_DEPTH10"}),
 ("W7", "2", "2026-12-16", "Fear easing (VIX down on the day)",
  "Buy on the first B fire day on which VIX closes below the previous day.",
  "Buy the day panic stops rising, not while it is still climbing.",
  "none", "Written down before the run",
  {"r2": "W7_FEAR_EASING"}),
 ("W8", "2", "2026-12-16", "VIX curve back to normal",
  "After the first fire, buy on the first close with VIX3M/VIX >= 1.0 (curve no longer inverted), within 6 months.",
  "An inverted VIX curve means acute panic; its end marks the panic passing.",
  "1.0 (the inversion line)", "Written down before the run",
  {"r2": "W8_CURVE_NORMAL"}),
 ("W9", "2", "2026-12-16", "Staged by time + guard",
  "W2 with the V3 guard.",
  "Combination.",
  "as W2, V3", "Combination",
  {"r2": "W9_STAGED_TIME_GUARD"}),
 ("Y1", "3", "2026-12-16", "Falling market: buy only extreme fear",
  "Guard off: buy at the first fire. Guard on: buy only on a B fire day with VIX EXTREME (>=35 and top 5%); else skip.",
  "Pre-2009 fire days: VIX<30 led to -10.8% a year later, VIX 35-40 to +19.6%, VIX>40 to +29.3%; B fired at every bear bottom but months early.",
  "Engine's existing VIX EXTREME tier (35, 95th pctile)", "Idea from pre-2009 data it is tested on (in-sample); no new number",
  {"r3": "Y1_GUARD_CAPIT"}),
 ("Y2", "3", "2026-12-16", "Y1 + staged in normal markets",
  "As Y1, but guard off uses V7 staged thirds.",
  "Keeps the best normal-market rule (V7) and adds the bear-market fix.",
  "as Y1, V7", "In-sample combination",
  {"r3": "Y2_GUARD_CAPIT_STAGED"}),
 ("Y3", "3", "2026-12-16", "Trend switch + extreme fear",
  "Falling regime = guard on OR 200-day average falling; in it buy only on an extreme-VIX B fire; else V7.",
  "The guard misses the first leg of a bear (Apr 2000, Aug 2007) because no earlier B buy had failed yet.",
  "200-day / 63 sessions (as S7), VIX EXTREME", "In-sample",
  {"r3": "Y3_TREND_CAPIT_STAGED"}),
 ("Y4", "3", "2026-12-16", "Trend switch + extreme fear in steps",
  "As Y3, but in the falling regime buy thirds at the extreme-fear day and at fires 10% and 20% lower; unfilled thirds stay cash.",
  "Bear-market falls after the first capitulation are about twice as deep as corrections (2008).",
  "10%, 20% (V7 steps doubled, a judgement)", "Disclosed judgement; in-sample",
  {"r3": "Y4_TREND_CAPIT_STEPS"}),
 ("Y5", "3", "2026-12-16", "Trend switch + 30% depth",
  "In the falling regime buy only on a B fire with SPX >=30% below its 52-week high; else V7.",
  "30% is the usual size of a US bear market.",
  "30%", "In-sample",
  {"r3": "Y5_TREND_DEEP_STAGED"}),
 ("Y6", "3b", "2026-12-16", "Bear bottom divergence",
  "Guard off: V7. Guard on: after an extreme-VIX fire, buy on the first later fire where SPX makes a lower close but VIX is >=20% below its peak since.",
  "Classic bear-market bottom pattern: a lower low in price with less fear than the earlier panic (Oct 2002 vs Jul 2002, Mar 2009 vs Nov 2008).",
  "VIX EXTREME, 20% (same as S7-VOLTURN)", "Added AFTER seeing Y1-Y5 results; in-sample",
  {"r3": "Y6_GUARD_DIVERGENCE"}),
]


def parse_entries(cell):
    if pd.isna(cell) or str(cell) in ("SKIPPED", ""):
        return []
    parts = str(cell).split(";")
    out = []
    for p in parts:
        if "x" in p:
            dt, w = p.split("x")
            out.append((idx[pd.Timestamp(dt)], float(w)))
        else:
            out.append((idx[pd.Timestamp(p)], 1.0 / len(parts)))
    return out


def episodes_for(src, key, sample):
    """Return list of (first_fire, tranches or []) for one version and sample."""
    if src == "r1":
        f = {"live_1997_2026": "live_1997", "live_1997_2009": "live_1997",
             "live_2009_2026": "live_2009", "test4_2009_2026": "test4_written_2009"}[sample]
        df = pd.read_csv(RES / "fix_versions" / f"{f}__{key}.csv")
        rows = [(pd.Timestamp(r.first_fire), parse_entries(r.entry)) for r in df.itertuples()]
    elif src == "r2":
        df = pd.read_csv(RES / "fix_versions_round2" / f"{sample}__{key}.csv")
        rows = [(pd.Timestamp(r.first_fire), parse_entries(getattr(r, "entries", None))) for r in df.itertuples()]
    elif src == "r3":
        df = pd.read_csv(RES / "fix_versions_round3" / f"{sample}__{key}.csv")
        rows = [(pd.Timestamp(r.first_fire), parse_entries(getattr(r, "entries", None))) for r in df.itertuples()]
    elif src == "s7":
        if sample == "test4_2009_2026":
            return None
        f = f"{key}_2009.csv" if sample == "live_2009_2026" else f"{key}_1997.csv"
        df = pd.read_csv(RES / "s7" / f)
        rows = [(pd.Timestamp(s), [(idx[pd.Timestamp(s)], 1.0)]) for s in df.signal]
    if sample == "live_1997_2009":
        rows = [r for r in rows if r[0] < SPLIT]
    return rows


def metrics(rows, sample):
    total = EPISODES[sample]
    sc = [r2.evaluate(t) for _, t in rows if t]
    sc = [s for s in sc if s["label"] != "not matured"]
    k = len(sc)
    lo, hi = {"live_1997_2026": ("1997-01-02", "2026-12-31"), "live_1997_2009": ("1997-01-02", "2009-06-11"),
              "live_2009_2026": ("2009-06-12", "2026-12-31"), "test4_2009_2026": ("2009-06-12", "2026-12-31")}[sample]
    b = BASES.setdefault(sample, r2.base(lo, hi))
    lab = pd.Series([s["label"] for s in sc])
    out = {"episodes_total": total, "bought": k, "not_bought_or_skipped": total - k - (1 if sample == "test4_2009_2026" else 0)}
    for L in ["TIMELY", "EARLY", "TOO EARLY", "LATE", "WRONG"]:
        out[L.lower().replace(" ", "_")] = int((lab == L).sum())
    if k:
        up3 = np.mean([s["up3"] for s in sc])
        out.update({
            "timely_pct": round(100 * out["timely"] / k, 1),
            "up3_pct": round(100 * up3, 1), "normal_up3_pct": round(100 * b["up3"], 1),
            "up3_edge_pts": round(100 * (up3 - b["up3"]), 1),
            "avg_3m_pct": round(100 * np.mean([s["r3"] for s in sc]), 1),
            "median_3m_pct": round(100 * np.median([s["r3"] for s in sc]), 1),
            "normal_avg_3m_pct": round(b["avg_r3"], 1),
            "avg_12m_pct": round(100 * np.mean([s["r12"] for s in sc]), 1),
            "avg_worst_drop_3m_pct": round(100 * np.mean([s["dd3"] for s in sc]), 1),
            "worst_3m_pct": round(100 * min(s["r3"] for s in sc), 1),
            "avg_invested": round(float(np.mean([s["invested"] for s in sc])), 2),
            "rohit_bar": ("Few episodes (%d), not yet judged" % k) if k < 8 else
            ("PASS: 10+ pts over normal on 8+ episodes" if 100 * (up3 - b["up3"]) >= 10 else "under 10 pts over normal"),
        })
    return out


BASES: dict = {}


def run():
    long_rows, cat_rows = [], []
    for vid, rnd, date, name, logic, insp, nums, fit, files in V:
        cat = {"version": vid, "round": rnd, "date_tested": date, "name": name, "logic": logic,
               "inspiration": insp, "numbers_used": nums, "fitting_check": fit}
        for sample in SAMPLES:
            src, key = next(((s, k) for s, k in files.items() if k), (None, None))
            if vid == "V7":
                src, key = "r2", "V7"
            rows = episodes_for(src, key, sample)
            if rows is None:
                cat[f"{sample}"] = "not tested"
                continue
            m = metrics(rows, sample)
            long_rows.append({"version": vid, "name": name, "sample": sample, **m})
            if m["bought"]:
                cat[sample] = (f"timely {m['timely']}/{m['bought']} of {m['episodes_total']} eps; "
                               f"up3M {m['up3_pct']}% ({m['up3_edge_pts']:+} pts); avg3M {m['avg_3m_pct']:+}%; "
                               f"avg12M {m['avg_12m_pct']:+}%; {m['rohit_bar']}")
            else:
                cat[sample] = "bought 0"
        cat_rows.append(cat)
    verdict = {
        "V0": "Reference", "S7-TREND": "Rejected: removes good post-2009 buys",
        "S7-VOLTURN": "Rejected: mostly too early", "S7-CREDITTURN": "Rejected: mostly late",
        "V1": "Helps pre-2009 only; hurts Test 4", "V2": "Helps 2007-08 only; never on after 2009",
        "V3": "Helps pre-2009 only; hurts Test 4", "V4": "Rejected: late", "V5": "Rejected: late",
        "V6": "Rejected: late / few buys", "V7": "Best simple rule after 2009",
        "V8": "No gain over V0", "W1": "Safer, about half the profit (cash)", "W2": "Rejected: late",
        "W3": "Best full-history skip rule; costs 2 good Test 4 buys", "W4": "Safer W3, less profit",
        "W5": "Same as V7 (staging is robust)", "W6": "Rejected", "W7": "Rejected", "W8": "Rejected: late",
        "W9": "Rejected: late", "Y1": "Better than V0 pre-2009, not than W3",
        "Y2": "Pre-2009 losses removed; costs 2 good Test 4 buys",
        "Y3": "Rejected: skips half the good post-2009 buys", "Y4": "Rejected: as Y3",
        "Y5": "Rejected: as Y3",
        "Y6": "Best full-history buy-more rule; = V7 after 2009 on live; costs 2 good Test 4 buys",
    }
    cat = pd.DataFrame(cat_rows)
    cat["verdict"] = cat.version.map(verdict)
    cat.to_csv(RES / "b_versions_catalog.csv", index=False)
    pd.DataFrame(long_rows).to_csv(RES / "b_versions_metrics_long.csv", index=False)
    defs = [
        ("sample", "live_* = live B rule (VIX>=25 & top 20%, HY>=400bps AND top 20%, no CFTC); test4 = Rohit's written rule (VIX>=28 & top 20%, HY>=400bps OR top 20%). Years in the name. 1997-2009 is the pre-2009 split of the full live sample."),
        ("episodes_total", "B episodes in the sample (fires grouped by the engine's 4 weeks + 10 days rule). Test 4 has 12, of which Nov 2026 is not matured."),
        ("bought", "Episodes where the version actually bought and that have 12 months of data after the buy."),
        ("TIMELY", "Never more than 5% below the price paid (average price for staged versions) over the next 12 months, SPX higher 12 months later, and the buy not more than 5% above the lowest close of the prior 3 months. Daily closes."),
        ("EARLY / TOO EARLY", "Higher after 12 months, but the worst close in those 12 months was 5-10% (EARLY) or more than 10% (TOO EARLY) below the price paid."),
        ("LATE", "Price paid more than 5% above the lowest close of the 3 months before the first fire: the bounce had already started."),
        ("WRONG", "SPX lower 12 months after the first fire than the price paid."),
        ("up3_pct", "Share of bought episodes where the position was higher 63 trading days (about 3 months) after each buy, by any amount. Staged versions: average of the tranches' 3-month returns, cash counted as 0."),
        ("normal_up3_pct", "Same measure on every trading day of the sample: the 'its own normal' in Rohit's bar."),
        ("up3_edge_pts", "up3_pct minus normal_up3_pct, in percentage points."),
        ("rohit_bar", "Rohit 11 Dec: 10+ points over its own normal on 8+ episodes goes live. Under 8 episodes: 'Few episodes (n), not yet judged' (never a fail)."),
        ("avg_3m_pct / median_3m_pct", "Average and median SPX return 3 months after the buy, on the whole intended position (cash = 0)."),
        ("avg_12m_pct", "Average return from the price(s) paid to 12 months after the first fire."),
        ("avg_worst_drop_3m_pct", "Average of the worst close within 3 months after each buy, vs the price paid: the pain sat through."),
        ("worst_3m_pct", "The single worst 3-month result."),
        ("avg_invested", "Share of the intended position actually bought (below 1 only for keep-cash versions)."),
        ("fitting_check", "How the idea was formed: written down before the run, the source of each number, and whether the idea came from the same data it is tested on (in-sample). Rohit asked for sensible logic, not fitting."),
    ]
    pd.DataFrame(defs, columns=["metric", "meaning"]).to_csv(RES / "b_versions_metric_definitions.csv", index=False)
    return cat


if __name__ == "__main__":
    c = run()
    print(c[["version", "name", "verdict"]].to_string(index=False))
