"""The Firm Office: the Temple of the Firm, an animated top-down marble courtyard where the agents work.

Writes 'Quant Firm/Firm Office.svg' (the temple), 'Quant Firm/Firm Hierarchy.svg' (the Olympus-style chain of
command, firm/hierarchy.py) and the note 'Quant Firm/04 - Firm Office.md' that shows both. Animated SVG only (no
scripts, no plugin needed to draw it): agents who worked in the latest run walk between their station and the
central mosaic carrying scrolls; agents with nothing new sleep at their station; the latest messages fly as sealed
scrolls between stations and up to Oliver's statue; braziers burn. The two paper bots stand as bronze automatons on
the front steps with their equity. Redrawn on every run; read-only; paper only; nothing here can trade.
"""
from __future__ import annotations

import json
import math
from html import escape
from typing import Dict, List, Tuple

from . import art, bus, cards
from .paths import FIRM_STATE, NOTES, STATE

W, H = 1000, 820
LOOP = 18.0
# station: (name, x, y, title)
DESKS = [("CIO", 500, 236, "CIO"), ("RISK", 684, 240, "Risk (veto)"),
         ("RESEARCH", 298, 352, "Research"), ("EXECUTION", 702, 352, "Trade Desk"),
         ("THEMES", 298, 512, "Theme Watch"), ("SKEPTIC", 702, 512, "Skeptic (audit)"),
         ("DATA", 300, 628, "Data Quality"), ("GUARD", 500, 628, "Paper Guard")]
OWNER_XY = (500, 130)
MOSAIC = (500, 392)
SUN = (7, 5)          # golden-hour light from the upper left: shadows fall down and to the right


def _xy(name: str) -> Tuple[float, float]:
    if name == "OWNER":
        return OWNER_XY
    for n, x, y, _ in DESKS:
        if n == name:
            return x, y
    return MOSAIC


DEFS = (
    # warm marble: two tones with soft veins
    '<filter id="veins" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.045" '
    'numOctaves="3" seed="7"/><feColorMatrix values="0 0 0 0 0.55  0 0 0 0 0.48  0 0 0 0 0.40  0 0 0 -2.2 1.25"/></filter>'
    '<pattern id="marbleA" width="240" height="240" patternUnits="userSpaceOnUse"><rect width="240" height="240" fill="#f4ede0"/>'
    '<rect width="240" height="240" filter="url(#veins)" opacity="0.55"/></pattern>'
    '<pattern id="floor" width="64" height="64" patternUnits="userSpaceOnUse">'
    '<rect width="64" height="64" fill="#efe4d1"/><rect width="32" height="32" fill="#f7f1e5"/><rect x="32" y="32" width="32" height="32" fill="#f7f1e5"/>'
    '<path d="M0 0H64V64" fill="none" stroke="#dccbb0" stroke-width="0.8"/></pattern>'
    '<pattern id="lawn" width="60" height="60" patternUnits="userSpaceOnUse"><rect width="60" height="60" fill="#6f8f4a"/>'
    '<rect width="30" height="60" fill="#76964f"/></pattern>'
    '<pattern id="gravel" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="#e6d8bd"/>'
    '<circle cx="3" cy="4" r="0.9" fill="#cdbb98"/><circle cx="9" cy="9" r="0.7" fill="#d4c3a2"/></pattern>'
    '<pattern id="meander" width="24" height="24" patternUnits="userSpaceOnUse"><rect width="24" height="24" fill="#2f4f7a"/>'
    '<path d="M2 22V2H20V16H8V8H14" fill="none" stroke="#e8c770" stroke-width="2.4"/></pattern>'
    '<radialGradient id="med" cx="45%" cy="40%"><stop offset="0" stop-color="#5f8bc0"/><stop offset="1" stop-color="#1f3d66"/></radialGradient>'
    '<radialGradient id="col" cx="38%" cy="35%"><stop offset="0" stop-color="#ffffff"/><stop offset="0.7" stop-color="#efe6d6"/>'
    '<stop offset="1" stop-color="#cdbf a6"/></radialGradient>'.replace("#cdbf a6", "#cdbfa6") +
    '<radialGradient id="olive" cx="35%" cy="35%"><stop offset="0" stop-color="#a7b87a"/><stop offset="1" stop-color="#5e7340"/></radialGradient>'
    '<radialGradient id="cyp" cx="35%" cy="30%"><stop offset="0" stop-color="#4f7a3a"/><stop offset="1" stop-color="#1e3a1a"/></radialGradient>'
    '<linearGradient id="golden" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffc66b" stop-opacity="0.36"/>'
    '<stop offset="0.55" stop-color="#ffb35c" stop-opacity="0.08"/><stop offset="1" stop-color="#6a3d7a" stop-opacity="0.16"/></linearGradient>'
    '<radialGradient id="vignette" cx="50%" cy="48%" r="70%"><stop offset="0.6" stop-color="#000" stop-opacity="0"/>'
    '<stop offset="1" stop-color="#2a1606" stop-opacity="0.35"/></radialGradient>'
    '<radialGradient id="glow" cx="50%" cy="50%"><stop offset="0" stop-color="#ffd27a" stop-opacity="0.55"/>'
    '<stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>'
    '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>'
    '<filter id="lift" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="2" dy="3" stdDeviation="2" flood-color="#3b2a12" flood-opacity="0.35"/></filter>'
    + art.DEFS
)


