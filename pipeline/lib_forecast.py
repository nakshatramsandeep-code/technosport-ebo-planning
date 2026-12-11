"""Phase 3 library: matrices, leak-free features, baselines, training and scoring helpers.
Month index: 0 = Apr 2025 ... 18 = Oct 2026.  Origin o = last month of data used.  Target t = o + h = units in days 1-21 of month t.
Every feature for origin o uses data of months <= o only."""
import re, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
P='data_clean/parquet/'
MONTHS=pd.date_range('2025-04-01','2026-10-01',freq='MS'); NM=len(MONTHS)
DAYS=np.array([m.days_in_month for m in MONTHS],dtype=float)
COHORT_NEW,COHORT_GROW=3,9      # approved: new <=3 months, growing 4-9, established 10+

def load():
    M0=pd.read_parquet(P+'EBO_SKU_x_Store_x_Month_Sold_and_Never_Sold_Master_data___SKU_x_Store_x_Month.parquet')
    S=M0[M0.Status=='Sold'].reset_index(drop=True)
    mc=[c for c in S.columns if re.fullmatch(r'[A-Z][a-z]{2} 20\d\d',c)]
    M=S[mc].to_numpy(dtype=np.float32)
    dk=pd.read_parquet('data_clean/dim_sku.parquet').set_index('SKU')
    S=S[['Store','SKU']].join(dk[['Category','Style','Colour','Size']],on='SKU')
    S['Category']=S.Category.fillna('UNKNOWN')
    store_codes,store_names=pd.factorize(S.Store); sku_codes,sku_names=pd.factorize(S.SKU)
    style_codes,_=pd.factorize(S.Style.fillna('UNK')); cat_codes,cat_names=pd.factorize(S.Category)
    # store first sale month (proxy for opening)
    ns=len(store_names); st_tot=np.zeros((ns,NM)); np.add.at(st_tot,store_codes,M)
    sfirst=np.array([next((m for m in range(NM) if st_tot[s,m]>0),99) for s in range(ns)])
    pos=M>0; pfirst=np.where(pos.any(1),pos.argmax(1),99)
    M=M.copy(); M[np.arange(NM)[None,:]<sfirst[store_codes][:,None]]=np.nan   # store not open -> unknown
    # first-3-weeks matrix from bill lines
    B=pd.read_parquet('data_clean/bill_lines.parquet',columns=['Store','SKU','Bill Date','Units'])
    B=B[B['Bill Date'].dt.day<=21]
    key=pd.MultiIndex.from_arrays([S.Store,S.SKU]); ix=key.get_indexer(pd.MultiIndex.from_arrays([B.Store,B.SKU]))
    ok=ix>=0; mi=((B['Bill Date'].dt.year-2025)*12+B['Bill Date'].dt.month-4).to_numpy()
    F3=np.zeros((len(S),NM),dtype=np.float32); np.add.at(F3,(ix[ok],mi[ok]),B.Units.to_numpy(dtype=np.float32)[ok])
    # size / colour groups
    SZ={'XSM':0,'SML':1,'MED':2,'LAR':3,'XLR':4,'2XL':5,'3XL':6,'4XL':7,'5XL':8,'FSE':3}
    def sz(x):
        if not isinstance(x,str): return np.nan,0
        if x in SZ: return SZ[x],0
        m=re.fullmatch(r'(\d+)Y',x)
        if m: return int(m.group(1))/2,1
        try: return float(x)/4,2
        except: return np.nan,0
    z=S.Size.map(sz); S['size_ord']=[a for a,b in z]; S['size_type']=[b for a,b in z]
    K=pd.read_parquet(P+'EBO_Stock_report_27_11_2026__EBO_Stock.parquet').dropna(subset=['CCODE','COLOR'])
    cname=K.groupby('CCODE').COLOR.agg(lambda s:s.value_counts().index[0])
    G=[('black',['BLACK','CARBON','EBONY','DARK']),('white',['WHITE','OAT','CREAM','MOON']),('grey',['GREY','GRAY','ASH','STONE','SILVER','TARMAC','HEATHER']),
       ('blue',['NAVY','BLUE','DENIM','INDIGO','COBALT','AZURE','TEAL','AQUA','SKY','OCEAN']),('red',['RED','MAROON','MARSALA','BERRY','CORAL','WINE']),
       ('pink_purple',['PINK','ROSE','PEACH','LILAC','PURPLE','FIG','GRAPE','MAUVE']),('green',['GREEN','OLIVE','KHAKI','MINT','LIME','MYRTLE','JADE']),
       ('warm',['YELLOW','MANGO','PUMPKIN','ORANGE','MUSTARD','RUST','BROWN','CHOCOLATE','COFFEE','TERRACOTTA','SAND'])]
    def cg(code):
        n=str(cname.get(code,'')).upper(); best=('other',999)
        for g,kw in G:
            for k in kw:
                p=n.find(k)
                if p>=0 and p<best[1]: best=(g,p)
        return best[0]
    S['colour_group']=S.Colour.map(cg)
    cgc,cgn=pd.factorize(S.colour_group)
    d=dict(S=S,sku_names=sku_names,M=M,F3=F3,store=store_codes,store_names=store_names,sku=sku_codes,style=style_codes,cat=cat_codes,cat_names=cat_names,
           sfirst=sfirst,pfirst=pfirst,cgc=cgc,cgn=cgn,size_ord=S.size_ord.to_numpy(dtype=np.float32),size_type=S.size_type.to_numpy())
    return d

