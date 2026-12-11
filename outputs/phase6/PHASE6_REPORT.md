# Phase 6: case extras (for your review)

All four extras are built. Everything that is not measured from the data is labelled as a proposal or an assumption.

| Extra | File | Status |
|---|---|---|
| **Lost-sales capture** | `LOST_SALES_LOG_TEMPLATE.xlsx`, `lost_sales_log_template.csv`, `LOST_SALES_CAPTURE.md`, `pipeline/14_lost_sales_ingest.py` | Template and ingest built and tested on 3 synthetic rows. No real log exists yet. |
| **Replenishment rules and KPIs** | `KPI_SHEET.xlsx`, `kpi_sheet.csv`, `KPI_AND_REPLENISHMENT_RULES.md` | 10 KPIs with measured baselines; 11 proposed rules; targets are proposals. |
| **Pilot plan** | `PILOT_PLAN.md`, `pilot_store_pairs.csv` | 6 matched pairs (6 test, 6 control), 8 weeks, success criteria proposed. |
| **Current-state process** | `PROCESS_CURRENT_STATE.svg`, `PROCESS_CURRENT_STATE.md` | Evidence, assumptions and gaps marked. No interview evidence exists. |

Dashboard: new "Case extras" page shows all of them, with downloads.

## What stands out
- **Baselines today:** empty share 44.9%, broken-size share 70.6%, sell-through 48.6%, 6.4 weeks of stock on selling items (the Keep rule aims at about 3), 48.3% of shelf stock has not sold in 3 months.
- **Fill rate cannot be measured yet.** Only the lost-sales log can measure it; the proxy (items with stock) is 55.1%.
- **The pilot can prove availability gains, not a small sales uplift.** With 6 pairs, a sales uplift below about 18% is lost in the noise. So sales is a guardrail, and the primary success measure is the Empty share.
- **The pilot needs data that does not exist:** weekly stock snapshots by SKU and delivery dates.
- **The test stores can only get 60% of their need** even with first claim on warehouse stock; the rest needs buying.

## Assumptions and open points
1. Test/control assignment is random inside pairs (seed 2026); the pairs themselves are my data-based proposal.
2. All KPI targets, rules and success thresholds are proposals; nobody at TechnoSport has agreed them.
3. The "current rule" is the brief's baseline, not a documented company practice.
4. The pilot start date and who runs it are not decided.
5. Phase 6 is the last phase in the brief; "Later" items (live uploads, database, AI layer, festival calendar, weather and region) remain out of scope.

Code: `pipeline/12_phase6_kpis_pilot.py`, `13_lost_sales_template.py`, `14_lost_sales_ingest.py`, `15_kpi_sheet.py`, `16_process_svg.py`, `17_export_phase6.py`.
