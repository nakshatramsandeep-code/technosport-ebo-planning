'use client';
import { useEffect, useState } from 'react';
const cache = {};
/** Load one precomputed JSON result file from /data. */
export function useData(path) {
  const [s, set] = useState({ data: cache[path] || null, error: null });
  useEffect(() => {
    if (cache[path]) { set({ data: cache[path], error: null }); return; }
    let ok = true;
    fetch(`/data/${path}`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(d => { cache[path] = d; ok && set({ data: d, error: null }); })
      .catch(e => ok && set({ data: null, error: String(e) }));
    return () => { ok = false; };
  }, [path]);
  return s;
}
export const toObjects = t => t.rows.map(r => { const o = {}; t.cols.forEach((c, i) => { o[c] = r[i]; }); return o; });
export function Loading({ s }) { return <div className="note">{s.error ? 'Could not load data: ' + s.error : 'Loading data...'}</div>; }

import { n0 as _n0, n2 as _n2 } from './format';
/** Build DataTable columns straight from a {cols,rows} table. */
export function autoCols(t, labels = {}, fmts = {}) {
  const first = t.rows[0] || [];
  return t.cols.map((c, i) => {
    const num = typeof first[i] === 'number';
    return { key: c, label: labels[c] || c.replace(/_/g, ' '), num, fmt: fmts[c] || (num ? (v => (v == null ? '' : Number.isInteger(v) ? _n0(v) : _n2(v))) : undefined) };
  });
}
