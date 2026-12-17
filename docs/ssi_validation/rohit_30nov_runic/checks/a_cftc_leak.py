import sys,warnings,sqlite3,json;warnings.filterwarnings("ignore");sys.path.insert(0,".")
from src.macro_intelligence.data import cftc_pull as c
r=c.fetch_cftc_net_oi(2006)
con=sqlite3.connect("file:macro_intelligence/data/runic.db?mode=ro",uri=True)
rows=con.execute("select date,meta_json from daily_readings where var_id='CFTC' and date>='2026-01-01' order by date").fetchall()
bad=[]
for d,m in rows:
    m=json.loads(m or "{}"); no=m.get("net_oi"); sd=m.get("source_date")
    if no is None or not sd: continue
    rep=(r-no).abs().idxmin().strftime("%Y-%m-%d")
    if rep!=sd: bad.append((d,sd,rep))
print("rows",len(rows),"mismatch",len(bad),"first",bad[0],"last",bad[-1])
json.dump(bad,open("docs/ssi_validation/rohit_30nov_runic/checks/results/a_leak_rows.json","w"))
