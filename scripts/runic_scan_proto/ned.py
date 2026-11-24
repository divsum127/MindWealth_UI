import sys; sys.path.insert(0,'.')
from scan import *
px = load_prices()
print("px", px.shape, px.index[-1].date())
# KF HiTec VW index (1926-2026-09) vs ^GSPC
import yfinance as yf
raw = open('kf/10_Industry_Portfolios_Daily.csv').read().split('\n')
st = [i for i,l in enumerate(raw) if 'Value Weighted' in l][0]+2
en = [i for i,l in enumerate(raw) if 'Equal Weighted' in l][0]
rows=[l.split(',') for l in raw[st:en] if l.strip()]
kf = pd.Series([float(r[5]) for r in rows], index=pd.to_datetime([r[0].strip() for r in rows]))/100
hitec = (1+kf).cumprod()
gspc = yf.download('^GSPC', start='1985-01-01', progress=False, auto_adjust=True)['Close'].squeeze()
gspc.to_pickle('gspc.pkl')
def run(ratio, label):
    x = ratio/ratio.shift(21)-1
    x = x['1990':]
    eps = episodes(x.dropna(), -0.10, 'low')
    xd = x.dropna()
    print(f"\n== {label}: 21d relative <= -10%  (min so far {xd.min():.3f} on {xd.idxmin().date()})")
    out=[]
    for i in eps:
        r={'date':xd.index[i].date(),'rel21':round(xd.iloc[i]*100,1)}
        s=ratio.reindex(xd.index)
        for h,n in HORIZONS.items():
            r['rel'+h]=round((s.iloc[i+n]/s.iloc[i]-1)*100,1) if i+n<len(s) else None
        out.append(r)
    print(pd.DataFrame(out).to_string(index=False))
    return xd
# relative = ratio change; also show current XLK/SPY
kfr = (hitec/gspc.reindex(hitec.index).ffill()).dropna()
run(kfr, "KF HiTec / S&P500 (1990-2026-09)")
xs = (px['XLK']/px['SPY']).dropna()
xd = run(xs, "XLK / SPY (1999-now)")
print("\nXLK/SPY 21d rel last 20 obs:"); print((xd.tail(20)*100).round(1).to_string())
# absolute fwd returns for XLK episodes
print("\nAbsolute XLK & SPY fwd after XLK/SPY episodes:")
for i in episodes(xd,-0.10,'low'):
    d=xd.index[i]; r={'date':d.date()}
    for t in ('XLK','SPY'):
        s=px[t].reindex(xd.index).ffill()
        for h,n in HORIZONS.items(): r[t+h]=round((s.iloc[i+n]/s.iloc[i]-1)*100,1) if i+n<len(s) else None
    print(r)
