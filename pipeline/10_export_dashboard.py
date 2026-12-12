"""Phase 5a: export precomputed results for the dashboard (JSON, compact 'cols + rows' format). The dashboard only displays these files."""
import json, re, os, numpy as np, pandas as pd
D='dashboard/public/data/'; os.makedirs(D+'store',exist_ok=True)
def tab(df): return {'cols':list(df.columns),'rows':json.loads(df.to_json(orient='values',double_precision=3))}
def dump(name,obj): json.dump(obj,open(D+name,'w'),separators=(',',':'),allow_nan=False) if False else open(D+name,'w').write(json.dumps(obj,separators=(',',':'),default=lambda o:None if o!=o else float(o)).replace('NaN','null'))
r1=lambda x:round(float(x),1)
# ---------------- base tables ----------------
L=pd.read_parquet('data_clean/canonical_long.parquet'); L['Store']=L.Store.astype(str); L['SKU']=L.SKU.astype(str)
DK=pd.read_parquet('data_clean/dim_sku.parquet'); T=pd.read_parquet('outputs/phase2/store_item_status.parquet')
SS=pd.read_csv('outputs/phase2/store_summary.csv'); RS=pd.read_csv('outputs/phase4/store_restock_summary.csv'); DS=pd.read_parquet('data_clean/dim_store.parquet')
HC=pd.read_csv('outputs/phase2/style_colour_class.csv'); SZ=pd.read_csv('outputs/phase2/size_check.csv')
RN=pd.read_csv('outputs/phase4/restock_need_and_send.csv.gz'); SEA=pd.read_csv('outputs/phase3/season_numbers.csv')
CG=pd.read_csv('outputs/phase2/cost_of_gaps_by_category.csv'); CR=pd.read_csv('outputs/phase4/category_restock_summary.csv')
W=pd.read_parquet('data_clean/warehouse_clean.parquet'); W['a']=W['Total Available Quantity']; wh_sku=W[W.base.notna()].groupby('base').a.sum()
stores=SS.Store.tolist(); sid={s:i for i,s in enumerate(stores)}
months=pd.date_range('2025-04-01','2026-10-01',freq='MS'); mlab=[m.strftime('%b %Y') for m in months]
# ---------------- SKU table ----------------
so=T[T.stock_only_sku].drop_duplicates('SKU')[['SKU','Category','Style','Colour','Size']]
sk=pd.concat([DK[['SKU','Category','Style','Colour','Size']],so],ignore_index=True).drop_duplicates('SKU').reset_index(drop=True)
sk['Category']=sk.Category.fillna('Unmapped').replace({'UNKNOWN':'Unknown (not in item master)'}); cats=sorted(sk.Category.unique()); cid={c:i for i,c in enumerate(cats)}
kidx={s:i for i,s in enumerate(sk.SKU)}
u3=L[L.Month>='2026-08-01'].groupby('SKU').Units.sum(); u19=L.groupby('SKU').Units.sum()
ts=T.groupby('SKU').agg(on_hand=('on_hand','sum'),in_transit=('in_transit','sum'))
sk['u3']=sk.SKU.map(u3).fillna(0); sk['u19']=sk.SKU.map(u19).fillna(0); sk['on_hand']=sk.SKU.map(ts.on_hand).fillna(0); sk['transit']=sk.SKU.map(ts.in_transit).fillna(0); sk['wh']=sk.SKU.map(wh_sku).fillna(0)
ccls=HC.set_index(['Style','Colour'])['class']; CLS=['Hero','Potential hero','Regular','Slow','Not enough volume']
sk['cls']=[CLS.index(ccls.get((a,b),'Not enough volume')) if (a,b) in ccls.index else -1 for a,b in zip(sk.Style,sk.Colour)]
skt=sk.assign(cat=sk.Category.map(cid))[['SKU','cat','Style','Colour','Size','u3','u19','on_hand','transit','wh','cls']]
dump('skus.json',{'cats':cats,'classes':CLS,**tab(skt.fillna({'Style':'','Colour':'','Size':''}))})
# ---------------- store detail files ----------------
STATUS=['Empty','Low','OK','Extra','No sale','Not stocked yet']; TYPES=['','refill','ranging']
RN['k']=RN.Store+'|'+RN.SKU; Rk=RN.set_index('k')
T['k']=T.Store+'|'+T.SKU
M=T.merge(RN[['k','keep','need','send','type']].rename(columns={'keep':'p4keep'}),on='k',how='outer')
H=L[L.Units>0].groupby(['Store','SKU']).Units.sum().rename('hist').reset_index(); H['k']=H.Store+'|'+H.SKU   # all-history units per store-SKU (Apr 2025-Oct 2026)
M=M.merge(H[['k','hist']],on='k',how='outer')
miss=M.Store.isna(); M.loc[miss,'Store']=M.loc[miss,'k'].str.split('|').str[0]; M.loc[miss,'SKU']=M.loc[miss,'k'].str.split('|').str[1]
M[['s_aug','s_sep','s_oct','on_hand','in_transit','p4keep','need','send','hist']]=M[['s_aug','s_sep','s_oct','on_hand','in_transit','p4keep','need','send','hist']].fillna(0); M['hist']=M['hist'].round()
M['status']=M.status.fillna('Not stocked yet'); M['type']=M.type.fillna('')
M['si']=M.status.map({s:i for i,s in enumerate(STATUS)}); M['ti']=M.type.map({'':0,'refill':1,'ranging (new to store)':2}); M['ki']=M.SKU.map(kidx)
assert M.ki.notna().all(), M[M.ki.isna()].SKU.head()
cols=['ki','s_aug','s_sep','s_oct','on_hand','in_transit','si','p4keep','need','send','ti','hist']
size_kb=0
WRITE_LEGACY=False   # store/<id>.json and restock.json are no longer read by any page (Restock uses restock/<id>.json); kept off to keep the deployment small
for s,g in (M.groupby('Store') if WRITE_LEGACY else []):
    if s not in sid: continue
    g=g.sort_values('send',ascending=False)[cols].astype(int)
    p=D+f'store/{sid[s]}.json'; open(p,'w').write(json.dumps({'cols':['sku','aug','sep','oct','on_hand','in_transit','status','keep','need','send','type','hist'],'rows':g.values.tolist()},separators=(',',':'))); size_kb+=os.path.getsize(p)/1024
