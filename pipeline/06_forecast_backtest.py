"""Phase 3 runner: rolling-origin backtest (test months Aug, Sep, Oct 2026; Jul 2026 only feeds the bias correction),
horizon h=1 (spec) and h=2 (deployable: stock date 27 Nov, window = first 3 weeks of Dec).
Models: XGBoost tweedie (main), XGBoost poisson, LightGBM tweedie. Baselines: last month, 3m avg, 6m avg, current rule."""
import sys,time,pickle,os,json; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_forecast as L
O='outputs/phase3/'; T0=time.time()
def log(*a): print(f'[{time.time()-T0:5.0f}s]',*a,flush=True)
d=L.load(); log('loaded')
ncat=len(d['cat_names'])
# ---- season numbers (category, Dec/Jan vs average Aug-Oct 2025) on stores open for the whole period (first sale <= Aug 2025) ----
Mfull=np.nan_to_num(d['M']); stores_full=d['sfirst']<=4
cm=np.zeros((ncat,L.NM)); sel=stores_full[d['store']]; np.add.at(cm,d['cat'][sel],Mfull[sel])
base=cm[:,4:7].mean(1)
sn=pd.DataFrame({'Category':d['cat_names'],'avg_Aug_Oct_2025':base.round(0),'Dec_2025':cm[:,8].round(0),'Jan_2026':cm[:,9].round(0)})
sn['season_Dec']=(sn.Dec_2025/sn.avg_Aug_Oct_2025).round(2); sn['season_Jan']=(sn.Jan_2026/sn.avg_Aug_Oct_2025).round(2)
sn['stores_used']=int(stores_full.sum()); sn.sort_values('avg_Aug_Oct_2025',ascending=False).to_csv(O+'season_numbers.csv',index=False)
# season feature for ablation only: same calendar month one year earlier / avg Aug-Oct 2025 on stores open since Apr 2025
s0=d['sfirst']==0; cm0=np.zeros((ncat,L.NM)); sel0=s0[d['store']]; np.add.at(cm0,d['cat'][sel0],Mfull[sel0])
b0=np.maximum(cm0[:,4:7].mean(1),1); SEAS=np.full((ncat,L.NM),np.nan)
for t in range(12,L.NM): SEAS[:,t]=cm0[:,t-12]/b0
# ---- helpers ----
def agg_sc(df,meta):
    g=pd.DataFrame({'store':meta.store.values,'cat_id':meta.cat_id.values})
    for c in ['lag1','lag2','lag3','sum_m4_6','roll3','roll6','first3w_latest']: g[c]=df[c].astype(float).fillna(0).values
    g['n_items']=1; g['n_sold3']=meta.sold_prev3.astype(int).values; g['y']=meta.y.values
    for c in ['store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o']: g[c]=df[c].astype(float).values
    a=g.groupby(['store','cat_id']).agg({**{c:'sum' for c in ['lag1','lag2','lag3','sum_m4_6','roll3','roll6','first3w_latest','n_items','n_sold3','y']},
        **{c:'first' for c in ['store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o']}}).reset_index()
    a['cat']=a.cat_id.astype(int); a['cohort']=a.cohort.astype(int); return a
SC_FEATS=['lag1','lag2','lag3','sum_m4_6','roll3','roll6','first3w_latest','n_items','n_sold3','store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o','cat']
def sc_xy(a):
    X=a[SC_FEATS].copy()
    for c in ('cat','cohort'): X[c]=pd.Categorical(X[c].astype(int),categories=range(60 if c=='cat' else 12))
    return X
def run_sc(d,t_list,h,test_df,test_meta):
    A=[]
    for tt in t_list:
        df,meta=L.features(d,tt-h,h); A.append(agg_sc(df,meta))
    A=pd.concat(A,ignore_index=True); m=L.fit_xgb(sc_xy(A),A.y.values,np.ones(len(A)),rounds=250)
    a=agg_sc(test_df,test_meta); a['sc_pred']=L.pred_xgb(m,sc_xy(a)); return a[['store','cat_id','sc_pred','y']]
