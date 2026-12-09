"""The Forum of the Firm: an isometric Roman office, seen from above at an angle (owner's request, 9 Dec 2026).

Each department is a raised marble platform with columns, a mosaic inlay and its name cut into the floor; glowing gold
roads join every platform to the round temple in the middle, where the oracle's flame stands for the firm's shared
brain. The CIO sits on the senate dais at the back, under Oliver's statue. Every agent stands at a desk with a live
plaque saying what it last did; agents who worked in the latest run move, the rest doze. Messages fly as sealed scrolls.
Animated SVG only, no scripts. Keeps class="minion" / data-agent on every agent, so the Firm tab's card pop-ups work.
Read-only; paper only; nothing here can trade.
"""
from __future__ import annotations

import json
import math
from html import escape
from typing import Dict, List, Tuple

from . import art, bus, cards
from .paths import FIRM_STATE, STATE

W, H = 1200, 900
CX, CY, K = 600, 470, 30          # screen origin of the world centre, and pixels per world unit (x); y is K/2
LOOP = 18.0


def iso(u: float, v: float, z: float = 0.0) -> Tuple[float, float]:
    """World (u to the lower right, v to the lower left, z up) to screen."""
    return CX + (u - v) * K, CY + (u + v) * K / 2 - z * K


# department platforms: key, label, centre (u, v), half size, height, agents with desk offsets
ZONES = [
    ("SENATE", "SENATVS", (-5.6, -5.6), 2.1, 0.7, [("CIO", 0.6, 0.6)]),
    ("RESEARCH", "ACADEMIA", (-4.4, 2.6), 2.5, 0.12, [("RESEARCH", -1.25, 1.25), ("DATA", 1.25, -1.25)]),
    ("RISK", "PRAETORIVM", (2.6, -4.4), 2.5, 0.12, [("RISK", -1.25, 1.25), ("SKEPTIC", 1.25, -1.25)]),
    ("EXECUTION", "MERCATVS", (1.2, 6.2), 2.4, 0.12, [("EXECUTION", -1.25, 1.25), ("THEMES", 1.25, -1.25)]),
    ("GUARD", "CVSTODES", (6.2, 1.2), 2.1, 0.12, [("GUARD", 0, 0)]),
    ("BOTS", "AERARIVM", (6.4, 6.4), 1.7, 0.12, [("LONG", -1.2, 1.2), ("DAY", 1.2, -1.2)]),
]
HALL = 9.0           # the basilica's floor runs from -HALL to +HALL on both axes
TITLES = {"CIO": "CIO · chief of staff", "RISK": "Risk (veto)", "RESEARCH": "Research", "EXECUTION": "Trade Desk",
          "THEMES": "Theme Watch", "SKEPTIC": "Skeptic (audit)", "DATA": "Data Quality", "GUARD": "Paper Guard",
          "LONG": "Long-term bot", "DAY": "Day-trader bot"}

DEFS = (
    '<linearGradient id="isoSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b1410"/>'
    '<stop offset="0.55" stop-color="#2c1d14"/><stop offset="1" stop-color="#3a2416"/></linearGradient>'
    '<radialGradient id="isoHalo" cx="50%" cy="50%"><stop offset="0" stop-color="#ffcf6a" stop-opacity="0.55"/>'
    '<stop offset="0.5" stop-color="#e09a3a" stop-opacity="0.18"/><stop offset="1" stop-color="#e09a3a" stop-opacity="0"/></radialGradient>'
    '<linearGradient id="isoTop" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f7efe0"/><stop offset="1" stop-color="#e4d5bb"/></linearGradient>'
    '<linearGradient id="isoL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cdb994"/><stop offset="1" stop-color="#9c8660"/></linearGradient>'
    '<linearGradient id="isoR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b39d76"/><stop offset="1" stop-color="#7d6845"/></linearGradient>'
    '<linearGradient id="isoCol" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c9b896"/><stop offset="0.35" stop-color="#fbf6ea"/>'
    '<stop offset="1" stop-color="#b09d78"/></linearGradient>'
    '<linearGradient id="isoGold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff0b0"/><stop offset="0.5" stop-color="#e2b33f"/>'
    '<stop offset="1" stop-color="#9c6d14"/></linearGradient>'
    '<filter id="isoGlow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    '<filter id="isoBlur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>'
    '<filter id="isoLift" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="3" stdDeviation="2.5" '
    'flood-color="#000" flood-opacity="0.45"/></filter>'
    '<pattern id="isoTess" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#7a2e1e"/>'
    '<rect x="1" y="1" width="3.5" height="3.5" fill="#c98b3c"/><rect x="5.5" y="5.5" width="3.5" height="3.5" fill="#c98b3c"/></pattern>'
    + art.DEFS
)


