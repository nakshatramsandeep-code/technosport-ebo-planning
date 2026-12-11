'use client';
import { useMemo, useState } from 'react';
import writeXlsxFile from 'write-excel-file';
/**
 * Full table: search, click-to-sort, pagination, Excel export of ALL filtered rows.
 * columns: [{key,label,fmt?,num?,get?,render?}]  rows: array of objects.
 */
export default function DataTable({ columns, rows, pageSize = 25, initialSort, exportName = 'export', onRowClick, searchKeys, extra, empty = 'No rows' }) {
  const [q, setQ] = useState(''); const [page, setPage] = useState(0);
  const [sort, setSort] = useState(initialSort || null); const [ps, setPs] = useState(pageSize);
  const val = (r, c) => (c.get ? c.get(r) : r[c.key]);
  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase(); if (!s) return rows;
    const keys = searchKeys || columns.filter(c => !c.num).map(c => c.key);
    return rows.filter(r => keys.some(k => String(r[k] ?? '').toLowerCase().includes(s)));
  }, [rows, q, columns, searchKeys]);
  const sorted = useMemo(() => {
    if (!sort) return filtered; const c = columns.find(c => c.key === sort.key); if (!c) return filtered;
    const d = sort.dir === 'asc' ? 1 : -1;
    return [...filtered].sort((a, b) => { const x = val(a, c), y = val(b, c); if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1; return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) * d; });
  }, [filtered, sort, columns]);
  const pages = Math.max(1, Math.ceil(sorted.length / ps)); const p = Math.min(page, pages - 1);
  const view = sorted.slice(p * ps, p * ps + ps);
  const toggle = c => { setPage(0); setSort(s => s && s.key === c.key ? { key: c.key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key: c.key, dir: c.num ? 'desc' : 'asc' }); };
  const exportXlsx = async () => {
    const head = columns.map(c => ({ value: c.label, fontWeight: 'bold' }));
    const body = sorted.map(r => columns.map(c => { const v = val(r, c); return typeof v === 'number' ? { value: Number.isFinite(v) ? v : null, type: Number } : { value: v == null ? '' : String(v), type: String }; }));
    await writeXlsxFile([head, ...body], { fileName: `${exportName}.xlsx` });
  };
  return (
    <div>
      <div className="tools">
        <input placeholder="Search..." value={q} onChange={e => { setQ(e.target.value); setPage(0); }} style={{ minWidth: 220 }} />
        {extra}
        <span style={{ flex: 1 }} />
        <span style={{ color: 'var(--muted)' }}>{sorted.length.toLocaleString('en-IN')} rows</span>
        <button onClick={exportXlsx} disabled={!sorted.length}>Export Excel (all {sorted.length.toLocaleString('en-IN')} rows)</button>
      </div>
      <div className="tablewrap"><table><thead><tr>{columns.map(c => (
        <th key={c.key} className={c.num ? 'num' : ''} onClick={() => toggle(c)}>{c.label}{sort && sort.key === c.key ? (sort.dir === 'asc' ? ' ▲' : ' ▼') : ''}</th>))}</tr></thead>
        <tbody>{view.map((r, i) => (
          <tr key={i} className={onRowClick ? 'click' : ''} onClick={onRowClick ? () => onRowClick(r) : undefined}>
            {columns.map(c => { const v = val(r, c); return <td key={c.key} className={c.num ? 'num' : ''}>{c.render ? c.render(v, r) : c.fmt ? c.fmt(v) : v}</td>; })}</tr>))}
          {!view.length && <tr><td colSpan={columns.length} style={{ color: 'var(--muted)' }}>{empty}</td></tr>}</tbody></table></div>
      <div className="pager">
        <button onClick={() => setPage(0)} disabled={p === 0}>« First</button><button onClick={() => setPage(p - 1)} disabled={p === 0}>‹ Prev</button>
        <span>Page {p + 1} of {pages}</span>
        <button onClick={() => setPage(p + 1)} disabled={p >= pages - 1}>Next ›</button><button onClick={() => setPage(pages - 1)} disabled={p >= pages - 1}>Last »</button>
        <select value={ps} onChange={e => { setPs(+e.target.value); setPage(0); }}>{[10, 25, 50, 100, 250].map(n => <option key={n} value={n}>{n} per page</option>)}</select>
      </div>
    </div>
  );
}
