'use client';
import { useMemo } from 'react';
import Plot from '../../components/Plot'; import DataTable from '../../components/DataTable';
import { useData, Loading, toObjects, autoCols } from '../../lib/data'; import { n0, n1, C } from '../../lib/format';
const H = { 1: 'Next month (h=1)', 2: 'Two months ahead (h=2, used for December)' };
export default function Model() {
  const s = useData('model.json'); if (!s.data) return <Loading s={s} />;
  const d = s.data; const alloc = toObjects(d.alloc), keep = toObjects(d.keep_curve), imp = toObjects(d.importance), seas = toObjects(d.season).filter(r => r.season_Dec != null);
  const L = (t, extra = {}) => autoCols(t, extra);
  return (<div>
    <h1>Model results</h1>
    <p className="sub">One shared XGBoost (Tweedie) model forecasts units in the first 3 weeks of a month for each store × SKU, including SKUs new to a store. Everything below is tested on <b>past months only</b> (rolling backtest: Aug, Sep, Oct 2026). Item-level error is high; rely on the level where it is stable.</p>
    <div className="note warn"><b>Honest limits.</b> Item-level WAPE is about 110–120% because most store-items sell 0–2 pieces. Error falls to about 21% at store × category, 12% at store and 7% at network (top-down). Two-months-ahead raw forecasts were unstable (+59%, +32%, −5% bias); the reconciled version is used for December.</div>
    <h2>Does the model beat the simple rules? Share of real sales covered by the shelf (same total pieces per store)</h2>
    <div className="card"><Plot height={330} data={[1, 2].map(h => { const g = alloc.filter(r => r.h === h); return { type: 'bar', orientation: 'h', name: H[h], y: g.map(r => r.method), x: g.map(r => r.coverage * 100), marker: { color: h === 1 ? C.blue : C.orange }, text: g.map(r => n1(r.coverage * 100) + '%'), textposition: 'outside', hovertemplate: '%{y}<br>%{x:.1f}% of sales covered<extra>' + H[h] + '</extra>' }; })}
      layout={{ barmode: 'group', xaxis: { title: '% of actual sales covered', range: [0, 80] }, yaxis: { autorange: 'reversed', tickfont: { size: 11 } }, margin: { l: 290, r: 50, t: 10, b: 60 }, legend: { orientation: 'h', y: -0.28 } }} /></div>
    <div className="note">Allocation methods tested on held-out Aug, Sep, Oct. Proportional and probability-based fill are tied. Your weight mix (35/20/15/15/10/5, with my rough proxies) is 3–4 points worse and starves new-to-store items. The current rule covers the least.</div>
    <h2>Forecast accuracy by method (item level, extended set)</h2>
    <DataTable columns={L(d.summary_ext)} rows={toObjects(d.summary_ext)} pageSize={20} exportName="model_summary_extended" />
    <h2>Accuracy by level (does it get better higher up?)</h2>
    <DataTable columns={L(d.levels_ext)} rows={toObjects(d.levels_ext)} pageSize={20} exportName="model_levels" />
    <h2>By segment (new vs established stores, volume, new-to-store items…)</h2>
    <DataTable columns={L(d.segments_ext)} rows={toObjects(d.segments_ext)} pageSize={25} exportName="model_segments" />
    <h2>Month by month (item level)</h2>
    <DataTable columns={L(d.monthly_ext)} rows={toObjects(d.monthly_ext)} pageSize={25} exportName="model_monthly" />
    <h2>How much stock to keep: coverage vs pieces</h2>
    <p className="sub">Lower threshold = more pieces. "tau" is the minimum chance that a piece sells; −1 is the current rule. Same piece count as the rule at ~20%, same coverage with about 28–30% fewer pieces at 25–30%.</p>
    <div className="card"><Plot height={320} data={[1, 2].map(h => { const g = keep.filter(r => r.h === h && r.tau >= 0).sort((a, b) => a.pieces_vs_rule - b.pieces_vs_rule); return { type: 'scatter', mode: 'lines+markers+text', name: H[h], x: g.map(r => r.pieces_vs_rule), y: g.map(r => r.coverage * 100), text: g.map(r => r.tau), textposition: 'top center', line: { color: h === 1 ? C.blue : C.orange, width: 2 }, marker: { size: 8 }, hovertemplate: 'min. chance %{text}<br>%{x:.2f}× the rule\'s pieces, %{y:.1f}% covered<extra>' + H[h] + '</extra>' }; })}
      layout={{ xaxis: { title: 'pieces held, as a multiple of the current rule' }, yaxis: { title: '% of sales covered' }, legend: { orientation: 'h', y: -0.3 } }} /></div>
    <DataTable columns={L(d.keep_curve)} rows={keep} pageSize={20} exportName="keep_threshold_curve" />
    <h2>Season numbers (December and January vs average Aug–Oct 2025)</h2>
    <p className="sub">Measured on stores open the whole period (about 16). One winter only. Categories with a thin base use 1.0 in the plan.</p>
    <DataTable columns={L(d.season)} rows={toObjects(d.season)} pageSize={35} exportName="season_numbers" />
    <h2>What the model uses (feature importance, top 20)</h2>
    <div className="card"><Plot height={460} data={[{ type: 'bar', orientation: 'h', y: imp.map(r => r.feature), x: imp.map(r => r.gain), marker: { color: C.blue }, hovertemplate: '%{y}: %{x:,.0f}<extra></extra>' }]} layout={{ yaxis: { autorange: 'reversed', tickfont: { size: 11 } }, xaxis: { title: 'gain' }, margin: { l: 190, r: 20, t: 10, b: 50 } }} /></div>
    <h2>Was the season number worth adding as a feature?</h2>
    <DataTable columns={L(d.ablation)} rows={toObjects(d.ablation)} pageSize={10} exportName="season_ablation" />
    <h2>First model (history items only, before the extension)</h2>
    <DataTable columns={L(d.summary_base)} rows={toObjects(d.summary_base)} pageSize={20} exportName="model_summary_base" />
    <DataTable columns={L(d.levels_base)} rows={toObjects(d.levels_base)} pageSize={20} exportName="model_levels_base" />
  </div>);
}
