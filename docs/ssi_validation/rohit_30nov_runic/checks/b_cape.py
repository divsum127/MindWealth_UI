import sys,warnings,sqlite3,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
import pandas as pd, numpy as np
from src.macro_intelligence.data.cape_scrape import load_cape_series
from src.macro_intelligence.engine.percentiles import percentile_rank
s=load_cape_series()
print(len(s), s.index.min(), s.index.max()); print(s.tail(5))
d=s.index.to_series().diff().dt.days
print("median gap by decade:"); print(d.groupby(s.index.year//10*10).median())
h=s[s.index>="1881-01-01"]
cur=float(h.iloc[-1])
out=dict(first=str(h.index[0].date()),last=str(h.index[-1].date()),n=len(h),mean=h.mean(),sd=h.std(),
 median=h.quantile(.5),p2=h.quantile(.02),p5=h.quantile(.05),p95=h.quantile(.95),current=cur,cur_date=str(h.index[-1].date()),
 current_pctile=percentile_rank(cur,h),
 pctile_3y=percentile_rank(cur,h[h.index>=h.index[-1]-pd.DateOffset(years=3)]))
for k in("sd","mean"): pass
# monthly-only (1881 to date, month-end sample) variant
print(json.dumps(out,indent=1,default=float))
json.dump(out,open("docs/ssi_validation/rohit_30nov_runic/checks/results/b_cape_stats.json","w"),indent=1,default=float)
# daily rows vs monthly rows
print(s.loc["2019":"2019-03"])
con=sqlite3.connect("file:macro_intelligence/data/runic.db?mode=ro",uri=True)
for r in con.execute("select date,raw_value,pctile_rank_3yr,unconditional_pctile,signal_tier,substr(meta_json,1,200) from daily_readings where var_id='CAPE' order by date desc limit 3"): print(r)
