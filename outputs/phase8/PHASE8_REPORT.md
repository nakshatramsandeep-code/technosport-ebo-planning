# Phase 8: Demand forecast tab

`pipeline/20_export_forecast.py` writes one file per store (categories, SKU forecast, units to hold and add) and an index of all 86 stores for the top 10.

Network, next 31 days: forecast 357,060 units against an average of 259,126 a month over Aug-Oct 2026 (+37.8%). Units to hold 706,463; units to add 485,911 (same as the Phase 7 stock plan). Category, SKU and store totals tie in every store file.

## Back-test of the forecast idea (simplified: last 3 months x last year's seasonal ratio, per store and style type)
| Cutoff | Forecast for | Store level: forecast WAPE / bias | Store level: last-3-months WAPE / bias | Store x style type: forecast | Store x style type: last 3 months |
|---|---|---|---|---|---|
| end Jul 2026 | Aug-Oct 2026 | 13.8% / +3.2% | 14.5% / +4.7% | 28.1% | 25.9% |
| end Jun 2026 | Jul-Sep 2026 | 16.0% / +2.6% | 13.0% / -3.2% | 30.6% | 26.2% |

31 to 33 stores with enough history. A third cutoff is impossible (data starts Apr 2025, so there is no prior year to take the ratio from).
Reading: at store level the seasonal version is about as good as repeating the last 3 months; at store x style type it is slightly worse. The Dec-Jan winter uplift cannot be tested, so the +37.8% is unproven. The page shows the last-3-month average beside the forecast for that reason.
Not tested: the broken-size correction and the new-option rule (the back-test omits them), and SKU level.

## Festival uplift (added later)
Method and results in `pipeline/21_festival_uplift.py`, table in `festival_uplift.csv`, decision D29. Network forecast moves from 357,060 to 361,880 (+1.35%).
Measured on 10 stores from dated bills: day-of sales ran Christmas 1.56x, New Year Eve 1.46x, Pongal 1.68x, Independence Day 1.57x, Onam 1.48x a normal day. Windows average 1.1x to 1.24x. December's Christmas and New Year add about 5.9% to the month, mostly 22-31 Dec (weekly index 1.11 and 1.22 against 0.97-0.98 earlier), i.e. after the 1-21 Dec restock window.
That 5.9% is already inside the forecast through last year's seasonal ratio, so it is not added again. Only the Diwali calendar shift (+1.3%) is added.
Limits: one year, 10 stores, network level only (no per category effect), 2026 dates unconfirmed, one stock-out effect not removed.
