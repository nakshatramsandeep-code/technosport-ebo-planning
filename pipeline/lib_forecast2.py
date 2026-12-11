"""Phase 3b: extended forecast set. Adds store x SKU pairs the store has NEVER sold, when the SKU sold somewhere in the network in the
last 3 months (candidate window). Uses a full store x SKU grid (88 stores x 18,828 sold SKUs). Same leak-free rule: features use months <= origin."""
import numpy as np, pandas as pd, lib_forecast as L
NM=L.NM; DAYS=L.DAYS
CAND_WINDOW=3

def make_grid(d):
    ns=len(d['store_names']); nsk=int(d['sku'].max())+1; G=ns*nsk
    S=d['S']; g=d['store']*nsk+d['sku']
    M=np.zeros((G,NM),np.float32); F3=np.zeros((G,NM),np.float32); M[g]=d['M']; F3[g]=d['F3']
    store=np.repeat(np.arange(ns),nsk).astype(np.int32); sku=np.tile(np.arange(nsk),ns).astype(np.int32)
    M[np.arange(NM)[None,:]<d['sfirst'][store][:,None]]=np.nan
    first=pd.Series(np.arange(len(S))).groupby(d['sku']).first().reindex(range(nsk)).to_numpy()   # one row per SKU for attributes
    sc_codes,_=pd.factorize(pd.Series(list(zip(S.Style.fillna('UNK'),S.Colour.fillna('UNK')))))
    pos=np.nan_to_num(M)>0; pfirst=np.where(pos.any(1),pos.argmax(1),99)
    skumon=np.zeros((nsk,NM)); np.add.at(skumon,sku,np.nan_to_num(M))
    scmon_ids=sc_codes[first]; nsc=int(sc_codes.max())+1
    return dict(M=M,F3=F3,store=store,sku=sku,sfirst=d['sfirst'],pfirst=pfirst,store_names=d['store_names'],sku_names=d['sku_names'],cat_names=d['cat_names'],
                cat=d['cat'][first][sku],style=d['style'][first][sku],cgc=d['cgc'][first][sku],size_ord=d['size_ord'][first][sku],size_type=d['size_type'][first][sku],
                sc=scmon_ids[sku],nsc=nsc,skumon=skumon,nsk=nsk)