def _poly(pts, **attrs) -> str:
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'" {a}/>'


def _slab(u, v, hu, hv, z0, z1, top="url(#isoTop)", stroke="#8a7550") -> str:
    """A box from z0 to z1 covering u±hu, v±hv: top face and the two visible sides."""
    a, b, c, d = (u - hu, v - hv), (u + hu, v - hv), (u + hu, v + hv), (u - hu, v + hv)
    T = [iso(*p, z1) for p in (a, b, c, d)]
    B = [iso(*p, z0) for p in (a, b, c, d)]
    right = _poly([T[1], T[2], B[2], B[1]], fill="url(#isoR)", stroke=stroke, stroke_width="0.6")
    left = _poly([T[3], T[2], B[2], B[3]], fill="url(#isoL)", stroke=stroke, stroke_width="0.6")
    return right + left + _poly(T, fill=top, stroke=stroke, stroke_width="0.8")


def _column(u, v, z, h=1.6, r=7) -> str:
    x, y = iso(u, v, z)
    top = y - h * K
    return (f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{r + 3}" ry="{(r + 3) / 2:.1f}" fill="#d8c8a6" stroke="#8a7550" stroke-width="0.6"/>'
            f'<rect x="{x - r:.1f}" y="{top:.1f}" width="{2 * r}" height="{h * K:.1f}" fill="url(#isoCol)"/>'
            + "".join(f'<line x1="{x + dx:.1f}" y1="{top + 4:.1f}" x2="{x + dx:.1f}" y2="{y - 2:.1f}" stroke="#bfae8a" stroke-width="0.7"/>'
                      for dx in (-r / 2, 0, r / 2))
            + f'<rect x="{x - r - 3:.1f}" y="{top - 5:.1f}" width="{2 * r + 6}" height="6" fill="#efe4cc" stroke="#8a7550" stroke-width="0.6"/>')


def _floor_text(u, v, z, text, size=15, color="#7a5a2a") -> str:
    """Letters cut into the floor, lying along the platform's front-left edge (the u axis)."""
    x, y = iso(u, v, z)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Georgia, \'Times New Roman\', serif" font-size="{size}" font-weight="bold" '
            f'letter-spacing="4" fill="{color}" opacity="0.85" text-anchor="middle" '
            f'transform="matrix(0.894 0.447 -0.894 0.447 {x * (1 - 0.894) + y * 0.894:.1f} {y * (1 - 0.447) - x * 0.447:.1f})">'
            f'{escape(text)}</text>')


