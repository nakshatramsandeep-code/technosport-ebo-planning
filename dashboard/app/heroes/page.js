'use client';
import { useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import DataTable from '../../components/DataTable'; import Kpi from '../../components/Kpi';
import { useData, Loading, toObjects } from '../../lib/data'; import { n0, n2, pct1, CLASS_COLOR } from '../../lib/format';
export default function Heroes() {
  const s = useData('heroes.json'); const [cls, setCls] = useState(''); const [cat, setCat] = useState('');
  const rows = useMemo(() => s.data ? toObjects(s.data) : [], [s.data]);
  if (!s.data) return <Loading s={s} />;
  const cats = [...new Set(rows.map(r => r.Category))].sort(); const classes = s.data.classes;
  const view = rows.filter(r => (!cls || r.class === cls) && (!cat || r.Category === cat));
  const cnt = c => rows.filter(r => r.class === c).length; const units = c => rows.filter(r => r.class === c).reduce((a, r) => a + r.sold_3m, 0); const tot = rows.reduce((a, r) => a + r.sold_3m, 0);
  const order = ['Not enough volume', 'Regular', 'Slow', 'Potential hero', 'Hero'];
  const cols = [{ key: 'Style', label: 'Style' }, { key: 'Colour', label: 'Colour' }, { key: 'Category', label: 'Category' }, { key: 'class', label: 'Class', render: v => <span className="pill" style={{ borderColor: CLASS_COLOR[v], color: 'var(--text)' }}>{v}</span> },
    { key: 'sold_3m', label: 'Units Aug–Oct', num: true, fmt: n0 }, { key: 'stock', label: 'Stock (27 Nov)', num: true, fmt: n0 }, { key: 'sell_through', label: 'Sell-through', num: true, fmt: pct1 }, { key: 'selling_store_sku_pairs', label: 'Store-SKUs selling', num: true, fmt: n0 }];
  return (<div>
    <h1>Heroes</h1>
    <p className="sub">Style-colours ranked by units <b>and</b> sell-through (sold ÷ (sold + stock)). A high-selling item with lots of stock is not a hero; a fast-emptying one with modest sales is a potential hero. Style-colours with too little volume are not classified.</p>
    <div className="grid g4">{['Hero', 'Potential hero', 'Regular', 'Slow', 'Not enough volume'].map(c => <Kpi key={c} label={c} value={n0(cnt(c))} note={`${n2(units(c) / tot * 100)}% of Aug–Oct units`} />)}</div>
    <div className="card" style={{ marginTop: 14 }}><h3>Units sold vs sell-through (each dot = one style-colour)</h3>
      <Plot height={400} data={order.map(c => { const g = rows.filter(r => r.class === c && r.sold_3m > 0); const strong = c === 'Hero' || c === 'Potential hero' || c === 'Slow'; return { type: 'scatter', mode: 'markers', name: c, x: g.map(r => r.sold_3m), y: g.map(r => r.sell_through), text: g.map(r => `${r.Style} ${r.Colour} (${r.Category})`), marker: { size: strong ? 9 : 6, color: CLASS_COLOR[c], opacity: strong ? 0.85 : 0.5, line: { color: '#fff', width: 1 } }, hovertemplate: '%{text}<br>%{x:,.0f} units, sell-through %{y:.0%}<extra>' + c + '</extra>' }; })}
        layout={{ xaxis: { type: 'log', title: 'units sold Aug–Oct (log scale)' }, yaxis: { title: 'sell-through', tickformat: '.0%', range: [0, 1.02] }, legend: { orientation: 'h', y: -0.25 } }} /></div>
    <h2>All style-colours</h2>
    <DataTable columns={cols} rows={view} initialSort={{ key: 'sold_3m', dir: 'desc' }} exportName="heroes" pageSize={25}
      extra={<><select value={cls} onChange={e => setCls(e.target.value)}><option value="">All classes</option>{classes.map(c => <option key={c}>{c}</option>)}</select>
        <select value={cat} onChange={e => setCat(e.target.value)}><option value="">All categories</option>{cats.map(c => <option key={c}>{c}</option>)}</select></>} />
  </div>);
}