def origin_frame(d,o):
    """All candidate rows at origin o with features, baselines and the targets for h=1 (y1) and h=2 (y2)."""
    M,F3=d['M'],d['F3']
    sfirst=d['sfirst']; st_all=d['store']; sku_all=d['sku']; nsk=d['nsk']; ns=len(d['store_names']); nc=len(d['cat_names']); nsc=d['nsc']
    recent=d['skumon'][:,max(o-CAND_WINDOW+1,0):o+1].sum(1)>0
    el=(sfirst[st_all]<=o)&((d['pfirst']<=o)|recent[sku_all]); idx=np.where(el)[0]; n=len(idx)
    X=M[idx,:o+1]; st=st_all[idx]; sku=sku_all[idx]; cat=d['cat'][idx]; sty=d['style'][idx]; sc=d['sc'][idx]
    new=d['pfirst'][idx]>o
    nanc=lambda k: X[:,o-k] if o-k>=0 else np.full(n,np.nan,dtype=np.float32)
    l1,l2,l3,l4=nanc(0),nanc(1),nanc(2),nanc(3)
    w3=L._w(X,o-2,o); w6=L._w(X,o-5,o)
    with np.errstate(all='ignore'):
        s46=np.where(np.isnan(L._w(X,o-5,o-3)).all(1),np.nan,np.nansum(L._w(X,o-5,o-3),1)) if o>=3 else np.full(n,np.nan)
        r3=np.nanmean(w3,1); r6=np.nanmean(w6,1); sd6=np.nanstd(w6,1); sum3=np.nansum(w3,1)
        nobs6=(~np.isnan(w6)).sum(1); ms6=(w6>0).sum(1); pos=(X>0); ms_all=pos.sum(1); nobs_all=(~np.isnan(X)).sum(1); last=pos[:,::-1].argmax(1)
        f=dict(lag1=l1,lag2=l2,lag3=l3,sum_m4_6=s46,roll3=r3,roll6=r6,first3w_latest=F3[idx,o],
               growth1=(l1-l2)/(np.nan_to_num(l2)+1),growth3=(sum3-np.nan_to_num(s46))/(np.nan_to_num(s46)+1),
               velocity=l1/(np.nanmean(np.stack([l2,l3,l4]),0)+0.5),std6=sd6,cv6=sd6/(r6+0.1),months_sold6=ms6,zero_ratio6=1-ms6/np.maximum(nobs6,1),
               months_since_last=np.where(new,np.nan,last),adi=np.where(new,np.nan,nobs_all/np.maximum(ms_all,1)),months_sold_all=ms_all,
               pair_age=np.where(new,np.nan,o-d['pfirst'][idx]),is_new_pair=new)
    Mo=np.nan_to_num(M[:,o]); Mo1=np.nan_to_num(M[:,o-1]) if o>=1 else np.zeros_like(Mo)
    M3=np.nansum(M[:,max(o-2,0):o+1],1)
    st_tot=np.bincount(st_all,Mo,ns); sc_tot=np.bincount(st_all*nc+d['cat'],Mo,ns*nc)
    cat_tot=np.bincount(d['cat'],Mo,nc); cat_tot1=np.bincount(d['cat'],Mo1,nc)
    sku_n=np.bincount(sku_all,(Mo>0).astype(float),nsk); sku_tot=np.bincount(sku_all,Mo,nsk)
    sku_n3=np.bincount(sku_all,(M3>0).astype(float),nsk); sku_t3=np.bincount(sku_all,M3,nsk)
    nsty=int(d['style'].max())+1; sty_tot=np.bincount(d['style'],Mo,nsty); ss_tot=np.bincount(st_all*nsty+d['style'],Mo,ns*nsty)
    scs_o=np.bincount(st_all*nsc+d['sc'],Mo,ns*nsc); scs_3=np.bincount(st_all*nsc+d['sc'],M3,ns*nsc); scs_n=np.bincount(st_all*nsc+d['sc'],(M3>0).astype(float),ns*nsc)
    scn_3=np.bincount(d['sc'],M3,nsc)
    sku_first=np.where((d['skumon'][:,:o+1]>0).any(1),(d['skumon'][:,:o+1]>0).argmax(1),o+1)
    sage=o-sfirst+1
    f.update(store_age=sage[st].astype(float),store_total_o=st_tot[st],store_cat_o=sc_tot[st*nc+cat],
             cohort=np.where(sage[st]<=L.COHORT_NEW,0,np.where(sage[st]<=L.COHORT_GROW,1,2)),
             active_stores=np.full(n,(st_tot>0).sum()),new_stores_added=np.full(n,(sfirst==o).sum()),
             sku_nstores=sku_n[sku],sku_total_o=sku_tot[sku],sku_nstores_3m=sku_n3[sku],sku_total_3m=sku_t3[sku],sku_net_age=(o-sku_first)[sku],
             cat_total_o=cat_tot[cat],cat_growth=(cat_tot[cat]+1)/(cat_tot1[cat]+1),style_total_o=sty_tot[sty],style_store_o=ss_tot[st*nsty+sty],
             sc_store_o=scs_o[st*nsc+sc],sc_store_3m=scs_3[st*nsc+sc],sc_store_nsizes=scs_n[st*nsc+sc],sc_net_3m=scn_3[sc],
             cat=cat,colour_group=d['cgc'][idx],size_ord=d['size_ord'][idx],size_type=d['size_type'][idx])
    df=pd.DataFrame({k:np.asarray(v,dtype=np.float32) if k not in('cat','colour_group','cohort') else np.asarray(v,dtype=np.int16) for k,v in f.items()})
    rate=X/DAYS[:o+1]
    with np.errstate(all='ignore'):
        meta=pd.DataFrame(dict(pair=idx,store=st,sku=sku,cat_id=cat,is_new=new,b_last=rate[:,o]*21,b_avg3=np.nanmean(L._w(rate,o-2,o),1)*21,
                               b_avg6=np.nanmean(L._w(rate,o-5,o),1)*21,prev3_units=np.nan_to_num(sum3),sold_prev3=np.nan_to_num(sum3)>0))
    meta['b_rule']=np.ceil(meta.b_avg3.fillna(0)-1e-9).where(meta.prev3_units>0,0)
    meta['y1']=F3[idx,o+1] if o+1<NM else np.nan; meta['y2']=F3[idx,o+2] if o+2<NM else np.nan
    meta['cohort']=df.cohort.astype(int).to_numpy()
    for c in ('b_last','b_avg3','b_avg6'): meta[c]=meta[c].fillna(0)
    df['is_new_pair']=df.is_new_pair.astype(np.float32)
    return df,meta

def sample_rows(df,meta,p_exist=0.35,p_new=0.12,seed=0):
    """Union sample for training (zeros thinned, re-weighted later). Returns keep mask and per-row keep probability."""
    rng=np.random.default_rng(seed+len(df)); p=np.where(meta.is_new.values,p_new,p_exist); u=rng.random(len(df))
    pos=(meta.y1.fillna(0).values>0)|(meta.y2.fillna(0).values>0); keep=pos|(u<p)
    return keep,p,u