def _column(x: float, y: float, r: float = 12) -> Tuple[str, str]:
    """(shadow, column) seen from above: a fluted drum with a square capital."""
    sx, sy = SUN
    shadow = f'<ellipse cx="{x + sx * 1.6}" cy="{y + sy * 1.6}" rx="{r + 3}" ry="{r + 1}" fill="#3b2a12" opacity="0.35"/>'
    col = (f'<rect x="{x - r - 3}" y="{y - r - 3}" width="{2 * r + 6}" height="{2 * r + 6}" rx="2" fill="#e9dfcc" stroke="#c4b393" stroke-width="1"/>'
           f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#col)" stroke="#bba985" stroke-width="1"/>'
           f'<circle cx="{x}" cy="{y}" r="{r * 0.62:.1f}" fill="none" stroke="#d9ccb2" stroke-width="1" stroke-dasharray="2 2"/>')
    return shadow, col


def _olive(x: float, y: float, s: float = 1.0) -> Tuple[str, str]:
    sx, sy = SUN
    shadow = f'<ellipse cx="{x + sx * 2.2 * s}" cy="{y + sy * 2.2 * s}" rx="{20 * s}" ry="{17 * s}" fill="#22300f" opacity="0.45"/>'
    blobs = "".join(f'<circle cx="{x + dx * s:.1f}" cy="{y + dy * s:.1f}" r="{r * s:.1f}" fill="url(#olive)"/>'
                    for dx, dy, r in ((-8, -2, 10), (7, -6, 10), (6, 7, 9), (-6, 8, 9), (0, 0, 11)))
    dots = "".join(f'<circle cx="{x + dx * s:.1f}" cy="{y + dy * s:.1f}" r="{1.3 * s:.1f}" fill="#3b3352"/>'
                   for dx, dy in ((-9, -4), (5, -8), (8, 5), (-3, 9), (2, 1)))
    sway = ('<animateTransform attributeName="transform" type="rotate" values="0 {0} {1};1.5 {0} {1};0 {0} {1}" dur="6s" '
            'calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>').format(x, y)
    return shadow, f'<g>{sway}{blobs}{dots}</g>'


def _cypress(x: float, y: float) -> Tuple[str, str]:
    sx, sy = SUN
    shadow = f'<ellipse cx="{x + sx * 3}" cy="{y + sy * 3 + 6}" rx="9" ry="22" fill="#1d2a0e" opacity="0.45" transform="rotate(-30 {x + sx * 3} {y + sy * 3 + 6})"/>'
    tree = (f'<ellipse cx="{x}" cy="{y}" rx="10" ry="24" fill="url(#cyp)"/>'
            f'<path d="M{x - 4} {y - 14} q4 -6 6 0 M{x - 5} {y} q5 -6 8 0 M{x - 4} {y + 12} q4 -5 7 0" stroke="#5f8b48" stroke-width="1" fill="none"/>')
    return shadow, tree


