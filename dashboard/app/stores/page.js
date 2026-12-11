'use client';
import { useEffect, useMemo, useState } from 'react';
import ContribTable from '../../components/ContribTable';
import { useData, Loading, toObjects } from '../../lib/data'; import { useSkus } from '../../lib/skus'; import { n0, n1 } from '../../lib/format';

// ---- how a style / SKU is judged: sell-through over Aug–Oct = sold / (sold + on the shelf now) ----
const GOOD = 0.6, STEADY = 0.35, MIN_STYLE = 10, MIN_SKU = 3;
const verdictOf = (u3, onHand, min) => { if (u3 < min) return 'Too little data'; const st = u3 / (u3 + onHand); return st >= GOOD ? 'Going well' : st >= STEADY ? 'Steady' : 'Slow'; };
const VERDICTS = ['Going well', 'Steady', 'Slow', 'Too little data'];
const ICON = { 'Going well': '▲', Steady: '●', Slow: '▼', 'Too little data': '·' };
const COLOR = { 'Going well': 'var(--good)', Steady: 'var(--muted)', Slow: 'var(--crit)', 'Too little data': 'var(--muted)' };
const trendOf = (aug, sep, oct) => { const base = (aug + sep) / 2; if (base === 0) return oct > 0 ? 'New' : '–'; const r = oct / base; return r >= 1.2 ? '▲ Rising' : r <= 0.8 ? '▼ Falling' : '● Flat'; };
const Verdict = ({ v }) => <span style={{ color: COLOR[v], fontWeight: 600, whiteSpace: 'nowrap' }}>{ICON[v]} {v}</span>;

/** Group rows by a key and add totals, share of the parent, sell-through, trend and verdict. */
function group(items, keyFn, unitsOf, min) {
  const m = new Map();
  for (const it of items) { const k = keyFn(it); let g = m.get(k); if (!g) { g = { name: k, units: 0, u3: 0, aug: 0, sep: 0, oct: 0, on_hand: 0, transit: 0, need: 0, send: 0, n: 0 }; m.set(k, g); }
    g.units += unitsOf(it); g.u3 += it.u3; g.aug += it.aug; g.sep += it.sep; g.oct += it.oct; g.on_hand += it.on_hand; g.transit += it.transit; g.need += it.need; g.send += it.send; g.n++; }
  const rows = [...m.values()].filter(g => g.units > 0 || g.need > 0); const tot = rows.reduce((a, g) => a + g.units, 0);
  rows.forEach(g => { g.share = tot ? g.units / tot * 100 : 0; g.sell_through = g.u3 + g.on_hand > 0 ? g.u3 / (g.u3 + g.on_hand) * 100 : null; g.trend = trendOf(g.aug, g.sep, g.oct); g.verdict = verdictOf(g.u3, g.on_hand, min); });
  return { rows, total: rows.reduce((a, g) => ({ units: a.units + g.units, on_hand: a.on_hand + g.on_hand, transit: a.transit + g.transit, need: a.need + g.need, send: a.send + g.send }), { units: 0, on_hand: 0, transit: 0, need: 0, send: 0 }) };
}