print('store files',round(size_kb/1024,1),'MB')
# ---------------- stores summary ----------------
dsa=DS.copy(); dsa['months_observed']=18-((dsa.first_sale_month.dt.year-2025)*12+dsa.first_sale_month.dt.month-4)+1
dsa['cohort']=np.where(dsa.months_observed<=3,'new (<=3 mo)',np.where(dsa.months_observed<=9,'growing (4-9 mo)','established (10+ mo)'))
st=SS.merge(RS[['Store','lines_sent','units_send','units_need','unmet','refill_units','ranging_units']],on='Store',how='left')
st=st.merge(dsa[['months_observed','cohort','first_sale_month']].rename_axis('Store').reset_index(),on='Store',how='left'); st['first_sale']=st.first_sale_month.dt.strftime('%b %Y'); st=st.drop(columns='first_sale_month')
tot=st.units_3m.sum(); st['share_units_3m']=st.units_3m/tot*100; st.insert(0,'id',st.Store.map(sid))
dump('stores.json',tab(st.round(2)))
# ---------------- categories ----------------
cm=L[L.Units>0].assign(Cat=L.SKU.map(dict(zip(sk.SKU,sk.Category)))).groupby(['Cat','Month']).Units.sum().unstack('Month').reindex(columns=months).fillna(0)
cat3=cm.iloc[:,-3:].sum(axis=1)
ct=CG[CG.Category!='TOTAL'].merge(CR,on='Category',how='left').merge(SEA[['Category','season_Dec','season_Jan','avg_Aug_Oct_2025']],on='Category',how='left')
ct['units_3m']=ct.Category.map(cat3).fillna(0); ct['share_units_3m']=ct.units_3m/ct.units_3m.sum()*100
ct['empty_pct']=(ct.empty_items/ct.selling_items.replace(0,np.nan)*100)
h=HC.groupby('Category')['class'].value_counts().unstack(fill_value=0); ct=ct.merge(h.reset_index(),on='Category',how='left')
dump('categories.json',{'months':mlab,'monthly':{c:[round(float(x)) for x in cm.loc[c].values] for c in cm.index},**tab(ct.round(2).replace({np.nan:None}))})
# ---------------- overview ----------------
tm=L.groupby('Month').Units.sum(); sm=L[L.Units>0].groupby(['Month']).Store.nunique()
S3=T[T.s3m>0]; sc=S3.status.value_counts()
bro=SZ.broken.mean()*100
ov=dict(months=mlab,units=[round(float(x)) for x in tm.values],stores_selling=[int(x) for x in sm.reindex(months).fillna(0).values],
  kpis=dict(units_total=float(tm.sum()),units_oct=float(tm.iloc[-1]),stores_selling_oct=int(sm.iloc[-1]),active_stores=len(stores),skus_sold=int(DK.shape[0]),
    selling_pairs=int(len(S3)),empty_pct=r1(sc['Empty']/len(S3)*100),low_pct=r1(sc['Low']/len(S3)*100),ok_pct=r1(sc['OK']/len(S3)*100),extra_pct=r1(sc['Extra']/len(S3)*100),
    broken_pct=r1(bro),heroes=int((HC['class']=='Hero').sum()),potential_heroes=int((HC['class']=='Potential hero').sum()),
    risk_units_week=float(CG[CG.Category=='TOTAL'].units_at_risk_per_week.iloc[0]) if (CG.Category=='TOTAL').any() else None,
    on_hand=float(T.on_hand.sum()),in_transit=float(T.in_transit.sum()),dead_stock=float(T[T.s3m==0].on_hand.sum()),
    need=float(RN.need.sum()),send=float(RN.send.sum()),unmet=float((RN.need-RN.send).sum()),send_lines=int((RN.send>0).sum())),
  status_counts={k:int(v) for k,v in sc.items()},stress=tab(pd.read_csv('outputs/phase2/stress_tests.csv').rename(columns={'Unnamed: 0':'test'}).round(1)))
