"""The Gods of the Firm: the chain of command drawn as an Olympus-style family tree (gold oval portraits with laurel,
navy plaques, gold connecting lines). Each plaque shows the agent's latest message from the bus with a pulsing dot.
Animated SVG only; read-only; nothing here can trade."""
from __future__ import annotations

from html import escape
from typing import Dict, List

from . import art, bus

W, H = 1000, 1090
# key: (x, y, title, subtitle)
NODES = {
    "OWNER": (500, 170, "OLIVER", "Founder · final say"),
    "GUARD": (170, 200, "PAPER GUARD", "Stops all if a key is live"),
    "CIO": (500, 400, "CIO", "Runs the day · proposes"),
    "RISK": (830, 380, "RISK", "Independent veto"),
    "SKEPTIC": (170, 400, "SKEPTIC", "Audits every idea · veto"),
    "DATA": (870, 650, "DATA QUALITY", "Checks the prices"),
    "RESEARCH": (130, 650, "RESEARCH", "Tests strategies"),
    "EXECUTION": (380, 650, "TRADE DESK", "Orders, fills, review"),
    "THEMES": (625, 650, "THEME WATCH", "Watches the baskets"),
    "LONG": (380, 880, "LONG-TERM BOT", "Alpaca paper · monthly"),
    "DAY": (620, 880, "DAY-TRADER BOT", "Alpaca paper · intraday"),
}
LINKS = [("OWNER", "CIO"), ("OWNER", "RISK"), ("OWNER", "GUARD"), ("CIO", "RESEARCH"), ("CIO", "EXECUTION"),
         ("CIO", "THEMES"), ("CIO", "DATA"), ("CIO", "SKEPTIC"), ("EXECUTION", "LONG"), ("EXECUTION", "DAY")]
SASH = {"OWNER": "#6a1b9a", "CIO": "#9b1b30", "RISK": "#c62828", "GUARD": "#ef6c00", "RESEARCH": "#1565c0",
        "EXECUTION": "#2e7d32", "THEMES": "#5d4037", "SKEPTIC": "#37474f", "DATA": "#6d4c41", "LONG": "#00695c", "DAY": "#00695c"}


def _line(a: str, b: str) -> str:
    x1, y1 = NODES[a][:2]
    x2, y2 = NODES[b][:2]
    y1b, y2t = y1 + 92, y2 - 70
    if a == "CIO" and b == "SKEPTIC":
        return (f'<path d="M{x1 - 58},{y1} H{x2 + 58}" fill="none" stroke="{art.GOLD}" stroke-width="3" stroke-dasharray="8 5"/>')
    if a == "OWNER" and b in ("RISK", "GUARD"):
        return (f'<path d="M{x1 + (58 if x2 > x1 else -58)},{y1} H{x2} V{y2t}" fill="none" stroke="{art.GOLD}" stroke-width="3" '
                f'stroke-dasharray="{"8 5" if b == "GUARD" else "none"}"/>')
    mid = (y1b + y2t) / 2
    return f'<path d="M{x1},{y1b} V{mid} H{x2} V{y2t}" fill="none" stroke="{art.GOLD}" stroke-width="3"/>'


