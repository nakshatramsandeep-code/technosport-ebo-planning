'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
const NAV = [['/', 'Overview'], ['/category/', 'Category'], ['/stores/', 'Stores'], ['/forecast/', 'Demand forecast'], ['/heroes/', 'Heroes'], ['/sizes/', 'Sizes'], ['/restock/', 'Restock'], ['/model/', 'Model results'], ['/notes/', 'Notes & assumptions'], ['/extras/', 'Case extras'], ['/glossary/', 'Glossary']];
export default function Shell({ children }) {
  const p = usePathname();
  return (
    <div className="shell">
      <nav className="side"><div className="brand">TechnoSport<small>EBO supply &amp; demand planning (prototype)</small></div>
        {NAV.map(([h, l]) => <Link key={h} href={h} className={(h === '/' ? p === '/' : p.startsWith(h)) ? 'on' : ''}>{l}</Link>)}</nav>
      <div className="main">
        <div className="banner"><span>Sales data end: <b>Oct 2026</b></span><span>Stock as of: <b>27 Nov 2026</b></span><span>Restock window: <b>1–21 Dec 2026</b></span>
          <span><b>Forecasts are estimates</b>, not facts</span><span>Units only (no price data)</span></div>
        <div className="page">{children}</div>
      </div>
    </div>
  );
}
