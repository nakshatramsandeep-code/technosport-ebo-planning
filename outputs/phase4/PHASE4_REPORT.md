# TechnoSport Phase 4: restock recommendation (window 1-21 December 2026)

Units only. Forecast = Phase 3 top-down reconciled model (2 months ahead, extended to new-to-store items). Stock = 27 Nov 2026. Warehouse supply = Available Quantity in all four warehouses (you confirmed any warehouse may be used).

## How the list is built
1. **Expected units** = reconciled forecast x **season number** (December; used only for categories with a solid base, 450+ units a month in the 16 stores open all period: T-Shirt 0.99, Trackpants 1.19, Shorts 0.88, Cargo Trackpants 1.00, Joggers 1.04, **Jacket 2.30**, Trunks 1.48, Tights 1.27, Innerwear Vest 0.57 and so on; thin categories use 1.0, see limits).
2. **Keep** = number of pieces that each still have at least a **20% chance of selling** in the window (Poisson). I use a chance rule instead of "round up", because rounding up gives one piece to every item that sells even once and over-stocks.
3. **Need** = Keep - shelf stock - stock in transit (assumption: transit arrives before 1 Dec).
4. **Send** = Need limited by the warehouse. For each SKU the stores are served in order of expected sales (**fastest-selling store first**), refills before new-to-store "ranging". Stock comes from Bagalur (the EBO pool) first, then the shared pools.
5. Only the 86 active stores are served. Never more than the warehouse holds (checked, see below).

## Step A: which allocation method? (held-out months Aug, Sep, Oct; same total shelf pieces per store as the current rule)
Share of real sales covered by the pieces on the shelf, average of the three months:
| Method | 1 month ahead | 2 months ahead (used for December) |
|---|---|---|
| Current rule (3-month rate x 3 weeks, rounded up) | 49.1% | 41.7% |
| **Proportional to forecast** | **59.5%** | **48.9%** |
| **Probability-based fill** (add pieces by chance the next one sells) | 59.4% | 48.7% |
| Your weight mix (35/20/15/15/10/5; my proxies for each factor) | 55.3% | 46.5% |
- **Proportional and probability-based fill are tied**; both beat the current rule by about 7 to 10 points.
- **Your weight mix is 3 to 4 points worse overall**, but it behaves differently: it serves items with history as well as or better than the others (65.8% vs 60.1% at 2 months ahead) and **starves new-to-store items** (11-15% vs 28-32%). Your weights are a starting guess, my proxies for "size preference", "momentum" and "consistency" are rough, and I did not tune them. I would not use the mix as is.
- **How much stock to hold (keep threshold):** at the same number of pieces as the current rule, the 20% chance rule covers 61.0% vs 49.1% of sales (1 month ahead) and 47.7% vs 41.7% (2 months ahead, using 92% of the pieces). To match the current rule's coverage, the model needs **about 28-30% fewer pieces** (threshold 25-30%). Full curve: `keep_threshold_curve.csv`.

## Step B: the December plan (threshold 20%)
| | Units |
|---|---|
| Keep target, all active stores | 315,479 pieces |
| Already on shelf or in transit (counted against Keep) | shelf 821,586 and transit 34,885 (most of it in items that are not selling) |
| **Need** (gap to Keep) | **127,229** |
| **Send** (what the warehouses can cover) | **55,148 units on 46,765 lines, 5,389 SKUs, all 86 stores** |
| of which refills of items the store has sold before | 34,145 units (27,006 lines) |
| of which **ranging**: new-to-store items | 21,003 units (19,759 lines), lower confidence (their backtest coverage is about 30%) |
| **Unmet need** (warehouse cannot cover) | **72,081 units** (57% of need) |
- Source of the 55,148 units: Bagalur 36,754, Kolkata 9,665, GGN 5,933, Bhiwandi 2,796. No distance or freight data exists, so the order is "EBO pool first", not "nearest".
- Biggest categories by send: T-Shirt 21,457 (need 41,357), Trackpants 10,621 (26,322), Jacket 6,696 (16,527), Shorts 5,147 (11,670), Cargo Trackpants 2,422.
- Per store: median 519 units to send, largest Sarath City Mall 4,479 (need 7,707).
- **Sensitivity to the keep threshold** (`tau_sensitivity.csv`): 15% gives need 180,654 / send 75,636; 25% gives 91,894 / 40,758; 30% gives 67,728 / 30,519. Supply is the limit, so the threshold moves the send by tens of thousands of units, not more.

