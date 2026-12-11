"""Phase 6c: reads filled lost-sales logs (xlsx or csv), validates them, and writes the 'demand not met' table that the forecast uses.
usage: python -I pipeline/14_lost_sales_ingest.py <file_or_folder> [more files...]
Outputs (outputs/phase6/): demand_not_met_by_store_sku_month.csv, demand_not_met_by_store_stylecolour_month.csv, lost_sales_rejected_rows.csv, lost_sales_log_coverage.csv"""
import sys, glob, os, numpy as np, pandas as pd
O='outputs/phase6/'
COLS={'Date':'date','Store':'store','Category':'category','Style':'style','Colour':'colour','Size':'size','SKU (optional)':'sku','Units asked':'units','Reason not available':'reason','Substitute sold?':'substitute'}
def read(paths):
    fs=[]
    for p in paths: fs+= glob.glob(os.path.join(p,'*.xlsx'))+glob.glob(os.path.join(p,'*.csv')) if os.path.isdir(p) else [p]
    out=[]
    for f in fs:
        d=pd.read_excel(f,sheet_name='Log',header=0,dtype=str) if f.endswith('.xlsx') else pd.read_csv(f,dtype=str)
        d=d.iloc[1:] if d.shape[0] and str(d.iloc[0,0]).lower().startswith('date the customer') else d   # drop the hint row of the template
        d=d.rename(columns=COLS)[list(COLS.values())].dropna(how='all'); d['file']=os.path.basename(f); out.append(d)
    return pd.concat(out,ignore_index=True) if out else pd.DataFrame(columns=list(COLS.values())+['file'])
def main(paths):
    L=read(paths); D=pd.read_parquet('data_clean/dim_sku.parquet'); stores=set(pd.read_parquet('data_clean/dim_store.parquet').index.astype(str))
    L['date']=pd.to_datetime(L.date,errors='coerce',dayfirst=True); L['units']=pd.to_numeric(L.units,errors='coerce')
    key=D.dropna(subset=['Style','Colour','Size']).assign(k=lambda x:x.Style+'|'+x.Colour+'|'+x.Size).drop_duplicates('k').set_index('k').SKU
    L['k']=L['style'].fillna('')+'|'+L.colour.fillna('')+'|'+L['size'].fillna('')
    known=set(D.SKU); L['sku_final']=np.where(L.sku.notna(),L.sku,L.k.map(key)); L.loc[~L.sku_final.isin(known),'sku_final']=np.nan
    bad=pd.Series('',index=L.index)
    for cond,msg in [(L.date.isna(),'date missing or not a date'),(~L.store.isin(stores),'store not in the store list'),(L.units.isna()|(L.units<1),'units asked must be a whole number >= 1'),
                     (L.reason.isna(),'reason missing'),(L.substitute.isna(),'substitute answer missing'),(L.sku_final.isna(),'SKU not found in the item master, or style/colour/size not found (fill a valid SKU or Style+Colour+Size)')]:
        bad=bad.where(~cond,bad+msg+'; ')
    ok=L[bad==''].copy(); rej=L[bad!=''].assign(problem=bad[bad!='']); rej.to_csv(O+'lost_sales_rejected_rows.csv',index=False)
    ok['month']=ok.date.values.astype('datetime64[M]'); subbed=ok.substitute.str.startswith('Yes')
    ok['units_gross']=ok.units; ok['units_lost_net']=np.where(subbed,0.0,ok.units)   # net = customer left without buying anything
    g=['store','sku_final','month']; a=ok.groupby(g).agg(units_asked=('units_gross','sum'),units_lost_net=('units_lost_net','sum'),entries=('units','size')).reset_index().rename(columns={'sku_final':'SKU','store':'Store','month':'Month'})
    a.to_csv(O+'demand_not_met_by_store_sku_month.csv',index=False)
    ok['style_colour']=ok['style']+'|'+ok['colour']
    b=ok.groupby(['store','style_colour','month']).agg(units_asked=('units_gross','sum'),units_lost_net=('units_lost_net','sum'),entries=('units','size')).reset_index(); b.to_csv(O+'demand_not_met_by_store_stylecolour_month.csv',index=False)
    # log coverage: months in which each store logged anything (a store with no entries is 'log not active', NOT 'no lost sales')
    cov=ok.groupby(['store','month']).size().rename('entries').reset_index(); cov.to_csv(O+'lost_sales_log_coverage.csv',index=False)
    print(f'{len(L)} rows read: {len(ok)} accepted, {len(rej)} rejected -> {O}lost_sales_rejected_rows.csv'); print(a.head(10).to_string())
if __name__=='__main__': main(sys.argv[1:])
