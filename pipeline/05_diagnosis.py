"""Phase 2: current-state diagnosis (Aug-Oct 2026 sales + 27 Nov 2026 stock). Units only.
Parameters are PROPOSALS (top of file) - change here and rerun.
Outputs -> outputs/phase2/"""
import pandas as pd, numpy as np, re
O='outputs/phase2/'; P='data_clean/parquet/'
# ---------------- parameters (proposals, not facts) ----------------
KEEP_WEEKS=3          # restock window / cover target (to be confirmed by user)
EXTRA_MULT=3          # Extra = on hand > 3 x keep
MAIN_SIZE_SHARE=0.10  # main size = >=10% of the style-colour's sales
BROKEN_MIN_SOLD=3     # style-colour must have sold >=3 in the store
HERO_MIN_UNITS=100    # style-colour needs >=100 units Aug-Oct (network) to be classified
WIN=['2026-08-01','2026-09-01','2026-10-01']; WIN_START=pd.Timestamp('2026-08-01'); WIN_END=pd.Timestamp('2026-10-31')
# ---------------- inputs ----------------
L=pd.read_parquet('data_clean/canonical_long.parquet'); L['Store']=L.Store.astype(str); L['SKU']=L.SKU.astype(str)
DS=pd.read_parquet('data_clean/dim_store.parquet'); DK=pd.read_parquet('data_clean/dim_sku.parquet').set_index('SKU')
mp=pd.read_csv('outputs/phase1/store_mapping.csv'); mp=mp.dropna(subset=['stock_store'])
K=pd.read_parquet(P+'EBO_Stock_report_27_11_2026__EBO_Stock.parquet'); K['q']=pd.to_numeric(K['STOCK QUANTITY'])
W=pd.read_parquet('data_clean/warehouse_clean.parquet')
# ---------------- exclusions (logged) ----------------
excl=[]
acc=K[K.SECTION=='ACCESSORIES']; excl.append(('Stock: Accessories section (carry bags etc.)',len(acc),acc.q.sum()))
K=K[K.SECTION!='ACCESSORIES']
# stores in scope
oct_units=L[(L.Month=='2026-10-01')].groupby('Store').Units.sum()
st=DS.join(oct_units.rename('oct_units')).join(mp.set_index('sales_store')[['confidence']].rename(columns={'confidence':'mapconf'}),how='left')
tup_unconf=['TSPL-TUP']
active=st[(st.oct_units>0)&st.stock_store.notna()].copy()
for s in st.index.difference(active.index): excl.append((f'Store not in diagnosis: {s} (no Oct sales or no stock mapping)',0,st.loc[s,'units_total']))
s2k=dict(zip(active.stock_store,active.index))
nostore=set(K['OWNER SITE'])-set(s2k); 
ex=K[K['OWNER SITE'].isin(nostore)]; excl.append((f'Stock rows of {len(nostore)} stock stores with no sales store (new/unmapped)',len(ex),ex.q.sum()))
K=K[K['OWNER SITE'].isin(s2k)].copy(); K['Store']=K['OWNER SITE'].map(s2k)
active['first_day']=active.first_bill_date.where(active.first_bill_date>WIN_START,WIN_START)
active['weeks_obs']=((WIN_END-active.first_day).dt.days+1)/7
active['young_store']=active.weeks_obs<4
# ---------------- pair table ----------------
w=L[(L.Month.isin(pd.to_datetime(WIN)))&(L.Store.isin(active.index))]
sales=w.pivot_table(index=['Store','SKU'],columns='Month',values='Units',aggfunc='sum',fill_value=0)
sales.columns=['s_aug','s_sep','s_oct']; sales=sales.reset_index()
ever=L[(L.Units>0)&L.Store.isin(active.index)].groupby(['Store','SKU']).size().rename('ever').reset_index()
sales=sales.merge(ever,on=['Store','SKU'],how='outer').fillna({'s_aug':0,'s_sep':0,'s_oct':0,'ever':0})
stk=K.assign(kind=K['STOCK STATUS'].map({'Store':'on_hand','Transit':'in_transit'})).groupby(['Store','SKU','kind']).q.sum().unstack('kind',fill_value=0).reset_index()
for c in ['on_hand','in_transit']:
    if c not in stk.columns: stk[c]=0
