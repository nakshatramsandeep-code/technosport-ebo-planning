# Phase 7: store stock plan (the 14-step method, all stores)

The method document (Dec 12, 2026) was written for HSR EBO as a worked example. `pipeline/18_store_method.py` runs the same 14 steps for every store. Only the company rules (8 display units, 90/30/45/60 days on hand, 120-day display limit, density 1.75 and 3.75) are fixed; everything else comes from each store's own sales. `pipeline/19_export_store_plan.py` writes one small file per store for the Stores page.

## Check against the document's HSR example

| Measure | This build | Document |
|---|---|---|
| Last 3 months, units per day | 137.2 | 137 |
| Options with sales history | 2,306 | 2,321 |
| Options selling now | 1,128 | 1,139 |
| Eligible (8 units sell in 120 days) | 881 | 795 |
| Options carried | 434 | 415 |
| Hero-style options carried | 382 | 328 |
| Forecast, units per day | 197.5 | 187 |
| Planned units (SKU level) | 12,018 | 11,261 |
| Implied area from display / total stock | about 1,980 / 3,200 sq ft | about 1,900 / 3,000 sq ft |
| Valid options | 97% | 93% |

The data side matches exactly (same units, ADI and CV² agree with the Store Colour file to 0.005, demand pattern agrees on 100% of 48,584 options). The method side is close but not identical: the document leaves a few rules open, so three readings were tested and the closest kept (decision log D22 to D24). Remaining gaps are 5 to 20% on counts and 7% on planned units.

## What the plan says across the network
Network: 35,139 options carried, 706,463 units to hold, 485,911 units required against 294,355 already on shelf or in transit for those SKUs. Per-store figures are in `store_plan_summary.csv`. Planned stock is about 61 to 62 days of demand for most stores; 4 very new stores fall short (TSPL DHARMAPURI EBO 29 days, TSPL ELAN EPIC MALL, TSPL NILAMBER CHOWK EBO, TSPL SERILINGAMPALLY EBO), because too few of their options qualify. 33 stores have under 6 months of history.

## Findings worth a decision
* **Kids' wear nearly drops out**, as the document itself warned: many small options, so few make the cut. Kids Upper is 3.8% of HSR's sales but 0.8% of its plan. A minimum share per group would protect it.
* **Depth crowds out breadth**: 90 days for hero styles uses most of the 60-day budget, so 447 options that sell well enough are dropped at HSR.
* **Stock outside the plan** is not counted against the plan (surplus in one SKU does not offset need in another).

## Limits
No price (units only), no store area, no stock history, one year of seasonality. "Units required" = planned − shelf − in transit per SKU, from the 27 Nov stock. TSPL-TUP's stock match is unconfirmed. The allocation of warehouse stock across stores against these requirements is not redone yet.
