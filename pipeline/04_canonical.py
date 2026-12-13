"""Phase 1d: build the canonical sales table from the master (the single sales source).
Repairs missing item attributes, labels every store x SKU x month cell, reconciles to other files.
Never edits the originals. Outputs go to data_clean/ and outputs/phase1/."""
import pandas as pd, numpy as np, re, glob
P='data_clean/parquet/'; O='outputs/phase1/'
M=pd.read_parquet(P+'EBO_SKU_x_Store_x_Month_Sold_and_Never_Sold_Master_data___SKU_x_Store_x_Month.parquet')
MC=[c for c in M.columns if re.fullmatch(r'[A-Z][a-z]{2} 20\d\d',c)]
MONTHS=pd.to_datetime(['1 '+c for c in MC],format='%d %b %Y'); MAP=dict(zip(MC,MONTHS))
excl=[]  # exclusion log
# 1. exclusions -------------------------------------------------------------------------
ns=M[M.Status!='Sold']
excl.append(('Never sold rows (no store, all zero)',len(ns),0.0,'Kept as item list only (never_sold_items.csv). They have no store, so they cannot be store x SKU history.'))
S=M[M.Status=='Sold'].copy()
# 2. attribute repair --------------------------------------------------------------------
import os
_SSF=P+'TechnoSport_Store_SKU__Store_SKU.parquet'   # optional: absent when the master was rebuilt from bills (00_rebuild_from_bills.py)
SS=pd.read_parquet(_SSF)[['SKU ID','Category','Style','Colour','Size','Description']] if os.path.exists(_SSF) else pd.DataFrame(columns=['SKU ID','Category','Style','Colour','Size','Description'],dtype=str)
SS=SS.drop_duplicates('SKU ID'); 
bad=S.Style.eq('NOT IN MASTER')|S.Category.eq('NOT IN MASTER')
fix={}
ss_ids=SS['SKU ID'].values
for sku in S.loc[bad,'SKU'].unique():
    hit=SS[SS['SKU ID'].str.startswith(sku)]
    hit=hit[hit['SKU ID'].str.len()-len(sku)<=4]
    if len(hit)>=1 and hit[['Category','Style','Colour','Size']].drop_duplicates().shape[0]==1: fix[sku]=hit.iloc[0]
S['attr_source']='master'
for col in ['Category','Style','Colour','Size','Description']:
    S[col+'_o']=S[col]
rep=S.SKU.isin(fix)&bad
for col in ['Category','Style','Colour','Size','Description']:
    S.loc[rep,col]=S.loc[rep,'SKU'].map(lambda k:fix[k][col])
S.loc[rep,'attr_source']='repaired from Store SKU file'
still=S.Style.eq('NOT IN MASTER')|S.Category.eq('NOT IN MASTER')
# last resort for style only: style token that appears in SKU and in description first word
def style_from_desc(r):
    t=str(r.Description).split()[0] if isinstance(r.Description,str) else ''
    return t if t and t in r.SKU else None
m2=S.Style.eq('NOT IN MASTER')&S.Description.notna()
S.loc[m2,'Style']=S[m2].apply(lambda r:style_from_desc(r) or 'NOT IN MASTER',axis=1)
S.loc[m2&~S.Style.eq('NOT IN MASTER'),'attr_source']=S.loc[m2&~S.Style.eq('NOT IN MASTER'),'attr_source'].replace('master','style parsed from description')
unres=S.Style.eq('NOT IN MASTER')|S.Category.eq('NOT IN MASTER')
print('attribute repairs: rows flagged',bad.sum(),'| repaired',(bad&~unres).sum(),'| unresolved',unres.sum(),'units',S[unres][MC].sum().sum())
S.loc[S.Category.eq('NOT IN MASTER'),'Category']='UNKNOWN'; S.loc[S.Style.eq('NOT IN MASTER'),'Style']='UNKNOWN'
S['attr_unresolved']=unres
# 3. store dimension (opening proxy from first bill date) ------------------------------
B=pd.read_parquet('data_clean/bill_lines.parquet')
bd=B.groupby('Store')['Bill Date'].agg(first_bill_date='min',last_bill_date='max',bill_days='nunique')
st=S.groupby('Store')[MC].sum()
st['first_sale_month']=st[MC].apply(lambda r:next((MAP[c] for c in MC if r[c]>0),pd.NaT),axis=1)
st['units_total']=st[MC].sum(axis=1)
dim_store=st[['first_sale_month','units_total']].join(bd)
dim_store['opening_is_proxy']='first sale date only; no real opening date in any file'
mp=pd.read_csv(O+'store_mapping.csv').set_index('sales_store')
dim_store=dim_store.join(mp[['stock_store','method','confidence']].rename(columns={'method':'map_method','confidence':'map_confidence'}))
dim_store.to_parquet('data_clean/dim_store.parquet'); dim_store.to_csv(O+'dim_store.csv')
# 4. long table with cell state -----------------------------------------------------------
keys=['Store','SKU']
L=S[keys+MC].melt(id_vars=keys,var_name='mlabel',value_name='Units'); L['Month']=L.mlabel.map(MAP); L=L.drop(columns='mlabel')
first_pair=L[L.Units>0].groupby(keys).Month.min().rename('pair_first_sale')
L=L.merge(first_pair,on=keys,how='left').merge(dim_store[['first_sale_month']].rename(columns={'first_sale_month':'store_first_sale'}),left_on='Store',right_index=True,how='left')
L['cell_state']=np.select([L.Units>0, L.Month<L.store_first_sale, L.Month<L.pair_first_sale],
                          ['sold','store_not_open_proxy','pre_first_sale_unknown'],'zero_after_first_sale')
