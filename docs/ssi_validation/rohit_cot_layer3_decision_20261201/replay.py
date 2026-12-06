import sys, time, pandas as pd
sys.path.insert(0, '/home/ubuntu/uiv2/git/MindWealth_UI')
from src.sentiment_superindex.data.pull_all import load_all_series
from src.sentiment_superindex.engine.superindex import build_superindex
OUT='/tmp/claude-1000/-home-ubuntu-uiv2-git-MindWealth-UI/dfb2b60d-1939-42f2-ab4b-00e34fd32f07/scratchpad/cot/panel.csv'
t=time.time()
series=load_all_series()
idx=series['hyg_lqd'].index
for s in series.values():
    try: idx=idx.union(s.index)
    except Exception: pass
idx=pd.DatetimeIndex(pd.to_datetime(idx)); idx=idx[(idx>=pd.Timestamp('2015-01-01'))].sort_values().unique()
idx=idx[idx.dayofweek<5]
rows=[]
for i,dt in enumerate(idx):
    r=build_superindex(dt, series=series); L=r.get('layers',{})
    row={'date':dt.strftime('%Y-%m-%d'),'level':r.get('ssi_level')}
    for k in ('layer1','layer2','layer3'):
        row[k]=L.get(k,{}).get('score'); row[k+'_w']=L.get(k,{}).get('effective_weight')
    for c,v in (L.get('layer3',{}).get('components') or {}).items():
        row['l3_'+c]=v.get('contribution') if isinstance(v,dict) else None
    rows.append(row)
    if i%500==0: print(i,len(idx),round(time.time()-t),flush=True)
pd.DataFrame(rows).to_csv(OUT,index=False); print('done',len(rows),round(time.time()-t))
