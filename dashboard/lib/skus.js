'use client';
import { useMemo } from 'react';
import { useData, toObjects } from './data';
/** SKU dimension table (category, style, colour, size, units, stock, warehouse) shared by all pages. */
export function useSkus() {
  const s = useData('skus.json');
  const v = useMemo(() => {
    if (!s.data) return null; const d = s.data;
    const items = toObjects(d).map((r, i) => ({ i, sku: r.SKU, cat: d.cats[r.cat], style: r.Style || '(none)', colour: r.Colour || '(none)', size: r.Size || '(none)', u3: r.u3, u19: r.u19, on_hand: r.on_hand, transit: r.transit, wh: r.wh, cls: r.cls >= 0 ? d.classes[r.cls] : '' }));
    return { cats: d.cats, classes: d.classes, items };
  }, [s.data]);
  return { ...s, v };
}
export const STATUS = ['Empty', 'Low', 'OK', 'Extra', 'No sale', 'Not stocked yet'];
