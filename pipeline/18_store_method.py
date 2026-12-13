"""Phase 7: the 14-step Store Stock Planning Method (Lahari's document), run for EVERY store.

Range (which options to carry) -> Depth (units per option) -> Size split (units per size).
Option = style + colour. SKU = option + size. Everything runs on each store's own sales; the only
store-independent inputs are the company rules in P below (editable). Units only: no prices.

Reads : data_clean/canonical_long.parquet, data_clean/dim_sku.parquet, outputs/phase2/store_item_status.parquet (stock)
Writes: outputs/phase7/*.parquet|csv  (the dashboard export is 19_export_store_plan.py)
"""
import pandas as pd, numpy as np, os, re, json, math, sys

O = 'outputs/phase7/'; os.makedirs(O, exist_ok=True)

# ---------------- company rules and method parameters (all editable) ----------------
P = dict(
    DISPLAY_UNITS=8,            # display units per option
    DISPLAY_DAYS=120,           # an option is eligible if its display units sell within this many days
    DOH_HERO=90,                # days on hand, hero styles
    DOH_STEADY=30,              # other styles, Smooth or Intermittent
    DOH_VARIABLE=45,            # other styles, Erratic / Lumpy / new
    STORE_DOH=60,               # whole-store target days on hand
    HERO_SHARE=0.30,            # hero = top 30% of the store's styles (by forecast demand)
    HERO_BASE='history',        # 'history' = 30% of all styles with sales history; 'selling' = 30% of styles selling now
    ADI_CUT=1.32, CV2_CUT=0.49, # demand-pattern cut-offs
    MIN_SALE_MONTHS=3,          # fewer sale months = "Too new / too few sales"
    NEW_OPTION_MONTHS=4,        # options younger than this use rate since launch
    DIR_BAND=0.25,              # +/-25% = Growing / Declining
    SEASON_CAP=(0.5, 2.0),
    FAST_CUM=0.60, MED_CUM=0.90,
    MIN_PER_SIZE=1, MIN_PIVOTAL=2,
    DENSITY_DISPLAY=1.75, DENSITY_TOTAL=3.75,
    MIN_SEASON_UNITS=60,        # my addition: store x style-type seasonal factor needs >= this many units in Aug-Oct 2025, else the network factor is used
)
M_FIRST, M_LAST = 0, 18                   # Apr 2025 .. Oct 2026
L3 = (16, 19); P6 = (10, 16); CURVE = (13, 19)   # last 3 months (Aug-Oct 26), prior 6 (Feb-Jul 26), size-curve window (May-Oct 26)
LY_SAME = (4, 7); LY_NEXT = (7, 10)       # Aug-Oct 25, Nov 25-Jan 26
months = pd.period_range('2025-04', '2026-10', freq='M')
DAYS = np.array([m.days_in_month for m in months], float)
D_L3, D_P6 = DAYS[L3[0]:L3[1]].sum(), DAYS[P6[0]:P6[1]].sum()
assert D_L3 == 92, D_L3
PIV = ('LAR', 'XLR')

# ---------------- dimension: group, style type, sleeve, fit ----------------
D = pd.read_parquet('data_clean/dim_sku.parquet').drop_duplicates('SKU').copy()
# 12 SKUs (106 units) have no style/colour/size in the master (Phase 1 'unresolved'): read them from the SKU code itself
bad = D.Style.isin(['UNKNOWN']) | D.Colour.isna() | D.Size.isna()
D.loc[bad, 'Style'] = D.loc[bad, 'SKU'].str[2:-6]; D.loc[bad, 'Colour'] = D.loc[bad, 'SKU'].str[-6:-3]; D.loc[bad, 'Size'] = D.loc[bad, 'SKU'].str[-3:]
D.loc[bad & (D.SKU.str[1] == 'J'), 'Category'] = 'Jacket'; D.loc[bad & (D.SKU.str[1] == 'B'), 'Category'] = 'Sports Bra'
D['Description'] = D.Description.fillna('').astype(str); D['pre'] = D.SKU.str[:2]
UP = {'T-Shirt', 'Sweatshirt', 'Jacket', 'Shirt', 'Pullover', 'Gym Vest', 'Raincoat', 'Tracksuits', 'Womens Coordset', 'Crop Top'}
BT = {'Trackpants', 'Cargo Trackpants', 'Joggers', 'Cargo Joggers', 'Shorts', 'Cargo Shorts', 'Tights', 'Trouser', 'Pants', 'Pintuck Pant', 'Fit & Flare Pants'}
IW = {'Trunks', 'Briefs', 'Innerwear Vest', 'Vest', 'Sports Bra'}
AC = {'Cap', 'Socks', 'Shoes'}
def part(cat, pre):
    if cat in UP: return 'Upper Wear'
    if cat in BT: return 'Bottom Wear'
    if cat in IW: return 'Innerwear'
    if cat in AC: return 'ACC'
    return {'T': 'Upper Wear', 'F': 'Upper Wear', 'J': 'Upper Wear', 'C': 'Upper Wear', 'P': 'Bottom Wear', 'S': 'Bottom Wear', 'I': 'Innerwear', 'A': 'Innerwear', 'V': 'Innerwear', 'B': 'Innerwear'}.get(pre[1], 'ACC')
