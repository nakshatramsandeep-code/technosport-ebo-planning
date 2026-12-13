"""Phase 11b: choose the most accurate forecast set-up on the TUNE months (May, Jun 2026) and score it on the untouched TEST months (Jul-Oct 2026).

Two separate choices, because reconciliation makes them independent:
  1. LEVEL (store x category totals; this sets every store and category number on the dashboard). Per store cohort
     (new up to 3 months / growing 4-9 / established 10+), pick among:
       base level model | recency+features level model | their average | a mix of the level model with the sum of the item forecasts,
     then an optional cohort correction factor (actual / forecast on the TUNE months, clipped 0.8-1.25).
  2. ITEM split (how each store x category total is shared over SKUs). Per segment (cohort x sold-here-before / new-to-store), pick blend
     weights over the XGBoost variant that wins on TUNE, LightGBM and the 3-month average (grid, step 0.1).
A choice is kept for a segment only if it beats Sandeep's current method on the TUNE months for that segment; otherwise the current method stays.
Writes outputs/phase11/selected_config.json, accuracy_summary.csv, accuracy_by_segment.csv, accuracy_by_month.csv."""
import sys, json, itertools, glob; sys.path.insert(0, 'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast3 as L3, lib_forecast4 as L4
O = 'outputs/phase11/'; TUNE = [13, 14]; TEST = [15, 16, 17, 18]; COH = {0: 'new (<=3 months)', 1: 'growing (4-9 months)', 2: 'established (10+ months)'}
P = {t: pd.read_parquet(O + f'bt_t{t}.parquet') for t in TUNE + TEST}
ITEMV = [v for v in ('base', 'rec', 'feat', 'rf') if all('p_' + v in P[t] for t in P)]; HAS_LGB = all('p_lgb' in P[t] for t in P)
print('item variants', ITEMV, '| lgb', HAS_LGB)
def wape(y, p): a = np.sum(y); return float(np.sum(np.abs(y - p)) / a) if a > 0 else np.nan
def gsum(df, col, keys): return df.groupby(keys).agg(y=('y', 'sum'), p=(col, 'sum'))
def recon(df, item_col, lvl):
    s = df.groupby(['store', 'cat_id'])[item_col].transform('sum').values; p = df[item_col].values
    return np.where(s > 0, p * np.nan_to_num(lvl) / np.where(s > 0, s, 1), 0.0)
def coverage(df, col, t):
    dt = L3.dim(t); rule = np.where(df.prev3_units > 0, np.ceil(df.p_avg3 - 1e-9), 0); budget = pd.Series(rule).groupby(df.store.values).sum().to_dict()
    shelf = L.allocate(df[col].fillna(0).values, df.store.values, budget); return float(np.minimum(df.y.values, shelf).sum() / df.y.sum())
def levels(df, col):
    y = df.y.values; p = df[col].values; out = {'item': wape(y, p)}
    for nm, keys in (('store x style-colour', ['store', 'sc']), ('store x category', ['store', 'cat_id']), ('store', ['store'])):
        g = gsum(df, col, keys); out[nm] = wape(g.y.values, g.p.values)
    out['network'] = abs(p.sum() - y.sum()) / y.sum(); out['bias'] = (p.sum() - y.sum()) / y.sum()
    g = gsum(df, col, ['store']); e = np.abs(g.p - g.y) / np.maximum(g.y, 1); out['stores within 20%'] = float((e <= 0.2).mean())
    return out

# ---------------- 1. LEVEL choice per cohort ----------------
for t in P:
    df = P[t]; df['item_sum_base'] = df.groupby(['store', 'cat_id']).p_base.transform('sum')
    df['L_base'] = df.lvl_cat; df['L_rf'] = df.lvl_rf; df['L_avg'] = 0.5 * (df.lvl_cat + df.lvl_rf)
LCAND = ['L_base', 'L_rf', 'L_avg']; MIX = [0.0, 0.25, 0.5, 0.75]
def level_vals(df, name, mix, fac):
    return (1 - mix) * df[name].values * fac + mix * df.item_sum_base.values * fac
def level_score(ts, coh, name, mix, fac=1.0):
    ys, ps = [], []
    for t in ts:
        df = P[t]; g = df[df.cohort == coh].groupby(['store', 'cat_id']).first().reset_index(); y = df[df.cohort == coh].groupby(['store', 'cat_id']).y.sum().values
        lv = (1 - mix) * g[name].values * fac + mix * g.item_sum_base.values * fac; ys.append(y); ps.append(lv)
    return wape(np.concatenate(ys), np.concatenate(ps))
cfg = {'level': {}, 'item': {}}
for c in COH:
    base_s = level_score(TUNE, c, 'L_base', 0.0)
    best = min(((level_score(TUNE, c, n, m), n, m) for n in LCAND for m in MIX), key=lambda x: x[0])
    # cohort correction factor, measured on TUNE with the chosen level
    yy = sum(P[t][P[t].cohort == c].y.sum() for t in TUNE)
    pp = sum(P[t][P[t].cohort == c].groupby(['store', 'cat_id']).first().pipe(lambda g: ((1 - best[2]) * g[best[1]] + best[2] * g.item_sum_base).sum()) for t in TUNE)
    fac = float(np.clip(yy / pp, 0.8, 1.25)) if pp > 0 else 1.0
    s_fac = level_score(TUNE, c, best[1], best[2], fac)
    use_fac = s_fac < best[0] - 0.002
    chosen = dict(level=best[1], mix=best[2], factor=fac if use_fac else 1.0, tune_wape=s_fac if use_fac else best[0], tune_wape_current=base_s)
    if chosen['tune_wape'] >= base_s - 0.002: chosen = dict(level='L_base', mix=0.0, factor=1.0, tune_wape=base_s, tune_wape_current=base_s, note='kept current (no clear gain on TUNE)')
    cfg['level'][COH[c]] = chosen; print('LEVEL', COH[c], chosen)

# ---------------- 2. ITEM split (how each store x category total is shared over SKUs) ----------------
# Chosen on the restock DECISION metric (share of actual sales covered by the shelf, same total stock), not on item WAPE:
# item WAPE rewards forecasting zero for rarely-sold items (a zero forecast scores 100%), which would starve new-to-store items of stock.
# Candidates are global (one split rule for all stores); a candidate replaces Sandeep's only if coverage on TUNE improves by at least 0.3 points
# and store x style-colour WAPE is not worse by more than 0.5 points.
CANDS = {'base': (1.0, 0.0, 'base')}
for v in ITEMV:
    if v != 'base': CANDS[v] = (1.0, 0.0, v)
if HAS_LGB:
    CANDS['lgb'] = (0.0, 1.0, 'base')
    for v in ITEMV: CANDS[f'{v}+lgb'] = (0.5, 0.5, v)
def item_cols(df, w0, w1, v): return w0 * df['p_' + v].values + w1 * (df.p_lgb.values if HAS_LGB else 0)
score = {}
for k, (w0, w1, v) in CANDS.items():
    cov, scw = [], []
    for t in TUNE:
        df = P[t]; df['_it'] = item_cols(df, w0, w1, v); df['_r'] = recon(df, '_it', df.lvl_cat.values)
        cov.append(coverage(df, '_r', t)); g = gsum(df, '_it', ['store', 'sc']); scw.append(wape(g.y.values, g.p.values))
    score[k] = (float(np.mean(cov)), float(np.mean(scw))); print('ITEM candidate', k, 'TUNE coverage %.4f  store x style-colour WAPE %.4f' % score[k])
cb = score['base']; ok = {k: v for k, v in score.items() if v[0] >= cb[0] + 0.003 and v[1] <= cb[1] + 0.005}
pick = max(ok, key=lambda k: ok[k][0]) if ok else 'base'; w0, w1, v = CANDS[pick]
best_x = v
for c in COH:
    for new in (False, True):
        cfg['item'][f'{COH[c]} | {"new to store" if new else "sold here before"}'] = dict(model=v, w=[w0, w1], candidate=pick, tune_coverage=score[pick][0], tune_coverage_current=cb[0])
print('ITEM split chosen:', pick, score[pick], '| current', cb)

# ---------------- apply the chosen set-up to every month, score ----------------
def apply(df): return L4.apply_config(df, cfg)[0]          # same code the final December forecast uses
rows, segrows = [], []
for t in TUNE + TEST:
    df = P[t]; part = 'TUNE' if t in TUNE else 'TEST'
    df['m_current'] = recon(df, 'p_base', df.lvl_cat.values); df['m_new'] = apply(df); df['m_avg3'] = df.p_avg3
    for meth in ('m_current', 'm_new', 'm_avg3'):
        r = levels(df, meth); r.update(month=f'{L.MONTHS[t]:%b %Y}', part=part, method=meth, coverage=coverage(df, meth, t)); rows.append(r)
        for c in COH:
            sub = df[df.cohort == c]
            if len(sub) and sub.y.sum() > 0:
                g = gsum(sub, meth, ['store', 'cat_id']); gs = gsum(sub, meth, ['store'])
                segrows.append(dict(month=f'{L.MONTHS[t]:%b %Y}', part=part, method=meth, segment=COH[c], stores=sub.store.nunique(),
                                    store_x_category=wape(g.y.values, g.p.values), store=wape(gs.y.values, gs.p.values), bias=(sub[meth].sum() - sub.y.sum()) / sub.y.sum()))
R = pd.DataFrame(rows); S = pd.DataFrame(segrows)
R.to_csv(O + 'accuracy_by_month.csv', index=False)
num = ['item', 'store x style-colour', 'store x category', 'store', 'network', 'bias', 'stores within 20%', 'coverage']
summ = R.groupby(['part', 'method'])[num].mean().round(4); summ.to_csv(O + 'accuracy_summary.csv'); print('\n', summ.to_string())
seg = S.groupby(['part', 'segment', 'method'])[['store_x_category', 'store', 'bias']].mean().round(4); seg.to_csv(O + 'accuracy_by_segment.csv'); print('\n', seg.to_string())
cfg['best_xgb_variant'] = best_x; cfg['tune_months'] = [f'{L.MONTHS[t]:%b %Y}' for t in TUNE]; cfg['test_months'] = [f'{L.MONTHS[t]:%b %Y}' for t in TEST]
json.dump(cfg, open(O + 'selected_config.json', 'w'), indent=1, default=float)
