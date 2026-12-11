# TechnoSport: Trimmed Build Prompt (case prototype with a Vercel dashboard)

## 1. Role and goal

Act as a senior data scientist and full-stack developer.

Build a **working prototype** for the Mesa case "TechnoSport: Supply and Demand Planning across the EBO Network" that:

1. Shows where stores are empty, broken in sizes, or overstocked.
2. Identifies hero and potential-hero styles using sell-through as well as sales.
3. Forecasts demand for each store, style, colour and size with a gradient-boosted model, and shows that it beats a simple average.
4. Recommends what to restock, within what the warehouse holds.
5. Gives a lost-sales capture method and KPIs.
6. Is shown in a **dashboard on a Vercel link**.

Python calculates everything. The dashboard only displays results. No AI chat feature in this version.

**Do not assume. Profile first, show me findings, and ask one focused question at a time where a decision matters.**

## 2. Data (read-only; never edit the originals)

| File | Role |
|---|---|
| EBO SKU x Store x Month master (.xlsx) | **Primary sales source**. Wide format: one row per store and SKU, 19 month columns (Apr 2025 to Oct 2026), Status (Sold / Never sold). |
| Store SKU, Store Combinations | Cross-check against the master. Do not add as extra sales. |
| Store Style / Colour / Size, Network SKU / Style / Colour / Size / Trend | Validation and dashboard cross-checks only. They repeat the same sales at higher levels. |
| EBO store stock file (27 Nov 2026) | **Needed**: stock on hand per store and SKU. |
| Warehouse stock files (Bagalur EBO pool, Bhiwandi, GGN, Kolkata) | **Needed**: what can be sent. |
| SKU master | Item details if needed. |

Known facts (verify them again, do not just trust them):
- Master total is 2,251,762.1 units, equal to the sales sheet already analysed. Monthly totals match Network Trend.
- 89 store values, including "-" (15,974 "Never sold" rows with no store; 12,879 say "NOT IN MASTER").
- Rows exist only for store and SKU pairs that sold at least once. A missing row is not a zero.
- Store names differ between sales and stock (for example `HSR-EBO` vs `TSPL HSR STORE`). A mapping of 18 stores was made earlier; re-verify and ask me about uncertain ones such as `TSPL-TUP`.
- Bagalur warehouse list may be cut at 10,000 rows. About a quarter of warehouse units did not match an item.
- No file has price, deliveries, store opening dates, stock history or lost sales.

## 3. Rules

1. Select **one** canonical sales source after profiling. Do not concatenate overlapping workbooks or double count.
2. Blanks and "Never sold" are not automatically zero demand. Separate: store not yet open (exclude), store open with a genuine zero (keep), and not ranged or not available (unknown).
3. First sale is only a proxy for store opening. Label it so.
4. Sales are recorded sales, not true demand. Stock-outs hide demand.
5. No future information in features. Rebuild features as of each cutoff.
6. Reconcile aggregates against the canonical source. Show differences; do not force totals to match.
7. Document every exclusion. Never drop records silently.
8. Never claim accuracy without testing on past months.
9. Keep API keys server-side. Do not buy services or change account settings without approval.

## 4. Phases (stop after each for my review)

### Phase 1: Audit and canonical data
- Inventory every workbook: sheets, rows, columns, month coverage, blanks, duplicates, row grain.
- Compare master vs Store SKU vs Store Combinations. State which adds anything.
- Produce a short data quality report, a source decision log and a canonical long table (Store, SKU, Month, Units).
- Match store names between sales and stock; list unmatched stores.