GENDER = {'M': 'Men', 'W': 'Women', 'B': 'Kids', 'U': 'Unisex'}
D['part'] = [part(c, p) for c, p in zip(D.Category, D.pre)]
D['group'] = [('Caps & Accessories' if pt == 'ACC' else f"{GENDER.get(p[0], 'Other')} {pt}") for pt, p in zip(D.part, D.pre)]
NECK = [('HOODIE|HOODED', 'Hoodie'), ('POLO', 'Polo'), ('HENLEY', 'Henley'), ('MOCK', 'Mock Neck'), (r'\bHI[ -]?NECK', 'Hi-Neck'), ('SCOOP', 'Scoop Neck'),
        (r'\bV[ -]?NECK', 'V-Neck'), ('ROUND|CREW', 'Crew / Round Neck'), ('COLLAR', 'Collar')]
def neck(desc, cat):
    u = desc.upper()
    for pat, name in NECK:
        if re.search(pat, u): return name
    return {'Sweatshirt': 'Sweatshirt (other)', 'Jacket': 'Jacket (other)', 'Pullover': 'Pullover', 'Shirt': 'Shirt (other)', 'T-Shirt': 'T-Shirt (other)'}.get(cat, cat if cat not in ('Unmapped', 'UNKNOWN') else 'Other upper')
PT_KEYS = [('TRACKPANT', 'Trackpants'), ('JOGGER', 'Joggers'), ('SHORT', 'Shorts'), ('TIGHT', 'Tights'), ('TRUNK', 'Trunks'), ('BRIEF', 'Briefs'), ('BRA', 'Sports Bra'), ('VEST', 'Innerwear Vest')]
def ptype(desc, cat):
    if cat not in ('Unmapped', 'UNKNOWN'): return cat
    u = desc.upper()
    for k, n in PT_KEYS:
        if k in u: return n
    return 'Other'
D['style_type'] = [neck(d, c) if pt == 'Upper Wear' else ptype(d, c) for d, c, pt in zip(D.Description, D.Category, D.part)]
def sleeve(d):
    u = d.upper()
    return 'Full sleeve' if 'F/S' in u else 'Half sleeve' if 'H/S' in u else 'Long sleeve' if 'L/S' in u else 'Sleeveless' if ('SLEEVELESS' in u or 'TANK' in u or 'VEST' in u) else ''
def fit(d):
    u = d.upper()
    return 'Oversized' if 'OVERSIZE' in u else 'Drop shoulder' if 'DROP' in u else 'Slim' if 'SLIM' in u else 'Regular'
D['sleeve'] = D.Description.map(sleeve); D['fit'] = D.Description.map(fit)
D['style_key'] = D.pre + D.Style; D['opt'] = D.style_key + '|' + D.Colour
SIZE_LABEL = {'SML': 'S', 'MED': 'M', 'LAR': 'L', 'XLR': 'XL'}
def sz(s): s = str(s); return SIZE_LABEL.get(s, s[:-2] if s.endswith('.0') else s)
D['size_lab'] = D.Size.map(sz)
SIZE_ORDER = ['S', 'M', 'L', 'XL', '2XL', '3XL', '4XL', '5XL', '06Y', '08Y', '10Y', '12Y', '14Y', '28', '30', '32', '34', '36', '38', 'FSE']
D['size_ord'] = D.size_lab.map({s: i for i, s in enumerate(SIZE_ORDER)}).fillna(99)

