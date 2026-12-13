"""Phase 11a: train / tune / test back-test for the December-horizon forecast (made 2 months ahead, whole-month target), to find
changes that make the forecast more accurate WITHOUT changing what the dashboard shows.

Split by time (a random 80/20 split would let the model learn from later months to predict earlier ones):
  TUNE months  : May 2026 (t=13), Jun 2026 (t=14)  -> used to choose settings, weights and per-segment rules
  TEST months  : Jul, Aug, Sep, Oct 2026 (t=15..18) -> about 20% of the 19 months; used ONLY to score, never to choose anything
For every target month t, the model is trained on target months 6..t-2 only (what was known at the forecast date), exactly like Sandeep's back-test.

Item-level variants (all XGBoost tweedie unless said):
  base  : Sandeep's current model (v1 feature set, V2_PARAMS, standard weights)  = what the dashboard uses today
  rec   : base + recency weighting (training rows of older target months count less; half-life HL months)
  feat  : base + new features from the dated bills (end-of-month sales, days the store was open, sales per open day)
  rf    : rec + feat together
  lgb   : LightGBM tweedie on the rf setup (for blending)
Store x category level models (items are scaled to add up to them, as today):
  lvl_cat : Sandeep's level model (saved per month)        lvl_rf : same + recency weighting + store open-days / rate features
Writes outputs/phase11/bt_t{t}.parquet (one row per store x SKU in the forecast set). Resumable: finished months/variants are skipped.
usage: python pipeline/30_accuracy_backtest.py [variants comma-separated]  (default: base,rec,feat,rf,lgb)"""
import sys, time, gc, os; sys.path.insert(0, 'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2, lib_forecast3 as L3
O = 'outputs/phase11/'; os.makedirs(O, exist_ok=True); T0 = time.time()
def log(*a): print(f'[{time.time()-T0:6.0f}s]', *a, flush=True)
H = 2; TUNE = [13, 14]; TEST = [15, 16, 17, 18]; TARGETS = TUNE + TEST
HL = 6.0                                   # recency half-life in months
VARS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['base', 'rec', 'feat', 'rf', 'lgb']

d0 = L.load(); d = L2.make_grid(d0); names = np.array(d0['store_names']); del d0; gc.collect(); log('grid ready')
# ---- store days open per month, from the first bill date (opening proxy, same as Phase 1) ----
B = pd.read_parquet('data_clean/bill_lines.parquet', columns=['Store', 'Bill Date'])
first_bill = B.groupby('Store')['Bill Date'].min(); del B
DIM = np.array([L3.dim(t) for t in range(L.NM)])
OPEN = np.zeros((len(names), L.NM), np.float32)
for s, nm in enumerate(names):
    fb = first_bill.get(nm)
    if fb is None or pd.isna(fb): continue
    for t, m in enumerate(L.MONTHS):
        end = m + pd.offsets.MonthEnd(0)
        OPEN[s, t] = 0 if fb > end else (DIM[t] if fb <= m else (end - fb).days + 1)
EXF = ('open_days_o', 'store_rate_o', 'store_late_o')
NEWF = ['late_o', 'late_share_o', 'open_days_o', 'lag1_per_open_day', 'store_rate_o', 'store_late_o']
st_late = np.zeros((len(names), L.NM), np.float32)
np.add.at(st_late, d['store'], np.nan_to_num(d['M']) - np.nan_to_num(d['F3']))

def frame(o):
    df, meta = L3.origin_frame_fm(d, o); idx = meta.pair.values; st = meta.store.values
    Mo = np.nan_to_num(d['M'][idx, o]); late = Mo - np.nan_to_num(d['F3'][idx, o])          # units sold after day 21 of the origin month
    od = OPEN[st, o]
    df['late_o'] = late.astype(np.float32); df['late_share_o'] = (late / (Mo + 0.5)).astype(np.float32)
    df['open_days_o'] = od; df['lag1_per_open_day'] = (Mo / np.maximum(od, 1)).astype(np.float32)
    df['store_rate_o'] = (df.store_total_o.values / np.maximum(od, 1)).astype(np.float32); df['store_late_o'] = st_late[st, o]
    return df, meta

need_o = sorted({tt - H for t in TARGETS for tt in range(6, t - H + 1)} | {t - H for t in TARGETS})
TR, LV, FULL = {}, {}, {}
for o in need_o:
    df, meta = frame(o); keep, p, u = L2.sample_rows(df, meta)
    LV[o] = L3.agg_level(df, meta, ['store', 'cat_id'], EXF)
    TR[o] = (df[keep].reset_index(drop=True), meta.loc[keep, ['y1', 'y2']].reset_index(drop=True), p[keep], u[keep])
    if o in {t - H for t in TARGETS}: FULL[o] = (df, meta)
    else: del df, meta
    gc.collect(); log('origin', o, 'train rows', len(TR[o][0]))
BASEC = [c for c in TR[need_o[0]][0].columns if c not in NEWF] + ['days_t']      # Sandeep's v1 set (+ days_t)
FEATC = BASEC + NEWF

def train_xy(t, cols, rec):
    Xs, ys, ws = [], [], []
    for tt in range(6, t - H + 1):
        o = tt - H; df, yy, p, u = TR[o]; y = yy['y%d' % H].fillna(0).values; k = (y > 0) | (u < p)
        X = df[k].copy(); X['days_t'] = L3.dim(tt); Xs.append(X[cols]); ys.append(y[k])
        w = np.where(y[k] > 0, 1.0, 1.0 / p[k])
        if rec: w = w * 0.5 ** ((t - H - tt) / HL)
        ws.append(w)
    return L.fix_cats(pd.concat(Xs, ignore_index=True)), np.concatenate(ys), np.concatenate(ws)

def fit_lgb(X, y, w):
    import lightgbm as lgb
    p = dict(objective='tweedie', tweedie_variance_power=1.2, learning_rate=0.05, num_leaves=127, min_data_in_leaf=40, feature_fraction=0.7,
             bagging_fraction=0.8, bagging_freq=1, verbose=-1, num_threads=12, seed=0)
    return lgb.train(p, lgb.Dataset(X, y, weight=w, categorical_feature=['cat', 'colour_group', 'cohort']), 500)

SPEC = {'base': (BASEC, False, 'xgb'), 'rec': (BASEC, True, 'xgb'), 'feat': (FEATC, False, 'xgb'), 'rf': (FEATC, True, 'xgb'), 'lgb': (FEATC, True, 'lgb')}
for t in TARGETS:
    fn = O + f'bt_t{t}.parquet'; o = t - H; df, meta = FULL[o]; dt = L3.dim(t)
    if os.path.exists(fn): out = pd.read_parquet(fn)
    else:
        out = pd.DataFrame({'pair': meta.pair.values, 'store': meta.store.values, 'sku': meta.sku.values, 'cat_id': meta.cat_id.values, 'sc': meta.sc.values,
                            'is_new': meta.is_new.values, 'cohort': meta.cohort.values, 'y': meta['y%d' % H].values.astype('float32'),
                            'sold_prev3': meta.sold_prev3.values, 'prev3_units': meta.prev3_units.values.astype('float32'),
                            'p_avg3': (meta.r_avg3 * dt).values.astype('float32'), 'p_last': (meta.r_last * dt).values.astype('float32')})
        # store x category level model (same as Sandeep's reconciliation step)
        A = []
        for tt in range(6, t - H + 1):
            a = LV[tt - H].copy(); a['days_t'] = L3.dim(tt); A.append(a)
        A = pd.concat(A, ignore_index=True); ml = L3.fit(L3.level_xy(A, A.days_t.values), A['y%d' % H].values, np.ones(len(A)), rounds=250)
        a_te = L3.agg_level(df, meta, ['store', 'cat_id'], EXF); a_te['lp'] = L3.pred(ml, L3.level_xy(a_te, dt))
        out['lvl_cat'] = out[['store', 'cat_id']].merge(a_te[['store', 'cat_id', 'lp']], on=['store', 'cat_id'], how='left')['lp'].values.astype('float32')
        tt_arr = np.concatenate([np.full(len(LV[tt - H]), tt) for tt in range(6, t - H + 1)]); wr = 0.5 ** ((t - H - tt_arr) / HL)
        Xr = L3.level_xy(A, A.days_t.values, EXF); ml2 = L3.fit(Xr, A['y%d' % H].values, wr, rounds=250)
        a_te['lp2'] = L3.pred(ml2, L3.level_xy(a_te, dt, EXF))
        out['lvl_rf'] = out[['store', 'cat_id']].merge(a_te[['store', 'cat_id', 'lp2']], on=['store', 'cat_id'], how='left')['lp2'].values.astype('float32')
    te = df.copy(); te['days_t'] = dt; te = L.fix_cats(te)
    for v in VARS:
        if 'p_' + v in out.columns: continue
        cols, rec, kind = SPEC[v]; X, y, w = train_xy(t, cols, rec); log(f't={L.MONTHS[t]:%b%y} {v}: train rows {len(X)}')
        if kind == 'xgb': m = L3.fit(X, y, w, **L3.V2_PARAMS); out['p_' + v] = L3.pred(m, te[cols]).astype('float32')
        else: m = fit_lgb(X, y, w); out['p_' + v] = m.predict(te[cols]).astype('float32')
        del X, y, w, m; gc.collect(); out.to_parquet(fn); log('saved', v, fn)
    out.to_parquet(fn)
log('BACKTEST DONE')