T=sales.merge(stk,on=['Store','SKU'],how='outer').fillna({'s_aug':0,'s_sep':0,'s_oct':0,'ever':0,'on_hand':0,'in_transit':0})
T['ever']=T.ever>0
# attributes
T=T.join(DK[['Category','Style','Colour','Size']],on='SKU')
kk=K.drop_duplicates('SKU').set_index('SKU')
miss=T.Style.isna()
T.loc[miss,'Style']=T.loc[miss,'SKU'].map(kk.STYLE); T.loc[miss,'Colour']=T.loc[miss,'SKU'].map(kk.CCODE); T.loc[miss,'Size']=T.loc[miss,'SKU'].map(kk.SIZE)
s2c=DK[DK.Category!='UNKNOWN'].groupby('Style').Category.agg(lambda s:s.mode().iat[0])
T['Category']=T.Category.where(T.Category.notna()&(T.Category!='UNKNOWN'),T.Style.map(s2c)).fillna('Unmapped (stock only)')
T['stock_only_sku']=miss
T['s3m']=T.s_aug+T.s_sep+T.s_oct; T['months_sold']=(T[['s_aug','s_sep','s_oct']]>0).sum(axis=1)
T=T.join(active[['weeks_obs','young_store','mapconf']],on='Store')
T['weekly']=T.s3m/T.weeks_obs
T['keep']=np.where(T.s3m>0,np.ceil(T.weekly*KEEP_WEEKS),0)
def status(r):
    if r.s3m==0: return 'No sale' if r.on_hand>0 else 'Inactive'
    if r.on_hand==0: return 'Empty'
    if r.on_hand<r.keep: return 'Low'
    if r.on_hand<=EXTRA_MULT*r.keep: return 'OK'
    return 'Extra'
cond=[(T.s3m==0)&(T.on_hand>0),(T.s3m==0),(T.on_hand==0),(T.on_hand<T.keep),(T.on_hand<=EXTRA_MULT*T.keep)]
T['status']=np.select(cond,['No sale','Inactive','Empty','Low','OK'],'Extra')
T['weeks_cover']=np.where(T.weekly>0,T.on_hand/T.weekly,np.nan)
T['no_sale_type']=np.where(T.status=='No sale',np.where(T.ever,'sold earlier, not in last 3 months','never sold in this store'),'')
T['empty_but_in_transit']=(T.status=='Empty')&(T.in_transit>0)
# network liveness: stock in any active store or warehouse
W['a']=W['Total Available Quantity']; wh=W.groupby('base').a.sum()
net_stock=T.groupby('SKU').on_hand.sum(); T['live']=(T.SKU.map(net_stock)>0)|(T.SKU.map(wh).fillna(0)>0)
T=T[T.status!='Inactive'].copy()
T.to_parquet(O+'store_item_status.parquet'); 
T.drop(columns=['stock_only_sku']).to_csv(O+'store_item_status.csv.gz',index=False,compression='gzip')
print('pair rows',len(T)); print(T.status.value_counts())
# ---------------- broken sizes ----------------
def broken(T):
    net=T.groupby(['Style','Colour','Size','SKU']).s3m.sum().reset_index()
    net['sc_total']=net.groupby(['Style','Colour']).s3m.transform('sum'); net['share']=net.s3m/net.sc_total
    main=net[(net.share>=MAIN_SIZE_SHARE)&(net.sc_total>0)][['Style','Colour','Size','SKU','share']]
    sc=T.groupby(['Store','Style','Colour']).s3m.sum().reset_index(); sc=sc[sc.s3m>=BROKEN_MIN_SOLD]
    x=sc.merge(main,on=['Style','Colour']).merge(T[['Store','SKU','on_hand']],on=['Store','SKU'],how='left')
    x['on_hand']=x.on_hand.fillna(0); x['missing']=x.on_hand==0
    g=x.groupby(['Store','Style','Colour']).agg(sold_3m=('s3m','first'),main_sizes=('Size','count'),missing_main=('missing','sum'),
        missing_list=('Size',lambda s:''),).reset_index()
    ml=x[x.missing].groupby(['Store','Style','Colour']).Size.agg(lambda s:','.join(sorted(s))).rename('missing_sizes')
    g=g.drop(columns='missing_list').merge(ml,on=['Store','Style','Colour'],how='left'); g['broken']=g.missing_main>0
    return g,main
SZ,main=broken(T); SZ.to_csv(O+'size_check.csv',index=False)
print('style-colour x store selling:',len(SZ),' broken:',SZ.broken.sum(),round(SZ.broken.mean(),3))
# ---------------- heroes ----------------
def heroes(T):
    h=T.groupby(['Style','Colour']).agg(sold_3m=('s3m','sum'),stock=('on_hand','sum'),selling_store_sku_pairs=('s3m',lambda s:(s>0).sum()),Category=('Category','first')).reset_index()
    h['sell_through']=h.sold_3m/(h.sold_3m+h.stock).replace(0,np.nan)
    e=h[h.sold_3m>=HERO_MIN_UNITS]
    u80,u50,u25=e.sold_3m.quantile([.8,.5,.25]); s80,s60,s25=e.sell_through.quantile([.8,.6,.25])
    h['class']='Not enough volume'
    m=h.sold_3m>=HERO_MIN_UNITS
    h.loc[m,'class']='Regular'
    h.loc[m&(h.sold_3m<=u50)&(h.sell_through<=s25),'class']='Slow'
    h.loc[m&(h.sold_3m<u80)&(h.sell_through>=s80),'class']='Potential hero'
    h.loc[m&(h.sold_3m>=u80)&(h.sell_through>=s60),'class']='Hero'
    return h.sort_values('sold_3m',ascending=False),dict(u80=u80,u50=u50,u25=u25,s80=s80,s60=s60,s25=s25)
