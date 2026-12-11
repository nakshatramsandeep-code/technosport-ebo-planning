'use client';
import { useEffect, useMemo, useState } from 'react';
import Plot from '../../components/Plot'; import Kpi from '../../components/Kpi'; import ContribTable from '../../components/ContribTable';
import { useData, Loading, toObjects } from '../../lib/data'; import { n0, n1, C } from '../../lib/format';

const SIZE_ORDER = ['S', 'M', 'L', 'XL', '2XL', '3XL', '4XL', '5XL', '06Y', '08Y', '10Y', '12Y', '14Y', '28', '30', '32', '34', '36', '38', 'FSE', 'Size unknown'];
const so = s => { const i = SIZE_ORDER.indexOf(s); return i < 0 ? 99 : i; };
const toObj = t => t.rows.map(r => Object.fromEntries(t.cols.map((c, i) => [c, r[i]])));
const topSizes = (curve, k = 3) => [...(curve || [])].sort((a, b) => b[1] - a[1]).slice(0, k).map(([s, v]) => `${s} ${Math.round(v)}%`).join(' · ');
const MV = { Fast: 'mv-fast', Medium: 'mv-medium', Slow: 'mv-slow' };
const Move = ({ v }) => <span className={MV[v] || ''}>{v === 'Fast' ? '▲ ' : v === 'Slow' ? '▼ ' : v === 'Medium' ? '● ' : ''}{v}</span>;
const Dir = ({ v }) => <span className={v === 'Growing' ? 'dir-up' : v === 'Declining' || v === 'Stopped selling' ? 'dir-down' : ''}>{v === 'Growing' ? '▲ ' : v === 'Declining' ? '▼ ' : v === 'Flat' ? '● ' : ''}{v}</span>;
const Step = ({ n, open = true, onToggle, onClose, children }) => <div className="step"><span className="n">{n}</span><h2 style={{ margin: 0 }}>{children}</h2>
  {onToggle && <button className="mini" onClick={onToggle} title={open ? 'Fold this section away' : 'Open this section'}>{open ? '▲ Hide' : '▼ Show'}</button>}
  {onClose && <button className="mini" onClick={onClose} title="Close this section">✕ Close</button>}</div>;

