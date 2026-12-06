import sys, pandas as pd, numpy as np, yfinance as yf
S=sys.argv[1]
p=pd.read_csv(f'{S}/panel.csv',parse_dates=['date']).set_index('date')
p=p.dropna(subset=['layer1','layer2','layer3','level'])
spx=yf.download('^GSPC',start='2014-12-01',auto_adjust=True,progress=False)['Close']
spx=spx.iloc[:,0] if isinstance(spx,pd.DataFrame) else spx
spx.index=pd.to_datetime(spx.index).tz_localize(None)
px=spx.reindex(p.index,method='ffill')
H={'1w':5,'4w':20,'8w':40,'12w':60,'26w':126}
for h,n in H.items():
    fwd=spx.shift(-n)/spx-1
    p['f'+h]=fwd.reindex(p.index,method='ffill')*100
# contributions
p['c1']=0.40*p.layer1; p['c2']=0.35*p.layer2; p['c3']=0.25*p.layer3
p['noL3']=(p.c1+p.c2)/0.75
def pct5y(s):
    out=[]; v=s.values; idx=s.index
    for i,d in enumerate(idx):
        w=s[(idx>d-pd.DateOffset(years=5))&(idx<=d)]
        out.append((w<=v[i]).mean()*100)
    return pd.Series(out,index=idx)
p['pct_sum']=pct5y(p.level); p['pct_noL3']=pct5y(p.noL3); p['pct_L3']=pct5y(p.layer3)
p.to_csv(f'{S}/panel_full.csv')
print('== A. Who moves SSI (2015-2026, all days)')
for c,n in (('c1','L1 sentiment 40%'),('c2','L2 breadth/vol/credit 35%'),('c3','L3 positioning 25%')):
    print(f'{n}: mean |contribution| {p[c].abs().mean():.3f}, sd {p[c].std():.3f}')
big=p[['c1','c2','c3']].abs().idxmax(axis=1).value_counts(normalize=True)*100
print('share of days each layer is the largest contributor:',big.round(1).to_dict())
r=p.tail(260); big=r[['c1','c2','c3']].abs().idxmax(axis=1).value_counts(normalize=True)*100
print('last 12 months:',big.round(1).to_dict())
print('L3 contribution, last 12 months: mean',round(r.c3.mean(),3),'share of days positive',round((r.c3>0).mean()*100,1))
print('== B. Recent days')
cols=['level','pct_sum','noL3','pct_noL3','c1','c2','c3','l3_rbsa_cta','l3_cftc_fm_net','l3_cftc_rm_net','l3_rm_fm_div']
print(p.loc['2026-11-13':,cols].round(3).to_string())
print('== C. Rank correlation with forward SPX (Fridays; minus sign so + = contrarian reading works)')
fr=p[p.index.dayofweek==4]
for col in ['layer1','layer2','layer3','l3_cftc_fm_net','l3_cftc_rm_net','l3_rm_fm_div','l3_rbsa_cta','level','noL3']:
    print(col.ljust(16),' '.join(f"{h}:{(-fr[col]).corr(fr['f'+h],method='spearman'):+.3f}" for h in H))
print('n Fridays',len(fr))
print('== D. Long signal at or below 20th pct (5y), episodes = first day after a 28-day gap')
def episodes(mask):
    d=p.index[mask]; ep=[]; last=None
    for x in d:
        if last is None or (x-last).days>28: ep.append(x)
        last=x
    return ep
base={h:(p['f'+h].dropna()>0).mean()*100 for h in H}; bavg={h:p['f'+h].dropna().mean() for h in H}
print('base all days', ' '.join(f"{h}:{base[h]:.1f}%/{bavg[h]:+.2f}" for h in ['4w','12w','26w']))
veto=p.pct_L3>=80
designs={'1 today: sum of 3 layers':p.pct_sum<=20,
         '2 COT out of the sum':p.pct_noL3<=20,
         '3 COT out of the sum, blocks when L3 >= 80th pct':(p.pct_noL3<=20)&~veto,
         '4 sum, blocks when L3 >= 80th pct':(p.pct_sum<=20)&~veto}
rows=[]
for name,m in designs.items():
    ep=episodes(m.fillna(False)); e=p.loc[ep]
    line=f"{name}: days {int(m.sum())}, episodes {len(ep)}"
    for h in ['4w','12w','26w']:
        v=e['f'+h].dropna()
        line+=f" | {h}: {len(v)} matured, {((v>0).mean()*100 if len(v) else float('nan')):.0f}% up, avg {v.mean():+.2f}%"
    print(line)
    rows.append((name,[d.strftime('%Y-%m-%d') for d in ep]))
for name,ep in rows: print(name,'->',', '.join(ep))
print('blocked by veto in design 3:', ', '.join(d.strftime('%Y-%m-%d') for d in episodes(((p.pct_noL3<=20)&veto).fillna(False))))