def _plaque(x, y, title, line1, line2, dot, pulse) -> str:
    w = 142
    px = x - w / 2
    return (f'<g filter="url(#isoLift)"><rect x="{px:.1f}" y="{y:.1f}" width="{w}" height="38" rx="5" fill="#1f1611" fill-opacity="0.88" '
            f'stroke="#d6a83c" stroke-width="1.3"/></g>'
            f'<circle cx="{px + 11:.1f}" cy="{y + 11:.1f}" r="3.6" fill="{dot}">'
            + ('<animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite"/>' if pulse else "")
            + f'</circle><text x="{px + 20:.1f}" y="{y + 14:.1f}" font-size="10" font-family="Georgia, serif" font-weight="bold" '
            f'fill="#f3d98a" letter-spacing="0.6">{escape(title.upper())}</text>'
            f'<text x="{px + 9:.1f}" y="{y + 25:.1f}" font-size="8.6" fill="#efe3c8">{line1}</text>'
            f'<text x="{px + 9:.1f}" y="{y + 34:.1f}" font-size="7.4" fill="#b9a780">{line2}</text>')


def _look(name: str) -> dict:
    c = cards.CAST[name]
    return {"build": c[4], "eyes": c[5], "hair": c[6], "sash": c[7]}


def _temple() -> str:
    """The round temple in the forum centre: a tholos with a dome, and the oracle's flame (the firm's brain)."""
    out = [_slab(0, 0, 2.2, 2.2, 0, 0.25, top="url(#isoTess)"), _slab(0, 0, 1.7, 1.7, 0.25, 0.5)]
    x0, y0 = iso(0, 0, 0.5)
    out.append(f'<ellipse cx="{x0}" cy="{y0}" rx="150" ry="75" fill="url(#isoHalo)"/>')
    cols = [(1.25 * math.cos(a), 1.25 * math.sin(a)) for a in [i * math.pi / 4 for i in range(8)]]
    back = [c for c in cols if c[0] + c[1] < 0]
    front = [c for c in cols if c[0] + c[1] >= 0]
    out += [_column(u, v, 0.5, 2.4, 6) for u, v in sorted(back, key=lambda c: c[0] + c[1])]
    # the oracle: a gold tripod bowl with a living flame and a laurel brain of light
    fx, fy = iso(0, 0, 0.5)
    out.append(f'<path d="M{fx - 14} {fy} L{fx} {fy - 34} L{fx + 14} {fy} M{fx} {fy} L{fx} {fy - 34}" stroke="#c99a2e" stroke-width="2.4" fill="none"/>'
               f'<ellipse cx="{fx}" cy="{fy - 36}" rx="20" ry="7" fill="url(#isoGold)" stroke="#8a5d0c" stroke-width="1"/>')
    out.append(f'<g filter="url(#isoGlow)">{art.flame(fx, fy - 40, 1.4)}</g>')
    out.append(f'<g filter="url(#isoGlow)" opacity="0.9">{art.laurel_wreath(fx, fy - 82, 64)}'
               f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="3s" repeatCount="indefinite"/></g>')
    out += [_column(u, v, 0.5, 2.4, 6) for u, v in sorted(front, key=lambda c: c[0] + c[1])]
    # entablature ring and dome
    dx, dy = iso(0, 0, 2.9)
    out.append(f'<ellipse cx="{dx}" cy="{dy + 4}" rx="{1.45 * K * 1.42:.1f}" ry="{1.45 * K * 0.71:.1f}" fill="none" stroke="#e8dcc2" stroke-width="7" opacity="0.95"/>'
               f'<ellipse cx="{dx}" cy="{dy + 4}" rx="{1.45 * K * 1.42:.1f}" ry="{1.45 * K * 0.71:.1f}" fill="none" stroke="#c9a54a" stroke-width="1.2"/>')
    out.append(f'<text x="{fx}" y="{fy + 46}" text-anchor="middle" font-size="10" font-family="Georgia, serif" fill="#f3d98a" '
               f'letter-spacing="3" filter="url(#isoGlow)">ORACVLVM · THE FIRM\'S BRAIN</text>')
    return "".join(out)


def _hall() -> str:
    """One great basilica, cut away at the front so you can look in: a stepped marble podium, a polished floor with
    paving lines, two tall back walls with arched windows of warm light and engaged columns, and a colonnade along the
    open front edges."""
    Hh, top = HALL, 4.2
    out = [_slab(0, 0, Hh + 0.9, Hh + 0.9, -0.9, -0.45, top="#cdb994"), _slab(0, 0, Hh + 0.45, Hh + 0.45, -0.45, 0, top="#ddd0b4"),
           _slab(0, 0, Hh, Hh, 0, 0.001, top="#efe5d2", stroke="#b5a07a")]
    for k in range(-8, 9, 2):
        a1, a2 = iso(k, -Hh), iso(k, Hh)
        b1, b2 = iso(-Hh, k), iso(Hh, k)
        out.append(f'<line x1="{a1[0]:.0f}" y1="{a1[1]:.0f}" x2="{a2[0]:.0f}" y2="{a2[1]:.0f}" stroke="#d8c8aa" stroke-width="0.8"/>'
                   f'<line x1="{b1[0]:.0f}" y1="{b1[1]:.0f}" x2="{b2[0]:.0f}" y2="{b2[1]:.0f}" stroke="#d8c8aa" stroke-width="0.8"/>')
    # back walls: along v = -Hh (upper right) and u = -Hh (upper left)
    for wall in ("right", "left"):
        if wall == "right":
            ends = [(-Hh, -Hh), (Hh, -Hh)]
            fill = "url(#isoR)"
        else:
            ends = [(-Hh, -Hh), (-Hh, Hh)]
            fill = "url(#isoL)"
        (u0, v0), (u1, v1) = ends
        out.append(_poly([iso(u0, v0, 0), iso(u1, v1, 0), iso(u1, v1, top), iso(u0, v0, top)], fill=fill, stroke="#7d6845", stroke_width="1"))
        out.append(_poly([iso(u0, v0, top), iso(u1, v1, top), iso(u1, v1, top + 0.35), iso(u0, v0, top + 0.35)],
                         fill="#e9dcc0", stroke="#7d6845", stroke_width="0.8"))
        for k in range(1, 9):
            f = k / 9
            cu, cv = u0 + (u1 - u0) * f, v0 + (v1 - v0) * f
            if k % 2:                                            # arched window with warm light
                w = 0.55
                du, dv = (w * (u1 - u0) / (2 * Hh), w * (v1 - v0) / (2 * Hh))
                a, b = iso(cu - du, cv - dv, 1.0), iso(cu + du, cv + dv, 1.0)
                c, d = iso(cu + du, cv + dv, 2.9), iso(cu - du, cv - dv, 2.9)
                mx, my = iso(cu, cv, 3.35)
                out.append(f'<path d="M{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f} L{c[0]:.1f},{c[1]:.1f} Q{mx:.1f},{my:.1f} {d[0]:.1f},{d[1]:.1f} Z" '
                           'fill="#ffcf6a" opacity="0.75" stroke="#8a6a32" stroke-width="1"/>')
            else:                                                # engaged column
                x0, y0 = iso(cu, cv, 0)
                out.append(f'<rect x="{x0 - 6:.1f}" y="{y0 - top * K:.1f}" width="12" height="{top * K:.1f}" fill="url(#isoCol)" opacity="0.9"/>')
        tx, ty = iso((u0 + u1) / 2, (v0 + v1) / 2, top + 0.12)
        ang = 26.57 if wall == "left" else -26.57
        out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-family="Georgia, serif" font-size="12" font-weight="bold" '
                   f'letter-spacing="5" fill="#6b4f22" transform="rotate({ang} {tx:.1f} {ty:.1f})">'
                   f'{"BASILICA FIRMAE" if wall == "left" else "SPQF · PAPER ONLY"}</text>')
    return "".join(out)


