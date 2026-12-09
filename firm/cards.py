"""Player cards for the firm's workers: a retro sticker-album card per agent (yellow bands, framed portrait, badge
corner) with an original toga helper, a made-up Roman name, a title tied to the role and live stats from the bus.
Writes 'Quant Firm/Cards/<AGENT>.svg'. The Firm tab in Obsidian opens one when a worker is clicked. Read-only."""
from __future__ import annotations

import json
from html import escape
from typing import Dict, List

from . import art, bus
from .paths import FIRM_STATE, NOTES, STATE

TEAM = "QUANT FIRM"
# agent: (number, first line of name, second line, title, build, eyes, hair, sash)
CAST = {
    "CIO": (1, "GAIUS DECIMUS", "CAPITOLINUS", "Praefectus of Investments", "tall", 2, "combed", "#9b1b30"),
    "RISK": (2, "LUCIUS CAUTUS", "MAXIMUS", "Censor of Risk · holds the veto", "medium", 1, "buzz", "#c62828"),
    "RESEARCH": (3, "MARCUS PROBATUS", "SCRUTATOR", "Augur of Research", "short", 2, "spiky", "#1565c0"),
    "EXECUTION": (4, "TITUS CELER", "MERCATOR", "Quaestor of the Trade Desk · orders, fills and their review", "medium", 2, "mohawk", "#2e7d32"),
    "THEMES": (5, "QUINTUS SPECULATOR", "ASTRORUM", "Watcher of the Theme Baskets", "short", 1, "sprout", "#5d4037"),
    "GUARD": (6, "SEPTIMUS CUSTOS", "CHARTAE", "Centurion of the Paper Guard", "tall", 1, "bald", "#ef6c00"),
    "SKEPTIC": (9, "GNAEUS DUBITANS", "SEVERUS", "Advocatus Diaboli · audits every idea", "medium", 1, "combed", "#37474f"),
    "DATA": (10, "PUBLIUS NUMERIUS", "VERAX", "Curator of the Data", "short", 2, "buzz", "#6d4c41"),
    "LONG": (7, "AULUS LONGINUS", "PATIENS", "Legate of the Long Term (bot)", "tall", 2, "sprout", "#00695c"),
    "DAY": (8, "DIURNUS", "VELOX", "Gladiator of the Day (bot)", "short", 2, "spiky", "#00838f"),
}
CW, CH = 320, 470


def badge(x: float, y: float) -> str:
    """The firm's own badge: a navy shield with gold QF and a laurel. Not any real club's mark."""
    return (f'<g transform="translate({x},{y})">'
            '<path d="M-26 -30 H26 V2 Q26 22 0 32 Q-26 22 -26 2 Z" fill="#14284b" stroke="#c9a227" stroke-width="3"/>'
            '<text x="0" y="6" text-anchor="middle" font-size="19" font-family="Georgia, serif" font-weight="bold" fill="#c9a227">QF</text>'
            + art.laurel_wreath(0, 18, 34) +
            '<text x="0" y="-16" text-anchor="middle" font-size="6.5" fill="#f5e6b8" letter-spacing="1">MMXXVI</text></g>')


def _stats(agent: str, msgs: List[dict]) -> List[str]:
    src = "EXECUTION" if agent in ("LONG", "DAY") else agent
    mine = [m for m in msgs if m.get("from") == src]
    lines = []
    if agent in ("LONG", "DAY"):
        try:
            if agent == "LONG":
                st = json.loads((FIRM_STATE / "status.json").read_text())
                acc = (st.get("risk") or {}).get("account") or {}
                eq, ret = acc.get("end"), acc.get("return")
            else:
                dt = json.loads((STATE / "daytrade_live.json").read_text())
                eq = dt["days"][-1]["equity"] if dt.get("days") else None
                ret = (eq / dt["start_equity"] - 1) if eq and dt.get("start_equity") else None
            lines.append(f'Paper equity {"$" + format(eq, ",.0f") if eq else "n/a"}'
                         f'{"  (" + format(ret, "+.2%") + ")" if ret is not None else ""}')
        except Exception:  # noqa: BLE001
            lines.append("Paper equity n/a")
    else:
        lines.append(f"Messages sent: {len(mine)}")
    if mine:
        m = mine[-1]
        lines.append(f'Latest: {m.get("type", "")} {(m.get("ts") or "")[5:16].replace("T", " ")} UTC')
        lines.append(str(m.get("subject", "")))
    else:
        lines.append("Latest: no word yet")
    return lines