H,thr=heroes(T); H.to_csv(O+'style_colour_class.csv',index=False); print(H['class'].value_counts()); print(thr)
# ---------------- summaries ----------------
sel=T[T.s3m>0]
def headline(T,SZ):
    s=T[T.s3m>0]; n=len(s)
    return dict(selling_items=n,empty_pct=round(100*(s.status=='Empty').mean(),1),low_pct=round(100*(s.status=='Low').mean(),1),
      ok_pct=round(100*(s.status=='OK').mean(),1),extra_pct=round(100*(s.status=='Extra').mean(),1),
      broken_pct=round(100*SZ.broken.mean(),1) if len(SZ) else np.nan,
      units_at_risk_per_week=round(s[s.status=='Empty'].weekly.sum()),
      excess_units=round((s[s.status=='Extra'].on_hand-s[s.status=='Extra'].keep).sum()),
      dead_stock_units=int(T[T.s3m==0].on_hand.sum()))
rows={'Base (all active stores, all items)':headline(T,SZ)}
reg=T[(T.months_sold>=2)|(T.s3m==0)]; rows['Only regular sellers (sold in >=2 of Aug/Sep/Oct)']=headline(reg,broken(reg)[0])
lv=T[T.live]; rows['Only items still live (stock in a store or warehouse)']=headline(lv,broken(lv)[0])
est=T[~T.young_store&(T.weeks_obs>=13)]; rows['Only stores open the whole Aug-Oct window']=headline(est,broken(est)[0])
nt=T[~T.Store.isin(tup_unconf)]; rows['Without TSPL-TUP (stock mapping unconfirmed)']=headline(nt,broken(nt)[0])
Hs,_=heroes(est); mm=H.merge(Hs,on=['Style','Colour'],suffixes=('','_est'))
hero_overlap=len(mm[(mm['class']=='Hero')&(mm.class_est=='Hero')])/max(1,(mm['class']=='Hero').sum())
ST=pd.DataFrame(rows).T; ST['hero_count']=[ (H['class']=='Hero').sum() if i==0 else np.nan for i in range(len(ST))]
ST.to_csv(O+'stress_tests.csv'); print(ST.T); print('hero overlap, established-stores-only recompute:',round(hero_overlap,3))
# store summary
sv=T[T.s3m>0].groupby('Store').status.value_counts().unstack(fill_value=0)
for c in ['Empty','Low','OK','Extra']:
    if c not in sv: sv[c]=0
sv['selling_items']=sv[['Empty','Low','OK','Extra']].sum(axis=1)
sv['empty_pct']=(100*sv.Empty/sv.selling_items).round(1)
bs=SZ.groupby('Store').broken.agg(['sum','size']); sv['broken_sizes_pct']=(100*bs['sum']/bs['size']).round(1)
g=T.groupby('Store'); sv['risk_units_per_week']=T[T.status=='Empty'].groupby('Store').weekly.sum().round(0)
sv['excess_units']=T[T.status=='Extra'].assign(x=lambda d:d.on_hand-d.keep).groupby('Store').x.sum()
sv['dead_stock_units']=T[T.s3m==0].groupby('Store').on_hand.sum(); sv['no_sale_stock_pct']=(100*sv.dead_stock_units/g.on_hand.sum()).round(1)
sv['units_3m']=g.s3m.sum(); sv['on_hand']=g.on_hand.sum(); sv['weeks_obs']=active.weeks_obs.round(1); sv['young_store']=active.young_store
sv['stock_map_unconfirmed']=sv.index.isin(tup_unconf)
sv.fillna(0).to_csv(O+'store_summary.csv')
# cost of gaps by category and total
def gaps(d):
    s=d[d.s3m>0]
    return pd.Series({'selling_items':len(s),'empty_items':(s.status=='Empty').sum(),'units_at_risk_per_week':s[s.status=='Empty'].weekly.sum(),
      'extra_items':(s.status=='Extra').sum(),'excess_units_above_keep':(s[s.status=='Extra'].on_hand-s[s.status=='Extra'].keep).sum(),
      'no_sale_3m_stock_units':d[d.s3m==0].on_hand.sum(),'on_hand_total':d.on_hand.sum(),'in_transit_total':d.in_transit.sum()})
cg=T.groupby('Category').apply(gaps).round(0).sort_values('units_at_risk_per_week',ascending=False); cg.loc['TOTAL']=gaps(T).round(0)
cg.to_csv(O+'cost_of_gaps_by_category.csv'); print(cg.head(12))
pd.DataFrame(excl,columns=['what','rows','units']).to_csv(O+'exclusions_phase2.csv',index=False)
print('no_sale split'); print(T[T.status=='No sale'].groupby('no_sale_type').on_hand.agg(['size','sum']))
print('empty with transit',T.empty_but_in_transit.sum(),'of',(T.status=='Empty').sum())
print('stores in diagnosis',len(active),' young (<4 weeks)',active.young_store.sum())