# ---------------- monthly units per store x SKU ----------------
L = pd.read_parquet('data_clean/canonical_long.parquet', columns=['Store', 'SKU', 'Month', 'Units'])
print('negative cells (returns):', int((L.Units < 0).sum()), ' units', round(float(L.Units[L.Units < 0].sum()), 1))
L = L[L.Units != 0].copy(); L['Store'] = L.Store.astype(str); L['SKU'] = L.SKU.astype(str)
L['mi'] = (L.Month.dt.year - 2025) * 12 + L.Month.dt.month - 4
W = L.pivot_table(index=['Store', 'SKU'], columns='mi', values='Units', aggfunc='sum', fill_value=0.0).reindex(columns=range(19), fill_value=0.0)
W = W.clip(lower=0).reset_index()          # a month's net returns never create negative demand
SK = W.merge(D[['SKU', 'opt', 'style_key', 'Style', 'Colour', 'Size', 'size_lab', 'size_ord', 'Category', 'group', 'style_type', 'part', 'Description', 'sleeve', 'fit']], on='SKU', how='left')
assert SK.opt.notna().all(), SK[SK.opt.isna()].SKU.head()
mc = list(range(19))
store_first = SK.groupby('Store')[mc].sum().gt(0).values.argmax(1); store_first = pd.Series(store_first, index=SK.groupby('Store')[mc].sum().index)
print('stores', len(store_first), ' sku rows', len(SK))

# ---------------- seasonal factor per style type (step 7) ----------------
def sf_table(df):
    g = df.groupby('style_type')[mc].sum()
    same = g[list(range(*LY_SAME))].sum(1); nxt = g[list(range(*LY_NEXT))].sum(1)
    return same, nxt
full_year = store_first[store_first <= LY_SAME[0]].index            # stores selling for the whole of Aug 2025 onward
net_same, net_next = sf_table(SK[SK.Store.isin(full_year)])
NET_SF = (net_next / net_same.replace(0, np.nan)).clip(*P['SEASON_CAP']).fillna(1.0)
st_same = SK[SK.Store.isin(full_year)].groupby(['Store', 'style_type'])[list(range(*LY_SAME))].sum().sum(1)
st_next = SK[SK.Store.isin(full_year)].groupby(['Store', 'style_type'])[list(range(*LY_NEXT))].sum().sum(1)
SF_STORE = (st_next / st_same.replace(0, np.nan)).clip(*P['SEASON_CAP'])
SF_OK = st_same >= P['MIN_SEASON_UNITS']
print('network seasonal factor (Nov-Jan / Aug-Oct, last year):', NET_SF.round(2).sort_values().to_dict())

# ---------------- option level (style + colour) ----------------
OPT = SK.groupby(['Store', 'opt'])[mc].sum()
meta = SK.groupby(['Store', 'opt']).agg(style_key=('style_key', 'first'), Style=('Style', 'first'), Colour=('Colour', 'first'), group=('group', 'first'),
                                        style_type=('style_type', 'first'), category=('Category', 'first'), desc=('Description', 'first'), sleeve=('sleeve', 'first'), fit=('fit', 'first'))
OPT = meta.join(OPT).reset_index()
Mx = OPT[mc].values; pos = Mx > 0
f = pos.argmax(1); n_act = 19 - f; n_sale = pos.sum(1)
OPT['first_m'] = f; OPT['n_active'] = n_act; OPT['n_sale'] = n_sale
OPT['ADI'] = n_act / n_sale
mean_pos = (Mx * pos).sum(1) / n_sale
var = (((Mx - mean_pos[:, None]) * pos) ** 2).sum(1) / np.maximum(n_sale - 1, 1)
OPT['CV2'] = np.where(n_sale > 1, var / np.maximum(mean_pos ** 2, 1e-9), np.nan)
def pattern(adi, cv2, ns):
    if ns < P['MIN_SALE_MONTHS']: return 'Too new / too few sales'
    lo_adi = adi < P['ADI_CUT']; lo_cv = cv2 < P['CV2_CUT']
    return 'Smooth' if lo_adi and lo_cv else 'Erratic' if lo_adi else 'Intermittent' if lo_cv else 'Lumpy'
