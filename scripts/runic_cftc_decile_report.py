"""Rohit 15 Oct item 1f: CFTC net / open interest decile report for the Runic legs.

Uses the restated E-mini-equivalent TFF series (2006-06-13 onward) and Rohit's 9 Oct method:
net position divided by open interest, ranked against full history. Writes:

  docs/ssi_validation/rohit_15oct_runic/1f_cftc_netoi_report.md
  docs/ssi_validation/rohit_15oct_runic/1f_decile_share.csv
  docs/ssi_validation/rohit_15oct_runic/1f_percentile_cut_values.csv
  docs/ssi_validation/rohit_15oct_runic/1f_fm_rm_netoi_since_2006.png

Run: .venv/bin/python scripts/runic_cftc_decile_report.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.sentiment_superindex.analysis.cftc_netoi_rerun import load_netoi  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_15oct_runic"
CUTS = [15, 50, 85, 95]
BREAK = pd.Timestamp("2023-05-02")


def md_table(df: pd.DataFrame) -> str:
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for idx, row in df.iterrows():
        lines.append("| " + " | ".join([str(idx)] + [f"{v:g}" for v in row.values]) + " |")
    return "\n".join(lines)


def decile_share(pct: pd.Series) -> pd.Series:
    bins = list(range(0, 101, 10))
    labels = [f"{a}-{a + 10}" for a in bins[:-1]]
    cat = pd.cut(pct, bins=bins, labels=labels, include_lowest=True)
    return (cat.value_counts(normalize=True).reindex(labels).fillna(0) * 100).round(1)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_netoi()
    last = df.index.max()
    last3 = df.loc[last - pd.Timedelta(weeks=156):]

    share = pd.DataFrame(
        {
            "FM full sample": decile_share(df["fm_pct"]),
            "FM last 3y": decile_share(last3["fm_pct"]),
            "RM full sample": decile_share(df["rm_pct"]),
            "RM last 3y": decile_share(last3["rm_pct"]),
        }
    )
    share.index.name = "full-history percentile decile"
    share.to_csv(OUT / "1f_decile_share.csv")

    cuts = pd.DataFrame(
        {
            "FM net/OI": [df["fm_oi"].quantile(c / 100) for c in CUTS],
            "RM net/OI": [df["rm_oi"].quantile(c / 100) for c in CUTS],
        },
        index=[f"{c}th" for c in CUTS],
    ).round(4)
    cuts.index.name = "percentile"
    cuts.to_csv(OUT / "1f_percentile_cut_values.csv")

    def last_at_or_above(level: float) -> str:
        hits = df.index[df["fm_pct"] >= level]
        return hits.max().strftime("%Y-%m-%d") if len(hits) else "never"

    last85, last95 = last_at_or_above(85), last_at_or_above(95)
    cur = df.iloc[-1]

    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.plot(df.index, df["fm_oi"] * 100, label="Fast Money (Leveraged Funds) net / OI", color="#c0392b", lw=1.2)
    ax.plot(df.index, df["rm_oi"] * 100, label="Real Money (Asset Managers) net / OI", color="#2471a3", lw=1.2)
    for c, style in ((15, ":"), (85, "--"), (95, "-.")):
        ax.axhline(df["fm_oi"].quantile(c / 100) * 100, color="#c0392b", ls=style, lw=0.8, alpha=0.7,
                   label=f"FM {c}th pctile (full history)")
    ax.axvline(BREAK, color="grey", lw=0.8, ls="--")
    ax.text(BREAK, ax.get_ylim()[1], " 2 May 2023 unit change (restated)", va="top", fontsize=8, color="grey")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_ylabel("net position as % of open interest")
    ax.set_title("S&P 500 TFF positioning, net / open interest, Jun 2006 to " + last.strftime("%d %b %Y"))
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "1f_fm_rm_netoi_since_2006.png", dpi=130)

    md = [
        "# CFTC net / open interest: deciles, cut values, last extremes (Rohit 15 Oct item 1f)",
        "",
        f"Series: restated S&P 500 TFF (E-mini equivalent), {df.index.min():%d %b %Y} to {last:%d %b %Y}, "
        f"{len(df)} weekly prints. Method (Rohit 9 Oct): net / open interest, percentile ranked against the "
        "full history. Classification look-ahead applies to the 2006 to 2009 rows (see SAMPLE_START.md).",
        "",
        f"Latest print {last:%d %b %Y}: FM net/OI {cur['fm_oi'] * 100:.2f}% = {cur['fm_pct']:.1f}th pctile; "
        f"RM net/OI {cur['rm_oi'] * 100:.2f}% = {cur['rm_pct']:.1f}th pctile.",
        "",
        "## Share of weeks in each decile (%)",
        "",
        "Full-sample shares are about 10% per decile by construction; the last-3y columns show where recent "
        "weeks actually sit on the full-history scale.",
        "",
        md_table(share),
        "",
        "## Net / OI values at the gate percentiles (full history)",
        "",
        md_table((cuts * 100).round(2).rename(columns=lambda c: c + " (%)")),
        "",
        "## Last time Fast Money was at or above the gates",
        "",
        f"- FM at or above the 85th percentile: last on **{last85}**",
        f"- FM at or above the 95th percentile: last on **{last95}**",
        "",
        "## Chart",
        "",
        "![FM and RM net/OI since 2006](1f_fm_rm_netoi_since_2006.png)",
        "",
        "Generated by `scripts/runic_cftc_decile_report.py`.",
    ]
    (OUT / "1f_cftc_netoi_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
