"""Phase 3b runner: extended forecast set (history pairs + never-sold-here candidates). Same backtest design as 06 (h=1 and h=2, test months Jul-Oct 2026,
Jul only feeds bias correction). XGBoost tweedie. Compares against the Phase-3 model (history pairs only) and the baselines on the SAME expanded demand."""
import sys,time,os,json,gc; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2
O='outputs/phase3/'; T0=time.time()
def log(*a): print(f'[{time.time()-T0:5.0f}s]',*a,flush=True)
d0=L.load(); d=L2.make_grid(d0); ncat=len(d['cat_names']); del d0; gc.collect(); log('grid ready')
TEST_ORIGINS={13,14,15,16,17,18}; ORIGINS=range(4,19)
FEATS=None; TR={}; FULL={}; SC={}
def agg_sc(df,meta):
    g=pd.DataFrame({'store':meta.store.values,'cat_id':meta.cat_id.values})
    for c in ['lag1','lag2','lag3','sum_m4_6','roll3','roll6','first3w_latest']: g[c]=df[c].astype(float).fillna(0).values
    g['n_items']=1; g['n_new']=meta.is_new.astype(int).values; g['n_sold3']=meta.sold_prev3.astype(int).values; g['y1']=meta.y1.values; g['y2']=meta.y2.values
    for c in ['store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o']: g[c]=df[c].astype(float).values
    a=g.groupby(['store','cat_id']).agg({**{c:'sum' for c in ['lag1','lag2','lag3','sum_m4_6','roll3','roll6','first3w_latest','n_items','n_new','n_sold3','y1','y2']},
        **{c:'first' for c in ['store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o']}}).reset_index()
    a['cat']=a.cat_id.astype(int); a['cohort']=a.cohort.astype(int); return a
SCF=['lag1','lag2','lag3','sum_m4_6','roll3','roll6','first3w_latest','n_items','n_new','n_sold3','store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o','cat']
def sc_xy(a):
    X=a[SCF].copy()
    for c in ('cat','cohort'): X[c]=pd.Categorical(X[c].astype(int),categories=range(60 if c=='cat' else 12))
    return X
# ---------- precompute origin frames ----------
for o in ORIGINS:
    df,meta=L2.origin_frame(d,o); SC[o]=agg_sc(df,meta); keep,p,u=L2.sample_rows(df,meta)
    TR[o]=(df[keep].reset_index(drop=True),meta.loc[keep,['y1','y2']].reset_index(drop=True),p[keep],u[keep])
    if o in TEST_ORIGINS: FULL[o]=(df,meta)
    del df,meta; gc.collect()
    log('origin',o,'rows kept for training',len(TR[o][0]))
def train_xy(h,t):
    """Training rows: origins o'=t'-h for target months t' in 6..t-h. Zeros thinned and re-weighted."""
    Xs=[];ys=[];ws=[]
    for tt in range(6,t-h+1):
        o=tt-h; df,yy,p,u=TR[o]; y=yy['y%d'%h].fillna(0).values; k=(y>0)|(u<p)
        Xs.append(df[k]); ys.append(y[k]); ws.append(np.where(y[k]>0,1.0,1.0/p[k]))
    return L.fix_cats(pd.concat(Xs,ignore_index=True)),np.concatenate(ys),np.concatenate(ws)
def sc_model(h,t,test_df,test_meta):
    A=pd.concat([SC[tt-h] for tt in range(6,t-h+1)],ignore_index=True); m=L.fit_xgb(sc_xy(A),A['y%d'%h].values,np.ones(len(A)),rounds=250)
    a=agg_sc(test_df,test_meta); a['sc_pred']=L.pred_xgb(m,sc_xy(a)); return a[['store','cat_id','sc_pred']]
