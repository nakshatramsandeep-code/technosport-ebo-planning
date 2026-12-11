"""Phase 7b: export the store stock plan (output of 18_store_method.py) as one small JSON per store for the dashboard.

Top level per store: groups (Men Upper Wear ...) -> style types (Crew / Round Neck ...) -> colours and the size curve.
SKU detail is inside each option and is only shown when the user clicks.
"""
import pandas as pd, numpy as np, json, os

O = 'outputs/phase7/'; DD = 'dashboard/public/data/'; os.makedirs(DD + 'plan', exist_ok=True)
R = pd.read_parquet(O + 'options.parquet'); S = pd.read_parquet(O + 'skus.parquet')
P = json.load(open(O + 'params.json'))
SK = pd.read_parquet(O + 'sku_monthly.parquet'); SK.columns = [c if c in ('Store', 'SKU') else int(c) for c in SK.columns]
D = pd.read_parquet('data_clean/dim_sku.parquet').drop_duplicates('SKU')
STK = pd.read_parquet('outputs/phase2/store_item_status.parquet', columns=['Store', 'SKU', 'on_hand', 'in_transit']); STK['Store'] = STK.Store.astype(str)
stores = json.load(open(DD + 'stores.json')); sc = stores['cols']; st = pd.DataFrame(stores['rows'], columns=sc)
sid = dict(zip(st.Store, st.id)); info = st.set_index('Store')
D_L3 = 92.0
SIZE_LABEL = {'SML': 'S', 'MED': 'M', 'LAR': 'L', 'XLR': 'XL'}
def lab(s): s = str(s); return 'Size unknown' if s == 'Unmapped' else SIZE_LABEL.get(s, s[:-2] if s.endswith('.0') else s)

# size curve window: last 6 months (May-Oct 2026), per store x group x style type x size (units sold)
# re-derive group/style_type per SKU from the options table (opt -> group,type) and the SKU's option key
optkey = D.assign(opt=lambda d: d.SKU.str[:2] + d.Style.astype(str) + '|' + d.Colour.astype(str))[['SKU', 'opt', 'Size']]
gt = R[['opt', 'group', 'style_type', 'Colour']].drop_duplicates('opt')
SKc = SK[['Store', 'SKU'] + list(range(13, 19))].copy(); SKc['u6'] = SKc[list(range(13, 19))].sum(axis=1)
SKc = SKc[SKc.u6 > 0].merge(optkey, on='SKU', how='left').merge(gt, on='opt', how='left')
SKc['size_lab'] = SKc.Size.map(lab)

