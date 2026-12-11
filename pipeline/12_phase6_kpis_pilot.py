"""Phase 6a: KPI baselines (from the Phase 2/3/4 outputs) and a matched-pair pilot design with an empirical noise estimate.
Everything here is a PROPOSAL built on existing data; nothing was measured in a live pilot."""
import json, numpy as np, pandas as pd
O='outputs/phase6/'; D='dashboard/public/data/'
T=pd.read_parquet('outputs/phase2/store_item_status.parquet'); SS=pd.read_csv('outputs/phase2/store_summary.csv')
RS=pd.read_csv('outputs/phase4/store_restock_summary.csv'); DS=pd.read_parquet('data_clean/dim_store.parquet')
B=pd.read_parquet('data_clean/bill_lines.parquet')
sel=T[T.s3m>0]
# ---------------- KPI baselines (network, Aug-Oct sales, 27 Nov stock) ----------------
k={}
k['empty_share_pct']=100*(sel.status=='Empty').mean()
k['availability_pct']=100-k['empty_share_pct']
k['broken_size_pct']=float(pd.read_csv('outputs/phase2/size_check.csv').broken.mean()*100)
k['sell_through_pct']=100*T.s3m.sum()/(T.s3m.sum()+T.on_hand.sum())
k['weeks_of_stock_selling_items']=sel.on_hand.sum()/sel.weekly.sum()
k['weeks_of_stock_all_stock']=T.on_hand.sum()/sel.weekly.sum()
k['slow_stock_share_pct']=100*T[T.s3m==0].on_hand.sum()/T.on_hand.sum()
ms=pd.read_csv('outputs/phase3/model_comparison_summary_extended.csv'); print(ms.to_string())
# per-store spread of each store-level KPI
ss=SS.copy(); ss['availability_pct']=100-ss.empty_pct
sp=ss[['empty_pct','broken_sizes_pct','no_sale_stock_pct']].describe().loc[['min','25%','50%','75%','max']].round(1); print(sp)
print({a:round(b,2) for a,b in k.items()})
# ---------------- pilot design ----------------
S=SS.merge(RS[['Store','units_need','units_send','unmet']],on='Store',how='left').merge(DS[['first_sale_month']].rename_axis('Store').reset_index(),on='Store')
S['months_observed']=18-((S.first_sale_month.dt.year-2025)*12+S.first_sale_month.dt.month-4)+1
elig=S[(S.months_observed>=10)&(~S.young_store)&(~S.stock_map_unconfirmed)&(S.Store!='TSPL SARATH CITY MALL')].copy()
print('eligible stores',len(elig),'of',len(S))
# weekly units per store, Aug-Oct 2026 (7-day blocks from 1 Aug)
b=B[(B['Bill Date']>='2026-08-01')&(B['Bill Date']<='2026-10-31')].copy(); b['wk']=((b['Bill Date']-pd.Timestamp('2026-08-01')).dt.days//7).clip(upper=12)
W=b.groupby(['Store','wk']).Units.sum().unstack(fill_value=0)
# matching features
f=pd.DataFrame({'lu':np.log(elig.units_3m.values),'em':elig.empty_pct.values,'br':elig.broken_sizes_pct.values,'ns':elig.no_sale_stock_pct.values},index=elig.Store.values)
z=(f-f.mean())/f.std()
assert not z.isna().any().any(); names=list(z.index); dist=pd.DataFrame(np.linalg.norm(z.values[:,None,:]-z.values[None,:,:],axis=2),index=names,columns=names)
# greedy nearest-neighbour pairs, anchored on stores spread across the size range
order=elig.sort_values('units_3m').Store.tolist(); anchors=[order[int(q*(len(order)-1))] for q in [0.08,0.25,0.42,0.58,0.75,0.92]]
used=set(anchors); pairs=[]
for a in anchors:
    cand=dist.loc[a].drop(list(used)).sort_values(); c=cand.index[0]; used.add(c); pairs.append((a,c,float(cand.iloc[0])))
rng=np.random.default_rng(2026); rows=[]
for i,(a,c,dd) in enumerate(pairs,1):
    t,ctl=(a,c) if rng.random()<0.5 else (c,a)   # random assignment inside the matched pair
    rows.append(dict(pair=i,role='test',store=t,match_distance=round(dd,2)));rows.append(dict(pair=i,role='control',store=ctl,match_distance=round(dd,2)))
P=pd.DataFrame(rows).merge(S[['Store','cohort' if 'cohort' in S else 'months_observed','units_3m','empty_pct','broken_sizes_pct','no_sale_stock_pct','on_hand','units_need','units_send','unmet']].rename(columns={'Store':'store'}),on='store')
P['weekly_units_aug_oct']=P.units_3m/13.1
print(P.sort_values(['pair','role']).round(1).to_string())
# ---------------- noise: how much does the 6-week test/control ratio wobble with NO intervention? ----------------
diffs=[]
for i in range(1,7):
    t=P[(P.pair==i)&(P.role=='test')].store.iat[0]; c=P[(P.pair==i)&(P.role=='control')].store.iat[0]
    r1=np.log(W.loc[t,0:5].sum()/W.loc[c,0:5].sum()); r2=np.log(W.loc[t,6:11].sum()/W.loc[c,6:11].sum()); diffs.append(r2-r1)
diffs=np.array(diffs); sd_block=diffs.std(ddof=1)/np.sqrt(2)      # sd of ONE 6-week pair log-ratio
se=sd_block/np.sqrt(len(diffs)); mde=2.8*se*np.sqrt(2)                # change vs a pre-period: both periods noisy
print('pair log-ratio changes (wk1-6 vs wk7-12):',np.round(diffs,3),' sd per 6-wk ratio',round(sd_block,3),' MDE (80% power, 5%) ~',round((np.exp(mde)-1)*100,1),'% uplift in units')
# sizing the effect: share of test-store selling items that are Empty and would be refilled
tt=P[P.role=='test']; print('test stores: need',tt.units_need.sum(),'send',tt.units_send.sum(),'unmet',tt.unmet.sum())
R=pd.read_csv('outputs/phase4/restock_need_and_send.csv.gz'); Rt=R[R.Store.isin(tt.store)]
g=Rt.groupby('SKU').agg(need=('need','sum'),wh=('warehouse_available_for_sku','max')); first_claim=float(np.minimum(g.need,g.wh).sum()); print('test stores need',float(Rt.need.sum()),'; units they could receive with FIRST claim on warehouse stock',first_claim,'; units in the network plan',float(Rt.send.sum()))
out=dict(supply=dict(test_need=float(Rt.need.sum()),first_claim=first_claim,network_plan=float(Rt.send.sum())),kpi={a:float(b) for a,b in k.items()},pairs=P.sort_values(['pair','role']).round(2).to_dict('records'),pilot=dict(eligible=int(len(elig)),mde_pct=float((np.exp(mde)-1)*100),sd_block=float(sd_block),pair_changes=[float(x) for x in diffs]),
  spread=sp.to_dict())
json.dump(out,open(D+'phase6.json','w'),separators=(',',':'),default=lambda o:None if o!=o else float(o))
P.sort_values(['pair','role']).to_csv(O+'pilot_store_pairs.csv',index=False)
pd.DataFrame([dict(kpi=a,baseline=round(b,2)) for a,b in k.items()]).to_csv(O+'kpi_baseline_raw.csv',index=False)
