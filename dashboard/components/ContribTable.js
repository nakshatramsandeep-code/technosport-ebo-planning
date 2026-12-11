'use client';
import { useMemo, useState } from 'react';
import writeXlsxFile from 'write-excel-file';
/** Clean table for the store drill-down: click a header to sort, click a row to select it, % columns draw a small bar. */
export default function ContribTable({ columns, rows, rowKey, selected, onSelect, defaultSort, totals, exportName, maxHeight = 460 }) {
  const [sort, setSort] = useState(defaultSort || null);
  const val = (r, c) => (c.get ? c.get(r) : r[c.key]);
  const sorted = useMemo(() => {
    if (!sort) return rows; const c = columns.find(c => c.key === sort.key); if (!c) return rows; const d = sort.dir === 'asc' ? 1 : -1;
    return [...rows].sort((a, b) => { const x = val(a, c), y = val(b, c); if (x == null) return 1; if (y == null) return -1; return (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) * d; });
  }, [rows, sort, columns]);
  const toggle = c => setSort(s => s && s.key === c.key ? { key: c.key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key: c.key, dir: c.num ? 'desc' : 'asc' });
  const exportXlsx = async () => {
    const head = columns.map(c => ({ value: c.label, fontWeight: 'bold' }));
    const body = sorted.map(r => columns.map(c => { const v = c.exportGet ? c.exportGet(r) : val(r, c); return typeof v === 'number' ? { value: Number.isFinite(v) ? v : null, type: Number } : { value: v == null ? '' : String(v), type: String }; }));
    await writeXlsxFile([head, ...body], { fileName: `${exportName || 'table'}.xlsx` });
  };
  return (
    <div>
      <div className="tablewrap" style={{ maxHeight }}><table><thead><tr>{columns.map(c => <th key={c.key} className={c.num ? 'num' : ''} onClick={() => toggle(c)} title="Click to sort">{c.label}{sort && sort.key === c.key ? (sort.dir === 'asc' ? ' ▲' : ' ▼') : ''}</th>)}</tr></thead>
        <tbody>{sorted.map(r => (
          <tr key={r[rowKey]} className={(onSelect ? 'click ' : '') + (selected === r[rowKey] ? 'sel' : '')} onClick={onSelect ? () => onSelect(r) : undefined}>
            {columns.map(c => { const v = val(r, c); return <td key={c.key} className={c.num ? 'num' : ''}>{c.bar ? <span className="barcell"><span className="bar"><i style={{ width: Math.min(100, Math.max(0, v || 0)) + '%' }} /></span><span>{c.fmt ? c.fmt(v) : v}</span></span> : c.render ? c.render(v, r) : c.fmt ? c.fmt(v) : v}</td>; })}</tr>))}
          {!sorted.length && <tr><td colSpan={columns.length} style={{ color: 'var(--muted)' }}>Nothing to show</td></tr>}</tbody>
        {totals && <tfoot><tr>{columns.map(c => <td key={c.key} className={(c.num ? 'num ' : '') + 'tot'}>{totals[c.key] != null ? (c.fmt ? c.fmt(totals[c.key]) : totals[c.key]) : ''}</td>)}</tr></tfoot>}</table></div>
      {exportName && <div className="pager"><button onClick={exportXlsx} disabled={!sorted.length}>Download this table (Excel)</button></div>}
    </div>
  );
}