def _node(key: str, m: dict) -> str:
    x, y, title, sub = NODES[key]
    awake = bool(m)
    color = art.TYPE_COLORS.get((m or {}).get("type"), "#9e9e9e")
    status = (f'{escape(m.get("type", ""))} {escape((m.get("ts") or "")[5:16].replace("T", " "))} · {art.t(m.get("subject", ""), 16)}'
              if m else "no word yet")
    portrait = (f'<ellipse cx="{x}" cy="{y}" rx="56" ry="66" fill="#f6efe0" stroke="{art.GOLD}" stroke-width="6"/>'
                f'<ellipse cx="{x}" cy="{y}" rx="48" ry="58" fill="none" stroke="#8d6e1a" stroke-width="1.5"/>'
                f'<clipPath id="cp-{key}"><ellipse cx="{x}" cy="{y}" rx="47" ry="57"/></clipPath>'
                f'<g clip-path="url(#cp-{key})"><rect x="{x - 50}" y="{y - 60}" width="100" height="120" fill="#cfe0ef"/>'
                + art.helper(x, y + 50, 1.25, awake=True, sash=SASH.get(key, "#9b1b30")) + '</g>')
    branches = (f'<path d="M{x - 64},{y + 50} Q{x - 82},{y} {x - 58},{y - 52}" fill="none" stroke="#4e7a2f" stroke-width="3"/>'
                f'<path d="M{x + 64},{y + 50} Q{x + 82},{y} {x + 58},{y - 52}" fill="none" stroke="#4e7a2f" stroke-width="3"/>'
                + "".join(f'<ellipse cx="{x + sx * (70 - abs(k - 3) * 3)}" cy="{y + 40 - k * 16}" rx="8" ry="4" fill="#5d8a3a" '
                          f'transform="rotate({sx * (-40 + k * 8)} {x + sx * (70 - abs(k - 3) * 3)} {y + 40 - k * 16})"/>'
                          for sx in (-1, 1) for k in range(6)))
    plaque = (f'<rect x="{x - 92}" y="{y + 70}" width="184" height="52" rx="6" fill="{art.NAVY}" stroke="{art.GOLD}" stroke-width="2.5"/>'
              f'<text x="{x}" y="{y + 88}" text-anchor="middle" font-size="14" font-family="Georgia, serif" font-weight="bold" '
              f'fill="#f5e6b8" letter-spacing="1">{escape(title)}</text>'
              f'<text x="{x}" y="{y + 101}" text-anchor="middle" font-size="9.5" fill="#dfe6f2">{escape(sub)}</text>'
              f'<circle cx="{x - 82}" cy="{y + 113}" r="4" fill="{color}">'
              + ('<animate attributeName="opacity" values="1;0.25;1" dur="1.2s" repeatCount="indefinite"/>' if awake else "")
              + f'</circle><text x="{x - 74}" y="{y + 116}" font-size="8.5" fill="#cfd8e6">{status}</text>')
    return f'<g>{branches}{portrait}{plaque}</g>'


def render(msgs: List[dict] = None) -> str:
    msgs = bus.read() if msgs is None else msgs
    last: Dict[str, dict] = {}
    for m in msgs:
        last[m["from"]] = m
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         '<defs><radialGradient id="parch" cx="50%" cy="40%"><stop offset="0" stop-color="#fbf5e6"/>'
         '<stop offset="1" stop-color="#e9dbbc"/></radialGradient>' + art.DEFS + '</defs>',
         f'<rect width="{W}" height="{H}" fill="url(#parch)"/>',
         f'<rect x="12" y="12" width="{W - 24}" height="{H - 24}" fill="none" stroke="{art.GOLD}" stroke-width="4"/>',
         f'<rect x="22" y="22" width="{W - 44}" height="{H - 44}" fill="none" stroke="{art.GOLD}" stroke-width="1.5" stroke-dasharray="10 4 2 4"/>',
         '<text x="500" y="58" text-anchor="middle" font-size="28" font-family="Georgia, serif" font-weight="bold" '
         f'fill="{art.NAVY}" letter-spacing="4">THE GODS OF THE FIRM</text>']
    p += [_line(a, b) for a, b in LINKS]
    # message pulses travelling down the chain of command
    for i, (a, b) in enumerate(LINKS):
        x1, y1 = NODES[a][:2]
        x2, y2 = NODES[b][:2]
        p.append(f'<circle r="5" fill="{art.GOLD}" stroke="#fff" stroke-width="1.5">'
                 f'<animateMotion dur="4s" begin="{i * 0.5}s" repeatCount="indefinite" '
                 f'path="M{x1},{y1 + 92} V{(y1 + 92 + y2 - 70) / 2} H{x2} V{y2 - 70}"/></circle>'
                 if not (a == "OWNER" and b in ("RISK", "GUARD")) else "")
    bot_msg = last.get("EXECUTION")
    for key in NODES:
        p.append(_node(key, bot_msg if key in ("LONG", "DAY") else last.get(key)))
    p.append(f'<text x="500" y="{H - 34}" text-anchor="middle" font-size="10" fill="#5d4a2a">Solid gold lines: who reports to '
             'whom. Risk and the Paper Guard answer to Oliver directly and can stop anything. Gold dots: messages moving '
             'down the chain. Paper only; nothing here can trade.</text>')
    p.append("</svg>")
    return "\n".join(p)
