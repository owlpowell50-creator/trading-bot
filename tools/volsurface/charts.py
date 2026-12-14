"""Charts for the surface, standard library only: static SVG for the vault notes (Obsidian renders them), and one
self-contained HTML page with the 3D surface you can drag to rotate, plus hover values. No script from a CDN.

Colours: the reference palette of the dataviz method (categorical slot 1 blue #257de0, slot 2 orange #f47230 for
SPY / QQQ; tenors on one blue ramp, light = short, dark = long). Text in text inks, never series colour.
"""
from __future__ import annotations

import html
import json
import math
from typing import List

SERIES = {"SPY": "#257de0", "QQQ": "#f47230"}
RAMP = ["#b7d4f5", "#8dbbee", "#5f9fe6", "#257de0", "#1a64b8", "#124a8a", "#0b335f"]   # light -> dark blue
TXT, TXT2, GRID, SURF = "#191919", "#666666", "#e5e5e5", "#ffffff"


def _e(s) -> str:
    return html.escape(str(s))


def _axis_ticks(lo, hi, n=5):
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=raw)
    t = math.floor(lo / step) * step
    out = []
    while t <= hi + 1e-12:
        out.append(round(t, 10))
        t += step
    return out


def _frame(w, h, title, xlab, ylab, xt, yt, sx, sy, m, fmt=None):
    fmt = fmt or (lambda v: f"{v * 100:.0f}%")
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="12">',
         f'<rect width="{w}" height="{h}" fill="{SURF}"/>',
         f'<text x="{m[3]}" y="20" font-size="14" font-weight="600" fill="{TXT}">{_e(title)}</text>']
    for v in yt:
        y = sy(v)
        p.append(f'<line x1="{m[3]}" x2="{w - m[1]}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/>')
        p.append(f'<text x="{m[3] - 6}" y="{y + 4:.1f}" text-anchor="end" fill="{TXT2}">{_e(fmt(v))}</text>')
    for v, lab in xt:
        x = sx(v)
        p.append(f'<text x="{x:.1f}" y="{h - m[2] + 16}" text-anchor="middle" fill="{TXT2}">{_e(lab)}</text>')
    p.append(f'<text x="{(m[3] + w - m[1]) / 2}" y="{h - 6}" text-anchor="middle" fill="{TXT2}">{_e(xlab)}</text>')
    p.append(f'<text x="12" y="{(m[0] + h - m[2]) / 2}" transform="rotate(-90 12 {(m[0] + h - m[2]) / 2})" '
             f'text-anchor="middle" fill="{TXT2}">{_e(ylab)}</text>')
    return p


def skew_svg(s: dict, max_lines: int = 6, w: int = 720, h: int = 380) -> str:
    """IV against strike (as % of the forward) for up to max_lines expiries spread over the term."""
    ex = [x for x in s["expiries"] if x["points"] >= 5]
    if not ex:
        return ""
    pick = sorted({ex[round(i * (len(ex) - 1) / max(1, max_lines - 1))]["expiry"] for i in range(min(max_lines, len(ex)))})
    pts = [p for p in s["points"] if p["expiry"] in pick and -0.35 <= p["k"] <= 0.25]
    if not pts:
        return ""
    m = (34, 120, 40, 56)
    xs = [math.exp(p["k"]) * 100 for p in pts]
    lo, hi = min(xs), max(xs)
    ylo, yhi = 0.0, max(p["iv"] for p in pts) * 1.08
    sx = lambda v: m[3] + (v - lo) / (hi - lo or 1) * (w - m[1] - m[3])
    sy = lambda v: h - m[2] - (v - ylo) / (yhi - ylo or 1) * (h - m[0] - m[2])
    xt = [(v, f"{v:.0f}%") for v in _axis_ticks(lo, hi, 6)]
    p = _frame(w, h, f"{s['underlying']} skew {s['date']}: implied vol by strike", "strike as % of the forward",
               "implied vol", xt, _axis_ticks(ylo, yhi, 5), sx, sy, m)
    x100 = sx(100)
    p.append(f'<line x1="{x100:.1f}" x2="{x100:.1f}" y1="{m[0]}" y2="{h - m[2]}" stroke="{TXT2}" stroke-dasharray="3 3"/>')
    ly = []
    for i, e in enumerate(pick):
        col = RAMP[min(len(RAMP) - 1, round(i * (len(RAMP) - 1) / max(1, len(pick) - 1)))]
        q = sorted((x for x in pts if x["expiry"] == e), key=lambda x: x["k"])
        d = " ".join(f"{'M' if j == 0 else 'L'}{sx(math.exp(x['k']) * 100):.1f},{sy(x['iv']):.1f}" for j, x in enumerate(q))
        days = q[0]["days"]
        p.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2"><title>{_e(e)} ({days} days)</title></path>')
        ly.append((sy(q[-1]["iv"]), f"{days}d", col))
    ly.sort()
    last = -99
    for y, lab, col in ly:          # end labels, nudged apart
        y = max(y, last + 14)
        last = y
        p.append(f'<rect x="{w - m[1] + 8}" y="{y - 5:.1f}" width="10" height="3" fill="{col}"/>')
        p.append(f'<text x="{w - m[1] + 22}" y="{y + 4:.1f}" fill="{TXT}">{lab}</text>')
    p.append("</svg>")
    return "\n".join(p)


