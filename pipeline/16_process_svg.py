"""Phase 6e: current-state replenishment process map (SVG). Blue solid = evidenced by a data file. Orange dashed = ASSUMPTION (no interview evidence). Red dashed = known gap (no record exists)."""
import shutil, html
W,H=1240,720
st={'ev':('#e8f1fc','#257de0',''),'as':('#fff1e6','#e0701f','6 4'),'gap':('#fdecec','#dc3c3d','6 4')}
out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI, Arial, sans-serif">',
'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#555"/></marker></defs>',
f'<rect width="{W}" height="{H}" fill="#ffffff"/>','<text x="30" y="36" font-size="22" font-weight="700" fill="#191919">TechnoSport EBO network: current-state replenishment process (as far as the data shows)</text>',
'<text x="30" y="58" font-size="13" fill="#666">No interview or process documents were available. Only what the data files prove is drawn as evidence; everything else is an assumption to confirm.</text>']
def box(x,y,w,h,title,sub,kind):
    f,s,d=st[kind]; da=f' stroke-dasharray="{d}"' if d else ''
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{f}" stroke="{s}" stroke-width="2"{da}/>')
    out.append(f'<text x="{x+w/2}" y="{y+24}" font-size="14" font-weight="700" text-anchor="middle" fill="#191919">'+''.join(f'<tspan x="{x+w/2}" dy="{0 if i==0 else 17}">{html.escape(t)}</tspan>' for i,t in enumerate(title))+'</text>')
    n=len(title); out.append(f'<text x="{x+w/2}" y="{y+24+17*(n-1)+22}" font-size="12" text-anchor="middle" fill="#444">'+''.join(f'<tspan x="{x+w/2}" dy="{0 if i==0 else 15}">{html.escape(t)}</tspan>' for i,t in enumerate(sub))+'</text>')
def elbow(pts):
    out.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+'" fill="none" stroke="#555" stroke-width="2" marker-end="url(#a)"/>')
def arrow(x1,y1,x2,y2,dash=False,label=None,lx=None,ly=None):
    d=' stroke-dasharray="5 4"' if dash else ''
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#555" stroke-width="2"{d} marker-end="url(#a)"/>')
    if label: out.append(f'<text x="{lx}" y="{ly}" font-size="12" fill="#555" text-anchor="middle">{html.escape(label)}</text>')
bw,bh=210,92
# Row 1: selling and the data it leaves behind
y1=100
box(30,y1,bw,bh,['Customer buys at','the store'],['Evidenced: 2.2M bill lines','Apr 2025 to Oct 2026'],'ev')
box(310,y1,bw,bh,['Bill raised at the','store till'],['Bill file: date, store, SKU,','units (no price used)'],'ev')
box(590,y1,bw,bh,['Monthly sales per','store and SKU'],['The master workbook','(the one sales source)'],'ev')
box(870,y1,340,bh,['Planning view (this project)'],['Diagnosis, forecast, restock list','Built from sales + stock + warehouse'],'ev')
arrow(240,y1+46,310,y1+46); arrow(520,y1+46,590,y1+46); arrow(800,y1+46,870,y1+46)
# Row 2: stock
y2=250
box(310,y2,bw,bh,['Stock in stores','and in transit'],['Stock file, 27 Nov 2026:','statuses Store and Transit'],'ev')
box(590,y2,bw,bh,['Warehouse stock'],['Bagalur (EBO pool), Bhiwandi,','GGN, Kolkata. Warehouse sheet:','Total, Allocated, Available'],'ev')
elbow([(415,y2),(415,222),(930,222),(930,y1+bh)]); elbow([(695,y2),(695,236),(1100,236),(1100,y1+bh)])
# Row 3: decision chain (all assumed)
y3=420; bh3=118; bx=[30,280,530,780,1030]; w3=190
box(bx[0],y3,w3,bh3,['Someone reviews','stock and sales'],['ASSUMED: who and how often','is unknown'],'as')
box(bx[1],y3,w3+10,bh3,['Decides what to send','and how much'],['ASSUMED: the rule is unknown.','Our "current rule" is a baseline,','not a confirmed company rule'],'as')
box(bx[2],y3,w3+10,bh3,['Warehouse picks','and dispatches'],['ASSUMED order of pools.','Stock levels are evidenced','(Available vs Allocated)'],'as')
box(bx[3],y3,w3,bh3,['Goods in transit'],['Status exists in stock file.','Days in transit: unknown'],'as')
box(bx[4],y3,w3,bh3,['Store receives and','puts on shelf'],['ASSUMED: delay unknown.','No delivery dates exist'],'as')
for i in range(4): arrow(bx[i]+w3+(10 if i in(1,2) else 0),y3+59,bx[i+1],y3+59)
arrow(380,y2+bh,160,y3,True); arrow(650,y2+bh,610,y3,True)
# Row 4: the gap
y4=612
box(30,y4,420,88,['Customer asks, item not available,','leaves or buys something else'],['GAP: no record exists. Stock-outs hide demand,','so recorded sales understate true demand'],'gap')
arrow(240,y4,140,y3+bh3,True,'invisible to planners',100,y4-12)
box(520,y4,690,88,['Also missing from every file (per the case brief)'],['Prices, deliveries and receipt dates, store opening dates,','stock history, lost sales. So: units only, and "first sale" stands in for opening.'],'gap')
# legend
lx=770
out.append(f'<text x="30" y="210" font-size="12" fill="#666">Legend</text>')
for i,(k,t) in enumerate([('ev','Evidenced by a data file'),('as','Assumption: no interview evidence'),('gap','Known gap: no record exists')]):
    f,s,d=st[k]; da=f' stroke-dasharray="{d}"' if d else ''; yy=246+i*30
    out.append(f'<rect x="30" y="{yy-14}" width="34" height="20" rx="4" fill="{f}" stroke="{s}" stroke-width="2"{da}/><text x="74" y="{yy+1}" font-size="13" fill="#191919">{t}</text>')
out.append('</svg>'); svg='\n'.join(out)
open('outputs/phase6/PROCESS_CURRENT_STATE.svg','w',encoding='utf-8').write(svg); shutil.copy('outputs/phase6/PROCESS_CURRENT_STATE.svg','dashboard/public/files/PROCESS_CURRENT_STATE.svg'); print('svg written')
