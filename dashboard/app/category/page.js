'use client';
import { useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import DataTable from '../../components/DataTable'; import DrillDown from '../../components/DrillDown';
import { useData, Loading, toObjects } from '../../lib/data'; import { useSkus } from '../../lib/skus'; import { n0, n1, n2, pct, C } from '../../lib/format';
export default function Category() {
  const s = useData('categories.json'); const k = useSkus(); const [pick, setPick] = useState([]);
  const rows = useMemo(() => s.data ? toObjects(s.data) : [], [s.data]);
  const top = useMemo(() => [...rows].sort((a, b) => b.units_3m - a.units_3m).slice(0, 5).map(r => r.Category), [rows]);
  if (!s.data || !k.v) return <Loading s={s} />;
  const d = s.data; const shown = pick.length ? pick : top; const pal = [C.blue, C.orange, C.aqua, C.yellow, C.violet];
  const cols = [
    { key: 'Category', label: 'Category' }, { key: 'units_3m', label: 'Units Aug–Oct', num: true, fmt: n0 }, { key: 'share_units_3m', label: '% of network units', num: true, fmt: pct },
    { key: 'selling_items', label: 'Selling store-items', num: true, fmt: n0 }, { key: 'empty_pct', label: 'Empty %', num: true, fmt: pct },
    { key: 'units_at_risk_per_week', label: 'Units at risk /wk', num: true, fmt: n0 }, { key: 'excess_units_above_keep', label: 'Excess above keep', num: true, fmt: n0 },
    { key: 'no_sale_3m_stock_units', label: 'Stock, no sale 3 mo', num: true, fmt: n0 }, { key: 'on_hand_total', label: 'On shelf', num: true, fmt: n0 },
    { key: 'units_need', label: 'Dec need', num: true, fmt: n0 }, { key: 'units_send', label: 'Dec send', num: true, fmt: n0 }, { key: 'unmet', label: 'Unmet', num: true, fmt: n0 },
    { key: 'season_Dec', label: 'Dec season no.', num: true, fmt: n2 }, { key: 'season_used', label: 'Season used', num: true, fmt: n2 },
    { key: 'Hero', label: 'Heroes', num: true, fmt: n0 }, { key: 'Potential hero', label: 'Potential heroes', num: true, fmt: n0 }, { key: 'Slow', label: 'Slow', num: true, fmt: n0 }];
  return (<div>
    <h1>Category</h1>
    <p className="sub">Every category with its sales, gaps and December plan. Click a row in the drill-down to go Category › Style › Colour › Size › SKU. Shares show each row against its parent level.</p>
    <div className="card"><h3>Monthly units by category</h3>
      <div className="tools"><span style={{ color: 'var(--muted)' }}>Showing</span>
        <select multiple size={4} value={pick} onChange={e => setPick([...e.target.selectedOptions].map(o => o.value).slice(0, 5))} style={{ minWidth: 200 }}>{rows.map(r => <option key={r.Category} value={r.Category}>{r.Category}</option>)}</select>
        <span style={{ color: 'var(--muted)' }}>Hold Ctrl to pick up to 5. Default: the 5 biggest.</span><button onClick={() => setPick([])}>Reset</button></div>
      <Plot height={340} data={shown.map((c, i) => ({ type: 'scatter', mode: 'lines+markers', name: c, x: d.months, y: d.monthly[c], line: { color: pal[i % 5], width: 2 }, marker: { size: 6, color: pal[i % 5], line: { color: '#fff', width: 1 } }, hovertemplate: `${c}<br>%{x}: %{y:,.0f}<extra></extra>` }))} layout={{ yaxis: { title: 'units', rangemode: 'tozero' }, xaxis: { tickangle: -45 }, legend: { orientation: 'h', y: -0.3 } }} />
      <div className="note">December season numbers (Dec 2025 ÷ average Aug–Oct 2025) come from one winter and 16 stores. Jackets are far higher in December; thin categories use 1.0.</div></div>
    <h2>All categories</h2><DataTable columns={cols} rows={rows} initialSort={{ key: 'units_3m', dir: 'desc' }} exportName="categories" pageSize={30} />
    <h2>Drill-down: Category › Style › Colour › Size › SKU</h2>
    <DrillDown items={k.v.items} metrics={[{ key: 'u3', label: 'Units Aug–Oct' }, { key: 'u19', label: 'Units, all months' }, { key: 'on_hand', label: 'On shelf (27 Nov)' }, { key: 'transit', label: 'In transit' }, { key: 'wh', label: 'Warehouse available' }]} primary="u3" exportName="network_drilldown" />
  </div>);
}