OPT['pattern'] = [pattern(a, c, n) for a, c, n in zip(OPT.ADI, OPT.CV2, OPT.n_sale)]
OPT['units_all'] = Mx.sum(1)
OPT['units_l3'] = Mx[:, L3[0]:L3[1]].sum(1); OPT['units_p6'] = Mx[:, P6[0]:P6[1]].sum(1)
# direction (step 7): last 3 months vs the 6 before, counting only months after launch
ml3 = np.clip(L3[1] - np.maximum(f, L3[0]), 0, 3); mp6 = np.clip(P6[1] - np.maximum(f, P6[0]), 0, 6)
l3m = np.where(ml3 > 0, OPT.units_l3 / np.maximum(ml3, 1), 0); p6m = np.where(mp6 > 0, OPT.units_p6 / np.maximum(mp6, 1), 0)
ratio = np.where(p6m > 0, l3m / np.maximum(p6m, 1e-9), np.inf)
OPT['direction'] = np.select([OPT.units_l3 == 0, mp6 == 0, ratio >= 1 + P['DIR_BAND'], ratio <= 1 - P['DIR_BAND']], ['Stopped selling', 'New', 'Growing', 'Declining'], 'Flat')
# pivotal-size check (step 8): L or XL sold in the prior 6 months but not in the last 3
pv = SK[SK.Size.isin(PIV)].groupby(['Store', 'opt', 'Size'])[mc].sum()
pv_p6 = pv[list(range(*P6))].sum(1) > 0; pv_l3 = pv[list(range(*L3))].sum(1) > 0
broken = (pv_p6 & ~pv_l3).groupby(['Store', 'opt']).any().rename('broken_size')
OPT = OPT.merge(broken.reset_index(), on=['Store', 'opt'], how='left'); OPT['broken_size'] = OPT.broken_size.fillna(False).astype(bool)
# base daily rate (step 8)
is_new = n_act < P['NEW_OPTION_MONTHS']
days_since = np.array([DAYS[int(i):].sum() for i in f])
OPT['is_new'] = is_new
base = np.where(is_new, OPT.units_all / days_since, OPT.units_l3 / D_L3)
# the correction only applies to an option that still sells (units in the last 3 months); selling nothing at all = 'Stopped selling', not a broken size
use_p6 = OPT.broken_size.values & ~is_new & (OPT.units_l3.values > 0)
base = np.where(use_p6, OPT.units_p6 / D_P6, base)
OPT['base_rate'] = base; OPT['rate_basis'] = np.where(is_new, 'since launch', np.where(use_p6, 'prior 6 months (broken size)', 'last 3 months'))
# seasonal factor
idx = list(zip(OPT.Store, OPT.style_type))
sf = []
for s, t in idx:
    if (s, t) in SF_STORE.index and SF_OK.get((s, t), False): sf.append(SF_STORE[(s, t)])
    else: sf.append(NET_SF.get(t, 1.0))
OPT['season_factor'] = sf
OPT['season_src'] = ['store' if ((s, t) in SF_STORE.index and SF_OK.get((s, t), False)) else 'network' for s, t in idx]
OPT['rate'] = OPT.base_rate * OPT.season_factor            # forecast units per day

# ---------------- per-store steps 9-13 ----------------
SZ = SK.groupby(['opt'])[['SKU', 'Size', 'size_lab', 'size_ord']].apply(lambda g: g.drop_duplicates('SKU')).reset_index(drop=True)
ALLSZ = D.groupby('opt').apply(lambda g: list(zip(g.SKU, g.Size, g.size_lab, g.size_ord)), include_groups=False).to_dict()   # all sizes in the master for each option
cur = SK[(SK[list(range(*CURVE))].sum(1) > 0)].copy(); cur['u'] = cur[list(range(*CURVE))].sum(1)
CURVE_ST = cur.groupby(['Store', 'group', 'style_type', 'Size']).u.sum()
CURVE_SG = cur.groupby(['Store', 'group', 'Size']).u.sum()
CURVE_NG = cur.groupby(['group', 'style_type', 'Size']).u.sum()
def curve_for(store, grp, typ):
    for src, key in ((CURVE_ST, (store, grp, typ)), (CURVE_SG, (store, grp)), (CURVE_NG, (grp, typ))):
        try:
            s = src.loc[key]
            if s.sum() > 0: return s.to_dict()
        except KeyError: pass
    return {}
