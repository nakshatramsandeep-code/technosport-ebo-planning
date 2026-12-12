# TechnoSport glossary

Every term used in the reports and dashboard, in plain words, with how it is used in this project. Units only (no price data). Numbers are from the data as of Oct 2026 sales and the 27 Nov 2026 stock.

## Business and data sources

| Term | Meaning | In this project |
|---|---|---|
| **EBO** | Exclusive Brand Outlet: a store run for the brand's own products only. | The network in this case: 86 active EBO stores (88 appear in the sales file; 2 have no stock match and are left out). |
| **Network** | All active EBO stores taken together. | 'Network' totals on the dashboard add up every active store. |
| **SKU** | Stock Keeping Unit: one sellable item = one style in one colour in one size. | Example: MPOR39BLK2XL is a trackpant style, colour code BLK, size 2XL. 18,828 SKUs have sold at least once. |
| **Base SKU** | The SKU code without the extra 3 to 4 digit number that some files add at the end. | The item-master column 'Attribute 15' holds the base SKU. Warehouse and Store SKU files add suffixes (for example 599), so I strip them to match. |
| **Suffix (price-like number)** | The extra 3 to 4 digit number at the end of some SKU codes (e.g. BPB174BOE12Y599). | Values such as 399, 499, 599 look like prices, but no file confirms it and only about 6% of sales rows carry one. So the project is in units only; no rupee values. |
| **Style** | The design code of a product. The same style comes in several colours and sizes. | The first level below Category in every drill-down. |
| **Colour** | The colour code of a style (e.g. BLK for black). | A 'style-colour' (style + colour, all sizes together) is the unit used for heroes and size checks. |
| **Size** | The size code of a SKU (e.g. MED, LAR, 2XL). | Used for the broken-size check and for splitting demand across sizes. |
| **Category** | The product group, such as T-Shirt, Trackpants, Jacket, Shorts. | Comes from the SKU master. Items missing there show as 'Unknown (not in item master)' or 'Unmapped'. |
| **Master (sales source)** | The 'EBO SKU x Store x Month' workbook: one row per store and SKU, with one column per month from Apr 2025 to Oct 2026. | The ONE sales source used everywhere (decision D1). Total 2,251,762.1 units. A row exists only if the store sold that SKU at least once, so a missing row is NOT a zero. |
| **Canonical table** | The master reshaped into one row per Store, SKU and Month with Units and a 'cell state'. | The clean base every later step uses (data_clean/canonical_long.parquet, kept off the public repo). |
| **Cell state** | What an empty or zero cell in the canonical table really means. | sold = units above 0. zero_after_first_sale = store was selling already and this SKU sold nothing (a real zero, kept). pre_first_sale_unknown = before the store's first sale (unknown). store_not_open_proxy = store not yet open by the proxy (excluded). |
| **Bill file** | 'EBO Bill x SKU Units': 2,222,030 bill lines with dates. | Matches the master except one store-SKU-month cell. Used ONLY for dates: a store's first sale date and the 'first 3 weeks' target (decision D4). |
| **Store SKU / Store Combinations / summary files** | Other workbooks that repeat the same sales at other levels (store x SKU, store x style, network trend and so on). | Cross-checks only. They reconcile to the master; they were not added to it, so nothing is double counted. |
| **Never sold / NOT IN MASTER** | Labels in the master for rows with no store, or for stores it could not place. | 15,974 'Never sold' rows have no store. 12,879 rows had the store name in the Style column; 12,793 were repaired from the Store SKU file, 86 (106 units) stay unknown. |
| **Month index** | Month number counted from Apr 2025 = 0 to Oct 2026 = 18. | Used inside the model code so features are always built 'as of' a month. |

## Stores

