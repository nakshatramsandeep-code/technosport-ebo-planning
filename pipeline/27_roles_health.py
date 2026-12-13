"""Phase 10: product ROLE (Core / Opportunity / Review) and stock HEALTH (Safe / Risk / Overstock) for every store.

ROLE  = what a product is to a store (from its own sales history, at style-colour level; SKUs inherit their option's role)
        pattern   : ADI + CV^2 (Smooth / Erratic / Intermittent / Lumpy / Insufficient)
        direction : last 3 months vs the previous 6 months (or the 3-5 months an option has existed, if it is younger) (Growing / Stable / Declining / No recent sales / Insufficient)
        role table (from the user's images):
          Core         = Stable + Smooth
          Opportunity  = Growing (any pattern)  |  Stable + Intermittent or Lumpy (seasonal)  |  too little history but selling (emerging)
          Review       = Declining  |  No recent sales  |  Stable + Erratic (fluctuating)
        Rulings applied where the table was silent: Growing + Intermittent/Lumpy -> Opportunity (lower confidence); Stable + Lumpy -> Opportunity (seasonal).
        An option that was never sold in this store has no history: it is listed as "New to this store".
HEALTH = what to do about the stock (per SKU, stock = shelf + in transit, against the December ML forecast x category season number)
          Risk      : stock is at least 1 unit short of 30 days of forecast demand
          Overstock : stock is at least 1 unit above 90 days of forecast demand (includes stock with no demand)
          Safe      : everything else that has stock or meaningful demand
Writes dashboard/public/data/sh/<store id>.json and sh_index.json. Units only. Thresholds are proposals: change them in CONFIG."""
import pandas as pd, numpy as np, json, os, math

# ---------------- CONFIG (all proposals) ----------------
ADI_CUT, CV2_CUT = 1.32, 0.49          # standard ADI / CV^2 cut-offs (user's image)
GROW, DECLINE = 0.25, -0.25            # direction: last 3 months vs previous 6 months, +-25% (user's image)
MIN_PRIOR = 3                          # months of history needed before the latest 3 (up to 6 are used); fewer = 'insufficient data'
MIN_LIFE_PATTERN = 6                   # months of life needed to classify the pattern (3 prior + the latest 3)
RISK_DAYS, OVER_DAYS, DAYS = 30, 90, 31
HERO_SHARE = 0.5                       # "top sellers" = the options that make the first 50% of the store's last-3-month units
SEASON_MIN_BASE, SEASON_CLIP = 450, (0.5, 2.5)   # same category season rule as the Restock plan and the Demand forecast tab
DD = 'dashboard/public/data/'; os.makedirs(DD + 'sh', exist_ok=True)
SIZE_LABEL = {'SML': 'S', 'MED': 'M', 'LAR': 'L', 'XLR': 'XL'}
def lab(s):
    s = str(s); return 'Size unknown' if s in ('Unmapped', 'nan', 'None') else SIZE_LABEL.get(s, s[:-2] if s.endswith('.0') else s)
def r1(x): return None if x is None or (isinstance(x, float) and (np.isnan(x) or np.isinf(x))) else round(float(x), 1)
def rnd(x): return np.floor(x + 0.5)     # round half up

# ---------------- reference data ----------------
_sj = json.load(open(DD + 'stores.json')); ST = pd.DataFrame(_sj['rows'], columns=_sj['cols']); sid = dict(zip(ST.Store, ST.id)); info = ST.set_index('Store')
D = pd.read_parquet('data_clean/dim_sku.parquet').drop_duplicates('SKU').copy()
bad = D.Style.isin(['UNKNOWN']) | D.Colour.isna() | D.Size.isna()
D.loc[bad, 'Style'] = D.loc[bad, 'SKU'].str[2:-6]; D.loc[bad, 'Colour'] = D.loc[bad, 'SKU'].str[-6:-3]; D.loc[bad, 'Size'] = D.loc[bad, 'SKU'].str[-3:]
D['opt'] = D.SKU.str[:2] + D.Style.astype(str) + '|' + D.Colour.astype(str); D['size'] = D.Size.map(lab)
OP7 = pd.read_parquet('outputs/phase7/options.parquet', columns=['opt', 'group', 'style_type', 'desc']).drop_duplicates('opt').set_index('opt')

