'use client';
import { useMemo, useState } from 'react';
import Link from 'next/link';
import Plot from '../../components/Plot'; import Kpi from '../../components/Kpi'; import DataTable from '../../components/DataTable'; import DrillDown from '../../components/DrillDown';
import { useData, Loading, toObjects } from '../../lib/data'; import { useSkus, STATUS } from '../../lib/skus'; import { n0, n1, pct, C, STATUS_COLOR } from '../../lib/format';
function StoreDetail({ store, skus }) {
  const s = useData(`store/${store.id}.json`);
  const rows = useMemo(() => s.data ? s.data.rows : null, [s.data]);
  const items = useMemo(() => rows ? rows.map(r => { const it = skus.items[r[0]]; return { cat: it.cat, style: it.style, colour: it.colour, size: it.size, sku: it.sku, u3: r[1] + r[2] + r[3], on_hand: r[4], in_transit: r[5], need: r[8], send: r[9] }; }) : [], [rows, skus]);
  const counts = useMemo(() => { const c = {}; (rows || []).forEach(r => { const k = STATUS[r[6]]; c[k] = (c[k] || 0) + 1; }); return c; }, [rows]);
  if (!rows) return <Loading s={s} />;
  const st = ['Empty', 'Low', 'OK', 'Extra', 'No sale', 'Not stocked yet'];
  return (<div>
    <div className="grid g4">
      <Kpi label="Units Aug–Oct" value={n0(store.units_3m)} note={`${n1(store.share_units_3m)}% of network`} />
      <Kpi label="Empty share" value={pct(store.empty_pct)} note={`${n0(store.Empty)} of ${n0(store.selling_items)} selling items`} />
      <Kpi label="Broken-size share" value={pct(store.broken_sizes_pct)} note="style-colours missing a main size" />
      <Kpi label="Dec restock" value={`${n0(store.units_send)} / ${n0(store.units_need)}`} note="units to send / need" />
    </div>
    <div className="card" style={{ margin: '12px 0' }}><h3>Items by status in this store (any item with stock, sales or a restock line; 'Not stocked yet' = new-to-store restock lines)</h3>
      <Plot height={230} data={[{ type: 'bar', orientation: 'h', y: st.filter(x => counts[x]), x: st.filter(x => counts[x]).map(x => counts[x]), marker: { color: st.filter(x => counts[x]).map(x => STATUS_COLOR[x]) }, text: st.filter(x => counts[x]).map(x => n0(counts[x])), textposition: 'outside', hovertemplate: '%{y}: %{x:,.0f}<extra></extra>' }]} layout={{ margin: { l: 80, r: 50, t: 8, b: 30 }, yaxis: { autorange: 'reversed', showgrid: false }, xaxis: { title: 'items' } }} /></div>
    <h3>Drill-down for {store.Store}</h3>
    <DrillDown items={items} metrics={[{ key: 'u3', label: 'Units Aug–Oct' }, { key: 'on_hand', label: 'On shelf' }, { key: 'in_transit', label: 'In transit' }, { key: 'need', label: 'Dec need' }, { key: 'send', label: 'Dec send' }]} primary="u3" exportName={`store_${store.id}`} />
    <p style={{ marginTop: 10 }}><Link href={`/restock/?store=${store.id}`}>Open this store's restock list ›</Link></p>
  </div>);
}
export default function Stores() {
  const s = useData('stores.json'); const k = useSkus(); const [sel, setSel] = useState(null);
  const rows = useMemo(() => s.data ? toObjects(s.data) : [], [s.data]);
  const cohort = useMemo(() => { const m = {}; rows.forEach(r => { const c = m[r.cohort] || (m[r.cohort] = { cohort: r.cohort, stores: 0, units_3m: 0, Empty: 0, selling_items: 0, units_send: 0, units_need: 0 }); c.stores++; c.units_3m += r.units_3m; c.Empty += r.Empty; c.selling_items += r.selling_items; c.units_send += r.units_send || 0; c.units_need += r.units_need || 0; }); return Object.values(m).map(c => ({ ...c, empty_pct: c.Empty / c.selling_items * 100, share: 0 })).sort((a, b) => a.cohort.localeCompare(b.cohort)); }, [rows]);
  if (!s.data || !k.v) return <Loading s={s} />;
  const tot = cohort.reduce((a, c) => a + c.units_3m, 0); cohort.forEach(c => { c.share = c.units_3m / tot * 100; });
  const sorted = [...rows].sort((a, b) => b.empty_pct - a.empty_pct);
  const flag = r => [r.young_store ? 'young store' : '', r.stock_map_unconfirmed ? 'stock mapping unconfirmed' : ''].filter(Boolean).join(', ');
  const cols = [
    { key: 'Store', label: 'Store' }, { key: 'cohort', label: 'Cohort' }, { key: 'first_sale', label: 'First sale*' }, { key: 'units_3m', label: 'Units Aug–Oct', num: true, fmt: n0 }, { key: 'share_units_3m', label: '% of network', num: true, fmt: pct },
    { key: 'selling_items', label: 'Selling items', num: true, fmt: n0 }, { key: 'Empty', label: 'Empty', num: true, fmt: n0 }, { key: 'Low', label: 'Low', num: true, fmt: n0 }, { key: 'OK', label: 'OK', num: true, fmt: n0 }, { key: 'Extra', label: 'Extra', num: true, fmt: n0 },
    { key: 'empty_pct', label: 'Empty %', num: true, fmt: pct }, { key: 'broken_sizes_pct', label: 'Broken-size %', num: true, fmt: pct }, { key: 'risk_units_per_week', label: 'Units at risk /wk', num: true, fmt: n0 },
    { key: 'excess_units', label: 'Excess units', num: true, fmt: n0 }, { key: 'dead_stock_units', label: 'No-sale stock', num: true, fmt: n0 }, { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 },
    { key: 'units_need', label: 'Dec need', num: true, fmt: n0 }, { key: 'units_send', label: 'Dec send', num: true, fmt: n0 }, { key: 'unmet', label: 'Unmet', num: true, fmt: n0 }, { key: 'flags', label: 'Flags', get: flag }];
  const cc = { 'new (<=3 mo)': C.orange, 'growing (4-9 mo)': C.aqua, 'established (10+ mo)': C.blue };
  return (<div>
    <h1>Stores</h1>
    <p className="sub">All {rows.length} active stores. Click a store for its drill-down. *First sale is only a proxy for opening; there are no opening dates. Cohorts: new = 3 months or fewer observed, growing 4–9, established 10+.</p>
    <div className="card"><h3>Empty share by store (Aug–Oct sellers), sorted</h3>
      <Plot height={340} data={Object.keys(cc).map(c => { const g = sorted.filter(r => r.cohort === c); return { type: 'bar', name: c, x: g.map(r => r.Store), y: g.map(r => r.empty_pct), marker: { color: cc[c] }, hovertemplate: '%{x}<br>%{y:.1f}% empty<extra>' + c + '</extra>' }; })}
        layout={{ barmode: 'overlay', xaxis: { categoryorder: 'array', categoryarray: sorted.map(r => r.Store), tickangle: -70, tickfont: { size: 9 } }, yaxis: { title: '% of selling items empty', rangemode: 'tozero' }, margin: { l: 56, r: 16, t: 10, b: 130 }, legend: { orientation: 'h', y: -0.55 } }} /></div>
    <h2>By cohort</h2>
    <DataTable pageSize={10} exportName="store_cohorts" rows={cohort} columns={[{ key: 'cohort', label: 'Cohort' }, { key: 'stores', label: 'Stores', num: true, fmt: n0 }, { key: 'units_3m', label: 'Units Aug–Oct', num: true, fmt: n0 }, { key: 'share', label: '% of network', num: true, fmt: pct }, { key: 'empty_pct', label: 'Empty %', num: true, fmt: pct }, { key: 'units_need', label: 'Dec need', num: true, fmt: n0 }, { key: 'units_send', label: 'Dec send', num: true, fmt: n0 }]} />
    <h2>All stores</h2>
    <DataTable columns={cols} rows={rows} initialSort={{ key: 'units_3m', dir: 'desc' }} onRowClick={r => { setSel(r); setTimeout(() => document.getElementById('detail')?.scrollIntoView({ behavior: 'smooth' }), 50); }} exportName="stores" pageSize={30} searchKeys={['Store', 'cohort']} />
    <div id="detail">{sel && <div style={{ marginTop: 24 }}><h2>{sel.Store} <span className="pill">{sel.cohort}</span></h2><StoreDetail key={sel.id} store={sel} skus={k.v} /></div>}</div>
  </div>);
}
