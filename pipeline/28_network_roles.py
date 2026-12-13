"""Phase 9c: network-level role files for the All stores view (same shape as a store: role -> options -> SKUs).
Reads the per-store files written by 27_roles_health.py and adds them up, so the network view and every store tie out.
Writes dashboard/public/data/network/<role index>.json  (options = style + colour, skus = SKU, summed over the stores where that role applies).
Health at network level is shown as a count of STORES that are Safe / Risk / Overstock for the item (stock in one store cannot cover another)."""
import json, os, collections
D = 'dashboard/public/data/'; os.makedirs(D + 'network', exist_ok=True)
I = json.load(open(D + 'sh_index.json')); ROLES = I['roles']; LK = I['lk']
OC = ['style', 'colour', 'cat', 'type', 'detail', 'stores', 'top', 'sold3', 'fc', 'stock', 'skus', 'safe', 'risk', 'over', 'hs', 'hr', 'ho', 'short', 'excess', 'cover', 'send', 'fc_other', 'n_other']
SC = ['sku', 'o', 'size', 'stores', 'fc', 'sold3', 'on_hand', 'in_transit', 'hs', 'hr', 'ho', 'short', 'excess', 'cover', 'send']
opts = {r: {} for r in range(len(ROLES))}     # role -> (style, colour) -> accumulator
skus = {r: {} for r in range(len(ROLES))}     # role -> (style, colour, sku) -> accumulator
n_files = 0
for st in I['stores']:
    d = json.load(open(D + f"sh/{st['id']}.json")); n_files += 1
    oc = d['options']['cols']; sc = d['skus']['cols']
    orows = [dict(zip(oc, r)) for r in d['options']['rows']]
    for o in orows:
        r = o['role']; k = (o['style'], o['colour'])
        a = opts[r].setdefault(k, dict(cat=o['cat'], type=o['type'], det=collections.Counter(), stores=0, top=0, sold3=0, fc=0.0, stock=0, skus=0, safe=0, risk=0, over=0, hs=0, hr=0, ho=0, short=0, excess=0, send=0, fc_other=0.0, n_other=0))
        a['det'][o['detail']] += 1; a['stores'] += 1; a['top'] += 1 if o['top'] else 0
        for f in ('sold3', 'fc', 'stock', 'skus', 'safe', 'risk', 'over', 'short', 'excess', 'send', 'fc_other', 'n_other'): a[f] += o[f] or 0
        if o['h'] is not None: a[('hs', 'hr', 'ho')[o['h']]] += 1
    for row in d['skus']['rows']:
        z = dict(zip(sc, row)); o = orows[z['o']]; r = o['role']; k = (o['style'], o['colour'], z['sku'])
        a = skus[r].setdefault(k, dict(size=z['size'], stores=0, fc=0.0, sold3=0, on_hand=0, in_transit=0, hs=0, hr=0, ho=0, short=0, excess=0, send=0))
        a['stores'] += 1
        for f in ('fc', 'sold3', 'on_hand', 'in_transit', 'short', 'excess', 'send'): a[f] += z[f] or 0
        if z['h'] is not None: a[('hs', 'hr', 'ho')[z['h']]] += 1
DAYS = I['config']['days']
def cover(stock, fc): return None if fc <= 0 else round(stock / (fc / DAYS), 1)
tot = {}
for r, ro in enumerate(ROLES):
    keys = sorted(opts[r], key=lambda k: -opts[r][k]['fc']); idx = {k: i for i, k in enumerate(keys)}
    orows = []
    for k in keys:
        a = opts[r][k]; orows.append([k[0], k[1], a['cat'], a['type'], a['det'].most_common(1)[0][0], a['stores'], a['top'], a['sold3'], round(a['fc'], 1), a['stock'], a['skus'], a['safe'], a['risk'], a['over'], a['hs'], a['hr'], a['ho'], a['short'], a['excess'], cover(a['stock'], a['fc']), a['send'], round(a['fc_other'], 1), a['n_other']])
    srows = []
    for k, a in skus[r].items():
        srows.append([k[2], idx[(k[0], k[1])], a['size'], a['stores'], round(a['fc'], 1), a['sold3'], a['on_hand'], a['in_transit'], a['hs'], a['hr'], a['ho'], a['short'], a['excess'], cover(a['on_hand'] + a['in_transit'], a['fc']), a['send']])
    srows.sort(key=lambda x: (x[1], -x[4]))
    json.dump({'role': ro, 'options': {'cols': OC, 'rows': orows}, 'skus': {'cols': SC, 'rows': srows}}, open(D + f'network/{r}.json', 'w'), allow_nan=False, separators=(',', ':'))
    tot[ro] = (len(orows), len(srows), round(sum(x[8] for x in orows), 1), sum(x[7] for x in orows))
    # tie-out: SKU rows add up to the option rows (listed SKUs only; unlisted demand is in fc_other)
    assert abs(sum(x[4] for x in srows) + sum(x[21] for x in orows) - sum(x[8] for x in orows)) < 0.003 * sum(x[8] for x in orows) + 1, ro  # rounding to 0.1 per store row
for ro, c in tot.items():
    cd = sum(s['cards'][ro]['demand'] for s in I['stores']); print(f'{ro:18s} options {c[0]:6d}  sku rows {c[1]:6d}  demand {c[2]:10.1f}  (cards {cd:10.1f})  sold3 {c[3]}')
for f in sorted(os.listdir(D + 'network')): print(f, round(os.path.getsize(D + 'network/' + f) / 1e6, 2), 'MB')
print('stores read', n_files)
