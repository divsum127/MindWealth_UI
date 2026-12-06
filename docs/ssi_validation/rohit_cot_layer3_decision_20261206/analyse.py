"""SSI with COT, without Layer 3, and without COT but RBSA kept (6 Dec 2026 re-cut of the 1 Dec pack).

Reads the rebuilt dev ssi.db (6 Dec 2026: rows stamped with the close they use, COT on the real
release calendar, VXTS = VIX3M / VIX). "Keep RBSA" follows the 8 Oct rule: RBSA keeps its 15%
of Layer 3, Layer 3 shrinks to 0.25 x 0.15 of the composite, the total is re-scaled to sum to 1.
Usage: python analyse.py  (writes the CSV beside this file and prints the tables)
"""
import json, sqlite3, sys
from pathlib import Path
import pandas as pd

ROOT = Path('/home/ubuntu/uiv2/git/MindWealth_UI')
HERE = Path(__file__).resolve().parent
con = sqlite3.connect(ROOT / 'macro_intelligence/data/ssi/ssi.db')
rows = []
for d, pj in con.execute('select date, payload_json from ssi_daily order by date'):
    L = json.loads(pj)['layers']
    comp3 = L['layer3'].get('components') or {}
    rows.append({
        'date': d, 'level': json.loads(pj)['ssi_level'],
        'layer1': L['layer1'].get('score'), 'layer2': L['layer2'].get('score'), 'layer3': L['layer3'].get('score'),
        'rbsa_z': (comp3.get('rbsa_cta') or {}).get('norm'),
        'l3_rbsa': (comp3.get('rbsa_cta') or {}).get('contribution'),
        'l3_fm': (comp3.get('cftc_fm_net') or {}).get('contribution'),
        'l3_rm': (comp3.get('cftc_rm_net') or {}).get('contribution'),
        'l3_rmfm': (comp3.get('rm_fm_div') or {}).get('contribution'),
    })
p = pd.DataFrame(rows); p['date'] = pd.to_datetime(p['date']); p = p.set_index('date').dropna(subset=['layer1', 'layer2', 'level'])
p['no_layer3'] = (0.40 * p.layer1 + 0.35 * p.layer2) / 0.75
w_rbsa = 0.25 * 0.15
p['no_cot_keep_rbsa'] = (0.40 * p.layer1 + 0.35 * p.layer2 + w_rbsa * p.rbsa_z.fillna(0)) / (0.75 + w_rbsa)

def pct5y(s):
    out = []
    for d in s.index:
        w = s[(s.index > d - pd.DateOffset(years=5)) & (s.index <= d)].dropna()
        out.append((w <= s[d]).mean() * 100)
    return pd.Series(out, index=s.index)

for c in ('level', 'no_layer3', 'no_cot_keep_rbsa'):
    p['pct_' + c] = pct5y(p[c])
p.round(4).to_csv(HERE / '2026-12-06_ssi_with_and_without_cot_daily.csv')
cols = ['level', 'pct_level', 'no_layer3', 'pct_no_layer3', 'no_cot_keep_rbsa', 'pct_no_cot_keep_rbsa', 'layer3', 'l3_rbsa', 'l3_fm', 'l3_rm', 'l3_rmfm']
print(p.loc['2026-11-13':, cols].round(3).to_string())

def episodes(mask):
    d = p.index[mask.fillna(False)]; ep = []; last = None
    for x in d:
        if last is None or (x - last).days > 28: ep.append(x)
        last = x
    return ep
print('\nLong signal (<= 20th pct, 5y), episodes = first day after a 28-day gap:')
for name, col in (('with COT (today)', 'pct_level'), ('no Layer 3', 'pct_no_layer3'), ('no COT, RBSA kept', 'pct_no_cot_keep_rbsa')):
    ep = episodes(p[col] <= 20)
    print(f'{name}: {len(ep)} episodes since 2015; last five: ' + ', '.join(x.strftime('%Y-%m-%d') for x in ep[-5:]))
    nov = p.loc['2026-11-13':][p.loc['2026-11-13':, col] <= 20].index
    print('   on in Nov/Dec 2026: ' + (', '.join(x.strftime('%d %b') for x in nov) or 'none'))
