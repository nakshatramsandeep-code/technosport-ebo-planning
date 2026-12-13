"""Phase 11: compare the dashboard store files now on disk (dashboard/public/data/sh/) with the published baseline (outputs/phase11/baseline_dashboard_store_totals.csv)."""
import json, sys, pandas as pd
DD='dashboard/public/data/'; B=pd.read_csv('outputs/phase11/baseline_dashboard_store_totals.csv')
st=json.load(open(DD+'stores.json')); S=pd.DataFrame(st['rows'],columns=st['cols']); rows=[]
for i,name in zip(S.id,S.Store):
    try: d=json.load(open(f'{DD}sh/{i}.json'))
    except FileNotFoundError: continue
    o=pd.DataFrame(d['options']['rows'],columns=d['options']['cols']); k=pd.DataFrame(d['skus']['rows'],columns=d['skus']['cols'])
    rows.append(dict(Store=name,fc_options=o.fc.sum(),fc_skus=k.fc.sum(),send=k.send.sum(),n_sku=len(k),risk=(k.h==1).sum(),over=(k.h==2).sum(),safe=(k.h==0).sum()))
N=pd.DataFrame(rows); C=B.merge(N,on='Store',suffixes=('_pub','_now'))
cols=['fc_options','send','n_sku','risk','over','safe']
print('stores compared',len(C)); print(pd.DataFrame({'published':[C[c+'_pub'].sum() for c in cols],'now':[C[c+'_now'].sum() for c in cols]},index=cols).round(0))
e=(C.fc_options_now-C.fc_options_pub)/C.fc_options_pub.clip(lower=1)
print('store December demand, now vs published: median abs diff %.1f%%, 90th pct %.1f%%, max %.1f%% (%s)'%(100*e.abs().median(),100*e.abs().quantile(.9),100*e.abs().max(),C.Store[e.abs().idxmax()]))
if len(sys.argv)>1: C.to_csv(sys.argv[1],index=False)
