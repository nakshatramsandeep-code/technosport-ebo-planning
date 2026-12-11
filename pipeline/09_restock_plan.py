"""Phase 4b: December 2026 restock plan (window 1-21 Dec). Units only.
lambda = reconciled forecast x season number | Keep = pieces that each still have >= TAU chance to sell | Need = Keep - shelf stock - in transit |
Send = Need limited by warehouse stock; per SKU the store with the highest expected sales is served first; refills before new-to-store ranging."""
import sys,json; sys.path.insert(0,'pipeline')
import numpy as np, pandas as pd, lib_alloc as A
O='outputs/phase4/'
TAU=0.20                    # PROPOSAL: keep a piece if it has >=20% chance of selling in the 3-week window (see keep_threshold_curve.csv)
SEASON_MIN_BASE=450         # season number only for categories with >=450 units/month base (16 stores); others 1.0
SEASON_CLIP=(0.5,2.5)
RUN_TAUS=[0.15,0.20,0.25,0.30]
# ---------- inputs ----------
F=pd.read_parquet('outputs/phase3/forecast_dec2026_first3weeks_extended.parquet',columns=['Store','SKU','Category','is_new','pred_recon','pred_raw','b_rule','prev3_units'])
SS=pd.read_csv('outputs/phase2/store_summary.csv',index_col=0); active=set(SS.index)
excl=[('Forecast rows of stores outside diagnosis (EMALL, Dhavangiri, new stores without sales)',int((~F.Store.isin(active)).sum()))]
F=F[F.Store.isin(active)].copy()
T=pd.read_parquet('outputs/phase2/store_item_status.parquet',columns=['Store','SKU','on_hand','in_transit','weekly','s3m','status'])
sn=pd.read_csv('outputs/phase3/season_numbers.csv'); sn['season']=np.where(sn.avg_Aug_Oct_2025>=SEASON_MIN_BASE,sn.season_Dec.clip(*SEASON_CLIP),1.0)
season=dict(zip(sn.Category,sn.season.fillna(1.0)))
F['season']=F.Category.map(season).fillna(1.0)
F=F.merge(T,on=['Store','SKU'],how='left'); F[['on_hand','in_transit','weekly','s3m']]=F[['on_hand','in_transit','weekly','s3m']].fillna(0)
F['lam']=F.pred_recon.astype(float)*F.season
F['stock_map_unconfirmed']=F.Store.eq('TSPL-TUP'); F['young_store']=F.Store.map(SS.young_store)
# warehouse supply per SKU per warehouse (available units only; Allocated units are already promised)
W=pd.read_parquet('data_clean/warehouse_clean.parquet'); W['a']=W['Total Available Quantity']
Wm=W[W.base.notna()&(W.a>0)].groupby(['base','Fulfillment Location Name']).a.sum().reset_index().rename(columns={'base':'SKU','Fulfillment Location Name':'wh'})
supply=Wm.groupby('SKU').a.sum()
unmatched_units=W[W.base.isna()].a.sum(); matched_units=W[W.base.notna()].a.sum()
def plan(F,tau,label=''):
    P=F[F.lam>0].copy(); P['keep']=A.keep_by_tau(P.lam.values,tau)
    P['need']=np.maximum(0,P.keep-P.on_hand-P.in_transit)
    P['type']=np.where(P.is_new,'ranging (new to store)','refill')
    P=P[P.need>0].copy(); P['sup']=P.SKU.map(supply).fillna(0)
    P['_r']=(P.type!='refill').astype(int)
    P=P.sort_values(['SKU','_r','lam'],ascending=[True,True,False])
    cum=P.groupby('SKU').need.cumsum()-P.need; P['send']=np.clip(np.minimum(P.need,P.sup-cum),0,None)
    return P
def reason(r):
    if r.send>=r.need: return 'sent in full'
    if r.sup==0: return 'not sent: no warehouse stock for this SKU'
    if r.send>0: return 'partly sent: warehouse stock ran out'
    return 'not sent: warehouse stock used by higher-priority stores'
