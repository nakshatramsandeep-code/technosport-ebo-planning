# Lost-sales capture: log, template and how it feeds the model

## Why
Sales data shows only what sold. When an item is not on the shelf, nobody sees the customers who asked for it. Phase 2 can only say that empty items sold at about 30,244 units a week **before** they emptied; it cannot say how much demand was lost. A short log filled by the store team is the only way to measure that.

## The log (one row each time a customer asks for something that is not available)
Template: `LOST_SALES_LOG_TEMPLATE.xlsx` (drop-downs, instructions sheet, 86 stores and 29 categories pre-loaded). A plain `lost_sales_log_template.csv` has the same headers.

| Field | What | Required |
|---|---|---|
| Date | Day the customer asked | Yes |
| Store | Pick from list | Yes |
| Category | Pick from list | Yes |
| SKU, or Style + Colour + Size | The item asked for. The full SKU from the tag is easiest | Yes (one of the two) |
| Units asked | Whole number, 1 or more | Yes |
| Reason not available | Out of stock in store / Size missing / Colour missing / Style never stocked in this store / Item in store but not found / Other | Yes |
| Substitute sold? | No - customer left / Yes - same style other size or colour / Yes - different style | Yes |
| Substitute, Note, Logged by | Free text | No |

The "customer asked but not available" part of the brief is implied by every row (a row exists only for such a case), so there is no yes/no column for it.

Rules for store staff (also in the template): log only real asks that you could not serve; one row per ask; never log sales or price queries; answer the substitute question honestly.

## How it feeds the model
`pipeline/14_lost_sales_ingest.py` reads filled logs, rejects bad rows (unknown store, bad date, SKU not in the item master, missing answers; rejected rows are listed in `lost_sales_rejected_rows.csv`, not dropped silently), and writes `demand_not_met_by_store_sku_month.csv`:

| Column | Meaning |
|---|---|
| units_asked | All pieces customers asked for and did not get |
| units_lost_net | Pieces where the customer left without buying anything (substitute = No). A substituted sale is demand that moved, not demand lost |
| entries | Number of log rows |

Planned use in the forecast (not switched on, because no log exists yet):
1. **Fix the target.** For a store-month where the log is active, training target = units sold + units_lost_net. This lifts the model's demand estimate for items that stocked out.
2. **New features** from the last 3 months of the log: asks last month, asks in 3 months, share lost vs substituted. Built as of each cutoff like every other feature.
3. **Mark censored months.** A store-SKU-month with a logged stock-out is flagged as "demand not met", so the model does not read the low sales as low demand.
4. **Check the diagnosis.** Compare "Empty" items with logged asks: if few Empty items attract asks, the Empty share overstates real harm.
5. **Fill rate KPI** = units sold / (units sold + units_lost_net).

**A store with no entries is not a store with no lost sales.** The ingest also writes `lost_sales_log_coverage.csv` (store-months with any entry). The model must treat "log not active" as unknown, never as zero. Without that, stores that do not fill the log would look like stores that never lose sales.

## Tested
The template's drop-downs were checked in the file. The ingest was run on 3 synthetic rows (not data, not kept): 2 accepted and correctly aggregated (a substituted ask counted as asked but not lost), 1 rejected with the reasons printed (unknown store and unknown SKU).

## Limits
- It captures only asks that staff notice and log. Expect under-reporting; compliance is itself tracked (entries per 1,000 bills).
- Units asked can exceed what one shelf piece would sell; treat the numbers as a signal, not exact demand.
- The log gives no price, so no rupee value.
