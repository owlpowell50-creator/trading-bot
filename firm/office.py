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
DESKS = [("CIO", 500, 240, "CIO"), ("RISK", 690, 228, "Risk (veto)"),
         ("RESEARCH", 300, 350, "Research"), ("EXECUTION", 700, 350, "Execution"),
         ("REVIEW", 300, 480, "Review"), ("GUARD", 500, 620, "Paper Guard")]
OWNER_XY = (500, 134)
MOSAIC = (500, 384)


def _xy(name: str) -> Tuple[float, float]:
    if name == "OWNER":
        return OWNER_XY
    for n, x, y, _ in DESKS:
        if n == name:
            return x, y
    return MOSAIC


def _grounds() -> str:
    g = [f'<rect width="{W}" height="{H}" fill="#5f7d45"/>',
         '<defs><pattern id="tiles" width="40" height="40" patternUnits="userSpaceOnUse">'
         '<rect width="40" height="40" fill="#efe5d5"/><path d="M40 0H0V40" fill="none" stroke="#dccfb9" stroke-width="1"/>'
         '<path d="M0 0L40 40" stroke="#e8dcc7" stroke-width="0.6"/></pattern>'
         '<radialGradient id="med" cx="50%" cy="45%"><stop offset="0" stop-color="#5b7fa8"/><stop offset="1" stop-color="#2c4a72"/></radialGradient></defs>']
    for side in (0, 1):                                          # gardens and cypresses
        x0 = 18 if side == 0 else 892
        g.append(f'<rect x="{x0}" y="20" width="90" height="{H - 40}" rx="8" fill="#e9dfcd"/>')
        for k in range(9):
            y = 50 + k * 85
            g.append(f'<rect x="{x0 + 10}" y="{y}" width="70" height="62" rx="6" fill="#4e6b37"/>'
                     f'<ellipse cx="{x0 + 28}" cy="{y + 31}" rx="9" ry="26" fill="#2f4a22"/>'
                     f'<ellipse cx="{x0 + 60}" cy="{y + 31}" rx="9" ry="26" fill="#2f4a22"/>'
                     f'<circle cx="{x0 + 44}" cy="{y + 20 + (k % 3) * 10}" r="8" fill="{"#e6a1b8" if k % 2 else "#8fb36a"}"/>')
    g.append('<rect x="120" y="20" width="760" height="780" fill="url(#tiles)"/>'
             '<rect x="132" y="32" width="736" height="756" fill="none" stroke="#5b6f8e" stroke-width="3" stroke-dasharray="14 4 4 4"/>')
    # courtyard
    g.append('<rect x="210" y="110" width="580" height="460" fill="#e6d9c3" stroke="#b9a37c" stroke-width="3"/>'
             '<rect x="222" y="122" width="556" height="436" fill="url(#tiles)" opacity="0.9"/>')
    for y in range(140, 560, 36):                                 # side colonnades
        for x in (236, 764):
            g.append(f'<circle cx="{x + 4}" cy="{y + 4}" r="11" fill="#000" opacity="0.15"/>'
                     f'<circle cx="{x}" cy="{y}" r="11" fill="#f7f1e6" stroke="#bfae8c" stroke-width="2"/>'
                     f'<circle cx="{x}" cy="{y}" r="5" fill="none" stroke="#d8cbb1"/>')
    # dais with Oliver's statue
    g.append('<rect x="395" y="106" width="210" height="72" fill="#ece2d0" stroke="#b9a37c" stroke-width="2"/>'
             + "".join(f'<line x1="405" x2="595" y1="{164 + k * 4}" y2="{164 + k * 4}" stroke="#cdbd9e"/>' for k in range(3)) +
             '<circle cx="500" cy="132" r="18" fill="#d9d4ca" stroke="#9e9787" stroke-width="2"/>'
             '<circle cx="518" cy="140" r="10" fill="#d4a82e" stroke="#8d6e1a" stroke-width="2"/>'
             + art.laurel_wreath(500, 120, 32) +
             '<text x="450" y="142" text-anchor="middle" font-size="11" font-family="Georgia, serif" fill="#5d4a2a" font-weight="bold">OLIVER</text><text x="555" y="142" text-anchor="middle" font-size="10" font-family="Georgia, serif" fill="#5d4a2a" font-weight="bold">FOUNDER</text>')
    # central mosaic
    cx, cy = MOSAIC
    ring = "".join(f'<ellipse cx="{cx + 66 * math.cos(a / 18 * 6.2832):.1f}" '
                   f'cy="{cy + 66 * math.sin(a / 18 * 6.2832):.1f}" rx="7" ry="3" fill="#c9a227" '
                   f'transform="rotate({a * 20 + 90} {cx + 66 * math.cos(a / 18 * 6.2832):.1f} '
                   f'{cy + 66 * math.sin(a / 18 * 6.2832):.1f})"/>' for a in range(18))
    g.append(f'<rect x="{cx - 105}" y="{cy - 92}" width="210" height="184" fill="#e8dcc6" stroke="#3d5a80" stroke-width="5"/>'
             f'<rect x="{cx - 95}" y="{cy - 82}" width="190" height="164" fill="none" stroke="#c9a227" stroke-width="2" stroke-dasharray="6 3"/>'
             f'<circle cx="{cx}" cy="{cy}" r="74" fill="#f3e6c8" stroke="#c9a227" stroke-width="3"/>' + ring +
             f'<circle cx="{cx}" cy="{cy}" r="56" fill="url(#med)" stroke="#c9a227" stroke-width="3"/>')
    for (x, y) in ((300, 262), (700, 262), (300, 560), (700, 560)):   # olive pots
        g.append(f'<circle cx="{x}" cy="{y}" r="13" fill="#b07a3c"/><circle cx="{x}" cy="{y - 6}" r="17" fill="#6f8f45" opacity="0.95"/>')
    # front pediment, front columns and steps
    g.append('<polygon points="215,575 785,575 770,600 230,600" fill="#efe6d6" stroke="#b9a37c" stroke-width="2"/>'
             '<polygon points="500,566 520,575 480,575" fill="#c9a227"/>')
    for x in range(250, 770, 52):
        g.append(f'<circle cx="{x + 4}" cy="{644}" r="14" fill="#000" opacity="0.15"/>'
                 f'<circle cx="{x}" cy="640" r="14" fill="#f7f1e6" stroke="#bfae8c" stroke-width="2"/>')
    g.append("".join(f'<rect x="{225 - k * 6}" y="{664 + k * 12}" width="{550 + k * 12}" height="12" fill="{"#ece3d3" if k % 2 else "#e2d6c2"}" stroke="#cdbd9e"/>'
                     for k in range(5)))
    return "".join(g)


