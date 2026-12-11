"""Phase 1c: sales-store -> stock-store mapping.
Exact name matches are auto-accepted. The rest use a reviewed manual table (name rules);
each gets a confidence label. Items marked 'ASK' go to the user. Output: store_mapping.csv"""
import pandas as pd
P='data_clean/parquet/'
M=pd.read_parquet(P+'EBO_SKU_x_Store_x_Month_Sold_and_Never_Sold_Master_data___SKU_x_Store_x_Month.parquet')
K=pd.read_parquet(P+'EBO_Stock_report_27_11_2026__EBO_Stock.parquet')
K['q']=pd.to_numeric(K['STOCK QUANTITY'])
ms=M[M.Status=='Sold']
sales=ms.groupby('Store')['Total units'].sum()
stk=K.groupby('OWNER SITE').agg(code=('STORE CODE','first'),site=('SITE_CODE','first'),stock_units=('q','sum'))
# name-rule matches (same place name, different naming style)
RULE={'HSR-EBO':'TSPL HSR STORE','HYD-EBO':'TSPL HYDERABAD','INDORE-EBO':'TSPL INDORE STORE','MYSORE':'TSPL MYSORE',
'PONDY-EBO':'TSPL PONDICHERRY','PUNE-KH-EBO':'TSPL PUNE KH','PUNE-PIM-EBO':'TSPL PUNE PIMPLE','SALEM':'TSPL SALEM',
'TSPL-BALLARI-EBO':'TSPL BALLARI EBO','TSPL-BESANTNGR-EBO':'TSPL BESANT NAGAR EBO','TSPL-CHIKKA-EBO':'TSPL CHIKKAJALA EBO',
'TSPL-DIVINITY-MALL':'TSPL DIVINITY MALL','TSPL-HUBBALI-EBO':'TSPL HUBBALI EBO','TSPL-KOLHAPUR-EBO':'TSPL KOLHAPUR EBO',
'TSPL-METTUPALAYAM-EBO':'TSPL METTUPALAYAM EBO','TSPL-RS PURAM-EBO':'TSPL RS PURAM','TSPL-VIJAYAWADA-EBO':'TSPL VIJAYAWADA EBO'}
ASK={'TSPL-TUP':('TSPL TIRUPPUR','TUP is an abbreviation; stock code is Tiruppur_1. Likely but not certain.'),
     'TSPL-EMALL-EBO':(None,'No obvious stock name. Remaining unmatched stock stores: see list. Needs your input.'),
     'TSPL DHAVANGIRI EBO':('TSPL DAVANAGERE EBO','Spelling variant (stock code for Davanagere is "Dhavangiri"), but sales ALSO has a separate TSPL DAVANAGERE EBO store.')}
rows=[]
for s,u in sales.items():
    if s in stk.index: rows.append((s,s,'exact','high','',u))
    elif s in RULE: rows.append((s,RULE[s],'name rule','high','',u))
    elif s in ASK: rows.append((s,ASK[s][0],'guess','ASK',ASK[s][1],u))
    else: rows.append((s,None,'none','ASK','no candidate',u))
df=pd.DataFrame(rows,columns=['sales_store','stock_store','method','confidence','note','sales_units'])
chk=df.dropna(subset=['stock_store']); dup=chk[chk.duplicated('stock_store',keep=False)]
print('stock store used twice:\n',dup[['sales_store','stock_store']])
df['stock_code']=df.stock_store.map(stk.code); df['stock_units']=df.stock_store.map(stk.stock_units)
df.to_csv('outputs/phase1/store_mapping.csv',index=False)
print(df.method.value_counts()); print(df[df.confidence=='ASK'].to_string())
left=sorted(set(stk.index)-set(df.stock_store.dropna()))
print('\nstock stores not mapped to any sales store:'); print(stk.loc[left])
# first/last sale month per store (proxy for opening)
MC=[c for c in M.columns if c[-4:].isdigit() and c[:3].isalpha() and len(c)==8]
st=ms.groupby('Store')[MC].sum(); first=st.apply(lambda r: next((c for c in MC if r[c]>0),None),axis=1)
print('\nstores with first sale month:'); print(first.value_counts().reindex(MC).dropna().astype(int).to_string())
