"""Phase 8: "Demand forecast" tab data. One small file per store plus an index of all stores.

Forecast = the method's forecast daily rate (last 3 months, x last year's winter factor, corrected for missing L/XL)
           x 31 days  -> expected units in the next month. Units to hold / to add come from the store stock plan (18_store_method.py).
SKU forecast = option (style + colour) forecast split across sizes by the store's own size mix (last 6 months, same group and style type).
Reads outputs/phase7/*, data_clean/dim_sku.parquet, outputs/phase2/store_item_status.parquet. Writes dashboard/public/data/forecast/*.json
"""
import pandas as pd, numpy as np, json, os

O = 'outputs/phase7/'; DD = 'dashboard/public/data/'; os.makedirs(DD + 'forecast', exist_ok=True)
FEST = json.load(open(DD + 'festival.json'))['adj']              # calendar-shift festival correction from 21_festival_uplift.py (1.0 = none)
DAYS = 31; MIN_SKU_FC = 0.5                                   # SKUs forecast below half a unit are not listed one by one (their total is shown)
R = pd.read_parquet(O + 'options.parquet'); S = pd.read_parquet(O + 'skus.parquet')
SKm = pd.read_parquet(O + 'sku_monthly.parquet'); SKm.columns = [c if c in ('Store', 'SKU') else int(c) for c in SKm.columns]
_sj = json.load(open(DD + 'stores.json')); st = pd.DataFrame(_sj['rows'], columns=_sj['cols'])
sid = dict(zip(st.Store, st.id)); info = st.set_index('Store')
STK = pd.read_parquet('outputs/phase2/store_item_status.parquet', columns=['Store', 'SKU', 'on_hand', 'in_transit']); STK['Store'] = STK.Store.astype(str)
STKD = {(a, b): (c, d) for a, b, c, d in zip(STK.Store, STK.SKU, STK.on_hand, STK.in_transit)}; stock_stores = set(STK.Store)

# ---- same SKU attributes as the method (including the 12 SKUs read from their code)
D = pd.read_parquet('data_clean/dim_sku.parquet').drop_duplicates('SKU').copy()
bad = D.Style.isin(['UNKNOWN']) | D.Colour.isna() | D.Size.isna()
D.loc[bad, 'Style'] = D.loc[bad, 'SKU'].str[2:-6]; D.loc[bad, 'Colour'] = D.loc[bad, 'SKU'].str[-6:-3]; D.loc[bad, 'Size'] = D.loc[bad, 'SKU'].str[-3:]
D['opt'] = D.SKU.str[:2] + D.Style.astype(str) + '|' + D.Colour.astype(str)
SIZE_LABEL = {'SML': 'S', 'MED': 'M', 'LAR': 'L', 'XLR': 'XL'}
def lab(s): s = str(s); return 'Size unknown' if s == 'Unmapped' else SIZE_LABEL.get(s, s[:-2] if s.endswith('.0') else s)
ALLSZ = {k: list(zip(g.SKU, g.Size)) for k, g in D.groupby('opt')}

# ---- store size mix (last 6 months), same fallbacks as the plan
gt = R[['opt', 'group', 'style_type']].drop_duplicates('opt')
c6 = SKm[['Store', 'SKU'] + list(range(13, 19))].copy(); c6['u'] = c6[list(range(13, 19))].sum(axis=1); c6 = c6[c6.u > 0]
c6 = c6.merge(D[['SKU', 'opt', 'Size']], on='SKU').merge(gt, on='opt')
CST = c6.groupby(['Store', 'group', 'style_type', 'Size']).u.sum(); CSG = c6.groupby(['Store', 'group', 'Size']).u.sum(); CNG = c6.groupby(['group', 'style_type', 'Size']).u.sum()
cache = {}
def curve(store, grp, typ):
    k = (store, grp, typ)
    if k not in cache:
        out = {}
        for src, key in ((CST, (store, grp, typ)), (CSG, (store, grp)), (CNG, (grp, typ))):
            try:
                x = src.loc[key]
                if x.sum() > 0: out = x.to_dict(); break
            except KeyError: pass
        cache[k] = out
    return cache[k]
SALES = {(a, b): (x, y, z) for a, b, x, y, z in zip(SKm.Store, SKm.SKU, SKm[16], SKm[17], SKm[18])}
PLAN = {(a, b): (p, rq) for a, b, p, rq in zip(S.Store, S.SKU, S.planned, S.required)}
STYLE = D.set_index('SKU')[['Style', 'Colour']]

