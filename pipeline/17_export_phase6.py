"""Phase 6f: export the Phase 6 documents and tables for the dashboard's 'Case extras' page."""
import json, pandas as pd
O='outputs/phase6/'; D='dashboard/public/data/'
docs={k:open(O+f,encoding='utf-8').read() for k,f in [('report','PHASE6_REPORT.md'),('lost','LOST_SALES_CAPTURE.md'),('kpi','KPI_AND_REPLENISHMENT_RULES.md'),('pilot','PILOT_PLAN.md'),('process','PROCESS_CURRENT_STATE.md')]}
k=pd.read_csv(O+'kpi_sheet.csv'); p=pd.read_csv(O+'pilot_store_pairs.csv')
p=p[['pair','role','store','units_3m','empty_pct','broken_sizes_pct','no_sale_stock_pct','on_hand','units_need','units_send','unmet','months_observed']]
t=lambda df:{'cols':list(df.columns),'rows':json.loads(df.to_json(orient='values'))}
json.dump(dict(docs=docs,kpis=t(k),pairs=t(p)),open(D+'extras.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); print('extras exported')
