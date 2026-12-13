"""Phase 11 (accuracy work): rebuild the inputs the pipeline needs when the original EBO SKU x Store x Month master,
the Store SKU file, the summary workbooks and the warehouse sheet are NOT available.

Why this is allowed: Phase 1 found that the bill-level file matches the master on 1,127,214 of 1,127,216 store x SKU x month cells
(the two differences are 1 unit). So the monthly master can be rebuilt by adding up bill lines per store, SKU and month.

Sources used (all already in this project, nothing new downloaded):
  - data_clean/parquet/Copy_of_EBO_Bill_*  (from 01_inventory.py on the bill workbook)       -> monthly sales, bill_lines.parquet
  - dashboard/public/data/skus.json       (written by Sandeep's run from the real master)   -> Category, Style, Colour, Size per SKU, warehouse units
  - dashboard/public/data/sh_index.json   (style descriptions)                               -> Description
Run AFTER 01_inventory.py and INSTEAD of 02_compare_sources.py. Then run 03, 04, 05 as usual.
Limits: row order of the rebuilt master is Store, SKU (the original order is unknown), so random sampling in the model
will not be bit-identical to Sandeep's run. Never-sold rows (Store '-') are not in the bill file and are not rebuilt."""
import glob, json, os, numpy as np, pandas as pd
P = 'data_clean/parquet/'; DD = 'dashboard/public/data/'
MASTER = P + 'EBO_SKU_x_Store_x_Month_Sold_and_Never_Sold_Master_data___SKU_x_Store_x_Month.parquet'
MONTHS = pd.date_range('2025-04-01', '2026-10-01', freq='MS'); MC = [f'{m:%b %Y}' for m in MONTHS]

# 1. bill lines (same cleaning as 02_compare_sources.py)
bl = []
for f in sorted(glob.glob(P + 'Copy_of_EBO_Bill*__*.parquet')):
    mon = f.split('__')[-1][:-8].replace('_', ' ')
    if mon == 'Notes': continue
    d = pd.read_parquet(f); d['sheet'] = mon; bl.append(d)
B = pd.concat(bl, ignore_index=True)
B['Units'] = pd.to_numeric(B.Units, errors='coerce'); B['Bill Date'] = pd.to_datetime(B['Bill Date'], errors='coerce')
B['Store'] = B.Store.astype(str).str.strip(); B['SKU'] = B.SKU.astype(str).str.strip()
print('bill rows', len(B), 'units', round(B.Units.sum(), 1), '| null date', B['Bill Date'].isna().sum(), '| null units', B.Units.isna().sum())
B.to_parquet('data_clean/bill_lines.parquet')

# 2. monthly master (Sold rows only), wide, same column names as the original
B['m'] = B['Bill Date'].dt.strftime('%b %Y')
W = B.pivot_table(index=['Store', 'SKU'], columns='m', values='Units', aggfunc='sum', fill_value=0).reindex(columns=MC, fill_value=0)
W = W.reset_index().sort_values(['Store', 'SKU']).reset_index(drop=True)
W['Total units'] = W[MC].sum(1); W['Status'] = 'Sold'

# 3. item attributes from the dashboard's SKU file (built from the real master by Sandeep's run)
sk = json.load(open(DD + 'skus.json')); K = pd.DataFrame(sk['rows'], columns=sk['cols']); K['Category'] = K.cat.map(lambda i: sk['cats'][i])
desc = json.load(open(DD + 'sh_index.json'))['desc']
K['Description'] = K.Style.map(desc)
W = W.merge(K[['SKU', 'Category', 'Style', 'Colour', 'Size', 'Description']], on='SKU', how='left')
miss = W.Category.isna()
print('store x SKU rows', len(W), '| SKUs', W.SKU.nunique(), '| stores', W.Store.nunique(), '| rows without attributes', int(miss.sum()), 'units', round(W.loc[miss, 'Total units'].sum(), 1))
W.loc[miss, 'Category'] = 'NOT IN MASTER'; W.loc[miss, 'Style'] = 'NOT IN MASTER'
W['Store'] = W.Store.astype(object); W['SKU'] = W.SKU.astype(object)
W.to_parquet(MASTER, index=False)
print('monthly totals:', W[MC].sum().round(0).astype(int).to_dict())
print('master total', round(W['Total units'].sum(), 1), '(Phase 1 original: 2,251,762.1)')

# 4. warehouse stand-in: available units per base SKU, as exported by Sandeep's run (only feeds the 'live' flag in 05)
if not os.path.exists('data_clean/warehouse_clean.parquet'):
    wh = K[['SKU', 'wh']].rename(columns={'SKU': 'base', 'wh': 'Total Available Quantity'})
    wh['Total Available Quantity'] = wh['Total Available Quantity'].fillna(0)
    wh.to_parquet('data_clean/warehouse_clean.parquet', index=False)
    print('warehouse stand-in written from skus.json: units', round(wh['Total Available Quantity'].sum()))
