#!/usr/bin/env bash
# Runs the TechnoSport pipeline end to end: raw sheets -> clean data -> model -> restock plan -> dashboard files.
#
# Usage (from anywhere; the script moves to its own folder first):
#   bash run_pipeline.sh                  run every step
#   bash run_pipeline.sh --dry-run        list the steps, run nothing
#   bash run_pipeline.sh --from 5         start at step 5 (e.g. after a failure)
#   bash run_pipeline.sh --skip-clean     skip steps 1-4 (data cleaning) when only the model needs a rerun
#   bash run_pipeline.sh --publish        after a good run: git commit + push, then deploy to Vercel
#
# Put the new files in data_raw/ first. Details and caveats: see README.md ("Re-run the pipeline").
# Dates (sales end Oct 2026, stock 27 Nov, Dec 1-21 window) are written inside the scripts: update them for a new month.
# NOTE: data_clean/warehouse_clean.parquet is NOT built by any script yet; it must already exist.

set -u
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1

PY=python; command -v python >/dev/null 2>&1 || PY=python3
FROM=1; DRY=0; PUBLISH=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --publish) PUBLISH=1 ;;
    --skip-clean) FROM=5 ;;
    --from) shift; FROM="${1:-1}" ;;
    -h|--help) sed -n 2,13p "$0"; exit 0 ;;
    *) echo "Unknown option: $1 (try --help)"; exit 2 ;;
  esac
  shift
done

# step number | script | what it does   (order matters: 10 before 22, 21 before 20)
STEPS=(
"1|01_inventory.py|Read every workbook into parquet (slow, about 17 min)"
"2|02_compare_sources.py|Reconcile master vs other sales files"
"3|03_store_mapping.py|Match sales store names to stock store names"
"4|04_canonical.py|Build the canonical sales table"
"5|05_diagnosis.py|Diagnosis: status, broken sizes, heroes"
"6|06_forecast_backtest.py|XGBoost model and backtest"
"7|07_forecast_extended.py|Extended model (items new to a store)"
"8|08_alloc_backtest.py|Compare allocation methods"
"9|09_restock_plan.py|December restock plan"
"10|10_export_dashboard.py|Dashboard result files"
"11|18_store_method.py|Store plan from the method document"
"12|19_export_store_plan.py|Export store plan to the dashboard"
"13|23_fullmonth_backtest.py|Full-month ML back-test vs actual Aug-Oct (slow, about 30 min)"
"14|24_fullmonth_eval.py|Score the back-test against actual sales"
"15|25_fullmonth_final.py|December full-month ML forecast (Sandeep's model; replaced in step 18 by the improved one)"
"16|30_accuracy_backtest.py|Accuracy work: train/tune/test back-test of model variants (May-Jun tune, Jul-Oct test)"
"17|31_accuracy_select.py|Accuracy work: choose the set-up per store cohort on the tune months, score on the test months"
"18|33_final_forecast.py|Improved December forecast (same output file as step 15)"
"19|26_export_forecast_ml.py|Export Demand forecast tab files (ML) and accuracy file"
"20|22_export_restock_by_store.py|Export Restock tab files"
"21|27_roles_health.py|Roles (Core/Opportunity/Review) and stock health for the Stores tab"
"22|28_network_roles.py|Network role files for the All stores view (options and SKUs, all stores)"
"23|11_glossary.py|Glossary file"
)

mkdir -p logs; LOG="logs/run_$(date +%Y%m%d_%H%M%S).txt"
echo "TechnoSport pipeline | starting at step $FROM | log: $LOG"
[ "$DRY" = 1 ] && echo "(dry run: nothing will be executed)"
[ -f data_clean/warehouse_clean.parquet ] || echo "WARNING: data_clean/warehouse_clean.parquet is missing; step 9 will fail."
T0=$(date +%s)

for s in "${STEPS[@]}"; do
  IFS='|' read -r n script desc <<< "$s"
  [ "$n" -lt "$FROM" ] && continue
  printf '\n[%s/%s] %s: %s\n' "$n" "${#STEPS[@]}" "$script" "$desc"
  [ "$DRY" = 1 ] && continue
  t=$(date +%s)
  if "$PY" -I -W ignore "pipeline/$script" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" -ne 0 ]; then
    echo; echo "FAILED at step $n ($script). Fix it, then rerun with: bash run_pipeline.sh --from $n"
    exit 1
  fi
  echo "   done in $(( $(date +%s) - t ))s"
done

[ "$DRY" = 1 ] && exit 0
echo; echo "All steps finished in $(( $(date +%s) - T0 ))s. Check the totals on the Restock page before publishing."

if [ "$PUBLISH" = 1 ]; then
  echo "Publishing: git commit + push, then Vercel deploy"
  git add -A && git commit -m "Refresh with new data" && git push || { echo "git step failed"; exit 1; }
  (cd dashboard && vercel deploy --prod --yes) || { echo "Vercel deploy failed"; exit 1; }
else
  echo "Not published. To publish later: bash run_pipeline.sh --from 24 --publish   (or push and deploy by hand)"
fi
