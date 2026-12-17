"""Rohit 17 Dec 2026, item 5: new COT / positioning tests (report only, nothing changes the score).

Same method as the squeeze / liquidity-exit re-run: distinct episodes, not weeks (consecutive
qualifying weeks form one episode, dated by its first week); mean and median; every dated instance
listed; forward SPX at 1, 4 and 12 weeks against the base (every week in the same period).
COT readings are dated by their RELEASE (cot_release.release_date), so nothing is used before it
was public.

5a  Rolling 1-year correlation of weekly changes in net/OI, 2010 on: Leveraged Funds vs Asset
    Managers, Leveraged Funds vs Dealers, Asset Managers vs Dealers. -0.5 or lower = mirrors.
5b  Fast Money "less short" (3-year net/OI rank >= 80th) split into case A / case B by
    (i) NAAIM below / above its rolling 3-year median, (ii) VIX >= 20 or HY >= 400bp / both calm.
    Sensitivity: "less short" read as the 4-week change in net/OI in its top quintile (covering).
5c  Layer 3 three ways, RBSA kept: as now; Fast Money + Real Money; Fast Money only. Composite
    episodes at or below -0.80 (exit above -0.60), as in P2.
5d  FINRA margin debt (monthly, report only): year-on-year change in its bottom / top quintile.
    ICI weekly flows: not downloadable (ici.org returns 403 to scripts); needs a manual file.

Writes docs/ssi_validation/rohit_17dec_cot_tests/.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.macro_intelligence.config import load_config  # noqa: E402
from src.macro_intelligence.data.cftc_pull import (  # noqa: E402
    _component_frames,
    _download_frames,
    _find_col,
    _parse_report_dates,
    fetch_cftc_net_oi,
)
from src.macro_intelligence.data.cot_release import release_date  # noqa: E402
from src.sentiment_superindex.data.cftc_ssi import _rolling_percentile_rank  # noqa: E402

OUT = ROOT / "docs/ssi_validation/rohit_17dec_cot_tests"
SPX = ROOT / "macro_intelligence/data/ssi/yahoo/gspc.csv"
NAAIM = ROOT / "macro_intelligence/data/ssi/naaim_exposure.csv"
RUNIC = ROOT / "macro_intelligence/data/runic.db"
SSI_DB = ROOT / "macro_intelligence/data/ssi/ssi.db"
H_WEEKS = {"1w": 1, "4w": 4, "12w": 12}


# ---------------------------------------------------------------- data
def spx() -> pd.Series:
    s = pd.read_csv(SPX, parse_dates=["date"]).set_index("date")["close"].astype(float)
    return s[~s.index.duplicated(keep="last")].sort_index()


def group_net(col_long: list[str], col_short: list[str]) -> pd.Series:
    """Net position for one trader group in E-mini equivalents (config contract weights)."""
    df = _download_frames(2006)
    weights = load_config().get("cftc", {}).get("contract_weights") or {}
    _, date_col, names = _component_frames(df)
    lc, sc = _find_col(df, col_long), _find_col(df, col_short)
    dates = _parse_report_dates(df[date_col])
    total = None
    for label, w in weights.items():
        mask = names.str.lower() == str(label).strip().lower()
        if not mask.any():
            continue
        sub = df.loc[mask]
        v = pd.to_numeric(sub[lc], errors="coerce") - pd.to_numeric(sub[sc], errors="coerce")
        leg = pd.Series(v.values, index=pd.DatetimeIndex(dates.loc[mask])).dropna().groupby(level=0).last() * float(w)
        total = leg if total is None else total.add(leg, fill_value=0.0)
    return total.sort_index()


def oi_series() -> pd.Series:
    fm = fetch_cftc_net_oi()
    from src.macro_intelligence.data.cftc_pull import fetch_cftc_fast_money_net

    net = fetch_cftc_fast_money_net()
    return (net / fm).dropna()  # open interest implied by FM net / (net/OI)


def runic_series(var_id: str) -> pd.Series:
    con = sqlite3.connect(f"file:{RUNIC}?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT date, raw_value FROM daily_readings WHERE var_id=? AND raw_value IS NOT NULL ORDER BY date", (var_id,)).fetchall()
    finally:
        con.close()
    s = pd.Series({pd.Timestamp(d): float(v) for d, v in rows})
    return s[~s.index.duplicated(keep="last")].sort_index()


def at(series: pd.Series, d: pd.Timestamp) -> float:
    s = series.loc[:d]
    return float(s.iloc[-1]) if not s.empty else np.nan


# ---------------------------------------------------------------- episode statistics
def forward(px: pd.Series, d: pd.Timestamp) -> dict[str, float]:
    i = px.index.searchsorted(d)
    out = {}
    for h, w in H_WEEKS.items():
        n = 5 * w
        if i < len(px) and i + n < len(px):
            win = px.values[i + 1 : i + n + 1]
            p0 = px.values[i]
            out[f"ret_{h}"] = (px.values[i + n] / p0 - 1) * 100
            out[f"maxfall_{h}"] = (win.min() / p0 - 1) * 100
            out[f"maxrise_{h}"] = (win.max() / p0 - 1) * 100
        else:
            out[f"ret_{h}"] = out[f"maxfall_{h}"] = out[f"maxrise_{h}"] = np.nan
    return out


def episodes(flags: pd.Series) -> list[pd.Timestamp]:
    """First date of each run of consecutive True weekly flags."""
    starts, prev = [], False
    for d, f in flags.items():
        if f and not prev:
            starts.append(d)
        prev = bool(f)
    return starts


def stats(px: pd.Series, dates: list[pd.Timestamp]) -> tuple[pd.DataFrame, dict[str, dict[str, float]]]:
    rows = [{"date": d, **forward(px, d)} for d in dates]
    df = pd.DataFrame(rows)
    summ = {}
    for h in H_WEEKS:
        r = df[f"ret_{h}"].dropna() if not df.empty else pd.Series(dtype=float)
        summ[h] = {"n": int(len(r)), "hit": float((r > 0).mean() * 100) if len(r) else np.nan,
                   "mean": float(r.mean()) if len(r) else np.nan, "median": float(r.median()) if len(r) else np.nan}
    return df, summ


def table(rows: list[tuple[str, int, dict, dict]]) -> list[str]:
    out = ["| Set | Episodes | 1w hit | 4w hit | 12w hit | 12w vs base | 12w mean | 12w median | base 12w hit |", "|---|---|---|---|---|---|---|---|---|"]
    for name, n, s, b in rows:
        out.append(
            f"| {name} | {n} | {s['1w']['hit']:.0f}% | {s['4w']['hit']:.0f}% | {s['12w']['hit']:.0f}% | "
            f"{s['12w']['hit'] - b['12w']['hit']:+.1f} | {s['12w']['mean']:+.1f}% | {s['12w']['median']:+.1f}% | {b['12w']['hit']:.0f}% |"
        )
    return out


def few(n: int) -> str:
    return f"Few episodes ({n}), not yet judged" if n < 8 else ""


# ---------------------------------------------------------------- 5a
def test_5a(lines: list[str]) -> None:
    lf = group_net(["Lev_Money_Positions_Long_All"], ["Lev_Money_Positions_Short_All"])
    am = group_net(["Asset_Mgr_Positions_Long_All"], ["Asset_Mgr_Positions_Short_All"])
    dl = group_net(["Dealer_Positions_Long_All"], ["Dealer_Positions_Short_All"])
    oi = oi_series()
    df = pd.DataFrame({"lf": lf, "am": am, "dl": dl}).join(oi.rename("oi"), how="inner")
    df = df.loc["2010-01-01":]
    ratio = df[["lf", "am", "dl"]].div(df["oi"], axis=0)
    ch = ratio.diff().dropna()
    pairs = {"Lev Funds vs Asset Mgrs": ("lf", "am"), "Lev Funds vs Dealers": ("lf", "dl"), "Asset Mgrs vs Dealers": ("am", "dl")}
    roll = pd.DataFrame({k: ch[a].rolling(52).corr(ch[b]) for k, (a, b) in pairs.items()}).dropna()
    roll.to_csv(OUT / "5a_rolling_1y_correlations.csv")
    lines += ["## 5a. Who do Leveraged Funds mirror? (rolling 1-year correlation of weekly changes in net/OI, 2010 on)", "",
              "| Pair | Full-sample corr | Rolling 1y median | Rolling 1y latest | Share of weeks <= -0.5 | Reading |", "|---|---|---|---|---|---|"]
    for k, (a, b) in pairs.items():
        full = ch[a].corr(ch[b])
        r = roll[k]
        mirrors = "mirrors (<= -0.5)" if r.median() <= -0.5 else "does not mainly mirror"
        lines.append(f"| {k} | {full:+.2f} | {r.median():+.2f} | {r.iloc[-1]:+.2f} ({r.index[-1].date()}) | {(r <= -0.5).mean() * 100:.0f}% | {mirrors} |")
    # Rohit's 13 Oct -> 8 Dec E-mini figures, verified from the raw file (E-mini line only).
    raw = _download_frames(2025)
    _, date_col, names = _component_frames(raw)
    mask = names.str.upper() == "E-MINI S&P 500 - CHICAGO MERCANTILE EXCHANGE"
    sub = raw.loc[mask].copy()
    sub["d"] = _parse_report_dates(sub[date_col]).values
    lines += ["", "E-mini line only, verified from the raw CFTC file (Rohit's item 1 figures):", "", "| Date | Lev Funds net | Asset Mgr net | Dealer net |", "|---|---|---|---|"]
    for d in ("2026-10-13", "2026-12-08"):
        r = sub[sub["d"] == pd.Timestamp(d)]
        if r.empty:
            continue
        r = r.iloc[-1]
        lfn = int(r["Lev_Money_Positions_Long_All"] - r["Lev_Money_Positions_Short_All"])
        amn = int(r["Asset_Mgr_Positions_Long_All"] - r["Asset_Mgr_Positions_Short_All"])
        dln = int(r["Dealer_Positions_Long_All"] - r["Dealer_Positions_Short_All"])
        lines.append(f"| {d} | {lfn:,} | {amn:,} | {dln:,} |")
    lines.append("")


# ---------------------------------------------------------------- 5b
def test_5b(lines: list[str], px: pd.Series) -> None:
    fm = fetch_cftc_net_oi()
    pct = _rolling_percentile_rank(fm, 156).dropna()
    chg4 = fm.diff(4)
    chg_pct = _rolling_percentile_rank(chg4.dropna(), 156).dropna()
    rel = pd.DatetimeIndex([release_date(d) for d in pct.index])
    naaim = pd.read_csv(NAAIM, parse_dates=["date"]).set_index("date")["exposure"].astype(float).sort_index()
    naaim_med = naaim.rolling(156, min_periods=52).median()
    vix, hy = runic_series("VIX"), runic_series("HY")
    hy_bp = hy * 100 if hy.dropna().median() < 50 else hy  # percent -> bp when stored in %
    rows = []
    for d, r in zip(pct.index, rel):
        rows.append({"pos": d, "rel": r, "pct": float(pct.loc[d]), "chg_pct": float(chg_pct.get(d, np.nan)),
                     "naaim": at(naaim, r), "naaim_med": at(naaim_med, r), "vix": at(vix, r), "hy_bp": at(hy_bp, r)})
    w = pd.DataFrame(rows).set_index("rel").sort_index()
    w = w[w.index <= px.index.max()]
    w.to_csv(OUT / "5b_weekly_panel.csv")
    base_dates = list(w.index)
    _, base = stats(px, base_dates)

    def block(title: str, less_short: pd.Series) -> None:
        stress = (w["vix"] >= 20) | (w["hy_bp"] >= 400)
        sets = {
            "Unconditional": less_short,
            "(i) A: NAAIM below median": less_short & (w["naaim"] < w["naaim_med"]),
            "(i) B: NAAIM above median": less_short & (w["naaim"] >= w["naaim_med"]),
            "(ii) A: VIX >= 20 or HY >= 400bp": less_short & stress,
            "(ii) B: VIX < 20 and HY < 400bp": less_short & ~stress,
        }
        tab, summaries = [], {}
        for name, flags in sets.items():
            eps = episodes(flags.fillna(False))
            detail, s = stats(px, eps)
            detail.to_csv(OUT / f"5b_{title.split()[0]}_{name.split(':')[0].replace(' ', '').replace('(', '').replace(')', '')}_{'A' if ' A' in name else 'B' if ' B' in name else 'U'}.csv", index=False)
            tab.append((name, len(eps), s, base))
            summaries[name] = (len(eps), s)
        lines.extend([f"### {title}", "", *table(tab), ""])
        unc = summaries["Unconditional"][1]["12w"]["hit"]
        by_version: dict[str, float] = {}
        for name in list(sets)[1:]:
            n, s = summaries[name]
            gap = s["12w"]["hit"] - unc
            n12 = s["12w"]["n"]
            note = few(n12)
            lines.append(f"- {name}: 12w hit {s['12w']['hit']:.0f}% vs unconditional {unc:.0f}% ({gap:+.1f} pts), {n12} episodes with 12w data" + (f" -- {note}" if note else ""))
            if abs(gap) >= 10 and n12 >= 8:
                version = "(i) NAAIM" if name.startswith("(i)") else "(ii) market conditions"
                by_version[version] = max(by_version.get(version, 0.0), abs(gap))
        if by_version:
            best = max(by_version, key=by_version.get)
            lines.append(f"- **Candidate: version {best}** (largest gap {by_version[best]:.1f} pts vs unconditional; " + ("both versions pass, larger gap picked" if len(by_version) > 1 else "the other version does not pass") + ").")
        else:
            lines.append("- **No version beats unconditional Fast Money by 10+ points with 8+ episodes: Fast Money stays at zero weight.**")
        lines.append("")

    lines += ["## 5b. Fast Money read with a case A / case B signal", "",
              "\"Less short\" = Fast Money 3-year net/OI rank at or above the 80th, dated at the report's release. "
              "Case A should lean long (hit = SPX up), case B short. Base = every release week in the same period.", ""]
    lines += ["HY = ICE BofA HY OAS (BAMLH0A0HYM2, FRED archive copy) in runic.db; 5 proxy rows in 2010-2015 remain (out of 4,690). VIX = ^VIX close.", ""]
    block("Level: Fast Money rank >= 80th", w["pct"] >= 80)
    block("Change: 4-week change in net/OI in its top quintile", w["chg_pct"] >= 80)


# ---------------------------------------------------------------- 5c
def test_5c(lines: list[str], px: pd.Series) -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import json

    from ssi_v2_history_study import run

    con = sqlite3.connect(f"file:{SSI_DB}?mode=ro", uri=True)
    try:
        raw = con.execute("SELECT date, ssi_level, payload_json FROM ssi_daily ORDER BY date").fetchall()
    finally:
        con.close()
    variants = {
        "as now (FM, RM, FM-RM, RBSA)": {"cftc_fm_net": 0.35, "cftc_rm_net": 0.30, "rm_fm_div": 0.20, "rbsa_cta": 0.15},
        "FM + RM (+ RBSA)": {"cftc_fm_net": 0.35, "cftc_rm_net": 0.30, "rbsa_cta": 0.15},
        "FM only (+ RBSA)": {"cftc_fm_net": 0.35, "rbsa_cta": 0.15},
    }
    recs = []
    for d, live, pj in raw:
        p = json.loads(pj)
        L = p["layers"]
        num = den = 0.0
        ok = True
        for k in ("layer1", "layer2"):
            s, e, wt = L[k].get("score"), L[k].get("effective_weight"), L[k].get("weight")
            if s is None or not wt:
                ok = False
                break
            num += float(e) * float(s)
            den += float(wt)
        if not ok:
            continue
        comps = L["layer3"].get("components", {})
        w3 = float(L["layer3"].get("weight") or 0.25)
        rec = {"date": pd.Timestamp(d), "live": live}
        for name, wts in variants.items():
            avail = {k: v for k, v in wts.items() if comps.get(k, {}).get("norm") is not None}
            if not avail:
                rec[name] = num / den
                continue
            l3 = sum(float(comps[k]["norm"]) * v for k, v in avail.items()) / sum(avail.values())
            rec[name] = (num + w3 * l3) / (den + w3)
        recs.append(rec)
    df = pd.DataFrame(recs).set_index("date")
    df.to_csv(OUT / "5c_layer3_variants_daily.csv")
    lines += ["## 5c. Layer 3 three ways (RBSA kept), composite episodes at or below -0.80, exit above -0.60", "",
              f"Check: 'as now' recomputed vs stored live SSI, correlation {df['as now (FM, RM, FM-RM, RBSA)'].corr(df['live']):.3f}.", "",
              "| Variant | Episodes | 12w hit | Base | vs base | 12w mean | 12w median |", "|---|---|---|---|---|---|---|"]
    res = {}
    for name in variants:
        r = run(df[name].dropna(), px, -0.80, name)
        t = r["table"].set_index("horizon").loc["12w"]
        res[name] = (r["n12"], t.hit_pct)
        lines.append(f"| {name} | {r['n_eps']} | {t.hit_pct:.1f}% | {t.base_hit_pct:.1f}% | {t.hit_diff_pts:+.1f} | {t.mean_pct:+.1f}% | {t.median_pct:+.1f}% |")
    simplest = "FM only (+ RBSA)"
    keep = simplest
    for name in ("FM + RM (+ RBSA)", "as now (FM, RM, FM-RM, RBSA)"):
        if res[name][1] - res[keep][1] >= 10:
            keep = name
    lines += ["", f"- Rule (keep the simplest unless a fuller one beats it by 10+ pts on 12w hit): **keep {keep}**.", ""]


# ---------------------------------------------------------------- 5d
def test_5d(lines: list[str], px: pd.Series, finra_xlsx: Path | None) -> None:
    lines += ["## 5d. Possible new positioning inputs (report only, no weight)", ""]
    if finra_xlsx is None or not finra_xlsx.exists():
        lines += ["- FINRA margin debt: file not available.", ""]
    else:
        m = pd.read_excel(finra_xlsx, sheet_name=0)
        m = m.rename(columns={m.columns[0]: "month", m.columns[1]: "debit"})
        m["month"] = pd.to_datetime(m["month"].astype(str) + "-01")
        m = m.dropna(subset=["debit"]).set_index("month").sort_index()["debit"].astype(float)
        yoy = (m / m.shift(12) - 1) * 100
        # FINRA publishes the month's figure around the third week of the next month.
        pub = pd.Series(yoy.values, index=[d + pd.offsets.MonthEnd(0) + pd.Timedelta(days=20) for d in yoy.index]).dropna()
        pub = pub[pub.index <= px.index.max()]
        rank = pub.rolling(36, min_periods=24).apply(lambda v: float((v <= v[-1]).mean() * 100), raw=True).dropna()
        base_dates = list(rank.index)
        _, base = stats(px, base_dates)
        rows = []
        for name, flags in (("Margin debt YoY bottom quintile (deleveraging)", rank <= 20), ("Margin debt YoY top quintile (leverage building)", rank >= 80)):
            eps = episodes(flags)
            detail, s = stats(px, eps)
            detail.to_csv(OUT / f"5d_margin_{'low' if 'bottom' in name else 'high'}.csv", index=False)
            rows.append((name, len(eps), s, base))
        lines += [f"FINRA customer margin debit balances, monthly {m.index.min():%b %Y} to {m.index.max():%b %Y}; YoY change ranked over 3 years; dated ~20 days after month end (publication).", "", *table(rows), ""]
    lines += ["- ICI weekly equity fund flows: not tested. ici.org refuses automated downloads (HTTP 403); a manually saved file would let this run.", ""]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    px = spx()
    finra = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if finra is not None and finra.exists():
        (OUT / "finra_margin_statistics.xlsx").write_bytes(finra.read_bytes())
        finra = OUT / "finra_margin_statistics.xlsx"
    elif (OUT / "finra_margin_statistics.xlsx").exists():
        finra = OUT / "finra_margin_statistics.xlsx"
    lines = ["# COT and positioning tests (Rohit 17 Dec 2026, item 5)", "",
             f"Built {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC by `scripts/cot_positioning_tests.py`. Report only; nothing here changes the score.",
             "Episodes, not weeks; hit = SPX up over the horizon; base = every week in the same period. Fewer than 8 episodes: \"Few episodes (n), not yet judged\".", ""]
    test_5a(lines)
    test_5b(lines, px)
    test_5c(lines, px)
    test_5d(lines, px, finra)
    (OUT / "README.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