def seg_masks(meta,topcats):
    s={'all':np.ones(len(meta),bool)}
    for k,nm in [(0,'new stores (<=3 mo)'),(1,'growing stores (4-9 mo)'),(2,'established stores (10+ mo)')]: s['cohort: '+nm]=(meta.cohort==k).values
    p=meta.prev3_units.values; s['volume: none in prev 3 months']=p==0; s['volume: low (1-5 units prev 3 mo)']=(p>=1)&(p<=5); s['volume: high (6+ units prev 3 mo)']=p>=6
    s['sold in previous 3 months']=meta.sold_prev3.values; s['not sold in previous 3 months (older history)']=~meta.sold_prev3.values
    for c in topcats: s['category: '+d['cat_names'][c]]=(meta.cat_id==c).values
    return s
# ---- backtest ----
preds={}; rows=[]; fi=None
CK=O+'preds_cache.pkl'
if os.path.exists(CK): preds=pickle.load(open(CK,'rb')); log('cache loaded',list(preds))
for h in (1,2):
    for t in (15,16,17,18):
        if (h,t) in preds: continue
        o=t-h; tl=list(range(6,t-h+1))
        te,meta=L.features(d,o,h); X,y,w=L.train_frame(d,tl,h)
        te=L.fix_cats(te); log(f'h={h} test={L.MONTHS[t]:%b%y} train rows {len(X)} test rows {len(te)}')
        m=L.fit_xgb(X,y,w); meta['p_xgb']=L.pred_xgb(m,te)
        if h==1 and t>=16:
            meta['p_pois']=L.pred_xgb(L.fit_xgb(X,y,w,'count:poisson'),te)
            meta['p_lgb']=L.fit_lgb(X,y,w).predict(te)
        sc=run_sc(d,tl,h,te,meta.assign()) if False else None
        # store x category top-down model
        dfm,_=L.features(d,o,h); scp=run_sc(d,tl,h,dfm,meta)
        meta=meta.merge(scp[['store','cat_id','sc_pred']],on=['store','cat_id'],how='left')
        gs=meta.groupby(['store','cat_id']).p_xgb.transform('sum')
        meta['p_recon']=np.where(gs>0,meta.p_xgb*meta.sc_pred/gs.replace(0,np.nan),0.0)
        preds[(h,t)]=meta; pickle.dump(preds,open(CK,'wb')); log('done',h,t)
# bias correction factors from previous test month (same h): store factor with global fallback, clipped
def bc_factors(prev):
    g=prev.y.sum()/prev.p_xgb.sum(); s=prev.groupby('store').agg(A=('y','sum'),P=('p_xgb','sum'))
    f=np.where(s.P>=20,(s.A/s.P.replace(0,np.nan)).clip(0.5,2.0),g); return pd.Series(f,index=s.index),g
for h in (1,2):
    for t in (16,17,18):
        meta=preds[(h,t)]; fs,g=bc_factors(preds[(h,t-1)]); meta['p_xgb_bc']=meta.p_xgb*meta.store.map(fs).fillna(g).values; meta.attrs['bc_global']=g
        preds[(h,t)]=meta
topcats=list(pd.Series(Mfull.sum(1)).groupby(d['cat']).sum().sort_values(ascending=False).index[:6])
METHODS={'rule (current: 3m avg rate x 3 wk, rounded up)':'b_rule','last month':'b_last','3-month average':'b_avg3','6-month average':'b_avg6',
         'XGBoost tweedie':'p_xgb','XGBoost tweedie + bias correction':'p_xgb_bc','XGBoost top-down (store x category reconciled)':'p_recon','XGBoost poisson':'p_pois','LightGBM tweedie':'p_lgb'}
