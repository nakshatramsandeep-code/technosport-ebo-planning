# TechnoSport Phase 1: findings report (data audit and canonical data)

## What was read
14 workbooks / 32 sheets, all copied to `data_raw/` (originals untouched) and converted to Parquet. Full list: `inventory.json`.
Sales data: 1 Apr 2025 to 31 Oct 2026 (19 months). Stock: 27 Nov 2026.

## VERIFIED (checked in this run)
| Fact in your brief | Result |
|---|---|
| Master total 2,251,762.1 units | **Confirmed.** Row totals equal the sum of month columns on all 432,217 rows. |
| Monthly totals match Network Trend | **Confirmed**, difference 0.0 in all 19 months. |
| 89 store values incl. "-" | **Confirmed**: 88 real stores + "-". 15,974 Never-sold rows have store "-". |
| 12,879 "NOT IN MASTER" | **Confirmed, but it is the Style column**, not Store. 262 of them also lack Category/Colour/Size. 12,793 repaired, 86 left unknown (106 units). |
| One row per store+SKU that sold; missing is not zero | **Confirmed.** 416,243 sold rows, no duplicate store+SKU, no negatives, 1 fractional value (5.1 units, Thoraipakam, Oct 2026). |
| Store SKU / Store Combinations are copies | **Confirmed.** Same units. They add no sales (see decision log D2). |
| 86 stores selling Oct 2026, Oct units 273,017 | **Confirmed** (86 stores, 273,017.1 units). |
| No file has price | **Likely wrong**, see Q3. |

## NEW findings (not in your brief)
1. **A bill-level file exists** (`Copy of EBO Bill x SKU Units`): 2,222,030 bill lines with bill date. It matches the master exactly (only 1 unit differs on 1 cell) and gives real daily timing. This lets us build the "first 3 weeks of next month" target and a better opening-date proxy. Its Notes say: positive paid lines only; returns, freebies and test bills already removed; extracted 26 Nov 2026.
2. **Sarath City Mall is a heavy outlier:** 178,281 units (7.9% of the network), 2.2 times the next store. Sales start Oct 2025.
3. **Most stores are very young.** Stores by first-sale month: 9 in Apr 2025, then a steady stream. 9 opened in Aug 2026 and 7 in Oct 2026. 62 of 88 stores first billed after day 7 of the month, so first months are partial months.
4. **Cell states (7.9M store-SKU-month cells):** 1.13M sold, 1.56M genuine zeros, 1.95M "unknown" (store open, SKU not yet sold), 3.28M store-not-open. Only the first two are safe to learn from.
5. **Two stores stopped selling:** TSPL-EMALL-EBO (last sale Mar 2026, declining from Feb) and TSPL DHAVANGIRI EBO (100 units in Jun 2026 only; TSPL DAVANAGERE EBO starts the same month).

## Stock file (27 Nov 2026)
- 323,832 rows, 1,249,538 units, 92 stores. **Store stock 1,116,665 units; Transit 132,873 units.**
- 15 store+SKU+status pairs repeat with different barcodes (e.g. MPOR99NVY3XL), so barcodes split one SKU into several rows. Will be summed by store+SKU.
- 22% of stock units do not match a sold SKU, **but 264k of those are Accessories (carry bags)**. Apparel unmatched is only about 12k units (about 1%).
- **6 stores hold stock but have no sales** (Dollar Zone, Gulmohar, Mogappair, Neelankarai, Ranchi, Sarjapur). Likely new, not yet selling (assumption).

## Store names: sales vs stock
- 68 exact matches, 17 clear name matches (HSR-EBO to TSPL HSR STORE etc.), **3 uncertain** (below). Total 87 of 88 mapped. See `store_mapping.csv`.

## NOT AVAILABLE
- **Warehouse files (Bagalur EBO, Bhiwandi, GGN, Kolkata) are not on this computer.** I searched Downloads and the project folder. Phase 4 cannot start without them, and I could not test the 10,000-row cut-off.
- `reference_from_colab/` holds only earlier outputs. I used it for nothing yet (comparison is planned for Phase 2). The Oct 2026 figures it quotes (86 stores, 273,017 units) match.

## Files produced
`outputs/phase1/`: this report, `source_decision_log.md`, `reconciliation_totals.csv`, `exclusion_log.csv`, `store_mapping.csv`, `dim_store.csv`, `dim_sku.csv`, `never_sold_items.csv`, `store_by_month_units.csv`, `master_vs_bill_cell_differences.csv`, `compare_sources_log.txt`.
`data_clean/`: `canonical_long.parquet` (Store, SKU, Month, Units, cell_state), `dim_store.parquet`, `dim_sku.parquet`, `bill_lines.parquet`.
Code: `pipeline/01` to `04`, rerun in order.

## ASSUMED (not proven)
- First sale date is the store opening (proxy only).
- A zero after the SKU's first sale in an open store is a real zero (could be a stock-out).
- Transit stock arrives and can be sold.

## QUESTIONS (please answer one at a time; the first three block Phase 2)
1. **TSPL-TUP** (81,124 units, 2nd biggest store): is it TSPL TIRUPPUR in the stock file? My guess is yes (stock code Tiruppur_1), not certain.
2. **TSPL-EMALL-EBO** has no stock row. I suggest treating it as **closed** (no sales since Mar 2026) and excluding it from restock. And **TSPL DHAVANGIRI EBO** is the same store as **TSPL DAVANAGERE EBO** (merge, 100 units). OK?
3. **Price:** Store SKU appends a 3-digit number to some SKUs (e.g. `BPB174BOE12Y` vs `BPB174BOE12Y599`). It looks like an MRP-type number, but I cannot confirm. Is it the price? If yes, rupee values are possible.
4. Please send the **warehouse file** (or its path), and tell me whether Bagalur really has more than 10,000 rows.
5. Approve **decision D1** (master as the single sales source) and **D4** (use the bill file for dates only)?

---
## ADDENDUM: warehouse file (received 12 Dec 2026, downloaded from the shared Google Sheet to `data_raw/warehouse/warehouse_sheet.xlsx`)
- One sheet, 26,508 rows, 34 columns, one row per location x SKU. All QC status = PASS, no negatives, no duplicate location+SKU.
- **Bagalur has exactly 10,000 rows, so it is almost certainly cut off.** Bhiwandi 5,001, GGN 5,799, Kolkata 5,708 do not sit on a round limit.
- **Available units (what can be sent):** Bagalur 670,475 | Kolkata 205,252 | Bhiwandi 128,533 | GGN 81,873 | total 1,086,133. Allocated units (already promised) are separate and not counted.
- **Only Bagalur is the "EBO" pool.** The other three are "Common_Pool" (shared stock; the file does not say which channel uses it).
- SKU codes carry price-like suffixes and multipack tags (e.g. `...2PK`, 1,492 rows, 111k units). Matching to the sales SKUs after stripping suffixes: 76% of available units. Matching on style+colour+size: 68%. The rest are mostly T-shirt and trackpant styles that never sold in the EBO sales data (new styles or multipacks). This is in line with your "about a quarter does not match".
- Not matched means it cannot be forecast, so it will not be sent in Phase 4, but it is still shown as "unmatched stock".
