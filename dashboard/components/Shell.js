'use client';
export default function Shell({ children }) {
  return (
    <div className="main">
      <div className="banner"><span>Sales data end: <b>Oct 2026</b></span><span>Stock as of: <b>27 Nov 2026</b></span><span>Restock window: <b>1–21 Dec 2026</b></span>
        <span><b>Forecasts are estimates</b>, not facts</span><span>Units only (no price data)</span></div>
      <div className="page">{children}</div>
    </div>
  );
}
