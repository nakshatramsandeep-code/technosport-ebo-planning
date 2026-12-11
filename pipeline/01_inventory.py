"""Phase 1a: read every workbook ONCE (read-only), save each sheet as Parquet (all columns as text,
no cleaning) and record sheet/row/column inventory. Originals are never modified."""
import glob, os, json, re, time
import openpyxl, pandas as pd

OUT = 'data_clean/parquet'
inv = []
files = sorted(glob.glob('data_raw/**/*.xlsx', recursive=True))
# smallest first so we see results early
files.sort(key=os.path.getsize)
for f in files:
    t = time.time()
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True)
        data = list(rows)
        if not data:
            inv.append(dict(file=os.path.basename(f), sheet=ws.title, rows=0, cols=0)); continue
        # find header row = first row with >=3 non-null cells
        h = next((i for i, r in enumerate(data[:15]) if sum(c is not None for c in r) >= 3), 0)
        hdr = [str(c) if c is not None else f'col{j}' for j, c in enumerate(data[h])]
        df = pd.DataFrame(data[h + 1:], columns=hdr)
        df = df.dropna(how='all')
        name = re.sub(r'[^A-Za-z0-9]+', '_', os.path.splitext(os.path.basename(f))[0]) + '__' + re.sub(r'[^A-Za-z0-9]+', '_', ws.title)
        # mixed types -> keep numbers as numbers where possible, else str
        for c in df.columns:
            if df[c].map(type).nunique() > 1:
                df[c] = df[c].astype(str).where(df[c].notna())
        df.to_parquet(f'{OUT}/{name}.parquet')
        inv.append(dict(file=os.path.basename(f), sheet=ws.title, header_row=h + 1, rows=len(df), cols=len(df.columns),
                        columns=list(df.columns)[:40], parquet=name))
        print(f'{os.path.basename(f)} | {ws.title} | header row {h+1} | {len(df)} rows x {len(df.columns)} cols | {time.time()-t:.0f}s', flush=True)
    wb.close()
json.dump(inv, open('outputs/phase1/inventory.json', 'w'), indent=1, default=str)
print('DONE')
