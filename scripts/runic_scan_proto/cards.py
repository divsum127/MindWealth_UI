import sys, pickle, warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'.')
from scan import *
asof = sys.argv[1]; k = int(sys.argv[2]) if len(sys.argv)>2 else 5
picked, cd, series = pickle.load(open(f'scan_out_{asof}.pkl','rb'))
FN = {'ret5':'5-day change','ret21':'21-day change','ret63':'63-day change','ret252':'1-year change','off_hi252':'distance below 1-year high',
      'off_lo252':'distance above 1-year low','dd_ath':'drawdown from all-time high','vol21_ratio':'21d vol vs its 1y norm','chg21':'21-day change','chg5':'5-day change','chg63':'63-day change','lvl':'level'}
for i,c in enumerate(picked[:k],1):
    s,lvl,lab = series[c['series']]
    x = features(s,lvl,'/' in c['series'])[c['feature']].dropna()
    since = f"most extreme since {c['since'].date()}" if pd.notna(c['since']) else f"most extreme in its history (since {c['hist_start'].date()})"
    val = f"{c['value']*100:+.1f}%" if not lvl and c['feature']!='vol21_ratio' else f"{c['value']:+.2f}"
    ep = c['ep']; h=c['horizon']; base=analog(s,x,c['side'],c['thr'],lvl)[1]
    print(f"\n### Card {i}: {lab} ({c['series']}), theme of {c['theme_n']} agreeing series")
    print(f"Headline: {lab}: {FN.get(c['feature'],c['feature'])} {val}, {since} (pctile {c['pctile']*100:.1f}). "
          f"After {c['n']} past cases beyond {c['thr']*100 if not lvl else c['thr']:.1f}{'%' if not lvl else ''}, ratio {h} avg {ep[h].mean()*100:+.1f}% vs base {base[h].mean()*100:+.1f}% (t {c['t']:.1f}, {c['hit']*100:.0f}% same side), {c['eras']} eras" + (" LOW-N" if c['low_n'] else ""))
    t = ep.copy(); 
    for hh in HORIZONS: t[hh]=(t[hh]*100).round(1)
    t['trigger']=(t['trigger']*100).round(1) if not lvl else t['trigger'].round(2)
    print(t.to_string(index=False))
    pth = path(s,x,c['side'],c['thr'])
    if not pth.empty:
        avg = pth.drop(columns=[d for d in pth.columns if (pd.Timestamp(d)>x.index[-1]-pd.Timedelta(days=95))], errors='ignore').mean(axis=1)
        print("avg path (day: idx):", ' '.join(f"{d}:{avg.loc[d]:.1f}" for d in (-63,-21,0,21,42,63,84) if d in avg.index and pd.notna(avg.loc[d])))
    print("theme members:", c['theme_members'])