def _front_colonnade() -> str:
    """Short columns along the open front edges, drawn last so they stand in front of everyone."""
    out = []
    for k in range(-8, 9, 4):
        out.append(_column(HALL - 0.3, k, 0, 1.1, 6))
        out.append(_column(k, HALL - 0.3, 0, 1.1, 6))
    return "".join(out)


def _roads() -> str:
    """Glowing gold roads from the temple to every platform, with light running along them."""
    out = []
    for i, (key, _, (u, v), hs, hz, _) in enumerate(ZONES):
        x1, y1 = iso(0, 0, 0.25)
        x2, y2 = iso(u * 0.72, v * 0.72, 0)
        mx, my = iso(u * 0.72, 0, 0) if abs(u) > abs(v) else iso(0, v * 0.72, 0)
        d = f"M{x1:.0f},{y1:.0f} L{mx:.0f},{my:.0f} L{x2:.0f},{y2:.0f}"
        out.append(f'<path d="{d}" stroke="#ffcf6a" stroke-width="5" fill="none" opacity="0.18" filter="url(#isoBlur)"/>'
                   f'<path d="{d}" stroke="#e8b84a" stroke-width="1.6" fill="none" opacity="0.9"/>'
                   f'<circle r="3" fill="#fff3c4" filter="url(#isoGlow)"><animateMotion dur="{3 + i % 3}s" repeatCount="indefinite" path="{d}"/></circle>')
    return "".join(out)


