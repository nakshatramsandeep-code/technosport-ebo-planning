'use client';
import { useEffect, useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import Kpi from '../../components/Kpi'; import DataTable from '../../components/DataTable'; import ContribTable from '../../components/ContribTable';
import { useData, Loading, toObjects } from '../../lib/data'; import { n0, n1, C } from '../../lib/format';

const Step = ({ n, open = true, onToggle, onClose, children }) => <div className="step"><span className="n">{n}</span><h2 style={{ margin: 0 }}>{children}</h2>
  {onToggle && <button className="mini" onClick={onToggle}>{open ? '▲ Hide' : '▼ Show'}</button>}{onClose && <button className="mini" onClick={onClose}>✕ Close</button>}</div>;
const toObj = t => t.rows.map(r => Object.fromEntries(t.cols.map((c, i) => [c, r[i]])));
const chg = v => v == null ? '' : (v >= 0 ? '+' : '') + n1(v) + '%';
const Chg = ({ v }) => <span className={v == null ? '' : v >= 25 ? 'dir-up' : ''}>{chg(v)}</span>;

function Compare({ names, avg, fc, height, avgName = 'Average a month, last 3 months', fcName = 'Forecast, next month' }) {
  return <Plot height={height} layout={{ barmode: 'group', bargap: 0.35, bargroupgap: 0.08, margin: { l: 190, r: 60, t: 8, b: 56 }, xaxis: { rangemode: 'tozero' }, yaxis: { autorange: 'reversed', automargin: true }, legend: { orientation: 'h', y: -0.16 } }}
    data={[{ type: 'bar', orientation: 'h', y: names, x: avg, name: avgName, marker: { color: C.blue }, text: avg.map(v => n0(v)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + avgName + ': %{x:,.0f}<extra></extra>' },
           { type: 'bar', orientation: 'h', y: names, x: fc, name: fcName, marker: { color: C.orange }, text: fc.map(v => n0(v)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + fcName + ': %{x:,.0f}<extra></extra>' }]} />;
}

function Festivals() {
  const f = useData('festival.json'); if (!f.data) return null; const d = f.data; const wk = d.phasing;
  const cols = [{ key: 'festival', label: 'Festival' }, { key: 'falls_on', label: 'Date in the forecast year' }, { key: 'seen_on', label: 'Measured on' }, { key: 'sits_in', label: 'Sits in' },
    { key: 'day_of_index', label: 'Sales on the day vs a normal day', num: true, fmt: v => v.toFixed(2) + '×' }, { key: 'window_index', label: 'Average over 5 days before to 1 day after', num: true, fmt: v => v.toFixed(2) + '×' }];
  return <details className="how" open><summary>Festival effect in this forecast</summary>
    <div className="section-note" style={{ color: 'var(--text)' }}>
      <p><b>What is added:</b> the forecast is raised by <b>{d.adj_pct > 0 ? '+' : ''}{d.adj_pct}%</b> in every store. Why only that much: the forecast already uses last year's Nov–Jan ÷ Aug–Oct ratio, and that ratio already contains last year's Christmas, New Year and Pongal. Adding them again would count them twice. What the ratio gets wrong is the calendar: Diwali was on 20 Oct 2025, inside last year's Aug–Oct base period, so last year's ratio was held down. In 2026 Diwali is on 8 Nov, outside the Aug–Oct base, so the ratio is lifted by this amount.</p>
      <p><b>December:</b> Christmas and New Year add about <b>{d.dec_festival_share_pct}%</b> to December's units. That is already inside the forecast, through last year's ratio. The extra sales come late in the month (see the weekly pattern below), after the 1–21 Dec restock window, so stock for them has to be in the stores by about 22 Dec.</p>
      <p><b>How it was measured:</b> dated bills of the {d.stores_used} stores that were open from Jun 2025, with the weekday pattern removed (Sunday is about 1.6× and Monday about 0.75× a normal day), compared with each day's surrounding 29-day median. Window used: {d.window}. Other window choices move the correction between +0.8% and +1.6%. It is one year and {d.stores_used} stores. 2026 dates are from the public calendar; please confirm them.</p></div>
    <DataTable columns={cols} rows={d.calendar} pageSize={12} exportName="festival_calendar" searchKeys={['festival']} />
    <p className="section-note" style={{ marginTop: 10 }}>Sales index by week of December 2025 (1.00 = a normal day), same stores:</p>
    <Plot height={230} layout={{ margin: { l: 60, r: 30, t: 8, b: 50 }, yaxis: { range: [0.8, 1.35], title: 'index' }, xaxis: { type: 'category' } }}
      data={[{ type: 'bar', x: wk.map(w => w.week), y: wk.map(w => w.index), marker: { color: wk.map(w => w.index >= 1.05 ? C.orange : C.blue) }, text: wk.map(w => w.index.toFixed(2)), textposition: 'outside', cliponaxis: false, hovertemplate: '%{x}: %{y:.2f}×<extra></extra>' }]} />
  </details>;
}

function Trust() {
  return <details className="how"><summary>How far to trust this forecast</summary>
    <div className="section-note" style={{ color: 'var(--text)' }}>
      <p><b>How it is made.</b> For each style + colour in a store: units sold in the last 3 months ÷ 92 days = a daily rate, multiplied by last year's ratio of Nov–Jan sales to Aug–Oct sales for that style type (kept between 0.5 and 2.0), and raised to the earlier 6-month rate when L or XL went missing but the option still sells. It is then adjusted by the small festival calendar correction described in the festival panel. "Next month" is that daily rate × 31 days. The option's units are then split across sizes using the store's own size mix.</p>
      <p><b>What was tested.</b> The same idea (last 3 months × last year's seasonal ratio) was tried on past months. Forecast made at the end of Jul 2026 for Aug–Oct 2026, store level: off by 13.8% on average, bias +3.2% (just repeating the last 3 months: 14.5%). Forecast made at the end of Jun 2026 for Jul–Sep 2026: 16.0% (repeating the last 3 months: 13.0%). Per store and style type the seasonal version was slightly worse than repeating the last 3 months in both tests (28.1% vs 25.9%, 30.6% vs 26.2%). Only 31 to 33 stores had enough history.</p>
      <p><b>Festivals.</b> See "Festival effect in this forecast": the correction added is small because last year's ratio already contains Christmas, New Year and Pongal. Promotions, weddings and local events are not in the data. <b>What could not be tested.</b> The Dec–Jan winter uplift. With 19 months of data there is no earlier winter to forecast against, so the uplift over the "average a month, last 3 months" column is unproven. Read that column as the safe floor and the forecast as the winter-adjusted estimate.</p>
      <p><b>SKU level.</b> Single SKUs sell 0 to a few units, so SKU forecasts are high-error. Rely on category and store totals; use SKU rows to split stock, not to promise sales. Units only: no price, promotions or festival dates.</p></div></details>;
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
    { key: 'forecast', label: 'Forecast, next month', num: true, fmt: n0 }, { key: 'chg', label: 'Change', num: true, render: v => <Chg v={v} />, exportGet: r => r.chg }, { key: 'hold', label: 'Units to hold', num: true, fmt: n0 }, { key: 'add', label: 'Units to add', num: true, fmt: n0 }];
  const catRows = cats.map(c => ({ ...c, chg: c.avg3 > 0 ? 100 * (c.forecast / c.avg3 - 1) : null }));
  const skuCols = [{ key: 'sku', label: 'SKU' }, { key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, ...(cat === 'all' ? [{ key: 'category', label: 'Category' }] : []),
    { key: 'last_month', label: 'Sold last month', num: true, fmt: v => n0(v) }, { key: 'avg3', label: 'Average a month, last 3 months', num: true, fmt: v => n1(v) }, { key: 'forecast', label: 'Forecast, next month', num: true, fmt: v => n1(v) },
    { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 }, { key: 'hold', label: 'Units to hold', num: true, fmt: n0 }, { key: 'add', label: 'Units to add', num: true, fmt: n0 }];
  return (<div>
    <div className="grid g4" style={{ gridTemplateColumns: 'repeat(auto-fit,minmax(190px,1fr))' }}>
      <Kpi label="Forecast, next month" value={n0(S.forecast)} note={`about ${n0(S.per_day)} units a day for 31 days`} />
      <Kpi label="Average a month, last 3 months" value={n0(S.avg3)} note={`forecast is ${chg(S.change)} on this; last month (Oct) ${n0(S.last_month)}`} />
      <Kpi label="Units to hold" value={n0(S.hold)} note={`about ${n0(S.cover_days)} days of expected sales`} />
      <Kpi label="Units to add" value={n0(S.add)} note="to hold − on shelf − in transit, SKU by SKU" />
    </div>
    <p className="big" style={{ marginTop: 14 }}><b>{S.store}</b> is expected to sell about <b>{n0(S.forecast)} units next month</b> ({chg(S.change)} on its average of {n0(S.avg3)} a month over Aug–Oct). To be ready it should hold <b>{n0(S.hold)} units</b> across {n0(S.options)} options and add <b>{n0(S.add)}</b> to what is on the shelf and in transit.</p>
    {S.months_observed < 6 && <div className="note">This store has only {S.months_observed} month(s) of sales history, so its forecast is indicative.</div>}
    {S.stock_unconfirmed && <div className="note">The stock-to-store match for this store is unconfirmed, so "units to add" may be off.</div>}

    <Step n={1} open={!hide[1]} onToggle={() => tog(1)}>Forecast by category</Step>
    {!hide[1] && <>
      <p className="section-note">Blue is the average a month over the last 3 months; orange is the forecast for next month. <b>Click a category</b> to see its SKUs.</p>
      <Compare names={catRows.map(c => c.category)} avg={catRows.map(c => c.avg3)} fc={catRows.map(c => c.forecast)} height={Math.max(240, catRows.length * 54 + 70)} />
      <ContribTable columns={catCols} rows={catRows} rowKey="category" selected={cat} onSelect={pick} defaultSort={{ key: 'forecast', dir: 'desc' }} exportName={`${S.store}_forecast_by_category`.replace(/\W+/g, '_')} maxHeight={380}
        totals={{ category: 'Total', last_month: S.last_month, avg3: S.avg3, forecast: S.forecast, chg: null, hold: S.hold, add: S.add }} />
      <div className="chips"><span className={'chip' + (cat === 'all' ? ' on' : '')} onClick={() => { setCat('all'); setHide(h => ({ ...h, 2: false })); }}>Show every SKU of this store</span></div>
    </>}

    {cat != null && <>
      <Step n={2} open={!hide[2]} onToggle={() => tog(2)} onClose={() => setCat(null)}>SKU forecast: {cat === 'all' ? 'all categories' : cat}</Step>
      {!hide[2] && <>
        <p className="section-note">Each row is one SKU (style + colour + size). The forecast splits the style + colour forecast by this store's own size mix, so read single SKUs as a guide to where stock should go, not as a promise.
          {omitted > 0 && <> SKUs forecast below half a unit are not listed one by one; together they are about <b>{n0(omitted)}</b> units.</>} <b>Units to add</b> is shown only for SKUs in the stock plan.</p>
        <DataTable columns={skuCols} rows={skuRows} pageSize={25} initialSort={{ key: 'forecast', dir: 'desc' }} exportName={`${S.store}_${cat === 'all' ? 'all' : cat}_sku_forecast`.replace(/\W+/g, '_')} searchKeys={['sku', 'style', 'colour', 'size', 'category']} />
      </>}
    </>}
    <Trust />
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
  const topCols = [{ key: 'rank', label: '#', num: true }, { key: 'store', label: 'Store' }, { key: 'forecast', label: 'Forecast, next month', num: true, fmt: n0 }, { key: 'avg3', label: 'Average a month, last 3 months', num: true, fmt: n0 },
    { key: 'change', label: 'Change', num: true, render: v => <Chg v={v} />, exportGet: r => r.change }, { key: 'hold', label: 'Units to hold', num: true, fmt: n0 }, { key: 'add', label: 'Units to add', num: true, fmt: n0 }];
  return (<div>
    <h1>Demand forecast</h1>
    <p className="sub">Expected sales for the next month ({days} days) by store, category and SKU, and how many units each store should hold. Pick a store, or start from the top 10. Units only; the forecast is an estimate (see "How far to trust this forecast" below).</p>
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
      <p className="section-note">The ten stores expected to sell the most next month. <b>Click a store</b> to open its categories and SKUs below.</p>
      <Compare names={top.map(r => r.store)} avg={top.map(r => r.avg3)} fc={top.map(r => r.forecast)} height={top.length * 54 + 70} />
      <ContribTable columns={topCols} rows={top.map((r, i) => ({ ...r, rank: i + 1 }))} rowKey="id" selected={store ? store.id : null} onSelect={r => choose(r.id)} defaultSort={{ key: 'forecast', dir: 'desc' }} exportName="top10_stores_forecast" maxHeight={420} />
      <details className="how"><summary>All {rows.length} stores</summary>
        <DataTable columns={topCols.filter(c => c.key !== 'rank')} rows={rows} pageSize={25} initialSort={{ key: 'forecast', dir: 'desc' }} exportName="all_stores_forecast" searchKeys={['store']} onRowClick={r => choose(r.id)} /></details>
    </>}

    <Festivals />

    {store ? <><h2 style={{ marginTop: 28 }}>{store.store}</h2><StoreForecast key={store.id} id={store.id} /></> : <div className="note" style={{ marginTop: 18 }}>Select a store above, or click one in the top 10, to see its categories, SKUs and units to hold.</div>}
  </div>);
}
