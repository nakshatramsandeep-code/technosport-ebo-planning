'use client';
import { useEffect, useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import Kpi from '../../components/Kpi'; import DataTable from '../../components/DataTable';
import { useData, Loading, toObjects, autoCols } from '../../lib/data'; import { useSkus } from '../../lib/skus'; import { n0, n1, C } from '../../lib/format';
export default function Restock() {
  const r = useData('restock.json'); const m = useData('manifest.json'); const w = useData('warehouse.json'); const k = useSkus();
  const [store, setStore] = useState(''); const [type, setType] = useState(''); const [reason, setReason] = useState(''); const [only, setOnly] = useState(true);
  useEffect(() => { const q = new URLSearchParams(window.location.search).get('store'); if (q != null) setStore(q); }, []);
  const rows = useMemo(() => {
    if (!r.data || !k.v || !m.data) return [];
    const d = r.data, sk = k.v.items, st = m.data.stores;
    return d.rows.map(x => { const it = sk[x[1]] || {}; return { sid: x[0], store: st[x[0]], sku: it.sku || '', category: it.cat || '', style: it.style || '', colour: it.colour || '', size: it.size || '', type: d.types[x[2]], expected: x[3], season: x[4], keep: x[5], on_hand: x[6], in_transit: x[7], need: x[8], send: x[9], wh: x[10], reason: d.reasons[x[11]], from: x[12] }; });
  }, [r.data, k.v, m.data]);
  const base = useMemo(() => rows.filter(x => (store === '' || x.sid === +store) && (!type || x.type === type) && (!reason || x.reason === reason)), [rows, store, type, reason]);
  const view = useMemo(() => only ? base.filter(x => x.send > 0) : base, [base, only]);
  // KPIs and chart always use every line of the selection (not just lines with send > 0), so need and unmet stay correct
  const agg = useMemo(() => { let send = 0, need = 0, lines = 0; const cat = {}; base.forEach(x => { send += x.send; need += x.need; if (x.send > 0) lines++; cat[x.category] = (cat[x.category] || 0) + x.send; }); return { send, need, lines, cat: Object.entries(cat).sort((a, b) => b[1] - a[1]).slice(0, 12) }; }, [base]);
  const sku = useMemo(() => (w.data && k.v) ? toObjects(w.data.sku_supply).map(x => { const it = k.v.items[x.SKU] || {}; return { ...x, sku: it.sku || '', category: it.cat || '', style: it.style || '', colour: it.colour || '', size: it.size || '' }; }) : [], [w.data, k.v]);
  if (!r.data || !k.v || !m.data) return <Loading s={r} />;
  const cols = [{ key: 'store', label: 'Store' }, { key: 'sku', label: 'SKU' }, { key: 'category', label: 'Category' }, { key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, { key: 'type', label: 'Type', get: x => x.type === 'ranging (new to store)' ? 'ranging' : x.type },
    { key: 'expected', label: 'Expected 3 wk', num: true, fmt: n1 }, { key: 'season', label: 'Season no.', num: true, fmt: v => Number(v).toFixed(2) }, { key: 'keep', label: 'Keep', num: true, fmt: n0 }, { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 },
    { key: 'need', label: 'Need', num: true, fmt: n0 }, { key: 'send', label: 'Send', num: true, fmt: n0 }, { key: 'wh', label: 'Warehouse avail. (SKU)', num: true, fmt: n0 }, { key: 'from', label: 'Send from' }, { key: 'reason', label: 'Reason' }];
  const wcols = autoCols(w.data.usage, { warehouse: 'Warehouse', available_matched_to_selling_skus: 'Available (matches a selling SKU)', sent_in_plan: 'Sent in plan', remaining: 'Remaining', unmatched_units_not_forecastable: 'Unmatched units (not forecastable)', allocated_already_promised: 'Already allocated to other orders' });
  const scols = [{ key: 'sku', label: 'SKU' }, { key: 'category', label: 'Category' }, { key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, { key: 'warehouse_available', label: 'Warehouse available', num: true, fmt: n0 }, { key: 'need_all_stores', label: 'Need, all stores', num: true, fmt: n0 }, { key: 'sent', label: 'Sent', num: true, fmt: n0 }, { key: 'remaining', label: 'Remaining', num: true, fmt: n0 }, { key: 'unmet_need', label: 'Unmet need', num: true, fmt: n0 }, { key: 'why', label: 'Why' }];
  return (<div>
    <h1>Restock</h1>
    <p className="sub">Plan for <b>1–21 December 2026</b> using stock of 27 Nov and the warehouses' available stock. Keep = pieces that each still have at least a 20% chance to sell in the window (forecast × season number). Need = Keep − shelf − in transit. Send = Need limited by warehouse stock; the fastest-selling store is served first. <b>Forecasts are estimates.</b></p>
    <div className="grid g4"><Kpi label="Lines to send (current filter)" value={n0(agg.lines)} /><Kpi label="Units to send" value={n0(agg.send)} /><Kpi label="Units needed" value={n0(agg.need)} note="includes lines the warehouse cannot cover" /><Kpi label="Unmet" value={n0(agg.need - agg.send)} note="maximum; Bagalur list is cut at 10,000 rows" /></div>
    <div className="card" style={{ marginTop: 12 }}><h3>Units to send by category (current filter, top 12)</h3>
      <Plot height={280} data={[{ type: 'bar', x: agg.cat.map(x => x[0]), y: agg.cat.map(x => x[1]), marker: { color: C.blue }, hovertemplate: '%{x}: %{y:,.0f} units<extra></extra>' }]} layout={{ yaxis: { title: 'units to send', rangemode: 'tozero' }, xaxis: { tickangle: -40 } }} /></div>
    <h2>Restock list</h2>
    <DataTable columns={cols} rows={view} initialSort={{ key: 'send', dir: 'desc' }} exportName={`restock_${store === '' ? 'all_stores' : m.data.stores[+store].replace(/\W+/g, '_')}`} pageSize={50} searchKeys={['store', 'sku', 'category', 'style', 'colour', 'size', 'reason']}
      extra={<><select value={store} onChange={e => setStore(e.target.value)}><option value="">All stores</option>{m.data.stores.map((x, i) => <option key={x} value={i}>{x}</option>)}</select>
        <select value={type} onChange={e => setType(e.target.value)}><option value="">Refill + ranging</option><option value="refill">Refill only</option><option value="ranging (new to store)">Ranging (new to store) only</option></select>
        <select value={reason} onChange={e => setReason(e.target.value)}><option value="">All reasons</option>{r.data.reasons.map(x => <option key={x}>{x}</option>)}</select>
        <label><input type="checkbox" checked={only} onChange={e => setOnly(e.target.checked)} /> lines with send &gt; 0 only</label></>} />
    <div className="note"><b>Refill</b> = the store has sold this SKU before. <b>Ranging</b> = new to the store (sold elsewhere in the network); lower confidence, can be dropped without changing the refill lines. Unticking the box shows lines with need but nothing sent, with the reason.</div>
    {w.data && <><h2>Warehouse supply</h2>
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
