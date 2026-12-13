# Phase 11: forecast accuracy work (train / tune / test)

Goal: make the December forecast more accurate without changing what the dashboard shows or how it looks. Same page, same cards, same files.
**The send plan is unchanged** (33,629 units, read back from the published files, because the warehouse sheet was not available).

## Data used (no November data, no new downloads)
- The sales master was not available. It was **rebuilt from the dated bill file** (`pipeline/00_rebuild_from_bills.py`): total **2,251,762.1 units**, Oct 2026 273,017, 88 stores, 416,244 store x SKU rows (master: 416,243; the one extra row is the 1-unit cell difference Phase 1 found between bills and master).
- Product details (category, style, colour, size) and warehouse units per SKU come from the dashboard's own `skus.json`, written by the earlier run from the real master. Season numbers recomputed: identical to the published ones (31 of 31 categories).
- Stock: the 27 Nov 2026 stock report, as before.

## Step 1: reproduce the current results first
Sandeep's December model re-run unchanged on the rebuilt data: December demand **231,740 vs 235,088 published (-1.4%)**, median store difference 2.9%.
The gap is random: the training sample depends on the master's row order, which is unknown. This also shows the model itself moves a few percent between runs.

## Step 2: split by time (the forecasting form of an 80/20 split)
A random split would let the model learn from later months to predict earlier ones. So:
| Part | Months | Used for |
|---|---|---|
| Training | for each forecast month, every month up to its forecast date (2 months earlier) | fitting the models |
| **Tune** | May, Jun 2026 | **every choice**: which model, weights, level model, cohort correction |
| **Test (about 20%)** | **Jul, Aug, Sep, Oct 2026** | **scoring only; nothing was chosen on these months** |
Horizon: 2 months ahead (the December situation: data ends Oct, forecast is for Dec). Target: units sold in the whole month, per store x SKU.

## Step 3: what was tried
| Change | Idea |
|---|---|
| Recency weighting | 2025 had few stores and behaves differently; older months count less (half-life 6 months) |
| Bill-based features | end-of-month sales, days the store was open, sales per open day (first months are part months) |
| LightGBM | second model type, for blending |
| Level model with recency + open-day features | store x category totals (these set every store and category number) |
| Per store cohort (new <=3 months / growing 4-9 / established 10+) | each cohort gets its own level model choice and an optional correction factor, chosen on the tune months |
| Item split chosen on sales covered | not on item error, because item error rewards forecasting zero for rarely-sold items |

## Step 4: what was chosen (on the tune months only)
| Cohort | Store x category level | Correction | Tune error: current -> new |
|---|---|---|---|
| New (<=3 months) | recency + open-day level model | none | 30.5% -> 29.1% |
| Growing (4-9 months) | average of current and new level model | none | 26.8% -> 25.7% |
| Established (10+ months) | current level model | x0.93 (current over-forecasts them) | 23.2% -> 21.3% |
Item split (all stores): 50% XGBoost with recency weighting + 50% LightGBM (tune coverage 43.5% -> 43.9%).

## Step 5: result on the untouched TEST months (Jul-Oct 2026, average)
| Measure | 3-month average | **Current (Sandeep)** | **New** |
|---|---|---|---|
| Store x category error (WAPE) | 37.6% | 34.5% | **33.1%** |
| Store error | 30.7% | 22.9% | **21.7%** |
| Network error | 8.3% | 11.1% | **9.9%** |
| Stores within +-20% | 40.8% | 52.8% | **53.0%** |
| Store x style-colour error | 121.5% | 111.8% | **110.7%** |
| Item error | 145.4% | 138.6% | **137.5%** |
| Sales covered at equal shelf stock | 38.9% | 48.6% | **48.9%** |
By cohort (store error): established 20.2% -> **16.2%** (bias +15% -> +6.5%), new 33.2% -> **31.4%**, growing 19.3% -> 20.0% (slightly worse; the only segment that did not improve).
By month (store error): Jul 30.5 -> 30.6, Aug 26.8 -> 25.0, Sep 16.8 -> 17.0, Oct 17.4 -> 14.3.

## Effect on the December numbers (dashboard)
- December demand (after season numbers): **224,456 units vs 235,088 published (-4.5%)**. Before season numbers: 235,963 vs 248,048 for the current method on the same data.
- Biggest changes are stores that opened in October 2026. The current model projects 80-145 units a day for Krishna Nagar, Chandan Nagar and Nilamber Chowk, which sold 35-60 a day in October; the new forecast is 37-50 a day.
- Dharmapuri (open 1 day in October) goes up (1,421 -> 2,805): one day of sales is a weak base. In the back-test, for stores open 1 day at the forecast date, both models are poor (mean absolute error 71% current, 57% new), so the new one is kept, with low confidence.
- Send plan: unchanged, 33,629 units. Risk SKUs 55,009 -> 51,187, Overstock 200,563 -> 203,763 (follows the lower demand).

## Limits (honest)
1. The winter (season) numbers are still untested: no test month is a winter month.
2. Two tune months only; choices could shift with more history.
3. Item-level error stays above 100% (noise floor about 94-100%). Gains are at store and category level.
4. The send plan was not recomputed (no warehouse sheet). Re-run `09_restock_plan.py` when the sheet is available, so sends follow the new forecast.
5. The Demand forecast and Restock tab files (`forecast/`, `restock/`, `accuracy.json`) were not regenerated: they are not shown on the current one-page dashboard.

## Files
Code: `pipeline/00_rebuild_from_bills.py`, `29_prep_reference.py`, `30_accuracy_backtest.py`, `31_accuracy_select.py`, `32_compare_dashboard.py`, `33_final_forecast.py`, `lib_forecast4.py`.
Small fixes: `04_canonical.py` and `18_store_method.py` skip files that are not available; `27_roles_health.py` keeps every planned send line.
Results: `outputs/phase11/` (`selected_config.json`, `accuracy_summary.csv`, `accuracy_by_month.csv`, `accuracy_by_segment.csv`, `final_vs_published.csv`, `repro_vs_published.csv`).
