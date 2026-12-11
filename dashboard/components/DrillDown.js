'use client';
import { useMemo, useState } from 'react';
import DataTable from './DataTable';
import { n0, pct } from '../lib/format';
const LEVELS = [['cat', 'Category'], ['style', 'Style'], ['colour', 'Colour'], ['size', 'Size'], ['sku', 'SKU']];
/**
 * Drill-down Category > Style > Colour > Size > SKU. Click a row to go one level deeper.
 * items: [{cat,style,colour,size,sku,...numbers}]  metrics: [{key,label}] (summed). primary = key used for share of parent.
 */
export default function DrillDown({ items, metrics, primary, exportName = 'drilldown', title }) {
  const [path, setPath] = useState([]);
  const depth = path.length; const [lk, ln] = LEVELS[Math.min(depth, 4)];
  const scoped = useMemo(() => items.filter(it => path.every((v, i) => it[LEVELS[i][0]] === v)), [items, path]);
  const rows = useMemo(() => {
    const m = new Map();
    for (const it of scoped) { const k = it[lk]; let r = m.get(k); if (!r) { r = { name: k }; metrics.forEach(x => { r[x.key] = 0; }); r._n = 0; m.set(k, r); } metrics.forEach(x => { r[x.key] += it[x.key] || 0; }); r._n++; }
    const tot = [...m.values()].reduce((s, r) => s + r[primary], 0);
    const grand = items.reduce((s, r) => s + (r[primary] || 0), 0);
    return [...m.values()].map(r => ({ ...r, share_parent: tot ? r[primary] / tot * 100 : 0, share_all: grand ? r[primary] / grand * 100 : 0 }));
  }, [scoped, lk, metrics, primary, items]);
  const cols = [
    { key: 'name', label: ln },
    ...metrics.map(m => ({ key: m.key, label: m.label, num: true, fmt: n0 })),
    { key: 'share_parent', label: depth ? `% of ${LEVELS[depth - 1][1]}` : '% of total', num: true, fmt: pct },
    ...(depth > 1 ? [{ key: 'share_all', label: '% of all', num: true, fmt: pct }] : []),
    { key: '_n', label: depth < 4 ? 'SKUs' : '', num: true, fmt: v => (depth < 4 ? n0(v) : '') },
  ];
  return (
    <div>
      {title && <h3>{title}</h3>}
      <div className="crumbs"><a onClick={() => setPath([])}>All</a>{path.map((p, i) => <span key={i}> › <a onClick={() => setPath(path.slice(0, i + 1))}>{p}</a></span>)}
        <span> — showing {ln.toLowerCase()} level{depth < 4 ? ' (click a row to go deeper)' : ''}</span></div>
      <DataTable key={path.join('|')} columns={cols} rows={rows} initialSort={{ key: primary, dir: 'desc' }} exportName={`${exportName}_${path.join('_') || 'all'}`}
        onRowClick={depth < 4 ? r => setPath([...path, r.name]) : undefined} searchKeys={['name']} />
    </div>
  );
}
