"""The Firm Office: an animated cartoon of the firm at work, redrawn on every run (read-only, paper only).

Writes 'Quant Firm/Firm Office.svg' and the note 'Quant Firm/04 - Firm Office.md' that embeds it. The picture
animates by itself (SVG/SMIL, no scripts, no plugin): agents who worked in the latest run type at their desks,
their screens scroll, and the latest messages on the bus travel as envelopes from desk to desk (and to Oliver's
mailbox); agents with nothing new sleep. On the trading floor the two paper bots blink, a ticker tape scrolls the
latest fills, and the long-term account's equity line draws itself. The wall lights show the kill switch and the
paper guard. The vault's Bot/ mirror brings the new picture in after each run. Nothing here can trade.
"""
from __future__ import annotations

import csv
import json
from html import escape
from typing import Dict, List, Optional, Tuple

from . import bus
from .paths import FIRM_STATE, NOTES, STATE

W, H = 1000, 660
COLORS = {"REPORT": "#43a047", "REQUEST": "#1e88e5", "PROPOSAL": "#8e24aa", "VETO": "#e53935", "ALERT": "#fb8c00",
          "DECISION": "#3949ab"}
DESKS = [("GUARD", 60, 80, "Paper Guard"), ("CIO", 395, 80, "Chief Investment Officer"), ("RISK", 730, 80, "Risk (veto)"),
         ("RESEARCH", 60, 290, "Research"), ("EXECUTION", 395, 290, "Execution"), ("REVIEW", 730, 290, "Review")]
OWNER_XY = (965, 262)
LOOP = 16.0          # seconds for one round of envelopes


def _t(s, n: int) -> str:
    s = str(s or "")
    return escape(s if len(s) <= n else s[: n - 1] + "…")


def _centre(name: str) -> Tuple[float, float]:
    if name == "OWNER":
        return OWNER_XY
    for d, x, y, _ in DESKS:
        if d == name:
            return x + 105, y + 95
    return W / 2, 40


def _agent(x: float, y: float, color: str, awake: bool, alarm: bool) -> str:
    """A little person at a desk. Awake: bobs and types. Asleep: head down, Zzz."""
    if awake:
        body = (f'<g transform="translate({x},{y})">'
                '<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -2;0 0" dur="0.9s" repeatCount="indefinite"/>'
                '<circle cx="0" cy="-36" r="13" fill="#ffd8b1" stroke="#333"/>'
                '<circle cx="-4" cy="-38" r="1.7" fill="#333"/><circle cx="4" cy="-38" r="1.7" fill="#333"/>'
                '<path d="M-4 -31 Q0 -28 4 -31" stroke="#333" fill="none"/>'
                f'<rect x="-14" y="-23" width="28" height="27" rx="7" fill="{color}" stroke="#333"/></g>'
                '<rect x="10" y="-12" width="16" height="5" rx="2" fill="#ffd8b1" stroke="#333">'
                '<animateTransform attributeName="transform" type="rotate" values="0 10 -10;-14 10 -10;0 10 -10" dur="0.35s" repeatCount="indefinite"/></rect>'
                '<rect x="10" y="-4" width="16" height="5" rx="2" fill="#ffd8b1" stroke="#333">'
                '<animateTransform attributeName="transform" type="rotate" values="-12 10 -2;0 10 -2;-12 10 -2" dur="0.35s" repeatCount="indefinite"/></rect>'
                '</g>')
    else:
        body = (f'<g transform="translate({x},{y})">'
                '<g transform="rotate(25 0 -20)"><circle cx="0" cy="-34" r="13" fill="#ffd8b1" stroke="#333"/>'
                '<path d="M-7 -36 h5 M2 -36 h5" stroke="#333"/></g>'
                f'<rect x="-14" y="-21" width="28" height="25" rx="7" fill="{color}" stroke="#333"/>'
                '<text x="12" y="-50" font-size="13" fill="#5c6bc0">z'
                '<animate attributeName="y" values="-46;-70" dur="2.5s" repeatCount="indefinite"/>'
                '<animate attributeName="opacity" values="1;0" dur="2.5s" repeatCount="indefinite"/></text>'
                '<text x="20" y="-56" font-size="10" fill="#5c6bc0">z'
                '<animate attributeName="y" values="-52;-78" dur="2.5s" begin="1.2s" repeatCount="indefinite"/>'
                '<animate attributeName="opacity" values="1;0" dur="2.5s" begin="1.2s" repeatCount="indefinite"/></text></g>')
    if alarm:
        body += (f'<circle cx="{x + 150}" cy="{y - 60}" r="8" fill="#e53935">'
                 '<animate attributeName="opacity" values="1;0.15;1" dur="0.6s" repeatCount="indefinite"/></circle>')
    return body


