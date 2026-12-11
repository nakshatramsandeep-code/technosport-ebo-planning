# Replenishment rules and KPIs (all targets and rules are PROPOSALS, not facts)

Baselines are measured from the Aug to Oct 2026 sales and the 27 Nov 2026 stock (and the forecast backtest). Targets are anchored on what the best stores already achieve today, then a stretch. Nobody at TechnoSport has agreed them. Full sheet with formulas, data needed and caveats: `KPI_SHEET.xlsx`.

## KPI sheet
| KPI | Baseline today | Proposed target |
|---|---|---|
| Fill rate | Not measurable yet (needs the lost-sales log). Proxy: availability of selling items 55.1% | Set after 4-6 weeks of log data. Interim proxy: availability >= 75% |
| Empty share | **44.9%** (stores 12.1% to 63.7%, median 44.3%) | Step 1 <= 36% (today's best-quartile store); stretch <= 25% |
| Broken-size share | **70.6%** (stores 44.4% to 85.1%) | Step 1 <= 60%; stretch <= 45% (today's best store) |
| Sell-through (3 months) | **48.6%** | >= 55% |
| Weeks of stock, selling items | **6.4 weeks** (Keep aims at about 3) | 3 to 5 weeks |
| Weeks of stock, all stock | **12.4 weeks** | <= 8 weeks |
| Slow-stock share | **48.3%** (stores 13% to 95%) | Step 1 <= 35%; stretch <= 25% |
| Forecast bias | Backtest 2 months ahead, reconciled: **+3.4%**; current rule **+77%** | Within +/-10% at store x category |
| Forecast error (WAPE), store x category | About **21%** in the backtest | <= 25% |
| Lost-sales log compliance (pilot) | Not collected | Baseline in first 2 weeks; >= 80% of weeks with entries |

Read the baselines with care: the broken-size level moves a lot with the rule (up to 90% for regular sellers only), slow stock is one snapshot without delivery dates, and the Empty share includes items that sold only 1 unit (about 27% of Empty).

## Proposed replenishment rules
| # | Rule | Why / evidence |
|---|---|---|
| R1 | **Plan monthly for the next 3 weeks; top up heroes and potential heroes weekly.** | Window confirmed as 3 weeks. Weekly top-ups assume operations can ship weekly (not known). |
| R2 | **Keep = pieces that each still have more than a 20% chance of selling** (forecast x category season number). | Backtest: same coverage as the current rule with about 28 to 30% fewer pieces at 25 to 30%; 20% holds about the same pieces with higher coverage. |
| R3 | **Need = Keep - shelf - in transit; send only if need >= 1.** | Phase 4 logic. |
| R4 | **Size runs first:** for a style-colour that sold 3+ units in the store, give every main size (10%+ of its sales) at least 1 piece before adding depth. | 70.6% of selling style-colours miss a main size. |
| R5 | **If supply is short, serve in this order:** refills of heroes and potential heroes, other refills, then ranging; inside each, the fastest-selling store first. | Warehouses cover only 43% of need today. |
| R6 | **Cap ranging** (new-to-store items) at 25% of a store's send units until the log shows they sell. | Today ranging is 38% of units and its backtest coverage is only about 30%. A guess; the pilot should test it. |
| R7 | **No new stock into slow items:** no sale in 90 days and more than 13 weeks of stock means no send; list them as transfer or markdown candidates for a business decision. | 397,028 shelf units (48%) have not sold in 3 months. |
| R8 | **Stores under 4 weeks of selling** are planned from the category-level forecast split by size mix, and re-planned weekly. | Item history is too short. |
| R9 | **Season numbers only for categories with a solid base** (450+ units a month in stores open all period); refresh each year. | One winter of 16 stores today. |
| R10 | **Review unmet need monthly as a buying list.** | 42,751 units of need sit in SKUs with no warehouse stock at all. |
| R11 | **Lost-sales floor:** a style-colour-size with 3 or more logged asks in a month gets at least 1 piece next cycle and is flagged. | Needs the log. |

## What to confirm with the business before using any of this
Who plans today and how often; whether weekly shipping is possible; whether store-to-store transfers and markdowns are allowed; whether the ranging cap and slow-stock rule match policy; and what a realistic delivery time is (no delivery data exists).
