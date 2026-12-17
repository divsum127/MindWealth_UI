import sys,warnings,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
SH="/tmp/claude-1000/-home-ubuntu-uiv2-git-MindWealth-UI/c029d362-ace4-4723-aafc-23bcb6a8fbc1/scratchpad/shiller/ie_latest.xls"
m=pd.read_csv("macro_intelligence/data/cape_history.csv",parse_dates=["date"]).set_index("date")["cape"]
off=m[m.index.day!=1]; print("non-1st rows:",off)
m1=m[m.index.day==1]; m1.index=m1.index.to_period("M")
d=pd.read_excel(SH,sheet_name="Data",header=None,skiprows=8)
d=d[pd.to_numeric(d[0],errors="coerce").notna()]
def pm(x):
    s=f"{float(x):.2f}" if isinstance(x,(float,int)) else str(x)
    y,mo=s.split("."); mo=mo.ljust(2,"0"); return pd.Period(f"{y}-{mo}","M")
d["per"]=d[0].map(pm); sh=pd.to_numeric(d[12],errors="coerce"); sh.index=d["per"]; sh=sh.dropna()
sh_price=pd.to_numeric(d[1],errors="coerce"); sh_price.index=d["per"]
df=pd.concat([m1.rename("multpl"),sh.rename("shiller")],axis=1)
df["gap"]=df.multpl-df.shiller
both=df.dropna()
print(both.index.min(),both.index.max(),len(both)); print(both.gap.describe())
print(both.gap.abs().sort_values().tail(5))
yr=both.groupby(both.index.year).gap.agg(["mean","min","max"]); 
st=dict(first_month=str(both.index.min()),last_month=str(both.index.max()),n=len(both),mean_gap=both.gap.mean(),
  mean_abs_gap=both.gap.abs().mean(),max_abs_gap=both.gap.abs().max(),max_abs_gap_month=str(both.gap.abs().idxmax()),
  corr=both.multpl.corr(both.shiller),
  shiller_latest=str(sh.index[-1]),shiller_latest_val=float(sh.iloc[-1]),multpl_latest_month=float(m1.iloc[-1]),
  multpl_off_cycle=[(str(k.date()),float(v)) for k,v in off.items()],
  recent={str(k):[float(r.multpl),float(r.shiller),float(r.gap)] for k,r in both.tail(12).iterrows()},
  shiller_nov_2026_note="Shiller file says Nov price is Nov 12th close")
# pct of months |gap|>1
st["pct_months_abs_gap_gt_1"]=float((both.gap.abs()>1).mean()*100)
st["gap_by_decade"]={str(k):float(v) for k,v in both.gap.groupby(both.index.year//10*10).mean().items()}
st["gap_by_decade_abs"]={str(k):float(v) for k,v in both.gap.abs().groupby(both.index.year//10*10).mean().items()}
json.dump(st,open("docs/ssi_validation/rohit_30nov_runic/checks/results/c_cape_gap_stats.json","w"),indent=1,default=str)
print(json.dumps(st,indent=1,default=str)[:2500])
wb=Workbook(); ws=wb.active; ws.title="Side by side"
hdr=["Month","multpl CAPE (daily file, 1st-of-month value)","Shiller CAPE (ie_data.xls, monthly)","Gap (multpl - Shiller)","Gap % of Shiller"]
ws.append(hdr)
for c in ws[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="1F3A5F"); c.alignment=Alignment(wrap_text=True,vertical="center")
for per,r in both.iterrows():
    i=ws.max_row+1
    ws.append([per.to_timestamp().date(),round(r.multpl,2),round(r.shiller,2),None,None])
    # Values, not formulas: Excel viewers that do not recalculate (Gmail preview, Drive, phones) show formulas as blank.
    gap=round(r.multpl,2)-round(r.shiller,2); ws.cell(i,4).value=round(gap,2); ws.cell(i,5).value=round(gap/round(r.shiller,2),6)
    ws.cell(i,1).number_format="yyyy-mm"; ws.cell(i,2).number_format=ws.cell(i,3).number_format=ws.cell(i,4).number_format="0.00"; ws.cell(i,5).number_format="0.0%"
# months only in one source
only=df[df.isna().any(axis=1)]
for per,r in only.iterrows():
    i=ws.max_row+1
    ws.append([per.to_timestamp().date(), None if pd.isna(r.multpl) else round(r.multpl,2), None if pd.isna(r.shiller) else round(r.shiller,2),"n/a (one source only)",None])
    ws.cell(i,1).number_format="yyyy-mm"
for c,w in zip("ABCDE",[12,26,26,18,16]): ws.column_dimensions[c].width=w
ws.row_dimensions[1].height=45; ws.freeze_panes="A2"
s2=wb.create_sheet("Summary")
rows=[("Sample compared (both sources)",f"{both.index.min()} to {both.index.max()}, {len(both)} months"),
("Mean gap (multpl - Shiller)",round(both.gap.mean(),3)),("Mean absolute gap",round(both.gap.abs().mean(),3)),
("Largest absolute gap",f"{both.gap.abs().max():.2f} in {both.gap.abs().idxmax()}"),
("Correlation",round(both.multpl.corr(both.shiller),4)),("Months with |gap| > 1.0 point",f"{st['pct_months_abs_gap_gt_1']:.1f}%"),
("Latest Shiller point",f"{sh.index[-1]} = {sh.iloc[-1]:.2f} (price is 12 Nov close)"),
("Latest multpl rows",f"{m1.index[-1]} month = {m1.iloc[-1]}; {off.index[0].date() if len(off) else ''} = {off.iloc[0] if len(off) else ''}"),
("Note","multpl file in our repo (macro_intelligence/data/cape_history.csv) holds one value per month dated the 1st, plus the live current-day estimate; no true daily history is stored."),
("Shiller source","shillerdata.com ie_data.xls (CAPE = column 'P/E10 or CAPE'), fetched 2026-12-03"),
("Gap by decade (mean, mean abs)", "")]
for r in rows: s2.append(list(r))
for k in sorted(st["gap_by_decade"]): s2.append([f"  {k}s",f"{st['gap_by_decade'][k]:+.3f} / {st['gap_by_decade_abs'][k]:.3f}"])
s2.column_dimensions["A"].width=38; s2.column_dimensions["B"].width=90
for r in s2.iter_rows(): r[0].font=Font(bold=True)
wb.save("docs/ssi_validation/rohit_30nov_runic/checks/cape_multpl_vs_shiller.xlsx")
