# TechnoSport: supply and demand planning (case prototype)

Python calculates everything; the dashboard only displays precomputed result files. Units only (no price data).
Sales data end Oct 2026, stock is the 27 Nov 2026 snapshot, forecasts are estimates.

## Re-run the pipeline (Python 3.12)
Quick way: `bash run_pipeline.sh` (all steps), `--dry-run` to list them, `--from N` to resume, `--skip-clean`, `--publish` to push and deploy after a good run. The manual steps are below; scripts 18-22 (store plan, festival correction, demand forecast and restock exports) are run by the script but are not listed in the block below.
```
pip install pandas pyarrow openpyxl xgboost lightgbm scikit-learn scipy
python -I -W ignore pipeline/01_inventory.py        # xlsx -> parquet + inventory (about 17 min)
python -I -W ignore pipeline/02_compare_sources.py  # reconcile master, Store SKU, bill file, summaries
python -I -W ignore pipeline/03_store_mapping.py    # sales store names -> stock store names
python -I -W ignore pipeline/04_canonical.py        # canonical long table, dim tables, repairs
python -I -W ignore pipeline/05_diagnosis.py        # Phase 2: status, broken sizes, heroes, cost of gaps
python -I -W ignore pipeline/06_forecast_backtest.py    # Phase 3: base model + backtest + season numbers
python -I -W ignore pipeline/07_forecast_extended.py    # Phase 3b: model incl. items new to a store
python -I -W ignore pipeline/08_alloc_backtest.py       # Phase 4a: allocation methods on held-out months
python -I -W ignore pipeline/09_restock_plan.py         # Phase 4b: December restock plan
python -I -W ignore pipeline/10_export_dashboard.py     # Phase 5: JSON result files for the dashboard
python -I -W ignore pipeline/11_glossary.py             # glossary (GLOSSARY.md + dashboard page)
python -I -W ignore pipeline/12_phase6_kpis_pilot.py    # Phase 6: KPI baselines, matched-pair pilot design
python -I -W ignore pipeline/13_lost_sales_template.py  # Phase 6: lost-sales log template
python -I -W ignore pipeline/15_kpi_sheet.py            # Phase 6: KPI sheet
python -I -W ignore pipeline/16_process_svg.py          # Phase 6: current-state process map
python -I -W ignore pipeline/17_export_phase6.py        # Phase 6: files for the dashboard 'Case extras' page
# once stores return filled logs: python -I pipeline/14_lost_sales_ingest.py <file or folder>
```
Raw files live in `data_raw/` (copies; originals are never edited). Settings (keep window, thresholds) are at the top of each script.

Live dashboard: https://technosport-dashboard.vercel.app

## Dashboard (Next.js + Plotly, static export)
```
cd dashboard
npm install
npm run dev        # http://localhost:3100
npm run build      # static site in dashboard/out (this is what Vercel serves)
```
The site reads only `dashboard/public/data/*.json`, written by `pipeline/10_export_dashboard.py`.

## Public data note
This is real company data (store names, SKU volumes, stock). The repo and the site were published publicly at the owner's request. If that changes, take them down, or add a password, rename stores or aggregate first.

## Reports
`outputs/phase1` to `outputs/phase4`: `PHASE*_REPORT.md`, plus the decision log `outputs/phase1/source_decision_log.md`.
