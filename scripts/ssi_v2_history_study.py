"""Rohit 17 Dec 2026, P2: what happened after SSI v2 (ex-COT, RBSA kept) was at or below -0.80.

Read-only on ssi.db. Writes CSVs, a markdown summary and a chart to
docs/ssi_validation/rohit_17dec_ssi_v2/.

SSI v2 per stored row = (0.40 x L1 + 0.35 x L2 + 0.25 x 15% x RBSA) / 0.7875, the same arithmetic
as ``without_cot._cuts`` (effective layer weights in the numerator, nominal in the denominator).
Before RBSA exists (DBMF history starts 2019) Layer 3 has no non-COT input, so it drops out of both
sides: (0.40 x L1 + 0.35 x L2) / 0.75. Those rows are flagged ``l3_dropped``.

Episodes, not days: an episode starts on the first close at or below the threshold and ends on the
first close back above -0.60 (the long trigger). Forward SPX from the episode start close at 1, 4,
12 and 26 weeks (5, 20, 60, 130 trading days), plus the largest fall and rise within each window.
Base = the same figures from every trading day in the same period.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.sentiment_superindex.engine.without_cot import _SQL, _cuts, _rbsa_weight  # noqa: E402

DB = ROOT / "macro_intelligence/data/ssi/ssi.db"
SPX = ROOT / "macro_intelligence/data/ssi/yahoo/gspc.csv"
OUT = ROOT / "docs/ssi_validation/rohit_17dec_ssi_v2"
HORIZONS = {"1w": 5, "4w": 20, "12w": 60, "26w": 130}
EXIT = -0.60
THRESHOLDS = [-0.60, -0.70, -0.80, -0.90, -1.00]


def load_series() -> pd.DataFrame:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        rows = con.execute(_SQL, ("1900-01-01", "2100-01-01")).fetchall()
    finally:
        con.close()
    w = _rbsa_weight()
    recs = []
    for r in rows:
        v2, no_l3 = _cuts(r, w)
        recs.append({
            "date": pd.Timestamp(r[0]),
            "ssi_live": r[1],
            "ssi_v2": v2 if v2 is not None else no_l3,
            "l3_dropped": v2 is None,
        })
    df = pd.DataFrame(recs).set_index("date").sort_index()
    return df.dropna(subset=["ssi_v2"])


def load_spx() -> pd.Series:
    s = pd.read_csv(SPX, parse_dates=["date"]).set_index("date")["close"].astype(float)
    return s[~s.index.duplicated(keep="last")].sort_index()


def forward_table(spx: pd.Series, dates: list[pd.Timestamp]) -> pd.DataFrame:
    idx = spx.index
    vals = spx.values
    out = []
    for d in dates:
        i = idx.searchsorted(d)
        if i >= len(idx):
            continue
        rec = {"start": idx[i]}
        p0 = vals[i]
        for name, n in HORIZONS.items():
            if i + n < len(vals):
                window = vals[i + 1 : i + n + 1]
                rec[f"ret_{name}"] = (vals[i + n] / p0 - 1) * 100
                rec[f"maxfall_{name}"] = (window.min() / p0 - 1) * 100
                rec[f"maxrise_{name}"] = (window.max() / p0 - 1) * 100
            else:
                rec[f"ret_{name}"] = rec[f"maxfall_{name}"] = rec[f"maxrise_{name}"] = np.nan
        out.append(rec)
    return pd.DataFrame(out)


def episodes(series: pd.Series, threshold: float) -> pd.DataFrame:
    eps = []
    in_ep = False
    for d, v in series.items():
        if not in_ep and v <= threshold:
            in_ep, start, low, low_d = True, d, v, d
        elif in_ep:
            if v < low:
                low, low_d = v, d
            if v > EXIT:
                eps.append({"start": start, "end": d, "lowest": low, "lowest_date": low_d, "open": False})
                in_ep = False
    if in_ep:
        eps.append({"start": start, "end": None, "lowest": low, "lowest_date": low_d, "open": True})
    return pd.DataFrame(eps)


def summary(fwd: pd.DataFrame) -> dict[str, dict[str, float]]:
    res = {}
    for name in HORIZONS:
        r = fwd[f"ret_{name}"].dropna()
        res[name] = {
            "n": int(len(r)),
            "hit": float((r > 0).mean() * 100) if len(r) else np.nan,
            "mean": float(r.mean()) if len(r) else np.nan,
            "median": float(r.median()) if len(r) else np.nan,
            "worst": float(r.min()) if len(r) else np.nan,
            "best": float(r.max()) if len(r) else np.nan,
        }
    return res


def side_by_side(ep_sum, base_sum) -> pd.DataFrame:
    rows = []
    for name in HORIZONS:
        e, b = ep_sum[name], base_sum[name]
        rows.append({
            "horizon": name,
            "episodes": e["n"],
            "hit_pct": e["hit"], "base_hit_pct": b["hit"], "hit_diff_pts": e["hit"] - b["hit"],
            "mean_pct": e["mean"], "base_mean_pct": b["mean"], "mean_diff_pts": e["mean"] - b["mean"],
            "median_pct": e["median"], "base_median_pct": b["median"], "median_diff_pts": e["median"] - b["median"],
            "worst_pct": e["worst"], "best_pct": e["best"],
        })
    return pd.DataFrame(rows)


def category(n_eps: int, diff12: float) -> str:
    if np.isnan(diff12):
        return "no 12-week data"
    if diff12 >= 10 and n_eps >= 8:
        return "better-than-normal long signal"
    if diff12 >= 10:
        return "better than normal, small sample"
    return "no better than normal"


def run(series: pd.Series, spx: pd.Series, threshold: float, label: str) -> dict:
    eps = episodes(series, threshold)
    fwd = forward_table(spx, list(eps["start"])) if not eps.empty else pd.DataFrame()
    base = forward_table(spx, list(series.index))
    ep_sum = summary(fwd) if not fwd.empty else {h: {"n": 0, "hit": np.nan, "mean": np.nan, "median": np.nan, "worst": np.nan, "best": np.nan} for h in HORIZONS}
    sbs = side_by_side(ep_sum, summary(base))
    detail = eps.merge(fwd, on="start", how="left") if not eps.empty else eps
    diff12 = float(sbs.loc[sbs.horizon == "12w", "hit_diff_pts"].iloc[0])
    n12 = int(sbs.loc[sbs.horizon == "12w", "episodes"].iloc[0])
    return {"label": label, "threshold": threshold, "episodes": detail, "table": sbs,
            "n_eps": len(eps), "n12": n12, "diff12": diff12, "category": category(n12, diff12)}


def chart(df: pd.DataFrame, eps: pd.DataFrame, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(df.index, df["ssi_v2"], lw=0.8, color="#1f4e79", label="SSI v2 (ex-COT, RBSA kept)")
    ax.plot(df.index, df["ssi_live"], lw=0.6, color="#999999", alpha=0.7, label="Live SSI (with COT)")
    for _, e in eps.iterrows():
        end = e["end"] if pd.notna(e["end"]) else df.index[-1]
        ax.axvspan(e["start"], end, color="#2e8b57", alpha=0.25, lw=0)
    ax.axhline(-0.80, color="#2e8b57", ls="--", lw=0.8, label="-0.80 entry")
    ax.axhline(-0.60, color="#b8860b", ls=":", lw=0.8, label="-0.60 exit / long trigger")
    l3 = df.index[~df["l3_dropped"]]
    if len(l3):
        ax.axvline(l3[0], color="#888888", lw=0.6)
        ax.text(l3[0], ax.get_ylim()[1] * 0.92, " RBSA from here", fontsize=8, color="#555555")
    ax.set_title("SSI v2 over time, episodes at or below -0.80 shaded (end = first close above -0.60)")
    ax.legend(loc="lower left", fontsize=8)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def fmt_table(t: pd.DataFrame) -> str:
    cols = ["horizon", "episodes", "hit_pct", "base_hit_pct", "hit_diff_pts", "mean_pct", "base_mean_pct",
            "mean_diff_pts", "median_pct", "base_median_pct", "median_diff_pts", "worst_pct", "best_pct"]
    head = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    body = ""
    for _, r in t[cols].iterrows():
        body += "| " + " | ".join(
            str(r[c]) if c in ("horizon", "episodes") else ("" if pd.isna(r[c]) else f"{r[c]:+.1f}" if "diff" in c else f"{r[c]:.1f}")
            for c in cols) + " |\n"
    return head + body


def fmt_eps(e: pd.DataFrame) -> str:
    if e.empty:
        return "_no episodes_\n"
    cols = ["start", "end", "lowest", "lowest_date"] + [f"{k}_{h}" for h in HORIZONS for k in ("ret", "maxfall", "maxrise")]
    head = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    body = ""
    for _, r in e.iterrows():
        cells = []
        for c in cols:
            v = r.get(c)
            if c in ("start", "end", "lowest_date"):
                cells.append("open" if (c == "end" and (v is None or pd.isna(v))) else pd.Timestamp(v).strftime("%Y-%m-%d"))
            elif c == "lowest":
                cells.append(f"{v:.3f}")
            else:
                cells.append("" if pd.isna(v) else f"{v:+.1f}")
        body += "| " + " | ".join(cells) + " |\n"
    return head + body


def coverage_lines() -> list[str]:
    """Inputs with no score on more than 5% of a year's rows (SKEW is information only)."""
    import json

    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT date, payload_json FROM ssi_daily").fetchall()
    finally:
        con.close()
    n: dict[str, int] = {}
    miss: dict[str, dict[str, int]] = {}
    for d, pj in rows:
        y = d[:4]
        n[y] = n.get(y, 0) + 1
        layers = json.loads(pj).get("layers", {})
        for layer in ("layer1", "layer2", "layer3"):
            for k, v in (layers.get(layer, {}).get("components") or {}).items():
                if k != "skew" and v.get("norm") is None:
                    miss.setdefault(y, {})[k] = miss.setdefault(y, {}).get(k, 0) + 1
    out = []
    for y in sorted(n):
        gaps = {k: c for k, c in miss.get(y, {}).items() if c > 0.05 * n[y]}
        text = ", ".join(f"{k} missing {c} of {n[y]} days" for k, c in gaps.items()) or "all inputs present"
        out.append(f"- {y}: {text}")
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_series()
    spx = load_spx()
    runs = [run(df["ssi_v2"], spx, t, f"SSI v2 <= {t:.2f}") for t in THRESHOLDS]
    live = run(df["ssi_live"].dropna(), spx, -0.80, "Live SSI <= -0.80")
    v2_080 = next(r for r in runs if r["threshold"] == -0.80)
    chart(df, v2_080["episodes"], OUT / "ssi_v2_episodes_080.png")

    cat = {r["threshold"]: r["category"] for r in runs}
    stable = "stable" if cat[-0.70] == cat[-0.80] == cat[-0.90] else "unstable"
    beat = v2_080["diff12"] - live["diff12"] if not (np.isnan(v2_080["diff12"]) or np.isnan(live["diff12"])) else np.nan
    v2_hit = float(v2_080["table"].loc[v2_080["table"].horizon == "12w", "hit_pct"].iloc[0])
    live_hit = float(live["table"].loc[live["table"].horizon == "12w", "hit_pct"].iloc[0])
    switch = "recommend switching to SSI v2" if (live_hit == live_hit and v2_hit - live_hit >= 10) else "recommend keeping the live SSI"

    for r in runs + [live]:
        tag = r["label"].replace(" ", "_").replace("<=", "le").replace(".", "")
        r["table"].to_csv(OUT / f"{tag}__summary.csv", index=False)
        r["episodes"].to_csv(OUT / f"{tag}__episodes.csv", index=False)
    df.to_csv(OUT / "ssi_v2_daily.csv")

    first, last = df.index[0].date(), df.index[-1].date()
    rbsa_from = df.index[~df["l3_dropped"]][0].date()
    lines = [
        "# SSI v2 (ex-COT, RBSA kept): history after closes at or below -0.80",
        "",
        f"Rohit 17 Dec 2026, P2. Built {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC by `scripts/ssi_v2_history_study.py` (read-only on ssi.db).",
        "",
        f"- Date range: {first} to {last} ({len(df)} trading days). SPX = ^GSPC closes. Forward windows need the full horizon, so late episodes have fewer horizons.",
        f"- SSI v2 = (0.40 x L1 + 0.35 x L2 + 0.25 x 15% x RBSA) / 0.7875 from {rbsa_from}. Before that RBSA (DBMF) does not exist, so Layer 3 drops out: (0.40 x L1 + 0.35 x L2) / 0.75.",
        "- Episode = first close at or below the threshold, ends on the first close back above -0.60. Hit = SPX up over the horizon. Base = every trading day in the same period.",
        "- Live SSI = the stored composite with COT. Since 17 Dec its COT inputs are net / open interest ranked over the last 156 released weeks (item 3b-3d), and the whole history was rebuilt on that basis. SSI v2 has no COT, so it is unchanged.",
        "",
        "## Decision rules",
        "",
    ]
    for r in runs:
        lines.append(f"- {r['label']}: {r['n_eps']} episodes ({r['n12']} with 12-week data), 12-week hit {r['diff12']:+.1f} pts vs base -> **{r['category']}**")
    lines.append(f"- {live['label']}: {live['n_eps']} episodes ({live['n12']} with 12-week data), 12-week hit {live['diff12']:+.1f} pts vs base -> **{live['category']}**")
    lines += [
        f"- Stability: -0.70 = {cat[-0.70]}, -0.80 = {cat[-0.80]}, -0.90 = {cat[-0.90]} -> **{stable}**",
        f"- v2 vs live at -0.80, 12-week hit: {v2_hit:.1f}% vs {live_hit:.1f}% ({v2_hit - live_hit:+.1f} pts) -> **{switch}**",
        "",
    ]
    era = df.loc[str(rbsa_from):]
    lines += ["## Check: RBSA years only", ""]
    for col, name in (("ssi_v2", "SSI v2"), ("ssi_live", "Live SSI")):
        rr = run(era[col].dropna(), spx, -0.80, name)
        t = rr["table"].set_index("horizon").loc["12w"]
        lines.append(f"- {name} <= -0.80 from {rbsa_from}: {rr['n_eps']} episodes, 12-week hit {t.hit_pct:.1f}% vs base "
                     f"{t.base_hit_pct:.1f}% ({t.hit_diff_pts:+.1f} pts), median {t.median_pct:+.1f}% vs {t.base_median_pct:+.1f}%")
    lines.append("")
    lines += ["## Data used (item g)", "", *coverage_lines(), "",
              "- CNN Fear & Greed: corrected history in (real CNN API values from 2012-05-25; no proxy rows).",
              "- ICE HY OAS: not an SSI input, so it does not affect these results (it matters only for the item 5b(ii) test).",
              "- Percentiles: the SSI and every input use true ranks (share of the window at or below today), not min-max scaling. Episodes here use levels, not percentiles.",
              "- Result: uses corrected data.", ""]
    for r in runs + [live]:
        lines += [f"## {r['label']}", "", "Episodes vs base:", "", fmt_table(r["table"]), "Episodes:", "", fmt_eps(r["episodes"])]
    (OUT / "README.md").write_text("\n".join(lines))
    print("\n".join(lines[:20 + len(runs)]))


if __name__ == "__main__":
    main()
