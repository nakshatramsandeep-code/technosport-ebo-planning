# Pilot plan: model-based replenishment vs business as usual (a PROPOSAL)

## Question the pilot answers
Does restocking by the forecast-based plan (Keep at 20% chance, size runs first, fastest-selling store first) raise availability and sell-through in stores, compared with similar stores that carry on as usual?

## Design
- **6 test stores and 6 control stores, in 6 matched pairs** (within the 5 to 8 store range you set). Stores in a pair were matched by size (units Aug to Oct), empty share, broken-size share and slow-stock share, using only data. Which store of each pair is test was drawn by a seeded random draw (seed 2026), so nobody picked the winners.
- **Eligible stores:** 30 of 86: observed 10+ months, not a young store (at least 4 weeks of selling in Aug to Oct), stock mapping confirmed, excluding the Sarath City Mall outlier (7.9% of all units). TSPL-TUP is excluded because its stock mapping is unconfirmed.
- **Length: 8 weeks = 2 baseline weeks + 6 test weeks.** The baseline weeks give a clean before-and-after for the same stores. Start date to be agreed with the business.

| Pair | Test store | Control store | Units Aug to Oct (test / control) | Empty % (test / control) |
|---|---|---|---|---|
| 1 | INDORE-EBO | TSPL-DIVINITY-MALL | 4,733 / 4,137 | 50.5 / 52.0 |
| 2 | TSPL RAIPUR EBO | TSPL BHOPAL STORE | 6,562 / 7,369 | 47.1 / 42.3 |
| 3 | TSPL DODDABALLA EBO | TSPL NAMAKKAL EBO | 9,054 / 9,045 | 54.1 / 52.4 |
| 4 | TSPL-VIJAYAWADA-EBO | TSPL-METTUPALAYAM-EBO | 9,911 / 7,394 | 49.4 / 48.4 |
| 5 | PUNE-PIM-EBO | HSR-EBO | 11,952 / 12,624 | 53.4 / 56.0 |
| 6 | TSPL AS NAGAR EBO | SALEM | 12,613 / 13,423 | 60.0 / 58.5 |

(Full table with all matching measures: `pilot_store_pairs.csv`.) Pair 4 is the least balanced on size (test 34% larger).

## What the test stores get and what controls get
- **Test:** the model restock list, with first claim on warehouse stock for the test stores, refreshed every week from new bills and a stock snapshot. Their need for December is 8,588 units; with first claim on warehouse stock they could receive 5,129 (60%). The rest needs SKUs the warehouses do not hold, so it can only be met by buying or making.
- **Control:** business as usual (whatever the current process is; to be written down at the start, because it is not documented in any file).
- **All 12 stores** fill the lost-sales log, so fill rate is measured on equal terms.

## Data the pilot needs that does not exist today
1. **Weekly stock snapshot by SKU for all 12 stores** (there is no stock history in any file; this is the critical gap).
2. Delivery and receipt dates for every send.
3. Weekly bills (available).
4. The lost-sales log (template ready).

## Success criteria (proposals; agree them before starting)
| Role | Measure | Proposed rule |
|---|---|---|
| **Primary** | Empty share of selling items, test vs control, change from baseline to week 6 | Test falls at least **10 points** more than control |
| Secondary | Broken-size share | Test falls at least 5 points more than control |
| Secondary | Fill rate from the log | Test higher than control; report the gap |
| Guardrail | Units sold per week | Test not lower than control (ratio >= 1.00), reported with its range |
| Guardrail | Sell-through | Test not more than 3 points below control |
| Guardrail | Extra (overstock) share | Test not more than 3 points above control |
| Operations | Planned lines delivered within 7 days | At least 90% |
| Operations | Log compliance | At least 80% of weeks with entries, in every store |

**Decision:** scale up if the primary rule is met and no guardrail breaks; adjust the rules (for example the Keep threshold or the ranging cap) if the primary is met but a guardrail breaks; stop and rethink if the primary is not met.

## What this pilot can and cannot prove (honest limits)
- **It can show availability effects.** Refilling empty items moves the Empty share directly and quickly.
- **It cannot reliably prove a small sales uplift.** I measured how much the 6-week test/control sales ratio wobbles with no intervention (using Aug to Oct bills for these same pairs): the standard deviation is about 10%. With 6 pairs, a sales uplift smaller than about **18%** (80% power, 5% significance) would be hidden in the noise. The stores' empty items had a prior selling rate equal to about 53% of their weekly units, which is an upper bound; if only a fifth of it came back, the uplift would be about 10%, below what 6 pairs can detect. So the sales criterion is a guardrail, not proof. Using 8 pairs would only reduce the detectable size to about 15%.
- The estimate comes from three months of history and 6 pairs; treat it as rough.
- A shared December calendar affects test and control alike, which is why matched pairs are used, but a store-specific event (a local festival, road work, a renovation) can still distort a pair. Log such events during the pilot.

## Risks and how to handle them
| Risk | Handling |
|---|---|
| Warehouse stock is short (test stores can get 60% of need) | Report need met vs need unmet; send the buying list to purchasing |
| Control stores get extra stock by accident (contamination) | Freeze special allocations to the 12 stores; log any exception |
| Stores do not fill the log | Weekly compliance report; a 10-minute briefing at the start |
| Stock-snapshot extraction is manual | Agree owner and day (for example every Monday) before week 1 |
| Result driven by one pair | Show each pair, not just the average |

## Not decided yet (needs your input or the business)
The start date; who executes the weekly plan; whether control replenishment is documented; whether the success thresholds are acceptable.
