# TechnoSport Phase 2: current-state diagnosis

Sales = Aug to Oct 2026 (recorded sales, not true demand). Stock = 27 Nov 2026 (shelf stock; in-transit shown separately). **Everything is in units, no rupees** (no confirmed price).
Scope: 86 stores that sold in Oct 2026 and have a stock mapping. 6 of them are under 4 weeks old (flagged `young_store`). TSPL-TUP uses the unconfirmed Tiruppur mapping (flagged).

## Definitions used (all are PROPOSALS, set at the top of `pipeline/05_diagnosis.py`)
- Weekly rate = Aug-Oct units / weeks the store was open in that window (store first bill date as proxy).
- **Keep** = weekly rate x 3 weeks (rounded up). Season number = 1.0 here (it comes in Phase 4).
- **Empty** sold in Aug-Oct, 0 on shelf. **Low** on shelf below Keep. **OK** Keep to 3x Keep. **Extra** above 3x Keep. **No sale** stock on shelf, no sale in 3 months.
- **Broken size**: a main size (>=10% of that style-colour's network sales) has 0 on shelf in a store where the style-colour sold >=3.
- **Hero** etc.: style-colours with >=100 units. Hero = top 20% by units and sell-through in the top 40%. Potential hero = below the top 20% of units but sell-through in the top 20%. Slow = bottom half of units and bottom quarter of sell-through. Rest = Regular.

## Headline (258,151 store x item pairs that sold in Aug-Oct)
| Status | Share |
|---|---|
| Empty | **44.9%** (115,941 pairs) |
| Low | 3.5% |
| OK | 39.7% |
| Extra | 11.9% (30,712 pairs) |

- **Broken sizes: 70.6%** of selling store x style-colours (46,231 of 65,496) miss at least one main size.
- **Heroes: 215** style-colours carry 28% of Aug-Oct units (218k of 777k). 217 potential heroes. 331 slow. 927 regular. 2,028 have too little volume to classify.
- Top heroes: OR89 BLK trackpants (4,767 units, sell-through 0.81), OR10 BLK T-shirt, OR53 BLK trunks.
- Potential heroes with almost no stock: A102 RYB cap (sell-through 1.00, 0 in stores), P951 CFK T-shirt (0.97), P987 LTG shorts (0.95).

## Cost of gaps (units, not rupees)
| Gap | Units |
|---|---|
| Sales rate sitting on empty items | **30,244 units per week** |
| Stock above Keep on Extra items | 153,172 |
| Shelf stock with no sale in 3 months | **397,028** (48% of the 821,586 on shelf) |
| Stock in transit (not counted as shelf) | 34,885 |

Of the 397k no-sale units, 337k are in items that **never sold in that store** and 60k sold earlier but not in 3 months. 3,259 empty items have stock in transit.

## Stress tests (how much do results move?)
| Test | Empty | Extra | Broken sizes | Risk units/wk |
|---|---|---|---|---|
| Base | 44.9% | 11.9% | 70.6% | 30,244 |
| Only regular sellers (sold in 2+ of 3 months) | 48.2% | 9.7% | 89.7% | 19,687 |
| Only items still live (stock in store or warehouse) | 44.5% | 12.0% | 70.4% | 29,948 |
| Only stores open the whole window | 46.7% | 11.9% | 72.0% | 25,333 |
| Without TSPL-TUP | 44.7% | 12.0% | 70.5% | 29,606 |
- Empty share is stable (44.5% to 48.2%). Items no longer live barely matter (1.7% of empties).
- The broken-size share is **sensitive**: it jumps to 89.7% for regular sellers because small style-colours drop out and the rest have more sizes that can be missing. Treat 70.6% as "very high", not an exact figure.
- 27% of empty items sold only 1 unit in 3 months, so about a quarter of "Empty" is weak signal. The regular-seller view is the stricter one.
- Hero list is stable: 92% of heroes remain heroes when only fully-open stores are used.

## Check against your earlier Colab results
Network: 43% empty vs **44.9%** here; 68% broken vs **70.6%**. Store by store (86 stores): Empty share differs by 1.3 points on average, broken share by 2.9. The small differences are expected from my keep and size rules, so the earlier work is reproduced.

## Honest limits
- "Empty" and "dead stock" are based on one stock snapshot. No delivery dates exist, so recently delivered stock that has not had time to sell shows up as "No sale". The 337k "never sold in this store" units are mostly that, or ranging choices.
- Sales hide stock-outs, so "units at risk" is the pre-stock-out rate, not measured lost sales.
- 5,973 pairs (9,516 stock-only SKUs) are items in stock with no sales history anywhere; their category is inferred from style or marked "Unmapped".
- 6 stores that hold stock but have no sales (Dollar Zone, Gulmohar, Mogappair, Neelankarai, Ranchi, Sarjapur) and 2 stores without a stock match (EMALL, Dhavangiri) are outside the diagnosis.

## Files (`outputs/phase2/`)
`store_item_status.parquet` / `.csv.gz` (every store x item: sales, stock, transit, keep, status, weeks of cover), `size_check.csv`, `style_colour_class.csv`, `store_summary.csv`, `cost_of_gaps_by_category.csv`, `stress_tests.csv`, `exclusions_phase2.csv`. Code: `pipeline/05_diagnosis.py`.