def _grounds() -> str:
    shadows: List[str] = []
    things: List[str] = []

    def add(pair):
        shadows.append(pair[0])
        things.append(pair[1])

    g = [f'<defs>{DEFS}</defs>', f'<rect width="{W}" height="{H}" fill="url(#lawn)"/>',
         # gravel walks around the temple and between the gardens
         f'<rect x="132" y="0" width="736" height="{H}" fill="url(#gravel)"/>',
         f'<rect x="0" y="402" width="{W}" height="22" fill="url(#gravel)"/>']
    for x0 in (14, 884):                                          # formal gardens: hedged parterres
        for k, y0 in enumerate((96, 432, 620)):
            hgt = 290 if k == 0 else 170
            if k == 2:
                hgt = 186
            g.append(f'<rect x="{x0}" y="{y0}" width="102" height="{hgt}" rx="10" fill="#4f6d35" stroke="#3d5729" stroke-width="5"/>'
                     f'<rect x="{x0 + 10}" y="{y0 + 10}" width="82" height="{hgt - 20}" rx="6" fill="#6b8c47"/>')
            for j in range(0, hgt - 40, 46):
                g.append(f'<circle cx="{x0 + 51}" cy="{y0 + 30 + j}" r="7" fill="{"#e79ab4" if (j // 46 + k) % 2 else "#f1d36b"}"/>'
                         f'<circle cx="{x0 + 51}" cy="{y0 + 30 + j}" r="2.5" fill="#fff6d8"/>')
            if k == 0:
                for j in range(4):
                    add(_cypress(x0 + 24, y0 + 40 + j * 66))
                    add(_cypress(x0 + 78, y0 + 40 + j * 66))
            else:
                add(_olive(x0 + 51, y0 + hgt / 2 - 38, 1.1))
                add(_olive(x0 + 51, y0 + hgt / 2 + 40, 1.1))
    # the temple platform: three marble steps
    for k, c in enumerate(("#d8c9ad", "#e6dac3", "#efe6d5")):
        g.append(f'<rect x="{146 + k * 6}" y="{16 + k * 6}" width="{708 - k * 12}" height="{788 - k * 12}" rx="3" fill="{c}" stroke="#b9a582" stroke-width="1"/>')
    g.append('<rect x="164" y="34" width="672" height="752" fill="url(#marbleA)"/>')
    # inner courtyard, sunk one step, with polished tiles
    g.append('<rect x="206" y="94" width="588" height="584" fill="#cdbd9e"/>'
             '<rect x="210" y="98" width="580" height="576" fill="url(#floor)"/>'
             '<rect x="210" y="98" width="580" height="576" fill="url(#marbleA)" opacity="0.35"/>'
             '<path d="M210 674 V98 H790" fill="none" stroke="#8f7a55" stroke-width="5" opacity="0.35"/>')
    # peristyle
    for x in range(186, 830, 46):
        add(_column(x, 58))
    for y in range(104, 720, 46):
        add(_column(184, y))
        add(_column(816, y))
    for x in (236, 292, 432, 568, 708, 764):                     # front portico, open in the middle
        add(_column(x, 706, 13))
    # Oliver's dais
    g.append('<rect x="414" y="100" width="172" height="74" rx="4" fill="#e9dfcc" stroke="#b9a582" stroke-width="1.5" filter="url(#lift)"/>'
             '<rect x="424" y="108" width="152" height="58" rx="3" fill="url(#marbleA)"/>')
    # central mosaic: meander border, ring of laurels, medallion
    cx, cy = MOSAIC
    ring = "".join(f'<ellipse cx="{cx + 70 * math.cos(a / 20 * 6.2832):.1f}" cy="{cy + 70 * math.sin(a / 20 * 6.2832):.1f}" '
                   f'rx="7" ry="3" fill="#3f8f3a" transform="rotate({a * 18 + 90} {cx + 70 * math.cos(a / 20 * 6.2832):.1f} '
                   f'{cy + 70 * math.sin(a / 20 * 6.2832):.1f})"/>' for a in range(20))
    g.append(f'<rect x="{cx - 112}" y="{cy - 112}" width="224" height="224" fill="url(#meander)"/>'
             f'<rect x="{cx - 98}" y="{cy - 98}" width="196" height="196" fill="#f3e6c8" stroke="#c9a227" stroke-width="2"/>'
             f'<circle cx="{cx}" cy="{cy}" r="84" fill="#ead7a8" stroke="#c9a227" stroke-width="3"/>' + ring +
             f'<circle cx="{cx}" cy="{cy}" r="58" fill="url(#med)" stroke="#e8c770" stroke-width="4"/>'
             + "".join(f'<path d="M{cx + 88 * dx} {cy + 88 * dy} l{8 * -dx} 0 l0 {8 * -dy} z" fill="#c9a227"/>'
                       for dx in (-1, 1) for dy in (-1, 1)))
    # potted olives in the courtyard
    for x, y in ((262, 160), (738, 160), (262, 612), (738, 612), (380, 566), (620, 566)):
        g.append(f'<circle cx="{x}" cy="{y}" r="15" fill="#a8693a" stroke="#7a4826" stroke-width="2"/>')
        add(_olive(x, y - 2, 0.8))
    # front stairs
    g.append("".join(f'<rect x="{318 - k * 4}" y="{728 + k * 13}" width="{364 + k * 8}" height="13" fill="{"#f0e7d7" if k % 2 else "#e3d6bf"}" '
                     'stroke="#c4b393" stroke-width="0.8"/>' for k, _ in enumerate(range(6))))
    return "".join(g) + f'<g filter="url(#soft)">{"".join(shadows)}</g>' + "".join(things)