## Why 57% of need is unmet and most warehouse stock stays put
- Warehouse stock that matches a selling SKU: **822,214 units**. Plan sends only **55,148 (6.7%)**. **767,066 stay**:
  - **515,116** in SKUs where every store need is met and the rest is surplus (3,848 SKUs);
  - **251,950** in SKUs no store needs under the keep rule (2,968 SKUs): stores already hold enough or little demand is expected;
  - plus **263,919 units that match no selling SKU** (new styles, multipacks), not forecastable, and 51,472 already allocated to other orders.
- **Meanwhile 3,068 SKUs with store need have no warehouse stock at all (42,751 units of need)**, and 29,330 more units of need are in SKUs where the warehouse runs out.
- In plain words: **the warehouses hold plenty of stock, but mostly not the items the stores need**. This is the main finding. Important: the Bagalur list is cut at 10,000 rows, so some of the missing SKUs may be sitting in the part of the list I cannot see. The unmet need is therefore the **maximum**, not a firm gap.
- Full table with the reason for each SKU: `sku_supply_vs_demand.csv`. Per warehouse: `warehouse_usage.csv`.

## Against the current rule (December, same supply and ordering)
| | Current rule | Model |
|---|---|---|
| Keep target | 364,039 pieces | 315,479 pieces |
| Need | 176,897 | 127,229 |
| Send | 52,896 units, 34,586 lines | 55,148 units, 46,765 lines |
Only 18,497 lines are the same in both; 16,089 are rule-only and 28,268 model-only. The rule cannot send new-to-store items. The backtest above is the evidence on which list is better.

## Checks (all passed, `plan_params_and_checks.json`)
Send never exceeds the warehouse stock per SKU or per warehouse; never exceeds need; only whole units; only to the 86 active stores; the warehouse split adds up to the sends.

## Limits and assumptions to keep in mind
1. **Stock in transit (34,885 units) is assumed to arrive and be sold** (you did not confirm this).
2. The 27 Nov to 30 Nov sales are unknown; no shelf-capacity limit per store exists; no freight or distance data.
3. **Season numbers come from one winter and 16 stores.** Categories with too little history (Sweatshirt, Trouser, Pullover, Sports Bra, Raincoat and others) use 1.0, even though winter wear will probably sell more.
4. TSPL-TUP's stock mapping is unconfirmed; its lines are flagged `stock_map_unconfirmed`. 6 young stores (under 4 weeks of sales) are flagged `young_store`.
5. Bagalur's supply is a **minimum** (list cut at 10,000 rows).
6. The restock plan itself cannot be tested against real outcomes (no stock history). What is tested is the forecast and the shelf coverage in the backtest.
7. Ranging lines are a business choice (new to the store). They can be dropped without changing the refill lines.

## Files (`outputs/phase4/`)
`restock_list.csv` (every line to send, with the source warehouse), `restock_need_and_send.csv.gz` (also lines with need but no send, with the reason), `store_restock_summary.csv`, `category_restock_summary.csv`, `warehouse_usage.csv`, `sku_supply_vs_demand.csv`, `compare_vs_rule_dec.csv`, `tau_sensitivity.csv`, `alloc_methods_backtest.csv`, `keep_threshold_curve.csv`, `plan_params_and_checks.json`. Code: `pipeline/lib_alloc.py`, `08_alloc_backtest.py`, `09_restock_plan.py`.