def _screen(x: float, y: float, awake: bool, kind: str, ts: str) -> str:
    cid = f"scr{int(x)}{int(y)}"
    lines = "".join(f'<rect x="{x + 8}" y="{y + 10 + 9 * k}" width="{40 + (k * 23) % 50}" height="3" fill="#a5d6a7"/>'
                    for k in range(12))
    scroll = ('<animateTransform attributeName="transform" type="translate" values="0 0;0 -54" dur="3s" '
              'repeatCount="indefinite"/>') if awake else ""
    return (f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="110" height="60" rx="4"/></clipPath>'
            f'<rect x="{x}" y="{y}" width="110" height="60" rx="4" fill="{"#1b5e20" if awake else "#37474f"}" stroke="#222"/>'
            f'<g clip-path="url(#{cid})" opacity="{0.55 if awake else 0.15}"><g>{scroll}{lines}</g></g>'
            f'<rect x="{x + 6}" y="{y + 40}" width="98" height="16" rx="3" fill="#000" opacity="0.45"/>'
            f'<text x="{x + 55}" y="{y + 52}" text-anchor="middle" fill="#fff" font-size="10">{escape(kind)} {escape(ts)}</text>')


def _desk(name: str, x: int, y: int, title: str, m: Optional[dict], awake: bool) -> str:
    color = COLORS.get((m or {}).get("type"), "#9e9e9e")
    alarm = bool(m) and m.get("type") in ("VETO", "ALERT")
    subj = (m or {}).get("subject") or "nothing new: asleep until the next run"
    return (f'<g><rect x="{x}" y="{y}" width="210" height="180" rx="14" fill="#fffdf5" stroke="#b0bec5"/>'
            f'<text x="{x + 105}" y="{y + 22}" text-anchor="middle" font-weight="bold" font-size="14">{escape(title)}</text>'
            + _screen(x + 88, y + 36, awake, (m or {}).get("type", "idle"), ((m or {}).get("ts") or "")[11:16])
            + _agent(x + 48, y + 100, color, awake, alarm) +
            f'<rect x="{x + 10}" y="{y + 104}" width="190" height="9" rx="2" fill="#8d6e63"/>'
            f'<text x="{x + 10}" y="{y + 132}" font-size="11">{_t(subj, 35)}</text>'
            f'<text x="{x + 10}" y="{y + 147}" font-size="11">{_t(subj[35:], 35)}</text>'
            f'<text x="{x + 10}" y="{y + 168}" font-size="10" fill="#78909c">{"to " + escape(m["to"]) if m else ""}</text></g>')


def _envelopes(msgs: List[dict]) -> str:
    """The latest messages travel from sender to receiver, one after another, forever."""
    recent = [m for m in msgs if m.get("from") != m.get("to")][-8:]
    if not recent:
        return ""
    slot = LOOP / len(recent)
    out = []
    for i, m in enumerate(recent):
        (x1, y1), (x2, y2) = _centre(m["from"]), _centre(m["to"])
        mx, my = (x1 + x2) / 2, min(y1, y2) - 40
        a, b = i * slot / LOOP, min(1.0, (i * slot + slot * 0.85) / LOOP)
        color = COLORS.get(m.get("type"), "#757575")
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{max(0, a - 0.001):.4f};{a:.4f};{max(a, b - 0.01):.4f};{b:.4f};1" dur="{LOOP}s" repeatCount="indefinite"/>'
            f'<animateMotion dur="{LOOP}s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;{a:.4f};{b:.4f};1" '
            f'calcMode="linear" path="M{x1:.0f},{y1:.0f} Q{mx:.0f},{my:.0f} {x2:.0f},{y2:.0f}"/>'
            f'<rect x="-13" y="-9" width="26" height="18" rx="3" fill="#fff" stroke="{color}" stroke-width="2.5"/>'
            f'<path d="M-13 -9 L0 2 L13 -9" fill="none" stroke="{color}" stroke-width="2"/>'
            f'<text x="0" y="-14" text-anchor="middle" font-size="9" fill="{color}" font-weight="bold">{escape(m.get("type", ""))}</text></g>')
    return "".join(out)


