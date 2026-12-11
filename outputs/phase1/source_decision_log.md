# Source decision log (Phase 1)

| # | Decision | Evidence | Status |
|---|---|---|---|
| D1 | **Canonical sales source = EBO SKU x Store x Month master, Sold rows only (416,243 rows)** | Equals Store SKU, Store Combinations, all 8 summary files, Network Trend and the bill-level file in total (2,251,762.1 units, difference 0.0 for every source). | Proposed, awaiting approval |
| D2 | Store SKU and Store Combinations add **nothing** to sales | Same 416,243 rows, same month values on all 391,400 rows that share a key; the other 24,843 rows differ only in SKU text (a 3-digit number appended) with identical units (59,804 each side). Extra columns are calculated statistics (ADI, CV, etc.), which the pipeline recomputes. | Not used as sales |
| D3 | The 8 summary files (Store/Network Style, Colour, Size, SKU, Trend) are validation only | Every one sums to 2,251,762.1. | Used only in reconciliation |
| D4 | **Bill x SKU file is used for dates, not for monthly totals** | Not in the brief. 2,222,030 bill lines with bill date; matches the master on 1,127,214 of 1,127,216 store-SKU-month cells. Gives the real first bill date per store and lets us build the "first 3 weeks" target. | Proposed |
| D5 | Never-sold rows (15,974, Store = "-") are kept as an item list, not as sales | No store, all zeros. See never_sold_items.csv. | Applied |
| D6 | "NOT IN MASTER" attributes repaired: 12,793 of 12,879 rows fixed from the Store SKU file; 86 rows (106 units) stay UNKNOWN | Style/Category lookup failed in the master but exists in Store SKU. | Applied, logged |
| D7 | Every store x SKU x month cell gets a state: `sold`, `zero_after_first_sale` (genuine zero), `pre_first_sale_unknown` (not ranged/unknown), `store_not_open_proxy` (exclude) | Rule 2. Store opening = first bill date (proxy only). | Applied |
| D8 | Stock file: keep Store + Transit rows as separate stock types; Accessories section (carry bags, 264k units) excluded from restock | Bags are not sold SKUs. Transit is not on the shelf yet. | Proposed |
| D9 | Original files never edited. Copies in `data_raw/`; each sheet converted once to Parquet in `data_clean/parquet/` | | Applied |
| D10 | TSPL-EMALL-EBO not assumed closed; TSPL DHAVANGIRI EBO not merged into DAVANAGERE. Both stay separate and unmapped to stock | User decision | Applied |
| D11 | TSPL-TUP to TSPL TIRUPPUR left unconfirmed (stock overlap supports it: 61% of Tiruppur's stock SKUs sold at TUP vs at most 51% elsewhere) | User unsure | Open |
| D12 | The 3-digit number appended to some SKUs (OMS: Client SKU ID = Attribute 15 + number) is NOT used as price. Reports stay in units. | Looks like a price point (399, 499, 549, 1099...; varies by category; 1,088 base SKUs have several values) but only 10,967 of 42,467 OMS rows and about 6% of sales rows carry it, and no file confirms it is MRP. | Open, units only |
| D13 | Warehouse supply = "Total Available Quantity" (not Total Quantity, not Allocated). Bagalur flagged TRUNCATED (exactly 10,000 rows). | Warehouse file | Open: see questions |
| D14 | No full Bagalur export is available (user, 12 Dec 2026). Plan uses the 10,000 listed rows (670,475 available units) and labels it "minimum, list cut at 10,000 rows". Restock never exceeds what is listed. No other data will be provided. | User | Applied |
| D1/D4 | APPROVED by user (12 Dec 2026): master = single sales source; bill file for dates only. | User | Final |
| D15 | User confirmed EBO stores may draw from ANY warehouse (Bagalur, Bhiwandi, GGN, Kolkata). Phase 4 uses all four pools. Bagalur still shown as cut at 10,000 rows. | User | Final |
| D16 | Restock window / Keep = 3 weeks CONFIRMED by user (12 Dec 2026). | User | Final |
| D17 | Phase 3 (incl. extended never-sold-here model) APPROVED by user (12 Dec 2026); Phase 4 started. Phase 4 uses the top-down reconciled h=2 forecast. | User | Final |
| D18 | Phase 4 APPROVED by user (12 Dec 2026); Phase 5 started. | User | Final |
| D19 | Glossary published; Phase 5 dashboard live on Vercel; Phase 6 started (12 Dec 2026). | User | Final |
| D20 | Phase 6 built (lost-sales log, KPI sheet and rules, pilot plan with 6 matched pairs, process map). All targets, rules and pilot thresholds are PROPOSALS; process map marks assumptions (no interview evidence). | Claude | Awaiting user review |