# ---------------- ROLE: option-level monthly series per store ----------------
L = pd.read_parquet('data_clean/canonical_long.parquet', columns=['Store', 'SKU', 'Month', 'Units'])
L['Store'] = L.Store.astype(str); L['t'] = (L.Month.dt.year - 2025) * 12 + L.Month.dt.month - 4; L = L[(L.t <= 18) & (L.Units > 0)]
L = L[L.Store.isin(sid)].merge(D[['SKU', 'opt']], on='SKU', how='left')
S3 = L[L.t >= 16].groupby(['Store', 'SKU']).Units.sum().rename('sold3').reset_index()               # SKU sold in the last 3 months
P = L.groupby(['Store', 'opt', 't']).Units.sum().reset_index()
key = P.Store + '@@' + P.opt; codes, uniq = pd.factorize(key)
M = np.zeros((len(uniq), 19)); M[codes, P.t.values] = P.Units.values; M = np.maximum(M, 0)
nzm = M > 0; has = nzm.any(1); M, uniq = M[has], uniq[has]
fi = nzm[has].argmax(1); nz = nzm[has].sum(1); life = 19 - fi
sm = M.sum(1, where=nzm[has]); mean = np.where(nz > 0, sm / np.maximum(nz, 1), 0)
var = (((M - mean[:, None]) ** 2) * nzm[has]).sum(1) / np.maximum(nz, 1); cv2 = np.where(mean > 0, var / np.maximum(mean, 1e-9) ** 2, np.nan)
adi = life / np.maximum(nz, 1); last3 = M[:, 16:19].sum(1); prev6 = M[:, 10:16].sum(1)
pattern = np.where((life < MIN_LIFE_PATTERN) | (nz < 2), 'Insufficient',
          np.where(adi < ADI_CUT, np.where(cv2 < CV2_CUT, 'Smooth', 'Erratic'), np.where(cv2 < CV2_CUT, 'Intermittent', 'Lumpy')))
n_prior = 16 - np.maximum(fi, 10)          # months in the comparison window (Feb-Jul 2026) during which the option existed
with np.errstate(divide='ignore', invalid='ignore'):
    growth = np.where(prev6 > 0, (last3 / 3) / (prev6 / np.maximum(n_prior, 1)) - 1, np.inf)
direction = np.where(last3 == 0, 'No recent sales', np.where(n_prior < MIN_PRIOR, 'Insufficient data',
            np.where(growth > GROW, 'Growing', np.where(growth < DECLINE, 'Declining', 'Stable'))))
def role_of(d, p):
    if d in ('No recent sales', 'Declining'): return 'Review', 'Declining' if d == 'Declining' else 'No recent sales'
    if d == 'Insufficient data': return 'Opportunity', 'Emerging (too little history)'
    if d == 'Stable':
        if p == 'Smooth': return 'Core', 'Stable and smooth'
        if p in ('Intermittent', 'Lumpy'): return 'Opportunity', 'Seasonal (stable, ' + p.lower() + ')'
        if p == 'Erratic': return 'Review', 'Fluctuating (stable, erratic)'
        return 'Opportunity', 'Emerging (too little history)'
    if d == 'Growing':
        if p in ('Smooth', 'Erratic'): return 'Opportunity', 'Growing (' + p.lower() + ')'
        if p in ('Intermittent', 'Lumpy'): return 'Opportunity', 'Growing (' + p.lower() + ', lower confidence)'
        return 'Opportunity', 'Emerging (too little history)'
    return 'Review', d
rd = [role_of(d, p) for d, p in zip(direction, pattern)]
O = pd.DataFrame({'Store': [u.split('@@')[0] for u in uniq], 'opt': [u.split('@@')[1] for u in uniq], 'role': [a for a, b in rd], 'detail': [b for a, b in rd], 'pattern': pattern,
                  'direction': direction, 'adi': adi, 'cv2': cv2, 'growth': np.where(np.isfinite(growth), growth, np.nan), 'sold3': last3, 'prev6': prev6, 'first_m': fi, 'life': life, 'nz': nz})
O['key'] = O.Store + '@@' + O.opt
ROLE = dict(zip(O.key, O.role))