def render(agent: str, msgs: List[dict] = None) -> str:
    msgs = bus.read() if msgs is None else msgs
    num, n1, n2, title, build, eyes, hair, sash = CAST[agent]
    st = _stats(agent, msgs)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" font-family="Helvetica, Arial, sans-serif">',
        f'<defs>{art.DEFS}</defs>',
        f'<rect width="{CW}" height="{CH}" rx="6" fill="#f4ecd8"/>',
        f'<rect x="8" y="8" width="{CW - 16}" height="{CH - 16}" fill="none" stroke="#2b2b2b" stroke-width="1.5"/>',
        # top band
        f'<rect x="14" y="14" width="{CW - 28}" height="44" fill="#f2c81f" stroke="#2b2b2b" stroke-width="1.5"/>',
        f'<text x="{CW / 2}" y="47" text-anchor="middle" font-size="31" font-weight="900" fill="#1a1a1a" letter-spacing="1">{TEAM}</text>',
        # portrait
        f'<clipPath id="pc"><rect x="20" y="66" width="{CW - 40}" height="264"/></clipPath>',
        f'<rect x="20" y="66" width="{CW - 40}" height="264" fill="#b9d3e6" stroke="#2b2b2b" stroke-width="1.5"/>',
        '<rect x="20" y="250" width="280" height="80" fill="#a9c5da"/>',
        f'<g clip-path="url(#pc)">{art.helper(CW / 2 - 10, 225 + (art.BUILDS[build][0] - 14) * 5, 5.0, awake=True, sash=sash, build=build, eyes=eyes, hair=hair)}</g>',
        # badge corner like the flag corner
        f'<rect x="{CW - 96}" y="66" width="76" height="72" fill="#f4ecd8" stroke="#2b2b2b" stroke-width="1.5"/>',
        badge(CW - 58, 100),
        f'<text x="30" y="88" font-size="15" font-weight="bold" fill="#14284b">No. {num}</text>',
        # bottom band
        f'<rect x="14" y="338" width="{CW - 28}" height="78" fill="#f2c81f" stroke="#2b2b2b" stroke-width="1.5"/>',
        f'<text x="{CW / 2}" y="368" text-anchor="middle" font-size="{24 if len(n1) <= 14 else 21}" font-weight="900" fill="#1a1a1a">{escape(n1)}</text>',
        f'<text x="{CW / 2}" y="394" text-anchor="middle" font-size="19" font-weight="900" fill="#1a1a1a">{escape(n2)}</text>',
        f'<text x="{CW / 2}" y="410" text-anchor="middle" font-size="10.5" font-style="italic" fill="#3a3a3a">{escape(title)}</text>',
        # stats strip
        f'<text x="22" y="432" font-size="9.5" fill="#2b2b2b">{art.t(st[0], 52)}</text>',
        f'<text x="22" y="445" font-size="9.5" fill="#2b2b2b">{art.t(st[1] if len(st) > 1 else "", 52)}</text>',
        f'<text x="22" y="458" font-size="9" fill="#555">{art.t(st[2] if len(st) > 2 else "", 56)}</text>',
        "</svg>"])


def write(msgs: List[dict] = None) -> Dict[str, str]:
    msgs = bus.read() if msgs is None else msgs
    d = NOTES / "Cards"
    d.mkdir(parents=True, exist_ok=True)
    out = {}
    for a in CAST:
        (d / f"{a}.svg").write_text(render(a, msgs))
        out[a] = f"Quant Firm/Cards/{a}.svg"
    return out