def alloc(units, sizes, shares):
    """spread `units` over sizes by `shares`, then raise to the minimum (1 per size, 2 for L and XL)."""
    w = np.array([shares.get(s[1], 0.0) for s in sizes], float)
    use = w > 0
    for i, s in enumerate(sizes):                 # a pivotal size is always planned (even if it did not sell in the curve window)
        if s[1] in PIV: use[i] = True
    if not use.any(): use[:] = True
    w = np.where(use, np.maximum(w, 1e-9 if True else 0), 0.0); w = w / w.sum()
    raw = w * units; base = np.floor(raw).astype(int); rem = int(round(units - base.sum()))
    for i in np.argsort(-(raw - base))[:max(rem, 0)]: base[i] += 1
    out = []
    for i, s in enumerate(sizes):
        if not use[i]: continue
        m = P['MIN_PIVOTAL'] if s[1] in PIV else P['MIN_PER_SIZE']
        out.append((s, max(int(base[i]), m)))
    return out
def valid_set(labs):
    ls = set(labs); return ('L' in ls and 'XL' in ls and ('M' in ls or '2XL' in ls) and len(ls) >= 3)

STK = pd.read_parquet('outputs/phase2/store_item_status.parquet', columns=['Store', 'SKU', 'on_hand', 'in_transit']); STK['Store'] = STK.Store.astype(str)
STKD = {(a, b): (c, d) for a, b, c, d in zip(STK.Store, STK.SKU, STK.on_hand, STK.in_transit)}
stock_stores = set(STK.Store)

res = []; sku_rows = []; summ = []
for store, g in OPT.groupby('Store', sort=True):
    g = g.sort_values(['rate', 'units_all'], ascending=False).copy()
    tot_rate = g.rate.sum()
    g['cum_share'] = g.rate.cumsum() / tot_rate if tot_rate > 0 else 0
    prev = g.cum_share.shift(1).fillna(0)
    g['movement'] = np.where(g.rate <= 0, 'No demand', np.where(prev < P['FAST_CUM'], 'Fast', np.where(prev < P['MED_CUM'], 'Medium', 'Slow')))
    # hero styles: top 30% of the store's selling styles by forecast demand
    sd_all = g.groupby('style_key').rate.sum().sort_values(ascending=False)          # every style with sales history
    if P['HERO_BASE'] == 'demand':      # styles that together make the top 30% of the store's demand
        cs = sd_all.cumsum() / max(sd_all.sum(), 1e-9); hero_styles = set(sd_all.index[(cs - sd_all / max(sd_all.sum(), 1e-9)) < P['HERO_SHARE']])
    else:
        n_hero = int(math.ceil(P['HERO_SHARE'] * len(sd_all if P['HERO_BASE'] == 'history' else sd_all[sd_all > 0]))); hero_styles = set(sd_all.index[:n_hero])
    g['hero'] = g.style_key.isin(hero_styles) & (g.rate > 0)
    g['eligible'] = g.rate * P['DISPLAY_DAYS'] >= P['DISPLAY_UNITS']
    doh = np.where(g.hero, P['DOH_HERO'], np.where(g.pattern.isin(['Smooth', 'Intermittent']), P['DOH_STEADY'], P['DOH_VARIABLE']))
    g['doh'] = doh
    g['plan_units'] = np.where(g.eligible, np.maximum(P['DISPLAY_UNITS'], np.round(g.rate * doh)), 0).astype(int)
    target = P['STORE_DOH'] * tot_rate
    el = g[g.eligible]; cum = el.plan_units.cumsum()
    carried_idx = el.index[(cum - el.plan_units) < target]
    g['carried'] = g.index.isin(carried_idx)
    g['store_target'] = target
    # size split
    for i, r in g[g.carried].iterrows():
        sizes = sorted(ALLSZ[r.opt], key=lambda x: x[3]); curve = curve_for(store, r.group, r.style_type)
        parts = alloc(int(r.plan_units), sizes, curve)
        for (sku, size, lab, so), u in parts:
            oh, it = STKD.get((store, sku), (0.0, 0.0)) if store in stock_stores else (np.nan, np.nan)   # no stock row for a store that has a stock file = nothing on the shelf
            sku_rows.append((store, r.opt, sku, size, lab, so, u, oh, it))
    res.append(g)
