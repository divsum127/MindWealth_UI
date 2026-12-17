"""Plain-English markdown tables for the README, from results/results.json -> results/tables.md."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
r = json.loads((HERE / "results/results.json").read_text())
f = lambda v, nd=1, sign=True: "" if v is None else (f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}")
yn = lambda v: "pending" if v is None else ("yes" if v else "no")
md = []
for g in ("G1", "G2"):
    hy = "HY 4w" if g == "G1" else "HY 13w"
    md.append(f"### {g} episode table\n")
    md.append(f"| # | first fire | last fire | fire days | VXTS | {hy} bps | VIX | SPX 1M | 2M | 3M | 4M | 5M | 6M | 7M | 8M | 9M | 10M | 11M | 12M | largest fall in 12M | fell 5% before up 5% | fell 10% before up 5% | re-fired within 8 wks | card outcome |")
    md.append("|" + "---|" * 25)
    for i, e in enumerate(r[g]["episodes"], 1):
        L = e["legs_first"]
        hyv = [v for k, v in L.items() if k.startswith("HY ") and "OAS" not in k][0]
        mf = f(e["max_fall_12m"]) + ("" if e["max_fall_12m_complete"] else " (so far)")
        md.append("| " + " | ".join([str(i), e["first_fire"], e["last_fire"], str(e["fire_days"]), f"{L['VXTS']:.3f}",
                                     f"{hyv:+.0f}", f"{L['VIX']:.2f}"] + [f(e[f'spx_{k}m']) for k in range(1, 13)] +
                                    [mf, yn(e["fell5_before_up5"]), yn(e["fell10_before_up5"]), yn(e["refired"]),
                                     (e.get("state_outcome") or "").replace("STILL LIT", "still lit")]) + " |")
    md.append("")
md.append("### Lifecycle grid (CONFIRMED share of finished cards; default = 5% / 3 months)\n")
md.append("| signal | move | months | finished cards | confirmed | failed | expired | CONFIRMED share | change vs default | passes with >= 8 | passes with >= 3 (low-n) | median days lit | same card from every day (context) |")
md.append("|" + "---|" * 13)
for g in ("G1", "G2"):
    for c in r[g]["grid"]:
        md.append("| " + " | ".join([g, f"{c['pct']}%", str(c["months"]), str(c["cards_finished"]), str(c["confirmed"]),
                                     str(c["failed"]), str(c["expired"]), f"{100*c['confirmed_share']:.0f}%",
                                     f"{c['confirmed_share_change_pp']:+.1f} pts", yn(c["passes_8_episode_reading"]),
                                     yn(c["passes_3_episode_low_n_reading"]), f"{c['lit_days_median']:.0f}",
                                     f"{100*c['all_days_base_confirmed_share']:.0f}%"]) + " |")
(HERE / "results/tables.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
