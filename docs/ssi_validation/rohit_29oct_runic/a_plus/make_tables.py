"""Render the markdown tables used in README.md from a_plus_results.json + a_plus_extension.json."""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
r = json.loads((H / "a_plus_results.json").read_text())
x = json.loads((H / "a_plus_extension.json").read_text())
b = r["base_down_rates_all_fridays"]
pc = lambda v: "-" if v is None else f"{v*100:.0f}%"
f1 = lambda v: "-" if v is None else f"{v:+.1f}"
SHORT = {"2001 9/11": "01", "2002 bear": "02", "2008 GFC": "08", "Aug 2011": "11", "Aug 2015": "15", "Jan 2016": "16", "Q4 2018": "18", "Mar 2020": "20", "2022": "22", "Aug 2024": "24", "Mar-Apr 2025": "25"}


def row(c):
    e = c["episode_stats"]
    caught = ",".join(SHORT[k] for k, v in c["stress_caught"].items() if v)
    nb = c.get("neighbour_mean_edge_3M_pp")
    return (f"| {c['cell']} | {c['fire_weeks']} | {c['episodes']} | {c['episodes_per_year']:.2f} | "
            + " | ".join(f"{pc(e[h]['down_rate'])} ({e[h]['n']})" for h in ("2W", "1M", "3M", "6M"))
            + f" | {f1(e['1M']['mean_pct'])}/{f1(e['1M']['median_pct'])} | {f1(e['3M']['mean_pct'])}/{f1(e['3M']['median_pct'])} | "
            + f"{f1(e['mdd_3m_mean_pct'])} / {f1(e['mdd_3m_worst_pct'])} | {'-' if nb is None else f'{nb:+.1f}'} | {caught} |")


hdr = ("| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|")
out = [f"**Base (all {r['sample']['fridays']} Fridays {r['sample']['start']} to {r['sample']['end']}):** SPX down 2W {pc(b['2W'])}, 1M {pc(b['1M'])}, 3M {pc(b['3M'])}, 6M {pc(b['6M'])}; mean 3M max-drawdown {r['base_mdd_3m']['mean_pct']:.1f}%.\n"]
for title, sel in (("AND, GSR 4w % change", lambda c: c["mode"] == "AND" and c["gsr_kind"] == "pct"),
                   ("2-of-2 within 2 weeks, GSR 4w % change", lambda c: c["mode"] == "WIN2W" and c["gsr_kind"] == "pct"),
                   ("AND, GSR z-score (4w change vs trailing 3y)", lambda c: c["mode"] == "AND" and c["gsr_kind"] == "z"),
                   ("2-of-2 within 2 weeks, GSR z-score", lambda c: c["mode"] == "WIN2W" and c["gsr_kind"] == "z")):
    out += [f"\n#### {title}\n", hdr] + [row(c) for c in r["cells"] if sel(c)]
out += ["\n#### Single legs (context)\n", hdr] + [row(c) for c in r["single_legs"]]
out += ["\n#### POST-HOC early variant: + SPX within X% of 52-week high at the fire\n", hdr] + [row(c) for c in x["early_variant_posthoc"]]
sub = ["\n#### Sub-period stability (episodes; 1M and 3M down-rate vs that period's base)\n",
       "| Cell | 2000-09 eps | 1M | 3M | 2010-19 eps | 1M | 3M | 2020-26 eps | 1M | 3M |", "|---|---|---|---|---|---|---|---|---|---|"]
for c in r["cells"]:
    if c["mode"] == "AND" and c["gsr_kind"] == "pct":
        s = c["subperiods"]
        sub.append(f"| {c['cell']} | " + " | ".join(f"{s[p]['episodes']} | {pc(s[p]['1M_down'])} vs {pc(s[p]['1M_base'])} | {pc(s[p]['3M_down'])} vs {pc(s[p]['3M_base'])}" for p in s) + " |")
out += sub
(H / "a_plus_tables.md").write_text("\n".join(out) + "\n")
print("ok")
