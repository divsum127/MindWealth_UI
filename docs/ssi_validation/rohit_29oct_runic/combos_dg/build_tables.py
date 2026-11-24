"""Detail tables for the README: G fire tables, current vs recommended D and G, episode lists.

Run after combos_dg_study.py, from the repo root:
    .venv/bin/python docs/ssi_validation/rohit_29oct_runic/combos_dg/build_tables.py
Writes tables.md and recommended_rules.json in this folder. Read-only on the DB.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import combos_dg_study as S  # noqa: E402

d = S.load()
base = S.baseline(d)
events = S.snap_events(d)
dD = d[d.index >= S.D_START]
baseD = S.baseline(dD)
eventsD = [e for e in events if e["peak"] >= dD.index[0] + pd.Timedelta(days=42)]


def windows(dd, evs):
    return [(int(dd.index.searchsorted(e["peak"] - pd.Timedelta(days=42))),
             int(dd.index.searchsorted(e["peak"] + pd.Timedelta(days=14), side="right"))) for e in evs]


rng = np.random.default_rng(29)
RULES = {
    "D_rohit_original": ("D", lambda x: S.d_fire(x, 1.10, "stored_pctile", 85, 18, 3, False),
                         "VXTS>=1.10 AND CFTC>=85 AND VIX<=18 (3 of 3)"),
    "D_dev_config": ("D", lambda x: S.d_fire(x, 1.18, "stored_pctile", 95, 13, 2, False),
                     "2 of 3: VXTS>=1.18, CFTC>=95, VIX<=13"),
    "D_recommended": ("D", lambda x: S.d_fire(x, 1.18, "stored_pctile", 95, 15, 2, True),
                      "2 of 3: VXTS>=1.18, CFTC>=95, VIX<=15; AND SPX within 2% of 52-week high"),
    "D_recommended_netoi_twin": ("D", lambda x: S.d_fire(x, 1.18, "netoi_3y_pctile", 95, 15, 2, True),
                                 "same, CFTC leg on FM net/OI 3y percentile"),
    "D_escalation_flag": ("D", lambda x: S.d_fire(x, 1.10, "netoi_3y_pctile", 95, 18, 3, False),
                          "3 of 3: VXTS>=1.10, CFTC net/OI 3y pct>=95, VIX<=18 (Rohit's original with CFTC 95)"),
    "D_escalation_flag_stored": ("D", lambda x: S.d_fire(x, 1.10, "stored_pctile", 95, 18, 3, False),
                                 "3 of 3: VXTS>=1.10, CFTC stored pct>=95, VIX<=18"),
    "G_current": ("G", lambda x: S.g_fire(x, 1.00, "hy_4w_bps", 30, 20), "VXTS<1.00 AND HY 4w>=+30bps AND VIX<=20"),
    "G_recommended": ("G", lambda x: S.g_fire(x, 1.05, "hy_13w_bps", 40, 20),
                      "VXTS<1.05 AND HY 13w>=+40bps AND VIX<=20"),
    "G_alt_keep_4w": ("G", lambda x: S.g_fire(x, 1.05, "hy_4w_bps", 50, 20),
                      "VXTS<1.05 AND HY 4w>=+50bps AND VIX<=20"),
    "G_alt_strong_low_n": ("G", lambda x: S.g_fire(x, 1.05, "hy_13w_bps", 75, 22),
                           "VXTS<1.05 AND HY 13w>=+75bps AND VIX<=22"),
}

out, md = {}, []
for name, (fam, fn, text) in RULES.items():
    dd, bb, ev = (dD, baseD, eventsD) if fam == "D" else (d, base, events)
    f = fn(dd)
    r = S.score(dd, f, bb, windows(dd, ev), ev, "r1M", rng)
    r["rule"] = text
    eps = S.episodes(f, dd.index)
    r["episode_table"] = []
    for a, b, nd in eps:
        row = dd.iloc[a]
        r["episode_table"].append({
            "start": str(dd.index[a].date()), "end": str(dd.index[b].date()), "days": nd,
            "vxts": round(row.vxts, 3), "vix": round(row.vix, 2),
            "cftc_stored": None if np.isnan(row.cftc_stored_pctile) else round(row.cftc_stored_pctile, 1),
            "cftc_netoi": None if np.isnan(row.cftc_netoi_3y_pctile) else round(row.cftc_netoi_3y_pctile, 1),
            "hy_4w": round(row.hy_4w_bps), "hy_13w": round(row.hy_13w_bps),
            **{k: None if np.isnan(row["r" + k]) else round(row["r" + k], 2) for k in ("1W", "2W", "1M", "3M", "6M")},
            "dd3m": None if np.isnan(row.dd3m) else round(row.dd3m, 2)})
    if name == "D_recommended":
        legs = pd.DataFrame({"vxts": dd.vxts >= 1.18, "vix": dd.vix <= 15, "cftc": dd.cftc_stored_pctile >= 95})[f]
        r["leg_share_on_fire_days"] = {k: round(100 * float(v.mean()), 1) for k, v in legs.items()}
    out[name] = r

# VXTS < 0.90 check for the 1.1 / 0.9 question
g090 = S.g_fire(d, 0.90, "hy_4w_bps", 30, 20)
vx_vix = {f"vxts_lt_{t}": {"days_with_vix_le_20": int(((d.vxts < t) & (d.vix <= 20)).sum()),
                           "days_total": int((d.vxts < t).sum())} for t in (0.85, 0.90, 0.95, 1.00, 1.05)}
out["vxts_vix_coexistence"] = vx_vix
out["G_vxts_lt_0.90_fire_days"] = int(g090.sum())
out["baseline_full"] = base
out["baseline_D"] = baseD
(HERE / "recommended_rules.json").write_text(json.dumps(out, indent=2, default=str))


def fmt(v):
    return "" if v is None else (f"{v:+.1f}" if isinstance(v, float) else str(v))


def summary_row(name):
    r = out[name]
    return (f"| {name} | {r['rule']} | {r['episodes']} | {r['eps_per_year']} | {r['pct_days_firing']}% | "
            f"{r['down_1W']}% | {r['down_2W']}% | {r['down_1M']}% | {r['down_3M']}% | {r['mean_1M']} ({r['mean_ex_1M']:+.2f}) | "
            f"{r['med_1M']} | {r['p_dd5']}% | {r['n_caught']} vs {r['chance_caught_mean']} (p={r['chance_p']}) | "
            f"{'P' if r['rule_a'] else 'F'}{'P' if r['rule_b'] else 'F'}{'P' if r['rule_c'] else 'F'}{'P' if r['rule_e'] else 'F'} | {r['half_mean_ex']} |")


hdr = ("| id | rule | episodes | per yr | days firing | down 1W | down 2W | down 1M | down 3M | mean 1M (vs par) | median 1M | "
       "maxDD3M<=-5% | named events caught vs chance | rules a b c e | 1M mean excess 2007-16 / 2017-26 |\n|" + "---|" * 15)
md.append("## D summary (sample 2009-06-05 on)\n")
md.append(f"Baseline (all days, same sample): down 1W {baseD['down_1W']}%, 2W {baseD['down_2W']}%, 1M {baseD['down_1M']}%, "
          f"3M {baseD['down_3M']}%; mean 1M {baseD['mean_1M']}%; P(maxDD3M<=-5%) {baseD['p_dd5']}%. Named events in sample: {len(eventsD)}.\n")
md.append(hdr)
for n in RULES:
    if RULES[n][0] == "D":
        md.append(summary_row(n))
md.append("\n## G summary (sample 2007-01-03 on)\n")
md.append(f"Baseline: down 1W {base['down_1W']}%, 2W {base['down_2W']}%, 1M {base['down_1M']}%, 3M {base['down_3M']}%; "
          f"mean 1M {base['mean_1M']}%; P(maxDD3M<=-5%) {base['p_dd5']}%. Named events in sample: {len(events)}.\n")
md.append(hdr)
for n in RULES:
    if RULES[n][0] == "G":
        md.append(summary_row(n))

for n in RULES:
    r = out[n]
    md.append(f"\n### {n}: {r['rule']}\n")
    md.append("Caught: " + (", ".join(r["caught"]) or "none") + "\n")
    if "leg_share_on_fire_days" in r:
        md.append(f"Leg true on fire days (VXTS>=1.18 / VIX<=15 / CFTC>=95): {r['leg_share_on_fire_days']}\n")
    md.append("| start | end | days | VXTS | VIX | CFTC stored | CFTC net/OI | HY 4w bps | HY 13w bps | 1W | 2W | 1M | 3M | 6M | maxDD 3M |")
    md.append("|" + "---|" * 15)
    for e in r["episode_table"]:
        md.append("| " + " | ".join(str("" if e[k] is None else e[k]) for k in
                                        ("start", "end", "days", "vxts", "vix", "cftc_stored", "cftc_netoi", "hy_4w", "hy_13w",
                                         "1W", "2W", "1M", "3M", "6M", "dd3m")) + " |")

md.append("\n## VXTS below a cut while VIX <= 20 (trading days since 2007)\n")
md.append("| VXTS below | days with VIX<=20 | all days |\n|---|---|---|")
for k, v in vx_vix.items():
    md.append(f"| {k.split('_')[-1]} | {v['days_with_vix_le_20']} | {v['days_total']} |")
(HERE / "tables.md").write_text("\n".join(md) + "\n")
print("\n".join(md[:30]))
print(json.dumps(vx_vix), out["G_vxts_lt_0.90_fire_days"])
