# Phase 9: ML-only demand forecast, tested against actual months
Full-month XGBoost forecast (target = units in the whole month). Test months Aug, Sep, Oct 2026, trained only on earlier months.
Average of the three months, forecast made 2 months ahead (the December horizon):
| Method | Network | Store | Stores within 20% | Store x category | SKU | Sales covered at equal shelf stock |
|---|---|---|---|---|---|---|
| ML (final) | 8.1% | 20.5% | 61.3% | 32.6% | 138.3% | 48.9% |
| Formula (3m rate x last year's seasonal ratio, category level) | 10.6% | 32.8% | 36.1% | 40.4% | 148.0% | 38.6% |
| 3-month average | 10.4% | 32.2% | 37.8% | 39.2% | 147.6% | 38.8% |
One month ahead: ML store error 13.5% vs formula 19.9%; coverage 58.8% vs 45.0%.
Item-level error: a forecast that knew every SKU's true mean would still miss about 94% (1 month) to 100% (2 months) of units by chance. Tried: extra features, tuned settings, reconciliation at two levels, blending, bias correction. Reconciling to store x category helps most; the rest moves SKU error by 1-2 points.
Limits: the formula baseline is a category-level approximation and Aug-Oct has no winter, so the winter uplift (a category season number from last year) is untested. First-month stores: error about 58% vs 12% for established stores; capping did not help.
Code: pipeline/23 to 26. Data: outputs/phase9/. Dashboard: Demand forecast tab and accuracy.json.
