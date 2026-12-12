"""Phase 9c: the December 2026 FULL-MONTH ML forecast (origin Oct 2026, h=2) with the settings that won the back-test:
v2 features + tuned XGBoost, reconciled top-down to the store x category forecast. Also writes the accuracy tables (with store names) for the dashboard.
Outputs: outputs/phase9/forecast_dec2026_fullmonth.parquet, accuracy_by_store.csv, accuracy_summary.csv"""
import sys,time,gc,os,json; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2, lib_forecast3 as L3
O='outputs/phase9/'; T0=time.time()
def log(*a): print(f'[{time.time()-T0:5.0f}s]',*a,flush=True)
d0=L.load(); d=L2.make_grid(d0); names=np.array(d0['store_names']); skus=np.array(d['sku_names']); cats=np.array(d['cat_names']); del d0; gc.collect(); log('grid ready')
TR={}; LV={}; FULL=None
for o in range(4,19):
    df,meta=L3.origin_frame_fm(d,o); keep,p,u=L2.sample_rows(df,meta)
    LV[o]=L3.agg_level(df,meta,['store','cat_id']); TR[o]=(df[keep].reset_index(drop=True),meta.loc[keep,['y1','y2']].reset_index(drop=True),p[keep],u[keep])
    if o==18: FULL=(df,meta)
    else: del df,meta
    gc.collect(); log('origin',o)
cols=[c for c in TR[4][0].columns]+['days_t']; h=2; T=20
Xs=[];ys=[];ws=[]
for tt in range(6,19):
    o=tt-h; df,yy,p,u=TR[o]; y=yy['y2'].fillna(0).values; k=(y>0)|(u<p)
    X=df[k].copy(); X['days_t']=L3.dim(tt); Xs.append(X[cols]); ys.append(y[k]); ws.append(np.where(y[k]>0,1.0,1.0/p[k]))
X=L.fix_cats(pd.concat(Xs,ignore_index=True)); y=np.concatenate(ys); w=np.concatenate(ws); log('final train rows',len(X))
m=L3.fit(X,y,w,**L3.V2_PARAMS); m.save_model('models/xgb_tweedie_fullmonth_h2_origin_oct2026.json')
df,meta=FULL; dt=L3.dim(T); te=df.copy(); te['days_t']=dt; te=L.fix_cats(te); meta=meta.copy(); meta['pred_raw']=L3.pred(m,te[X.columns])
A=[]
for tt in range(6,19):
    a=LV[tt-h].copy(); a['days_t']=L3.dim(tt); A.append(a)
A=pd.concat(A,ignore_index=True); ml=L3.fit(L3.level_xy(A,A.days_t.values),A['y2'].values,np.ones(len(A)),rounds=250)
a_te=L3.agg_level(df,meta,['store','cat_id']); a_te['lp']=L3.pred(ml,L3.level_xy(a_te,dt)); meta['pred_rcat']=L3.recon(meta.pred_raw.values,meta,['store','cat_id'],a_te[['store','cat_id','lp']])
meta['p_avg3']=meta.r_avg3*dt
out=pd.DataFrame(dict(Store=names[meta.store.values],SKU=skus[meta.sku.values],Category=cats[meta.cat_id.values],sc=meta.sc.values,is_new=meta.is_new.values,pred_raw=meta.pred_raw.values.astype('float32'),
   pred_rcat=meta.pred_rcat.values.astype('float32'),p_avg3=meta.p_avg3.values.astype('float32'),prev3_units=meta.prev3_units.values.astype('float32'),cohort=meta.cohort.values))
out.to_parquet(O+'forecast_dec2026_fullmonth.parquet')
log('Dec forecast: raw',round(float(out.pred_raw.sum())),'reconciled',round(float(out.pred_rcat.sum())),'3m avg x31',round(float(out.p_avg3.sum())),'new-to-store share',round(float(out[out.is_new].pred_rcat.sum()/out.pred_rcat.sum()),3))
# ---- accuracy tables with store names (best method = p_v2_rcat; compared with formula-style and 3-month average)
rows=[]
for hh in (1,2):
    for t in (16,17,18):
        P=pd.read_parquet(O+f'fm_preds_h{hh}_t{t}.parquet'); P['Store']=names[P.store.values]
        g=P.groupby('Store').agg(actual=('y','sum'),ml=('p_v2_rcat','sum'),avg3=('p_avg3','sum'),formula=('p_formula','sum')).reset_index(); g['h']=hh; g['month']=f'{L.MONTHS[t]:%b %Y}'; rows.append(g)
AC=pd.concat(rows); AC.to_csv(O+'accuracy_by_store.csv',index=False)
log('FINAL DONE')