# ---------------- HEALTH: SKU level ----------------
F = pd.read_parquet('outputs/phase9/forecast_dec2026_fullmonth.parquet', columns=['Store', 'SKU', 'Category', 'pred_rcat', 'is_new']); F = F[F.Store.isin(sid)]
sn = pd.read_csv('outputs/phase3/season_numbers.csv'); sn['season'] = np.where(sn.avg_Aug_Oct_2025 >= SEASON_MIN_BASE, sn.season_Dec.clip(*SEASON_CLIP), 1.0); season = dict(zip(sn.Category, sn.season.fillna(1.0)))
F['fc'] = F.pred_rcat.astype(float) * F.Category.map(season).fillna(1.0)
K = pd.read_parquet('outputs/phase2/store_item_status.parquet', columns=['Store', 'SKU', 'on_hand', 'in_transit']); K['Store'] = K.Store.astype(str); K = K[K.Store.isin(sid)]
stock_stores = set(K.Store)
R = pd.read_csv('outputs/phase4/restock_need_and_send.csv.gz', usecols=['Store', 'SKU', 'send']); R = R[R.send > 0].groupby(['Store', 'SKU']).send.sum().reset_index()
G = F[['Store', 'SKU', 'fc']].merge(K, on=['Store', 'SKU'], how='outer').merge(S3, on=['Store', 'SKU'], how='left').merge(R, on=['Store', 'SKU'], how='outer')   # outer: every planned send line is kept, even for a SKU outside the forecast set
G[['fc', 'on_hand', 'in_transit', 'sold3', 'send']] = G[['fc', 'on_hand', 'in_transit', 'sold3', 'send']].fillna(0)
G = G.merge(D[['SKU', 'opt', 'Category', 'Style', 'Colour', 'size']], on='SKU', how='left')
m_ = G.opt.isna()   # SKUs missing from the item master: derive style / colour / size from the SKU code (same fallback as above)
G.loc[m_, 'Style'] = G.loc[m_, 'SKU'].str[2:-6]; G.loc[m_, 'Colour'] = G.loc[m_, 'SKU'].str[-6:-3]; G.loc[m_, 'size'] = G.loc[m_, 'SKU'].str[-3:].map(lab); G.loc[m_, 'opt'] = G.loc[m_, 'SKU'].str[:2] + G.loc[m_, 'Style'].astype(str) + '|' + G.loc[m_, 'Colour'].astype(str)
G['Category'] = G.Category.fillna('Unknown'); G['stock'] = G.on_hand + G.in_transit
G['known'] = G.Store.isin(stock_stores)
need30 = G.fc * RISK_DAYS / DAYS; need90 = G.fc * OVER_DAYS / DAYS
G['short'] = np.where(G.known, np.maximum(0, rnd(need30 - G.stock)), 0); G['excess'] = np.where(G.known, np.maximum(0, rnd(G.stock - need90)), 0)
G['h'] = np.where(G.short >= 1, 1, np.where(G.excess >= 1, 2, 0))      # 0 safe, 1 risk, 2 overstock
G['cover'] = np.where(G.fc > 0, G.stock / (G.fc / DAYS), np.nan)
G['rkey'] = G.Store + '@@' + G.opt; G['role'] = G.rkey.map(ROLE).fillna('New to this store')
keep = (G.stock > 0) | (G.short >= 1) | (G.send > 0) | ((~G.known) & (G.fc * RISK_DAYS / DAYS >= 0.5))     # listed = SKUs with stock or meaningful demand
U = G[~keep & (G.fc > 0)].copy(); G = G[keep].copy()      # U = no stock and under half a unit of demand: counted in option and card demand, not listed row by row
UBY = {k: v for k, v in U.groupby('Store')}
HN = ['Safe', 'Risk', 'Overstock']; ROLES = ['Core', 'Opportunity', 'Review', 'New to this store']

def agg_health(df, extra=0.0):
    """counts and units of a set of listed SKU rows; extra = demand of the unlisted small SKUs that belong to the same group"""
    d = df.fc.sum() + extra; n = len(df); kn = bool(df.known.iloc[0]) if n else True      # health is unknown where the store's stock could not be matched
    if not kn: return dict(skus=int(n), safe=0, risk=0, over=0, demand=r1(d), stock=0, short=0, excess=0, risk_demand=0.0, covered=None)
    return dict(skus=int(n), safe=int((df.h == 0).sum()), risk=int((df.h == 1).sum()), over=int((df.h == 2).sum()), demand=r1(d), stock=int(df.stock.sum()),
                short=int(df.short.sum()), excess=int(df.excess.sum()), risk_demand=r1(df[df.h == 1].fc.sum()),
                covered=r1(100 * np.minimum(df.stock, df.fc).sum() / d) if d > 0 else None)

idx = []; tie = []
LK = {k: [] for k in ('cat', 'type', 'detail', 'pattern', 'direction')}; DESC = {}; TYPE_GROUP = {}   # text is stored once in sh_index.json; option rows carry small integers
def ix(kind, v):
    v = '' if v is None or (isinstance(v, float) and np.isnan(v)) else str(v)
    if v not in LK[kind]: LK[kind].append(v)
    return LK[kind].index(v)