def _w(a,lo,hi):                     # columns lo..hi inclusive, clipped at 0
    return a[:,max(lo,0):hi+1]
def features(d,o,h,season=None):
    """Leak-free feature frame for origin month o. Target (if known) = first-3-weeks units of month o+h."""
    M,F3=d['M'],d['F3']; t=o+h
    el=(d['sfirst'][d['store']]<=o)&(d['pfirst']<=o); idx=np.where(el)[0]; n=len(idx)
    X=M[idx,:o+1]; st=d['store'][idx]; sku=d['sku'][idx]; cat=d['cat'][idx]; sty=d['style'][idx]
    nanc=lambda k: X[:,o-k] if o-k>=0 else np.full(n,np.nan,dtype=np.float32)
    l1,l2,l3,l4=nanc(0),nanc(1),nanc(2),nanc(3)
    w3=_w(X,o-2,o); w6=_w(X,o-5,o)
    with np.errstate(all='ignore'):
        s46=np.where(np.isnan(_w(X,o-5,o-3)).all(1),np.nan,np.nansum(_w(X,o-5,o-3),1)) if o>=3 else np.full(n,np.nan)
        r3=np.nanmean(w3,1); r6=np.nanmean(w6,1); sd6=np.nanstd(w6,1)
        sum3=np.nansum(w3,1)
        nobs6=(~np.isnan(w6)).sum(1); ms6=(w6>0).sum(1)
        pos=(X>0); ms_all=pos.sum(1); nobs_all=(~np.isnan(X)).sum(1)
        last=pos[:,::-1].argmax(1)
        f=dict(
         lag1=l1,lag2=l2,lag3=l3,sum_m4_6=s46,roll3=r3,roll6=r6,first3w_latest=F3[idx,o],
         growth1=(l1-l2)/(np.nan_to_num(l2)+1),growth3=(sum3-np.nan_to_num(s46))/(np.nan_to_num(s46)+1),
         velocity=l1/(np.nanmean(np.stack([l2,l3,l4]),0)+0.5),
         std6=sd6,cv6=sd6/(r6+0.1),months_sold6=ms6,zero_ratio6=1-ms6/np.maximum(nobs6,1),
         months_since_last=last,adi=nobs_all/np.maximum(ms_all,1),months_sold_all=ms_all,pair_age=o-d['pfirst'][idx])
    # store / network aggregates, built from the full matrix at month o (all pairs, no future)
    mo=np.nan_to_num(M[:,o]); mo1=np.nan_to_num(M[:,o-1]) if o>=1 else np.zeros_like(mo)
    ns=len(d['store_names']); nc=len(d['cat_names']); nsk=d['sku'].max()+1; nst=d['style'].max()+1
    st_tot=np.bincount(d['store'],mo,ns); sc_tot=np.bincount(d['store']*nc+d['cat'],mo,ns*nc)
    cat_tot=np.bincount(d['cat'],mo,nc); cat_tot1=np.bincount(d['cat'],mo1,nc)
    sku_n=np.bincount(d['sku'],(mo>0).astype(float),nsk); sku_tot=np.bincount(d['sku'],mo,nsk)
    sty_tot=np.bincount(d['style'],mo,nst); ss_tot=np.bincount(d['store']*nst+d['style'],mo,ns*nst)
    sage=o-d['sfirst']+1                                  # months observed (first sale month = 1)
    f.update(store_age=sage[st].astype(float),store_total_o=st_tot[st],store_cat_o=sc_tot[st*nc+cat],
             cohort=np.where(sage[st]<=COHORT_NEW,0,np.where(sage[st]<=COHORT_GROW,1,2)),
             active_stores=np.full(n,(st_tot>0).sum()),new_stores_added=np.full(n,(d['sfirst']==o).sum()),
             sku_nstores=sku_n[sku],sku_total_o=sku_tot[sku],cat_total_o=cat_tot[cat],cat_growth=(cat_tot[cat]+1)/(cat_tot1[cat]+1),
             style_total_o=sty_tot[sty],style_store_o=ss_tot[st*nst+sty],
             cat=cat,colour_group=d['cgc'][idx],size_ord=d['size_ord'][idx],size_type=d['size_type'][idx])
    if season is not None: f['season']=season[cat,t] if t<season.shape[1] else np.nan
    df=pd.DataFrame({k:np.asarray(v,dtype=np.float32) if k not in('cat','colour_group','cohort') else np.asarray(v,dtype=np.int16) for k,v in f.items()})
    for c in ('cat','colour_group','cohort'): df[c]=df[c].astype('category')
    # baselines (daily rate x 21 days, so a 3-week window is comparable) and sales in previous 3 months
    rate=X/DAYS[:o+1]
    with np.errstate(all='ignore'):
        meta=pd.DataFrame(dict(pair=idx,store=st,sku=sku,cat_id=cat,
          b_last=rate[:,o]*21,b_avg3=np.nanmean(_w(rate,o-2,o),1)*21,b_avg6=np.nanmean(_w(rate,o-5,o),1)*21,
          prev3_units=np.nan_to_num(sum3),sold_prev3=np.nan_to_num(sum3)>0))
    meta['b_rule']=np.ceil(meta.b_avg3.fillna(0)-1e-9).where(meta.prev3_units>0,0)       # current rule: weekly rate x 3 weeks, rounded up (season 1.0)
    meta['y']=F3[idx,t] if t<NM else np.nan
    meta['cohort']=df.cohort.astype(int).to_numpy()
    return df,meta