def _plaque(x: float, y: float, w: float, title: str, line1: str, line2: str, dot: str, pulse: bool) -> str:
    px = x - w / 2
    return (f'<g filter="url(#lift)"><rect x="{px}" y="{y}" width="{w}" height="40" rx="4" fill="#fbf4e2" stroke="#c9a227" stroke-width="1.8"/>'
            f'<rect x="{px + 3}" y="{y + 3}" width="{w - 6}" height="34" rx="3" fill="none" stroke="#e2cf96" stroke-width="0.8"/></g>'
            f'<text x="{x}" y="{y + 13}" text-anchor="middle" font-size="10.5" font-family="Georgia, serif" font-weight="bold" '
            f'fill="#14284b" letter-spacing="1">{escape(title.upper())}</text>'
            f'<text x="{x}" y="{y + 24}" text-anchor="middle" font-size="8.5" fill="#4a3c28">{line1}</text>'
            f'<circle cx="{px + 10}" cy="{y + 32}" r="3.2" fill="{dot}">'
            + ('<animate attributeName="opacity" values="1;0.3;1" dur="1.6s" calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>' if pulse else "")
            + f'</circle><text x="{px + 17}" y="{y + 35}" font-size="7.8" fill="#6b5a40">{line2}</text>')


def _look(name: str) -> dict:
    c = cards.CAST[name]
    return {"build": c[4], "eyes": c[5], "hair": c[6], "sash": c[7]}


def _station(name: str, x: float, y: float, title: str, m: dict, awake: bool) -> str:
    color = art.TYPE_COLORS.get((m or {}).get("type"), "#9e9e9e")
    subj = (m or {}).get("subject") or "resting until the next run"
    line2 = (f'{escape((m or {}).get("type", "idle"))} {escape(((m or {}).get("ts") or "")[11:16])} '
             f'{("→ " + escape(m["to"])) if m else ""}')
    plaque = _plaque(x, y + 10, 138, title, art.t(subj, 28), line2, color, awake)
    tip = f'<title>{escape(cards.CAST[name][1].title())} {escape(cards.CAST[name][2].title())}, {escape(cards.CAST[name][3])}: click for the card</title>'
    if not awake:
        z = "".join(f'<text x="{x + 12 + k * 5}" y="{y - 66}" font-size="{11 + k * 2}" font-family="Georgia, serif" fill="#5c6bc0" '
                    f'font-weight="bold" opacity="0">z<animate attributeName="y" values="{y - 60};{y - 96}" dur="3s" begin="{k}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="0;1;0" dur="3s" begin="{k}s" repeatCount="indefinite"/></text>' for k in range(3))
        breathe = ('<animateTransform attributeName="transform" type="scale" values="1 1;1.02 0.98;1 1" dur="3s" additive="sum" '
                   'calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>')
        body = (f'<g transform="translate({x},{y})"><g>{breathe}' + art.helper(0, 0, 1.0, awake=False, **_look(name)) + '</g></g>')
        return f'<g class="minion" data-agent="{name}" style="cursor:pointer">{tip}{plaque}{body}{z}</g>'
    mx, my = MOSAIC
    tx, ty = (mx - x) * 0.5, (my - y) * 0.5
    dur = 8 + (sum(map(ord, name)) % 4)
    walker = (f'<g><animateMotion dur="{dur}s" repeatCount="indefinite" path="M0,0 L{tx:.0f},{ty:.0f} L0,0" '
              'keyPoints="0;1;1;0;0" keyTimes="0;0.38;0.55;0.93;1" calcMode="spline" '
              'keySplines="0.45 0 0.55 1;0 0 1 1;0.45 0 0.55 1;0 0 1 1"/>'
              f'<g transform="translate({x},{y})"><g>'
              '<animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0" dur="0.5s" '
              'calcMode="spline" keySplines="0.3 0 0.7 1;0.3 0 0.7 1" repeatCount="indefinite"/>'
              '<animateTransform attributeName="transform" type="rotate" values="-3;3;-3" dur="1s" additive="sum" '
              'calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>'
              + art.helper(0, 0, 1.0, awake=True, carry=True, **_look(name)) + '</g></g></g>')
    return f'<g class="minion" data-agent="{name}" style="cursor:pointer">{tip}{plaque}{walker}</g>'