L=L[['Store','SKU','Month','Units','cell_state']]
L['Store']=L.Store.astype('category'); L['SKU']=L.SKU.astype('category'); L['cell_state']=L.cell_state.astype('category')
L.to_parquet('data_clean/canonical_long.parquet',index=False)
cs=L.groupby('cell_state',observed=True).Units.agg(['size','sum']); print(cs)
excl.append(('Cells before store first sale (store assumed not open) - kept in table, flagged store_not_open_proxy',int(cs.loc['store_not_open_proxy','size']),0.0,'Excluded from model training/diagnosis; first sale is only a proxy for opening.'))
excl.append(('Cells open store, before this SKU first sold - flagged pre_first_sale_unknown',int(cs.loc['pre_first_sale_unknown','size']),0.0,'Unknown (not ranged / not yet delivered / no demand). Not treated as zero demand.'))
# dim_sku
dim=S.drop_duplicates('SKU')[['SKU','Description','Category','Style','Colour','Size','attr_source','attr_unresolved']]
dim.to_parquet('data_clean/dim_sku.parquet'); dim.to_csv(O+'dim_sku.csv',index=False)
ns[['SKU','Description','Category','Style','Colour','Size']].to_csv(O+'never_sold_items.csv',index=False)
# 5. reconciliations -----------------------------------------------------------------------
canon_total=S[MC].sum().sum(); rec=[('Canonical (master, Sold rows)','-',canon_total,0.0)]
if os.path.exists(P+'TechnoSport_Network_Trend__Network_Trend.parquet'):
    tr=pd.read_parquet(P+'TechnoSport_Network_Trend__Network_Trend.parquet'); rec.append(('Network Trend','Total Units Sold',tr['Total Units Sold'].sum(),tr['Total Units Sold'].sum()-canon_total))
rec.append(('Bill x SKU (2,222,030 bill lines)','Units',B.Units.sum(),B.Units.sum()-canon_total))
for nm,f in [('Store SKU','TechnoSport_Store_SKU__Store_SKU'),('Store Combinations','TechnoSport_Store_Combinations__Store_Combinations'),
             ('Store Style','TechnoSport_Store_Style__Store_Style'),('Store Colour','TechnoSport_Store_Colour__Store_Colour'),('Store Size','TechnoSport_Store_Size__Store_Size'),
             ('Network SKU','TechnoSport_Network_SKU__Network_SKU'),('Network Style','TechnoSport_Network_Style__Network_Style'),('Network Colour','TechnoSport_Network_Colour__Network_Colour'),('Network Size','TechnoSport_Network_Size__Network_Size')]:
    if not os.path.exists(P+f+'.parquet'): continue   # summary workbook not available
    d=pd.read_parquet(P+f+'.parquet'); cols=[c for c in MC if c in d.columns]
    t=d[cols].apply(pd.to_numeric,errors='coerce').sum().sum(); rec.append((nm,f'{len(cols)} month cols, {len(d)} rows',t,t-canon_total))
R=pd.DataFrame(rec,columns=['source','what','total_units','diff_vs_canonical']); R.to_csv(O+'reconciliation_totals.csv',index=False); print(R.to_string())
# store x month matrix + cell level bill diff
sm=S.groupby('Store')[MC].sum(); sm.to_csv(O+'store_by_month_units.csv')
g=B.groupby(['Store','SKU',B['Bill Date'].dt.to_period('M').dt.to_timestamp()]).Units.sum().rename('bill').reset_index().rename(columns={'Bill Date':'Month'})
j=L[L.Units>0].astype({'Store':str,'SKU':str}).merge(g.astype({'Store':str,'SKU':str}),on=['Store','SKU','Month'],how='outer')
dd=j[(j.Units.fillna(0)-j.bill.fillna(0)).abs()>1e-9]; dd.to_csv(O+'master_vs_bill_cell_differences.csv',index=False); print('cell diffs vs bill:\n',dd)
fr=L[(L.Units%1)!=0]; print('fractional cells:\n',fr)
pd.DataFrame(excl,columns=['what','rows_or_cells','units_lost','treatment']).to_csv(O+'exclusion_log.csv',index=False)
# anomalies: store concentration
tot=sm.sum(axis=1).sort_values(ascending=False); print('top store share',(tot.head(3)/tot.sum()).round(3).to_dict())
print(sm.loc['TSPL SARATH CITY MALL'].astype(int).to_dict())
