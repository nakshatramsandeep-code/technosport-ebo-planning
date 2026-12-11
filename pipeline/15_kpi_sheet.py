"""Phase 6d: KPI sheet (xlsx + csv). Baselines are measured from Phase 2/3/4 outputs; targets are PROPOSALS, not facts."""
import json, pandas as pd
O='outputs/phase6/'; k=json.load(open('dashboard/public/data/phase6.json'))['kpi']
rows=[
('Fill rate','Share of customer requests that were served from the shelf.','units sold / (units sold + units lost net, from the lost-sales log)','Lost-sales log (not collected yet) + bills','Not measurable yet. Proxy (availability of selling items) = %.1f%%'%k['availability_pct'],'Set after 4-6 weeks of log data. Interim proxy target: availability >= 75%','Weekly','Needs the log; the proxy only says an item had stock, not that customers asked for it.'),
('Empty share','Share of items that sold in the last 3 months but have 0 on the shelf.','empty store-items / selling store-items (Aug-Oct sellers, latest stock)','Bills + stock snapshot','%.1f%% (stores range 12.1%% to 63.7%%, median 44.3%%)'%k['empty_share_pct'],'Step 1: <= 36% (today\'s best-quartile store). Stretch: <= 25%','Weekly','About 27% of Empty items sold only 1 unit in 3 months: weak signal.'),
('Broken-size share','Share of style-colours (in a store where they sold 3+ units) that lack a main size.','broken store x style-colours / selling store x style-colours','Bills + stock snapshot','%.1f%% (stores range 44.4%% to 85.1%%)'%k['broken_size_pct'],'Step 1: <= 60%. Stretch: <= 45% (today\'s best store)','Weekly','Very sensitive to the rule (up to 90% for regular sellers only): track the trend, not the exact level.'),
('Sell-through','How much of what was available has sold.','units sold / (units sold + units on shelf), 3-month window','Bills + stock snapshot','%.1f%%'%k['sell_through_pct'],'>= 55%','Monthly','Rises if slow stock falls or sales rise; read together with weeks of stock.'),
('Weeks of stock (selling items)','How many weeks the shelf stock of selling items would last at the recent rate.','shelf units of selling items / weekly units sold','Bills + stock snapshot','%.1f weeks (the Keep rule aims at about 3 weeks)'%k['weeks_of_stock_selling_items'],'3 to 5 weeks','Weekly','The network average hides that 45% of selling items have none and some have far too many.'),
('Weeks of stock (all stock)','Same, counting stock in items that did not sell.','all shelf units / weekly units sold (selling items)','Bills + stock snapshot','%.1f weeks'%k['weeks_of_stock_all_stock'],'<= 8 weeks','Monthly','Gap between the two weeks-of-stock numbers is the slow stock.'),
('Slow-stock share','Share of shelf units in items with no sale in the last 3 months.','shelf units with no sale in 3 months / all shelf units','Bills + stock snapshot','%.1f%% (stores range 13%% to 95%%)'%k['slow_stock_share_pct'],'Step 1: <= 35%. Stretch: <= 25%','Monthly','One snapshot: recently delivered stock is counted as slow because there are no delivery dates.'),
('Forecast bias','Whether forecasts run high or low overall.','total forecast / total actual - 1, by store x category, monthly','Forecast backtest, then live forecast vs bills','Backtest 2 months ahead, reconciled model: +3.4%; current rule: +77%','Within +/-10% at store x category','Monthly','Backtest figure, not a live result.'),
('Forecast error (WAPE) store x category','Size of the typical miss at the level where the forecast is stable.','sum |forecast - actual| / sum actual','Forecast backtest, then live','About 21% in the backtest (history-only model, top-down)','<= 25%','Monthly','Item-level WAPE is about 110-120%: do not manage to item-level forecast error.'),
('Lost-sales log compliance (pilot)','Whether stores are actually filling the log.','entries per 1,000 bills, and share of weeks with at least one entry','Lost-sales log + bills','Not collected','Set a baseline in the first 2 weeks of the pilot; aim for >= 80% of weeks with entries','Weekly','A store with no entries is NOT a store with no lost sales.'),
]
cols=['KPI','Plain meaning','Formula','Data needed','Baseline today (measured)','Proposed target (a PROPOSAL, not a fact)','Review','Caveat']
df=pd.DataFrame(rows,columns=cols); df.to_csv(O+'kpi_sheet.csv',index=False)
with pd.ExcelWriter(O+'KPI_SHEET.xlsx',engine='openpyxl') as w:
    df.to_excel(w,sheet_name='KPIs',index=False); ws=w.sheets['KPIs']
    for i,wd in enumerate([26,42,48,30,40,44,10,52],1): ws.column_dimensions[chr(64+i)].width=wd
    from openpyxl.styles import Alignment, Font
    for r in ws.iter_rows():
        for c in r: c.alignment=Alignment(wrap_text=True,vertical='top')
    for c in ws[1]: c.font=Font(bold=True)
    ws.freeze_panes='B2'
import shutil; shutil.copy(O+'KPI_SHEET.xlsx','dashboard/public/files/KPI_SHEET.xlsx'); print('kpi sheet',len(df),'rows')
