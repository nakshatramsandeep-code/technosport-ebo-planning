"""Phase 9a: rolling-origin back-test of the FULL-MONTH ML forecast against what actually sold in that month.
Test months: Aug, Sep, Oct 2026 (t=16,17,18) at h=1 and h=2; Jul 2026 (t=15) is only used to pick blend weights / bias factors.
Variants:  v0 = Phase-3 features;  v1 = v0 + size-curve / style-colour features + days in month;  v2 = v1 with tuned XGBoost settings.
Level models (store x category, store x style-colour) are trained for top-down reconciliation.
Baselines: last month, 3-month average, 6-month average, and 'formula' = 3-month rate x last year's seasonal ratio for the category (the method-document idea).
Writes outputs/phase9/fm_preds_h{h}_t{t}.parquet (one row per store x SKU in the forecast set). Usage: python pipeline/23_fullmonth_backtest.py [v0,v1,v2]"""
import sys,time,os,gc; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2, lib_forecast3 as L3
O='outputs/phase9/'; T0=time.time(); VARS=(sys.argv[1] if len(sys.argv)>1 else 'v0,v1,v2').split(',')
def log(*a): print(f'[{time.time()-T0:5.0f}s]',*a,flush=True)
d0=L.load(); d=L2.make_grid(d0); del d0; gc.collect(); log('grid ready')
TESTS=[(h,t) for h in (1,2) for t in (15,16,17,18)]; TEST_ORIGINS={t-h for h,t in TESTS}; ORIGINS=range(4,19)
TR={}; FULL={}; LV={}
for o in ORIGINS:
    df,meta=L3.origin_frame_fm(d,o); keep,p,u=L2.sample_rows(df,meta)
    LV[o]={'cat':L3.agg_level(df,meta,['store','cat_id']),'sc':L3.agg_level(df,meta,['store','sc'],('sc_net_3m',))}
    TR[o]=(df[keep].reset_index(drop=True),meta.loc[keep,['y1','y2']].reset_index(drop=True),p[keep],u[keep])
    if o in TEST_ORIGINS: FULL[o]=(df,meta)
    del df,meta; gc.collect(); log('origin',o,'train rows',len(TR[o][0]))
V0COLS=[c for c in TR[4][0].columns if c not in L3.EXTRA]; V1COLS=V0COLS+L3.EXTRA+['days_t']
def train_xy(h,t,cols):
    Xs=[];ys=[];ws=[]
    for tt in range(6,t-h+1):
        o=tt-h; df,yy,p,u=TR[o]; y=yy['y%d'%h].fillna(0).values; k=(y>0)|(u<p)
        X=df[k].copy(); X['days_t']=L3.dim(tt); Xs.append(X[[c for c in cols if c in X.columns]]); ys.append(y[k]); ws.append(np.where(y[k]>0,1.0,1.0/p[k]))
    return L.fix_cats(pd.concat(Xs,ignore_index=True)),np.concatenate(ys),np.concatenate(ws)
# category month totals of the stores open since the start (for the formula baseline's seasonal ratio)
old=d['sfirst'][d['store']]<=0; catmon=np.zeros((len(d['cat_names']),L.NM))
for m in range(L.NM): catmon[:,m]=np.bincount(d['cat'][old],np.nan_to_num(d['M'][old,m]),len(d['cat_names']))
def formula_ratio(o,t):
    r=np.ones(len(d['cat_names']))
    if t-12<0 or o-14<0: return r
    base=catmon[:,o-14:o-12+1].mean(1); tgt=catmon[:,t-12]
    ok=base*3>=60; r[ok]=np.clip(tgt[ok]/base[ok],0.5,2.0); return r
for h,t in TESTS:
    fn=O+f'fm_preds_h{h}_t{t}.parquet'
    if os.path.exists(fn) and len(VARS)==3: log('skip',fn); continue
    o=t-h; df,meta=FULL[o]; meta=meta.copy(); y=meta['y%d'%h].values; meta['y']=y; dt=L3.dim(t)
    te=df.copy(); te['days_t']=dt; te=L.fix_cats(te)
    meta['p_last']=meta.r_last*dt; meta['p_avg3']=meta.r_avg3*dt; meta['p_avg6']=meta.r_avg6*dt
    meta['p_formula']=meta.p_avg3*formula_ratio(o,t)[meta.cat_id.values]
    for v in VARS:
        cols=V0COLS if v=='v0' else V1COLS; prm=L3.V2_PARAMS if v=='v2' else L3.V0_PARAMS
        X,yy,w=train_xy(h,t,cols); log(f'h={h} t={L.MONTHS[t]:%b%y} {v}: train rows {len(X)} positives {(yy>0).sum()}')
        m=L3.fit(X,yy,w,**prm); meta['p_'+v]=L3.pred(m,te[X.columns]); del X,yy,w,m; gc.collect()
    # level models (shared by all variants): store x category and store x style-colour
    for name,keys,extra in (('cat',['store','cat_id'],()),('sc',['store','sc'],('sc_net_3m',))):
        A=[]
        for tt in range(6,t-h+1):
            a=LV[tt-h][name].copy(); a['days_t']=L3.dim(tt); A.append(a)
        A=pd.concat(A,ignore_index=True); Xa=L3.level_xy(A,A.days_t.values,extra); Xa['days_t']=A.days_t.values
        ml=L3.fit(Xa,A['y%d'%h].values,np.ones(len(A)),rounds=250)
        a_te=L3.agg_level(df,meta,keys,extra); Xt=L3.level_xy(a_te,dt,extra); a_te['lp']=L3.pred(ml,Xt); lp=a_te[keys+['lp']]
        for v in [x for x in VARS if x!='v0']:
            meta[f'p_{v}_r{name}']=L3.recon(meta['p_'+v].values,meta,keys,lp)
        meta['p_lvl_'+name]=meta[keys].merge(lp,on=keys,how='left')['lp'].values
    keepc=['pair','store','sku','cat_id','sc','is_new','y','sold_prev3','prev3_units','cohort']+[c for c in meta.columns if c.startswith('p_')]
    meta[keepc].astype({c:'float32' for c in keepc if c.startswith('p_') or c in ('y','prev3_units')}).to_parquet(fn); log('saved',fn)
log('BACKTEST DONE')
