"""Phase 11 (accuracy work): reference files that the forecast export needs, rebuilt without re-running the slow Phase 3 and Phase 4 scripts.
  1. outputs/phase3/season_numbers.csv: same calculation as 06_forecast_backtest.py (category Dec/Jan vs average Aug-Oct 2025, stores open since Aug 2025),
     checked against the copy in dashboard/public/data/model.json.
  2. outputs/phase4/restock_need_and_send.csv.gz: the CURRENT 'units to send' per store x SKU, read back from the published dashboard files
     (sh/<id>.json), because the warehouse sheet needed to recompute it is not available. The send plan is therefore kept exactly as published."""
import sys, json, numpy as np, pandas as pd; sys.path.insert(0, 'pipeline')
import lib_forecast as L
DD = 'dashboard/public/data/'
# 1. season numbers
d = L.load(); ncat = len(d['cat_names'])
Mfull = np.nan_to_num(d['M']); stores_full = d['sfirst'] <= 4
cm = np.zeros((ncat, L.NM)); sel = stores_full[d['store']]; np.add.at(cm, d['cat'][sel], Mfull[sel])
base = cm[:, 4:7].mean(1)
sn = pd.DataFrame({'Category': d['cat_names'], 'avg_Aug_Oct_2025': base.round(0), 'Dec_2025': cm[:, 8].round(0), 'Jan_2026': cm[:, 9].round(0)})
sn['season_Dec'] = (sn.Dec_2025 / sn.avg_Aug_Oct_2025).round(2); sn['season_Jan'] = (sn.Jan_2026 / sn.avg_Aug_Oct_2025).round(2)
sn['stores_used'] = int(stores_full.sum()); sn = sn.sort_values('avg_Aug_Oct_2025', ascending=False); sn.to_csv('outputs/phase3/season_numbers.csv', index=False)
m = json.load(open(DD + 'model.json'))['season']; pub = pd.DataFrame(m['rows'], columns=m['cols'])
chk = sn.merge(pub, on='Category', suffixes=('', '_pub'))
print('season numbers vs published: max diff season_Dec', float((chk.season_Dec - chk.season_Dec_pub).abs().max()),
      '| avg_Aug_Oct', float((chk.avg_Aug_Oct_2025 - chk.avg_Aug_Oct_2025_pub).abs().max()), '| categories', len(chk), 'of', len(pub))
# 2. current send plan from the published store files
st = json.load(open(DD + 'stores.json')); S = pd.DataFrame(st['rows'], columns=st['cols'])
rows = []; opt_send = 0
for i, name in zip(S.id, S.Store):
    try: f = json.load(open(f'{DD}sh/{i}.json'))
    except FileNotFoundError: continue
    k = pd.DataFrame(f['skus']['rows'], columns=f['skus']['cols']); k = k[k.send > 0]
    o = pd.DataFrame(f['options']['rows'], columns=f['options']['cols']); opt_send += o.send.sum()
    rows.append(pd.DataFrame({'Store': name, 'SKU': k.sku, 'send': k.send}))
R = pd.concat(rows, ignore_index=True)
R.to_csv('outputs/phase4/restock_need_and_send.csv.gz', index=False, compression='gzip')
print('send plan rows', len(R), 'units', int(R.send.sum()), '| option-level send total', int(opt_send))
