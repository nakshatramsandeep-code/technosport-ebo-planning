'use client';
import Plot from '../components/Plot'; import Kpi from '../components/Kpi'; import DataTable from '../components/DataTable';
import { useData, Loading, toObjects, autoCols } from '../lib/data'; import { n0, n1, pct, C, STATUS_COLOR } from '../lib/format';
export default function Overview() {
  const s = useData('overview.json'); if (!s.data) return <Loading s={s} />;
  const o = s.data, k = o.kpis;
  const st = ['Empty', 'Low', 'OK', 'Extra'];
  return (<div>
    <h1>Overview</h1>
    <p className="sub">Where stores are empty, short of sizes or overstocked, and what the restock plan does about it. All figures are in <b>units</b> (no price data). Network = {k.active_stores} active EBO stores.</p>
    <div className="grid g4">
      <Kpi label="Units sold, Apr 2025 – Oct 2026" value={n0(k.units_total)} note={`Oct 2026: ${n0(k.units_oct)} units`} />
      <Kpi label="Empty share (Aug–Oct sellers)" value={pct(k.empty_pct)} note={`of ${n0(k.selling_pairs)} store-items that sold`} />
      <Kpi label="Style-colours missing a main size" value={pct(k.broken_pct)} note="in a store where it sold 3+ units" />
      <Kpi label="Shelf stock with no sale in 3 months" value={n0(k.dead_stock)} note={`of ${n0(k.on_hand)} on shelf (27 Nov)`} />
      <Kpi label="Selling rate sitting on empty items" value={n0(k.risk_units_week) + ' /wk'} note="units per week at risk (earlier rate, not measured lost sales)" />
      <Kpi label="Heroes / potential heroes" value={`${k.heroes} / ${k.potential_heroes}`} note="style-colours, by units and sell-through" />
      <Kpi label="Restock need (1–21 Dec)" value={n0(k.need)} note={`${n0(k.send)} can be sent now`} />
      <Kpi label="Need the warehouses cannot cover" value={n0(k.unmet)} note="a maximum: Bagalur list is cut at 10,000 rows" />
    </div>
    <div className="grid g2" style={{ marginTop: 14 }}>
      <div className="card"><h3>Units sold per month (network)</h3>
        <Plot height={300} data={[{ type: 'scatter', mode: 'lines+markers', x: o.months, y: o.units, line: { color: C.blue, width: 2 }, marker: { size: 7, color: C.blue, line: { color: '#fff', width: 1.5 } }, hovertemplate: '%{x}<br>%{y:,.0f} units<extra></extra>' }]} layout={{ yaxis: { title: 'units', rangemode: 'tozero' }, xaxis: { tickangle: -45 } }} />
        <div className="note">Growth is mostly new stores opening, not the same stores selling more. See the stores-selling chart.</div></div>
      <div className="card"><h3>Stores with at least one sale in the month</h3>
        <Plot height={300} data={[{ type: 'bar', x: o.months, y: o.stores_selling, marker: { color: C.blue }, hovertemplate: '%{x}<br>%{y} stores<extra></extra>' }]} layout={{ yaxis: { title: 'stores', rangemode: 'tozero' }, xaxis: { tickangle: -45 } }} />
        <div className="note warn">First sale is only a proxy for store opening. There are no opening dates in the data.</div></div>
    </div>
    <div className="card" style={{ marginTop: 14 }}><h3>Status of every store-item that sold in Aug–Oct (27 Nov stock)</h3>
      <Plot height={190} data={st.map(x => ({ type: 'bar', orientation: 'h', name: x, y: ['Store-items'], x: [o.status_counts[x]], marker: { color: STATUS_COLOR[x], line: { color: '#fff', width: 2 } }, text: [`${x} ${n1(o.status_counts[x] / k.selling_pairs * 100)}%`], textposition: 'inside', insidetextanchor: 'middle', textfont: { color: '#fff', size: 12 }, hovertemplate: `${x}: %{x:,.0f} store-items<extra></extra>` }))}
        layout={{ barmode: 'stack', showlegend: true, legend: { orientation: 'h', y: -0.35 }, margin: { l: 90, r: 16, t: 8, b: 56 }, yaxis: { showgrid: false }, xaxis: { title: 'store-items' } }} />
      <div className="note"><b>Empty</b> = sold in Aug–Oct and 0 on the shelf. <b>Low</b> = on the shelf but below Keep (weekly rate × 3 weeks, rounded up). <b>OK</b> = from Keep up to 3 × Keep. <b>Extra</b> = more than 3 × Keep. A fifth state, "No sale" (stock but no sale in 3 months), is counted in the dead-stock tile above. See the Glossary for every term.</div></div>
    <h2>How stable are these numbers? (stress tests)</h2>
    <p className="sub">The same diagnosis with stricter rules. The empty share barely moves. The broken-size share moves a lot, so read it as "very high", not as an exact figure.</p>
    <DataTable columns={autoCols(o.stress, { test: 'Test' })} rows={toObjects(o.stress)} pageSize={10} exportName="stress_tests" />
  </div>);
}
