"""Phase 9b: score the full-month back-test (fm_preds_*.parquet) against ACTUAL units of Aug, Sep, Oct 2026.
Levels: item (store x SKU), store x style-colour, store x category, store, network. Metrics: WAPE, bias, store hit-rate (+-20%), decision coverage at equal shelf stock.
Also: blend weight and bias factors are chosen on the PREVIOUS month only; and a Poisson noise floor shows how much item error cannot be removed."""
import sys,os; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast3 as L3
O='outputs/phase9/'
P={(h,t):pd.read_parquet(O+f'fm_preds_h{h}_t{t}.parquet') for h in (1,2) for t in (15,16,17,18) if os.path.exists(O+f'fm_preds_h{h}_t{t}.parquet')}
BASE=['p_last','p_avg3','p_avg6','p_formula']; VAR=[c for c in P[(1,16)].columns if c.startswith('p_') and c not in BASE and not c.startswith('p_lvl')]
def wape(y,p): a=np.sum(y); return np.sum(np.abs(y-p))/a if a>0 else np.nan
def grp(meta,col,keys):
    return meta.assign(_p=meta[col].values).groupby(keys).agg(y=('y','sum'),p=('_p','sum'))
def levels(meta,col):
    out={}; y=meta.y.values; p=meta[col].values
    out['item']=(wape(y,p),(p.sum()-y.sum())/y.sum())
    for nm,keys in (('store x style-colour',['store','sc']),('store x category',['store','cat_id']),('store',['store'])):
        g=grp(meta,col,keys); out[nm]=(wape(g.y.values,g.p.values),(g.p.sum()-g.y.sum())/g.y.sum())
    out['network']=(abs(p.sum()-y.sum())/y.sum(),(p.sum()-y.sum())/y.sum())
    g=grp(meta,col,['store']); e=np.abs(g.p-g.y)/np.maximum(g.y,1); out['store hit +-20%']=(float((e<=0.2).mean()),np.nan); out['store median abs err']=(float(e.median()),np.nan)
    return out
def coverage(meta,col,t):
    dt=L3.dim(t); rule=np.where(meta.prev3_units>0,np.ceil(meta.p_avg3-1e-9),0); budget=pd.Series(rule).groupby(meta.store.values).sum().to_dict()
    shelf=L.allocate(meta[col].fillna(0).values,meta.store.values,budget); return np.minimum(meta.y.values,shelf).sum()/meta.y.sum()
def choose_w(prev,col):
    best=(None,9)
    for w in (0.4,0.5,0.6,0.7,0.8,0.9,1.0):
        v=wape(prev.y.values,w*prev[col].values+(1-w)*prev.p_avg3.values)
        if v<best[1]: best=(w,v)
    return best[0]
def bias_factor(prev,col):
    g=prev.assign(_p=prev[col]).groupby('store').agg(A=('y','sum'),P=('_p','sum')); gl=prev.y.sum()/prev[col].sum()
    return pd.Series(np.where(g.P>=30,(g.A/g.P.replace(0,np.nan)).clip(0.5,2.0),gl),index=g.index),gl
rows=[]; bystore=[]; W={}
for h in (1,2):
    for t in (16,17,18):
        meta=P[(h,t)].copy(); prev=P[(h,t-1)]
        for v in [c for c in ('p_v1_rcat','p_v1','p_v2_rcat','p_v2_rsc','p_v1_rsc') if c in meta.columns][:5]:
            w=choose_w(prev,v); W[(h,t,v)]=w; meta[v+'_blend']=w*meta[v]+(1-w)*meta.p_avg3
            fs,g=bias_factor(prev,v); meta[v+'_bc']=meta[v]*meta.store.map(fs).fillna(g).values
        cols=BASE+[c for c in meta.columns if c.startswith('p_') and not c.startswith('p_lvl') and c not in BASE]
        for c in cols:
            r=levels(meta,c)
            for lv,(a,b) in r.items(): rows.append(dict(h=h,month=f'{L.MONTHS[t]:%b %Y}',method=c,level=lv,wape=a,bias=b))
            rows.append(dict(h=h,month=f'{L.MONTHS[t]:%b %Y}',method=c,level='coverage at equal shelf stock',wape=coverage(meta,c,t),bias=np.nan))
        for c in ('p_avg3','p_formula','p_v1','p_v2','p_v1_rcat','p_v2_rcat'):
            if c in meta.columns:
                g=grp(meta,c,['store']).reset_index(); g['h']=h; g['month']=f'{L.MONTHS[t]:%b %Y}'; g['method']=c; bystore.append(g)
        floor=L3.poisson_floor(meta['p_v1'].clip(lower=0).values); rows.append(dict(h=h,month=f'{L.MONTHS[t]:%b %Y}',method='noise floor (Poisson, if true means were known)',level='item',wape=floor,bias=0.0))
R=pd.DataFrame(rows); R.to_csv(O+'accuracy_long.csv',index=False); pd.concat(bystore).to_csv(O+'accuracy_by_store_raw.csv',index=False)
pooled=R[R.level.isin(['item','store x style-colour','store x category','store','network','coverage at equal shelf stock','store hit +-20%'])].groupby(['h','method','level']).wape.mean().unstack('level')
pd.set_option('display.width',250,'display.max_columns',20,'display.max_rows',200)
order=['item','store x style-colour','store x category','store','network','store hit +-20%','coverage at equal shelf stock']
for h in (1,2):
    print(f'\n=== h={h}: average over Aug, Sep, Oct 2026 (WAPE = error as share of actual units; lower is better; coverage/hit-rate higher is better) ===')
    print(pooled.loc[h][order].sort_values('item').round(3).to_string())
print('\nblend weights chosen on previous month:',{k:v for k,v in W.items() if k[2] in ('p_v1_rcat','p_v2_rcat')})