def _equity_line(x: float, y: float, w: float, h: float) -> str:
    p = STATE / "equity.csv"
    if not p.exists():
        return ""
    with open(p) as f:
        vals = [float(r["equity"]) for r in csv.DictReader(f)][-40:]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    pts = " ".join(f"{x + w * i / (len(vals) - 1):.1f},{y + h - h * (v - lo) / span:.1f}" for i, v in enumerate(vals))
    color = "#2e7d32" if vals[-1] >= vals[0] else "#c62828"
    return (f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-dasharray="600" stroke-dashoffset="600">'
            '<animate attributeName="stroke-dashoffset" values="600;0;0" keyTimes="0;0.6;1" dur="6s" repeatCount="indefinite"/></polyline>')


def _ticker(x: float, y: float, w: float) -> str:
    try:
        fills = json.loads((STATE / "broker_fills.json").read_text())[-8:]
    except Exception:  # noqa: BLE001
        fills = []
    text = "   ·   ".join(f"{f['date']} {f['side']} {f['asset']} ${float(f['value']):,.0f}" for f in reversed(fills)) \
        or "no fills yet"
    return (f'<clipPath id="tape"><rect x="{x}" y="{y - 14}" width="{w}" height="20"/></clipPath>'
            f'<rect x="{x}" y="{y - 14}" width="{w}" height="20" fill="#263238"/>'
            f'<g clip-path="url(#tape)"><text x="{x + w}" y="{y}" font-size="12" fill="#ffeb3b" font-family="Menlo, monospace">'
            f'{escape(text)}<animate attributeName="x" values="{x + w};{x - 8 * len(text)}" dur="{max(12, len(text) // 6)}s" '
            'repeatCount="indefinite"/></text></g>')


