"""Phase 4a: compare allocation methods on held-out months (Aug, Sep, Oct 2026) at EQUAL total shelf pieces per store (= current rule's pieces).
Methods: current rule | proportional to forecast | user's weight mix (proxies) | probability-based fill.  Also a keep-threshold curve (pieces vs sales covered)."""
import sys,time; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_forecast as L, lib_forecast2 as L2, lib_alloc as A
O='outputs/phase4/'; T0=time.time()
d=L2.make_grid(L.load()); print('grid',round(time.time()-T0),'s',flush=True)
W_USER=dict(pred=.35,hist=.20,mom=.15,size=.15,cons=.10,col=.05)
def user_weights_share(df,meta,p):
    st=meta.store.values; cat=meta.cat_id.values
    prev3=meta.prev3_units.values
    lag1=df.lag1.astype(float).fillna(0).values; r3=df.roll3.astype(float).fillna(0).values
    mom=lag1*np.clip((lag1+.5)/(r3+.5),.25,4)*(prev3>0)
    cons=df.months_sold6.astype(float).values*(prev3>0)
    sc3=(df.sc_store_3m.astype(float).values>0)
    key_sz=pd.Series(list(zip(st,cat,df.size_ord.fillna(-1).values))); key_cl=pd.Series(list(zip(st,cat,df.colour_group.astype(int).values)))
    grp=pd.Series(list(zip(st,cat)))
    def pref(key):
        u=pd.Series(prev3).groupby(key.values).transform('sum').to_numpy(); t=pd.Series(prev3).groupby(grp.values).transform('sum').to_numpy()
        return np.where(t>0,u/np.where(t>0,t,1),0.0)
    size=pref(key_sz)*sc3; col=pref(key_cl)*sc3
    comp=dict(pred=p,hist=prev3,mom=mom,size=size,cons=cons,col=col)
    mix=sum(W_USER[k]*A.share_within_store(v,st) for k,v in comp.items()); return mix
rows=[]; curve=[]
for h in (1,2):
    for t in (16,17,18):
        o=t-h; df,meta=L2.origin_frame(d,o); ext=pd.read_parquet(f'outputs/phase3/ext_preds_h{h}_t{t}.parquet',columns=['pair','p_recon','p_ext','y'])
        assert (ext.pair.values==meta.pair.values).all()
        meta['p']=ext.p_recon.values; meta['y']=ext.y.values; y=meta.y.values; store=meta.store.values
        budget=meta.groupby('store').b_rule.sum().to_dict(); pieces=sum(budget.values())
        sh={'current rule (3m rate x 3 wk, round up)':meta.b_rule.values,
            'proportional to forecast':A.largest_remainder(meta.p.values,store,budget),
            "your weight mix (35/20/15/15/10/5, proxies)":A.largest_remainder(user_weights_share(df,meta,meta.p.values),store,budget),
            'probability-based fill':A.prob_fill(meta.p.values,store,budget)}
        seg={'all':np.ones(len(meta),bool),'has history':~meta.is_new.values,'new to store':meta.is_new.values}
        for nm,shelf in sh.items():
            cov=np.minimum(y,shelf)
            for sg,mk in seg.items():
                rows.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',method=nm,segment=sg,pieces=shelf[mk].sum(),actual=y[mk].sum(),covered=cov[mk].sum(),coverage=cov[mk].sum()/y[mk].sum(),
                                 wasted_pieces=(shelf[mk]-cov[mk]).sum()))
        for tau in (.10,.15,.20,.25,.30,.35,.40,.50,.60):
            k=A.keep_by_tau(meta.p.values,tau); curve.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',tau=tau,pieces=k.sum(),coverage=np.minimum(y,k).sum()/y.sum(),
                         pieces_vs_rule=k.sum()/pieces,items_with_stock=(k>0).sum()))
        curve.append(dict(h=h,test_month=f'{L.MONTHS[t]:%b %Y}',tau=np.nan,pieces=pieces,coverage=np.minimum(y,meta.b_rule.values).sum()/y.sum(),pieces_vs_rule=1.0,items_with_stock=(meta.b_rule.values>0).sum()))
        print('done',h,t,round(time.time()-T0),'s',flush=True)
R=pd.DataFrame(rows); R.to_csv(O+'alloc_methods_backtest.csv',index=False); C=pd.DataFrame(curve); C.to_csv(O+'keep_threshold_curve.csv',index=False)
pd.set_option('display.width',220,'display.float_format',lambda x:f'{x:.3f}')
print(R[R.segment=='all'].groupby(['h','method'])[['coverage','pieces','wasted_pieces']].mean())
print(R[R.segment!='all'].groupby(['h','segment','method']).coverage.mean().unstack())
print(C.groupby(['h','tau'],dropna=False)[['pieces','coverage','pieces_vs_rule']].mean())
