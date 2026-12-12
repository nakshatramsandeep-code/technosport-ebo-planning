'use client';
import { useEffect, useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import Kpi from '../../components/Kpi'; import DataTable from '../../components/DataTable'; import ContribTable from '../../components/ContribTable';
import { useData, Loading, toObjects } from '../../lib/data'; import { n0, n1, C } from '../../lib/format';

const Step = ({ n, open = true, onToggle, onClose, children }) => <div className="step"><span className="n">{n}</span><h2 style={{ margin: 0 }}>{children}</h2>
  {onToggle && <button className="mini" onClick={onToggle}>{open ? '▲ Hide' : '▼ Show'}</button>}{onClose && <button className="mini" onClick={onClose}>✕ Close</button>}</div>;
const toObj = t => t.rows.map(r => Object.fromEntries(t.cols.map((c, i) => [c, r[i]])));
const chg = v => v == null ? '' : (v >= 0 ? '+' : '') + n1(v) + '%';
const Chg = ({ v }) => <span className={v == null ? '' : v >= 25 ? 'dir-up' : ''}>{chg(v)}</span>;

function Compare({ names, avg, fc, height, avgName = 'Average a month, last 3 months', fcName = 'ML forecast, Dec 2026' }) {
  return <Plot height={height} layout={{ barmode: 'group', bargap: 0.35, bargroupgap: 0.08, margin: { l: 190, r: 60, t: 8, b: 56 }, xaxis: { rangemode: 'tozero' }, yaxis: { autorange: 'reversed', automargin: true }, legend: { orientation: 'h', y: -0.16 } }}
    data={[{ type: 'bar', orientation: 'h', y: names, x: avg, name: avgName, marker: { color: C.blue }, text: avg.map(v => n0(v)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + avgName + ': %{x:,.0f}<extra></extra>' },
           { type: 'bar', orientation: 'h', y: names, x: fc, name: fcName, marker: { color: C.orange }, text: fc.map(v => n0(v)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + fcName + ': %{x:,.0f}<extra></extra>' }]} />;
}

const pc = v => v == null ? '–' : (100 * v).toFixed(1) + '%';
function Accuracy() {
  const a = useData('accuracy.json'); const [h, setH] = useState('2');
  if (!a.data) return <Loading s={a} />;
  const A = a.data, H = A.headline[h], V = A.variants[h], N = A.network_by_month[h];
  const hc = [{ key: 'method', label: 'Forecast method' }, { key: 'network', label: 'Network error', num: true, render: pc, exportGet: r => r.network }, { key: 'store', label: 'Store error (WAPE)', num: true, render: pc, exportGet: r => r.store },
    { key: 'store hit +-20%', label: 'Stores within ±20%', num: true, render: pc, exportGet: r => r['store hit +-20%'] }, { key: 'store x category', label: 'Store × category error', num: true, render: pc, exportGet: r => r['store x category'] },
    { key: 'item', label: 'SKU error', num: true, render: pc, exportGet: r => r.item }, { key: 'coverage at equal shelf stock', label: 'Sales covered at equal shelf stock', num: true, render: pc, exportGet: r => r['coverage at equal shelf stock'] }];
  const vc = [{ key: 'method', label: 'What we tried' }, { key: 'network', label: 'Network', num: true, render: pc, exportGet: r => r.network }, { key: 'store', label: 'Store', num: true, render: pc, exportGet: r => r.store },
    { key: 'store x category', label: 'Store × category', num: true, render: pc, exportGet: r => r['store x category'] }, { key: 'store x style-colour', label: 'Store × style-colour', num: true, render: pc, exportGet: r => r['store x style-colour'] }, { key: 'item', label: 'SKU', num: true, render: pc, exportGet: r => r.item }];
  const mc = [{ key: 'month', label: 'Month' }, { key: 'actual', label: 'Actually sold', num: true, fmt: n0 }, { key: 'ml', label: 'ML forecast', num: true, fmt: n0 }, { key: 'avg3', label: '3-month average', num: true, fmt: n0 }, { key: 'formula', label: 'Formula', num: true, fmt: n0 }];
  return <details className="how" open><summary>How accurate is this forecast? Tested against what actually sold</summary>
    <div className="section-note" style={{ color: 'var(--text)' }}>
      <p><b>How it is made.</b> One shared XGBoost model learns from 19 months of sales. For each store and SKU it uses only information from before the forecast month: the last 3 months of sales and their trend, how often the SKU sells, store age and size, how many stores sell the SKU, and the SKU's category, size position and colour group. It never sees raw SKU or style codes. The SKU forecasts are then adjusted so they add up to a separate forecast for each store × category (more stable). December is multiplied by a category season number (for example jackets ×2.30) taken from last winter. <b>Units to hold</b> = forecast ÷ 31 × cover days (30, 45 or 90 days by option, from the planning method), for the options the store carries.</p>
      <p><b>The test.</b> For Aug, Sep and Oct 2026 the model was trained only on months before the forecast and asked to forecast the month, then compared with the units that really sold. Choose how far ahead:
        <select value={h} onChange={e => setH(e.target.value)} style={{ marginLeft: 6 }}><option value="2">2 months ahead (the December forecast is made this way)</option><option value="1">1 month ahead</option></select></p>
      <DataTable columns={hc} rows={H} pageSize={10} exportName={`forecast_accuracy_h${h}`} />
      <p>Error = total difference as a share of actual units (lower is better); the average of the three months. "Formula" is the earlier method (3-month rate × last year's seasonal ratio, at category level).</p>
      <h3>Total units: forecast vs actual, by month ({h} month{h === '1' ? '' : 's'} ahead)</h3>
      <DataTable columns={mc} rows={N} pageSize={5} exportName={`forecast_vs_actual_h${h}`} />
      <h3>Can the SKU-level error be cut?</h3>
      <p>We tried extra features (size curve of the style-colour in the store), tuned model settings, top-down adjustment at two levels, a blend with the 3-month average and a store bias correction. Averages of the three months:</p>
      <DataTable columns={vc} rows={V.rows} pageSize={10} exportName={`forecast_variants_h${h}`} />
      <p><b>Honest limit.</b> Single SKUs sell 0 to a few units a month, so a lot of SKU error is unavoidable. Even a forecast that knew every SKU's true average would still be off by about <b>{pc(V.noise_floor_item)}</b> of units, simply from chance. The model gets {pc(V.rows.find(r => r.method.includes('final'))?.item)} at SKU level and much lower error where units add up: {pc(V.rows.find(r => r.method.includes('final'))?.['store x category'])} by store × category and {pc(V.rows.find(r => r.method.includes('final'))?.store)} by store. Rely on store and category numbers; use SKU rows to split stock, not to promise sales. The winter uplift cannot be tested (there is no earlier winter in the data), and stores in their first month are the least reliable.</p></div></details>;
}

function StoreAccuracy({ acc }) {
  if (!acc || acc.length === 0) return <div className="note">This store was not open early enough to be tested.</div>;
  const rows = acc.map(r => { const e = x => (x == null || !r.actual) ? null : 100 * (x - r.actual) / r.actual; return { ...r, e2: e(r.ml2), e1: e(r.ml1), ea: e(r.avg3) }; });
  const ec = v => v == null ? '' : (v >= 0 ? '+' : '') + n1(v) + '%';
  const cols = [{ key: 'month', label: 'Month' }, { key: 'actual', label: 'Actually sold', num: true, fmt: n0 }, { key: 'ml2', label: 'ML forecast, 2 months before', num: true, fmt: n0 }, { key: 'e2', label: 'Error', num: true, render: ec, exportGet: r => r.e2 },
    { key: 'ml1', label: 'ML forecast, 1 month before', num: true, fmt: n0 }, { key: 'e1', label: 'Error', num: true, render: ec, exportGet: r => r.e1 }, { key: 'avg3', label: '3-month average (2 months before)', num: true, fmt: n0 }, { key: 'ea', label: 'Error', num: true, render: ec, exportGet: r => r.ea }];
  return <DataTable columns={cols} rows={rows} pageSize={5} exportName="store_forecast_vs_actual" />;
}

function StoreForecast({ id }) {
  const s = useData(`forecast/${id}.json`);
  const [cat, setCat] = useState(null); const [hide, setHide] = useState({}); const tog = k => setHide(h => ({ ...h, [k]: !h[k] }));
  useEffect(() => { setCat(null); }, [id]);
  const d = s.data;
  const cats = useMemo(() => d ? d.categories : [], [d]);
  const skuAll = useMemo(() => d ? toObj(d.skus).map(r => ({ ...r, category: cats[r.cat].category })) : [], [d, cats]);
  if (!d) return <Loading s={s} />;
  const S = d.summary;
  const skuRows = cat == null ? [] : cat === 'all' ? skuAll : skuAll.filter(r => cats[r.cat].category === cat);
  const omitted = cat == null ? 0 : cat === 'all' ? Object.values(d.omitted).reduce((a, v) => a + (v || 0), 0) : (d.omitted[cat] || 0);
  const pick = r => { setCat(r.category); setHide(h => ({ ...h, 2: false })); };
  const catCols = [{ key: 'category', label: 'Category' }, { key: 'last_month', label: 'Sold last month (Oct)', num: true, fmt: n0 }, { key: 'avg3', label: 'Average a month, last 3 months', num: true, fmt: n0 },
    { key: 'forecast', label: 'ML forecast, Dec 2026', num: true, fmt: n0 }, { key: 'chg', label: 'Change', num: true, render: v => <Chg v={v} />, exportGet: r => r.chg }, { key: 'hold', label: 'Units to hold', num: true, fmt: n0 }, { key: 'add', label: 'Units to add', num: true, fmt: n0 }];
  const catRows = cats.map(c => ({ ...c, chg: c.avg3 > 0 ? 100 * (c.forecast / c.avg3 - 1) : null }));
  const skuCols = [{ key: 'sku', label: 'SKU' }, { key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, ...(cat === 'all' ? [{ key: 'category', label: 'Category' }] : []),
    { key: 'last_month', label: 'Sold last month', num: true, fmt: v => n0(v) }, { key: 'avg3', label: 'Average a month, last 3 months', num: true, fmt: v => n1(v) }, { key: 'forecast', label: 'ML forecast, Dec 2026', num: true, fmt: v => n1(v) },
    { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 }, { key: 'hold', label: 'Units to hold', num: true, fmt: n0 }, { key: 'add', label: 'Units to add', num: true, fmt: n0 },
    { key: 'new', label: 'New to store', render: v => v ? 'Yes' : '', exportGet: r => r.new ? 'Yes' : '' }];
  return (<div>
    <div className="grid g4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(190px,1fr))' }}>
      <Kpi label="Forecast, next month" value={n0(S.forecast)} note={`about ${n0(S.per_day)} units a day for 31 days`} />
      <Kpi label="Average a month, last 3 months" value={n0(S.avg3)} note={`forecast is ${chg(S.change)} on this; last month (Oct) ${n0(S.last_month)}`} />
      <Kpi label="Units to hold" value={n0(S.hold)} note={`about ${n0(S.cover_days)} days of expected sales`} />
      <Kpi label="Units to add" value={n0(S.add)} note="to hold − on shelf − in transit, SKU by SKU" />
    </div>
    <p className="big" style={{ marginTop: 14 }}><b>{S.store}</b> is forecast by the ML model to sell about <b>{n0(S.forecast)} units in December 2026</b> ({chg(S.change)} on its average of {n0(S.avg3)} a month over Aug–Oct{S.new_share > 0 && <>; {n0(S.new_share)}% of it is on items this store has not sold before</>}). To be ready it should hold <b>{n0(S.hold)} units</b> across {n0(S.options)} options and add <b>{n0(S.add)}</b> to what is on the shelf and in transit.</p>
    {S.months_observed < 6 && <div className="note">This store has only {S.months_observed} month(s) of sales history, so its forecast is indicative. In the back-test the forecast for stores in their first month was off by about 58% on average, against about 12% for established stores.</div>}
    {S.stock_unconfirmed && <div className="note">The stock-to-store match for this store is unconfirmed, so "units to add" may be off.</div>}

    <Step n={1} open={!hide[1]} onToggle={() => tog(1)}>Forecast by category</Step>
    {!hide[1] && <>
      <p className="section-note">Blue is the average a month over the last 3 months; orange is the ML forecast for December 2026. <b>Click a category</b> to see its SKUs.</p>
      <Compare names={catRows.map(c => c.category)} avg={catRows.map(c => c.avg3)} fc={catRows.map(c => c.forecast)} height={Math.max(240, catRows.length * 54 + 70)} />
      <ContribTable columns={catCols} rows={catRows} rowKey="category" selected={cat} onSelect={pick} defaultSort={{ key: 'forecast', dir: 'desc' }} exportName={`${S.store}_forecast_by_category`.replace(/\W+/g, '_')} maxHeight={380}
        totals={{ category: 'Total', last_month: S.last_month, avg3: S.avg3, forecast: S.forecast, chg: null, hold: S.hold, add: S.add }} />
      <div className="chips"><span className={'chip' + (cat === 'all' ? ' on' : '')} onClick={() => { setCat('all'); setHide(h => ({ ...h, 2: false })); }}>Show every SKU of this store</span></div>
    </>}

    {cat != null && <>
      <Step n={2} open={!hide[2]} onToggle={() => tog(2)} onClose={() => setCat(null)}>SKU forecast: {cat === 'all' ? 'all categories' : cat}</Step>
      {!hide[2] && <>
        <p className="section-note">Each row is one SKU (style + colour + size). The ML model forecasts every SKU directly (and the SKUs add up to the store and category forecast), so read single SKUs as a guide to where stock should go, not as a promise. <b>Units to hold</b> follows the planning method for the options this store carries.
          {omitted > 0 && <> SKUs forecast below half a unit are not listed one by one; together they are about <b>{n0(omitted)}</b> units.</>} <b>Units to add</b> is shown only for SKUs in the stock plan.</p>
        <DataTable columns={skuCols} rows={skuRows} pageSize={25} initialSort={{ key: 'forecast', dir: 'desc' }} exportName={`${S.store}_${cat === 'all' ? 'all' : cat}_sku_forecast`.replace(/\W+/g, '_')} searchKeys={['sku', 'style', 'colour', 'size', 'category']} />
      </>}
    </>}
    <Step n="✓" open={!hide[3]} onToggle={() => tog(3)}>How accurate was it for this store? (forecast vs what actually sold)</Step>
    {!hide[3] && <StoreAccuracy acc={d.accuracy} />}
  </div>);
}

export default function Forecast() {
  const ix = useData('forecast_index.json'); const [id, setId] = useState(''); const [hideTop, setHideTop] = useState(false);
  useEffect(() => { const q = new URLSearchParams(window.location.search).get('store'); if (q != null) setId(q); }, []);
  const rows = useMemo(() => ix.data ? toObj(ix.data) : [], [ix.data]);
  if (!ix.data) return <Loading s={ix} />;
  const days = ix.data.days; const top = [...rows].sort((a, b) => b.forecast - a.forecast).slice(0, 10);
  const net = rows.reduce((a, r) => ({ f: a.f + r.forecast, a3: a.a3 + r.avg3, h: a.h + r.hold, ad: a.ad + (r.add || 0), l: a.l + r.last_month }), { f: 0, a3: 0, h: 0, ad: 0, l: 0 });
  const byName = [...rows].sort((a, b) => a.store.localeCompare(b.store)); const store = rows.find(r => String(r.id) === String(id));
  const choose = v => { setId(String(v)); history.replaceState(null, '', v !== '' ? `?store=${v}` : location.pathname); };
  const topCols = [{ key: 'rank', label: '#', num: true }, { key: 'store', label: 'Store' }, { key: 'forecast', label: 'ML forecast, Dec 2026', num: true, fmt: n0 }, { key: 'avg3', label: 'Average a month, last 3 months', num: true, fmt: n0 },
    { key: 'change', label: 'Change', num: true, render: v => <Chg v={v} />, exportGet: r => r.change }, { key: 'hold', label: 'Units to hold', num: true, fmt: n0 }, { key: 'add', label: 'Units to add', num: true, fmt: n0 }];
  return (<div>
    <h1>Demand forecast</h1>
    <p className="sub">Machine-learning forecast of sales in <b>{ix.data.month || 'the next month'}</b> ({days} days) by store, category and SKU, and how many units each store should hold. Pick a store, or start from the top 10. Units only; an estimate (see "How accurate is this forecast" at the bottom, tested against what actually sold in Aug, Sep and Oct).</p>
    <div className="grid g4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(190px,1fr))' }}>
      <Kpi label="Network forecast, next month" value={n0(net.f)} note={`${rows.length} stores`} />
      <Kpi label="Average a month, last 3 months" value={n0(net.a3)} note={`forecast is ${chg(100 * (net.f / net.a3 - 1))} on this`} />
      <Kpi label="Units to hold" value={n0(net.h)} note="across all stores" />
      <Kpi label="Units to add" value={n0(net.ad)} note="to hold − shelf − transit" />
    </div>
    <div className="tools" style={{ marginTop: 14 }}><select value={id} onChange={e => choose(e.target.value)} style={{ minWidth: 320, fontSize: 15, padding: '8px 10px' }}>
      <option value="">Select a store ({rows.length})…</option>{byName.map(r => <option key={r.id} value={r.id}>{r.store}</option>)}</select></div>

    <Step n="★" open={!hideTop} onToggle={() => setHideTop(v => !v)}>Top 10 stores by forecast demand</Step>
    {!hideTop && <>
      <p className="section-note">The ten stores expected to sell the most in December. <b>Click a store</b> to open its categories and SKUs below.</p>
      <Compare names={top.map(r => r.store)} avg={top.map(r => r.avg3)} fc={top.map(r => r.forecast)} height={top.length * 54 + 70} />
      <ContribTable columns={topCols} rows={top.map((r, i) => ({ ...r, rank: i + 1 }))} rowKey="id" selected={store ? store.id : null} onSelect={r => choose(r.id)} defaultSort={{ key: 'forecast', dir: 'desc' }} exportName="top10_stores_forecast" maxHeight={420} />
      <details className="how"><summary>All {rows.length} stores</summary>
        <DataTable columns={topCols.filter(c => c.key !== 'rank')} rows={rows} pageSize={25} initialSort={{ key: 'forecast', dir: 'desc' }} exportName="all_stores_forecast" searchKeys={['store']} onRowClick={r => choose(r.id)} /></details>
    </>}

    {store ? <><h2 style={{ marginTop: 28 }}>{store.store}</h2><StoreForecast key={store.id} id={store.id} /></> : <div className="note" style={{ marginTop: 18 }}>Select a store above, or click one in the top 10, to see its categories, SKUs and units to hold.</div>}
    <Accuracy />
  </div>);
}