# ---------- sensitivity over TAU ----------
sens=[]
for tau in RUN_TAUS:
    P=plan(F,tau); sens.append(dict(tau=tau,keep_pieces=A.keep_by_tau(F[F.lam>0].lam.values,tau).sum(),need_units=P.need.sum(),send_units=P.send.sum(),
        unmet_units=(P.need-P.send).sum(),stores_served=P[P.send>0].Store.nunique(),skus_sent=P[P.send>0].SKU.nunique(),lines=int((P.send>0).sum()),ranging_send=P[(P.send>0)&(P.type!='refill')].send.sum()))
pd.DataFrame(sens).to_csv(O+'tau_sensitivity.csv',index=False); print(pd.DataFrame(sens).round(0).to_string())
# ---------- main plan ----------
P=plan(F,TAU); P['reason']=P.apply(reason,axis=1) if len(P)<0 else np.select([P.send>=P.need,P.sup==0,P.send>0],['sent in full','not sent: no warehouse stock for this SKU','partly sent: warehouse stock ran out'],'not sent: warehouse stock used by higher-priority stores')
# Bagalur is the dedicated EBO pool, so it is used first; the shared pools follow, largest stock first (no distance/transport data exists)
Wd={k:g.assign(_b=(g.wh!='wms_bagalur').astype(int)).sort_values(['_b','a'],ascending=[True,False]) for k,g in Wm.groupby('SKU')}
src=[];used={}
for sku,g in P[P.send>0].groupby('SKU',sort=False):
    wh=Wd[sku]; edges=np.cumsum(wh.a.values); names=wh.wh.values; start=0.0; 
    for ix,s in zip(g.index,g.send.values):
        a,b=start,start+s; parts=[]; lo=0.0
        for e,nm in zip(edges,names):
            ov=min(b,e)-max(a,lo)
            if ov>0: parts.append((nm,ov)); used[(sku,nm)]=used.get((sku,nm),0)+ov
            lo=e
        src.append((ix,'|'.join(f'{n.replace("wms_","")}:{int(v)}' for n,v in parts))); start=b