def _look(name: str) -> dict:
    c = cards.CAST[name]
    return {"build": c[4], "eyes": c[5], "hair": c[6], "sash": c[7]}


def _station(name: str, x: float, y: float, title: str, m: dict, awake: bool) -> str:
    color = art.TYPE_COLORS.get((m or {}).get("type"), "#757575")
    subj = (m or {}).get("subject") or "resting until the next run"
    w = 140
    px, py = x - w / 2, y + 12
    plaque = (f'<rect x="{px}" y="{py}" width="{w}" height="42" rx="5" fill="{art.NAVY}" stroke="{art.GOLD}" stroke-width="2" opacity="0.93"/>'
              f'<text x="{x}" y="{py + 14}" text-anchor="middle" font-size="11" font-family="Georgia, serif" font-weight="bold" fill="#f5e6b8">{escape(title.upper())}</text>'
              f'<text x="{x}" y="{py + 27}" text-anchor="middle" font-size="9" fill="#e8eef7">{art.t(subj, 27)}</text>'
              f'<circle cx="{px + 10}" cy="{py + 35}" r="4" fill="{color}"><animate attributeName="opacity" values="1;0.3;1" dur="1.3s" repeatCount="indefinite"/></circle>'
              f'<text x="{px + 18}" y="{py + 38}" font-size="8.5" fill="#cfd8e6">{escape((m or {}).get("type", "idle"))} '
              f'{escape(((m or {}).get("ts") or "")[11:16])} {("→ " + escape(m["to"])) if m else ""}</text>')
    if not awake:
        z = (f'<text x="{x + 12}" y="{y - 70}" font-size="14" fill="#3949ab" font-weight="bold">z'
             f'<animate attributeName="y" values="{y - 62};{y - 92}" dur="2.6s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="1;0" dur="2.6s" repeatCount="indefinite"/></text>')
        return (f'<g class="minion" data-agent="{name}" style="cursor:pointer"><title>{escape(cards.CAST[name][1])} {escape(cards.CAST[name][2])}: click for the card</title>'
                + plaque + art.helper(x, y, 1.0, awake=False, **_look(name)) + z + '</g>')
    # awake: walk to the mosaic with a scroll and back, forever
    mx, my = MOSAIC
    tx, ty = x + (mx - x) * 0.55, y + (my - y) * 0.55
    dur = 7 + (hash(name) % 4)
    walker = (f'<g><animateMotion dur="{dur}s" repeatCount="indefinite" path="M0,0 L{tx - x:.0f},{ty - y:.0f} L0,0" '
              'keyPoints="0;1;1;0;0" keyTimes="0;0.4;0.55;0.95;1" calcMode="linear"/>'
              '<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0" dur="0.45s" repeatCount="indefinite"/>'
              + art.helper(x, y, 1.0, awake=True, carry=True, **_look(name)) + '</g></g>')
    return (f'<g class="minion" data-agent="{name}" style="cursor:pointer"><title>{escape(cards.CAST[name][1])} {escape(cards.CAST[name][2])}: click for the card</title>'
            + plaque + walker + '</g>')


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
    for x, title, eq, ret, sub in ((330, "LONG-TERM BOT", risk.get("end"), risk.get("return"), strat),
                                   (670, "DAY-TRADER BOT", dt_eq, dt_ret, "")):
        col = "#2e7d32" if (ret or 0) >= 0 else "#c62828"
        key = "LONG" if x < 500 else "DAY"
        out.append(f'<g class="minion" data-agent="{key}" style="cursor:pointer"><title>{escape(cards.CAST[key][1])} {escape(cards.CAST[key][2])}: click for the card</title>'
                   f'<g transform="translate({x},715)"><g>'
                   '<animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.5s" repeatCount="indefinite"/>'
                   + art.helper(0, -4, 0.9, awake=True, **_look(key)) + '</g>'
                   f'<rect x="-78" y="2" width="156" height="44" rx="5" fill="{art.NAVY}" stroke="{art.GOLD}" stroke-width="2"/>'
                   f'<text x="0" y="16" text-anchor="middle" font-size="10" font-family="Georgia, serif" font-weight="bold" fill="#f5e6b8">{title}</text>'
                   f'<text x="0" y="31" text-anchor="middle" font-size="13" fill="{"#a5d6a7" if (ret or 0) >= 0 else "#ef9a9a"}">'
                   f'{"$" + format(eq, ",.0f") if eq else "no data"} {"(" + format(ret, "+.2%") + ")" if ret is not None else ""}</text>'
                   f'<text x="0" y="42" text-anchor="middle" font-size="7.5" fill="#cfd8e6">{art.t(sub, 40)}</text></g></g>')
        del col
    return "".join(out)


