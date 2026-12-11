"""Phase 1b: compare master vs Store SKU vs Store Combinations vs Bill x SKU vs Network Trend."""
import pandas as pd, numpy as np, glob, re
pd.set_option('display.width',250,'display.max_columns',100,'display.max_rows',300)
P='data_clean/parquet/'
M=pd.read_parquet(P+'EBO_SKU_x_Store_x_Month_Sold_and_Never_Sold_Master_data___SKU_x_Store_x_Month.parquet')
MC=[c for c in M.columns if re.fullmatch(r'[A-Z][a-z]{2} 20\d\d',c)]
ms=M[M.Status=='Sold'].copy()
def num(d): 
    d=d.copy(); d[MC]=d[MC].apply(pd.to_numeric,errors='coerce'); return d
for nm,f in [('Store SKU','TechnoSport_Store_SKU__Store_SKU'),('Store Combinations','TechnoSport_Store_Combinations__Store_Combinations')]:
    S=num(pd.read_parquet(P+f+'.parquet')).rename(columns={'SKU ID':'SKU'})
    print('\n=====',nm,S.shape,'| total units',S[MC].sum().sum(),'| null month cells',S[MC].isna().sum().sum())
    print(' dup (Store,SKU):',S.duplicated(['Store','SKU']).sum())
    j=ms.merge(S,on=['Store','SKU'],how='outer',suffixes=('_m','_s'),indicator=True)
    print(' key match:',j._merge.value_counts().to_dict())
    b=j[j._merge=='both']
    diff=sum((b[c+'_m']-b[c+'_s']).abs().gt(1e-9).sum() for c in MC)
    print(' month cells differing among matched rows:',diff)
    for c in ['Category','Style','Colour','Size']:
        print(f'  {c} differs:',(b[c+'_m'].fillna('')!=b[c+'_s'].fillna('')).sum())
    extra=[c for c in S.columns if c not in MC+['Store','SKU','Category','Style','Description','Colour','Size']]
    print(' extra columns beyond master:',extra[:60])
    if nm=='Store SKU': SS=S
# NOT IN MASTER location
for c in ['Category','Style','Colour','Size','Description']:
    print('NOT IN MASTER in master col',c,':',(M[c]=='NOT IN MASTER').sum(), '| in StoreSKU:',(SS[c]=='NOT IN MASTER').sum())
nim=M[(M.Category=='NOT IN MASTER')]; print('NIM rows',len(nim),'units',nim['Total units'].sum()); print(nim[['SKU','Description','Store','Style','Colour','Size','Total units']].head(5))
print('Rows where any of Category/Style/Colour/Size/Desc == NOT IN MASTER:',(M[['Category','Style','Colour','Size','Description']]=='NOT IN MASTER').any(axis=1).sum())
print('Never-sold rows w NOT IN MASTER description:',((M.Status=='Never sold')&(M.Description=='NOT IN MASTER')).sum())
# Network trend
T=pd.read_parquet(P+'TechnoSport_Network_Trend__Network_Trend.parquet')
t=T.set_index('Month')['Total Units Sold']; mt=ms[MC].sum()
print('\nNetwork Trend vs master monthly diff max:',(t.reindex(MC)-mt).abs().max())
# Bill x SKU
bl=[]
for f in sorted(glob.glob(P+'Copy_of_EBO_Bill*__*.parquet')):
    mon=f.split('__')[-1][:-8].replace('_',' ')
    if mon=='Notes': print('\nBill NOTES sheet:'); print(pd.read_parquet(f).to_string()); continue
    d=pd.read_parquet(f); d['sheet']=mon; bl.append(d)
B=pd.concat(bl,ignore_index=True)
B['Units']=pd.to_numeric(B.Units,errors='coerce'); B['Bill Date']=pd.to_datetime(B['Bill Date'],errors='coerce')
print('\nBill rows',len(B),'units',B.Units.sum(),'| null date',B['Bill Date'].isna().sum(),'| null units',B.Units.isna().sum(),'| neg units',(B.Units<0).sum(),'| zero',(B.Units==0).sum())
B['ym']=B['Bill Date'].dt.strftime('%b %Y')
print('sheet name != date month:',(B.ym!=B.sheet).sum())
bm=B.groupby('sheet').Units.sum().reindex(MC)
cmp=pd.DataFrame({'master':mt,'bill':bm,'diff':bm-mt}); print(cmp.round(1))
print('Bill date range',B['Bill Date'].min(),B['Bill Date'].max(),'| stores',B.Store.nunique(),'| dup full rows',B.duplicated().sum())
B.to_parquet('data_clean/bill_lines.parquet')
# per store-month, per store-SKU-month
sm_m=ms.melt(id_vars=['Store','SKU'],value_vars=MC,var_name='sheet',value_name='u'); sm_m=sm_m[sm_m.u!=0]
g_b=B.groupby(['Store','SKU','sheet']).Units.sum().reset_index()
jj=sm_m.merge(g_b,on=['Store','SKU','sheet'],how='outer',indicator=True)
print('\nstore-SKU-month cells: ',jj._merge.value_counts().to_dict())
bo=jj[jj._merge=='both']; print(' equal values:',(abs(bo.u-bo.Units)<1e-9).sum(),' differ:',(abs(bo.u-bo.Units)>=1e-9).sum())
print(' units only in master:',jj[jj._merge=='left_only'].u.sum(),' only in bill:',jj[jj._merge=='right_only'].Units.sum())
print(' diff units sum in matched:',(bo.Units-bo.u).sum())
print('Stores only in bill:',sorted(set(B.Store)-set(ms.Store)),'| only in master:',sorted(set(ms.Store)-set(B.Store)))
print('Bill negative rows (returns?)'); print(B[B.Units<0].groupby('sheet').Units.agg(['size','sum']))