P['from_warehouse']=pd.Series(dict(src))
cols=['Store','SKU','Category','type','lam','season','keep','on_hand','in_transit','need','send','sup','reason','from_warehouse','stock_map_unconfirmed','young_store']
out=P[cols].rename(columns={'lam':'expected_units_3wk','sup':'warehouse_available_for_sku'}); out['expected_units_3wk']=out.expected_units_3wk.round(2)
out=out.sort_values(['Store','type','send'],ascending=[True,True,False]); out.to_csv(O+'restock_need_and_send.csv.gz',index=False,compression='gzip')
out[out.send>0].to_csv(O+'restock_list.csv',index=False)
# ---------- summaries ----------
S=P.groupby('Store').agg(lines_sent=('send',lambda s:(s>0).sum()),units_send=('send','sum'),units_need=('need','sum')); S['unmet']=S.units_need-S.units_send
S['refill_units']=P[P.type=='refill'].groupby('Store').send.sum(); S['ranging_units']=P[P.type!='refill'].groupby('Store').send.sum()
S=S.fillna(0).join(SS[['selling_items','empty_pct','units_3m','on_hand','young_store']]); S['stock_map_unconfirmed']=S.index.isin(['TSPL-TUP']); S.to_csv(O+'store_restock_summary.csv')
C=P.groupby('Category').agg(units_need=('need','sum'),units_send=('send','sum')); C['unmet']=C.units_need-C.units_send; C['season_used']=C.index.map(season); C.sort_values('units_send',ascending=False).to_csv(O+'category_restock_summary.csv')
# warehouse usage
tot=Wm.groupby('wh').a.sum().rename('available'); u=pd.Series({k:0.0 for k in tot.index})
for (s,w),v in used.items(): u[w]+=v
WU=pd.DataFrame({'available_matched_to_selling_skus':tot,'sent_in_plan':u}); WU['remaining']=WU.available_matched_to_selling_skus-WU.sent_in_plan
WU['unmatched_units_not_forecastable']=W[W.base.isna()].groupby('Fulfillment Location Name').a.sum(); WU['allocated_already_promised']=W.groupby('Fulfillment Location Name')['Total Allocated Quantity'].sum()
WU.loc['TOTAL']=WU.sum(); WU.to_csv(O+'warehouse_usage.csv'); print(WU.round(0))
# SKU supply vs demand and why stock remains
sent=P.groupby('SKU').send.sum(); needs=P.groupby('SKU').need.sum()
SD=pd.DataFrame({'warehouse_available':supply,'need_all_stores':needs,'sent':sent}).fillna(0); SD['remaining']=SD.warehouse_available-SD.sent; SD['unmet_need']=SD.need_all_stores-SD.sent
SD['why']=np.select([SD.unmet_need>0,(SD.remaining>0)&(SD.need_all_stores==0)],['demand exceeds warehouse stock (all used)','no store needs it under the keep rule (stores already hold enough or little expected demand)'],'all needs met, rest is surplus'); SD.to_csv(O+'sku_supply_vs_demand.csv')
print(SD.why.value_counts()); print('remaining units by reason'); print(SD.groupby('why').remaining.sum().round(0)); print('unmet need units by reason (no stock at all):',P[P.sup==0].need.sum(),'| of total unmet',(P.need-P.send).sum())
# ---------- vs the current rule (same supply, same sort) ----------
R=F[(F.s3m>0)].copy(); wk=R.weekly*3*R.season; R['keep']=np.ceil(wk-1e-9); R['need']=np.maximum(0,R.keep-R.on_hand-R.in_transit); R=R[R.need>0].copy(); R['sup']=R.SKU.map(supply).fillna(0)
R=R.sort_values(['SKU','weekly'],ascending=[True,False]); cum=R.groupby('SKU').need.cumsum()-R.need; R['send']=np.clip(np.minimum(R.need,R.sup-cum),0,None)
cmp=pd.DataFrame({'current rule':dict(keep_pieces=np.ceil(F[F.s3m>0].weekly*3*F[F.s3m>0].season-1e-9).sum(),need_units=R.need.sum(),send_units=R.send.sum(),lines=int((R.send>0).sum()),stores=R[R.send>0].Store.nunique(),new_to_store_units=0),
                  'model (tau=%.2f)'%TAU:dict(keep_pieces=A.keep_by_tau(F[F.lam>0].lam.values,TAU).sum(),need_units=P.need.sum(),send_units=P.send.sum(),lines=int((P.send>0).sum()),stores=P[P.send>0].Store.nunique(),new_to_store_units=P[(P.send>0)&(P.type!='refill')].send.sum())}).T
cmp.to_csv(O+'compare_vs_rule_dec.csv'); print(cmp.round(0))
# overlap: how many rule sends the model also sends
mk=set(zip(R[R.send>0].Store,R[R.send>0].SKU)); mm=set(zip(P[P.send>0].Store,P[P.send>0].SKU)); print('lines in both',len(mk&mm),'rule only',len(mk-mm),'model only',len(mm-mk))
# ---------- checks ----------
chk={}
chk['send per SKU <= warehouse available']=bool((P.groupby('SKU').send.sum()<=P.groupby('SKU').sup.first()+1e-9).all())
chk['send only to active stores']=bool(P[P.send>0].Store.isin(active).all())
chk['send never above need']=bool((P.send<=P.need+1e-9).all())
chk['warehouse totals sent <= available']=bool((WU.sent_in_plan<=WU.available_matched_to_selling_skus+1e-6).all())
chk['send integers']=bool((P.send%1==0).all())
chk['source split adds up']=bool(abs(sum(used.values())-P.send.sum())<1e-6)
print(chk); json.dump(dict(params=dict(TAU=TAU,SEASON_MIN_BASE=SEASON_MIN_BASE,SEASON_CLIP=SEASON_CLIP,window='1-21 Dec 2026',transit_counted_as_arriving=True,forecast='top-down reconciled h=2 extended model'),
  checks=chk,exclusions=excl,unmatched_warehouse_units=float(unmatched_units),matched_warehouse_units=float(matched_units),season_used={k:round(float(v),2) for k,v in season.items() if v!=1.0}),open(O+'plan_params_and_checks.json','w'),indent=1)
