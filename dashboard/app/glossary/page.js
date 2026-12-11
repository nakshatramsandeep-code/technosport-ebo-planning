'use client';
import { useMemo, useState } from 'react';
import { useData, Loading } from '../../lib/data';
export default function Glossary() {
  const s = useData('glossary.json'); const [q, setQ] = useState(''); const [g, setG] = useState('');
  const list = useMemo(() => { if (!s.data) return []; const t = q.trim().toLowerCase(); return s.data.entries.filter(e => (!g || e.group === g) && (!t || (e.term + ' ' + e.meaning + ' ' + e.context).toLowerCase().includes(t))); }, [s.data, q, g]);
  if (!s.data) return <Loading s={s} />;
  const groups = s.data.groups.filter(x => list.some(e => e.group === x));
  return (<div>
    <h1>Glossary</h1>
    <p className="sub">Every term used in the reports and on this dashboard, in plain words, with what it means <b>in this project</b>. Search by word or pick a group.</p>
    <div className="tools"><input placeholder="Search terms..." value={q} onChange={e => setQ(e.target.value)} style={{ minWidth: 260 }} />
      <select value={g} onChange={e => setG(e.target.value)}><option value="">All groups</option>{s.data.groups.map(x => <option key={x}>{x}</option>)}</select>
      <span style={{ color: 'var(--muted)' }}>{list.length} of {s.data.entries.length} terms</span></div>
    {groups.map(gr => (<div key={gr}><h2>{gr}</h2>
      <div className="grid" style={{ gap: 8 }}>{list.filter(e => e.group === gr).map(e => (
        <div className="card" key={e.term}><div style={{ fontWeight: 700 }}>{e.term}</div><div style={{ margin: '4px 0' }}>{e.meaning}</div><div style={{ color: 'var(--muted)', fontSize: 13 }}><b>In this project:</b> {e.context}</div></div>))}</div></div>))}
    {!list.length && <div className="note">No term matches your search.</div>}
  </div>);
}
