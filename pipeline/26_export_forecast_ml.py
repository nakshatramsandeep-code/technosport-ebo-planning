"""Phase 9d: "Demand forecast" tab data, now driven by the ML forecast (one small file per store plus an index and an accuracy file).

BEST OF BOTH, ML ONLY FOR DEMAND:
  demand  = ML full-month forecast for Dec 2026 (outputs/phase9, XGBoost, reconciled to the store x category forecast) x the category season number
            (same rule as the Restock plan: Dec vs Aug-Oct of last year, only for categories with >= 450 units a month base, clipped 0.5-2.5)
  hold    = the method document's policy applied to that ML demand: only the options the store carries (outputs/phase7), cover days per option
            (90 heroes / 45 / 30), spread over the option's valid sizes in proportion to the ML SKU forecast
  add     = hold - on shelf - in transit, SKU by SKU (only where the store's stock is known)
Also writes accuracy.json: the back-test of this forecast against the actual units of Aug, Sep and Oct 2026."""
import pandas as pd, numpy as np, json, os
O7='outputs/phase7/'; O9='outputs/phase9/'; DD='dashboard/public/data/'; os.makedirs(DD+'forecast',exist_ok=True)
DAYS=31; MIN_SKU_FC=0.5; SEASON_MIN_BASE=450; SEASON_CLIP=(0.5,2.5)
_sj=json.load(open(DD+'stores.json')); st=pd.DataFrame(_sj['rows'],columns=_sj['cols']); sid=dict(zip(st.Store,st.id)); info=st.set_index('Store')
D=pd.read_parquet('data_clean/dim_sku.parquet').drop_duplicates('SKU').copy()
bad=D.Style.isin(['UNKNOWN'])|D.Colour.isna()|D.Size.isna()
D.loc[bad,'Style']=D.loc[bad,'SKU'].str[2:-6]; D.loc[bad,'Colour']=D.loc[bad,'SKU'].str[-6:-3]; D.loc[bad,'Size']=D.loc[bad,'SKU'].str[-3:]
D['opt']=D.SKU.str[:2]+D.Style.astype(str)+'|'+D.Colour.astype(str)
SIZE_LABEL={'SML':'S','MED':'M','LAR':'L','XLR':'XL'}
def lab(s): s=str(s); return 'Size unknown' if s=='Unmapped' else SIZE_LABEL.get(s,s[:-2] if s.endswith('.0') else s)
def r1(x): return None if x is None or (isinstance(x,float) and np.isnan(x)) else round(float(x),1)
# ---- ML forecast x season
F=pd.read_parquet(O9+'forecast_dec2026_fullmonth.parquet'); F=F[F.Store.isin(sid)].merge(D[['SKU','Style','Colour','Size','opt']],on='SKU',how='left')
sn=pd.read_csv('outputs/phase3/season_numbers.csv'); sn['season']=np.where(sn.avg_Aug_Oct_2025>=SEASON_MIN_BASE,sn.season_Dec.clip(*SEASON_CLIP),1.0); season=dict(zip(sn.Category,sn.season.fillna(1.0)))
F['season']=F.Category.map(season).fillna(1.0); F['fc']=F.pred_rcat.astype(float)*F.season
# ---- actual sales (last 3 months) per store x SKU
SKm=pd.read_parquet(O7+'sku_monthly.parquet'); SKm.columns=[c if c in('Store','SKU') else int(c) for c in SKm.columns]
SKm=SKm[['Store','SKU',16,17,18]].merge(D[['SKU','Category']],on='SKU',how='left'); SKm['l3']=SKm[16]+SKm[17]+SKm[18]
SALES={(a,b):(x,y,z) for a,b,x,y,z in zip(SKm.Store,SKm.SKU,SKm[16],SKm[17],SKm[18])}
# ---- stock on shelf / in transit
STK=pd.read_parquet('outputs/phase2/store_item_status.parquet',columns=['Store','SKU','on_hand','in_transit']); STK['Store']=STK.Store.astype(str)
STKD={(a,b):(c,d_) for a,b,c,d_ in zip(STK.Store,STK.SKU,STK.on_hand,STK.in_transit)}; stock_stores=set(STK.Store)
# ---- hold: the document's carried options, cover days and valid sizes, applied to ML demand
R=pd.read_parquet(O7+'options.parquet',columns=['Store','opt','category','doh','carried','units_l3']); S=pd.read_parquet(O7+'skus.parquet',columns=['Store','opt','SKU','planned'])
Rc=R[R.carried==True][['Store','opt','doh']]
fopt=F.groupby(['Store','opt']).fc.sum().rename('fopt').reset_index()
H=S.merge(Rc,on=['Store','opt'],how='inner').merge(fopt,on=['Store','opt'],how='left').merge(F[['Store','SKU','fc']],on=['Store','SKU'],how='left')
H['fopt']=H.fopt.fillna(0); H['fc']=H.fc.fillna(0)
wsum=H.groupby(['Store','opt']).fc.transform('sum'); psum=H.groupby(['Store','opt']).planned.transform('sum')
H['share']=np.where(wsum>0,H.fc/wsum.replace(0,np.nan),np.where(psum>0,H.planned/psum.replace(0,np.nan),0.0)); H['share']=H.share.fillna(0)
H['hold']=np.round(H.fopt/DAYS*H.doh*H.share).astype(int)
HOLD={(a,b):h for a,b,h in zip(H.Store,H.SKU,H.hold)}
OPTS=R[R.carried==True].groupby(['Store','category']).size().to_dict()
cache={}
def r_(x): return x
index=[]; tot=dict(fc=0.0,hold=0,add=0)
AC=pd.read_csv(O9+'accuracy_by_store.csv')
MONTHS=['Aug 2026','Sep 2026','Oct 2026']
for store,g in F.groupby('Store'):
    i=int(sid[store]); stock_known=store in stock_stores
    g=g.copy(); g['hold']=[HOLD.get((store,s),0) for s in g.SKU]
    if stock_known:
        sh=[STKD.get((store,s),(0.0,0.0)) for s in g.SKU]; g['on_hand']=[a for a,b in sh]; g['in_transit']=[b for a,b in sh]; g['add']=np.maximum(0,g.hold-g.on_hand-g.in_transit)
    sm=SKm[SKm.Store==store]; cats=sorted(g.Category.unique(),key=lambda c:-g[g.Category==c].fc.sum()); ci={c:k for k,c in enumerate(cats)}
    cat_rows=[]
    for c in cats:
        a=g[g.Category==c]; s_=sm[sm.Category==c]
        cat_rows.append(dict(category=c,forecast=r1(a.fc.sum()),avg3=r1(s_.l3.sum()/3),last_month=r1(s_[18].sum()),hold=int(a.hold.sum()),add=(int(a['add'].sum()) if stock_known else None),options=int(OPTS.get((store,c),0)),season=float(season.get(c,1.0))))
    rows=[]; omitted={c:0.0 for c in cats}
    for r in g.itertuples():
        if r.fc<MIN_SKU_FC and r.hold==0: omitted[r.Category]+=r.fc; continue
        s16,s17,s18=SALES.get((store,r.SKU),(0,0,0))
        rows.append([r.SKU,r.Style,r.Colour,lab(r.Size),ci[r.Category],r1(r.fc),r1(s18),r1((s16+s17+s18)/3),int(r.hold),int(r.on_hand) if stock_known else None,int(r.in_transit) if stock_known else None,int(r.add) if stock_known else None,int(bool(r.is_new))])
    cols=['sku','style','colour','size','cat','forecast','last_month','avg3','hold','on_hand','in_transit','add','new']
    fc_tot=float(g.fc.sum()); a3=float(sm.l3.sum()/3); hold=int(g.hold.sum()); add=int(g['add'].sum()) if stock_known else None
    # past accuracy for this store (forecast made 2 and 1 month earlier vs what actually sold)
    a_=AC[AC.Store==store]; acc=[]
    for mth in MONTHS:
        x2=a_[(a_.month==mth)&(a_.h==2)]; x1=a_[(a_.month==mth)&(a_.h==1)]
        if len(x2)+len(x1)==0: continue
        act=float((x2 if len(x2) else x1).actual.iloc[0])
        acc.append(dict(month=mth,actual=r1(act),ml2=r1(x2.ml.iloc[0]) if len(x2) else None,ml1=r1(x1.ml.iloc[0]) if len(x1) else None,avg3=r1(x2.avg3.iloc[0]) if len(x2) else None))
    summ=dict(store=store,id=i,forecast=r1(fc_tot),avg3=r1(a3),last_month=r1(sm[18].sum()),change=r1(100*(fc_tot/a3-1)) if a3>0 else None,per_day=r1(fc_tot/DAYS),hold=hold,add=add,
              cover_days=r1(hold/(fc_tot/DAYS)) if fc_tot>0 else None,options=int(sum(c['options'] for c in cat_rows)),stock_known=stock_known,stock_unconfirmed=(store=='TSPL-TUP'),
              months_observed=int(info.loc[store,'months_observed']),cohort=info.loc[store,'cohort'],new_share=r1(100*g[g.is_new].fc.sum()/fc_tot) if fc_tot>0 else None)
    out=dict(summary=summ,categories=cat_rows,omitted={c:r1(v) for c,v in omitted.items()},accuracy=acc,skus=dict(cols=cols,rows=rows))
    open(f'{DD}forecast/{i}.json','w').write(json.dumps(out,separators=(',',':'))); index.append(summ)
    tot['fc']+=fc_tot; tot['hold']+=hold; tot['add']+=(add or 0)