def _medallion(status: dict) -> str:
    cx, cy = MOSAIC
    risk = (status.get("risk") or {}).get("account") or {}
    q = (status.get("scorecard") or {}).get("quarter") or {}
    eq = risk.get("end")
    return (f'<text x="{cx}" y="{cy - 18}" text-anchor="middle" font-size="11" font-family="Georgia, serif" fill="#f5e6b8">TREASURY</text>'
            f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="17" font-family="Georgia, serif" font-weight="bold" fill="#fff">'
            f'{"$" + format(eq, ",.0f") if eq else "—"}</text>'
            f'<text x="{cx}" y="{cy + 22}" text-anchor="middle" font-size="9" fill="#e0e8f5">paper · to {escape(str(q.get("end", "?")))}</text>')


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
    # braziers
    for x, y in ((290, 190), (720, 168), (250, 596), (750, 596)):
        p.append(art.flame(x, y, 0.9))
    p.append(_medallion(status))
    # Oliver's inbox at the statue
    p.append(f'<circle cx="526" cy="110" r="10" fill="#c62828"/><text x="526" y="114" text-anchor="middle" font-size="11" fill="#fff">{len(needs)}</text>')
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
    # banner
    p.append(f'<rect x="250" y="40" width="500" height="58" rx="8" fill="{art.NAVY}" stroke="{art.GOLD}" stroke-width="3"/>'
             '<text x="500" y="64" text-anchor="middle" font-size="20" font-family="Georgia, serif" font-weight="bold" fill="#f5e6b8" letter-spacing="2">TEMPLE OF THE FIRM</text>'
             f'<text x="500" y="84" text-anchor="middle" font-size="10" fill="#dfe6f2">PAPER ONLY · last run {escape(run_day or "never")} · {len(msgs)} messages</text>'
             f'<circle cx="180" cy="56" r="10" fill="{ks_col}"><animate attributeName="opacity" values="1;0.35;1" dur="1.4s" repeatCount="indefinite"/></circle>'
             f'<text x="180" y="80" text-anchor="middle" font-size="9" fill="#2b2b2b" font-weight="bold">KILL SWITCH</text>'
             f'<text x="180" y="91" text-anchor="middle" font-size="8.5" fill="#2b2b2b">{ks_txt}</text>'
             f'<circle cx="820" cy="56" r="10" fill="{g_col}"/>'
             '<text x="820" y="80" text-anchor="middle" font-size="9" fill="#2b2b2b" font-weight="bold">PAPER GUARD</text>'
             f'<text x="820" y="91" text-anchor="middle" font-size="8.5" fill="#2b2b2b">{escape(guard)}</text>')
    p.append('<text x="500" y="812" text-anchor="middle" font-size="9.5" fill="#1d2a12">Walking helpers worked in the last run; '
             'sleeping ones had nothing new. Flying scrolls = the latest messages (green report, orange alert, red veto, purple proposal). '
             'Read-only: nothing here can trade.</text>')
    p.append("</svg>")
    return "\n".join(p)


def write() -> str:
    from . import hierarchy
    NOTES.mkdir(parents=True, exist_ok=True)
    (NOTES / "Firm Office.svg").write_text(render())
    (NOTES / "Firm Hierarchy.svg").write_text(hierarchy.render())
    cards.write()
    gallery = "\n".join(f"![[Cards/{a}.svg|200]]" for a in cards.CAST)
    (NOTES / "04 - Firm Office.md").write_text(
        "---\ncategories:\n  - \"[[Bot docs]]\"\ntags: [firm, office]\ncssclasses: [wide-page]\n---\n"
        "# Temple of the Firm\n\n"
        "The firm at work, animated, redrawn after every run (weekdays after the US close) and brought into the vault "
        "within minutes. Read-only and paper only: nothing here can trade.\n\n![[Firm Office.svg]]\n\n"
        "## The gods of the firm\n\nWho answers to whom, with each agent's latest word.\n\n![[Firm Hierarchy.svg]]\n\n"
        "## The cards\n\nIn the Firm tab, click any worker in the temple to pop up its card.\n\n" + gallery + "\n")
    return "Quant Firm/Firm Office.svg"
