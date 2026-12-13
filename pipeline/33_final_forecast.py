"""Phase 11c: the December 2026 full-month forecast (origin Oct 2026, 2 months ahead) with the set-up chosen in 31_accuracy_select.py
(outputs/phase11/selected_config.json). Same data, same horizon and same output file as 25_fullmonth_final.py, so the dashboard
export (27_roles_health.py, 28_network_roles.py, 26_export_forecast_ml.py) runs unchanged.

Output columns are those of 25 (pred_raw, pred_rcat, ...). pred_rcat = the improved forecast. pred_rcat_current = Sandeep's method
re-run on the same data, kept for comparison. Models are saved in models/.
Outputs: outputs/phase9/forecast_dec2026_fullmonth.parquet (the dashboard input), outputs/phase11/forecast_dec2026_compare.parquet"""
import sys, time, gc, os, json; sys.path.insert(0, 'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2, lib_forecast3 as L3, lib_forecast4 as L4
O9 = 'outputs/phase9/'; O = 'outputs/phase11/'; os.makedirs('models', exist_ok=True); T0 = time.time()
def log(*a): print(f'[{time.time()-T0:6.0f}s]', *a, flush=True)
cfg = json.load(open(O + 'selected_config.json')); H = 2; T = 20; ORIG = 18
need_items = {'base'} | {v['model'] for v in cfg['item'].values()} | ({'lgb'} if any(v['w'][1] > 0 for v in cfg['item'].values()) else set())
log('item models needed', sorted(need_items))

d0 = L.load(); d = L2.make_grid(d0); names = np.array(d0['store_names']); skus = np.array(d['sku_names']); cats = np.array(d['cat_names']); del d0; gc.collect()
OPEN = L4.open_days(names); STL = L4.store_late(d, len(names)); log('grid ready')
TR, LV, FULL = {}, {}, None
for o in range(4, ORIG + 1):
    df, meta = L4.frame(d, o, OPEN, STL); keep, p, u = L2.sample_rows(df, meta)
    LV[o] = L3.agg_level(df, meta, ['store', 'cat_id'], L4.EXF)
    TR[o] = (df[keep].reset_index(drop=True), meta.loc[keep, ['y1', 'y2']].reset_index(drop=True), p[keep], u[keep])
    if o == ORIG: FULL = (df, meta)
    else: del df, meta
    gc.collect()
log('frames ready')
BASEC = [c for c in TR[4][0].columns if c not in L4.NEWF] + ['days_t']; FEATC = BASEC + L4.NEWF
SPEC = {'base': (BASEC, False, 'xgb'), 'rec': (BASEC, True, 'xgb'), 'feat': (FEATC, False, 'xgb'), 'rf': (FEATC, True, 'xgb'), 'lgb': (FEATC, True, 'lgb')}
def train_xy(cols, rec):
    Xs, ys, ws = [], [], []
    for tt in range(6, ORIG + 1):
        o = tt - H; df, yy, p, u = TR[o]; y = yy['y2'].fillna(0).values; k = (y > 0) | (u < p)
        X = df[k].copy(); X['days_t'] = L3.dim(tt); Xs.append(X[cols]); ys.append(y[k]); w = np.where(y[k] > 0, 1.0, 1.0 / p[k])
        if rec: w = w * L4.rec_weight(T, np.full(len(w), tt), H)
        ws.append(w)
    return L.fix_cats(pd.concat(Xs, ignore_index=True)), np.concatenate(ys), np.concatenate(ws)
df, meta = FULL; dt = L3.dim(T); te = df.copy(); te['days_t'] = dt; te = L.fix_cats(te)
out = pd.DataFrame({'store': meta.store.values, 'sku': meta.sku.values, 'cat_id': meta.cat_id.values, 'sc': meta.sc.values, 'is_new': meta.is_new.values,
                    'cohort': meta.cohort.values, 'p_avg3': (meta.r_avg3 * dt).values, 'prev3_units': meta.prev3_units.values})
for v in sorted(need_items):
    cols, rec, kind = SPEC[v]; X, y, w = train_xy(cols, rec); log(v, 'train rows', len(X))
    if kind == 'xgb':
        m = L3.fit(X, y, w, **L3.V2_PARAMS); out['p_' + v] = L3.pred(m, te[cols]); m.save_model(f'models/xgb_fullmonth_h2_oct2026_{v}.json')
    else:
        import lightgbm as lgb
        p = dict(objective='tweedie', tweedie_variance_power=1.2, learning_rate=0.05, num_leaves=127, min_data_in_leaf=40, feature_fraction=0.7,
                 bagging_fraction=0.8, bagging_freq=1, verbose=-1, num_threads=12, seed=0)
        m = lgb.train(p, lgb.Dataset(X, y, weight=w, categorical_feature=['cat', 'colour_group', 'cohort']), 500); out['p_' + v] = m.predict(te[cols])
        m.save_model(f'models/lgb_fullmonth_h2_oct2026_{v}.txt')
    del X, y, w, m; gc.collect()
# level models: Sandeep's (lvl_cat) and recency + store-feature version (lvl_rf)
A = []
for tt in range(6, ORIG + 1):
    a = LV[tt - H].copy(); a['days_t'] = L3.dim(tt); a['_tt'] = tt; A.append(a)
A = pd.concat(A, ignore_index=True); a_te = L3.agg_level(df, meta, ['store', 'cat_id'], L4.EXF)
ml = L3.fit(L3.level_xy(A, A.days_t.values), A['y2'].values, np.ones(len(A)), rounds=250); a_te['lp'] = L3.pred(ml, L3.level_xy(a_te, dt))
ml2 = L3.fit(L3.level_xy(A, A.days_t.values, L4.EXF), A['y2'].values, L4.rec_weight(T, A._tt.values, H), rounds=250); a_te['lp2'] = L3.pred(ml2, L3.level_xy(a_te, dt, L4.EXF))
lk = out[['store', 'cat_id']].merge(a_te[['store', 'cat_id', 'lp', 'lp2']], on=['store', 'cat_id'], how='left')
out['lvl_cat'] = lk.lp.values; out['lvl_rf'] = lk.lp2.values
# final forecast
out['pred_rcat_current'] = L4.recon(out, out.p_base.values, out.lvl_cat.values)       # Sandeep's method on this data
final, item, lvl = L4.apply_config(out, cfg); out['pred_rcat'] = final; out['pred_raw'] = item
res = pd.DataFrame(dict(Store=names[out.store.values], SKU=skus[out.sku.values], Category=cats[out.cat_id.values], sc=out.sc.values, is_new=out.is_new.values,
                        pred_raw=out.pred_raw.astype('float32'), pred_rcat=out.pred_rcat.astype('float32'), p_avg3=out.p_avg3.astype('float32'),
                        prev3_units=out.prev3_units.astype('float32'), cohort=out.cohort.values))
res.to_parquet(O9 + 'forecast_dec2026_fullmonth.parquet')
res.assign(pred_rcat_current=out.pred_rcat_current.astype('float32').values).to_parquet(O + 'forecast_dec2026_compare.parquet')
log('Dec forecast: improved', round(float(out.pred_rcat.sum())), '| current method', round(float(out.pred_rcat_current.sum())), '| 3m avg x31', round(float(out.p_avg3.sum())))
for c, cn in L4.COH.items():
    m = out.cohort.values == c; log(f'  {cn}: stores {len(np.unique(out.store.values[m]))} improved {out.pred_rcat.values[m].sum():.0f} current {out.pred_rcat_current.values[m].sum():.0f}')