# ---------- backtest ----------
KEEPCOLS=['pair','store','sku','cat_id','is_new','y','b_rule','b_last','b_avg3','b_avg6','prev3_units','sold_prev3','cohort','p_ext','p_recon']
for h in (1,2):
    for t in (15,16,17,18):
        fn=O+f'ext_preds_h{h}_t{t}.parquet'
        if os.path.exists(fn): continue
        o=t-h; df,meta=FULL[o]; X,y,w=train_xy(h,t); log(f'h={h} test={L.MONTHS[t]:%b%y} train rows {len(X)} (positives {(y>0).sum()}) test rows {len(df)}')
        m=L.fit_xgb(X,y,w); te=L.fix_cats(df); meta=meta.copy(); meta['y']=meta['y%d'%h]; meta['p_ext']=L.pred_xgb(m,te)
        scp=sc_model(h,t,df,meta); meta=meta.merge(scp,on=['store','cat_id'],how='left')
        gs=meta.groupby(['store','cat_id']).p_ext.transform('sum'); meta['p_recon']=np.where(gs>0,meta.p_ext*meta.sc_pred/gs.replace(0,np.nan),0.0)
        meta[KEEPCOLS].astype({c:'float32' for c in ['b_rule','b_last','b_avg3','b_avg6','prev3_units','y','p_ext','p_recon']}).to_parquet(fn); log('saved',fn)
        if h==1 and t==18:
            imp=pd.Series(m.get_score(importance_type='gain')).sort_values(ascending=False); imp.rename('gain').to_csv(O+'feature_importance_extended.csv')
# ---------- evaluate ----------
import pickle
old={k:v for k,v in pickle.load(open(O+'preds_cache.pkl','rb')).items()}
topcats=list(pd.Series(np.nan_to_num(d['M']).sum(1)).groupby(d['cat']).sum().sort_values(ascending=False).index[:6])
def bc_factors(prev):
    g=prev.y.sum()/prev.p_ext.sum(); s=prev.groupby('store').agg(A=('y','sum'),P=('p_ext','sum'))
    return pd.Series(np.where(s.P>=20,(s.A/s.P.replace(0,np.nan)).clip(0.5,2.0),g),index=s.index),g
rows=[]; P={}
for h in (1,2):
    for t in (15,16,17,18): P[(h,t)]=pd.read_parquet(O+f'ext_preds_h{h}_t{t}.parquet')
for h in (1,2):
    for t in (16,17,18):
        meta=P[(h,t)].copy(); fs,g=bc_factors(P[(h,t-1)]); meta['p_ext_bc']=meta.p_ext*meta.store.map(fs).fillna(g).values
        ob=old[(h,t)][['store','sku','p_xgb']].rename(columns={'p_xgb':'p_old'})
        meta=meta.merge(ob,on=['store','sku'],how='left'); meta['p_old']=meta.p_old.fillna(0)
        y=meta.y.values; store=meta.store.values; budget=meta.groupby('store').b_rule.sum().to_dict(); allact=d['F3'][:,t].sum()
        M={'rule (current: 3m avg rate x 3 wk, rounded up)':'b_rule','last month':'b_last','3-month average':'b_avg3','6-month average':'b_avg6',
           'XGBoost, Phase 3 (history pairs only)':'p_old','XGBoost, extended set':'p_ext','Extended + bias correction':'p_ext_bc','Extended, top-down reconciled':'p_recon'}
        seg={'all':np.ones(len(meta),bool),'has history in this store':~meta.is_new.values,'NEW to store (never sold here, SKU sells elsewhere)':meta.is_new.values}
        for k,nm in [(0,'new stores (<=3 mo)'),(1,'growing stores (4-9 mo)'),(2,'established stores (10+ mo)')]: seg['cohort: '+nm]=(meta.cohort==k).values
        for c in topcats: seg['category: '+d['cat_names'][c]]=(meta.cat_id==c).values
        for name,col in M.items():
            p=meta[col].fillna(0).values; shelf=L.allocate(p,store,budget); cov=np.minimum(y,shelf)
            for sg,mk in seg.items():
                r=L.metrics(y[mk],p[mk]); r['coverage']=cov[mk].sum()/max(y[mk].sum(),1e-9); rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method=name,level='item (store x SKU)',segment=sg,**r))
            for lv,keys in [('store x category',['store','cat_id']),('store',['store']),('network',[])]:
                gg=meta.assign(p=p).groupby(keys).agg(y=('y','sum'),p=('p','sum')) if keys else pd.DataFrame({'y':[y.sum()],'p':[p.sum()]})
                r=L.metrics(gg.y,gg.p); rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method=name,level=lv,segment='all',coverage=np.nan,**r))
        rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method='(info) share of all first-3-week units inside the forecast set',level='network',segment='all',n=len(meta),actual=y.sum(),
                         pred=np.nan,MAE=np.nan,RMSE=np.nan,WAPE=np.nan,bias=np.nan,coverage=y.sum()/allact))
        P[(h,t)]=meta