idx=pd.DataFrame(index); idx['rank']=idx.forecast.rank(ascending=False,method='first').astype(int)
json.dump(dict(cols=list(idx.columns),rows=idx.sort_values('rank').values.tolist(),days=DAYS,month='December 2026'),open(DD+'forecast_index.json','w'),separators=(',',':'),default=lambda o:None if pd.isna(o) else (o.item() if hasattr(o,'item') else o))
idx.to_csv(O9+'forecast_by_store.csv',index=False)
# ---- accuracy.json (global back-test summary)
Rl=pd.read_csv(O9+'accuracy_long.csv'); LV=['item','store x style-colour','store x category','store','network','store hit +-20%','store median abs err','coverage at equal shelf stock']
NAME={'p_v2_rcat':'ML forecast (final)','p_formula':'Formula (3-month rate x last year\'s seasonal ratio)','p_avg3':'3-month average','p_last':'Last month','p_avg6':'6-month average'}
head={}
for h in (1,2):
    t=Rl[(Rl.h==h)&Rl.method.isin(NAME)&Rl.level.isin(LV)].groupby(['method','level']).wape.mean().unstack('level')
    head[str(h)]=[dict(method=NAME[m],**{lv:(None if pd.isna(t.loc[m,lv]) else round(float(t.loc[m,lv]),4)) for lv in LV if lv in t.columns}) for m in NAME if m in t.index]