dump('overview.json',ov)
# ---------------- heroes / sizes ----------------
hc=HC.copy(); hc['sell_through']=hc.sell_through.round(3); dump('heroes.json',{'classes':CLS,**tab(hc[['Style','Colour','Category','sold_3m','stock','sell_through','selling_store_sku_pairs','class']])})
sz=SZ.copy(); sz['Store']=sz.Store.map(sid); sz['missing_sizes']=sz.missing_sizes.fillna(''); sz['broken']=sz.broken.astype(int)
s2c=dict(zip(sk.Style,sk.Category)); sz.insert(3,'Category',sz.Style.map(s2c).map(cid).fillna(-1).astype(int))
dump('sizes.json',{'cats':cats,'stores':stores,**tab(sz[['Store','Style','Colour','Category','sold_3m','main_sizes','missing_main','missing_sizes','broken']])})
# ---------------- restock ----------------
rr=RN.copy(); rr['Store']=rr.Store.map(sid); rr['SKU']=rr.SKU.map(kidx); reasons=sorted(rr.reason.unique()); rr['reason']=rr.reason.map({r:i for i,r in enumerate(reasons)})
rr['type']=rr.type.map({'refill':1,'ranging (new to store)':2}); rr['from_warehouse']=rr.from_warehouse.fillna('')
if WRITE_LEGACY: dump('restock.json',{'reasons':reasons,'types':TYPES,'cols':['store','sku','type','expected_3wk','season','keep','on_hand','in_transit','need','send','wh_available','reason','from_wh'],
  'rows':rr[['Store','SKU','type','expected_units_3wk','season','keep','on_hand','in_transit','need','send','warehouse_available_for_sku','reason','from_warehouse']].round(2).values.tolist()})
