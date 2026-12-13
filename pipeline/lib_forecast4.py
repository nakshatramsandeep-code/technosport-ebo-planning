"""Phase 11 library (accuracy work): shared by 30_accuracy_backtest.py, 31_accuracy_select.py and 33_final_forecast.py.
 - extra leak-free features from the dated bills (end-of-month sales, days the store was open, sales per open day)
 - recency weights
 - apply_config(): turns the item and level forecasts into the final forecast, using the set-up chosen on the TUNE months."""
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast3 as L3
HL = 6.0                                                          # recency half-life in months
EXF = ('open_days_o', 'store_rate_o', 'store_late_o')             # extra store-level features (level model)
NEWF = ['late_o', 'late_share_o', 'open_days_o', 'lag1_per_open_day', 'store_rate_o', 'store_late_o']
COH = {0: 'new (<=3 months)', 1: 'growing (4-9 months)', 2: 'established (10+ months)'}

def open_days(store_names):
    """Days each store was open in each month (from its first bill date, the opening proxy used since Phase 1)."""
    B = pd.read_parquet('data_clean/bill_lines.parquet', columns=['Store', 'Bill Date']); fb_all = B.groupby('Store')['Bill Date'].min()
    OPEN = np.zeros((len(store_names), L.NM), np.float32)
    for s, nm in enumerate(store_names):
        fb = fb_all.get(nm)
        if fb is None or pd.isna(fb): continue
        for t, m in enumerate(L.MONTHS):
            end = m + pd.offsets.MonthEnd(0)
            OPEN[s, t] = 0 if fb > end else (L3.dim(t) if fb <= m else (end - fb).days + 1)
    return OPEN

def store_late(d, ns):
    """Units each store sold after day 21 of each month."""
    st_late = np.zeros((ns, L.NM), np.float32); np.add.at(st_late, d['store'], np.nan_to_num(d['M']) - np.nan_to_num(d['F3'])); return st_late

def frame(d, o, OPEN, ST_LATE):
    """Sandeep's full-month origin frame (lib_forecast3.origin_frame_fm) plus the new bill-based features. Uses months <= o only."""
    df, meta = L3.origin_frame_fm(d, o); idx = meta.pair.values; st = meta.store.values
    Mo = np.nan_to_num(d['M'][idx, o]); late = Mo - np.nan_to_num(d['F3'][idx, o]); od = OPEN[st, o]
    df['late_o'] = late.astype(np.float32); df['late_share_o'] = (late / (Mo + 0.5)).astype(np.float32)
    df['open_days_o'] = od; df['lag1_per_open_day'] = (Mo / np.maximum(od, 1)).astype(np.float32)
    df['store_rate_o'] = (df.store_total_o.values / np.maximum(od, 1)).astype(np.float32); df['store_late_o'] = ST_LATE[st, o]
    return df, meta

def rec_weight(target_t, row_tt, h):
    return 0.5 ** ((target_t - h - np.asarray(row_tt, float)) / HL)

def recon(df, item, lvl):
    """Scale item forecasts within each store x category so they add up to the level forecast (same rule as lib_forecast3.recon)."""
    s = pd.Series(item).groupby([df.store.values, df.cat_id.values]).transform('sum').values
    return np.where(s > 0, item * np.nan_to_num(lvl) / np.where(s > 0, s, 1), 0.0)

def apply_config(df, cfg):
    """df: one row per store x SKU with p_base, p_<variant>, p_lgb, p_avg3, lvl_cat, lvl_rf, cohort, is_new, store, cat_id.
    Returns (final forecast, item split before reconciliation, level forecast per row)."""
    item_sum_base = pd.Series(df.p_base.values).groupby([df.store.values, df.cat_id.values]).transform('sum').values
    LV = {'L_base': df.lvl_cat.values, 'L_rf': df.lvl_rf.values, 'L_avg': 0.5 * (df.lvl_cat.values + df.lvl_rf.values)}
    item = np.zeros(len(df)); lvl = np.zeros(len(df))
    for c, cname in COH.items():
        lc = cfg['level'][cname]; m = df.cohort.values == c
        lvl[m] = ((1 - lc['mix']) * LV[lc['level']][m] + lc['mix'] * item_sum_base[m]) * lc['factor']
        for new in (False, True):
            ic = cfg['item'][f'{cname} | {"new to store" if new else "sold here before"}']; mm = m & (df.is_new.values == new)
            lg = df.p_lgb.values[mm] if 'p_lgb' in df else 0.0
            item[mm] = ic['w'][0] * df['p_' + ic['model']].values[mm] + ic['w'][1] * lg + (1 - ic['w'][0] - ic['w'][1]) * df.p_avg3.values[mm]
    return recon(df, item, lvl), item, lvl
