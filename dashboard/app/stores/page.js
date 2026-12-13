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
  {onToggle && <button className="mini" onClick={onToggle} title={open ? 'Fold this section away' : 'Open this section'}>{open ? 'Hide' : 'Show'}</button>}
  {onClose && <button className="mini" onClick={onClose} title="Close this section">Close</button>}</div>;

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
  const typeCols = [{ key: 't', label: 'Style type' }, { key: 'sold', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'styles', label: 'Top styles' }, { key: 'top', label: 'Top sizes (this store)' }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 },
    { key: 'options', label: 'Options carried', num: true, fmt: n0 }, { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const topStyles = tIdx => { const m = {}; opts.filter(o => o.t === tIdx).forEach(o => { m[o.style] = (m[o.style] || 0) + (o.sold_3m || 0); }); return Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k]) => k).join(', '); };
  const typeRows = gTypes.map(x => ({ ...x, i: types.indexOf(x), top: topSizes(x.curve), styles: topStyles(types.indexOf(x)) }));
  const optCols = [{ key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'movement', label: 'Moves', render: v => <Move v={v} /> }, { key: 'direction', label: 'Direction', render: v => <Dir v={v} /> }, { key: 'pattern', label: 'Sales pattern' },
    { key: 'sold_3m', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 }, { key: 'split', label: 'Split by size', get: o => o.sizes.map(z => `${z[0]} ${z[1]}`).join(' · ') },
    { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const optRows = tOpts.map(o => ({ ...o, split: o.sizes.map(z => `${z[0]} ${z[1]}`).join(' · '), hero_t: o.hero ? 'Hero' : '' }));
  const skuCols = [{ key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'size', label: 'Size' }, { key: 'sku', label: 'SKU' }, { key: 'plan', label: 'Units to hold', num: true, fmt: n0 }, { key: 'on_hand', label: 'On shelf now', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 }, { key: 'required', label: 'Units required', num: true, fmt: n0 }];
  const skuRows = opt ? opt.sizes.map(z => ({ style: opt.style, colour: opt.colour, size: z[0], plan: z[1], on_hand: z[2], in_transit: z[3], required: z[4], sku: z[5] })) : [];
  const mvCount = k => t ? opts.filter(o => o.t === ti && (k === 'All' || o.movement === k)).length : 0;

  return (<div>
    <div className="kpis">
      <Kpi label="Options to carry" value={n0(S.options_carried)} note={`${n0(S.carried_hero)} are in hero styles · an option = one style in one colour`} />
      <Kpi label="Units to hold (60 days)" value={n0(S.planned_units)} note={`about ${n1(S.planned_days)} days of expected sales`} />
      <Kpi label="On shelf + in transit" value={n0(S.on_hand_in_plan)} note="for those same SKUs, 27 Nov stock" />
      <Kpi label="Units required" value={n0(S.required)} note="to hold − shelf − transit, SKU by SKU" />
      <Kpi label="Valid options" value={n0(S.valid_share) + '%'} note="have L, XL and M or 2XL planned" />
    </div>
    <p className="big herocard"><b>{S.store}</b> sold <b>{n0(S.sold_3m)} units</b> in Aug–Oct 2026 (about {n0(S.sold_per_day)} a day). Expected demand for the coming months is about <b>{n0(S.forecast_per_day)} a day</b> ({fcUp >= 0 ? '+' : ''}{fcUp}% on the last 3 months, from last year's winter pattern and missing-size correction).
      The plan holds <b>{n0(S.planned_units)} units</b> across <b>{n0(S.options_carried)} options</b>; another {n0(S.eligible_dropped)} qualify but do not fit in 60 days of stock.</p>
    {thin && <div className="note">This store has only {S.months_observed} month(s) of sales history (first sale {S.first_sale}, used as a proxy for opening). Treat its plan as indicative.</div>}
    {S.stock_unconfirmed && <div className="note">The stock-to-store match for this store is unconfirmed, so "units required" may be off.</div>}

    <Step n="★" open={!hide.w} onToggle={() => tog('w')}>December plan in words</Step>
    {!hide.w && <>
      <p className="section-note">What {S.store} should add, group by group, to hold about 60 days of expected sales from now (December into January, including last year's winter pattern). "Add" = units to hold minus what is already on the shelf or in transit. Colours are listed with the units to add in each; the biggest need comes first.</p>
      <div className="plangrid">{words.map(w => <div key={w.i} className="plancard">
        <div className="ph"><b>{w.gr.g}</b><span>to hold {n0(w.gr.plan)}</span></div>
        <div className="pb"><div className="pnum">{n0(w.gr.required)}</div><div className="plab">units to add</div>
          <ul>{w.rows.map(r => <li key={r.t}><b>{r.t}</b>: {r.required > 0 ? <>add <b>{n0(r.required)}</b> (to hold {n0(r.plan)}), prefer <b>{colTxt(r.cols, 4) || '–'}</b></> : <>already stocked (to hold {n0(r.plan)})</>}</li>)}{!w.rows.length && <li>Nothing planned in this group.</li>}</ul></div></div>)}</div>
    </>}

    <Step n={1} open={!hide[1]} onToggle={() => tog(1)}>Where this store's units go</Step>
    {!hide[1] && <>
    <p className="section-note">Blue bar: share of what the store sold in the last 3 months. Orange bar: share of what the plan holds. A longer orange bar means the plan puts more here (for example winter lines). <b>Click a group</b> to go deeper.</p>
    <div className="tilegrid">{groups.map((x, k) => { const mx = Math.max(1, ...groups.map(y => Math.max(y.sold_share, y.plan_share))); return <div key={x.g} className={'tile' + (gi === k ? ' on' : '')} onClick={() => pickG(k)} title="Click to open this group">
      <div className="th2"><b>{x.g}</b><span>{n1(x.sold_share)}% of sales</span></div>
      <div className="tb2"><div className="pnum">{n0(x.required)}</div><div className="plab">units required · to hold {n0(x.plan)} · sold {n0(x.sold)}</div>
        <div className="dual"><span>Sold</span><div className="bar"><i style={{ width: (100 * x.sold_share / mx) + '%', background: C.blue }} /></div><em>{n1(x.sold_share)}%</em></div>
        <div className="dual"><span>Plan</span><div className="bar"><i style={{ width: (100 * x.plan_share / mx) + '%', background: C.orange }} /></div><em>{n1(x.plan_share)}%</em></div></div></div>; })}</div>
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
      <ContribTable columns={skuCols} rows={skuRows} rowKey="sku" defaultSort={null} maxHeight={320} totals={{ style: 'Total', plan: skuRows.reduce((a, z) => a + z.plan, 0), on_hand: skuRows.reduce((a, z) => a + (z.on_hand || 0), 0), in_transit: skuRows.reduce((a, z) => a + (z.in_transit || 0), 0), required: skuRows.reduce((a, z) => a + (z.required || 0), 0) }} exportName={`${S.store}_${opt.style}_${opt.colour}_skus`.replace(/\W+/g, '_')} />
      </>}
    </>}

    <details className="how"><summary>How this plan is calculated (company rules used)</summary>
      <div className="tablewrap"><table><tbody>{rules.map(([a, b], i) => <tr key={i}><td>{a}</td><td>{String(b)}</td></tr>)}</tbody></table></div>
      <p className="sub">Method: TechnoSport EBO Store Stock Planning Method (14 steps), run on this store's own sales. Units only; there is no price, area or stock history in the data.</p></details>
  </div>);
}

// ===================== Roles (Core / Opportunity / Review) and stock health (Safe / Risk / Overstock) =====================
const HC = ['#16a34a', '#dc2626', '#2563eb']; const HN = ['Safe', 'Risk', 'Overstock'];
const RC = { Core: '#5b43d0', Opportunity: '#b4530a', Review: '#57534e', 'New to this store': '#0f766e' };
const RBTN = { Core: 'Always carry', Opportunity: 'Test and watch', Review: 'Review assortment', 'New to this store': 'Range candidates' };
const RDEF = {
  Core: 'Stable demand and smooth sales. The store should always carry these.',
  Opportunity: 'Growing, seasonal, or too new to judge. Worth testing and watching.',
  Review: 'Demand is falling, unpredictable or gone. Needs an assortment review.',
  'New to this store': 'Never sold in this store, but sells elsewhere. Candidates to range.' };
const Health = ({ h }) => h == null ? <span>–</span> : <span style={{ color: HC[h], fontWeight: 600 }}>● {HN[h]}</span>;
const cov = v => v == null ? '–' : v > 999 ? '999+' : n0(v);
const grp = d => (d || '').split(' (')[0];
function HealthBar({ safe, risk, over, height = 10 }) {
  const t = safe + risk + over;
  return <div style={{ display: 'flex', height, borderRadius: 4, overflow: 'hidden', background: 'rgba(128,128,128,.28)', gap: 2 }} title={`Safe ${n0(safe)} · Risk ${n0(risk)} · Overstock ${n0(over)}`}>
    {t > 0 && [safe, risk, over].map((v, i) => v > 0 && <div key={i} style={{ width: (100 * v / t) + '%', background: HC[i] }} />)}</div>;
}
function Modal({ title, onClose, children }) {
  useEffect(() => {
    const h = e => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', h); const prev = document.body.style.overflow; document.body.style.overflow = 'hidden';
    return () => { window.removeEventListener('keydown', h); document.body.style.overflow = prev; };
  }, [onClose]);
  return <div className="overlay" onClick={onClose} style={{ position: 'fixed', inset: 0, background: 'rgba(23,26,44,.45)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 18 }}>
    <div className="dialog" role="dialog" aria-modal="true" onClick={e => e.stopPropagation()} style={{ background: 'var(--surface)', border: '1px solid var(--line)', borderRadius: 24, width: 'min(1280px, 100%)', maxHeight: '92vh', overflow: 'auto', boxShadow: '0 24px 70px rgba(0,0,0,.55)' }}>
      <div style={{ position: 'sticky', top: 0, zIndex: 2, background: 'var(--surface)', borderBottom: '1px solid var(--line)', padding: '12px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
        <h2 style={{ margin: 0, flex: 1, fontSize: 18 }}>{title}</h2>
        <button className="mini" onClick={onClose} title="Close (Esc)" style={{ fontSize: 13, padding: '5px 14px' }}>Close</button></div>
      <div style={{ padding: '4px 20px 22px' }}>{children}</div>
    </div>
  </div>;
}
function Donut({ safe, risk, over, total, size = 180, stroke = 24 }) {
  const r = (size - stroke) / 2, cx = size / 2, C2 = 2 * Math.PI * r, sum = safe + risk + over || 1;
  let off = 0;
  const seg = [[safe, HC[0]], [risk, HC[1]], [over, HC[2]]].filter(x => x[0] > 0).map(([v, col], k) => { const len = C2 * v / sum; const el = <circle key={k} cx={cx} cy={cx} r={r} fill="none" stroke={col} strokeWidth={stroke} strokeDasharray={`${len} ${C2 - len}`} strokeDashoffset={-off} transform={`rotate(-90 ${cx} ${cx})`} />; off += len; return el; });
  return <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${n0(safe)} safe, ${n0(risk)} risk, ${n0(over)} overstock SKUs`}>
    <circle cx={cx} cy={cx} r={r} fill="none" stroke="#eef1f8" strokeWidth={stroke} />{seg}
    <text x={cx} y={cx + 2} textAnchor="middle" fontSize="26" fontWeight="800" fill="#171a2c">{n0(total)}</text>
    <text x={cx} y={cx + 22} textAnchor="middle" fontSize="13" fill="#6b7188">SKUs</text></svg>;
}
function RoleCards({ cards, roles, sel, onSel, demand, known = true }) {
  return <div className="rolegrid">
    {roles.map(ro => { const c = cards[ro]; const tot = c.safe + c.risk + c.over || 1; const on = sel === ro; return (
      <div key={ro} onClick={() => onSel(on ? null : ro)} className="rolecard" style={{ borderColor: on ? RC[ro] : undefined }} title="Click to open the options and SKUs">
        <div className="rh" style={{ background: RC[ro] + '14' }}><b style={{ color: RC[ro] }}>{ro.toUpperCase()}</b><span>{n0(c.options)} options</span></div>
        <div className="rb">
          {known ? <div className="donutwrap"><Donut safe={c.safe} risk={c.risk} over={c.over} total={c.skus} /></div>
            : <div className="donutwrap" style={{ alignItems: 'center', minHeight: 180 }}><div style={{ textAlign: 'center' }}><div style={{ fontSize: 26, fontWeight: 800 }}>{n0(c.skus)}</div><div className="sub" style={{ margin: 0 }}>SKUs</div></div></div>}
          <div className="rd">{RDEF[ro]}</div>
          {known ? <div className="legend">{[['Safe', c.safe, 0], ['Risk', c.risk, 1], ['Overstock', c.over, 2]].map(([nm, v, k]) => <div className="lr" key={nm}><span className="sq" style={{ background: HC[k] }} /><span>{nm}</span><span className="ct">{n0(v)}</span><span className="pc">{Math.round(100 * v / tot)}%</span></div>)}</div>
            : <div className="sub" style={{ textAlign: 'center' }}>Stock could not be matched for this store, so health is not shown.</div>}
          <button className="rolebtn" style={{ background: RC[ro] }} onClick={e => { e.stopPropagation(); onSel(on ? null : ro); }}>{RBTN[ro]}</button>
        </div>
      </div>); })}
  </div>;
}
const SIZE_O = SIZE_ORDER;
function HealthTable({ rows, label, known }) {
  const cols = [{ key: 'name', label }, { key: 'demand', label: 'December demand (units)', num: true, fmt: n0 }, { key: 'stock', label: 'On shelf + transit', num: true, fmt: n0 },
    { key: 'bar', label: 'Safe · Risk · Overstock SKUs', render: (v, r) => <div style={{ minWidth: 170 }}><HealthBar safe={r.safe} risk={r.risk} over={r.over} height={9} /></div>, exportGet: r => `${r.safe} / ${r.risk} / ${r.over}` },
    { key: 'safe', label: 'Safe', num: true, fmt: n0 }, { key: 'risk', label: 'Risk', num: true, fmt: n0 }, { key: 'over', label: 'Overstock', num: true, fmt: n0 },
    { key: 'risk_pct', label: 'Demand in Risk SKUs', num: true, fmt: v => v == null ? '–' : n0(v) + '%' }, { key: 'covered', label: 'Demand covered by stock', num: true, fmt: v => v == null ? '–' : n0(v) + '%' }];
  const data = rows.map(r => ({ ...r, risk_pct: r.demand > 0 ? 100 * (r.risk_demand || 0) / r.demand : null }));
  return <ContribTable columns={known ? cols : cols.filter(c => !['bar', 'safe', 'risk', 'over', 'risk_pct', 'covered'].includes(c.key))} rows={data} rowKey="name" defaultSort={{ key: 'demand', dir: 'desc' }} maxHeight={360} exportName={`health_by_${label.toLowerCase()}`} />;
}
function HealthByPanel({ hb, known }) {
  const [k, setK] = useState('category');
  const lab = { category: 'Category', size: 'Size', colour: 'Colour' };
  const rows = k === 'size' ? [...hb.size].sort((a, b) => so(a.name) - so(b.name)) : hb[k];
  return <div>
    <div className="chips">{Object.keys(lab).map(x => <span key={x} className={'chip' + (k === x ? ' on' : '')} onClick={() => setK(x)}>By {lab[x].toLowerCase()}</span>)}</div>
    <HealthTable key={k} rows={rows} label={lab[k]} known={known} />
    {k === 'colour' && <div className="sub">Top 40 colour codes by demand (colour names are not in the data).</div>}
  </div>;
}

function StoreRoles({ id, idx, openRole, onPlan }) {
  const s = useData(`sh/${id}.json`);
  const [role, setRole] = useState(openRole || null); const [det, setDet] = useState('All'); const [hf, setHf] = useState('All'); const [topOnly, setTop] = useState(false); const [oi, setOi] = useState(null);
  const [hide, setHide] = useState({ h: true }); const tog = k => setHide(h => ({ ...h, [k]: !h[k] }));   // health panel starts folded
  useEffect(() => { setRole(openRole || null); setOi(null); setDet('All'); setHf('All'); setTop(false); }, [id, openRole]);
  const d = s.data; const LK = idx.lk;
  const opts = useMemo(() => d ? d.options.rows.map((r, n) => { const o = Object.fromEntries(d.options.cols.map((c, i) => [c, r[i]]));
    return { ...o, n, role: idx.roles[o.role], cat: LK.cat[o.cat], type: LK.type[o.type], detail: LK.detail[o.detail], pattern: LK.pattern[o.pattern], direction: LK.direction[o.direction], desc: idx.desc[o.style] || '' }; }) : [], [d, idx]);
  const skusBy = useMemo(() => { const m = {}; if (d) d.skus.rows.forEach(r => { const o = Object.fromEntries(d.skus.cols.map((c, i) => [c, r[i]])); (m[o.o] || (m[o.o] = [])).push(o); }); return m; }, [d]);
  if (!d) return <Loading s={s} />;
  const S = d.summary, known = S.stock_known, T = S.total;
  const roleOpts = role ? opts.filter(o => o.role === role) : [];
  const dets = role ? [...new Set(roleOpts.map(o => grp(o.detail)))].sort((a, b) => roleOpts.filter(o => grp(o.detail) === b).length - roleOpts.filter(o => grp(o.detail) === a).length) : [];
  const fOpts = roleOpts.filter(o => (det === 'All' || grp(o.detail) === det) && (hf === 'All' || o.h === HN.indexOf(hf)) && (!topOnly || o.top));
  const cnt = k => roleOpts.filter(o => (det === 'All' || grp(o.detail) === det) && (k === 'All' || o.h === HN.indexOf(k)) && (!topOnly || o.top)).length;
  // highest demand first; Overstock the opposite way (lowest demand first, biggest excess first on ties)
  const rows = [...fOpts].sort(hf === 'Overstock' ? (a, b) => a.fc - b.fc || b.excess - a.excess : (a, b) => b.fc - a.fc || b.sold3 - a.sold3).map(o => ({ ...o, trend: o.growth, key: o.n }));
  const opt = oi != null ? opts.find(o => o.n === oi) : null;
  const skuRows = opt ? [...(skusBy[opt.n] || [])].sort(hf === 'Overstock' ? (a, b) => a.fc - b.fc || b.excess - a.excess : (a, b) => b.fc - a.fc || b.sold3 - a.sold3).map(z => ({ ...z, key: z.sku })) : [];
  if (opt && opt.n_other > 0) skuRows.push({ key: 'other', size: `+${opt.n_other} more`, sku: 'SKUs with no stock and under half a unit of demand each', fc: opt.fc_other, sold3: 0, on_hand: 0, in_transit: 0, cover: null, h: null, short: 0, excess: 0, send: 0 });
  const pickRole = r => { setRole(r); setDet('All'); setHf('All'); setOi(null); setHide(h => ({ ...h, 1: false })); };
  const optCols = [{ key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'type', label: 'Type' }, { key: 'top', label: 'Top seller', render: v => v ? '★' : '', exportGet: r => r.top ? 'Yes' : '' },
    { key: 'detail', label: 'Why this role' }, { key: 'trend', label: 'Trend', num: true, render: v => v == null ? '' : <span className={v > 0 ? 'dir-up' : v < 0 ? 'dir-down' : ''}>{v > 0 ? '▲ +' : v < 0 ? '▼ ' : '● '}{n0(v)}%</span>, exportGet: r => r.trend },
    { key: 'sold3', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'fc', label: 'December forecast', num: true, fmt: n1 }, { key: 'stock', label: 'On shelf + transit', num: true, fmt: n0 }, { key: 'cover', label: 'Days of cover', num: true, fmt: cov },
    ...(known ? [{ key: 'h', label: 'Stock health', render: v => <Health h={v} />, exportGet: r => r.h == null ? '' : HN[r.h] }, { key: 'risk', label: 'Risk SKUs', num: true, fmt: n0 }, { key: 'over', label: 'Overstock SKUs', num: true, fmt: n0 },
      { key: 'short', label: 'Short by (units)', num: true, fmt: n0 }, { key: 'excess', label: 'Above 90 days (units)', num: true, fmt: n0 }, { key: 'send', label: 'Warehouse can send', num: true, fmt: n0 }] : [])];
  const skuCols = [{ key: 'size', label: 'Size' }, { key: 'sku', label: 'SKU' }, { key: 'fc', label: 'December forecast', num: true, fmt: v => n1(v) }, { key: 'sold3', label: 'Sold, last 3 months', num: true, fmt: n0 },
    { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 }, { key: 'cover', label: 'Days of cover', num: true, fmt: cov },
    ...(known ? [{ key: 'h', label: 'Stock health', render: v => <Health h={v} />, exportGet: r => r.h == null ? '' : HN[r.h] }, { key: 'short', label: 'Short by (units)', num: true, fmt: n0 }, { key: 'excess', label: 'Above 90 days (units)', num: true, fmt: n0 }, { key: 'send', label: 'Warehouse can send', num: true, fmt: n0 }] : [])];
  const sumk = (a, k) => a.reduce((t, x) => t + (x[k] || 0), 0);
  const healthPct = T.covered;
  return (<div>
    {S.months_observed < 6 && <div className="note">{S.store} has only {S.months_observed} month(s) of sales history, so most of its products can only be judged as "emerging".</div>}
    {S.stock_unconfirmed && <div className="note">The stock-to-store match for this store is unconfirmed, so stock health may be off.</div>}
    {!known && <div className="note">Stock could not be matched for this store, so roles are shown but stock health is not.</div>}
    <RoleCards cards={S.cards} roles={idx.roles} sel={role} onSel={pickRole} demand={T.demand} known={known} />

    {role && <Modal title={<><span style={{ color: RC[role] }}>{role.toUpperCase()}</span> · options (style + colour)</>} onClose={() => pickRole(null)}>
      <p className="section-note">{RDEF[role]} Sorted by December demand, highest first. {hf === 'Overstock' ? 'Overstock view: lowest demand first, biggest extra stock first when demand is the same.' : 'Pick Overstock to see the opposite order.'} <b>Click an option</b> for its SKUs (sizes). ★ = top seller (the options that make the first 50% of the store's last-3-month units).</p>
      {dets.length > 1 && <div className="chips"><span className="sub" style={{ alignSelf: 'center' }}>Why:</span>{['All', ...dets].map(x => <span key={x} className={'chip' + (det === x ? ' on' : '')} onClick={() => { setDet(x); setOi(null); }}>{x} ({x === 'All' ? roleOpts.length : roleOpts.filter(o => grp(o.detail) === x).length})</span>)}</div>}
      {known && <div className="chips"><span className="sub" style={{ alignSelf: 'center' }}>Health:</span>{['All', ...HN].map(x => <span key={x} className={'chip' + (hf === x ? ' on' : '')} onClick={() => { setHf(x); setOi(null); }}>{x} ({cnt(x)})</span>)}
        <span className={'chip' + (topOnly ? ' on' : '')} onClick={() => { setTop(!topOnly); setOi(null); }}>★ Top sellers only</span></div>}
      <ContribTable key={`${role}|${det}|${hf}|${topOnly}`} columns={optCols} rows={rows} rowKey="key" selected={oi} onSelect={r => { setOi(r.n); setHide(h => ({ ...h, 2: false })); }} defaultSort={null} maxHeight={opt ? 250 : 430}
        totals={{ style: 'Total', sold3: sumk(rows, 'sold3'), fc: sumk(rows, 'fc'), stock: sumk(rows, 'stock'), risk: sumk(rows, 'risk'), over: sumk(rows, 'over'), short: sumk(rows, 'short'), excess: sumk(rows, 'excess'), send: sumk(rows, 'send') }} exportName={`${S.store}_${role}_options`.replace(/\W+/g, '_')} />
      {opt && <>
      <Step n={2} open={!hide[2]} onToggle={() => tog(2)} onClose={() => setOi(null)}>SKUs of {opt.style} · {opt.colour}</Step>
      {!hide[2] && <>
      <p className="section-note">{opt.desc || opt.type}. {opt.role}: {opt.detail.toLowerCase()}{opt.pattern ? `, ${opt.pattern.toLowerCase()} sales` : ''}{opt.growth != null ? `, ${opt.growth >= 0 ? '+' : ''}${n0(opt.growth)}% vs before` : ''}. Sorted by December forecast, highest first. Single-SKU forecasts are rough: use them to see which sizes need stock, not as promises.</p>
      <ContribTable key={opt.n} columns={skuCols} rows={skuRows} rowKey="key" defaultSort={null} maxHeight={360}
        totals={{ size: 'Total', fc: sumk(skuRows, 'fc'), sold3: sumk(skuRows, 'sold3'), on_hand: sumk(skuRows, 'on_hand'), in_transit: sumk(skuRows, 'in_transit'), short: sumk(skuRows, 'short'), excess: sumk(skuRows, 'excess'), send: sumk(skuRows, 'send') }} exportName={`${S.store}_${opt.style}_${opt.colour}_skus`.replace(/\W+/g, '_')} />
      </>}
    </>}
    </Modal>}

    <div className="foldrow" style={{ gridTemplateColumns: '1fr' }}><div className="foldbar"><h2>Store health by category, size and colour</h2><button className="mini" onClick={() => tog('h')}>{hide.h ? 'Show' : 'Hide'}</button></div></div>
    {!hide.h && <div className="panel"><HealthByPanel hb={d.health} known={known} /></div>}
    <details className="how"><summary>How roles and health are decided</summary>
      <div className="section-note" style={{ color: 'var(--text)' }}>
        <p><b>Pattern</b> (ADI and CV²): Smooth = ADI below {idx.config.adi} and CV² below {idx.config.cv2}; Erratic = frequent but variable; Intermittent = infrequent but consistent; Lumpy = infrequent and variable. ADI = months observed ÷ months with sales (from the option's first sale). Needs at least 6 months of life.</p>
        <p><b>Direction</b>: the latest 3 months (Aug–Oct 2026) against the previous months (up to 6, at least {idx.config.min_prior}). Growing above +{n0(100 * idx.config.grow)}%, Declining below {n0(100 * idx.config.decline)}%, otherwise Stable. No sales in the latest 3 months = No recent sales. Fewer than {idx.config.min_prior} earlier months = Insufficient data.</p>
        <p><b>Role</b>: Core = Stable + Smooth. Opportunity = Growing, Stable + Intermittent or Lumpy (seasonal), or emerging (too little history but selling). Review = Declining, No recent sales, or Stable + Erratic. Growing + Intermittent or Lumpy is marked lower confidence. Roles are set for each style + colour in each store; its SKUs inherit the role.</p>
        <p><b>Health</b> (per SKU): December forecast is the ML forecast for the whole month times the category season number. Risk = stock is at least 1 unit under {idx.config.risk_days} days of forecast. Overstock = at least 1 unit over {idx.config.over_days} days (stock with no demand counts). Only SKUs that have stock, or at least half a unit of demand in {idx.config.risk_days} days, are listed row by row; smaller sizes of a listed option are added into its demand as one line. Options with no stock and almost no demand are left out, so December demand here is a little below the Demand forecast tab, which covers every SKU.</p>
        <p>Sales data end Oct 2026; stock is 27 Nov 2026. The thresholds are proposals. Units only.</p></div></details>
  </div>);
}

// ===================== All stores =====================
function NetModal({ role, idx, onClose }) {
  const ri = idx.roles.indexOf(role); const LK = idx.lk;
  const s = useData(`network/${ri}.json`);
  const [det, setDet] = useState('All'); const [hf, setHf] = useState('All'); const [topOnly, setTop] = useState(false); const [oi, setOi] = useState(null);
  const [hide, setHide] = useState({}); const tog = k => setHide(h => ({ ...h, [k]: !h[k] }));
  const d = s.data;
  const opts = useMemo(() => d ? d.options.rows.map((r, n) => { const o = Object.fromEntries(d.options.cols.map((c, i) => [c, r[i]])); return { ...o, n, cat: LK.cat[o.cat], type: LK.type[o.type], detail: LK.detail[o.detail], desc: idx.desc[o.style] || '' }; }) : [], [d, idx]);
  const skusBy = useMemo(() => { const m = {}; if (d) d.skus.rows.forEach(r => { const o = Object.fromEntries(d.skus.cols.map((c, i) => [c, r[i]])); (m[o.o] || (m[o.o] = [])).push(o); }); return m; }, [d]);
  const hit = (o, k) => k === 'All' || (k === 'Safe' ? o.hr === 0 && o.ho === 0 : k === 'Risk' ? o.hr > 0 : o.ho > 0);
  const dets = [...new Set(opts.map(o => grp(o.detail)))].sort((a, b) => opts.filter(o => grp(o.detail) === b).length - opts.filter(o => grp(o.detail) === a).length);
  const cnt = k => opts.filter(o => (det === 'All' || grp(o.detail) === det) && hit(o, k) && (!topOnly || o.top > 0)).length;
  const sumk = (a, k) => a.reduce((t, x) => t + (x[k] || 0), 0);
  const ord = hf === 'Overstock' ? (a, b) => a.fc - b.fc || b.excess - a.excess : (a, b) => b.fc - a.fc || b.sold3 - a.sold3;
  const rows = opts.filter(o => (det === 'All' || grp(o.detail) === det) && hit(o, hf) && (!topOnly || o.top > 0)).sort(ord).map(o => ({ ...o, key: o.n }));
  const opt = oi != null ? opts.find(o => o.n === oi) : null;
  const skuRows = opt ? [...(skusBy[opt.n] || [])].sort(ord).map(z => ({ ...z, key: z.sku })) : [];
  if (opt && opt.n_other > 0) skuRows.push({ key: 'other', size: `+${opt.n_other} more`, sku: 'SKU-store pairs with no stock and under half a unit of demand each', fc: opt.fc_other, sold3: 0, on_hand: 0, in_transit: 0, stores: null, hs: 0, hr: 0, ho: 0, short: 0, excess: 0, cover: null, send: 0 });
  const bar = (v, r) => <div style={{ minWidth: 120 }}><HealthBar safe={r.hs} risk={r.hr} over={r.ho} height={9} /></div>;
  const barX = r => `${r.hs} / ${r.hr} / ${r.ho}`;
  const optCols = [{ key: 'style', label: 'Style' }, { key: 'colour', label: 'Colour' }, { key: 'type', label: 'Type' }, { key: 'stores', label: 'Stores', num: true, fmt: n0 }, { key: 'top', label: 'Top seller in (stores)', num: true, fmt: n0 },
    { key: 'detail', label: 'Why this role (most common)' }, { key: 'sold3', label: 'Sold, last 3 months', num: true, fmt: n0 }, { key: 'fc', label: 'December forecast', num: true, fmt: n1 }, { key: 'stock', label: 'On shelf + transit', num: true, fmt: n0 }, { key: 'cover', label: 'Days of cover', num: true, fmt: cov },
    { key: 'bar', label: 'Stores: Safe · Risk · Overstock', render: bar, exportGet: barX }, { key: 'hs', label: 'Safe', num: true, fmt: n0 }, { key: 'hr', label: 'Risk', num: true, fmt: n0 }, { key: 'ho', label: 'Overstock', num: true, fmt: n0 },
    { key: 'short', label: 'Short by (units)', num: true, fmt: n0 }, { key: 'excess', label: 'Above 90 days (units)', num: true, fmt: n0 }, { key: 'send', label: 'Warehouse can send', num: true, fmt: n0 }];
  const skuCols = [{ key: 'size', label: 'Size' }, { key: 'sku', label: 'SKU' }, { key: 'stores', label: 'Stores', num: true, fmt: n0 }, { key: 'fc', label: 'December forecast', num: true, fmt: n1 }, { key: 'sold3', label: 'Sold, last 3 months', num: true, fmt: n0 },
    { key: 'on_hand', label: 'On shelf', num: true, fmt: n0 }, { key: 'in_transit', label: 'In transit', num: true, fmt: n0 }, { key: 'cover', label: 'Days of cover', num: true, fmt: cov },
    { key: 'bar', label: 'Stores: Safe · Risk · Overstock', render: bar, exportGet: barX }, { key: 'hs', label: 'Safe', num: true, fmt: n0 }, { key: 'hr', label: 'Risk', num: true, fmt: n0 }, { key: 'ho', label: 'Overstock', num: true, fmt: n0 },
    { key: 'short', label: 'Short by (units)', num: true, fmt: n0 }, { key: 'excess', label: 'Above 90 days (units)', num: true, fmt: n0 }, { key: 'send', label: 'Warehouse can send', num: true, fmt: n0 }];
  return <Modal title={<><span style={{ color: RC[role] }}>{role.toUpperCase()}</span> · all stores, options (style + colour)</>} onClose={onClose}>
    {!d ? <Loading s={s} /> : <>
      <p className="section-note">{RDEF[role]} Every style + colour that has this role in at least one store, added up over those stores. Sorted by December demand, highest first. <b>Click an option</b> for its SKUs. Safe / Risk / Overstock count <b>stores</b> (stock in one store cannot cover another): Risk = at risk in at least one store.</p>
      {dets.length > 1 && <div className="chips"><span className="sub" style={{ alignSelf: 'center' }}>Why:</span>{['All', ...dets].map(x => <span key={x} className={'chip' + (det === x ? ' on' : '')} onClick={() => { setDet(x); setOi(null); }}>{x} ({x === 'All' ? opts.length : opts.filter(o => grp(o.detail) === x).length})</span>)}</div>}
      <div className="chips"><span className="sub" style={{ alignSelf: 'center' }}>Health:</span>{['All', ...HN].map(x => <span key={x} className={'chip' + (hf === x ? ' on' : '')} onClick={() => { setHf(x); setOi(null); }}>{x === 'Safe' ? 'Safe everywhere' : x === 'All' ? 'All' : x + ' somewhere'} ({cnt(x)})</span>)}
        <span className={'chip' + (topOnly ? ' on' : '')} onClick={() => { setTop(!topOnly); setOi(null); }}>★ Top sellers only</span></div>
      <ContribTable key={`${role}|${det}|${hf}|${topOnly}`} columns={optCols} rows={rows} rowKey="key" selected={oi} onSelect={r => { setOi(r.n); setHide(h => ({ ...h, 2: false })); }} defaultSort={null} maxHeight={opt ? 250 : 430}
        totals={{ style: 'Total', sold3: sumk(rows, 'sold3'), fc: sumk(rows, 'fc'), stock: sumk(rows, 'stock'), hs: sumk(rows, 'hs'), hr: sumk(rows, 'hr'), ho: sumk(rows, 'ho'), short: sumk(rows, 'short'), excess: sumk(rows, 'excess'), send: sumk(rows, 'send') }} exportName={`all_stores_${role}_options`.replace(/\W+/g, '_')} />
      {opt && <>
      <Step n={2} open={!hide[2]} onToggle={() => tog(2)} onClose={() => setOi(null)}>SKUs of {opt.style} · {opt.colour} (all stores)</Step>
      {!hide[2] && <>
      <p className="section-note">{opt.desc || opt.type}. In {n0(opt.stores)} store(s){opt.top > 0 ? `, a top seller in ${n0(opt.top)}` : ''}. Sorted by December forecast, highest first.</p>
      <ContribTable key={opt.n} columns={skuCols} rows={skuRows} rowKey="key" defaultSort={null} maxHeight={360}
        totals={{ size: 'Total', fc: sumk(skuRows, 'fc'), sold3: sumk(skuRows, 'sold3'), on_hand: sumk(skuRows, 'on_hand'), in_transit: sumk(skuRows, 'in_transit'), hs: sumk(skuRows, 'hs'), hr: sumk(skuRows, 'hr'), ho: sumk(skuRows, 'ho'), short: sumk(skuRows, 'short'), excess: sumk(skuRows, 'excess'), send: sumk(skuRows, 'send') }} exportName={`all_stores_${opt.style}_${opt.colour}_skus`.replace(/\W+/g, '_')} />
      </>}
      </>}
    </>}
  </Modal>;
}
function AllStores({ idx, onOpen }) {
  const [role, setRole] = useState(null); const [hb, setHb] = useState(null);
  const [show, setShow] = useState({}); const tg = k => setShow(x => ({ ...x, [k]: !x[k] }));   // both tables start folded
  const stores = idx.stores;
  const net = useMemo(() => { const c = {}; idx.roles.forEach(ro => { const a = { options: 0, skus: 0, safe: 0, risk: 0, over: 0, demand: 0, stock: 0, short: 0, excess: 0, cov: 0 }; stores.forEach(s => { const x = s.cards[ro]; Object.keys(a).forEach(k => { if (k !== 'cov') a[k] += x[k] || 0; }); a.cov += (x.covered || 0) / 100 * (x.demand || 0); }); a.covered = a.demand > 0 ? 100 * a.cov / a.demand : null; c[ro] = a; }); return c; }, [idx]);
  const dem = idx.roles.reduce((t, r) => t + net[r].demand, 0);
  const cols = [{ key: 'store', label: 'Store' }, { key: 'options', label: 'Options', num: true, fmt: n0 }, { key: 'skus', label: 'SKUs', num: true, fmt: n0 },
    { key: 'bar', label: 'Safe · Risk · Overstock SKUs', render: (v, r) => <div style={{ minWidth: 150 }}><HealthBar safe={r.safe} risk={r.risk} over={r.over} height={9} /></div>, exportGet: r => `${r.safe} / ${r.risk} / ${r.over}` },
    { key: 'safe', label: 'Safe', num: true, fmt: n0 }, { key: 'risk', label: 'Risk', num: true, fmt: n0 }, { key: 'over', label: 'Overstock', num: true, fmt: n0 },
    { key: 'demand', label: 'December demand', num: true, fmt: n0 }, { key: 'covered', label: 'Demand covered by stock', num: true, fmt: v => v == null ? '–' : n0(v) + '%' }, { key: 'share', label: 'Share of store demand', num: true, fmt: v => v == null ? '' : n0(v) + '%' }];
  const mk = rl => stores.map(s => { const c = rl ? s.cards[rl] : { ...s.total, options: s.options }; return { id: s.id, store: s.store, options: c.options, skus: c.skus, safe: c.safe, risk: c.risk, over: c.over, demand: c.demand, covered: c.covered, share: rl && s.total.demand > 0 ? 100 * (c.demand || 0) / s.total.demand : null }; });
  const rows = mk(null), roleRows = role ? mk(role) : [];
  return (<div>
    <RoleCards cards={net} roles={idx.roles} sel={role} onSel={setRole} demand={dem} />
    <div className="foldrow">
      <div className="foldbar"><h2>Stores at a glance</h2><button className="mini" onClick={() => tg('s')}>{show.s ? 'Hide' : 'Show'}</button></div>
      <div className="foldbar"><h2>Network health by category, size and colour</h2><button className="mini" onClick={() => tg('h')}>{show.h ? 'Hide' : 'Show'}</button></div>
    </div>
    {show.s && <ContribTable key={'all'} columns={cols} rows={rows} rowKey="id" onSelect={r => onOpen(r.id, null)} defaultSort={{ key: 'demand', dir: 'desc' }} maxHeight={520} exportName={`all_stores_overview`.replace(/\W+/g, '_')}
      totals={{ store: 'Total', options: rows.reduce((t, r) => t + r.options, 0), skus: rows.reduce((t, r) => t + r.skus, 0), safe: rows.reduce((t, r) => t + r.safe, 0), risk: rows.reduce((t, r) => t + r.risk, 0), over: rows.reduce((t, r) => t + r.over, 0), demand: rows.reduce((t, r) => t + (r.demand || 0), 0) }} />}
    {role && <NetModal role={role} idx={idx} onClose={() => setRole(null)} />}
    {show.h && <div className="panel"><HealthByPanel hb={idx.network} known /></div>}
  </div>);
}

export default function Stores() {
  const s = useData('stores.json'); const p = useData('plan_params.json'); const ix = useData('sh_index.json');
  const [id, setId] = useState('all'); const [view, setView] = useState('roles'); const [openRole, setOpenRole] = useState(null);
  useEffect(() => { const q = new URLSearchParams(window.location.search); if (q.get('store') != null) setId(q.get('store') || 'all'); if (q.get('view')) setView(q.get('view')); }, []);
  const stores = useMemo(() => s.data ? toObjects(s.data).sort((a, b) => a.Store.localeCompare(b.Store)) : [], [s.data]);
  if (!s.data || !ix.data) return <Loading s={s.data ? ix : s} />;
  const store = stores.find(x => String(x.id) === String(id));
  const go = (v, r) => { setId(String(v)); setOpenRole(r || null); setView('roles'); history.replaceState(null, '', v === 'all' ? location.pathname : `?store=${v}`); };
  return (<div>
    <div className="topbar"><div><h1>TechnoSport · EBO network</h1><div className="sub">{store ? store.Store : `All ${stores.length} stores`}</div></div>
      <select value={store ? id : 'all'} onChange={e => go(e.target.value)} style={{ minWidth: 320, fontSize: 15, padding: '8px 10px' }}>
        <option value="all">All stores ({stores.length})</option>{stores.map(x => <option key={x.id} value={x.id}>{x.Store}</option>)}</select></div>
    {store && <div className="chips" style={{ margin: '6px 0 0' }}><span className={'chip' + (view === 'roles' ? ' on' : '')} onClick={() => setView('roles')}>Roles and health</span><span className={'chip' + (view === 'plan' ? ' on' : '')} onClick={() => setView('plan')}>Plan view: units to hold and add</span></div>}
    {!store ? <AllStores idx={ix.data} onOpen={go} />
      : view === 'plan' ? <StorePlan key={store.id} id={store.id} rules={p.data ? p.data.rules : []} />
      : <StoreRoles key={store.id} id={store.id} idx={ix.data} openRole={openRole} />}
  </div>);
}
