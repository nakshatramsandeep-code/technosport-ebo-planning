export const n0 = v => (v == null || Number.isNaN(v)) ? '' : Math.round(v).toLocaleString('en-IN');
export const n1 = v => (v == null || Number.isNaN(v)) ? '' : Number(v).toLocaleString('en-IN', { maximumFractionDigits: 1, minimumFractionDigits: 1 });
export const n2 = v => (v == null || Number.isNaN(v)) ? '' : Number(v).toLocaleString('en-IN', { maximumFractionDigits: 2, minimumFractionDigits: 2 });
export const pct = v => (v == null || Number.isNaN(v)) ? '' : n1(v) + '%';
export const pct1 = v => (v == null || Number.isNaN(v)) ? '' : n1(v * 100) + '%';
// Validated categorical order (blue, orange, aqua ...) and the fixed status colours
export const C = { blue: '#257de0', orange: '#f47230', aqua: '#00b894', yellow: '#f2a600', violet: '#6a4ce2', grey: '#9c9c9c', lgrey: '#cfd3d8' };
export const STATUS_COLOR = { Empty: '#dc3c3d', Low: '#f18a59', OK: '#0aac23', Extra: '#257de0', 'No sale': '#9c9c9c', 'Not stocked yet': '#cfd3d8' };
export const CLASS_COLOR = { Hero: C.blue, 'Potential hero': C.orange, Slow: C.aqua, Regular: C.grey, 'Not enough volume': C.lgrey };