VNAME={'p_v0':'ML, Phase-3 features','p_v1':'ML + size-curve and style-colour features','p_v2':'ML + tuned settings','p_v2_rcat':'... reconciled to store x category (final)','p_v2_rsc':'... reconciled to store x style-colour','p_v2_rcat_bc':'... reconciled + store bias correction','p_v2_rcat_blend':'... blended with 3-month average'}
var={}
for h in (1,2):
    t=Rl[(Rl.h==h)&Rl.method.isin(VNAME)&Rl.level.isin(['item','store x style-colour','store x category','store','network'])].groupby(['method','level']).wape.mean().unstack('level')
    fl=float(Rl[(Rl.h==h)&Rl.method.str.startswith('noise floor')].wape.mean())
    var[str(h)]=dict(rows=[dict(method=VNAME[m],**{lv:round(float(t.loc[m,lv]),4) for lv in t.columns}) for m in VNAME if m in t.index],noise_floor_item=round(fl,4))
bym=AC[AC.h==2].groupby('month')[['actual','ml','avg3','formula']].sum().reindex(MONTHS); bym1=AC[AC.h==1].groupby('month')[['actual','ml','avg3','formula']].sum().reindex(MONTHS)
json.dump(dict(headline=head,variants=var,network_by_month={'2':bym.round(0).reset_index().to_dict('records'),'1':bym1.round(0).reset_index().to_dict('records')},
               note='WAPE = total absolute error as a share of actual units (lower is better). Averages of Aug, Sep, Oct 2026. h=2: forecast made 2 months earlier (the horizon of the December forecast); h=1: 1 month earlier.'),open(DD+'accuracy.json','w'),separators=(',',':'))
print('stores',len(idx),' Dec ML forecast (with season)',round(tot['fc']),' hold',tot['hold'],' add',tot['add'])
print(idx.sort_values('forecast',ascending=False).head(10)[['store','forecast','avg3','change','hold','add']].to_string(index=False))
print('MB',round(sum(os.path.getsize(DD+'forecast/'+f) for f in os.listdir(DD+'forecast'))/1e6,1))