OC = ['style', 'colour', 'cat', 'type', 'role', 'detail', 'pattern', 'direction', 'adi', 'cv2', 'growth', 'sold3', 'prev6', 'top', 'fc', 'stock', 'skus', 'risk', 'safe', 'over', 'short', 'excess', 'cover', 'h', 'send', 'fc_other', 'n_other']
SC = ['sku', 'o', 'size', 'fc', 'sold3', 'on_hand', 'in_transit', 'h', 'short', 'excess', 'cover', 'send']
for store, g in G.groupby('Store'):
    i = int(sid[store]); known = bool(g.known.iloc[0])
    og = O[O.Store == store].set_index('opt')
    # one row per option present in the store (with SKUs kept above)
    u = UBY.get(store, U.iloc[0:0]); uo = u.groupby('opt').agg(fc_other=('fc', 'sum'), n_other=('SKU', 'size'))
    rows = []; omap = {}
    for opt, a in g.groupby('opt', sort=False):
        o = og.loc[opt] if opt in og.index else None
        role = o.role if o is not None else 'New to this store'
        fo = float(uo.fc_other.get(opt, 0.0)); no = int(uo.n_other.get(opt, 0))
        fc = a.fc.sum() + fo; stock = a.stock.sum(); short = a.short.sum(); excess = a.excess.sum(); k = known
        # option-level health from the option totals (same rule as a SKU)
        hs = 0
        if k:
            if rnd(fc * RISK_DAYS / DAYS - stock) >= 1: hs = 1
            elif rnd(stock - fc * OVER_DAYS / DAYS) >= 1: hs = 2
        top = OP7.loc[opt] if opt in OP7.index else None
        rows.append(dict(opt=opt, style=a.Style.iloc[0], colour=a.Colour.iloc[0], cat=a.Category.iloc[0], group=(top.group if top is not None else None), type=(top.style_type if top is not None else None), desc=(top.desc if top is not None else None),
                         role=role, detail=(o.detail if o is not None else 'No sales of this style and colour here yet'), pattern=(o.pattern if o is not None else None), direction=(o.direction if o is not None else None),
                         adi=r1(o.adi) if o is not None else None, cv2=r1(o.cv2) if o is not None and not np.isnan(o.cv2) else None, growth=(r1(100 * o.growth) if o is not None and np.isfinite(o.growth) else None),
                         sold3=int(o.sold3) if o is not None else 0, prev6=int(o.prev6) if o is not None else 0, fc=fc, stock=int(stock), skus=len(a), risk=int((a.h == 1).sum()), safe=int((a.h == 0).sum()), over=int((a.h == 2).sum()),
                         short=int(short), excess=int(excess), cover=(stock / (fc / DAYS) if fc > 0 else None), h=hs if k else None, send=int(a.send.sum()), fc_other=fo, n_other=no))
    OD = pd.DataFrame(rows)
    # top sellers: options making the first 50% of the store's last-3-month units (including options with no stock now)
    allopts = og.sold3.sort_values(ascending=False); cum = allopts.cumsum() / allopts.sum() if allopts.sum() > 0 else allopts * 0
    heroes = set(cum[(cum - allopts / max(allopts.sum(), 1)) < HERO_SHARE].index) if allopts.sum() > 0 else set()
    OD['top'] = OD.opt.isin(heroes).astype(int)
    order = {r: n for n, r in enumerate(ROLES)}
    OD = OD.sort_values(['role', 'fc'], key=lambda s: s.map(order) if s.name == 'role' else -s).reset_index(drop=True)
    omap = {o: n for n, o in enumerate(OD.opt)}
    g = g.assign(o=g.opt.map(omap))
    for _, r in OD.iterrows():
        if isinstance(r.desc, str) and r['style'] not in DESC: DESC[r['style']] = r.desc
        if isinstance(r['type'], str) and isinstance(r['group'], str): TYPE_GROUP[r['type']] = r['group']
    def cell(r, c):
        v = r[c]
        if c in ('cat', 'type', 'detail', 'pattern', 'direction'): return ix(c, v)
        if c == 'role': return ROLES.index(v)
        if isinstance(v, float): return None if (np.isnan(v) or np.isinf(v)) else r1(v)
        if isinstance(v, (np.integer,)): return int(v)
        return v
    orows = [[cell(r, c) for c in OC] for _, r in OD.iterrows()]
    sku = g.sort_values('fc', ascending=False)
    srows = [[r.SKU, int(r.o), r['size'], round(r.fc, 2), int(r.sold3), int(r.on_hand), int(r.in_transit), int(r.h) if known else None, int(r.short), int(r.excess), (r1(r.cover) if np.isfinite(r.cover) else None), int(r.send)] for _, r in sku.iterrows()]
    # role cards and health boxes
    uu = u[u.opt.isin(omap)]          # unlisted small SKUs of the options that are listed
    cards = {ro: dict(options=int((OD.role == ro).sum()), **agg_health(g[g.role == ro], uu[uu.role == ro].fc.sum())) for ro in ROLES}
    by = lambda col: [dict(name=str(nm), **agg_health(x, uu[uu[col] == nm].fc.sum())) for nm, x in g.groupby(col)]
    hb = dict(category=sorted(by('Category'), key=lambda d: -d['demand']), size=sorted(by('size'), key=lambda d: -d['demand']), colour=sorted(by('Colour'), key=lambda d: -d['demand'])[:40])
    tot = agg_health(g, uu.fc.sum())
    summ = dict(store=store, id=i, stock_known=known, stock_unconfirmed=(store == 'TSPL-TUP'), months_observed=int(info.loc[store, 'months_observed']), cohort=info.loc[store, 'cohort'],
                options=int(len(OD)), top_options=int(OD.top.sum()), total=tot, cards=cards)
    json.dump(dict(summary=summ, options=dict(cols=OC, rows=orows), skus=dict(cols=SC, rows=srows), health=hb), open(f'{DD}sh/{i}.json', 'w'), separators=(',', ':'), allow_nan=False)
    idx.append(summ)
    for nm, df_ in (('category', 'Category'), ('size', 'size'), ('colour', 'Colour')):
        for nme, x in g.groupby(df_): tie.append((nm, str(nme), x.fc.sum() + uu[uu[df_] == nme].fc.sum(), (x.h == 0).sum(), (x.h == 1).sum(), (x.h == 2).sum(), x[x.h == 1].fc.sum(), x.stock.sum(), np.minimum(x.stock, x.fc).sum(), len(x)))