function StoreView({ store, skus, period }) {
  const s = useData(`store/${store.id}.json`);
  const [cat, setCat] = useState(null); const [style, setStyle] = useState(null); const [vStyle, setVStyle] = useState('All'); const [vSku, setVSku] = useState('All');
  const items = useMemo(() => s.data ? s.data.rows.map(r => { const it = skus.items[r[0]]; return { cat: it.cat, style: it.style, colour: it.colour, size: it.size, sku: it.sku, aug: r[1], sep: r[2], oct: r[3], u3: r[1] + r[2] + r[3], on_hand: r[4], transit: r[5], need: r[8], send: r[9], hist: r[11] }; }) : [], [s.data, skus]);
  const unitsOf = period === '3m' ? (it => it.u3) : (it => it.hist); const plabel = period === '3m' ? 'in the last 3 months (Aug–Oct 2026)' : 'over all history (Apr 2025–Oct 2026)';
  const cats = useMemo(() => group(items, it => it.cat, unitsOf, MIN_STYLE), [items, period]);
  const styles = useMemo(() => cat ? group(items.filter(it => it.cat === cat), it => it.style, unitsOf, MIN_STYLE) : null, [items, cat, period]);
  const skuRows = useMemo(() => { if (!style) return null; const g = items.filter(it => it.cat === cat && it.style === style); const tot = g.reduce((a, it) => a + unitsOf(it), 0);
    const rows = g.filter(it => unitsOf(it) > 0 || it.need > 0).map(it => ({ ...it, units: unitsOf(it), share: tot ? unitsOf(it) / tot * 100 : 0, sell_through: it.u3 + it.on_hand > 0 ? it.u3 / (it.u3 + it.on_hand) * 100 : null, trend: trendOf(it.aug, it.sep, it.oct), verdict: verdictOf(it.u3, it.on_hand, MIN_SKU) }));
    rows.sort((a, b) => b.units - a.units); rows.forEach((r, i) => { r.rank = i + 1; }); return { rows, total: rows.reduce((a, r) => ({ units: a.units + r.units, on_hand: a.on_hand + r.on_hand, transit: a.transit + r.transit, need: a.need + r.need, send: a.send + r.send }), { units: 0, on_hand: 0, transit: 0, need: 0, send: 0 }) }; }, [items, cat, style, period]);
  if (!s.data) return <Loading s={s} />;
  const pickCat = r => { setCat(r.name); setStyle(null); setVStyle('All'); }; const pickStyle = r => { setStyle(r.name); setVSku('All'); };
  const common = [{ key: 'on_hand', label: 'On shelf now', num: true, fmt: n0 }, { key: 'transit', label: 'In transit', num: true, fmt: n0 }, { key: 'need', label: 'Units required 1–21 Dec', num: true, fmt: n0 }, { key: 'send', label: 'Warehouse can send', num: true, fmt: n0 }];
  const catCols = [{ key: 'name', label: 'Category' }, { key: 'units', label: 'Units sold', num: true, fmt: n0 }, { key: 'share', label: '% of this store', num: true, bar: true, fmt: v => n1(v) + '%' }, ...common];
  const styleCols = [{ key: 'name', label: 'Style' }, { key: 'units', label: 'Units sold', num: true, fmt: n0 }, { key: 'share', label: '% of category', num: true, bar: true, fmt: v => n1(v) + '%' },
    { key: 'verdict', label: 'How it is going', render: v => <Verdict v={v} /> }, { key: 'sell_through', label: 'Sell-through', num: true, fmt: v => v == null ? '' : Math.round(v) + '%' }, { key: 'trend', label: 'Trend' }, ...common];
  const skuCols = [{ key: 'rank', label: '#', num: true }, { key: 'sku', label: 'SKU' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, { key: 'units', label: 'Units sold', num: true, fmt: n0 }, { key: 'share', label: '% of style', num: true, bar: true, fmt: v => n1(v) + '%' },
    { key: 'verdict', label: 'How it is going', render: v => <Verdict v={v} />, exportGet: r => r.verdict }, { key: 'sell_through', label: 'Sell-through', num: true, fmt: v => v == null ? '' : Math.round(v) + '%' }, ...common];
  const sv = styles ? VERDICTS.reduce((a, v) => ({ ...a, [v]: styles.rows.filter(r => r.verdict === v).length }), {}) : {};
  const ku = skuRows ? VERDICTS.reduce((a, v) => ({ ...a, [v]: skuRows.rows.filter(r => r.verdict === v).length }), {}) : {};
  const Chips = ({ counts, v, set }) => <div className="chips">{['All', ...VERDICTS].map(x => <span key={x} className={'chip' + (v === x ? ' on' : '')} onClick={() => set(x)}>{x}{x === 'All' ? '' : ` (${counts[x] || 0})`}</span>)}</div>;
  const unitsStore = cats.total.units;
  return (<div>
    <p className="big"><b>{store.Store}</b> sold <b>{n0(unitsStore)} units</b> {plabel}{period === '3m' ? <>, <b>{n1(store.share_units_3m)}%</b> of the whole network</> : null}. For <b>1–21 Dec</b> this store needs <b>{n0(cats.total.need)} units</b> to be stocked as its history suggests; the warehouses can send <b>{n0(cats.total.send)}</b> of those now.</p>
    <div className="step"><span className="n">1</span><h2 style={{ margin: 0 }}>Which categories contribute most in this store</h2></div>
    <p className="sub">Click a category to see its styles. Sorted by units sold; click any heading to sort differently.</p>
    <ContribTable columns={catCols} rows={cats.rows} rowKey="name" selected={cat} onSelect={pickCat} defaultSort={{ key: 'units', dir: 'desc' }} totals={{ name: 'Total', ...cats.total, share: 100 }} exportName={`${store.Store}_categories`.replace(/\W+/g, '_')} maxHeight={420} />
    {cat && styles && <><div className="step"><span className="n">2</span><h2 style={{ margin: 0 }}>Styles in {cat}</h2></div>
      <p className="sub">Which styles carry the category and which are going well. <b>How it is going</b> uses sell-through over Aug–Oct = units sold ÷ (units sold + units on the shelf now): <b>Going well</b> 60% or more, <b>Steady</b> 35–60%, <b>Slow</b> under 35%, and "Too little data" below {MIN_STYLE} units. <b>Trend</b> compares October with the average of Aug and Sep. These cut-offs are my proposal.</p>
      <Chips counts={sv} v={vStyle} set={setVStyle} />
      <ContribTable columns={styleCols} rows={styles.rows.filter(r => vStyle === 'All' || r.verdict === vStyle)} rowKey="name" selected={style} onSelect={pickStyle} defaultSort={{ key: 'units', dir: 'desc' }} totals={vStyle === 'All' ? { name: 'Total', ...styles.total, share: 100 } : null} exportName={`${store.Store}_${cat}_styles`.replace(/\W+/g, '_')} maxHeight={460} /></>}
    {cat && style && skuRows && <><div className="step"><span className="n">3</span><h2 style={{ margin: 0 }}>SKUs of style {style} ({cat})</h2></div>
      <p className="sub">Each row is one colour and size. <b>Units required</b> = the units this store should receive for 1–21 Dec so it holds what its sales history suggests, minus what is already on the shelf and in transit. SKUs that sold out ("Going well" with 0 on the shelf) are the first to restock.</p>
      <Chips counts={ku} v={vSku} set={setVSku} />
      <ContribTable columns={skuCols} rows={skuRows.rows.filter(r => vSku === 'All' || r.verdict === vSku)} rowKey="sku" defaultSort={{ key: 'units', dir: 'desc' }} totals={vSku === 'All' ? { sku: 'Total', ...skuRows.total, share: 100 } : null} exportName={`${store.Store}_${style}_skus`.replace(/\W+/g, '_')} maxHeight={520} />
      <div className="note">For style <b>{style}</b> this store needs <b>{n0(skuRows.total.need)} units</b> in total; the warehouses can send <b>{n0(skuRows.total.send)}</b> now.</div></>}
  </div>);
}

export default function Stores() {
  const s = useData('stores.json'); const k = useSkus(); const [id, setId] = useState(''); const [period, setPeriod] = useState('3m');
  useEffect(() => { const q = new URLSearchParams(window.location.search).get('store'); if (q != null) setId(q); }, []);
  const stores = useMemo(() => s.data ? toObjects(s.data).sort((a, b) => a.Store.localeCompare(b.Store)) : [], [s.data]);
  if (!s.data || !k.v) return <Loading s={s} />;
  const store = stores.find(x => String(x.id) === String(id));
  return (<div>
    <h1>Stores</h1>
    <p className="sub">Pick a store. Then go down Category › Style › SKU to see what contributes, how each is going, and how many units this store needs.</p>
    <div className="tools">
      <select value={id} onChange={e => setId(e.target.value)} style={{ minWidth: 300, fontSize: 15, padding: '8px 10px' }}><option value="">Select a store ({stores.length})…</option>{stores.map(x => <option key={x.id} value={x.id}>{x.Store}</option>)}</select>
      <span style={{ color: 'var(--muted)' }}>Contribution based on:</span>
      <span className={'chip' + (period === '3m' ? ' on' : '')} onClick={() => setPeriod('3m')}>Last 3 months</span><span className={'chip' + (period === 'all' ? ' on' : '')} onClick={() => setPeriod('all')}>All history</span>
    </div>
    {store ? <StoreView key={store.id} store={store} skus={k.v} period={period} /> : <div className="note">Select a store above to begin.</div>}
  </div>);
}