def train_frame(d,t_list,h,season=None,zero_keep=0.35,seed=0):
    rng=np.random.default_rng(seed); Xs=[];ys=[];ws=[]
    for tt in t_list:
        df,meta=features(d,tt-h,h,season); y=meta.y.to_numpy()
        keep=(y>0)|(rng.random(len(y))<zero_keep); w=np.where(y>0,1.0,1.0/zero_keep)
        Xs.append(df[keep]); ys.append(y[keep]); ws.append(w[keep])
    X=pd.concat(Xs,ignore_index=True)
    for c in ('cat','colour_group','cohort'): X[c]=pd.Categorical(X[c].astype(int),categories=range(60 if c=='cat' else 12))
    return X,np.concatenate(ys),np.concatenate(ws)
def fix_cats(X):
    X=X.copy()
    for c in ('cat','colour_group','cohort'): X[c]=pd.Categorical(X[c].astype(int),categories=range(60 if c=='cat' else 12))
    return X

import xgboost as xgb, lightgbm as lgb
def fit_xgb(X,y,w,obj='reg:tweedie',rounds=350,seed=0):
    p=dict(objective=obj,eta=0.06,max_depth=6,min_child_weight=5,subsample=0.8,colsample_bytree=0.8,tree_method='hist',
           enable_categorical=True,max_cat_to_onehot=1,nthread=12,seed=seed,eval_metric='rmse')
    if obj=='reg:tweedie': p['tweedie_variance_power']=1.3
    return xgb.train(p,xgb.DMatrix(X,y,weight=w,enable_categorical=True),rounds)
def pred_xgb(m,X): return m.predict(xgb.DMatrix(X,enable_categorical=True))
def fit_lgb(X,y,w,rounds=350,seed=0):
    p=dict(objective='tweedie',tweedie_variance_power=1.3,learning_rate=0.06,num_leaves=63,min_data_in_leaf=20,feature_fraction=0.8,bagging_fraction=0.8,bagging_freq=1,
           num_threads=12,seed=seed,verbose=-1)
    return lgb.train(p,lgb.Dataset(X,y,weight=w,categorical_feature=['cat','colour_group','cohort']),rounds)

# ---------- scoring ----------
def metrics(y,p):
    y=np.asarray(y,float);p=np.asarray(p,float); a=y.sum()
    return dict(n=len(y),actual=a,pred=p.sum(),MAE=np.abs(y-p).mean(),RMSE=np.sqrt(((y-p)**2).mean()),WAPE=np.abs(y-p).sum()/a if a>0 else np.nan,bias=(p.sum()-a)/a if a>0 else np.nan)
def allocate(scores,store,budget):
    """Split each store's shelf budget (pieces) over its items in proportion to scores (largest-remainder rounding)."""
    out=np.zeros(len(scores)); order=np.argsort(store,kind='stable'); s=store[order]; sc=np.asarray(scores,float)[order]
    cuts=np.flatnonzero(np.diff(s))+1; starts=np.r_[0,cuts]; ends=np.r_[cuts,len(s)]
    res=np.zeros(len(s))
    for a,b in zip(starts,ends):
        B=budget.get(s[a],0); v=np.clip(sc[a:b],0,None); tot=v.sum()
        if B<=0 or tot<=0: continue
        x=v*B/tot; fl=np.floor(x); rem=int(round(B-fl.sum()))
        if rem>0:
            top=np.argpartition(-(x-fl),min(rem,len(x))-1)[:rem]; fl[top]+=1
        res[a:b]=fl
    out[order]=res; return out
