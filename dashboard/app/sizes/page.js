'use client';
import { useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import DataTable from '../../components/DataTable'; import Kpi from '../../components/Kpi';
import { useData, Loading, toObjects } from '../../lib/data'; import { n0, n1, pct, C } from '../../lib/format';
export default function Sizes() {
  const s = useData('sizes.json'); const [store, setStore] = useState(''); const [cat, setCat] = useState(''); const [only, setOnly] = useState(true);
  const rows = useMemo(() => { if (!s.data) return []; const d = s.data; return toObjects(s.data).map(r => ({ ...r, store: d.stores[r.Store], category: r.Category >= 0 ? d.cats[r.Category] : 'Unmapped' })); }, [s.data]);
  const view = useMemo(() => rows.filter(r => (!store || r.store === store) && (!cat || r.category === cat) && (!only || r.broken)), [rows, store, cat, only]);
  const byStore = useMemo(() => { const m = {}; rows.forEach(r => { const o = m[r.store] || (m[r.store] = { n: 0, b: 0 }); o.n++; o.b += r.broken; }); return Object.entries(m).map(([k, v]) => ({ k, n: v.n, pct: v.b / v.n * 100 })).sort((a, b) => b.pct - a.pct); }, [rows]);
  const byCat = useMemo(() => { const m = {}; rows.forEach(r => { const o = m[r.category] || (m[r.category] = { n: 0, b: 0 }); o.n++; o.b += r.broken; }); return Object.entries(m).filter(([, v]) => v.n >= 50).map(([k, v]) => ({ k, n: v.n, pct: v.b / v.n * 100 })).sort((a, b) => a.pct - b.pct); }, [rows]);
  if (!s.data) return <Loading s={s} />;
  const d = s.data; const tot = rows.length, br = rows.reduce((a, r) => a + r.broken, 0);
  const cols = [{ key: 'store', label: 'Store' }, { key: 'category', label: 'Category' }, { key: 'Style', label: 'Style' }, { key: 'Colour', label: 'Colour' }, { key: 'sold_3m', label: 'Units Aug–Oct', num: true, fmt: n0 }, { key: 'main_sizes', label: 'Main sizes (≥10% of sales)' }, { key: 'missing_main', label: 'Main sizes missing', num: true, fmt: n0 }, { key: 'missing_sizes', label: 'Missing sizes' }, { key: 'broken', label: 'Broken?', render: v => v ? <span className="pill" style={{ color: 'var(--crit)', borderColor: 'var(--crit)' }}>▲ broken</span> : <span className="pill">ok</span> }];
  return (<div>
    <h1>Sizes</h1>
    <p className="sub">A style-colour is <b>broken</b> in a store when it sold 3+ units in Aug–Oct and a <b>main size</b> (at least 10% of that style-colour's sales) has no stock there. Full list below, with filters.</p>
    <div className="grid g4"><Kpi label="Selling store × style-colours" value={n0(tot)} /><Kpi label="Broken (missing a main size)" value={n0(br)} note={`${n1(br / tot * 100)}% of selling store × style-colours`} /><Kpi label="Rows shown" value={n0(view.length)} note="after the filters below" /></div>
    <div className="note warn">The broken-size share is sensitive to the rule. It reaches about 90% when only regular sellers are counted (see Overview, stress tests). Read it as "very high", not an exact figure.</div>
    <div className="grid g2">
      <div className="card"><h3>Broken-size share by store</h3><Plot height={360} data={[{ type: 'bar', x: byStore.map(r => r.k), y: byStore.map(r => r.pct), marker: { color: C.blue }, customdata: byStore.map(r => r.n), hovertemplate: '%{x}<br>%{y:.1f}% of %{customdata:,.0f} style-colours<extra></extra>' }]} layout={{ yaxis: { title: '% broken', rangemode: 'tozero', range: [0, 100] }, xaxis: { tickangle: -70, tickfont: { size: 9 } }, margin: { l: 56, r: 10, t: 10, b: 130 } }} /></div>
      <div className="card"><h3>Broken-size share by category (50+ style-colours)</h3><Plot height={360} data={[{ type: 'bar', orientation: 'h', y: byCat.map(r => r.k), x: byCat.map(r => r.pct), marker: { color: C.blue }, customdata: byCat.map(r => r.n), hovertemplate: '%{y}<br>%{x:.1f}% of %{customdata:,.0f}<extra></extra>' }]} layout={{ xaxis: { title: '% broken', range: [0, 100] }, yaxis: { tickfont: { size: 10 } }, margin: { l: 130, r: 10, t: 10, b: 40 } }} /></div>
    </div>
    <h2>All store × style-colour rows</h2>
    <DataTable columns={cols} rows={view} initialSort={{ key: 'sold_3m', dir: 'desc' }} exportName="size_gaps" pageSize={25} searchKeys={['store', 'category', 'Style', 'Colour', 'missing_sizes']}
      extra={<><select value={store} onChange={e => setStore(e.target.value)}><option value="">All stores</option>{d.stores.map(x => <option key={x}>{x}</option>)}</select>
        <select value={cat} onChange={e => setCat(e.target.value)}><option value="">All categories</option>{d.cats.map(x => <option key={x}>{x}</option>)}</select>
        <label><input type="checkbox" checked={only} onChange={e => setOnly(e.target.checked)} /> broken only</label></>} />
  </div>);
}