def r1(x, n=1): return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)
manifest = {}
SKIPPED = [x for x in R.Store.unique() if x not in sid]; print('not exported (no stock match, empty plan):', SKIPPED)
for store, g in R.groupby('Store'):
    if store not in sid: continue
    i = int(sid[store]); s = S[S.Store == store]; stock_known = bool(s.on_hand.notna().any())
    gs = sorted(g.group.unique(), key=lambda x: -g[g.group == x].units_l3.sum()); gi = {x: k for k, x in enumerate(gs)}
    types = g.groupby(['group', 'style_type']).units_l3.sum().reset_index().sort_values(['group', 'units_l3'], ascending=[True, False])
    ts = [(r.group, r.style_type) for r in types.itertuples()]; ti = {x: k for k, x in enumerate(ts)}
    car = g[g.carried]
    # ---- plan units per option / per size
    s2 = s.merge(g[['opt', 'group', 'style_type', 'Colour']], on='opt', how='left')
    tot_l3 = g.units_l3.sum(); tot_plan = s.planned.sum()
    # ---- groups
    grp = []
    for x in gs:
        a = g[g.group == x]; b = s2[s2.group == x]; c = car[car.group == x]
        grp.append(dict(g=x, sold=r1(a.units_l3.sum(), 0), sold_share=r1(100 * a.units_l3.sum() / tot_l3 if tot_l3 else 0), plan=int(b.planned.sum()), plan_share=r1(100 * b.planned.sum() / tot_plan if tot_plan else 0),
                        options=int(len(c)), hero=int(c.hero.sum()), selling=int((a.units_l3 > 0).sum()), required=(None if not stock_known else int(b.required.sum())),
                        on_hand=(None if not stock_known else int(b.on_hand.fillna(0).sum() + b.in_transit.fillna(0).sum()))))
    # ---- style types with colours and size curve
    ty = []
    sc6 = SKc[SKc.Store == store]
    for (x, t) in ts:
        a = g[(g.group == x) & (g.style_type == t)]; b = s2[(s2.group == x) & (s2.style_type == t)]; c = car[(car.group == x) & (car.style_type == t)]
        gsold = g[g.group == x].units_l3.sum()
        col = a.groupby('Colour').units_l3.sum().sort_values(ascending=False); col = col[col > 0]
        top = [[k, r1(v, 0)] for k, v in col.head(10).items()]; oth = float(col.iloc[10:].sum())
        cv = sc6[(sc6.group == x) & (sc6.style_type == t)].groupby('size_lab').u6.sum()
        cv = cv[cv > 0]; curve = [[k, r1(100 * v / cv.sum())] for k, v in cv.items()] if cv.sum() > 0 else []
        ps = b.groupby('size_lab').planned.sum()
        ty.append(dict(g=gi[x], t=t, sold=r1(a.units_l3.sum(), 0), share_of_group=r1(100 * a.units_l3.sum() / gsold if gsold else 0), plan=int(b.planned.sum()), options=int(len(c)), hero=int(c.hero.sum()),
                       required=(None if not stock_known else int(b.required.sum())), colours=top, colours_other=r1(oth, 0), curve=curve, plan_sizes=[[k, int(v)] for k, v in ps.items()]))
    # ---- options (carried) with their SKU rows
    ss = s.sort_values(['opt', 'size_ord']); by_opt = {k: v for k, v in ss.groupby('opt')}
    orows = []
    for r in car.sort_values('plan_units', ascending=False).itertuples():
        sk = by_opt.get(r.opt)
        sizes = [] if sk is None else [[q.size_lab, int(q.planned), None if pd.isna(q.on_hand) else int(q.on_hand), None if pd.isna(q.in_transit) else int(q.in_transit), None if pd.isna(q.required) else int(q.required), q.SKU] for q in sk.itertuples()]
        orows.append([r.Style, r.Colour, gi[r.group], ti[(r.group, r.style_type)], r.category, r.desc, r.movement, r.pattern, r.direction, int(r.hero), r1(r.units_l3, 0), round(float(r.rate), 3), round(float(r.season_factor), 2),
                      int(r.doh), int(0 if pd.isna(r.planned_sku) else r.planned_sku), None if pd.isna(r.required) or not stock_known else int(r.required), int(r.is_new), r.rate_basis, r.sleeve, r.fit, int(bool(r.valid)), sizes])
    ocols = ['style', 'colour', 'g', 't', 'category', 'desc', 'movement', 'pattern', 'direction', 'hero', 'sold_3m', 'rate_day', 'season', 'doh', 'plan', 'required', 'is_new', 'rate_basis', 'sleeve', 'fit', 'valid', 'sizes']
    dr = g[g.eligible & ~g.carried].sort_values('rate', ascending=False)
    drows = [[r.Style, r.Colour, gi[r.group], ti[(r.group, r.style_type)], r.category, r.movement, r.pattern, r.direction, int(r.hero), r1(r.units_l3, 0), round(float(r.rate), 3), int(r.plan_units)] for r in dr.itertuples()]
    dcols = ['style', 'colour', 'g', 't', 'category', 'movement', 'pattern', 'direction', 'hero', 'sold_3m', 'rate_day', 'would_plan']
    # ---- stock outside the plan
    stk = STK[STK.Store == store]; oh_all = float(stk.on_hand.sum() + stk.in_transit.sum()) if stock_known else None
    oh_plan = float(s.on_hand.fillna(0).sum() + s.in_transit.fillna(0).sum()) if stock_known else None
    rate_tot = float(g.rate.sum()); disp = int(len(car) * P['DISPLAY_UNITS'])
    summ = dict(store=store, id=i, months_observed=int(info.loc[store, 'months_observed']), cohort=info.loc[store, 'cohort'], first_sale=info.loc[store, 'first_sale'],
                options_history=int(len(g)), options_selling=int((g.units_l3 > 0).sum()), options_eligible=int(g.eligible.sum()), options_carried=int(len(car)), carried_hero=int(car.hero.sum()),
                eligible_dropped=int((g.eligible & ~g.carried).sum()), sold_3m=r1(tot_l3, 0), sold_per_day=r1(tot_l3 / D_L3), forecast_per_day=r1(rate_tot), store_target=int(round(float(g.store_target.iloc[0]))),
                planned_units=int(tot_plan), planned_days=r1(tot_plan / rate_tot if rate_tot > 0 else 0), display_units=disp, total_stock_over_display=r1(tot_plan / disp if disp else 0),
                implied_area_display=int(round(disp / P['DENSITY_DISPLAY'])), implied_area_total=int(round(tot_plan / P['DENSITY_TOTAL'])),
                valid_share=r1(100 * car.valid.mean() if len(car) else 0), required=(int(s.required.sum()) if stock_known else None), on_hand_in_plan=(None if oh_plan is None else int(oh_plan)),
                on_hand_total=(None if oh_all is None else int(oh_all)), stock_known=stock_known, stock_unconfirmed=(store == 'TSPL-TUP'),
                fast_units=int(s.merge(g[['opt', 'movement']], on='opt').query("movement=='Fast'").planned.sum()), medium_units=int(s.merge(g[['opt', 'movement']], on='opt').query("movement=='Medium'").planned.sum()),
                broken_size_options=int(car.broken_size.sum()), season_from_network=int((car.season_src == 'network').sum()))
    out = dict(summary=summ, groups=grp, types=ty, options=dict(cols=ocols, rows=orows), dropped=dict(cols=dcols, rows=drows))
    open(f'{DD}plan/{i}.json', 'w').write(json.dumps(out, separators=(',', ':'), default=lambda o: None if o is None else float(o)))
    manifest[store] = summ

