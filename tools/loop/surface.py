"""Parameter stability: performance across every parameter combination, on the years the walk-forward may use.

The surface is the Sharpe ratio (over cash) of each grid point. A point's SMOOTHED score is the average of itself and
its grid neighbours (one step along any parameter), so a lone spike scores lower than a point on a broad plateau; the
walk-forward picks by the smoothed score. The plateau share is the fraction of grid points whose Sharpe is within
PLATEAU_BAND of the best, a number for "broad plateau or sharp peak". The 3D picture is an SVG drawn here (standard
library), so it renders in Obsidian and on GitHub without plotting packages.
"""
from __future__ import annotations

import itertools
import math
from typing import Dict, List, Optional, Tuple

PLATEAU_BAND = 0.10        # Sharpe points


def grid_points(grid: Dict[str, list]) -> List[dict]:
    keys = list(grid)
    return [dict(zip(keys, vals)) for vals in itertools.product(*(grid[k] for k in keys))]


def label(p: dict) -> str:
    return ",".join(f"{k}={v}" for k, v in p.items())


def sharpe_excess(r: List[float], cash: List[float]) -> Optional[float]:
    x = [a - b for a, b in zip(r, cash)]
    n = len(x)
    if n < 60:
        return None
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m / sd * math.sqrt(252) if sd > 0 else None


def neighbours(grid: Dict[str, list], p: dict) -> List[dict]:
    out = []
    for k, vals in grid.items():
        j = vals.index(p[k])
        for jj in (j - 1, j + 1):
            if 0 <= jj < len(vals):
                q = dict(p)
                q[k] = vals[jj]
                out.append(q)
    return out


def smoothed(grid: Dict[str, list], scores: Dict[str, Optional[float]]) -> Dict[str, Optional[float]]:
    out = {}
    for p in grid_points(grid):
        own = scores.get(label(p))
        if own is None:
            out[label(p)] = None
            continue
        vals = [own] + [scores.get(label(q)) for q in neighbours(grid, p)]
        vals = [v for v in vals if v is not None]
        out[label(p)] = sum(vals) / len(vals)
    return out


def pick(grid: Dict[str, list], scores: Dict[str, Optional[float]], default: dict) -> Tuple[dict, Optional[float]]:
    sm = smoothed(grid, scores)
    best = [(v, p) for p in grid_points(grid) for v in [sm.get(label(p))] if v is not None]
    if not best:
        return dict(default), None
    v, p = max(best, key=lambda t: (t[0], -grid_points(grid).index(t[1])))
    return p, v


def summary(grid: Dict[str, list], scores: Dict[str, Optional[float]]) -> dict:
    vals = [v for v in scores.values() if v is not None]
    if not vals:
        return {"points": len(scores), "best": None, "plateau_share": None, "shape": "no data"}
    best = max(vals)
    share = sum(1 for v in vals if v >= best - PLATEAU_BAND) / len(vals)
    sm = smoothed(grid, scores)
    bp = max(scores, key=lambda k: scores[k] if scores[k] is not None else -9)
    drop = None if sm.get(bp) is None else best - sm[bp]
    shape = ("single point" if len(vals) == 1 else "broad plateau" if share >= 0.3 else
             "sharp peak" if (drop or 0) > 0.15 else "narrow ridge")
    return {"points": len(vals), "best": best, "best_at": bp, "worst": min(vals), "plateau_share": share,
            "best_minus_its_neighbourhood": drop, "shape": shape, "band": PLATEAU_BAND}


def svg(grid: Dict[str, list], scores: Dict[str, Optional[float]], title: str, chosen: Optional[str] = None) -> str:
    """An isometric 3D surface: x and y are the two parameters (a second axis of one value if only one), z the Sharpe."""
    keys = list(grid)
    kx = keys[0]
    ky = keys[1] if len(keys) > 1 else None
    xs, ys = grid[kx], (grid[ky] if ky else [None])
    W, H = 640, 420
    vals = [v for v in scores.values() if v is not None] or [0.0]
    lo, hi = min(min(vals), 0.0), max(max(vals), 0.01)

    def proj(ix, iy, z):
        gx, gy = ix / max(1, len(xs) - 1), iy / max(1, len(ys) - 1)
        zz = (z - lo) / (hi - lo) if hi > lo else 0.5
        X = 120 + gx * 300 + gy * 160
        Y = 330 - gx * 60 + gy * 70 - zz * 200 - 60 * gy - 40
        return X, Y

    def z_at(ix, iy):
        p = {kx: xs[ix]}
        if ky:
            p[ky] = ys[iy]
        v = scores.get(label(p))
        return lo if v is None else v

    def colour(z):
        t = (z - lo) / (hi - lo) if hi > lo else 0.5
        r, g, b = int(220 - 150 * t), int(80 + 120 * t), int(90 + 60 * t)
        return f"rgb({r},{g},{b})"

    polys = []
    for iy in reversed(range(max(1, len(ys) - 1) if ky else 1)):
        for ix in range(len(xs) - 1):
            if ky and len(ys) > 1:
                cs = [(ix, iy), (ix + 1, iy), (ix + 1, iy + 1), (ix, iy + 1)]
            else:
                cs = [(ix, 0), (ix + 1, 0)]
            zs = [z_at(a, b) for a, b in cs]
            pts = [proj(a, b, z) for (a, b), z in zip(cs, zs)]
            if len(pts) == 2:
                (x1, y1), (x2, y2) = pts
                b1, b2 = proj(cs[0][0], 0, lo), proj(cs[1][0], 0, lo)
                pts = [pts[0], pts[1], b2, b1]
            avg = sum(zs) / len(zs)
            polys.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{colour(avg)}" '
                         f'stroke="#333" stroke-width="0.6" fill-opacity="0.9"/>')
    marks = []
    for ix, x in enumerate(xs):
        X, Y = proj(ix, 0, lo)
        marks.append(f'<text x="{X:.0f}" y="{Y + 18:.0f}" font-size="11" text-anchor="middle">{x}</text>')
    if ky:
        for iy, y in enumerate(ys):
            X, Y = proj(len(xs) - 1, iy, lo)
            marks.append(f'<text x="{X + 14:.0f}" y="{Y + 4:.0f}" font-size="11">{y}</text>')
    if chosen:
        for ix in range(len(xs)):
            for iy in range(len(ys)):
                p = {kx: xs[ix]}
                if ky:
                    p[ky] = ys[iy]
                if label(p) == chosen:
                    X, Y = proj(ix, iy, z_at(ix, iy))
                    marks.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="5" fill="none" stroke="#000" stroke-width="2"/>')
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="Helvetica, Arial, sans-serif">'
            f'<rect width="{W}" height="{H}" fill="#fff"/>'
            f'<text x="16" y="24" font-size="15" font-weight="bold">{title}</text>'
            f'<text x="16" y="42" font-size="11">Sharpe ratio over cash, {lo:.2f} (red) to {hi:.2f} (green); circle = '
            f'walk-forward pick; x: {kx}' + (f', depth: {ky}' if ky else '') + '</text>')
    return head + "".join(polys) + "".join(marks) + "</svg>\n"
