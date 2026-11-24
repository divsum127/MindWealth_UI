import sys, time, sqlite3, warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'.')
from scan import *
t0=time.time()
px = load_prices().ffill(limit=3)
# drop weekend-only rows (crypto) so trading-day horizons are equities' days
px = px[px['SPY'].notna()]
if len(sys.argv)>1: px = px[:sys.argv[1]]
asof = px.index[-1]
series = {}
for c in px.columns:
    series[c] = (px[c].dropna(), c in LEVEL_SERIES, UNIVERSE[c])
# macro vars from runic.db (weekly/daily levels)
con = sqlite3.connect(os.environ.get('MACRO_INTEL_DB','/home/ubuntu/uiv2/git/MindWealth_UI/macro_intelligence/data/runic.db'))
for v in ('HY','NFCI','CURVE','CAPE','GSR'):
    d = pd.read_sql(f"select date,raw_value from daily_readings where var_id='{v}' order by date", con, parse_dates=['date']).set_index('date')['raw_value'].dropna()
    if v=='HY' : d = d.where(d>50, d*100)
    series['M:'+v] = (d[:px.index[-1]].reindex(px.index).ffill(limit=10).dropna(), True, v)
pairs = [c for c in px.columns if c not in NO_RATIO]
for a,b in itertools.combinations(pairs,2):
    r = (px[a]/px[b]).dropna()
    if len(r) > MIN_HIST_YEARS*252:
        series[f"{a}/{b}"] = (r, False, f"{UNIVERSE[a]} vs {UNIVERSE[b]}")
n_feat = 0; flagged=[]
for k,(s,lvl,lab) in series.items():
    fl = prefilter(k, s, lvl, asof)
    n_feat += len(features(s,lvl,'/' in k)); flagged += fl
print(f"stage1: {len(series)} series ({len(pairs)*(len(pairs)-1)//2} pairs cand.), {n_feat} series-features, flagged {len(flagged)} in {time.time()-t0:.1f}s")
# stage 2: analog study on flagged
cards=[]
for f in flagged:
    s,lvl,lab = series[f['series']]
    x = features(s,lvl,'/' in f['series'])[f['feature']].dropna()
    # threshold: today's value, but no more extreme than the 2nd/98th pctile -> enough episodes, like Ned Davis's round -10%
    q = x.quantile(0.02 if f['side']=='low' else 0.98)
    thr = max(f['value'], q) if f['side']=='low' else min(f['value'], q)
    ep, base = analog(s, x, f['side'], thr, lvl)
    if ep.empty: continue
    best=None
    for h in ('1M','3M','6M'):
        sc = score(ep, base, f['side'], f['years_since'], h)
        if sc and (best is None or sc['score']>best['score']): best=dict(sc, horizon=h)
    if best: cards.append(dict(f, label=lab, thr=thr, **best, ep=ep))
cd = pd.DataFrame(cards).sort_values('score', ascending=False)
cd['publishable'] = cd.t.abs()>=2
print(f"stage2: {len(cd)} findings with >=3 episodes; total {time.time()-t0:.1f}s")
# theme clustering: findings whose series moved together over the last year (|corr daily chg| > .6) form one theme.
BENCH = {'SPY'}
def legible(name):
    legs = name.split('/')
    return 1.0 if len(legs)==1 or legs[1] in BENCH or legs[0] in BENCH else 0.85
def chg(name):
    s,lvl,_ = series[name]; return (s.diff() if lvl else np.log(s).diff()).iloc[-252:]
cd['rank_score'] = cd.score * cd.series.map(legible)
cd = cd.sort_values('rank_score', ascending=False)
pub = cd[cd.publishable].drop_duplicates('series')
themes=[]
for _,c in pub.iterrows():
    for th in themes:
        j = pd.concat([chg(c['series']), chg(th['head']['series'])],axis=1).dropna()
        if set(c['series'].split('/')) == set(th['head']['series'].split('/')) or (len(j)>100 and abs(j.corr().iloc[0,1])>0.6):
            th['members'].append(c['series']); break
    else:
        themes.append({'head':c,'members':[c['series']]})
picked=[]
for th in themes[:8]:
    h=th['head'].copy(); h['theme_n']=len(th['members']); h['theme_members']=', '.join(th['members'][:6]); picked.append(h)
pd.set_option('display.width',250)
cols=['theme_n','series','label','feature','value','pctile','since','years_since','thr','n','eras','low_n','horizon','edge','t','hit','med','score']
print(pd.DataFrame(picked)[cols].to_string(index=False, float_format=lambda v:f"{v:.3f}"))
pickle.dump((picked, cd, series), open(f'scan_out_{px.index[-1].date()}.pkl','wb'))
# where does tech rank?
tk = cd[cd.series.str.contains('XLK')].head(4); cols=cols[1:]; print('publishable', cd.publishable.sum(), 'of', len(cd))
for p in picked[:5]: print(p['series'], '<-', p['theme_members'])
print("\nXLK rows:"); print(tk[cols].to_string(index=False, float_format=lambda v:f"{v:.3f}"))
