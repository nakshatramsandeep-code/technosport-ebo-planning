# How to run the TechnoSport system on new data

Short version of the full process. Run every command from this folder (`TechnoSport_Project`), not from a subfolder.

## 1. One-time setup
- Python 3.12 and Node.js installed. Git Bash (comes with Git for Windows) to run the script.
- Install the Python packages:
  ```
  pip install pandas numpy scipy pyarrow openpyxl xgboost lightgbm scikit-learn
  ```
- Install the dashboard packages (once, from the `dashboard` folder): `npm install`

## 2. Put the new files in `data_raw/`
Replace the old files, and keep a copy of the old ones first.

| Folder | File |
|---|---|
| `data_raw/sales/` | EBO SKU x Store x Month master, the Bill x SKU file, Store SKU, Store Combinations |
| `data_raw/stock/` | EBO stock report |
| `data_raw/warehouse/` | warehouse stock sheet |
| `data_raw/item_master/` | SKU master |
| `data_raw/summaries/` | Network and Store Style / Colour / Size / Trend workbooks |

The new files must have the same columns and layout as the current ones.

## 3. Check the dates in the scripts
These are written into the code and do not update themselves:
- sales end month (Oct 2026) and the Aug to Oct windows
- stock date (27 Nov 2026)
- restock window (1 to 21 Dec 2026)

Search `pipeline/` for them and change them for the new month.

## 4. Run the pipeline
```
bash run_pipeline.sh
```
- `--dry-run` lists the steps without running them.
- `--from 5` restarts at step 5 (the script tells you this command if a step fails).
- `--skip-clean` skips the four data-cleaning steps (step 1 alone takes about 17 minutes).

The ML forecast steps (13 to 15) are the slow part, about 35 minutes together. The Demand forecast tab is now built from the ML forecast (steps 13 to 16); the older formula scripts 20 and 21 are no longer part of the run. Step 18 builds the role and stock-health files for the dashboard from the forecast, the stock and the restock plan, so it must come after steps 15 and 17. Step 19 adds up those store files for the All stores view, so it must come after step 18. The dashboard is now one page: the store dropdown at the top right, with All stores as the network view.

Results go to `outputs/`, trained models to `models/`, dashboard files to `dashboard/public/data/`. A log is saved in `logs/`.

## 5. Check the results before publishing
- Step 2 and 4 output: the master total matches the other files; new stores are matched to stock names (`outputs/phase1/store_mapping.csv`).
- Open the dashboard locally (from the `dashboard` folder): `npm run dev`, then http://localhost:3100. Compare the Restock page totals with `outputs/phase4/PHASE4_REPORT.md`.

## 6. Publish
Only after the check. Either let the script do it:
```
bash run_pipeline.sh --from 21 --publish
```
or by hand: `git add -A`, `git commit -m "Refresh"`, `git push`, then `vercel deploy --prod --yes` from the `dashboard` folder.
The live site is https://technosport-dashboard.vercel.app. Anyone with the link can see the result files.

## Known gaps
- `data_clean/warehouse_clean.parquet` is not built by any script yet. It must already exist, or step 9 fails.
- Not yet tested end to end on different data.
- Targets, thresholds and the festival and season numbers are proposals, not agreed values.

## Without the original sales master (Phase 11)
If only the bill file and the stock report are available: run `01_inventory.py`, then `00_rebuild_from_bills.py` (instead of step 2), then 03, 04, 05, 18, `29_prep_reference.py`, then `30_accuracy_backtest.py`, `31_accuracy_select.py`, `33_final_forecast.py`, `27_roles_health.py`, `28_network_roles.py`.
Stop the local dashboard (`npm run dev`) while 27 writes its files: on Windows the dev server's file watcher can block the writes.
`33_final_forecast.py` replaces `25_fullmonth_final.py` as the forecast the dashboard uses. Results and before/after accuracy: `outputs/phase11/PHASE11_REPORT.md`.
