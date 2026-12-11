'use client';
import { useMemo, useState } from 'react';
import { marked } from 'marked';
import { useData, Loading } from '../../lib/data';
const TABS = [['assumptions', 'Assumptions & limits'], ['phase1', 'Phase 1: data audit'], ['decisions', 'Decision log'], ['phase2', 'Phase 2: diagnosis'], ['phase3', 'Phase 3: forecasting'], ['phase4', 'Phase 4: restock']];
const ASSUMPTIONS = `
## What this dashboard is
A prototype. Python computes everything; this site only displays precomputed result files (no upload, no database). **Sales data end Oct 2026. Stock is the 27 Nov 2026 snapshot. Forecasts are estimates, not facts.** All figures are in units; there is no price data.

## Key assumptions (please challenge them)
- **One sales source:** the EBO SKU × Store × Month master (approved). The bill-level file is used for dates only (store first-sale date, "first 3 weeks" target).
- **Store opening = first sale** (a proxy; there are no opening dates). Stores observed 3 months or fewer are "new", 4–9 "growing", 10+ "established".
- **Recorded sales are not true demand.** Stock-outs hide demand; there is no lost-sales log yet.
- **Restock window = 1–21 December 2026** (3 weeks, confirmed). Stock in transit is assumed to arrive and be sold; the 27–30 Nov days are not modelled.
- **Keep** = pieces that each still have at least a 20% chance of selling in the window (a proposal; the curve is on Model results).
- **Season numbers** come from one winter (Dec 2025) and about 16 stores open the whole period. Thin categories use 1.0.
- **Warehouses:** all four may be used. The Bagalur list is cut at exactly 10,000 rows, so supply is a minimum and the unmet need is a maximum. About 264k warehouse units match no selling SKU and cannot be forecast.
- **No distance or freight data:** stock is taken from Bagalur first, then the shared pools.
- **Store mapping:** 86 stores are used. TSPL-TUP's stock mapping (to TSPL TIRUPPUR) is unconfirmed and flagged. TSPL-EMALL-EBO and TSPL DHAVANGIRI EBO have no stock match and are excluded (not assumed closed).
- **Item-level forecast error is high** (WAPE about 110–120%). Use item forecasts to rank and split stock, not as exact numbers.

## Not built yet (future work)
Live uploads with object storage and a worker, a database, an AI explanation layer, a festival calendar, store-level weather and region. A lost-sales log, KPI sheet, pilot plan and process map come in Phase 6.

## Before sharing this site
This is real company data (stores, SKUs, volumes). Decide whether it may be public, or whether it needs a password, store renaming or aggregation first.
`;
export default function Notes() {
  const s = useData('notes.json'); const [tab, setTab] = useState('assumptions');
  const html = useMemo(() => { const md = tab === 'assumptions' ? ASSUMPTIONS : s.data ? s.data[tab] : ''; return marked.parse(md || '', { gfm: true }); }, [tab, s.data]);
  if (!s.data) return <Loading s={s} />;
  return (<div>
    <h1>Notes &amp; assumptions</h1>
    <p className="sub">What is verified, what is assumed, and the full phase reports and decision log behind the numbers.</p>
    <div className="tools">{TABS.map(([k, l]) => <button key={k} className={tab === k ? 'primary' : ''} onClick={() => setTab(k)}>{l}</button>)}</div>
    <div className="doc" dangerouslySetInnerHTML={{ __html: html }} />
  </div>);
}
