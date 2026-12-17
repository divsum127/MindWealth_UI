import sys, json, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, ".")
import pandas as pd
from src.macro_intelligence.data import cftc_pull as c
net = c.fetch_cftc_fast_money_net(2006)
oi = c.fetch_cftc_open_interest(2006)
ratio = c.fetch_cftc_net_oi(2006)
def rank(s, d, weeks=None):
    h = s.loc[:d].dropna()
    if weeks:
        h = h[h.index >= d - pd.DateOffset(weeks=weeks)]
    return 100.0*(h<=h.iloc[-1]).sum()/len(h)
rows=[]
for d in ratio.index[ratio.index>="2026-09-01"]:
    rows.append(dict(report_date=d.strftime("%Y-%m-%d"), fm_net=round(float(net[d])), oi=round(float(oi[d])),
      net_oi_pct=round(100*float(ratio[d]),2),
      r3_ratio=round(rank(ratio,d,156),2), rfull_ratio=round(rank(ratio,d),2),
      r3_raw=round(rank(net,d,156),2), rfull_raw=round(rank(net,d),2),
      n3=int((ratio.loc[:d][ratio.loc[:d].index>=d-pd.DateOffset(weeks=156)]).shape[0])))
df=pd.DataFrame(rows); print(df.to_string())
df.to_csv("docs/ssi_validation/rohit_30nov_runic/checks/results/a_cftc_weekly.csv",index=False)
print(net.index[-3:], ratio.index[-1])
# magnitude context
print("net/OI last 8y min/max", ratio.min(), ratio.max())
print(ratio.loc["2026-01-01":].describe())
# oi change
print(oi.loc["2026-09-01":])
