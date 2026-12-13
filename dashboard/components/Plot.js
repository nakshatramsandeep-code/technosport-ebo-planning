'use client';
import dynamic from 'next/dynamic';
import { useEffect, useState } from 'react';
const P = dynamic(() => import('./PlotInner'), { ssr: false, loading: () => <div className="note">Loading chart...</div> });
/** Thin wrapper: transparent background, recessive grid, one axis, theme-aware text colour. */
export default function Plot({ data, layout = {}, height = 320 }) {
  const [dark, setDark] = useState(false);
  useEffect(() => { const m = window.matchMedia('(prefers-color-scheme: dark)'); setDark(m.matches); const f = e => setDark(e.matches); m.addEventListener('change', f); return () => m.removeEventListener('change', f); }, []);
  const ink = '#171a2c', mute = '#6b7188', grid = '#e8ebf3';   // light theme only
  const lay = {
    height, margin: { l: 56, r: 16, t: 16, b: 44 }, paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: ink, size: 12 }, legend: { orientation: 'h', y: -0.22, font: { color: mute } }, hovermode: 'closest',
    xaxis: { gridcolor: grid, linecolor: grid, zerolinecolor: grid, tickfont: { color: mute }, automargin: true, ...(layout.xaxis || {}) },
    yaxis: { gridcolor: grid, linecolor: grid, zerolinecolor: grid, tickfont: { color: mute }, automargin: true, ...(layout.yaxis || {}) },
    ...layout, xaxis: { gridcolor: grid, linecolor: grid, zerolinecolor: grid, tickfont: { color: mute }, automargin: true, ...(layout.xaxis || {}) },
    yaxis: { gridcolor: grid, linecolor: grid, zerolinecolor: grid, tickfont: { color: mute }, automargin: true, ...(layout.yaxis || {}) },
  };
  return <P data={data} layout={lay} config={{ displayModeBar: false, responsive: true }} useResizeHandler style={{ width: '100%', height }} />;
}