sd=pd.read_csv('outputs/phase4/sku_supply_vs_demand.csv'); sd['SKU']=sd.SKU.map(kidx)
dump('warehouse.json',{'usage':tab(pd.read_csv('outputs/phase4/warehouse_usage.csv').rename(columns={'Unnamed: 0':'warehouse'})),'sku_supply':tab(sd.round(0)),'tau':tab(pd.read_csv('outputs/phase4/tau_sensitivity.csv')),
  'vs_rule':tab(pd.read_csv('outputs/phase4/compare_vs_rule_dec.csv').rename(columns={'Unnamed: 0':'plan'}).round(0))})
# ---------------- model results ----------------
bm=pd.read_csv('outputs/phase3/backtest_metrics_extended.csv'); b0=pd.read_csv('outputs/phase3/backtest_metrics.csv')
mod=dict(
 summary_ext=tab(pd.read_csv('outputs/phase3/model_comparison_summary_extended.csv').round(3)),summary_base=tab(pd.read_csv('outputs/phase3/model_comparison_summary.csv').round(3)),
 levels_base=tab(pd.read_csv('outputs/phase3/level_comparison_summary.csv').round(3)),
 levels_ext=tab(bm[(bm.segment=='all')&(bm.level!='item (store x SKU)')].groupby(['h','level','method'])[['WAPE','bias']].mean().round(3).reset_index()),
 segments_ext=tab(bm[(bm.level=='item (store x SKU)')&(bm.segment!='all')].groupby(['h','segment','method']).coverage.mean().round(3).reset_index()),
 monthly_ext=tab(bm[(bm.level=='item (store x SKU)')&(bm.segment=='all')][['h','test_month','method','MAE','RMSE','WAPE','bias','coverage']].round(3)),
 alloc=tab(pd.read_csv('outputs/phase4/alloc_methods_backtest.csv').query("segment=='all'").groupby(['h','method'])[['coverage','pieces']].mean().round(3).reset_index()),
 keep_curve=tab(pd.read_csv('outputs/phase4/keep_threshold_curve.csv').groupby(['h','tau'],dropna=False)[['pieces','coverage','pieces_vs_rule']].mean().round(3).reset_index().fillna(-1)),
 season=tab(SEA[['Category','avg_Aug_Oct_2025','Dec_2025','Jan_2026','season_Dec','season_Jan','stores_used']].replace([np.inf,-np.inf],np.nan).round(2).replace({np.nan:None})),
 importance=tab(pd.read_csv('outputs/phase3/feature_importance_extended.csv').rename(columns={'Unnamed: 0':'feature'}).head(20).round(0)),
 ablation=tab(pd.read_csv('outputs/phase3/ablation_season_feature.csv').rename(columns={'Unnamed: 0':'variant'}).round(3)))
dump('model.json',mod)
# ---------------- notes: documents ----------------
docs={}
for k,p in [('phase1','outputs/phase1/PHASE1_REPORT.md'),('decisions','outputs/phase1/source_decision_log.md'),('phase2','outputs/phase2/PHASE2_REPORT.md'),('phase3','outputs/phase3/PHASE3_REPORT.md'),('phase4','outputs/phase4/PHASE4_REPORT.md')]: docs[k]=open(p,encoding='utf-8').read()
dump('notes.json',docs)
dump('manifest.json',dict(sales_end='Oct 2026',stock_date='27 Nov 2026',restock_window='1-21 Dec 2026',stores=stores,generated='2026-12-12',units='units only (no price data)'))
tot=sum(os.path.getsize(os.path.join(dp,f)) for dp,_,fs in os.walk(D) for f in fs)/1e6; print('total data MB',round(tot,1))
for f in sorted(os.listdir(D)):
    if f!='store': print(f,round(os.path.getsize(D+f)/1e6,2),'MB')