def render(status: dict = None, msgs: List[dict] = None) -> str:
    if status is None:
        p = FIRM_STATE / "status.json"
        status = json.loads(p.read_text()) if p.exists() else {}
    msgs = bus.read() if msgs is None else msgs
    run_day = str(status.get("date") or "")
    last: Dict[str, dict] = {}
    for m in msgs:
        last[m["from"]] = m
    risk = (status.get("risk") or {}).get("account") or {}
    halts = (status.get("risk") or {}).get("stops_present") or {}
    any_stop, breach = any(halts.values()), (status.get("risk") or {}).get("breach")
    guard = str(status.get("guard", "?"))
    q = (status.get("scorecard") or {}).get("quarter") or {}
    try:
        dt = json.loads((STATE / "daytrade_live.json").read_text())
        dt_eq = dt["days"][-1]["equity"] if dt.get("days") else None
        dt_start = dt.get("start_equity")
    except Exception:  # noqa: BLE001
        dt_eq = dt_start = None
    try:
        lt_strategy = json.loads((STATE / "last_run.json").read_text()).get("strategy", "")
    except Exception:  # noqa: BLE001
        lt_strategy = ""
    ks_color = "#e53935" if any_stop else ("#fb8c00" if breach else "#43a047")
    ks_text = "HALTED" if any_stop else ("limit breached (no halt)" if breach else "armed")
    g_color = "#43a047" if guard.startswith("PASS") else ("#e53935" if guard == "STOP" else "#9e9e9e")
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#e3eaf0"/>',
         '<rect width="1000" height="62" fill="#37474f"/>',
         '<text x="20" y="28" fill="#fff" font-size="19" font-weight="bold">Financial Brain · Quant Firm office (PAPER ONLY)</text>',
         f'<text x="20" y="50" fill="#cfd8dc" font-size="12">Last run {escape(run_day or "never")} · quarter {escape(str(q.get("start", "?")))} to '
         f'{escape(str(q.get("end", "?")))} · {len(msgs)} messages on the bus</text>',
         '<g transform="translate(560,31)"><circle r="20" fill="#fff" stroke="#90a4ae" stroke-width="2"/>'
         '<line y2="-14" stroke="#333" stroke-width="2"><animateTransform attributeName="transform" type="rotate" values="0;360" dur="60s" repeatCount="indefinite"/></line>'
         '<line y2="-9" stroke="#333" stroke-width="3"><animateTransform attributeName="transform" type="rotate" values="0;360" dur="720s" repeatCount="indefinite"/></line></g>',
         f'<circle cx="615" cy="31" r="10" fill="{ks_color}"><animate attributeName="opacity" values="1;0.35;1" dur="1.4s" repeatCount="indefinite"/></circle>',
         f'<text x="631" y="36" fill="#fff" font-size="12">Kill switch: {ks_text}</text>',
         f'<circle cx="845" cy="31" r="10" fill="{g_color}"/>',
         f'<text x="861" y="36" fill="#fff" font-size="12">Paper guard: {escape(guard)}</text>']
    for name, x, y, title in DESKS:
        m = last.get(name)
        awake = bool(m) and (m.get("ts") or "")[:10] == run_day
        p.append(_desk(name, x, y, title, m, awake))
    ox, oy = OWNER_XY
    needs = status.get("needs_owner") or []
    p.append(f'<g><rect x="{ox - 24}" y="{oy - 18}" width="48" height="36" rx="6" fill="#6a1b9a"/>'
             f'<text x="{ox}" y="{oy + 5}" text-anchor="middle" fill="#fff" font-size="11" font-weight="bold">Oliver</text>'
             f'<circle cx="{ox + 22}" cy="{oy - 18}" r="10" fill="#e53935"/>'
             f'<text x="{ox + 22}" y="{oy - 14}" text-anchor="middle" fill="#fff" font-size="11">{len(needs)}</text></g>')
    p.append(_envelopes(msgs))
    p.append('<rect x="0" y="485" width="1000" height="175" fill="#cfd8dc"/>'
             '<text x="20" y="506" font-size="13" font-weight="bold" fill="#37474f">Trading floor (Alpaca paper accounts)</text>')
    p.append(_ticker(330, 506, 650))
    lt_end, lt_ret, dd = risk.get("end"), risk.get("return"), risk.get("current_drawdown")
    floor = [("Long-term bot", 40, lt_end, lt_ret, f"drawdown {dd:.1%}" if dd is not None else "", lt_strategy, True),
             ("Day-trader bot", 520, dt_eq, (dt_eq / dt_start - 1) if dt_eq and dt_start else None, "", "", False)]
    for title, x, eq, ret, extra, strat, line in floor:
        pc = "#2e7d32" if (ret or 0) >= 0 else "#c62828"
        p.append(f'<g><rect x="{x}" y="518" width="440" height="116" rx="12" fill="#fff" stroke="#90a4ae"/>'
                 f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0" dur="1.6s" repeatCount="indefinite"/>'
                 f'<rect x="{x + 15}" y="545" width="46" height="52" rx="8" fill="#90a4ae" stroke="#333"/>'
                 f'<rect x="{x + 22}" y="555" width="32" height="14" rx="3" fill="#263238"/>'
                 f'<circle cx="{x + 30}" cy="562" r="4" fill="#00e5ff"><animate attributeName="opacity" values="1;0;1" dur="0.8s" repeatCount="indefinite"/></circle>'
                 f'<circle cx="{x + 46}" cy="562" r="4" fill="#00e5ff"><animate attributeName="opacity" values="0;1;0" dur="0.8s" repeatCount="indefinite"/></circle>'
                 f'<line x1="{x + 38}" y1="545" x2="{x + 38}" y2="534" stroke="#333"/><circle cx="{x + 38}" cy="532" r="4" fill="#e53935">'
                 '<animate attributeName="fill" values="#e53935;#ffeb3b;#e53935" dur="1s" repeatCount="indefinite"/></circle></g>'
                 f'<text x="{x + 75}" y="545" font-size="13" font-weight="bold">{escape(title)}</text>'
                 f'<text x="{x + 75}" y="568" font-size="18" fill="{pc}">{"$" + format(eq, ",.0f") if eq else "no data"} '
                 f'{"(" + format(ret, "+.2%") + ")" if ret is not None else ""}</text>'
                 f'<text x="{x + 75}" y="586" font-size="11">{escape(extra)}</text>'
                 f'<text x="{x + 75}" y="602" font-size="10" fill="#546e7a">{_t(strat, 60)}</text>'
                 + (_equity_line(x + 290, 535, 135, 60) if line else "") + '</g>')
    p.append('<text x="20" y="652" font-size="10" fill="#546e7a">Envelopes = the latest messages between agents '
             '(green report, orange alert, red veto, purple proposal). Sleeping agents had nothing new in the last run. '
             'Read-only picture: nothing here can trade.</text>')
    p.append("</svg>")
    return "\n".join(p)


def write() -> str:
    NOTES.mkdir(parents=True, exist_ok=True)
    (NOTES / "Firm Office.svg").write_text(render())
    (NOTES / "04 - Firm Office.md").write_text(
        "---\ncategories:\n  - \"[[Bot docs]]\"\ntags: [firm, office]\n---\n# Firm Office\n\n"
        "The firm at work, animated. Redrawn after every run (weekdays after the US close) and brought into the vault by "
        "the Bot mirror within minutes. Read-only: nothing here can trade.\n\n![[Firm Office.svg]]\n\n"
        "Embed it anywhere in the Financial Brain, such as the home page: `![[Firm Office.svg]]`\n")
    return "Quant Firm/Firm Office.svg"
