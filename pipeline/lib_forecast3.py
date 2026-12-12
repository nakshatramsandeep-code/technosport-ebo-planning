"""Phase 9 library: FULL-MONTH ML forecast. Same leak-free design as lib_forecast2 (features use months <= origin o only), but
 - the target is the units sold in the WHOLE target month (t = o + h), not the first 3 weeks;
 - extra features on the size curve of the style-colour in the store (size share) and on the style-colour in the store;
 - a second hierarchy level (store x style-colour) next to store x category;
 - a category-level approximation of the 'formula' method (3-month rate x last year's seasonal ratio) as a fair baseline."""
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2, xgboost as xgb
NM=L.NM
def dim(t): return float((pd.Timestamp('2025-04-01')+pd.DateOffset(months=int(t))).days_in_month)
EXTRA=['sku_share_sc3','sku_share_sc6','sc_store_6m','sc_store_lag2','store_cat_3m','sku_share_net3']

def origin_frame_fm(d,o):
    df,meta=L2.origin_frame(d,o); idx=meta.pair.values; M=d['M']
    st_all,sc_all=d['store'],d['sc']; ns=len(d['store_names']); nsc=d['nsc']; nc=len(d['cat_names'])
    M3=np.nansum(M[:,max(o-2,0):o+1],1); M6=np.nansum(M[:,max(o-5,0):o+1],1)
    M2=np.nan_to_num(M[:,o-1]) if o>=1 else np.zeros(len(M),np.float32)
    key=st_all*nsc+sc_all
    sc3=np.bincount(key,M3,ns*nsc); sc6=np.bincount(key,M6,ns*nsc); scl2=np.bincount(key,M2,ns*nsc); cat3=np.bincount(st_all*nc+d['cat'],M3,ns*nc)
    k=key[idx]; st=st_all[idx]; cat=d['cat'][idx]
    df['sku_share_sc3']=(M3[idx]/(sc3[k]+0.5)).astype(np.float32); df['sku_share_sc6']=(M6[idx]/(sc6[k]+0.5)).astype(np.float32)
    df['sc_store_6m']=sc6[k].astype(np.float32); df['sc_store_lag2']=scl2[k].astype(np.float32); df['store_cat_3m']=cat3[st*nc+cat].astype(np.float32)
    df['sku_share_net3']=(df.sku_total_3m/(df.sc_net_3m+0.5)).astype(np.float32)
    # targets: whole-month units (NaN-free: a store open at o is open at t)
    for h in (1,2):
        meta['y%d'%h]=np.nan_to_num(M[idx,o+h]) if o+h<NM else np.nan
    for c in ('b_last','b_avg3','b_avg6'): meta['r'+c[1:]]=meta[c]/21.0      # per-day rates (the old b_* columns were x21)
    meta['sc']=d['sc'][idx]; return df,meta

def fit(X,y,w,rounds=350,eta=0.06,depth=6,mcw=5,col=0.8,tp=1.3,seed=0):
    p=dict(objective='reg:tweedie',tweedie_variance_power=tp,eta=eta,max_depth=depth,min_child_weight=mcw,subsample=0.8,colsample_bytree=col,tree_method='hist',
           enable_categorical=True,max_cat_to_onehot=1,nthread=12,seed=seed,eval_metric='rmse')
    return xgb.train(p,xgb.DMatrix(X,y,weight=w,enable_categorical=True),rounds)
def pred(m,X): return m.predict(xgb.DMatrix(X,enable_categorical=True))
V0_PARAMS=dict(rounds=350,eta=0.06,depth=6,mcw=5,col=0.8,tp=1.3)
V2_PARAMS=dict(rounds=500,eta=0.05,depth=8,mcw=10,col=0.7,tp=1.2)

SUMC=['lag1','lag2','lag3','sum_m4_6','roll3','roll6']
FIRSTC=['store_age','store_total_o','cohort','active_stores','cat_total_o','cat_growth','store_cat_o']
def agg_level(df,meta,keys,extra_first=()):
    g=pd.DataFrame({k:meta[k].values for k in keys}); 
    for c in SUMC: g[c]=df[c].astype(float).fillna(0).values
    g['n_items']=1; g['n_new']=meta.is_new.astype(int).values; g['n_sold3']=meta.sold_prev3.astype(int).values; g['y1']=meta.y1.values; g['y2']=meta.y2.values
    g['cat']=meta.cat_id.values
    for c in FIRSTC+list(extra_first): g[c]=df[c].astype(float).values
    ag={**{c:'sum' for c in SUMC+['n_items','n_new','n_sold3','y1','y2']},**{c:'first' for c in FIRSTC+list(extra_first)+['cat']}}
    a=g.groupby(keys).agg(ag).reset_index(); a['cat']=a['cat'].astype(int); a['cohort']=a['cohort'].astype(int); return a
def level_xy(a,days_t,extra_first=()):
    cols=SUMC+['n_items','n_new','n_sold3']+FIRSTC+list(extra_first)+['cat']; X=a[cols].copy(); X['days_t']=days_t
    for c in ('cat','cohort'): X[c]=pd.Categorical(X[c].astype(int),categories=range(60 if c=='cat' else 12))
    return X
def recon(p,meta,keys,level_pred):
    """Scale item forecasts inside each group so they add up to the group forecast from the level model."""
    g=meta[keys].copy(); g['p']=p; s=g.groupby(keys).p.transform('sum').values
    m=meta[keys].merge(level_pred,on=keys,how='left'); lp=m['lp'].values
    return np.where(s>0,p*np.nan_to_num(lp)/np.where(s>0,s,1),0.0)

def poisson_floor(lam):
    """WAPE you would still get if you knew the true mean of every item and demand were Poisson (a lower bound on item-level error)."""
    from scipy.special import gammaln
    lam=np.clip(np.asarray(lam,float),1e-9,None); k=np.floor(lam)
    ead=2*np.exp((k+1)*np.log(lam)-lam-gammaln(k+1))       # E|Y-lam| for Poisson(lam)
    return ead.sum()/lam.sum()