def r1(x): return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 1)
index = []
for store, g in R.groupby('Store'):
    if store not in sid: continue
    i = int(sid[store]); stock_known = store in stock_stores
    g = g.copy(); g['fc'] = g.rate * DAYS * FEST
    cats = sorted(g.category.unique(), key=lambda c: -g[g.category == c].fc.sum()); ci = {c: k for k, c in enumerate(cats)}
    # ---- categories (every option, so totals tie to the store forecast)
    cat_rows = []
    for c in cats:
        a = g[g.category == c]
        cat_rows.append(dict(category=c, forecast=r1(a.fc.sum()), avg3=r1(a.units_l3.sum() / 3), last_month=r1(a['18'].sum()), hold=int(a.planned_sku.fillna(0).sum()),
                             add=(int(a.required.fillna(0).sum()) if stock_known else None), options=int(a.carried.sum())))
    # ---- SKUs
    rows = []; omitted = {c: 0.0 for c in cats}
    for r in g[g.rate > 0].itertuples():
        sizes = ALLSZ.get(r.opt, []);
        if not sizes: omitted[r.category] += r.fc; continue
        cv = curve(store, r.group, r.style_type); w = np.array([cv.get(sz, 0.0) for _, sz in sizes], float)
        w = w / w.sum() if w.sum() > 0 else np.ones(len(sizes)) / len(sizes)
        for (sku, sz), wi in zip(sizes, w):
            fc = r.fc * wi
            hold, req = PLAN.get((store, sku), (0, 0))
            if fc < MIN_SKU_FC and hold == 0: omitted[r.category] += fc; continue
            oh, it = STKD.get((store, sku), (0.0, 0.0)) if stock_known else (None, None)
            s16, s17, s18 = SALES.get((store, sku), (0, 0, 0))
            rows.append([sku, r.Style, r.Colour, lab(sz), ci[r.category], r1(fc), r1(s18), r1((s16 + s17 + s18) / 3), int(hold), None if oh is None else int(oh), None if it is None else int(it),
                         None if (not stock_known or pd.isna(req)) else int(req)])
    cols = ['sku', 'style', 'colour', 'size', 'cat', 'forecast', 'last_month', 'avg3', 'hold', 'on_hand', 'in_transit', 'add']
    fc_tot = float(g.fc.sum()); hold = int(S[S.Store == store].planned.sum()); add = int(S[S.Store == store].required.sum()) if stock_known else None
    summ = dict(store=store, id=i, forecast=r1(fc_tot), avg3=r1(g.units_l3.sum() / 3), last_month=r1(g['18'].sum()), change=r1(100 * (fc_tot / (g.units_l3.sum() / 3) - 1)) if g.units_l3.sum() > 0 else None,
                per_day=r1(g.rate.sum() * FEST), fest_adj=FEST, hold=hold, add=add, cover_days=r1(hold / (g.rate.sum() * FEST)) if g.rate.sum() > 0 else None, options=int(g.carried.sum()), stock_known=stock_known, stock_unconfirmed=(store == 'TSPL-TUP'),
                months_observed=int(info.loc[store, 'months_observed']), cohort=info.loc[store, 'cohort'])
    out = dict(summary=summ, categories=cat_rows, omitted={c: r1(v) for c, v in omitted.items()}, skus=dict(cols=cols, rows=rows))
    open(f'{DD}forecast/{i}.json', 'w').write(json.dumps(out, separators=(',', ':')))
    index.append(summ)
idx = pd.DataFrame(index); idx['rank'] = idx.forecast.rank(ascending=False, method='first').astype(int)
json.dump(dict(cols=list(idx.columns), rows=idx.sort_values('rank').values.tolist(), days=DAYS), open(DD + 'forecast_index.json', 'w'), separators=(',', ':'), default=lambda o: None if pd.isna(o) else (o.item() if hasattr(o, 'item') else o))
idx.to_csv(O + 'forecast_by_store.csv', index=False)
mb = sum(os.path.getsize(DD + 'forecast/' + f) for f in os.listdir(DD + 'forecast')) / 1e6
print('stores', len(idx), ' forecast files MB', round(mb, 1), ' network forecast', round(idx.forecast.sum()), ' avg3', round(idx.avg3.sum()), ' hold', int(idx.hold.sum()), ' add', int(idx['add'].sum()))
print(idx.sort_values('forecast', ascending=False).head(10)[['store', 'forecast', 'avg3', 'change', 'hold', 'add']].to_string(index=False))