R = pd.concat(res)
S = pd.DataFrame(sku_rows, columns=['Store', 'opt', 'SKU', 'Size', 'size_lab', 'size_ord', 'planned', 'on_hand', 'in_transit'])
S['required'] = np.where(S.on_hand.isna(), np.nan, np.maximum(0, S.planned - S.on_hand.fillna(0) - S.in_transit.fillna(0)))
oplan = S.groupby(['Store', 'opt']).agg(planned_sku=('planned', 'sum'), required=('required', 'sum'), n_sizes=('size_lab', 'nunique'),
                                        sizes=('size_lab', lambda x: ','.join(x))).reset_index()
R = R.merge(oplan, on=['Store', 'opt'], how='left')
R['valid'] = R.sizes.fillna('').map(lambda s: valid_set(s.split(',')) if s else False)
R.to_parquet(O + 'options.parquet'); S.to_parquet(O + 'skus.parquet')
SK[['Store', 'SKU'] + mc].to_parquet(O + 'sku_monthly.parquet')
json.dump({k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}, open(O + 'params.json', 'w'), indent=1)

# ---------------- validation against the document's HSR example ----------------
h = R[R.Store == 'HSR-EBO']; hs = S[S.Store == 'HSR-EBO']
print('\n=== HSR-EBO vs the document ===')
chk = [('options with sales history', len(h), 2321), ('options selling now (sales in last 3 mo)', int((h.units_l3 > 0).sum()), 1139), ('eligible', int(h.eligible.sum()), 795),
       ('carried', int(h.carried.sum()), 415), ('carried hero-style', int((h.carried & h.hero).sum()), 328), ('eligible but not carried', int((h.eligible & ~h.carried).sum()), 380),
       ('forecast units/day', round(h.rate.sum(), 1), 187), ('last-3-month units/day', round(h.units_l3.sum() / D_L3, 1), 137), ('planned units (option level)', int(h[h.carried].plan_units.sum()), None),
       ('planned units (SKU level)', int(hs.planned.sum()), 11261), ('display units (carried x 8)', int(h.carried.sum() * 8), 3320),
       ('valid share of carried', round(100 * h[h.carried].valid.mean(), 1), 93)]
for a, b, c in chk: print(f'{a:45s} mine {b!s:>9}   document {c!s:>7}')
print('movement units (SKU level):', hs.merge(h[['opt', 'movement']], on='opt').groupby('movement').planned.sum().to_dict(), ' doc: Fast 9,636  Medium 1,574')
# pattern cross-check against the company's Store Colour file (optional: skipped when the summary workbook is not available)
import os, sys
if not os.path.exists('data_raw/summaries/TechnoSport - Store Colour.xlsx'): print('\nStore Colour file not available: cross-check skipped'); sys.exit(0)
sc = pd.read_excel('data_raw/summaries/TechnoSport - Store Colour.xlsx', usecols=['Store', 'Style', 'Colour', 'ADI', 'CV2 Positive Sales', 'Demand Pattern'])
sc['opt_s'] = sc.Style.astype(str) + '|' + sc.Colour.astype(str)
hh = h.copy(); hh['opt_s'] = hh.Style + '|' + hh.Colour
mm = hh.merge(sc[sc.Store == 'HSR-EBO'], on='opt_s', how='inner', suffixes=('', '_co'))
print('\nHSR options matched to company Store Colour file:', len(mm), 'of', len(hh))
print('ADI max abs diff', round((mm.ADI - mm.ADI_co).abs().max(), 3), ' CV2 mean abs diff', round((mm.CV2 - mm['CV2 Positive Sales']).abs().mean(), 3))
mm['pat_co'] = mm['Demand Pattern'].astype(str)
print(pd.crosstab(mm.pattern, mm.pat_co))
