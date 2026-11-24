"""Render the CSV outputs in ./out/ as markdown tables (out/tables_*.md) for the README."""
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parent / "out"


def md(df: pd.DataFrame) -> str:
    df = df.astype(object).where(df.notna(), "–")
    h = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return h + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.values) + "\n"


e = pd.read_csv(OUT / "t1_combo_c_2leg_episodes_spot.csv")
e = e[["start", "end", "fire_fridays", "wti_spot_4w_pct", "wti_clf_4w_pct", "walcl_4w_pct",
       "cpi_prev_mom_actual", "cpi_next_mom_actual", "spx_fwd_1M", "spx_fwd_3M", "spx_fwd_6M"]]
e.columns = ["Entry (first Fri)", "Last Fri", "Fris", "WTI spot 4w %", "CL=F 4w %", "WALCL 4w %",
             "CPI m/m prev print", "CPI m/m next print", "SPX 1M %", "SPX 3M %", "SPX 6M %"]
(OUT / "tables_t1.md").write_text(md(e))

t = pd.read_csv(OUT / "t2_cpi_prints_cancel_probability.csv")
t = t[["release_date", "fred_ref_month", "actual", "consensus", "surprise_pp", "source", "wti_clf_4w_pct",
       "wti_spot_4w_pct", "wti_below_5", "not_hot", "data_note"]]
t["actual"] = t["actual"].round(2); t["surprise_pp"] = t["surprise_pp"].round(2)
t["not_hot"] = t["not_hot"].map({True: "not hot", False: "HOT"})
t["wti_below_5"] = t["wti_below_5"].map({True: "YES (in the 7)", False: "no"})
t.columns = ["Release date (stored)", "BLS ref month (FRED)", "Actual", "Consensus", "Surprise pp", "Source tag",
             "WTI CL=F 4w %", "WTI spot 4w %", "WTI < +5% (CL=F)?", "Hot?", "Data note"]
(OUT / "tables_t2.md").write_text(md(t))

s = pd.read_csv(OUT / "t4_extreme_summary.csv")
s["label"] = s["episodes"].map(lambda n: "fact pattern, not validated" if n < 8 else "n>=8")
cols = ["var", "side", "data_start", "episodes", "fire_fridays"]
for k in ("1M", "3M", "6M"):
    s[f"{k} med / %up (base) / p"] = s.apply(
        lambda r: "–" if pd.isna(r[f"median_{k}"]) else
        f"{r[f'median_{k}']:+.1f} / {r[f'up_{k}']*100:.0f}% ({r[f'base_up_{k}']*100:.0f}%) / {r[f'binom_p_{k}']:.2f} (n={int(r[f'n_{k}'])})", axis=1)
    cols.append(f"{k} med / %up (base) / p")
cols.append("label")
(OUT / "tables_t4_summary.md").write_text(md(s[cols]))

ep = pd.read_csv(OUT / "t4_extreme_episodes.csv")
parts = []
for (v, sd), g in ep.groupby(["var", "side"], sort=False):
    if len(g) < 8:
        parts.append(f"**{v} {sd}** ({len(g)} episodes)\n\n" + md(g[["entry", "last", "fire_fridays", "value", "pctile",
                                                                       "spx_fwd_1M", "spx_fwd_3M", "spx_fwd_6M"]]))
(OUT / "tables_t4_lown_episodes.md").write_text("\n".join(parts))
print("ok")