### Phase 2: Diagnosis (the current-state picture)
For each store and item, using Aug to Oct sales and the 27 Nov stock:
- Status: Empty, Low, OK, Extra (more than 3 times what to keep), No sale.
- Broken sizes: a main size (at least 10% of that style-colour's sales) missing in a store where the style-colour sold at least 3.
- Hero, Potential hero, Regular, Slow using sell-through (sold / (sold + stock)) as well as units, only for style-colours with enough volume.
- Cost of gaps: units at risk per week from empty items, stock above need, stock with no sale in 3 months. Show these as units; show rupees only if price data exists.
- Check results with stress tests (only regular sellers, only items still live) and report how much they move.

### Phase 3: Forecasting model (see section 5)

### Phase 4: Restock recommendation
- Keep = forecast for the restock window (default 3 weeks; ask me to confirm) times a season number.
- Send = Keep minus current stock, limited by the EBO warehouse; the fastest-selling store is served first.
- Compare against the simple rule: weekly sales (Aug to Oct) x season number x 3 weeks, rounded up.
- Score both with the same total shelf space on Aug, Sep and Oct held-out months: share of real sales covered by what would have been on the shelf, forecast error and bias.

### Phase 5: Dashboard on Vercel
- Next.js + Plotly, deployed on Vercel.
- **Version 1 reads precomputed result files** (JSON or CSV exported by the Python pipeline). No upload, no database, no worker. Keep it simple and free.
- Pages: Overview (key numbers and trend), Category, Stores, Heroes, Sizes, Restock (filter by store; full table with search, sort, pagination and Excel export), Model results, Notes and assumptions.
- Drill-down: Store, Category, Style, Colour, Size, SKU. Show shares against the parent level.
- Show complete tables, not just top 10.
- Label clearly: sales data end Oct 2026, stock is 27 Nov 2026, forecasts are estimates.

### Phase 6: Case extras
- **Lost-sales capture:** a simple log a store manager fills (store, date, item or style-colour-size, customer asked but not available, substitute sold or not, reason). Include a template and how it feeds the model (marks demand not met).
- **Replenishment rules and KPIs:** fill rate, empty share, broken-size share, sell-through, weeks of stock, slow-stock share, forecast bias. Give targets as proposals, not facts.
- **Pilot plan:** 5 to 8 stores, test versus control, 6 to 8 weeks, success criteria.
- **Current-state process:** a diagram with assumptions clearly marked where I have no interview evidence.

### Later (out of scope now, list as future work)
Live uploads with object storage and a worker, a database, an AI explanation layer, a festival calendar, store-level weather and region.

## 5. Forecasting model specification

**Algorithm:** one shared XGBoost model (objective `reg:tweedie` or `count:poisson`, because most store-items sell 0 to 2 pieces). Compare it with LightGBM and report if there is a difference.

**Target:** units in the restock window (default: first 3 weeks) of the next month, per Store x SKU.

**Features, using only information before the forecast month:**

| Group | Features |
|---|---|
| History | Sales lag 1, 2, 3; sum of months 4 to 6; rolling averages 3 and 6 months; sales in the first 3 weeks of the latest month |
| Trend | Growth over 1 and 3 months; recent velocity (use safe maths for zeros) |
| Irregularity | Standard deviation, coefficient of variation, months sold, zero ratio, months since last sale, average demand interval |
| Store | Store age and months observed (with opening-date caveat), store total last month, store-category last month, cohort (new, growing, established; thresholds to be approved by me) |
| Network | Active stores count, new stores added, same SKU sold in how many stores, same SKU all-store sales last month, category growth |
| Product | Category, style-level aggregates, size position and colour group. **Do not feed raw SKU or style IDs** (thousands of labels cause memorising) |
| Season | A category season number (December or January vs an average Aug to Oct month, measured on stores open the whole period). Avoid raw month number as the main seasonality, because 19 months cannot teach it |

Excluded for now: 12-month lag (almost no store has it), festival features, weather.

**Hierarchy:** forecast at store and category level as well, split down to style, colour and size, and compare with direct item forecasts. Make levels add up.

**Bias:** apply a correction from last month's actual vs predicted, and report both versions.

**Testing:** rolling-origin backtest with at least 3 cutoffs (Aug, Sep, Oct 2026). Baselines: last month, 3-month average, 6-month average, our simple rule.

**Metrics:** MAE, RMSE, WAPE, bias, **and a decision metric: share of actual sales covered by the recommended shelf stock at equal total stock**. Report separately for new stores vs established, high vs low volume, each top category, and items that sold in the previous 3 months vs new to the store.

**Honest limits:** item-level error will be high. Say so, and rely on the level where it is stable.

## 6. Allocation checks

- Never allocate more than the warehouse has; show what remains and why.
- Do not send to inactive stores.
- Compare my starting weight idea (predicted size demand 35%, history 20%, momentum 15%, size preference 15%, consistency 10%, colour 5%) with simple proportional allocation and with the probability-based fill described in Phase 4. Those weights are a guess; do not treat them as optimal.

## 7. Deliverables

1. Data audit, decision log and quality report.
2. Canonical dataset and repeatable pipeline (code with comments).
3. Diagnosis tables (status, broken sizes, heroes, cost of gaps).
4. Trained model, feature list, backtest results and comparison.
5. Restock list for each store.
6. Vercel dashboard link and a README to rerun it.
7. Lost-sales log template, KPI sheet, pilot plan and process map.

## 8. How to work

Start with Phase 1. Give me a short findings report with what is verified and what is assumed, plus the critical questions. Wait for my answers before moving on. Keep explanations in simple language.