for (h,t),meta in sorted(preds.items()):
    if t<16: continue
    meta=meta.copy(); meta['b_avg6']=meta.b_avg6.fillna(meta.b_avg3)
    budget=meta.groupby('store').b_rule.sum().to_dict(); store=meta.store.values; y=meta.y.values
    segs=seg_masks(meta,topcats); tot_act=y.sum()
    allact=d['F3'][:,t].sum()
    for name,col in METHODS.items():
        if col not in meta: continue
        p=meta[col].fillna(0).values; shelf=L.allocate(p if col!='b_rule' else meta.b_rule.values,store,budget); cov=np.minimum(y,shelf)
        for sg,mk in segs.items():
            r=L.metrics(y[mk],p[mk]); r['coverage']=cov[mk].sum()/max(y[mk].sum(),1e-9); rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method=name,level='item (store x SKU)',segment=sg,**r))
        # higher levels (eligible items only, so every method is scored on the same demand)
        for lv,keys in [('store x category',['store','cat_id']),('store',['store']),('network',[])]:
            g=meta.assign(p=p).groupby(keys).agg(y=('y','sum'),p=('p','sum')) if keys else pd.DataFrame({'y':[y.sum()],'p':[p.sum()]})
            r=L.metrics(g.y,g.p); rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method=name,level=lv,segment='all',coverage=np.nan,**r))
    rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method='(info) units outside the forecast set',level='network',segment='all',n=len(d['S'])-len(meta),
                     actual=allact-tot_act,pred=np.nan,MAE=np.nan,RMSE=np.nan,WAPE=np.nan,bias=np.nan,coverage=(allact-tot_act)/allact))
R=pd.DataFrame(rows); R.to_csv(O+'backtest_metrics.csv',index=False); log('metrics saved',len(R))
# ---- ablation: does a season feature help? (Oct test, h=1, training Apr-Sep 2026 targets only; season exists from Apr 2026) ----
try:
    t=18;h=1;o=t-h; tl=list(range(12,t-h+1)); res={}
    for lab,sea in (('without season',None),('with season ratio (prior-year same month / Aug-Oct 2025)',SEAS)):
        te,meta=L.features(d,o,h,sea); X,y,w=L.train_frame(d,tl,h,sea); te=L.fix_cats(te); m=L.fit_xgb(X,y,w)
        res[lab]=L.metrics(meta.y,L.pred_xgb(m,te))
    pd.DataFrame(res).T.to_csv(O+'ablation_season_feature.csv'); log('ablation done',res)
except Exception as e: log('ablation failed',e)
# ---- final deployable model: origin Oct 2026, horizon 2 -> first 3 weeks of Dec 2026 ----
h=2;o=18;tl=list(range(6,o+1)); te,meta=L.features(d,o,h); X,y,w=L.train_frame(d,tl,h); te=L.fix_cats(te)
m=L.fit_xgb(X,y,w); m.save_model('models/xgb_tweedie_h2_origin_oct2026.json'); meta['pred_raw']=L.pred_xgb(m,te)
dfm,_=L.features(d,o,h); scp=run_sc(d,tl,h,dfm,meta.assign(y=0.0)) ; meta=meta.merge(scp[['store','cat_id','sc_pred']],on=['store','cat_id'],how='left')
gs=meta.groupby(['store','cat_id']).pred_raw.transform('sum'); meta['pred_recon']=np.where(gs>0,meta.pred_raw*meta.sc_pred/gs.replace(0,np.nan),0.0)
fs,g=bc_factors(preds[(2,18)]); meta['pred_bc']=meta.pred_raw*meta.store.map(fs).fillna(g).values
meta['Store']=d['store_names'][meta.store.values]; meta['SKU']=d['sku_names'][meta.sku.values]; meta['Category']=d['cat_names'][meta.cat_id.values]
meta.drop(columns=['y']).to_parquet(O+'forecast_dec2026_first3weeks.parquet'); fs.rename('factor').to_csv(O+'bias_factors_h2_oct.csv')
imp=pd.Series(m.get_score(importance_type='gain')).sort_values(ascending=False); imp.rename('gain').to_csv(O+'feature_importance.csv')
json.dump(dict(features=list(X.columns),global_bias_factor_h2=float(g),train_rows=int(len(X)),params='xgboost reg:tweedie power1.3 eta.06 depth6 350 rounds; zeros sampled 35% and re-weighted'),open(O+'model_card.json','w'),indent=1)
log('FINAL DONE')
