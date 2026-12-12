'use client';
import { useEffect, useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import Kpi from '../../components/Kpi'; import DataTable from '../../components/DataTable'; import ContribTable from '../../components/ContribTable';
import { useData, Loading, toObjects, autoCols } from '../../lib/data'; import { useSkus } from '../../lib/skus'; import { n0, n1, C } from '../../lib/format';

const Step = ({ n, open = true, onToggle, onClose, children }) => <div className="step"><span className="n">{n}</span><h2 style={{ margin: 0 }}>{children}</h2>
  {onToggle && <button className="mini" onClick={onToggle}>{open ? '▲ Hide' : '▼ Show'}</button>}{onClose && <button className="mini" onClick={onClose}>✕ Close</button>}</div>;
const toObj = t => t.rows.map(r => Object.fromEntries(t.cols.map((c, i) => [c, r[i]])));
const pct = v => v == null ? '' : n1(v) + '%';
const WH = { bagalur: 'Bagalur', kolkata: 'Kolkata', bhiwandi: 'Bhiwandi', ggn: 'GGN' };
const whName = k => WH[k] || k;

function Compare({ names, a, b, height, aName = 'Units needed', bName = 'Can be sent now' }) {
  return <Plot height={height} layout={{ barmode: 'group', bargap: 0.35, bargroupgap: 0.08, margin: { l: 190, r: 60, t: 8, b: 56 }, xaxis: { rangemode: 'tozero' }, yaxis: { autorange: 'reversed', automargin: true }, legend: { orientation: 'h', y: -0.16 } }}
    data={[{ type: 'bar', orientation: 'h', y: names, x: a, name: aName, marker: { color: C.blue }, text: a.map(v => n0(v)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + aName + ': %{x:,.0f}<extra></extra>' },
           { type: 'bar', orientation: 'h', y: names, x: b, name: bName, marker: { color: C.orange }, text: b.map(v => n0(v)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + bName + ': %{x:,.0f}<extra></extra>' }]} />;
}

function HowTo() {
  return <details className="how"><summary>How this plan is made, and how far to trust it</summary>
    <div className="section-note" style={{ color: 'var(--text)' }}>
      <p><b>Forecast.</b> An XGBoost model forecasts, for every store and SKU, the units that will sell in <b>1–21 December 2026</b>, using only sales up to October. It is multiplied by a category season number (for example jackets 2.30) to get the expected sales for the window.</p>
      <p><b>Keep.</b> The pieces that each still have at least a 20% chance of selling in the window. <b>Need</b> = keep − units on shelf (27 Nov) − units in transit. <b>Send</b> = need, limited by what the four warehouses hold; for each SKU the fastest-selling store is served first.</p>
      <p><b>Refill vs ranging.</b> Refill = the store has sold this SKU before. Ranging = new to the store (sold elsewhere in the network): lower confidence, and it can be dropped without changing the refill plan.</p>
      <p><b>What was tested.</b> On past months (Aug, Sep, Oct 2026) at equal shelf stock the model covered 74.0% of real sales, against 65.6% for the current rule. The plan itself could not be tested against real outcomes, because there is no stock history.</p>
      <p><b>Limits.</b> SKU-level error is high, so use single SKUs to decide where stock goes, not to promise sales. The Bagalur list is cut at 10,000 rows, so supply is a minimum and "unmet need" is a maximum. Units only: no price data.</p></div></details>;
}

function StoreRestock({ id }) {
  const s = useData(`restock/${id}.json`);
  const [cat, setCat] = useState(null); const [hide, setHide] = useState({}); const tog = k => setHide(h => ({ ...h, [k]: !h[k] }));
  const [type, setType] = useState(''); const [only, setOnly] = useState(true); const [reason, setReason] = useState('');
  useEffect(() => { setCat(null); setType(''); setReason(''); setOnly(true); }, [id]);
  const d = s.data;
  const cats = useMemo(() => d ? d.categories : [], [d]);
  const skuAll = useMemo(() => d ? toObj(d.skus).map(r => ({ ...r, category: cats[r.cat].category, type: r.ranging ? 'Ranging' : 'Refill', why: d.reasons[r.reason], gap: Math.max(0, r.need - r.send) })) : [], [d, cats]);
  if (!d) return <Loading s={s} />;
  const S = d.summary;
  const skuRows = cat == null ? [] : skuAll.filter(r => (cat === 'all' || r.category === cat) && (!only || r.send > 0) && (!type || r.type === type) && (!reason || r.why === reason));
  const pick = r => { setCat(r.category); setHide(h => ({ ...h, 2: false })); };
  const src = Object.entries(S.sources);
  const catCols = [{ key: 'category', label: 'Category' }, { key: 'expected', label: 'Expected sales, 1–21 Dec', num: true, fmt: n0 }, { key: 'keep', label: 'Units to keep', num: true, fmt: n0 }, { key: 'shelf', label: 'On shelf + in transit', num: true, fmt: n0 },
    { key: 'need', label: 'Units needed', num: true, fmt: n0 }, { key: 'send', label: 'Can send now', num: true, fmt: n0 }, { key: 'unmet', label: 'Not covered', num: true, fmt: n0 }, { key: 'lines', label: 'Lines to send', num: true, fmt: n0 }];
  const skuCols = [{ key: 'sku', label: 'SKU' }, { key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, ...(cat === 'all' ? [{ key: 'category', label: 'Category' }] : []), { key: 'type', label: 'Type' },
    { key: 'expected', label: 'Expected sales, 1–21 Dec', num: true, fmt: v => n1(v) }, { key: 'keep', label: 'Keep', num: true, fmt: n0 }, { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 },
    { key: 'need', label: 'Units needed', num: true, fmt: n0 }, { key: 'send', label: 'Send', num: true, fmt: n0 }, { key: 'wh', label: 'Warehouse has (this SKU)', num: true, fmt: n0 }, { key: 'from', label: 'Sent from' }, { key: 'why', label: 'Why' }];
  return (<div>
    <div className="grid g4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(190px,1fr))' }}>
      <Kpi label="Units needed, 1–21 Dec" value={n0(S.need)} note={`keep ${n0(S.keep)} − shelf ${n0(S.on_hand)} − transit ${n0(S.in_transit)}`} />
      <Kpi label="Can be sent now" value={n0(S.send)} note={S.fill == null ? '' : `${pct(S.fill)} of the need, on ${n0(S.lines)} lines`} />
      <Kpi label="Not covered" value={n0(S.unmet)} note="no warehouse stock, or used by higher-priority stores" />
      <Kpi label="Refill / ranging (sent)" value={`${n0(S.refill_send)} / ${n0(S.ranging_send)}`} note="ranging = new to this store" />
    </div>
    <p className="big" style={{ marginTop: 14 }}><b>{S.store}</b> needs <b>{n0(S.need)} units</b> for 1–21 December, and <b>{n0(S.send)}</b> of them can be sent now{src.length > 0 && <> (from {src.map(([k, v], i) => <span key={k}>{i ? ', ' : ''}{whName(k)} {n0(v)}</span>)})</>}.
      {S.unmet > 0 && <> The other <b>{n0(S.unmet)}</b> cannot be covered today.</>}</p>
    {S.young && <div className="note">This store has little sales history, so its plan is indicative.</div>}
    {S.stock_unconfirmed && <div className="note">The stock-to-store match for this store is unconfirmed, so shelf stock and units needed may be off.</div>}

    <Step n={1} open={!hide[1]} onToggle={() => tog(1)}>Restock by category</Step>
    {!hide[1] && <>
      <p className="section-note">Blue is what the store needs; orange is what the warehouses can send now. <b>Click a category</b> to see its SKUs.</p>
      <Compare names={cats.map(c => c.category)} a={cats.map(c => c.need)} b={cats.map(c => c.send)} height={Math.max(240, cats.length * 54 + 70)} />
      <ContribTable columns={catCols} rows={cats} rowKey="category" selected={cat} onSelect={pick} defaultSort={{ key: 'need', dir: 'desc' }} exportName={`${S.store}_restock_by_category`.replace(/\W+/g, '_')} maxHeight={380}
        totals={{ category: 'Total', expected: S.expected, keep: S.keep, shelf: S.on_hand + S.in_transit, need: S.need, send: S.send, unmet: S.unmet, lines: S.lines }} />
      <div className="chips"><span className={'chip' + (cat === 'all' ? ' on' : '')} onClick={() => { setCat('all'); setHide(h => ({ ...h, 2: false })); }}>Show every SKU of this store</span></div>
    </>}

    {cat != null && <>
      <Step n={2} open={!hide[2]} onToggle={() => tog(2)} onClose={() => setCat(null)}>SKU restock: {cat === 'all' ? 'all categories' : cat}</Step>
      {!hide[2] && <>
        <p className="section-note">Each row is one SKU (style + colour + size). <b>Send</b> is what the warehouses can give this store; "Why" says what happened to the rest. Single SKUs sell 0 to a few units, so use these rows to decide where stock goes, not as a promise of sales.</p>
        <DataTable columns={skuCols} rows={skuRows} pageSize={25} initialSort={{ key: 'send', dir: 'desc' }} exportName={`${S.store}_${cat === 'all' ? 'all' : cat}_restock`.replace(/\W+/g, '_')} searchKeys={['sku', 'style', 'colour', 'size', 'category', 'why']}
          extra={<><select value={type} onChange={e => setType(e.target.value)}><option value="">Refill + ranging</option><option value="Refill">Refill only</option><option value="Ranging">Ranging only (new to store)</option></select>
            <select value={reason} onChange={e => setReason(e.target.value)}><option value="">All reasons</option>{d.reasons.map(x => <option key={x}>{x}</option>)}</select>
            <label><input type="checkbox" checked={only} onChange={e => setOnly(e.target.checked)} /> lines to send only</label></>} />
      </>}
    </>}
  </div>);
}

export default function Restock() {
  const ix = useData('restock_index.json'); const w = useData('warehouse.json'); const k = useSkus();
  const [id, setId] = useState(''); const [hideTop, setHideTop] = useState(false);
  useEffect(() => { const q = new URLSearchParams(window.location.search).get('store'); if (q != null) setId(q); }, []);
  const rows = useMemo(() => ix.data ? toObj(ix.data) : [], [ix.data]);
  const sku = useMemo(() => (w.data && k.v) ? toObjects(w.data.sku_supply).map(x => { const it = k.v.items[x.SKU] || {}; return { ...x, sku: it.sku || '', category: it.cat || '', style: it.style || '', colour: it.colour || '', size: it.size || '' }; }) : [], [w.data, k.v]);
  if (!ix.data) return <Loading s={ix} />;
  const top = [...rows].sort((a, b) => b.need - a.need).slice(0, 10);
  const net = rows.reduce((a, r) => ({ need: a.need + r.need, send: a.send + r.send, unmet: a.unmet + r.unmet, lines: a.lines + r.lines }), { need: 0, send: 0, unmet: 0, lines: 0 });
  const byName = [...rows].sort((a, b) => a.store.localeCompare(b.store)); const store = rows.find(r => String(r.id) === String(id));
  const choose = v => { setId(String(v)); history.replaceState(null, '', v !== '' ? `?store=${v}` : location.pathname); };
  const topCols = [{ key: 'rank', label: '#', num: true }, { key: 'store', label: 'Store' }, { key: 'need', label: 'Units needed', num: true, fmt: n0 }, { key: 'send', label: 'Can send now', num: true, fmt: n0 }, { key: 'unmet', label: 'Not covered', num: true, fmt: n0 },
    { key: 'fill', label: 'Share covered', num: true, render: v => pct(v), exportGet: r => r.fill }, { key: 'lines', label: 'Lines to send', num: true, fmt: n0 }];
  const wcols = !w.data ? [] : autoCols(w.data.usage, { warehouse: 'Warehouse', available_matched_to_selling_skus: 'Available (matches a selling SKU)', sent_in_plan: 'Sent in plan', remaining: 'Remaining', unmatched_units_not_forecastable: 'Unmatched units (not forecastable)', allocated_already_promised: 'Already allocated to other orders' });
  const scols = [{ key: 'sku', label: 'SKU' }, { key: 'category', label: 'Category' }, { key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, { key: 'warehouse_available', label: 'Warehouse available', num: true, fmt: n0 }, { key: 'need_all_stores', label: 'Need, all stores', num: true, fmt: n0 }, { key: 'sent', label: 'Sent', num: true, fmt: n0 }, { key: 'remaining', label: 'Remaining', num: true, fmt: n0 }, { key: 'unmet_need', label: 'Unmet need', num: true, fmt: n0 }, { key: 'why', label: 'Why' }];
  return (<div>
    <h1>Restock</h1>
    <p className="sub">What each store needs for <b>1–21 December 2026</b>, and what the warehouses can send now. Based on the machine-learning forecast and the stock of 27 Nov. Pick a store, or start from the top 10. Units only; an estimate (see "How this plan is made").</p>
    <div className="grid g4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(190px,1fr))' }}>
      <Kpi label="Units needed, all stores" value={n0(net.need)} note={`${rows.length} stores`} />
      <Kpi label="Can be sent now" value={n0(net.send)} note={`${pct(100 * net.send / net.need)} of the need, on ${n0(net.lines)} lines`} />
      <Kpi label="Not covered" value={n0(net.unmet)} note="a maximum: the Bagalur list is cut at 10,000 rows" />
    </div>
    <div className="tools" style={{ marginTop: 14 }}><select value={id} onChange={e => choose(e.target.value)} style={{ minWidth: 320, fontSize: 15, padding: '8px 10px' }}>
      <option value="">Select a store ({rows.length})…</option>{byName.map(r => <option key={r.id} value={r.id}>{r.store}</option>)}</select></div>

    <Step n="★" open={!hideTop} onToggle={() => setHideTop(v => !v)}>Top 10 stores by units needed</Step>
    {!hideTop && <>
      <p className="section-note">The ten stores with the largest restock need. <b>Click a store</b> to open its categories and SKUs below.</p>
      <Compare names={top.map(r => r.store)} a={top.map(r => r.need)} b={top.map(r => r.send)} height={top.length * 54 + 70} />
      <ContribTable columns={topCols} rows={top.map((r, i) => ({ ...r, rank: i + 1 }))} rowKey="id" selected={store ? store.id : null} onSelect={r => choose(r.id)} defaultSort={{ key: 'need', dir: 'desc' }} exportName="top10_stores_restock" maxHeight={420} />
      <details className="how"><summary>All {rows.length} stores</summary>
        <DataTable columns={topCols.filter(c => c.key !== 'rank')} rows={rows} pageSize={25} initialSort={{ key: 'need', dir: 'desc' }} exportName="all_stores_restock" searchKeys={['store']} onRowClick={r => choose(r.id)} /></details>
    </>}

    {store ? <><h2 style={{ marginTop: 28 }}>{store.store}</h2><StoreRestock key={store.id} id={store.id} /></> : <div className="note" style={{ marginTop: 18 }}>Select a store above, or click one in the top 10, to see its categories, SKUs and what can be sent.</div>}
    <HowTo />
    {w.data && <><h2 style={{ marginTop: 28 }}>Warehouse supply</h2>
      <p className="sub">Only Bagalur is labelled the EBO pool, but all four warehouses may be used. The Bagalur list is cut at exactly 10,000 rows, so supply is a <b>minimum</b>.</p>
      <DataTable columns={wcols} rows={toObjects(w.data.usage)} pageSize={10} exportName="warehouse_usage" />
      <h3>Plan against the current rule (December)</h3>
      <DataTable columns={autoCols(w.data.vs_rule, { plan: 'Plan', keep_pieces: 'Keep pieces', need_units: 'Need', send_units: 'Send', new_to_store_units: 'Ranging units' })} rows={toObjects(w.data.vs_rule)} pageSize={10} exportName="plan_vs_rule" />
      <h3>Sensitivity to the keep threshold</h3>
      <DataTable columns={autoCols(w.data.tau, { tau: 'Min. chance to sell' })} rows={toObjects(w.data.tau)} pageSize={10} exportName="tau_sensitivity" />
      <h3>Every SKU: warehouse stock vs store need</h3>
      <DataTable columns={scols} rows={sku} initialSort={{ key: 'unmet_need', dir: 'desc' }} exportName="sku_supply_vs_demand" pageSize={25} searchKeys={['sku', 'category', 'style', 'colour', 'size', 'why']} /></>}
  </div>);
}