def _agent(name, u, v, z, m, awake, week=0) -> Tuple[str, Tuple[float, float]]:
    """Plaque text is the agent's real last message from the bus: what it said, when, to whom. No message: it says so."""
    x, y = iso(u, v, z)
    color = art.TYPE_COLORS.get((m or {}).get("type"), "#9e9e9e") if m else "#6d6d6d"
    subj = (m or {}).get("subject") or "has not run on the servers yet"
    ts = (m or {}).get("ts") or ""
    when = f"{ts[5:10]} {ts[11:16]}" if ts else ""
    state = "working now" if awake else ("idle since " + when if when else "idle")
    line2 = ((f'{escape(state)} · {escape((m or {}).get("type", "").lower())}'
              f'{(" → " + escape(m["to"])) if m.get("to") else ""}' + (f" · {week} in 5 runs" if ts else ""))
             if m else "idle · no message yet")
    desk = _slab(u + 0.35, v + 0.35, 0.42, 0.22, z, z + 0.45, top="#e9dcc0")
    scroll_x, scroll_y = iso(u + 0.35, v + 0.35, z + 0.45)
    desk += (f'<rect x="{scroll_x - 9:.1f}" y="{scroll_y - 5:.1f}" width="18" height="6" rx="2" fill="#f7ecd0" stroke="#a6843c" stroke-width="0.6"/>')
    move = (('<animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="0.9s" repeatCount="indefinite"/>')
            if awake else
            ('<animateTransform attributeName="transform" type="scale" values="1 1;1.02 0.98;1 1" dur="3s" repeatCount="indefinite"/>'))
    body = f'<g transform="translate({x:.1f},{y:.1f})"><g>{move}{art.helper(0, 0, 0.62, awake=awake, **_look(name))}</g></g>'
    zz = ""
    if not awake:
        zz = "".join(f'<text x="{x + 10 + k * 4:.0f}" y="{y - 52}" font-size="{9 + k * 2}" font-family="Georgia, serif" fill="#9fb3ff" '
                     f'font-weight="bold" opacity="0">z<animate attributeName="y" values="{y - 48:.0f};{y - 78:.0f}" dur="3s" begin="{k}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values="0;1;0" dur="3s" begin="{k}s" repeatCount="indefinite"/></text>' for k in range(3))
    plaque = _plaque(x, y - 104, TITLES.get(name, name), art.t(subj, 30), line2, color, awake)
    tip = (f'<title>{escape(cards.CAST[name][1].title())} {escape(cards.CAST[name][2].title())}, '
           f'{escape(cards.CAST[name][3])}: click for the card</title>')
    return (f'<g class="minion" data-agent="{name}" style="cursor:pointer">{tip}{desk}{body}{zz}{plaque}</g>', (x, y - 40))


