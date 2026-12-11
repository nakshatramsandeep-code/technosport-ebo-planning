"""Phase 6b: builds the lost-sales log template (xlsx with drop-downs + csv header). A store manager fills ONE row each time a customer asks for something that is not available."""
import json, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
O='outputs/phase6/'
stores=json.load(open('dashboard/public/data/manifest.json'))['stores']
cats=sorted(c for c in pd.read_parquet('data_clean/dim_sku.parquet').Category.dropna().unique() if c not in ('UNKNOWN','Unmapped'))
reasons=['Out of stock in store','Size missing (other sizes of this style-colour available)','Colour missing (other colours of this style available)','Style never stocked in this store','Item in store but not on shelf / not found','Other (write in Note)']
subs=['No - customer left without buying','Yes - same style, other size or colour','Yes - different style']
cols=[('Date','Date the customer asked (dd-mm-yyyy)'),('Store','Pick from the list'),('Category','Pick from the list'),('Style','Style code, e.g. OR39 (leave blank if you fill the SKU)'),('Colour','Colour code, e.g. BLK (leave blank if you fill the SKU)'),('Size','Size code, e.g. MED, LAR, 2XL (leave blank if you fill the SKU)'),('SKU (optional)','Full SKU from the tag, e.g. MPOR39BLK2XL. Easiest: fill this OR Style+Colour+Size'),('Units asked','How many pieces the customer wanted (whole number)'),('Reason not available','Pick from the list'),('Substitute sold?','Pick from the list'),('Substitute style/colour/size (optional)','What they bought instead'),('Note (optional)','Anything useful'),('Logged by','Your name or initials')]
wb=Workbook(); ws=wb.active; ws.title='Log'; ins=wb.create_sheet('Instructions',0); ls=wb.create_sheet('Lists')
hdr=PatternFill('solid',fgColor='DCE6F2')
for i,(c,h) in enumerate(cols,1):
    ws.cell(1,i,c).font=Font(bold=True); ws.cell(1,i).fill=hdr; ws.cell(2,i,h).font=Font(italic=True,color='666666'); ws.column_dimensions[ws.cell(1,i).column_letter].width=24
ws.freeze_panes='A3'
for i,v in enumerate(stores,1): ls.cell(i,1,v)
for i,v in enumerate(cats,1): ls.cell(i,2,v)
for i,v in enumerate(reasons,1): ls.cell(i,3,v)
for i,v in enumerate(subs,1): ls.cell(i,4,v)
ls['F1']='Lists used by the drop-downs on the Log sheet. Do not edit.'
def dv(kind,formula,col,msg):
    d=DataValidation(type=kind,formula1=formula,allow_blank=True,showErrorMessage=True,errorTitle='Check this cell',error=msg); ws.add_data_validation(d); d.add(f'{col}3:{col}2000')
dv('date','36526','A','Enter a real date, e.g. 14-12-2026')
dv('list',f'=Lists!$A$1:$A${len(stores)}','B','Pick the store from the list')
dv('list',f'=Lists!$B$1:$B${len(cats)}','C','Pick the category from the list')
dv('whole','1','H','Whole number, 1 or more')
ws.data_validations.dataValidation[-1].operator='greaterThanOrEqual'
dv('list',f'=Lists!$C$1:$C${len(reasons)}','I','Pick the reason from the list')
dv('list',f'=Lists!$D$1:$D${len(subs)}','J','Pick from the list')
txt=["LOST-SALES LOG: how to fill it (takes about 20 seconds per entry)",
"",
"WHEN: every time a customer asks for an item and you cannot sell it because it is not available (not on the shelf, wrong size, wrong colour, never stocked).",
"WHAT NOT TO LOG: sales you made, returns, price queries, or items that were available but the customer did not like.",
"ONE ROW per ask. If two customers ask for the same item, that is two rows (or one row with Units asked = 2 if it was one customer).",
"REQUIRED: Date, Store, Category, Units asked, Reason, Substitute sold?, and EITHER the full SKU from the tag (easiest) OR Style + Colour + Size.",
"Always log the substitute question honestly: 'Yes' means the customer bought something else instead. This tells the planners whether demand moved to another item or was really lost.",
"",
"WHY IT MATTERS: sales data only shows what sold. When an item is out of stock, its demand is invisible. This log is the only record of that hidden demand. Planners use it to (1) correct the sales history, (2) restock the items customers ask for, and (3) measure fill rate.",
"",
"SEND: save the file once a week (or when the month ends) and send it to the planning team. Keep one file per store.",
"",
"EXAMPLES (do not copy; they only show the style):",
"  14-12-2026 | HSR-EBO | Trackpants | style OR39 | colour BLK | size 2XL | 1 | Size missing | No - customer left without buying",
"  15-12-2026 | HSR-EBO | Jacket | SKU MJPM86BLKLAR | 1 | Out of stock in store | Yes - same style, other size or colour"]
for i,t in enumerate(txt,1): ins.cell(i,1,t)
ins['A1'].font=Font(bold=True,size=13); ins.column_dimensions['A'].width=150
for r in ins.iter_rows():
    for c in r: c.alignment=Alignment(wrap_text=True,vertical='top')
wb.save(O+'LOST_SALES_LOG_TEMPLATE.xlsx')
pd.DataFrame(columns=[c for c,_ in cols]).to_csv(O+'lost_sales_log_template.csv',index=False)
import shutil,os; os.makedirs('dashboard/public/files',exist_ok=True); shutil.copy(O+'LOST_SALES_LOG_TEMPLATE.xlsx','dashboard/public/files/LOST_SALES_LOG_TEMPLATE.xlsx')
print('template written:',len(stores),'stores,',len(cats),'categories')