def _bots(status: dict) -> str:
    risk = (status.get("risk") or {}).get("account") or {}
    try:
        dt = json.loads((STATE / "daytrade_live.json").read_text())
        dt_eq = dt["days"][-1]["equity"] if dt.get("days") else None
        dt_ret = (dt_eq / dt["start_equity"] - 1) if dt_eq and dt.get("start_equity") else None
    except Exception:  # noqa: BLE001
        dt_eq = dt_ret = None
    try:
        strat = json.loads((STATE / "last_run.json").read_text()).get("strategy", "")
    except Exception:  # noqa: BLE001
        strat = ""
    out = []
    for x, key, title, eq, ret, sub in ((360, "LONG", "Long-term bot", risk.get("end"), risk.get("return"), strat),
                                        (640, "DAY", "Day-trader bot", dt_eq, dt_ret, "no-trade · shadow tests")):
        money = f'{"$" + format(eq, ",.0f") if eq else "no data"} {"(" + format(ret, "+.2%") + ")" if ret is not None else ""}'
        dot = "#2e7d32" if (ret or 0) >= 0 else "#c62828"
        tip = f'<title>{escape(cards.CAST[key][1].title())} {escape(cards.CAST[key][2].title())}, {escape(cards.CAST[key][3])}: click for the card</title>'
        out.append(f'<g class="minion" data-agent="{key}" style="cursor:pointer">{tip}'
                   f'<g transform="translate({x},742)"><g>'
                   '<animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.6s" '
                   'calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/>'
                   + art.helper(0, 0, 0.95, awake=True, **_look(key)) + '</g></g>'
                   + _plaque(x, 750, 150, title, f'<tspan font-weight="bold" fill="{dot}">{money}</tspan>', art.t(sub, 34), dot, True) + '</g>')
    return "".join(out)


def _statue(needs: int) -> str:
    """Oliver's statue on the dais: a laurelled marble bust with his inbox of decisions."""
    x, y = OWNER_XY
    return (f'<ellipse cx="{x + 8}" cy="{y + 8}" rx="24" ry="20" fill="#3b2a12" opacity="0.3" filter="url(#soft)"/>'
            f'<rect x="{x - 22}" y="{y - 4}" width="44" height="30" rx="4" fill="url(#col)" stroke="#bba985"/>'
            f'<circle cx="{x}" cy="{y - 6}" r="17" fill="url(#col)" stroke="#a8977a" stroke-width="1.5"/>' + art.laurel_wreath(x, y - 18, 30) +
            f'<text x="{x - 50}" y="{y + 4}" text-anchor="middle" font-size="11" font-family="Georgia, serif" fill="#5d4a2a" font-weight="bold" letter-spacing="2">OLIVER</text>'
            f'<text x="{x + 52}" y="{y + 4}" text-anchor="middle" font-size="9" font-family="Georgia, serif" fill="#5d4a2a" letter-spacing="2">FOUNDER</text>'
            f'<g filter="url(#lift)"><circle cx="{x + 24}" cy="{y - 22}" r="10" fill="#b3261e" stroke="#fff" stroke-width="1.5"/></g>'
            f'<text x="{x + 24}" y="{y - 18}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#fff">{needs}</text>'
            f'<title>Decisions waiting for Oliver: {needs}</title>')