pd.DataFrame(manifest.values()).to_csv(O + 'store_plan_summary.csv', index=False)
json.dump(dict(params=P, rules=[
    ['Valid option', 'L and XL, plus M or 2XL, at least 3 sizes'], ['Display units per option', P['DISPLAY_UNITS']], ['Eligible if display sells within', f"{P['DISPLAY_DAYS']} days"],
    ['Days on hand: hero styles', P['DOH_HERO']], ['Days on hand: Smooth / Intermittent', P['DOH_STEADY']], ['Days on hand: Erratic / Lumpy / new', P['DOH_VARIABLE']], ['Days on hand: whole store', P['STORE_DOH']],
    ['Hero styles', f"top {int(P['HERO_SHARE']*100)}% of the store's styles by forecast demand"], ['Movement', 'Fast = top 60% of store units, Medium = next 30%, Slow = last 10%'],
    ['Demand basis', 'last 3 months (92 days), x same-period-last-year factor (0.5 to 2.0); prior 6 months if L/XL went missing']]),
    open(DD + 'plan_params.json', 'w'), separators=(',', ':'))
tot = sum(os.path.getsize(DD + 'plan/' + f) for f in os.listdir(DD + 'plan')) / 1e6
print('stores', len(manifest), ' plan files MB', round(tot, 1))
h = manifest['HSR-EBO']; print({k: h[k] for k in ['options_carried', 'carried_hero', 'planned_units', 'forecast_per_day', 'required', 'on_hand_in_plan', 'valid_share', 'implied_area_display', 'implied_area_total']})