| Term | Meaning | In this project |
|---|---|---|
| **First sale (store opening proxy)** | The date of a store's first recorded bill, used as a stand-in for when the store opened. | Only a proxy: there are no real opening dates in any file. Shown as 'First sale*' on the Stores page. |
| **Months observed** | Months from the store's first sale month to Oct 2026, counted inclusively. | Drives the cohort. A store that opened in Apr 2025 has 19. |
| **Cohort** | A store's age group: new (3 months or fewer observed), growing (4 to 9), established (10 or more). | Thresholds approved by you (option A). 20 new, 35 growing, 33 established stores in the sales file. Used as a model feature and to split accuracy results. |
| **Young store** | A store with under 4 weeks of selling in the Aug to Oct window. | Flagged in diagnosis and restock lines because its weekly rate is based on very little history. |
| **Active store** | A store that sold something in Oct 2026 and has a matching stock-file name. | 86 stores. Only active stores get diagnosis and restock lines. |
| **Store mapping** | The match between a store's name in the sales file and its name in the stock file (e.g. HSR-EBO = TSPL HSR STORE). | 68 exact matches and 17 by name rules. 86 of the 88 sales stores end up with a stock name; two have none (see below). |
| **Stock mapping unconfirmed** | A store whose stock-file match is likely but not proven. | TSPL-TUP is matched to TSPL TIRUPPUR (61% of that store's stock SKUs sold at TUP vs at most 51% elsewhere). Its restock lines carry the flag stock_map_unconfirmed. |
| **Unmapped stores** | Stores with sales but no stock row. | TSPL-EMALL-EBO (no sales since Mar 2026) and TSPL DHAVANGIRI EBO (stopped after Jun 2026). Not assumed closed and not merged; they just get no restock line. |
| **Stock-only stores** | Stores in the stock file with no sales at all. | 6 stores (Dollar Zone, Gulmohar, Mogappair, Neelankarai, Ranchi, Sarjapur). Left out and logged. |

## Stock and supply

| Term | Meaning | In this project |
|---|---|---|
| **On hand (shelf stock)** | Units physically in a store on 27 Nov 2026 (stock status 'Store'). | Accessories (carry bags, about 296k units) are excluded because they are not sold items. |
| **In transit** | Units on the way to a store on 27 Nov 2026 (stock status 'Transit'). | Assumed to arrive before 1 Dec and counted against need (an assumption you have not confirmed). |
| **Warehouse** | One of four supply points: Bagalur, Bhiwandi, GGN, Kolkata. | You confirmed that stores may draw from any warehouse. |
| **EBO pool / Common_Pool** | Labels in the warehouse sheet. Bagalur is the 'EBO' pool; Kolkata, Bhiwandi and GGN are 'Common_Pool'. | Only Bagalur is dedicated to EBO stores. The plan still uses all four, Bagalur first. |
| **Available quantity** | Warehouse units free to send (total minus units already allocated to other orders). | The plan uses 'Available', never 'Total'. 1,086,133 units in all; 822,214 match a selling SKU. |
| **Allocated (already promised)** | Warehouse units already reserved for other orders. | 51,472 units of matched stock. Not offered to stores. |
| **Bagalur cut-off** | The Bagalur list has exactly 10,000 rows, so it is probably truncated. | Supply is treated as a minimum (670,475 available units listed) and unmet need as a maximum. No full export exists. |
| **Unmatched warehouse units** | Warehouse units whose SKU has no sales history (new styles, multipacks). | About 263,919 units. They cannot be forecast, so they are never sent; they show as 'unmatched stock'. |

## Diagnosis (Phase 2)

| Term | Meaning | In this project |
|---|---|---|
| **Window (Aug to Oct)** | The three most recent sales months, Aug to Oct 2026, used for the current-state picture. | 'Units Aug to Oct' on the dashboard. |
| **Weekly rate** | Units sold Aug to Oct divided by weeks the store was observed in that window. | A store opened mid-window uses fewer weeks, so it is not under-counted. |
| **Keep (in the diagnosis)** | Weekly rate x 3 weeks, rounded up. | The shelf stock a selling item should have. Used only to label Low, OK and Extra. |
| **Keep (in the restock plan)** | The number of pieces that each still has more than a 20% chance of selling in 1 to 21 Dec. | A different, forward-looking rule from the forecast (see 'Min. chance to sell'). Do not confuse the two. |
| **Empty** | Sold in Aug to Oct but 0 on the shelf on 27 Nov. | 44.9% of the 258,151 store-items that sold. About 27% of these sold only 1 unit, so part of that is a weak signal. |
| **Low** | On the shelf but fewer than Keep (under about 3 weeks of cover). | 3.5% of selling store-items. |
| **OK** | Shelf stock from Keep up to 3 times Keep. | 39.7% of selling store-items. |
| **Extra (overstock)** | More than 3 times Keep on the shelf. | 11.9% of selling store-items; 153,172 units sit above Keep on these. |
| **No sale** | Stock on the shelf but no sale in Aug to Oct. | Split into 'sold earlier, not in the last 3 months' and 'never sold in this store'. Cannot be told apart from stock that just arrived, because there are no delivery dates. |
| **Inactive** | No sale and no stock. | Not shown; nothing to act on. |
| **Not stocked yet** | Dashboard label for restock lines of items the store has never had. | These are the 'ranging' lines (new to the store). |
| **Dead stock / no-sale stock** | Shelf units in items with no sale in Aug to Oct. | 397,028 units, 48% of the 821,586 on the shelf. A snapshot, so recent deliveries are counted too. |
| **Units at risk per week** | The weekly selling rate of items that are Empty. | About 30,244 units a week. It is the EARLIER selling rate, not measured lost sales (stock-outs hide true demand). |
| **Excess units** | Shelf units above Keep on items labelled Extra. | Shown per store and category. |
| **Main size** | A size that makes up at least 10% of that style-colour's sales. | Measured over the whole network for the style-colour. |
| **Broken size (broken size run)** | A store where a style-colour sold at least 3 units but a main size has no stock. | 70.6% of selling store x style-colours. Very sensitive to the rule (89.7% when only regular sellers are counted), so read it as 'very high'. |
| **Sell-through** | Units sold divided by (units sold plus stock left). | 0.81 means 81% of what was available has sold. Tells you how fast an item empties, not just how much it sells. |
| **Hero** | A style-colour with sales at or above the 80th percentile AND sell-through at or above the 60th percentile (among style-colours with 100+ units in Aug to Oct). | 215 heroes, 28% of Aug to Oct units. |
| **Potential hero** | Sales below the 80th percentile but sell-through at or above the 80th percentile. | Selling out fast on modest volume, so worth stocking more. 217 of them. |
| **Regular** | Enough volume (100+ units) but not hero, potential hero or slow. | 927 style-colours. |
| **Slow** | Sales at or below the median AND sell-through at or below the 25th percentile. | 331 style-colours. |
| **Not enough volume** | Under 100 units in Aug to Oct, so no class is given. | 2,028 style-colours. |
| **Stress test** | The same diagnosis re-run with stricter rules (only regular sellers, only items still live, only stores open the whole window). | Shows how much the result moves. Empty share stays between 44.5% and 48.2%. |
| **Live item** | An item with stock in at least one active store or warehouse. | Used in a stress test to remove discontinued items. |

## Forecast model (Phase 3)

| Term | Meaning | In this project |
|---|---|---|
| **Restock window** | 1 to 21 December 2026 (the first 3 weeks of December). Confirmed by you. | The target the model forecasts for every store and SKU. |
| **Forecast origin / cutoff** | The last month of information the model is allowed to see. | Oct 2026 for December. In the backtest, an Oct test month uses origin Aug (h=2) or Sep (h=1). |
| **h=1 and h=2** | How many months ahead the forecast looks. h=1 = next month. h=2 = two months ahead. | h=2 is what December needs, because sales end in Oct and stock is dated 27 Nov. h=1 is the spec version, reported for comparison. |
| **Backtest (rolling-origin)** | Pretending to forecast a past month using only data before it, then comparing with what really sold. | Done for Aug, Sep and Oct 2026. It is the only evidence of accuracy; nothing is claimed without it. |
| **Leakage (future information)** | Using data from after the forecast date by mistake. | Prevented: every feature is rebuilt as of each cutoff. |
| **Feature** | An input column the model learns from (e.g. sales last month, months since last sale, store age). | 34 features. No raw SKU or style IDs, so the model cannot memorise items. |
| **Feature importance (gain)** | How much each feature improved the model's splits. | Shown as a chart on Model results. Higher = used more. |
| **XGBoost** | A gradient-boosted tree model: many small decision trees, each correcting the previous ones. | One shared model for all stores and SKUs (settings fixed, one seed). |
| **LightGBM** | Another gradient-boosted tree library. | Compared with XGBoost; no real difference, so XGBoost was kept. |
| **Tweedie objective** | A loss function suited to counts with many zeros (most store-items sell 0 to 2 pieces). | reg:tweedie with power 1.3. |
| **History pair** | A store x SKU that the store has sold before. | The base forecast set. Refill lines in the plan. |
| **New-to-store pair (ranging)** | A store x SKU the store has never sold, but the SKU sold elsewhere in the network in the last 3 months. | Added in the extended model. About 25 to 29% of next-month units. Backtest coverage about 30%, so lower confidence. |
| **Season number** | December (or January) sales divided by an average Aug to Oct month, per category, on stores open the whole period. | From Dec 2025 and about 16 stores, so one winter only. Jackets 2.30, Trunks 1.48, Trackpants 1.19, T-Shirt 0.99. Clipped to 0.5 to 2.5; categories with under 450 units a month use 1.0. |
| **Ablation** | Testing a model with and without one ingredient. | Adding the season number as a feature gave no gain, so it is applied afterwards as a multiplier. |
| **Reconciled (top-down) forecast** | Item forecasts rescaled so they add up to a second model's store x category forecast. | Levels add up. Steadier than raw item forecasts, so it is used for the plan. |
| **Bias correction** | Scaling the forecast by last month's actual divided by predicted, per store. | Helps at h=2 (raw was about +28% too high), hurts at h=1. Both are reported. |
| **Baseline** | A simple method the model must beat: last month, 3-month average, 6-month average, and the current rule. | The model covers more sales than all of them on the same shelf size. |
| **Current rule (simple rule)** | Weekly sales (Aug to Oct) x season number x 3 weeks, rounded up. | The comparison plan. Rounding up gives one piece to any item that sold even once, which over-stocks. |

## Accuracy measures

| Term | Meaning | In this project |
|---|---|---|
| **MAE** | Mean absolute error: average gap between forecast and actual units per row. | Item-level MAE is about 0.46 on history pairs. |
| **RMSE** | Root mean squared error: like MAE but punishes big misses more. | Reported next to MAE. |
| **WAPE** | Weighted absolute percentage error: total absolute error divided by total actual units. | Item level about 112% to 120% (high, honestly stated). Falls to about 21% store x category, 12% store, 7% network (top-down). |
| **Bias** | Total forecast divided by total actual, minus 1. | +3% = 3% too high; -23% = 23% too low. Shows whether the model over- or under-forecasts overall. |
| **Coverage (decision metric)** | Share of real sales that the recommended shelf stock would have covered, at the same total pieces. | Extended model 59.5% (h=1) and 49.1% (h=2) vs the current rule's 49.1% and 41.7%. |
| **Equal shelf stock** | Every method gets the same total pieces per store (the current rule's total). | Makes the comparison fair: it tests where stock is placed, not how much. |

## Restock plan (Phase 4)

| Term | Meaning | In this project |
|---|---|---|
| **Expected units (3 wk)** | Reconciled forecast x season number for 1 to 21 Dec. | The 'lambda' used to set Keep. |
| **Min. chance to sell (tau)** | The cut-off for keeping one more piece: keep it only if it still has more than this chance of selling. | Proposal 20% (tau 0.20). 15% sends more, 25 to 30% sends fewer pieces for about the same coverage. See Model results. |
| **Poisson** | A standard model for counts of rare events. | Turns a forecast of, say, 1.4 units into the chance of selling 0, 1, 2 ... pieces, so Keep can be chosen by chance. |
| **Need** | Keep minus shelf stock minus stock in transit (never below 0). | 127,229 units for the network. |
| **Send** | Need limited by what the warehouses have for that SKU. | 55,148 units on 46,765 lines. Whole units only; never above need or warehouse stock. |
| **Unmet need** | Need minus send. | 72,081 units (57%); 42,751 of it is for SKUs with no warehouse stock at all. A maximum, because the Bagalur list is cut. |
| **Refill** | A restock line for an item the store has sold before. | 34,145 units. |
| **Ranging** | A restock line for an item new to the store. | 21,003 units. Lower confidence; can be dropped without changing the refill lines. |
| **Fastest-selling store first** | When a SKU has less warehouse stock than total need, stores are served in order of expected sales. | The same order is used for every SKU. |
| **Send from** | Which warehouse the units come from, e.g. bagalur:27. | Bagalur first, then the shared pools by largest stock. No distance or freight data exists. |
| **Reason** | Why a line was or was not fully sent. | For example: sent in full, partly sent (warehouse short), not sent (no warehouse stock for this SKU). |
| **Proportional allocation** | Splitting stock between stores in proportion to their forecast (largest-remainder rounding). | Tied with probability-based fill in the backtest. |
| **Probability-based fill** | Adding pieces one by one to whichever store has the highest chance that the next piece sells. | Tied with proportional allocation. |
| **Weight mix (35/20/15/15/10/5)** | Your starting idea: predicted size demand 35%, history 20%, momentum 15%, size preference 15%, consistency 10%, colour 5%. | Tested with rough proxies for each factor: 3 to 4 points worse overall and weak on new-to-store items. A guess, not optimal. |
| **Surplus / no-need stock** | Warehouse stock left after the plan. | 767,066 matched units stay: 515,116 where every store need is met and 251,950 in SKUs no store needs. |

## Dashboard

| Term | Meaning | In this project |
|---|---|---|
| **Drill-down** | Click a row to go one level deeper: Category, Style, Colour, Size, SKU. | Each level shows its share of the level above ('% of parent') and of the network. |
| **Share of parent** | A row's value as a percentage of the group it belongs to. | E.g. a style's share of its category. |
| **Precomputed results** | The site only reads JSON files that Python produced; it calculates nothing. | pipeline/10_export_dashboard.py writes them to dashboard/public/data. |
| **Banner** | The strip on top of every page: sales end Oct 2026, stock 27 Nov 2026, restock window 1 to 21 Dec 2026, forecasts are estimates, units only. | Reminds readers what is data and what is estimate. |

## Planned (Phase 6, not built yet)

| Term | Meaning | In this project |
|---|---|---|
| **Lost-sales log** | A simple form a store manager fills when a customer asks for something not available. | Fields: store, date, item or style-colour-size, asked but not available, substitute sold or not, reason. It would mark demand not met, which recorded sales hide. |
| **Fill rate** | Proposed: share of customer requests served from shelf stock. | Needs the lost-sales log to measure. Target would be a proposal, not a fact. |
| **Empty share / broken-size share / slow-stock share** | Proposed KPIs: share of selling items that are Empty, share of style-colours missing a main size, share of stock with no sale in 3 months. | Already measurable from this data (44.9%, 70.6%, 48%). |
| **Weeks of stock** | Proposed: shelf stock divided by weekly rate (same as weeks of cover in the diagnosis). | Used to set replenishment rules. |
| **Pilot (test vs control)** | Proposed: 5 to 8 stores follow the new plan for 6 to 8 weeks while similar stores carry on as usual. | Success criteria would be set before the pilot starts. |

## Roles and health (Stores page)

| Term | Meaning | In this project |
|---|---|---|
| **Role (Core / Opportunity / Review)** | What a product is to one store, judged from that store's own sales of the style and colour. | Set per style + colour in each store; its SKUs inherit it. Core = stable and smooth. Opportunity = growing, seasonal or too new to judge. Review = declining, no recent sales, or fluctuating. |
| **Core** | Stable demand with smooth sales: the store should always carry it. | Direction Stable (within +-25%) and pattern Smooth (ADI below 1.32, CV2 below 0.49). Small by design: few options sell steadily enough every month. |
| **Opportunity** | Products with potential demand: growing, seasonal or too new to judge. | Growing (above +25%); or Stable with Intermittent or Lumpy sales (seasonal); or emerging (too little history but selling). Growing with Intermittent or Lumpy sales is marked lower confidence. |
| **Review** | Products whose demand is weakening or unpredictable and that need an assortment review. | Declining (below -25%), No recent sales (none in Aug-Oct 2026), or Stable with Erratic sales (fluctuating). |
| **Emerging (too little history)** | An option that sells but has fewer than 3 months of history before the latest 3 months, so its direction cannot be judged. | Counted under Opportunity, to monitor. Many options are emerging because most were introduced or the store opened recently. |
| **New to this store** | A style + colour that has never sold in this store but sells elsewhere. | Has no history here, so it gets no role. Listed as a candidate to range. Its SKUs show stock health like any other. |
| **ADI (average demand interval)** | Months observed divided by months with sales, counted from the option's first sale in the store. | ADI below 1.32 means it sells frequently; 1.32 or more means infrequently. Standard cut-off. Needs at least 6 months of life. |
| **CV2 (squared coefficient of variation)** | How much the size of monthly sales varies, among the months that sold: (standard deviation / mean) squared. | Below 0.49 = consistent quantities; 0.49 or more = variable. Standard cut-off. |
| **Pattern (Smooth / Erratic / Intermittent / Lumpy)** | How a product sells, from ADI and CV2. | Smooth = frequent and consistent. Erratic = frequent but variable. Intermittent = infrequent but consistent. Lumpy = infrequent and variable. Insufficient = under 6 months of life. |
| **Direction (Growing / Stable / Declining)** | Where demand is heading: the latest 3 months (Aug-Oct 2026) against the earlier months, up to 6, at least 3. | Growing above +25%, Declining below -25%, otherwise Stable. No sales in the latest 3 months = No recent sales. Aug-Oct includes the festive season and many new stores, so many options read as Growing. |
| **Health (Safe / Risk / Overstock)** | What to do about a SKU's stock: compares shelf plus in-transit stock with the December ML forecast. | Risk = at least 1 unit short of 30 days of forecast. Overstock = at least 1 unit above 90 days of forecast (stock with no demand counts). Safe = in between. Proposed thresholds. |
| **Safe** | Stock is between 30 and 90 days of the December forecast. | Green on the Stores page. |
| **Risk** | Stock is at least 1 unit short of 30 days of the December forecast. | Red. 'Short by' shows the units missing; 'Warehouse can send' shows what the restock plan sends. |
| **Overstock** | Stock is at least 1 unit above 90 days of the December forecast, including stock with no forecast demand. | Blue. 'Above 90 days' shows the extra units. Overstock lists show the lowest demand first. |
| **Days of cover** | Stock on shelf plus in transit divided by the December forecast per day. | Shown as 999+ above 999 days; blank when there is no forecast demand. |
| **Demand covered by stock** | Share of December forecast demand that the current stock could serve: the sum of the smaller of stock and forecast for each SKU, divided by total forecast. | A health score for a card, store, category, size or colour. 100% would mean every SKU has at least its December demand. |
| **Top seller** | An option (style + colour) among those that make up the first 50% of the store's units sold in the last 3 months. | Marked with a star on the Stores page. |
