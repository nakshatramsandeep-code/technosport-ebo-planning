"""Phase 9: per-store restock files for the dashboard (same format as the Demand forecast tab).
Reads outputs/phase4/restock_need_and_send.csv.gz (the ML forecast -> keep -> need -> send plan) and dim_sku.
Writes dashboard/public/data/restock_index.json and restock/<store id>.json. No new calculation: only regrouping."""
import pandas as pd, numpy as np, json, os, re
DD = 'dashboard/public/data/'; os.makedirs(DD + 'restock', exist_ok=True)
R = pd.read_csv('outputs/phase4/restock_need_and_send.csv.gz')
_sj = json.load(open(DD + 'stores.json')); st = pd.DataFrame(_sj['rows'], columns=_sj['cols']); sid = dict(zip(st.Store, st.id))
D = pd.read_parquet('data_clean/dim_sku.parquet').drop_duplicates('SKU').set_index('SKU')
bad = D.Style.isin(['UNKNOWN']) | D.Colour.isna() | D.Size.isna()
D.loc[bad, 'Style'] = D.index[bad].str[2:-6]; D.loc[bad, 'Colour'] = D.index[bad].str[-6:-3]; D.loc[bad, 'Size'] = D.index[bad].str[-3:]
LAB = {'SML': 'S', 'MED': 'M', 'LAR': 'L', 'XLR': 'XL'}
def lab(s): s = str(s); return 'Size unknown' if s == 'Unmapped' else LAB.get(s, s[:-2] if s.endswith('.0') else s)
R = R.join(D[['Style', 'Colour', 'Size']], on='SKU'); R['Size'] = R.Size.map(lab)
R['unmet'] = (R.need - R.send).clip(lower=0)
REASONS = sorted(R.reason.unique()); TYPES = ['refill', 'ranging (new to store)']
def r1(x): return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 1)
def whsplit(s):                                              # "kolkata:2,bagalur:3" -> {warehouse: units}
    d = {}
    for p in str(s).split(','):
        m = re.match(r'\s*([^:]+):(\d+(?:\.\d+)?)', p)
        if m: d[m.group(1).strip()] = d.get(m.group(1).strip(), 0) + float(m.group(2))
    return d
index = []; tot_mb = 0
for store, g in R.groupby('Store'):
    if store not in sid: continue
    i = int(sid[store]); send_rows = g[g.send > 0]
    wh = {}
    for s_ in send_rows.from_warehouse: 
        for k, v in whsplit(s_).items(): wh[k] = wh.get(k, 0) + v
    summ = dict(store=store, id=i, need=int(g.need.sum()), send=int(g.send.sum()), unmet=int(g.unmet.sum()), keep=int(g.keep.sum()), on_hand=int(g.on_hand.sum()), in_transit=int(g.in_transit.sum()),
                expected=r1(g.expected_units_3wk.sum()), lines=int((g.send > 0).sum()), refill_send=int(g[g.type == 'refill'].send.sum()), ranging_send=int(g[g.type != 'refill'].send.sum()),
                refill_need=int(g[g.type == 'refill'].need.sum()), ranging_need=int(g[g.type != 'refill'].need.sum()),
                fill=r1(100 * g.send.sum() / g.need.sum()) if g.need.sum() > 0 else None, sources={k: int(v) for k, v in sorted(wh.items(), key=lambda kv: -kv[1])},
                stock_unconfirmed=bool(g.stock_map_unconfirmed.any()), young=bool(g.young_store.any()))
    cats = g.groupby('Category').agg(expected=('expected_units_3wk', 'sum'), keep=('keep', 'sum'), on_hand=('on_hand', 'sum'), in_transit=('in_transit', 'sum'), need=('need', 'sum'), send=('send', 'sum'), unmet=('unmet', 'sum'),
                                     lines=('send', lambda s: int((s > 0).sum()))).reset_index().sort_values('need', ascending=False)
    cl = [dict(category=r.Category, expected=r1(r.expected), keep=int(r.keep), shelf=int(r.on_hand + r.in_transit), need=int(r.need), send=int(r.send), unmet=int(r.unmet), lines=int(r.lines)) for r in cats.itertuples()]
    cidx = {c['category']: k for k, c in enumerate(cl)}; ridx = {r: k for k, r in enumerate(REASONS)}
    gg = g.sort_values(['need', 'send'], ascending=False)
    rows = [[a, b, c, d, cidx[e], int(t != 'refill'), r1(x), int(k), int(o), int(tr), int(n), int(s), int(w) if pd.notna(w) else 0, ridx[rs], f or '']
            for a, b, c, d, e, t, x, k, o, tr, n, s, w, rs, f in zip(gg.SKU, gg.Style.astype(str), gg.Colour.astype(str), gg.Size, gg.Category, gg.type, gg.expected_units_3wk, gg.keep, gg.on_hand, gg.in_transit, gg.need, gg.send,
                                                                       gg.warehouse_available_for_sku, gg.reason, gg.from_warehouse.fillna(''))]
    out = dict(summary=summ, categories=cl, reasons=REASONS, skus=dict(cols=['sku', 'style', 'colour', 'size', 'cat', 'ranging', 'expected', 'keep', 'on_hand', 'in_transit', 'need', 'send', 'wh', 'reason', 'from'], rows=rows))
    p = f'{DD}restock/{i}.json'; open(p, 'w').write(json.dumps(out, separators=(',', ':'))); tot_mb += os.path.getsize(p) / 1e6
    index.append({k: summ[k] for k in ('store', 'id', 'need', 'send', 'unmet', 'keep', 'expected', 'lines', 'refill_send', 'ranging_send', 'fill')})
idx = pd.DataFrame(index); idx['rank'] = idx.need.rank(ascending=False, method='first').astype(int)
json.dump(dict(cols=list(idx.columns), rows=idx.sort_values('rank').values.tolist()), open(DD + 'restock_index.json', 'w'), separators=(',', ':'), default=lambda o: None if pd.isna(o) else (o.item() if hasattr(o, 'item') else o))
print('stores', len(idx), ' MB', round(tot_mb, 1), ' need', int(idx.need.sum()), ' send', int(idx.send.sum()), ' unmet', int(idx.unmet.sum()), ' lines', int(idx.lines.sum()))
print(idx.sort_values('need', ascending=False).head(5)[['store', 'need', 'send', 'unmet', 'fill']].to_string(index=False))
