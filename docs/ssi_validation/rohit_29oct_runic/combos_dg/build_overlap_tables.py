"""Readable dated episode lists for recommended D and D-confirmed, with a "D active?" overlap column.

Rohit 16 Nov, item 2: "first and last fire date, leg values on the first fire, and SPX 1W / 2W / 1M / 3M.
For each D-confirmed episode, please also say whether recommended D was active on that date."

Run from the repo root:
    .venv/bin/python docs/ssi_validation/rohit_29oct_runic/combos_dg/build_overlap_tables.py
Writes d_dconfirmed_episode_tables.md next to this file. Same rules and episode collapse as build_tables.py
(D_recommended and D_escalation_flag); read-only on the DB (uses inputs_snapshot.csv through combos_dg_study.load).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import combos_dg_study as S  # noqa: E402

d = S.load()
dD = d[d.index >= S.D_START]
dates = dD.index
fire_d = S.d_fire(dD, 1.18, "stored_pctile", 95, 15, 2, True)          # recommended D
fire_c = S.d_fire(dD, 1.10, "netoi_3y_pctile", 95, 18, 3, False)       # D-confirmed
eps_d, eps_c = S.episodes(fire_d, dates), S.episodes(fire_c, dates)


def fmt_ret(v):
    if v is None or np.isnan(v):
        return "not matured"
    v = round(float(v), 1) + 0.0  # no "-0.0%"
    return f"{v:+.1f}%"


def row(ep, other_fire, other_eps, cftc_col):
    a, b, nd = ep
    r = dD.iloc[a]
    # overlap: other rule firing on the first date, and on any day inside this episode
    on_first = bool(other_fire[a])
    n_in = int(other_fire[a:b + 1].sum())
    # other rule's episode that covers/touches this one (within the 4-week collapse gap)
    near = [e for e in other_eps if dates[e[0]] <= dates[b] + pd.Timedelta(days=S.GAP_DAYS)
            and dates[e[1]] >= dates[a] - pd.Timedelta(days=S.GAP_DAYS)]
    near_txt = ", ".join(str(dates[e[0]].date()) for e in near) or ""
    return {
        "first": str(dates[a].date()), "last": str(dates[b].date()), "days": nd,
        "vxts": f"{r.vxts:.2f}", "vix": f"{r.vix:.1f}",
        "cftc": "" if np.isnan(r[cftc_col]) else f"{r[cftc_col]:.0f}",
        "r1W": fmt_ret(r.r1W), "r2W": fmt_ret(r.r2W), "r1M": fmt_ret(r.r1M), "r3M": fmt_ret(r.r3M),
        "on_first": "yes" if on_first else "no", "n_in": n_in, "near": near_txt,
    }


rows_d = [row(e, fire_c, eps_c, "cftc_stored_pctile") for e in eps_d]
rows_c = [row(e, fire_d, eps_d, "cftc_netoi_3y_pctile") for e in eps_c]

hdr = "| # | first fire | last fire | fire days | VXTS | VIX | CFTC pctile (the rule's own) | SPX 1W | SPX 2W | SPX 1M | SPX 3M | {a} | {b} | {c} |"
sep = "|" + "---|" * 14
md = ["# Recommended D and D-confirmed: dated episodes and overlap",
      "",
      "Sample 2009-06-05 on (first stored CFTC percentile). Episodes: fire days within 4 weeks + 3 days of each other collapse "
      "into one, dated at the first fire. SPX returns are from the first fire date (1W = 5 trading days, 2W = 10, 1M = 21, 3M = 63).",
      "",
      "- **Recommended D:** 2 of 3 of VXTS >= 1.18, CFTC stored pctile >= 95, VIX <= 15, AND SPX within 2% of its 52-week high (so the CFTC value below can be low when the other two legs fire).",
      "- **D-confirmed:** 3 of 3 of VXTS >= 1.10, CFTC net/OI 3y pctile >= 95, VIX <= 18 (your original with CFTC at 95).",
      "",
      f"## D-confirmed: {len(rows_c)} episodes",
      "",
      hdr.format(a="D active on first date?", b="D fire days inside episode", c="D episode (start date) covering or within 4 weeks"), sep]
for i, r in enumerate(rows_c, 1):
    md.append(f"| {i} | {r['first']} | {r['last']} | {r['days']} | {r['vxts']} | {r['vix']} | {r['cftc']} | {r['r1W']} | {r['r2W']} | "
              f"{r['r1M']} | {r['r3M']} | {r['on_first']} | {r['n_in']} | {r['near']} |")
n_yes = sum(r["on_first"] == "yes" for r in rows_c)
n_any = sum(r["n_in"] > 0 for r in rows_c)
n_near = sum(bool(r["near"]) for r in rows_c)
md += ["", f"Overlap: recommended D was active on the first date of **{n_yes} of {len(rows_c)}** D-confirmed episodes, on at least one "
       f"day inside **{n_any} of {len(rows_c)}**, and had an episode starting within 4 weeks of **{n_near} of {len(rows_c)}**.",
       "", f"## Recommended D: {len(rows_d)} episodes", "",
       hdr.format(a="D-confirmed active on first date?", b="D-confirmed fire days inside episode", c="D-confirmed episode (start date) covering or within 4 weeks"), sep]
for i, r in enumerate(rows_d, 1):
    md.append(f"| {i} | {r['first']} | {r['last']} | {r['days']} | {r['vxts']} | {r['vix']} | {r['cftc']} | {r['r1W']} | {r['r2W']} | "
              f"{r['r1M']} | {r['r3M']} | {r['on_first']} | {r['n_in']} | {r['near']} |")
m_any = sum(r["n_in"] > 0 for r in rows_d)
m_near = sum(bool(r["near"]) for r in rows_d)
md += ["", f"Overlap the other way: D-confirmed was active on at least one day inside **{m_any} of {len(rows_d)}** recommended D episodes "
       f"and had an episode starting within 4 weeks of **{m_near} of {len(rows_d)}**.", ""]
out = HERE / "d_dconfirmed_episode_tables.md"
out.write_text("\n".join(md))
print("\n".join(md))
