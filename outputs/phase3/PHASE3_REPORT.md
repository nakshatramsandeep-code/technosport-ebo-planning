# TechnoSport Phase 3: forecasting model and backtest

## What was built
- **One shared XGBoost model** (objective `reg:tweedie`, variance power 1.3, depth 6, 350 rounds, fixed settings, no tuning, one random seed). Compared with XGBoost `count:poisson` and LightGBM tweedie.
- **Target:** units sold in days 1-21 of the forecast month, per store x SKU (taken from the bill-level file; it reconciles to the master).
- **Features (34, all from months up to the forecast origin only):** sales lags 1-3, sum of months 4-6, rolling averages 3 and 6, first-3-weeks of the latest month, growth 1 and 3, velocity, std, CV, months sold, zero ratio, months since last sale, average demand interval, store age, store total, store-category total, cohort (new up to 3 months, growing 4-9, established 10+, **approved by you**), active stores, new stores added, SKU stores count, SKU network sales, category total and growth, style aggregates, category, size position, colour group. **No raw SKU or style IDs.** Full list: `model_card.json`; importance: `feature_importance.csv` (last month's sales, the SKU's network sales and the 6-month average matter most).
- **Backtest:** rolling origin, test months **Aug, Sep, Oct 2026**. For each test month the model trains only on earlier months. July is run only to feed the bias correction. Two horizons: **h=1** (as in your spec) and **h=2** (what Phase 4 needs: data ends Oct, stock is 27 Nov, so the restock window is the first 3 weeks of **December**, two months ahead). Everything below is averaged over Aug, Sep, Oct.
- **Decision metric:** each method gets the same total shelf pieces in each store (the current rule's total) and spreads them over items by its own forecast. Score = share of real sales covered by what would have been on the shelf.

## Does it beat a simple average? Yes, on every measure that matters
Item level (store x SKU), 1-month-ahead (h=1):
| Method | MAE | RMSE | WAPE | Bias | **Sales covered, equal shelf** |
|---|---|---|---|---|---|
| **XGBoost tweedie** | **0.459** | 0.934 | 112% | +3% | **74.0%** |
| LightGBM tweedie | 0.459 | 0.935 | 112% | +3% | 74.1% |
| XGBoost poisson | 0.468 | 0.937 | 114% | +6% | 74.0% |
| Current rule (3-month rate x 3 wk, round up) | 0.753 | 1.232 | 184% | +116% | 65.6% |
| Last month | 0.546 | 1.142 | 133% | +30% | 60.6% |
| 3-month average | 0.575 | 1.084 | 141% | +26% | 60.4% |
| 6-month average | 0.598 | 1.068 | 146% | +18% | 54.3% |
- **XGBoost vs LightGBM: no real difference** (74.0% vs 74.1% coverage). Tweedie is slightly better than Poisson.
- **+8.4 points of sales covered** versus the current rule, at the same total stock. Same direction in all three months (Aug 74.8 vs 65.1, Sep 75.1 vs 66.5, Oct 72.2 vs 65.3).
- Two-months-ahead (h=2, the version Phase 4 will use): XGBoost 70.0% covered vs rule 64.5%, last month 58.0%, 3-month average 58.6%.

## Honest limits
1. **Item-level error is very high.** WAPE is about 112%: the error is bigger than the demand, because most items sell 0 to 2 units. Use the item forecast to **rank and split**, not as an exact number.
2. **Error falls fast as you aggregate** (h=1): store x category WAPE 23% (21% top-down), store 16% (12% top-down), network 13% (7% top-down). Volume decisions should rely on store x category and above.
3. **Top-down reconciliation helps at higher levels.** Scaling item forecasts to a store x category model: store x category 22.6% to **20.9%**, store 16.1% to **12.1%**, network 12.7% to **6.6%**, with no change at item level (levels add up by construction). Use the reconciled version for totals.
4. **Bias correction is mixed.** At h=2 it helps a lot (WAPE 145% to 130%, bias +28% to -8%; item MAE .49 to .44). At h=1 it makes store totals worse (16% to 22%) and only helps the network total (12.7% to 10.4%). Both versions are in the files. Raw h=2 forecast over-predicts by 28%, so Phase 4 should use the corrected or reconciled version.
5. **About a quarter of next-month sales cannot be forecast by this model.** 25-29% of the first-3-week units (h=1) come from items that **never sold in that store before** (86-96% of those items already sold in other stores). At h=2 it is 42-56%. Only about 1.5% comes from stores that opened after the origin. This matters for Phase 4: new-to-store items get no forecast and no stock.
6. **For high-volume items the simple 3-month average covers more** (83.4% vs 78.4% for items with 6+ units in the previous 3 months). The model wins overall by also finding demand in low-volume and reactivated items.
7. Settings were fixed, not tuned; one seed; zeros were sampled at 35% and re-weighted to speed training. Early months (Apr-Dec 2025) have few stores, so the model learns mostly from 2026.
8. Recorded sales are not true demand; stock-outs are hidden and there is no stock history to model them.

## Segments (h=1, coverage with equal shelf; model vs current rule)
| Segment | Model | Rule |
|---|---|---|
| New stores (up to 3 months) | 75.4% | 70.1% |
| Growing stores (4-9 months) | 74.7% | 67.2% |
| Established stores (10+) | 72.9% | 62.4% |
| Sold in the previous 3 months | 76.2% | 68.9% |
| Not sold in previous 3 months (older history) | 30.5% | 0% |
| Items with 6+ units prev. 3 months | 78.4% | 74.8% |
| Items with 1-5 units | 75.3% | 66.5% |
| T-Shirt / Trackpants / Shorts | 72.7 / 72.9 / 77.6% | 67.0 / 63.7 / 67.7% |
| Cargo Trackpants / Jacket / Joggers | 77.0 / 75.1 / 76.7% | 59.0 / 61.8 / 68.0% |
Full table (error metrics too): `backtest_metrics.csv`.

## Season number
- Computed as Dec (or Jan) 2025-26 units / average Aug-Oct 2025 month, on the 16 stores open for the whole period: T-Shirt 0.99/1.03, Trackpants 1.19/1.30, Shorts 0.88/0.85, Cargo Trackpants 1.00/0.93, Joggers 1.04/1.06, **Jacket 2.30/1.83**, Trunks 1.48/1.60. They match your Colab values closely (Jacket 2.36). File: `season_numbers.csv`.
- **Only one winter of evidence from 16 stores**, so treat them as estimates. I tested adding a season ratio as a model feature: no gain (RMSE 0.941 vs 0.950, WAPE 107.7% vs 107.4%). **Decision: the season number is applied after the model, as a multiplier in Phase 4, not inside it.** The model has never seen December.

## Deliverables (`outputs/phase3/`, `models/`)
- `models/xgb_tweedie_h2_origin_oct2026.json` (trained on all data to Oct 2026, 894,635 rows).
- `forecast_dec2026_first3weeks.parquet`: for all 416,243 store x SKU pairs with history: raw forecast, bias-corrected, reconciled. **Raw total 112,958 units, corrected 115,506, reconciled 121,591.** These cover only items with a sales history in that store.
- `backtest_metrics.csv`, `model_comparison_summary.csv`, `level_comparison_summary.csv`, `ablation_season_feature.csv`, `season_numbers.csv`, `bias_factors_h2_oct.csv`, `model_card.json`, `feature_importance.csv`.
- Code: `pipeline/lib_forecast.py` (features, leak-free by construction) and `pipeline/06_forecast_backtest.py`.

## Assumptions to confirm
- The restock window is **1-21 December 2026** (stock 27 Nov, sales end Oct). Nothing is known about November sales; the h=2 model bridges that gap.
- The forecast file still includes the two non-active stores (EMALL, Dhavangiri) and items with long-dead history; Phase 4 filters those out.

---
# ADDENDUM (Phase 3b): model extended to items a store has never sold (approved by user)
## What changed
- The forecast set now has two parts: (1) store x SKU pairs with sales history (as before) and (2) **"new to store" candidates**: pairs the store has never sold, where the SKU sold somewhere in the network in the previous 3 months and the store was already open. About 1.0-1.1 million rows per forecast date.
- The candidate window (3 months) was picked from data: it captures 85% (Oct), 91% (Aug) and 76% (h=2, Oct) of the first-3-week units that come from new-to-store items. The rest are SKUs with no network sales in 3 months (brand-new launches) and stores that opened after the cutoff. These stay unforecastable.
- 8 new features (same sheet-colour sold in this store, sizes of it sold, network sales of the style-colour, SKU age and store count in the last 3 months, new-pair flag). Same single XGBoost tweedie model, same leak-free backtest (Aug, Sep, Oct; h=1 and h=2). Code: `pipeline/lib_forecast2.py`, `pipeline/07_forecast_extended.py`.
- **Share of all first-3-week units now inside the forecast set: 95-98% (h=1) and 72-86% (h=2)**, up from about 70-75% and 44-58%.

## Results (average of Aug, Sep, Oct; demand now includes new-to-store items, so numbers are NOT comparable with the table above)
| Method (h=1) | Sales covered, equal shelf | Item MAE | Item WAPE | Network bias |
|---|---|---|---|---|
| **Extended model** | **59.5%** | 0.210 | 120% | +0.3% |
| Phase 3 model (history pairs only) | 55.4% | 0.190 | 109% | **-23%** |
| Current rule | 49.1% | 0.284 | 163% | +61% |
| Last month / 3-month / 6-month average | 45.4 / 45.2 / 40.7% | 0.22-0.23 | 125-135% | -3 to -12% |
| h=2: Extended / Phase 3 / rule | **49.1** / 45.3 / 41.7% | 0.26 / 0.21 / 0.32 | 162 / 129 / 193% | +32 / -18 / +77% |
- **Extension adds +4.1 points of sales covered at h=1 (+3.8 at h=2)** over the Phase 3 model, and **+10.4 (+7.4) over the current rule**, in every test month.
- **New-to-store items alone: 32.5% of their sales covered** (h=1), 29.1% at h=2. Items with history: 68.6% (the model now spends some of the fixed shelf on new items, so this falls from 74.0%).
- **Trade-off, stated plainly:** item-level MAE and WAPE are **worse** than the history-only model (WAPE 120% vs 109%) because it now makes small guesses for about 800k new pairs of which only 3-4% sell. But the history-only model missed about a quarter of demand (bias -23%); the extended model does not (bias 0%). Volume levels are better: network WAPE 9% vs 23%.
- **Higher levels, h=1:** store x category 23.5% (21.6% reconciled), store 17.1% (**13.3%** reconciled), network 9.2% (**4.9%** reconciled).
- **h=2 raw forecast is unstable:** it over-forecast by +59% (Aug), +32% (Sep) and -5% (Oct). The **top-down reconciled** version is steadier (network WAPE 9.5%, bias +3%; store 20%; store x category 31.5%) and the bias-corrected one similar (14%, -4%). **Phase 4 should use the reconciled forecast.**
- By cohort: established 64.3%, growing 62.9%, **new stores 46.9%** (hardest). By category: shorts 65%, cargo trackpants 65%, joggers 62%, trackpants 59%, jacket 59%, T-shirt 57%.
- Feature importance now led by "same style-colour sold in this store" (`sc_store_o`), then last 3 months of it, then velocity. Sizes of a style-colour already selling in a store are the best clue for a new size. File: `feature_importance_extended.csv`.

## Final forecast file for Phase 4
`outputs/phase3/forecast_dec2026_first3weeks_extended.parquet` (1.0M+ store x SKU rows; flag `is_new`): raw 170,236, bias-corrected 180,675, **reconciled 178,719 units** for 1-21 Dec 2026, before the season number. 33% of the raw forecast sits in new-to-store items. Model: `models/xgb_tweedie_extended_h2_origin_oct2026.json`. Files: `backtest_metrics_extended.csv`, `model_comparison_summary_extended.csv`, `model_card_extended.json`, `bias_factors_h2_oct_extended.csv`.

## Remaining limits
- Unforecastable: SKUs with no network sales in the last 3 months, and stores that open after the cutoff (about 2-5% at h=1, 14-28% at h=2).
- LightGBM and Poisson were not re-run on the extended set (they were equal or slightly worse on the base set).
- Sending an item to a store that never sold it is a **ranging choice**, not a refill. Phase 4 will keep these in a separate, labelled list.