def _medallion(status: dict) -> str:
    cx, cy = MOSAIC
    risk = (status.get("risk") or {}).get("account") or {}
    q = (status.get("scorecard") or {}).get("quarter") or {}
    eq = risk.get("end")
    return (f'<text x="{cx}" y="{cy - 18}" text-anchor="middle" font-size="11" font-family="Georgia, serif" fill="#f5e6b8" letter-spacing="2">TREASURY</text>'
            f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="17" font-family="Georgia, serif" font-weight="bold" fill="#fff">'
            f'{"$" + format(eq, ",.0f") if eq else "—"}</text>'
            f'<text x="{cx}" y="{cy + 22}" text-anchor="middle" font-size="9" fill="#e0e8f5">paper · review to {escape(str(q.get("end", "?")))}</text>')


def render(status: dict = None, msgs: List[dict] = None) -> str:
    if status is None:
        p = FIRM_STATE / "status.json"
        status = json.loads(p.read_text()) if p.exists() else {}
    msgs = bus.read() if msgs is None else msgs
    run_day = str(status.get("date") or "")
    last: Dict[str, dict] = {}
    for m in msgs:
        last[m["from"]] = m
    halts = (status.get("risk") or {}).get("stops_present") or {}
    any_stop, breach = any(halts.values()), (status.get("risk") or {}).get("breach")
    guard = str(status.get("guard", "?"))
    needs = status.get("needs_owner") or []
    ks_col = "#c62828" if any_stop else ("#ef6c00" if breach else "#2e7d32")
    ks_txt = "HALTED" if any_stop else ("limit breached (no halt)" if breach else "armed")
    g_col = "#2e7d32" if guard.startswith("PASS") else ("#c62828" if guard == "STOP" else "#9e9e9e")
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">', _grounds()]
    # braziers on tripods, with a warm pool of light
    for x, y in ((236, 128), (764, 128), (236, 644), (764, 644)):
        p.append(f'<circle cx="{x}" cy="{y}" r="46" fill="url(#glow)"><animate attributeName="r" values="42;50;42" dur="2.4s" '
                 'calcMode="spline" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/></circle>' + art.flame(x, y, 0.85))
    p.append(_medallion(status))
    # Oliver's inbox at the statue
    p.append(_statue(len(needs)))
    for name, x, y, title in DESKS:
        m = last.get(name)
        p.append(_station(name, x, y, title, m, bool(m) and (m.get("ts") or "")[:10] == run_day))
    # flying scrolls: the latest messages
    recent = [m for m in msgs if m.get("from") != m.get("to")][-8:]
    if recent:
        slot = LOOP / len(recent)
        for i, m in enumerate(recent):
            (x1, y1), (x2, y2) = _xy(m["from"]), _xy(m["to"])
            y1, y2 = y1 - 40, y2 - 40
            path = f"M{x1:.0f},{y1:.0f} Q{(x1 + x2) / 2:.0f},{min(y1, y2) - 70:.0f} {x2:.0f},{y2:.0f}"
            a, b = i * slot / LOOP, min(1.0, (i * slot + slot * 0.85) / LOOP)
            p.append(art.flying_scroll(path, a, b, LOOP, art.TYPE_COLORS.get(m.get("type"), "#555"), m.get("type", "")))
    p.append(_bots(status))
    # golden-hour light over everything, then the signs
    p.append(f'<rect width="{W}" height="{H}" fill="url(#golden)" pointer-events="none"/>'
             f'<rect width="{W}" height="{H}" fill="url(#vignette)" pointer-events="none"/>')
    p.append('<g filter="url(#lift)"><path d="M300 14 H700 L716 40 L700 66 H300 L284 40 Z" fill="#f6eedb" stroke="#c9a227" stroke-width="2.5"/>'
             '<path d="M306 20 H694 L707 40 L694 60 H306 L293 40 Z" fill="none" stroke="#e2cf96"/></g>'
             '<text x="500" y="41" text-anchor="middle" font-size="21" font-family="Georgia, serif" font-weight="bold" fill="#14284b" letter-spacing="5">TEMPLE OF THE FIRM</text>'
             f'<text x="500" y="56" text-anchor="middle" font-size="9" fill="#6b5a40" letter-spacing="1">PAPER ONLY · last run {escape(run_day or "never")} · {len(msgs)} messages</text>')
    for x, label, col, txt, pulse in ((65, "KILL SWITCH", ks_col, ks_txt, True), (935, "PAPER GUARD", g_col, guard, False)):
        p.append(f'<g filter="url(#lift)"><rect x="{x - 56}" y="18" width="112" height="62" rx="6" fill="#f6eedb" stroke="#c9a227" stroke-width="2"/></g>'
                 f'<circle cx="{x}" cy="38" r="9" fill="{col}" stroke="#fff" stroke-width="2">'
                 + ('<animate attributeName="opacity" values="1;0.4;1" dur="1.6s" repeatCount="indefinite"/>' if pulse else "")
                 + f'</circle><text x="{x}" y="60" text-anchor="middle" font-size="9" font-family="Georgia, serif" font-weight="bold" fill="#14284b">{label}</text>'
                 f'<text x="{x}" y="72" text-anchor="middle" font-size="7.8" fill="#4a3c28">{art.t(txt, 24)}</text>')
    p.append('<rect x="210" y="800" width="580" height="18" rx="4" fill="#f6eedb" opacity="0.85"/>'
             '<text x="500" y="812" text-anchor="middle" font-size="8.6" fill="#4a3c28">Walking minions worked in the last run · '
             'sleeping ones had nothing new · flying scrolls are the latest messages · click a minion for its card</text>')
    p.append("</svg>")
    return "\n".join(p)