def term_svg(surfaces: List[dict], w: int = 720, h: int = 340) -> str:
    """ATM implied vol by days to expiry, one line per underlying."""
    ser = [(s["underlying"], [(x["days"], x["atm_iv"]) for x in s["term_structure"]]) for s in surfaces if s["term_structure"]]
    if not ser:
        return ""
    m = (34, 70, 40, 56)
    allx = [math.log(d) for _, v in ser for d, _ in v]
    ally = [iv for _, v in ser for _, iv in v]
    lo, hi = min(allx), max(allx)
    ylo, yhi = 0.0, max(ally) * 1.1
    sx = lambda v: m[3] + (v - lo) / (hi - lo or 1) * (w - m[1] - m[3])
    sy = lambda v: h - m[2] - (v - ylo) / (yhi - ylo or 1) * (h - m[0] - m[2])
    xt = [(math.log(d), str(d)) for d in (7, 14, 30, 60, 91, 182, 365, 730) if lo <= math.log(d) <= hi]
    day = surfaces[0]["date"]
    p = _frame(w, h, f"Term structure {day}: at-the-money implied vol by expiry", "days to expiry (log scale)",
               "ATM implied vol", xt, _axis_ticks(ylo, yhi, 5), sx, sy, m)
    for name, v in ser:
        col = SERIES.get(name, "#6a4ce2")
        d = " ".join(f"{'M' if j == 0 else 'L'}{sx(math.log(a)):.1f},{sy(b):.1f}" for j, (a, b) in enumerate(v))
        p.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2"/>')
        for a, b in v:
            p.append(f'<circle cx="{sx(math.log(a)):.1f}" cy="{sy(b):.1f}" r="4" fill="{col}" stroke="{SURF}" stroke-width="2">'
                     f'<title>{name} {a} days: {b * 100:.1f}%</title></circle>')
        a, b = v[-1]
        p.append(f'<text x="{sx(math.log(a)) + 8:.1f}" y="{sy(b) + 4:.1f}" fill="{TXT}">{name}</text>')
    p.append("</svg>")
    return "\n".join(p)


def _ramp(t: float) -> str:
    t = min(1.0, max(0.0, t))
    i = t * (len(RAMP) - 1)
    a, b = int(i), min(len(RAMP) - 1, int(i) + 1)
    f = i - a
    ca = [int(RAMP[a][j:j + 2], 16) for j in (1, 3, 5)]
    cb = [int(RAMP[b][j:j + 2], 16) for j in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(ca, cb))