function Shares({ names, sold, plan, height, soldName = 'Sold, last 3 months', planName = 'Units to hold (plan)' }) {
  const lab = v => n1(v) + '%';
  return <Plot height={height} layout={{ barmode: 'group', bargap: 0.35, bargroupgap: 0.08, margin: { l: 170, r: 56, t: 8, b: 56 }, xaxis: { ticksuffix: '%', rangemode: 'tozero' }, yaxis: { autorange: 'reversed', automargin: true }, legend: { orientation: 'h', y: -0.18 } }}
    data={[{ type: 'bar', orientation: 'h', y: names, x: sold, name: soldName, marker: { color: C.blue }, text: sold.map(lab), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + soldName + ': %{x:.1f}%<extra></extra>' },
           { type: 'bar', orientation: 'h', y: names, x: plan, name: planName, marker: { color: C.orange }, text: plan.map(lab), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}<br>' + planName + ': %{x:.1f}%<extra></extra>' }]} />;
}

function StorePlan({ id, rules }) {
  const s = useData(`plan/${id}.json`);
  const [gi, setG] = useState(null); const [ti, setT] = useState(null); const [oi, setO] = useState(null); const [mv, setMv] = useState('All'); const [showDropped, setShowDropped] = useState(false);
  useEffect(() => { setG(null); setT(null); setO(null); }, [id]);
  const [hide, setHide] = useState({}); const tog = k => setHide(h => ({ ...h, [k]: !h[k] }));
  const pickG = i => { setG(i); setT(null); setO(null); setHide(h => ({ ...h, 2: false, 3: false, 4: false })); };
  const pickT = i => { setT(i); setO(null); setHide(h => ({ ...h, 3: false, 4: false })); };
  const pickO = k => { setO(k); setHide(h => ({ ...h, 4: false })); };
  const closeG = () => { setG(null); setT(null); setO(null); }; const closeT = () => { setT(null); setO(null); }; const closeO = () => setO(null);
  const d = s.data;
  const opts = useMemo(() => d ? toObj(d.options).map(o => ({ ...o, key: o.style + '|' + o.colour })) : [], [d]);
  const dropped = useMemo(() => d ? toObj(d.dropped).map(o => ({ ...o, key: o.style + '|' + o.colour })) : [], [d]);
  if (!d) return <Loading s={s} />;
  const S = d.summary, groups = d.groups, types = d.types;
  const g = gi != null ? groups[gi] : null; const gTypes = gi != null ? types.filter(t => t.g === gi) : [];
  const t = ti != null ? types[ti] : null;
  const gPlan = g ? g.plan : 0;
  // colours: for the chosen style type, else summed over the group's style types (top 10 of each)
  const colours = (() => { const src = t ? [t] : gTypes; const m = {}; src.forEach(x => x.colours.forEach(([c, u]) => { m[c] = (m[c] || 0) + u; })); const arr = Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 10); const tot = src.reduce((a, x) => a + x.sold, 0); return { arr, tot }; })();
  const sizeCols = [...new Set(gTypes.flatMap(x => x.curve.map(c => c[0])))].sort((a, b) => so(a) - so(b));
  const curveMax = Math.max(1, ...gTypes.flatMap(x => x.curve.map(c => c[1])));
  const tOpts = t ? opts.filter(o => o.t === ti && (mv === 'All' || o.movement === mv)) : [];
  const tDropped = t ? dropped.filter(o => o.t === ti) : [];
  const opt = oi != null ? opts.find(o => o.key === oi) : null;
  const top = groups[0];
  const thin = S.months_observed < 6;
  const fcUp = S.sold_per_day > 0 ? Math.round((S.forecast_per_day / S.sold_per_day - 1) * 100) : 0;

  // units still to add, by colour, for one style type (from the carried options' required units)
  const colourNeed = tIdx => { const m = {}; opts.forEach(o => { if (o.t === tIdx) m[o.colour] = (m[o.colour] || 0) + (o.required || 0); }); return Object.entries(m).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]); };
  const colTxt = (arr, k = 4) => arr.slice(0, k).map(([c, v]) => `${c === 'Unmapped' ? 'colour unknown' : c} ${n0(v)}`).join(', ');
  const words = groups.map((gr, i) => ({ gr, i, rows: types.filter(x => x.g === i && x.plan > 0).sort((a, b) => (b.required || 0) - (a.required || 0)).map(x => ({ t: x.t, plan: x.plan, required: x.required || 0, cols: colourNeed(types.indexOf(x)) })) }));
  const stylePrefs = t ? Object.values(opts.filter(o => o.t === ti).reduce((m, o) => { const e = m[o.style] || (m[o.style] = { style: o.style, desc: o.desc, colours: 0, plan: 0, required: 0, cols: {} }); e.colours++; e.plan += o.plan; e.required += o.required || 0; e.cols[o.colour] = (e.cols[o.colour] || 0) + (o.required || 0); return m; }, {}))
    .map(e => ({ ...e, prefer: colTxt(Object.entries(e.cols).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]), 5) })) : [];
  const groupCols = [{ key: 'g', label: 'Group' }, { key: 'sold', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 }, { key: 'options', label: 'Options carried', num: true, fmt: n0 },
    { key: 'on_hand', label: 'On shelf + in transit', num: true, fmt: n0 }, { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const typeCols = [{ key: 't', label: 'Style type' }, { key: 'sold', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'top', label: 'Top sizes (this store)' }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 },
    { key: 'options', label: 'Options carried', num: true, fmt: n0 }, { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const typeRows = gTypes.map(x => ({ ...x, i: types.indexOf(x), top: topSizes(x.curve) }));
  const optCols = [{ key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'movement', label: 'Moves', render: v => <Move v={v} /> }, { key: 'direction', label: 'Direction', render: v => <Dir v={v} /> }, { key: 'pattern', label: 'Sales pattern' },
    { key: 'sold_3m', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 }, { key: 'split', label: 'Split by size', get: o => o.sizes.map(z => `${z[0]} ${z[1]}`).join(' · ') },
    { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const optRows = tOpts.map(o => ({ ...o, split: o.sizes.map(z => `${z[0]} ${z[1]}`).join(' · '), hero_t: o.hero ? 'Hero' : '' }));
  const skuCols = [{ key: 'size', label: 'Size' }, { key: 'sku', label: 'SKU' }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 }, { key: 'on_hand', label: 'On shelf now', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 }, { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const skuRows = opt ? opt.sizes.map(z => ({ size: z[0], plan: z[1], on_hand: z[2], in_transit: z[3], required: z[4], sku: z[5] })) : [];
  const mvCount = k => t ? opts.filter(o => o.t === ti && (k === 'All' || o.movement === k)).length : 0;

  return (<div>
    <div className="grid g4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(190px,1fr))" }}>
      <Kpi label="Options to carry" value={n0(S.options_carried)} note={`${n0(S.carried_hero)} are in hero styles · an option = one style in one colour`} />
      <Kpi label="Units to hold (60 days)" value={n0(S.planned_units)} note={`about ${n1(S.planned_days)} days of expected sales`} />
      <Kpi label="On shelf + in transit" value={n0(S.on_hand_in_plan)} note="for those same SKUs, 27 Nov stock" />
      <Kpi label="Units required" value={n0(S.required)} note="to hold − shelf − transit, SKU by SKU" />
      <Kpi label="Valid options" value={n0(S.valid_share) + '%'} note="have L, XL and M or 2XL planned" />
    </div>
    <p className="big" style={{ marginTop: 14 }}><b>{S.store}</b> sold <b>{n0(S.sold_3m)} units</b> in Aug–Oct 2026 (about {n0(S.sold_per_day)} a day). Expected demand for the coming months is about <b>{n0(S.forecast_per_day)} a day</b> ({fcUp >= 0 ? '+' : ''}{fcUp}% on the last 3 months, from last year's winter pattern and missing-size correction).
      The plan holds <b>{n0(S.planned_units)} units</b> across <b>{n0(S.options_carried)} options</b>; another {n0(S.eligible_dropped)} qualify but do not fit in 60 days of stock.</p>
    {thin && <div className="note">This store has only {S.months_observed} month(s) of sales history (first sale {S.first_sale}, used as a proxy for opening). Treat its plan as indicative.</div>}
    {S.stock_unconfirmed && <div className="note">The stock-to-store match for this store is unconfirmed, so "units required" may be off.</div>}

    <Step n="★" open={!hide.w} onToggle={() => tog('w')}>December plan in words</Step>
    {!hide.w && <>
      <p className="section-note">What {S.store} should add, group by group, to hold about 60 days of expected sales from now (December into January, including last year's winter pattern). "Add" = units to hold minus what is already on the shelf or in transit. Colours are listed with the units to add in each; the biggest need comes first.</p>
      {words.map(w => <details key={w.i} className="how" open={w.i === 0}><summary><b>{w.gr.g}</b>: add <b>{n0(w.gr.required)}</b> units (to hold {n0(w.gr.plan)})</summary>
        <ul style={{ margin: '6px 0 4px 18px', lineHeight: 1.7 }}>{w.rows.map(r => <li key={r.t}><b>{r.t}</b>: {r.required > 0 ? <>add <b>{n0(r.required)}</b> (to hold {n0(r.plan)}), prefer <b>{colTxt(r.cols, 4) || '–'}</b></> : <>already stocked (to hold {n0(r.plan)})</>}</li>)}{!w.rows.length && <li>Nothing planned in this group.</li>}</ul></details>)}
    </>}

    <Step n={1} open={!hide[1]} onToggle={() => tog(1)}>Where this store's units go</Step>
    {!hide[1] && <>
    <p className="section-note">Blue is what the store sold in the last 3 months; orange is what the plan says to hold. A bigger orange bar than blue means the plan puts more here (for example winter lines). <b>Click a group</b> to go deeper.</p>
    <Shares names={groups.map(x => x.g)} sold={groups.map(x => x.sold_share)} plan={groups.map(x => x.plan_share)} height={Math.max(220, groups.length * 62 + 70)} />
    <ContribTable columns={groupCols} rows={groups} rowKey="g" selected={g && g.g} onSelect={r => pickG(groups.indexOf(r))} defaultSort={{ key: 'sold', dir: 'desc' }}
      totals={{ g: 'Total', sold: groups.reduce((a, x) => a + x.sold, 0), plan: S.planned_units, options: S.options_carried, on_hand: S.on_hand_in_plan, required: S.required }} exportName={`${S.store}_groups`.replace(/\W+/g, '_')} maxHeight={340} />
    </>}

    {g && <>
      <Step n={2} open={!hide[2]} onToggle={() => tog(2)} onClose={closeG}>{g.g}: style types, colours and sizes</Step>
      {!hide[2] && <>
      <p className="section-note">{g.g} is {n1(g.sold_share)}% of what this store sells. Its biggest style type is <b>{gTypes[0] ? gTypes[0].t : ''}</b> ({gTypes[0] ? n1(gTypes[0].share_of_group) : ''}% of the group).
        <b> Click a style type</b> (in the table or the size grid) to see its options.</p>
      <div className="two">
        <div><h3 style={{ margin: '4px 0' }}>Share of {g.g} by style type</h3>
          <Shares names={gTypes.map(x => x.t)} sold={gTypes.map(x => x.share_of_group)} plan={gTypes.map(x => gPlan ? 100 * x.plan / gPlan : 0)} height={Math.max(220, gTypes.length * 56 + 70)} soldName="Sold (share of group)" planName="Units to hold (share of group)" /></div>
        <div><h3 style={{ margin: '4px 0' }}>Top colours{t ? ` in ${t.t}` : ` in ${g.g}`}</h3>
          <Plot height={Math.max(220, colours.arr.length * 34 + 70)} layout={{ margin: { l: 56, r: 56, t: 8, b: 40 }, xaxis: { rangemode: 'tozero' }, yaxis: { autorange: 'reversed', automargin: true } }}
            data={[{ type: 'bar', orientation: 'h', y: colours.arr.map(a => a[0]), x: colours.arr.map(a => a[1]), marker: { color: C.blue }, text: colours.arr.map(a => colours.tot ? n1(100 * a[1] / colours.tot) + '%' : ''), textposition: 'outside', cliponaxis: false, hovertemplate: '%{y}: %{x:,.0f} units<extra></extra>' }]} />
          <div className="sub" style={{ marginTop: -6 }}>Units sold in the last 3 months by colour code (colour names are not in the data). % is of {t ? t.t : g.g}.</div></div>
      </div>
      <h3 style={{ margin: '18px 0 4px' }}>Which sizes sell, by style type (this store, last 6 months)</h3>
      <p className="section-note">Share of units sold in each size. The three biggest sizes per row are bold and ranked. This replaces a fixed "M and L" rule with what this store actually sells.</p>
      <div className="tablewrap"><table className="sizegrid"><thead><tr><th style={{ textAlign: 'left' }}>Style type</th>{sizeCols.map(z => <th key={z}>{z}</th>)}</tr></thead>
        <tbody>{typeRows.map(r => { const rank = [...r.curve].sort((a, b) => b[1] - a[1]).slice(0, 3).map(x => x[0]); return (
          <tr key={r.i} className={ti === r.i ? 'sel' : ''}><td className="lab" onClick={() => pickT(r.i)}>{r.t}</td>
            {sizeCols.map(z => { const c = r.curve.find(x => x[0] === z); const v = c ? c[1] : 0; const k = rank.indexOf(z);
              return <td key={z} className="c" style={{ background: v ? `rgba(37,125,224,${Math.min(0.75, 0.08 + 0.75 * v / curveMax)})` : 'transparent', color: v / curveMax > 0.55 ? '#fff' : 'inherit' }}>
                {v ? (k >= 0 ? <b>{Math.round(v)}%<span className="rank">#{k + 1}</span></b> : Math.round(v) + '%') : ''}</td>; })}</tr>); })}</tbody></table></div>
      <ContribTable columns={typeCols} rows={typeRows} rowKey="i" selected={ti} onSelect={r => pickT(r.i)} defaultSort={{ key: 'sold', dir: 'desc' }} exportName={`${S.store}_${g.g}_styletypes`.replace(/\W+/g, '_')} maxHeight={320} />
      </>}
    </>}

    {t && <>
      <Step n={3} open={!hide[3]} onToggle={() => tog(3)} onClose={closeT}>{t.t} options (style + colour)</Step>
      {!hide[3] && <>
      <p className="section-note">Options this store should carry in <b>{t.t}</b>, best first. <b>Moves</b>: Fast options make the top 60% of the store's expected units, Medium the next 30%, Slow the last 10%.
        <b> Units to hold</b> = expected daily sales × days on hand (90 for hero styles, 30–45 for the rest, at least 8), then split across sizes by this store's size mix. <b>Click an option</b> to see its SKUs.</p>
      <h3 style={{ margin: '12px 0 2px' }}>Styles and colours to prefer in {t.t}</h3>
      <p className="section-note">Every style this store should carry in {t.t}, with the colours to add first (units to add in each). Sorted by units required.</p>
      <ContribTable columns={[{ key: 'style', label: 'Style' }, { key: 'desc', label: 'Description' }, { key: 'colours', label: 'Colours carried', num: true, fmt: n0 }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 }, { key: 'required', label: 'Units required', num: true, fmt: n0 }, { key: 'prefer', label: 'Colours to prefer (units to add)' }]}
        rows={stylePrefs} rowKey="style" defaultSort={{ key: 'required', dir: 'desc' }} maxHeight={360} exportName={`${S.store}_${t.t}_styles_to_prefer`.replace(/\W+/g, '_')} />
      <h3 style={{ margin: '18px 0 2px' }}>All options (style + colour)</h3>
      <div className="chips">{['All', 'Fast', 'Medium', 'Slow'].map(k => <span key={k} className={'chip' + (mv === k ? ' on' : '')} onClick={() => setMv(k)}>{k} ({mvCount(k)})</span>)}</div>
      <ContribTable columns={optCols} rows={optRows} rowKey="key" selected={oi} onSelect={r => pickO(r.key)} defaultSort={{ key: 'plan', dir: 'desc' }} exportName={`${S.store}_${t.t}_options`.replace(/\W+/g, '_')} maxHeight={480}
        totals={mv === 'All' ? { style: 'Total', sold_3m: tOpts.reduce((a, o) => a + (o.sold_3m || 0), 0), plan: tOpts.reduce((a, o) => a + o.plan, 0), required: tOpts.reduce((a, o) => a + (o.required || 0), 0) } : null} />
      {tDropped.length > 0 && <details className="how" open={showDropped} onToggle={e => setShowDropped(e.target.open)}><summary>{tDropped.length} more {t.t} options qualify (sell fast enough) but do not fit in 60 days of stock</summary>
        <ContribTable columns={[{ key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'movement', label: 'Moves', render: v => <Move v={v} /> }, { key: 'direction', label: 'Direction', render: v => <Dir v={v} /> }, { key: 'sold_3m', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'would_plan', label: 'Would hold', num: true, fmt: n0 }]}
          rows={tDropped} rowKey="key" defaultSort={{ key: 'sold_3m', dir: 'desc' }} maxHeight={320} exportName={`${S.store}_${t.t}_dropped`.replace(/\W+/g, '_')} /></details>}
      </>}
    </>}

    {opt && <>
      <Step n={4} open={!hide[4]} onToggle={() => tog(4)} onClose={closeO}>SKUs of {opt.style} · {opt.colour}</Step>
      {!hide[4] && <>
      <p className="section-note">{opt.desc}. Planned {opt.plan} units, {opt.hero ? 'a hero style, ' : ''}{opt.pattern.toLowerCase()} sales, {opt.direction.toLowerCase()}. Forecast {n1(opt.rate_day * 30)} units a month (based on {opt.rate_basis}; seasonal factor {opt.season}).</p>
      <ContribTable columns={skuCols} rows={skuRows} rowKey="sku" defaultSort={null} maxHeight={320} totals={{ size: 'Total', plan: skuRows.reduce((a, z) => a + z.plan, 0), on_hand: skuRows.reduce((a, z) => a + (z.on_hand || 0), 0), in_transit: skuRows.reduce((a, z) => a + (z.in_transit || 0), 0), required: skuRows.reduce((a, z) => a + (z.required || 0), 0) }} exportName={`${S.store}_${opt.style}_${opt.colour}_skus`.replace(/\W+/g, '_')} />
      </>}
    </>}

    <details className="how"><summary>How this plan is calculated (company rules used)</summary>
      <div className="tablewrap"><table><tbody>{rules.map(([a, b], i) => <tr key={i}><td>{a}</td><td>{String(b)}</td></tr>)}</tbody></table></div>
      <p className="sub">Method: TechnoSport EBO Store Stock Planning Method (14 steps), run on this store's own sales. Units only; there is no price, area or stock history in the data.</p></details>
  </div>);
}

export default function Stores() {
  const s = useData('stores.json'); const p = useData('plan_params.json'); const [id, setId] = useState('');
  useEffect(() => { const q = new URLSearchParams(window.location.search).get('store'); if (q != null) setId(q); }, []);
  const stores = useMemo(() => s.data ? toObjects(s.data).sort((a, b) => a.Store.localeCompare(b.Store)) : [], [s.data]);
  if (!s.data) return <Loading s={s} />;
  const store = stores.find(x => String(x.id) === String(id));
  return (<div>
    <h1>Stores</h1>
    <p className="sub">Pick a store to see what it should carry, in which colours and sizes, and how many units it needs. Everything comes from that store's own past sales.</p>
    <div className="tools"><select value={id} onChange={e => { setId(e.target.value); history.replaceState(null, '', e.target.value ? `?store=${e.target.value}` : location.pathname); }} style={{ minWidth: 320, fontSize: 15, padding: '8px 10px' }}>
      <option value="">Select a store ({stores.length})…</option>{stores.map(x => <option key={x.id} value={x.id}>{x.Store}</option>)}</select></div>
    {store ? <StorePlan key={store.id} id={store.id} rules={p.data ? p.data.rules : []} /> : <div className="note">Select a store above to begin.</div>}
  </div>);
}