def _ledger_md() -> str:
    """Equity curves for the Charts plugin, a table of recent days, and a Dataview list of weekly reports."""
    import csv
    lt = []
    try:
        with (STATE / "equity.csv").open() as f:
            lt = [(r["date"], float(r["equity"])) for r in csv.DictReader(f)]
    except Exception:  # noqa: BLE001
        pass
    try:
        dt = json.loads((STATE / "daytrade_live.json").read_text())
        dtd = {d["date"]: float(d["equity"]) for d in dt.get("days", [])}
    except Exception:  # noqa: BLE001
        dtd = {}
    ltd = dict(lt)
    days = sorted(set(ltd) | set(dtd))[-90:]
    fmt = lambda v: "null" if v is None else f"{v:.2f}"  # noqa: E731
    out = ["## The ledger", "", "Paper equity of both bots, from the repo's own records (Charts plugin).", "",
           "```chart", "type: line", f"labels: [{', '.join(repr(d) for d in days)}]", "series:",
           "  - title: Long-term bot", f"    data: [{', '.join(fmt(ltd.get(d)) for d in days)}]",
           "  - title: Day-trader bot", f"    data: [{', '.join(fmt(dtd.get(d)) for d in days)}]",
           "tension: 0.25", "width: 100%", "labelColors: true", "fill: false", "beginAtZero: false", "spanGaps: true", "```", "",
           "| Date | Long-term bot | Day-trader bot |", "|---|---|---|"]
    for d in reversed(days[-10:]):
        x, y = ltd.get(d), dtd.get(d)
        out.append(f"| {d} | {'$' + format(x, ',.0f') if x else ''} | {'$' + format(y, ',.0f') if y else ''} |")
    out += ["", "## Weekly reports", "", "```dataview", 'TABLE file.mtime AS "Updated" FROM "Bot/Quant Firm/Weekly"',
            "SORT file.name DESC", "```", ""]
    return "\n".join(out)


def write() -> str:
    from . import hierarchy
    NOTES.mkdir(parents=True, exist_ok=True)
    from . import office_iso
    (NOTES / "Firm Office.svg").write_text(office_iso.render())      # the isometric forum (owner's request, 9 Dec 2026)
    (NOTES / "Firm Courtyard.svg").write_text(render())             # the earlier top-down temple
    (NOTES / "Firm Hierarchy.svg").write_text(hierarchy.render())
    cards.write()
    gallery = "\n".join(f"![[Cards/{a}.svg|200]]" for a in cards.CAST)
    ledger = _ledger_md()
    (NOTES / "04 - Firm Office.md").write_text(
        "---\ncategories:\n  - \"[[Bot docs]]\"\ntags: [firm, office]\ncssclasses: [wide-page]\n---\n"
        "# Basilica of the Firm\n\n"
        "The firm at work, animated, redrawn after every run (weekdays after the US close) and brought into the vault "
        "within minutes. Read-only and paper only: nothing here can trade.\n\n![[Firm Office.svg]]\n\n"
        "## The gods of the firm\n\nWho answers to whom, with each agent's latest word.\n\n![[Firm Hierarchy.svg]]\n\n"
        "## The cards\n\nIn the Firm tab, click any worker in the temple to pop up its card.\n\n" + gallery + "\n\n" + ledger)
    return "Quant Firm/Firm Office.svg"
