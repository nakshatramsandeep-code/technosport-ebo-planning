'use client';
import { useMemo, useState } from 'react';
import { marked } from 'marked';
import DataTable from '../../components/DataTable';
import { useData, Loading, toObjects, autoCols } from '../../lib/data';
const TABS = [['report', 'Summary'], ['lost', 'Lost-sales log'], ['kpi', 'KPIs & rules'], ['pilot', 'Pilot plan'], ['process', 'Current-state process']];
export default function Extras() {
  const s = useData('extras.json'); const [tab, setTab] = useState('report');
  const html = useMemo(() => s.data ? marked.parse(s.data.docs[tab] || '', { gfm: true }) : '', [s.data, tab]);
  if (!s.data) return <Loading s={s} />;
  const kcols = autoCols(s.data.kpis, { 'Proposed target (a PROPOSAL, not a fact)': 'Proposed target (proposal)' });
  return (<div>
    <h1>Case extras</h1>
    <p className="sub">Lost-sales capture, replenishment rules and KPIs, a pilot plan and the current-state process. <b>Targets, rules and pilot design are proposals</b>, and the process map marks every assumption because there is no interview evidence.</p>
    <div className="card"><h3>Downloads</h3>
      <div className="tools"><a href="/files/LOST_SALES_LOG_TEMPLATE.xlsx" download><button>Lost-sales log template (.xlsx)</button></a><a href="/files/KPI_SHEET.xlsx" download><button>KPI sheet (.xlsx)</button></a><a href="/files/PROCESS_CURRENT_STATE.svg" target="_blank" rel="noreferrer"><button>Process map (.svg)</button></a></div></div>
    <h2>Current-state process map</h2>
    <div className="card" style={{ overflow: 'auto' }}><img src="/files/PROCESS_CURRENT_STATE.svg" alt="Current-state replenishment process: evidenced steps, assumed steps and known gaps" style={{ width: '100%', minWidth: 900, background: '#fff', borderRadius: 8 }} /></div>
    <h2>KPI sheet (baselines measured; targets proposed)</h2>
    <DataTable columns={kcols} rows={toObjects(s.data.kpis)} pageSize={10} exportName="kpi_sheet" />
    <h2>Pilot: matched store pairs</h2>
    <p className="sub">Within each pair the test store was drawn at random. Units and shares are Aug–Oct 2026 and 27 Nov stock; need, send and unmet are from the December plan.</p>
    <DataTable columns={autoCols(s.data.pairs, { pair: 'Pair', units_3m: 'Units Aug–Oct', empty_pct: 'Empty %', broken_sizes_pct: 'Broken-size %', no_sale_stock_pct: 'No-sale stock %', on_hand: 'On shelf', units_need: 'Dec need', units_send: 'Dec send', unmet: 'Unmet', months_observed: 'Months observed' })} rows={toObjects(s.data.pairs)} pageSize={12} exportName="pilot_pairs" />
    <h2>Documents</h2>
    <div className="tools">{TABS.map(([k, l]) => <button key={k} className={tab === k ? 'primary' : ''} onClick={() => setTab(k)}>{l}</button>)}</div>
    <div className="doc" dangerouslySetInnerHTML={{ __html: html }} />
  </div>);
}
