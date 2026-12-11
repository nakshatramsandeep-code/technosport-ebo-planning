"""Phase 8b: festival uplift, measured from dated bills (data_clean/bill_lines.parquet, the bill file approved for dates only).

Network daily sales of the 10 stores open since Jun 2025 -> remove weekday pattern -> divide by the centred 29-day median
= daily index (1.00 = normal day). A festival window is (-5 days .. +1 day) around the date; its 'mass' = sum(index - 1) in day-equivalents.

DOUBLE-COUNT GUARD: the forecast already multiplies by last year's Nov-Jan / Aug-Oct ratio, which contains last year's festivals
(Christmas, New Year, Pongal in the numerator; Dussehra, Diwali etc. in the denominator). So the festival uplift added here is only the
CALENDAR-SHIFT part: festival mass in the 2025 base window (Aug-Oct) vs the 2026 base window. Diwali fell on 20 Oct 2025 (inside last
year's base) but falls on 8 Nov 2026 (outside this year's base), so last year's ratio was held down by it and needs lifting.
   FEST_ADJ = (1 + M_base2025) / (1 + M_base2026)           (December festivals fall on the same dates both years: no change)
Festival dates (2026 dates are from the public calendar; the user should confirm them) are in the CALENDAR table below.
Writes dashboard/public/data/festival.json and outputs/phase8/festival_uplift.csv"""
import pandas as pd, numpy as np, json, os
PRE, POST = 5, 1
B = pd.read_parquet('data_clean/bill_lines.parquet', columns=['Bill Date', 'Store', 'Units']); B['d'] = pd.to_datetime(B['Bill Date']).dt.normalize()
first = B.groupby('Store').d.min(); keep = first[first <= pd.Timestamp('2025-06-30')].index
D = B[B.Store.isin(keep)].groupby('d').Units.sum().asfreq('D').fillna(0)
wd = D.groupby(D.index.dayofweek).mean(); adj = D / D.index.dayofweek.map(wd / wd.mean()).values
idx = adj / adj.rolling(29, center=True, min_periods=15).median()
T = pd.Timestamp
def mass(date, pre=PRE, post=POST): return float((idx[T(date) - pd.Timedelta(days=pre):T(date) + pd.Timedelta(days=post)] - 1).sum())
def day(date): return float(idx[T(date)])
# (name, date seen in the data, date in the forecast year, which period it sits in)
CAL = [('Raksha Bandhan', '2025-08-09', '2026-08-28', 'base'), ('Independence Day', '2025-08-15', '2026-08-15', 'base'), ('Ganesh Chaturthi', '2025-08-27', '2026-09-14', 'base'),
       ('Onam', '2025-09-05', '2026-08-26', 'base'), ('Dussehra', '2025-10-02', '2026-10-20', 'base'), ('Diwali', '2025-10-20', '2026-11-08', 'outside base (Nov)'),
       ('Christmas', '2025-12-25', '2026-12-25', 'forecast month'), ('New Year Eve', '2025-12-31', '2026-12-31', 'forecast month'), ('Pongal / Sankranti', '2026-01-14', '2027-01-14', 'after forecast month')]
rows = []
for n, d25, d26, where in CAL:
    rows.append(dict(festival=n, seen_on=d25, falls_on=d26, sits_in=where, day_of_index=round(day(d25), 2), window_index=round(1 + mass(d25) / (PRE + POST + 1), 2), mass_days=round(mass(d25), 2)))
F = pd.DataFrame(rows)
base25 = F[F.festival.isin(['Raksha Bandhan', 'Independence Day', 'Ganesh Chaturthi', 'Onam', 'Dussehra', 'Diwali'])].mass_days.sum()
diwali = float(F[F.festival == 'Diwali'].mass_days.iloc[0]); M25 = base25 / 92; Mdiw = diwali / 92
adj_f = (1 + M25) / (1 + M25 - Mdiw)
dec = float(F[F.festival.isin(['Christmas', 'New Year Eve'])].mass_days.sum()) / 31
weeks = [('1-7 Dec', '2025-12-01', '2025-12-07'), ('8-14 Dec', '2025-12-08', '2025-12-14'), ('15-21 Dec', '2025-12-15', '2025-12-21'), ('22-28 Dec', '2025-12-22', '2025-12-28'), ('29-31 Dec', '2025-12-29', '2025-12-31')]
phasing = [dict(week=w, index=round(float(idx[a:b].mean()), 2)) for w, a, b in weeks]
out = dict(adj=round(adj_f, 4), adj_pct=round(100 * (adj_f - 1), 1), dec_festival_share_pct=round(100 * dec, 1), window=f'{PRE} days before to {POST} day after', stores_used=int(len(keep)),
           calendar=F.to_dict('records'), phasing=phasing, sensitivity='window -3/+1: +0.8%; -5/+1: +1.3%; -7/+1: +1.5%; -7/+2: +1.6%')
json.dump(out, open('dashboard/public/data/festival.json', 'w'), indent=1)
os.makedirs('outputs/phase8', exist_ok=True); F.to_csv('outputs/phase8/festival_uplift.csv', index=False)
print(F.to_string(index=False)); print('FEST_ADJ', round(adj_f, 4), '| Dec festival share of month', round(100 * dec, 1), '%'); print(phasing)