def surface_svg(s: dict, w: int = 720, h: int = 440, az: float = 2.5, el: float = 0.6) -> str:
    """Static 3D view of the grid: moneyness across, tenor into the page, implied vol up. Cells drawn back to front,
    filled on one blue ramp by implied vol."""
    g = s["grid"]
    K, Dd, Z = g["k"], g["days"], g["iv"]
    vals = [v for row in Z for v in row if v is not None]
    if not vals:
        return ""
    zlo, zhi = min(vals), max(vals)
    nx, ny = len(K), len(Dd)

    def raw(i, j, z):
        x = i / (nx - 1) - 0.5
        y = j / (ny - 1) - 0.5
        zz = (z - zlo) / (zhi - zlo or 1) * 0.8
        X = x * math.cos(az) - y * math.sin(az)
        Y = x * math.sin(az) + y * math.cos(az)
        return X, -(zz * math.cos(el) - Y * math.sin(el)), Y

    corners = [raw(i, j, z) for i in (0, nx - 1) for j in (0, ny - 1) for z in (zlo, zhi)]
    x0, x1 = min(c[0] for c in corners), max(c[0] for c in corners)
    y0, y1 = min(c[1] for c in corners), max(c[1] for c in corners)
    box = (60, 50, w - 70, h - 40)          # left, top, right, bottom
    sc = min((box[2] - box[0]) / (x1 - x0 or 1), (box[3] - box[1]) / (y1 - y0 or 1))

    def P(i, j, z):
        X, Yv, depth = raw(i, j, z)
        return box[0] + (X - x0) * sc, box[1] + (Yv - y0) * sc, depth

    cells = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            c = [Z[j][i], Z[j][i + 1], Z[j + 1][i + 1], Z[j + 1][i]]
            if any(v is None for v in c):
                continue
            q = [P(i, j, c[0]), P(i + 1, j, c[1]), P(i + 1, j + 1, c[2]), P(i, j + 1, c[3])]
            depth = sum(x[2] for x in q) / 4
            avg = sum(c) / 4
            cells.append((depth, q, avg, j, i))
    cells.sort(key=lambda c: -c[0])
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="12">',
         f'<rect width="{w}" height="{h}" fill="{SURF}"/>',
         f'<text x="16" y="20" font-size="14" font-weight="600" fill="{TXT}">{_e(s["underlying"])} implied vol surface '
         f'{_e(s["date"])}</text>',
         f'<text x="16" y="38" fill="{TXT2}">across: strike as % of forward ({math.exp(K[0]) * 100:.0f}% to '
         f'{math.exp(K[-1]) * 100:.0f}%); into the page: {Dd[0]} to {Dd[-1]} days; up and darker: higher vol '
         f'({zlo * 100:.0f}% to {zhi * 100:.0f}%)</text>']
    for _, q, avg, j, i in cells:
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in q)
        p.append(f'<polygon points="{pts}" fill="{_ramp((avg - zlo) / (zhi - zlo or 1))}" stroke="{SURF}" '
                 f'stroke-width="1"><title>{Dd[j]}-{Dd[j + 1]}d, {math.exp(K[i]) * 100:.0f}-{math.exp(K[i + 1]) * 100:.0f}%: '
                 f'{avg * 100:.1f}%</title></polygon>')
    def low_point(pairs):
        pts = [P(i, j, Z[j][i]) for i, j in pairs if Z[j][i] is not None]
        return max(pts, key=lambda q: q[1]) if pts else None

    cols = [i for i in range(nx) if any(Z[j][i] is not None for j in range(ny))]
    rows = [j for j in range(ny) if any(v is not None for v in Z[j])]
    for i in sorted({cols[0], cols[len(cols) // 2], cols[-1]}) if cols else []:
        q = low_point([(i, j) for j in range(ny)])
        if q:
            p.append(f'<text x="{q[0]:.1f}" y="{q[1] + 16:.1f}" text-anchor="middle" fill="{TXT2}">{math.exp(K[i]) * 100:.0f}%</text>')
    for j in sorted({rows[0], rows[-1]}) if rows else []:
        q = low_point([(i, j) for i in range(nx)])
        if q:
            p.append(f'<text x="{q[0] + 8:.1f}" y="{q[1] + 4:.1f}" fill="{TXT2}">{Dd[j]}d</text>')
    p.append("</svg>")
    return "\n".join(p)


def surface_html(surfaces: List[dict]) -> str:
    """One page: a drag-to-rotate 3D surface per underlying (canvas), hover shows the cell's value, and a table view
    of each grid."""
    data = json.dumps([{"u": s["underlying"], "date": s["date"], "k": s["grid"]["k"], "d": s["grid"]["days"],
                        "z": s["grid"]["iv"]} for s in surfaces])
    tables = []
    for s in surfaces:
        g = s["grid"]
        head = "".join(f"<th>{math.exp(k) * 100:.0f}%</th>" for k in g["k"])
        rows = "".join("<tr><th>" + str(d) + "d</th>" + "".join(
            f"<td>{'' if v is None else f'{v * 100:.1f}'}</td>" for v in row) + "</tr>" for d, row in zip(g["days"], g["iv"]))
        tables.append(f"<details><summary>{_e(s['underlying'])} grid as a table (implied vol %, strike as % of forward)"
                      f"</summary><table><tr><th></th>{head}</tr>{rows}</table></details>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Implied volatility surface</title>
<style>
.viz-root{{color-scheme:light;--surface-1:#ffffff;--text-primary:#191919;--text-secondary:#666666;--grid:#e5e5e5;
font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;background:var(--surface-1);color:var(--text-primary);margin:0;padding:16px}}
@media (prefers-color-scheme:dark){{.viz-root{{color-scheme:dark;--surface-1:#191919;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#333}}}}
canvas{{border:1px solid var(--grid);border-radius:4px;cursor:grab;max-width:100%}}
.tip{{position:fixed;pointer-events:none;background:var(--surface-1);border:1px solid var(--grid);padding:4px 8px;border-radius:4px;font-size:12px;display:none}}
table{{border-collapse:collapse;font-size:12px}}td,th{{padding:2px 6px;text-align:right;border-bottom:1px solid var(--grid)}}
p.s{{color:var(--text-secondary);font-size:13px}}
</style></head><body class="viz-root">
<h2>Implied volatility surfaces</h2>
<p class="s">Drag to rotate. Across: strike as % of the forward. Into the page: days to expiry. Up and darker: higher
implied vol. Computed from the free indicative Alpaca feed (delayed) by inverting Black-Scholes on out-of-the-money
mid prices. Context only, not a signal.</p>
<div id="plots"></div>{''.join(tables)}
<div class="tip" id="tip"></div>
<script>
const DATA={data};
const RAMP={json.dumps(RAMP)};
function hex(c){{return [1,3,5].map(i=>parseInt(c.slice(i,i+2),16))}}
function ramp(t){{t=Math.max(0,Math.min(1,t));const i=t*(RAMP.length-1),a=Math.floor(i),b=Math.min(RAMP.length-1,a+1),f=i-a;
const A=hex(RAMP[a]),B=hex(RAMP[b]);return 'rgb('+A.map((x,j)=>Math.round(x+(B[j]-x)*f)).join(',')+')'}}
const tip=document.getElementById('tip');
DATA.forEach(S=>{{
 const h=document.createElement('h3');h.textContent=S.u+' '+S.date;document.getElementById('plots').appendChild(h);
 const cv=document.createElement('canvas');cv.width=760;cv.height=460;document.getElementById('plots').appendChild(cv);
 const ctx=cv.getContext('2d');let az=2.5,el=0.6,cells=[];
 const vals=S.z.flat().filter(v=>v!==null),lo=Math.min(...vals),hi=Math.max(...vals);
 const nx=S.k.length,ny=S.d.length;
 function R(i,j,z){{const x=i/(nx-1)-.5,y=j/(ny-1)-.5,zz=(z-lo)/((hi-lo)||1)*.8;
  const X=x*Math.cos(az)-y*Math.sin(az),Y=x*Math.sin(az)+y*Math.cos(az);return [X,-(zz*Math.cos(el)-Y*Math.sin(el)),Y]}}
 let B;function fit(){{const c=[];[0,nx-1].forEach(i=>[0,ny-1].forEach(j=>[lo,hi].forEach(z=>c.push(R(i,j,z)))));
  const x0=Math.min(...c.map(p=>p[0])),x1=Math.max(...c.map(p=>p[0])),y0=Math.min(...c.map(p=>p[1])),y1=Math.max(...c.map(p=>p[1]));
  B={{x0,y0,s:Math.min((cv.width-130)/((x1-x0)||1),(cv.height-90)/((y1-y0)||1))}}}}
 function P(i,j,z){{const r=R(i,j,z);return [60+(r[0]-B.x0)*B.s,50+(r[1]-B.y0)*B.s,r[2]]}}
 function draw(){{fit();const st=getComputedStyle(document.body);ctx.fillStyle=st.getPropertyValue('--surface-1');ctx.fillRect(0,0,cv.width,cv.height);
  cells=[];for(let j=0;j<ny-1;j++)for(let i=0;i<nx-1;i++){{const c=[S.z[j][i],S.z[j][i+1],S.z[j+1][i+1],S.z[j+1][i]];
   if(c.some(v=>v===null))continue;const q=[P(i,j,c[0]),P(i+1,j,c[1]),P(i+1,j+1,c[2]),P(i,j+1,c[3])];
   cells.push({{d:q.reduce((a,b)=>a+b[2],0)/4,q,v:c.reduce((a,b)=>a+b,0)/4,i,j}})}}
  cells.sort((a,b)=>b.d-a.d);
  cells.forEach(c=>{{ctx.beginPath();c.q.forEach((p,n)=>n?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();
   ctx.fillStyle=ramp((c.v-lo)/((hi-lo)||1));ctx.fill();ctx.strokeStyle=st.getPropertyValue('--surface-1');ctx.lineWidth=1;ctx.stroke()}});
  ctx.fillStyle=st.getPropertyValue('--text-secondary');ctx.font='12px sans-serif';
  const low=prs=>{{let b=null;prs.forEach(([i,j])=>{{if(S.z[j][i]===null)return;const q=P(i,j,S.z[j][i]);if(!b||q[1]>b[1])b=q}});return b}};
  const cols=[...Array(nx).keys()].filter(i=>S.z.some(r=>r[i]!==null)),rows=[...Array(ny).keys()].filter(j=>S.z[j].some(v=>v!==null));
  if(cols.length)[...new Set([cols[0],cols[Math.floor(cols.length/2)],cols[cols.length-1]])].forEach(i=>{{const q=low([...Array(ny).keys()].map(j=>[i,j]));if(q)ctx.fillText(Math.round(Math.exp(S.k[i])*100)+'%',q[0]-12,q[1]+16)}});
  if(rows.length)[...new Set([rows[0],rows[rows.length-1]])].forEach(j=>{{const q=low([...Array(nx).keys()].map(i=>[i,j]));if(q)ctx.fillText(S.d[j]+'d',q[0]+8,q[1]+4)}})}}
 function inside(q,x,y){{let r=false;for(let a=0,b=q.length-1;a<q.length;b=a++){{const [xa,ya]=q[a],[xb,yb]=q[b];
  if((ya>y)!==(yb>y)&&x<(xb-xa)*(y-ya)/(yb-ya)+xa)r=!r}}return r}}
 let drag=null;cv.onmousedown=e=>{{drag=[e.clientX,e.clientY,az,el]}};
 window.addEventListener('mouseup',()=>drag=null);
 cv.onmousemove=e=>{{if(drag){{az=drag[2]+(e.clientX-drag[0])/200;el=Math.max(.05,Math.min(1.4,drag[3]+(e.clientY-drag[1])/200));draw();tip.style.display='none';return}}
  const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)*cv.width/r.width,y=(e.clientY-r.top)*cv.height/r.height;
  for(let n=cells.length-1;n>=0;n--){{const c=cells[n];if(inside(c.q,x,y)){{tip.style.display='block';tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY+12)+'px';
   tip.textContent=S.d[c.j]+'-'+S.d[c.j+1]+' days, strike '+Math.round(Math.exp(S.k[c.i])*100)+'-'+Math.round(Math.exp(S.k[c.i+1])*100)+'%: '+(c.v*100).toFixed(1)+'%';return}}}}
  tip.style.display='none'}};
 cv.onmouseleave=()=>tip.style.display='none';draw()}});
</script></body></html>"""


def line_svg(title: str, series: List[tuple], ylab: str, w: int = 720, h: int = 320, pct: bool = True,
             zero: bool = False) -> str:
    """Generic dated line chart: series = [(name, colour, [(iso_date, value)])]. One y axis."""
    allv = [v for _, _, pts in series for _, v in pts if v is not None]
    if not allv:
        return ""
    from datetime import date as _d
    alld = [_d.fromisoformat(d).toordinal() for _, _, pts in series for d, _ in pts]
    lo, hi = min(alld), max(alld)
    ylo, yhi = min(allv + ([0] if zero else [])), max(allv)
    pad = (yhi - ylo) * 0.05
    ylo, yhi = ylo - pad, yhi + pad
    m = (34, 190, 40, 60)
    sx = lambda v: m[3] + (v - lo) / (hi - lo or 1) * (w - m[1] - m[3])
    sy = lambda v: h - m[2] - (v - ylo) / (yhi - ylo or 1) * (h - m[0] - m[2])
    y0, y1 = _d.fromordinal(lo).year, _d.fromordinal(hi).year
    step = max(1, (y1 - y0) // 8)
    xt = [(_d(y, 1, 1).toordinal(), str(y)) for y in range(y0 + 1, y1 + 1, step)]
    yt = _axis_ticks(ylo, yhi, 5)
    p = _frame(w, h, title, "", ylab, xt, yt, sx, sy, m, None if pct else (lambda v: f"{v:g}"))
    if zero and ylo < 0 < yhi:
        p.append(f'<line x1="{m[3]}" x2="{w - m[1]}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" stroke="{TXT2}"/>')
    ends = []
    for name, col, pts in series:
        pts = [(d, v) for d, v in pts if v is not None]
        if not pts:
            continue
        d = " ".join(f"{'M' if j == 0 else 'L'}{sx(_d.fromisoformat(a).toordinal()):.1f},{sy(b):.1f}" for j, (a, b) in enumerate(pts))
        p.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.5"><title>{_e(name)}</title></path>')
        ends.append((sy(pts[-1][1]), name, col))
    ends.sort()
    last = -99
    for y, name, col in ends:                 # end labels, nudged apart, with a colour key
        y = max(y, last + 15)
        last = y
        p.append(f'<rect x="{w - m[1] + 8}" y="{y - 5:.1f}" width="10" height="3" fill="{col}"/>')
        p.append(f'<text x="{w - m[1] + 22}" y="{y + 4:.1f}" fill="{TXT}">{_e(name)}</text>')
    p.append("</svg>")
    return "\n".join(p)