T = pd.DataFrame(tie, columns=['kind', 'name', 'demand', 'safe', 'risk', 'over', 'risk_demand', 'stock', 'cov', 'skus']).groupby(['kind', 'name']).sum().reset_index()
net = {k: [dict(name=r['name'], skus=int(r.skus), safe=int(r.safe), risk=int(r.risk), over=int(r.over), demand=r1(r.demand), stock=int(r.stock), risk_demand=r1(r.risk_demand), covered=r1(100 * r['cov'] / r.demand) if r.demand > 0 else None)
        for _, r in T[T.kind == k].sort_values('demand', ascending=False).iterrows()] for k in ('category', 'size', 'colour')}; net['colour'] = net['colour'][:40]
json.dump(dict(lk=LK, desc=DESC, type_group=TYPE_GROUP, stores=idx, roles=ROLES, health_names=HN, network=net, config=dict(adi=ADI_CUT, cv2=CV2_CUT, grow=GROW, decline=DECLINE, risk_days=RISK_DAYS, over_days=OVER_DAYS, days=DAYS, hero_share=HERO_SHARE, min_prior=MIN_PRIOR, min_life_pattern=MIN_LIFE_PATTERN)),
          open(DD + 'sh_index.json', 'w'), separators=(',', ':'), allow_nan=False)

# ---------------- checks and summary ----------------
tot = pd.DataFrame([dict(store=s['store'], **{ro: s['cards'][ro]['skus'] for ro in ROLES}, all=s['total']['skus']) for s in idx])
assert (tot[ROLES].sum(1) == tot['all']).all(), 'role cards must add up to the store total'
print('stores', len(idx), '| SKU rows', int(tot['all'].sum()), '| options', int(sum(s['options'] for s in idx)))
for ro in ROLES:
    a = sum(s['cards'][ro]['options'] for s in idx); b = sum(s['cards'][ro]['skus'] for s in idx); c = sum(s['cards'][ro]['demand'] or 0 for s in idx)
    h = [sum(s['cards'][ro][k] for s in idx) for k in ('safe', 'risk', 'over')]
    print(f'{ro:20s} options {a:7d} skus {b:7d} demand {c:9.0f}  safe/risk/over {h}')
O.to_parquet('outputs/phase9/option_roles.parquet')
print('MB', round(sum(os.path.getsize(DD + 'sh/' + f) for f in os.listdir(DD + 'sh')) / 1e6, 1))