def _bot_message(name, status) -> dict:
    risk = (status.get("risk") or {}).get("account") or {}
    if name == "LONG":
        eq, ret = risk.get("end"), risk.get("return")
        try:
            sub = json.loads((STATE / "last_run.json").read_text()).get("strategy", "")
        except Exception:  # noqa: BLE001
            sub = ""
    else:
        try:
            dt = json.loads((STATE / "daytrade_live.json").read_text())
            eq = dt["days"][-1]["equity"] if dt.get("days") else None
            ret = (eq / dt["start_equity"] - 1) if eq and dt.get("start_equity") else None
        except Exception:  # noqa: BLE001
            eq = ret = None
        sub = "paper day trading"
    money = f'{"$" + format(eq, ",.0f") if eq else "no data"} {"(" + format(ret, "+.2%") + ")" if ret is not None else ""}'
    return {"type": "REPORT" if (ret or 0) >= 0 else "ALERT", "subject": f"{money} · {sub}", "ts": "", "to": ""}


def render(status: dict = None, msgs: List[dict] = None) -> str:
    if status is None:
        p = FIRM_STATE / "status.json"
        status = json.loads(p.read_text()) if p.exists() else {}
    msgs = bus.read() if msgs is None else msgs
    run_day = str(status.get("date") or "")
    last: Dict[str, dict] = {}
    week: Dict[str, int] = {}
    days = sorted({(m.get("ts") or "")[:10] for m in msgs})[-5:]
    for m in msgs:
        last[m["from"]] = m
        if (m.get("ts") or "")[:10] in days:
            week[m["from"]] = week.get(m["from"], 0) + 1
    needs = status.get("needs_owner") or []
    halts = (status.get("risk") or {}).get("stops_present") or {}
    guard = str(status.get("guard", "?"))
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<defs>{DEFS}</defs><rect width="{W}" height="{H}" fill="url(#isoSky)"/>']
    # the forum ground: a vast travertine plaza with a faint grid of paving
    p.append(_hall())
    p.append(_roads())
    # draw back to front (painter's order by u+v)
    pieces = []
    for key, label, (u, v), hs, hz, agents in ZONES:
        z = [_slab(u, v, hs, hs, 0, hz), _slab(u, v, hs - 0.35, hs - 0.35, hz, hz + 0.02, top="url(#isoTess)", stroke="#6b3b1c"),
             _slab(u, v, hs - 0.6, hs - 0.6, hz, hz + 0.04)]
        z.append(_floor_text(u, v + hs - 0.18, hz, label, 14 if len(label) < 10 else 12))

        if key == "SENATE":                                   # Oliver's statue at the back of the senate dais
            sx, sy = iso(u - 1.2, v - 1.2, hz)
            z.append(f'<rect x="{sx - 16}" y="{sy - 26}" width="32" height="26" fill="url(#isoCol)" stroke="#8a7550" stroke-width="0.6"/>'
                     f'<circle cx="{sx}" cy="{sy - 40}" r="14" fill="url(#isoCol)" stroke="#8a7550" stroke-width="0.8"/>'
                     + art.laurel_wreath(sx, sy - 50, 26) +
                     f'<g filter="url(#isoLift)"><circle cx="{sx + 20}" cy="{sy - 54}" r="10" fill="#b3261e" stroke="#fff" stroke-width="1.4"/></g>'
                     f'<text x="{sx + 20}" y="{sy - 50}" text-anchor="middle" font-size="10" font-weight="bold" fill="#fff">{len(needs)}</text>'
                     f'<text x="{sx}" y="{sy + 14}" text-anchor="middle" font-size="10" font-family="Georgia, serif" fill="#f3d98a" '
                     f'letter-spacing="3">OLIVER · FOUNDER</text><title>Decisions waiting for Oliver: {len(needs)}</title>')
        pieces.append((u + v - hs, "".join(z)))
        for name, du, dv in agents:
            m = last.get(name)
            if name in ("LONG", "DAY"):
                m, awake = _bot_message(name, status), True
            else:
                awake = bool(m) and (m.get("ts") or "")[:10] == run_day
            svg, _ = _agent(name, u + du, v + dv, hz, m, awake, week.get(name, 0))
            pieces.append((u + du + v + dv + 0.01, svg))

    pieces.append((0.0, _temple()))
    pieces.append((99.0, _front_colonnade()))
    p += [s for _, s in sorted(pieces, key=lambda t: t[0])]
    # flying scrolls between agents (the latest messages)
    pos = {}
    for _, _, (u, v), hs, hz, agents in ZONES:
        for name, du, dv in agents:
            x, y = iso(u + du, v + dv, hz)
            pos[name] = (x, y - 60)
    pos["OWNER"] = (lambda q: (q[0], q[1] - 60))(iso(-8.4, -8.4, 1.1))
    recent = [m for m in msgs if m.get("from") != m.get("to") and m.get("from") in pos and m.get("to") in pos][-8:]
    if recent:
        slot = LOOP / len(recent)
        for i, m in enumerate(recent):
            (x1, y1), (x2, y2) = pos[m["from"]], pos[m["to"]]
            path = f"M{x1:.0f},{y1:.0f} Q{(x1 + x2) / 2:.0f},{min(y1, y2) - 90:.0f} {x2:.0f},{y2:.0f}"
            a, b = i * slot / LOOP, min(1.0, (i * slot + slot * 0.85) / LOOP)
            p.append(art.flying_scroll(path, a, b, LOOP, art.TYPE_COLORS.get(m.get("type"), "#555"), m.get("type", "")))
    # title and the two safety lamps
    any_stop, breach = any(halts.values()), (status.get("risk") or {}).get("breach")
    ks_col = "#e53935" if any_stop else ("#fb8c00" if breach else "#43a047")
    ks_txt = "HALTED" if any_stop else ("limit breached (no halt)" if breach else "armed")
    g_col = "#43a047" if guard.startswith("PASS") else ("#e53935" if guard == "STOP" else "#9e9e9e")
    p.append(f'<text x="{W / 2}" y="44" text-anchor="middle" font-size="28" font-family="Georgia, serif" font-weight="bold" '
             f'fill="url(#isoGold)" letter-spacing="8" filter="url(#isoGlow)">BASILICA OF THE FIRM</text>'
             f'<text x="{W / 2}" y="64" text-anchor="middle" font-size="10" fill="#c8b48a" letter-spacing="2">PAPER ONLY · last run '
             f'{escape(run_day or "never")} · {len(msgs)} messages · click any worker for its card</text>')
    for x, label, col, txt in ((90, "KILL SWITCH", ks_col, ks_txt), (W - 90, "PAPER GUARD", g_col, guard)):
        p.append(f'<g filter="url(#isoLift)"><rect x="{x - 66}" y="20" width="132" height="54" rx="6" fill="#1f1611" stroke="#d6a83c" stroke-width="1.4"/></g>'
                 f'<circle cx="{x - 46}" cy="47" r="8" fill="{col}" filter="url(#isoGlow)">'
                 '<animate attributeName="opacity" values="1;0.45;1" dur="1.8s" repeatCount="indefinite"/></circle>'
                 f'<text x="{x - 32}" y="43" font-size="10" font-family="Georgia, serif" font-weight="bold" fill="#f3d98a">{label}</text>'
                 f'<text x="{x - 32}" y="58" font-size="8.5" fill="#efe3c8">{art.t(txt, 20)}</text>')
    p.append(f'<text x="{W / 2}" y="{H - 14}" text-anchor="middle" font-size="9" fill="#a8946c">Every plaque is the worker’s real last message · '
             'only workers who acted in the latest run move · gold roads lead to the oracle, the firm\'s shared brain · scrolls are the latest messages</text>')
    p.append("</svg>")
    return "\n".join(p)
