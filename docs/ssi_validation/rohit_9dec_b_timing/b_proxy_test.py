"""Rohit 11 Dec pt 2 and 13 Dec correction to pt 2: does B with a pre-2009 CFTC proxy earn the gate?

His 13 Dec rule: live B = live-detector legs WITHOUT CFTC. "Extend [B with CFTC] with the legacy COT
non-commercial net for S&P futures as a proxy, labelled as such. If B with CFTC then reaches 8+
episodes and beats normal by 10+ pts over the full sample, switch the live rule to the CFTC gate.
If not, keep the rule above."

FIXED BEFORE THE FIRST RUN (every version is reported, nothing is swept):
  Proxy      legacy COT (futures only) non-commercial net / open interest, rank over rolling 3 years,
             <= 15th, same inclusive rank and same release timing (that week's Friday close, holiday
             weeks the next Monday) as the real leg. Used ONLY before 12 Jun 2009; the real Leveraged
             Money rank is used from then on. NON-COMMERCIAL IS NOT FAST MONEY: it is a proxy.
  PRIMARY    big S&P 500 contract + E-mini / 5 (E-mini is one fifth of the big contract), because the
             live leg uses the consolidated S&P line.
  CHECK      big contract only.
  B          (ii) live: VIX>=25 & >=80th, HY>=400bps AND >=80th. (i) 30 Nov text: VIX>=28 & >=80th,
             HY>=400bps OR >=80th (Rohit dropped it on 13 Dec; shown for his 11 Dec question).
  HY timing  "same-day" = the basis of every number Rohit quoted; "lagged" = the previous session's
             value, what is known at the close (his 11 Dec point 3). Both reported.
  Measure    SPX up at 3M (63 sessions) from the first fire vs all days of the same sample.
             Episodes = engine rule (collapse). T1 / T2 = b_timing_test.py, unchanged.

Run: .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/b_proxy_test.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import b_timing_test as bt  # noqa: E402
from src.macro_intelligence.data import cftc_pull as cp  # noqa: E402
from src.macro_intelligence.engine.episodes import collapse  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "proxy"
REAL_START = pd.Timestamp("2009-06-12")


def legacy() -> pd.DataFrame:
    """Weekly net and OI for the big contract and for big + E-mini/5."""
    df = pd.concat(cp._read_zip_frames(cp._fetch_legacy_zips(1993, 2010)), ignore_index=True)
    col = lambda *c: cp._find_col(df, list(c))  # noqa: E731
    name = df[col("Market and Exchange Names", "Market_and_Exchange_Names")].astype(str).str.upper().str.strip()
    date = cp._parse_report_dates(df[col("As of Date in Form YYYY-MM-DD", "As_of_Date_In_Form_YYMMDD")])
    num = lambda *c: pd.to_numeric(df[col(*c)], errors="coerce")  # noqa: E731
    t = pd.DataFrame({"date": date, "name": name,
                      "net": num("Noncommercial Positions-Long (All)") - num("Noncommercial Positions-Short (All)"),
                      "oi": num("Open Interest (All)")}).dropna()
    big = t[t.name.str.startswith("S&P 500 STOCK INDEX")].groupby("date")[["net", "oi"]].last()
    mini = t[t.name.str.startswith("E-MINI S&P 500 STOCK INDEX")].groupby("date")[["net", "oi"]].last()
    return pd.DataFrame({"big_net": big.net, "big_oi": big.oi, "mini_net": mini.net, "mini_oi": mini.oi})


def rank3y(s: pd.Series) -> pd.Series:
    s = s.dropna().sort_index()
    out = {}
    for t, v in s.items():
        w = s[(s.index >= t - pd.DateOffset(years=3)) & (s.index <= t)]
        out[t] = 100.0 * (w <= v).sum() / len(w) if t >= s.index[0] + pd.DateOffset(years=3) else np.nan
    return pd.Series(out)


def on_days(rank: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    hol = set(USFederalHolidayCalendar().holidays("1993-01-01", "2011-12-31"))
    rel = []
    for t in rank.index:  # Friday of the report week; holiday week -> next Monday
        mon = t - pd.Timedelta(days=t.weekday())
        rel.append(mon + pd.Timedelta(days=7 if any(mon + pd.Timedelta(days=k) in hol for k in range(5)) else 4))
    s = pd.Series(rank.to_numpy(), index=pd.DatetimeIndex(rel))
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s.reindex(s.index.union(days)).ffill().reindex(days)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = bt.load()
    leg = legacy()
    leg["combined"] = (leg.big_net + leg.mini_net.fillna(0) / 5) / (leg.big_oi + leg.mini_oi.fillna(0) / 5)
    leg["big_only"] = leg.big_net / leg.big_oi
    ranks = {k: on_days(rank3y(leg[k]), d.index) for k in ("combined", "big_only")}
    leg.to_csv(OUT / "legacy_noncommercial_weekly.csv")
    info = {"legacy_first": str(leg.index.min().date()), "legacy_last": str(leg.index.max().date()),
            "reports_per_year": leg.big_net.dropna().groupby(leg.big_net.dropna().index.year).size().to_dict()}
    px = d.spx.to_numpy()
    t1 = bt.t1_arrays(px)
    pos = {t: i for i, t in enumerate(d.index)}
    up = (pd.Series(t1["r3"], index=d.index).dropna() > 0)

    for k, r in ranks.items():  # how good is the proxy where both exist?
        o = pd.concat([r, d.cftc], axis=1, keys=["p", "real"]).loc["2009-06-12":"2010-12-31"].dropna()
        both, one = ((o.p <= 15) & (o.real <= 15)).sum(), ((o.p <= 15) | (o.real <= 15)).sum()
        info[f"overlap_{k}"] = {"days": len(o), "rank_corr": round(float(o.p.corr(o.real, method="spearman")), 2),
                                "real_low_days": int((o.real <= 15).sum()), "proxy_low_days": int((o.p <= 15).sum()),
                                "both_low": int(both), "either_low": int(one)}

    rows, res = [], {}
    for hy in ("same-day", "lagged"):
        bps, pct = (d.hy_bps, d.hy_pct) if hy == "same-day" else (d.hy_bps.shift(1), d.hy_pct.shift(1))
        base = {"live": (d.vix >= 25) & (d.vix_pct >= 80) & (bps >= 400) & (pct >= 80),
                "text": (d.vix >= 28) & (d.vix_pct >= 80) & ((bps >= 400) | (pct >= 80))}
        gates = {"no CFTC": pd.Series(True, index=d.index), "CFTC real": d.cftc <= 15}
        for k, r in ranks.items():
            gates[f"CFTC proxy+real ({k})"] = r.where(d.index < REAL_START, d.cftc) <= 15
        for bname, b in base.items():
            for gname, g in gates.items():
                for start, end in (("2009-06-12", None), ("1997-01-02", None), ("1997-01-02", "2009-06-11")):
                    if (gname == "CFTC real" and start < "2009") or ("proxy" in gname and start > "2009"):
                        continue
                    f = (b & g).loc[start:end]
                    eps = collapse(list(f.index[f.values]))
                    era = "2009-06 on" if start > "2009" else "1997 on" if end is None else "1997 to Jun 2009"
                    key = f"{bname} | {gname} | {era} | HY {hy}"
                    r3 = []
                    for e in eps:
                        i = pos[e[0]]
                        days = [t for t in f.loc[e[0]:e[-1]].index if f[t]]
                        lb = [x for x in (bt.local_bottom(px, pos[t]) for t in days) if not np.isnan(x)]
                        r3.append(t1["r3"][i])
                        rows.append({"variant": key, "first_fire": e[0].date(), "last_fire": e[-1].date(),
                                     "fire_days": len(days), "cftc_basis": "none" if gname == "no CFTC" else
                                     "PROXY" if e[0] < REAL_START else "real",
                                     "spx_3m_pct": round(t1["r3"][i] * 100, 1), "T1": t1["label"][i],
                                     "T2": f"{int(sum(lb))} of {len(lb)}"})
                    m = [x for x in r3 if not np.isnan(x)]
                    norm = float(up.loc[start:end].mean())
                    h = sum(x > 0 for x in m)
                    labs = [t1["label"][pos[e[0]]] for e in eps]
                    res[key] = {"episodes": len(eps), "matured": len(m), "up3m": h,
                                "normal_pct": round(norm * 100, 1),
                                "edge_pts": round((h / len(m) - norm) * 100, 1) if m else None,
                                "avg3m": round(float(np.mean(m)) * 100, 1) if m else None,
                                "p": round(binomtest(h, len(m), norm, alternative="greater").pvalue, 2) if m else None,
                                "T1_timely": f"{labs.count('TIMELY')} of {sum(x != 'not matured' for x in labs)}"}
    pd.DataFrame(rows).to_csv(OUT / "episodes.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps({"info": info, "results": res}, indent=1, default=str))
    print(json.dumps(info, default=str))
    print(pd.DataFrame(res).T.to_string())
    e = pd.DataFrame(rows)
    for k in ("live | CFTC proxy+real (combined) | 1997 on | HY same-day", "live | CFTC proxy+real (big_only) | 1997 on | HY same-day",
              "live | CFTC proxy+real (combined) | 1997 on | HY lagged", "text | CFTC proxy+real (combined) | 1997 on | HY same-day"):
        print("==", k); print(e[e.variant == k].drop(columns="variant").to_string(index=False))


if __name__ == "__main__":
    main()