R=pd.DataFrame(rows); R.to_csv(O+'backtest_metrics_extended.csv',index=False); log('metrics saved',len(R))
# ---------- final model: origin Oct 2026, h=2 -> first 3 weeks of Dec 2026 ----------
h=2;t=20;o=18; df,meta=FULL[o]
Xs=[];ys=[];ws=[]
for tt in range(6,19):
    oo=tt-h; dfx,yy,p,u=TR[oo]; y=yy['y2'].fillna(0).values; k=(y>0)|(u<p); Xs.append(dfx[k]); ys.append(y[k]); ws.append(np.where(y[k]>0,1.0,1.0/p[k]))
X=L.fix_cats(pd.concat(Xs,ignore_index=True)); y=np.concatenate(ys); w=np.concatenate(ws); log('final train rows',len(X))
m=L.fit_xgb(X,y,w); m.save_model('models/xgb_tweedie_extended_h2_origin_oct2026.json'); meta=meta.copy(); meta['pred_raw']=L.pred_xgb(m,L.fix_cats(df))
A=pd.concat([SC[tt-2] for tt in range(6,19)],ignore_index=True); msc=L.fit_xgb(sc_xy(A),A.y2.values,np.ones(len(A)),rounds=250)
a=agg_sc(df,meta); a['sc_pred']=L.pred_xgb(msc,sc_xy(a)); meta=meta.merge(a[['store','cat_id','sc_pred']],on=['store','cat_id'],how='left')
gs=meta.groupby(['store','cat_id']).pred_raw.transform('sum'); meta['pred_recon']=np.where(gs>0,meta.pred_raw*meta.sc_pred/gs.replace(0,np.nan),0.0)
fs,gf=bc_factors(P[(2,18)]); meta['pred_bc']=meta.pred_raw*meta.store.map(fs).fillna(gf).values
meta['Store']=d['store_names'][meta.store.values]; meta['SKU']=d['sku_names'][meta.sku.values]; meta['Category']=d['cat_names'][meta.cat_id.values]
out=meta[['Store','SKU','Category','is_new','pred_raw','pred_bc','pred_recon','b_rule','prev3_units','cohort']].copy()
for c in ['pred_raw','pred_bc','pred_recon','b_rule','prev3_units']: out[c]=out[c].astype('float32')
out.to_parquet(O+'forecast_dec2026_first3weeks_extended.parquet'); fs.rename('factor').to_csv(O+'bias_factors_h2_oct_extended.csv')
json.dump(dict(features=list(X.columns),global_bias_factor_h2=float(gf),train_rows=int(len(X)),candidate_window_months=L2.CAND_WINDOW,
  note='history pairs + never-sold-here pairs whose SKU sold in the network in the last 3 months; zeros sampled 35% (history) / 12% (new) and re-weighted'),open(O+'model_card_extended.json','w'),indent=1)
log('FINAL DONE', 'raw',out.pred_raw.sum(),'bc',out.pred_bc.sum(),'recon',out.pred_recon.sum(),'new-pair share of raw',out[out.is_new].pred_raw.sum()/out.pred_raw.sum())
