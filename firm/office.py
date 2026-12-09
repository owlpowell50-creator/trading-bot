"""The Firm Office: a cartoon picture of the firm at work, regenerated on every run (read-only, paper only).

Writes 'Quant Firm/Firm Office.svg' and embeds it in 'Quant Firm/04 - Firm Office.md'. Obsidian shows SVG natively,
so no plugin is needed; the vault's Bot/ mirror refreshes from GitHub every 15 minutes, so the picture changes as
each run lands. Every desk shows its agent's latest message from state/firm/bus.jsonl; the two bot desks show the
paper accounts; the wall shows the kill switch, the paper guard and the quarter clock. Nothing here can trade.
"""
from __future__ import annotations

import json
from html import escape
from typing import Dict, List

from . import bus
from .paths import FIRM_STATE, NOTES, STATE

W, H = 1000, 640
COLORS = {"REPORT": "#4caf50", "REQUEST": "#2196f3", "PROPOSAL": "#9c27b0", "VETO": "#f44336", "ALERT": "#ff9800",
          "DECISION": "#3f51b5", None: "#9e9e9e"}
DESKS = [("CIO", 430, 90, "Chief Investment Officer"), ("RISK", 760, 90, "Risk (veto)"),
         ("RESEARCH", 100, 300, "Research"), ("EXECUTION", 430, 300, "Execution"), ("REVIEW", 760, 300, "Review"),
         ("GUARD", 100, 90, "Paper Guard")]


def _t(s: str, n: int) -> str:
    s = str(s)
    return escape(s if len(s) <= n else s[: n - 1] + "…")


def _latest(msgs: List[dict]) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for m in msgs:
        out[m["from"]] = m
    return out


def _person(x: int, y: int, color: str, busy: bool) -> str:
    bob = ('<animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0" dur="1.2s" '
           'repeatCount="indefinite"/>') if busy else ""
    return (f'<g transform="translate({x},{y})"><g>{bob}'
            f'<circle cx="0" cy="-34" r="13" fill="#ffd8b1" stroke="#333"/>'
            f'<circle cx="-4" cy="-36" r="1.6" fill="#333"/><circle cx="4" cy="-36" r="1.6" fill="#333"/>'
            f'<path d="M-4 -29 Q0 -26 4 -29" stroke="#333" fill="none"/>'
            f'<rect x="-14" y="-21" width="28" height="26" rx="6" fill="{color}" stroke="#333"/></g></g>')


def _desk(name: str, x: int, y: int, title: str, m: dict) -> str:
    color = COLORS.get(m.get("type") if m else None, "#9e9e9e")
    busy = bool(m) and m.get("type") != "VETO"
    screen = "#1b5e20" if busy else "#424242"
    blink = '<animate attributeName="opacity" values="1;0.4;1" dur="2s" repeatCount="indefinite"/>' if busy else ""
    return (f'<g><rect x="{x}" y="{y}" width="210" height="170" rx="12" fill="#fffdf5" stroke="#bbb"/>'
            f'<text x="{x + 105}" y="{y + 20}" text-anchor="middle" font-weight="bold" font-size="14">{escape(title)}</text>'
            + _person(x + 50, y + 92, color, busy) +
            f'<rect x="{x + 85}" y="{y + 40}" width="110" height="62" rx="4" fill="{screen}" stroke="#333">{blink}</rect>'
            f'<text x="{x + 140}" y="{y + 62}" text-anchor="middle" fill="#c8e6c9" font-size="11">{escape(m.get("type", "idle") if m else "idle")}</text>'
            f'<text x="{x + 140}" y="{y + 80}" text-anchor="middle" fill="#c8e6c9" font-size="10">{_t(m.get("ts", "")[:16].replace("T", " ") if m else "", 18)}</text>'
            f'<rect x="{x + 10}" y="{y + 105}" width="190" height="10" fill="#8d6e63"/>'
            f'<text x="{x + 10}" y="{y + 135}" font-size="11">{_t(m.get("subject", "waiting for the next run") if m else "waiting for the next run", 34)}</text>'
            f'<text x="{x + 10}" y="{y + 151}" font-size="11">{_t(m.get("subject", "")[34:] if m else "", 34)}</text>'
            f'<text x="{x + 10}" y="{y + 165}" font-size="10" fill="#777">to {escape(m.get("to", "") if m else "")}</text></g>')


def render(status: dict = None, msgs: List[dict] = None) -> str:
    if status is None:
        p = FIRM_STATE / "status.json"
        status = json.loads(p.read_text()) if p.exists() else {}
    msgs = bus.read() if msgs is None else msgs
    last = _latest(msgs)
    risk = (status.get("risk") or {}).get("account") or {}
    halts = (status.get("risk") or {}).get("stops_present") or {}
    any_stop = any(halts.values())
    breach = (status.get("risk") or {}).get("breach")
    guard = status.get("guard", "?")
    q = (status.get("scorecard") or {}).get("quarter") or {}
    try:
        dt = json.loads((STATE / "daytrade_live.json").read_text())
        dt_eq = dt["days"][-1]["equity"] if dt.get("days") else None
        dt_start = dt.get("start_equity")
    except Exception:  # noqa: BLE001
        dt_eq = dt_start = None
    try:
        lr = json.loads((STATE / "last_run.json").read_text())
        lt_strategy = lr.get("strategy", "")
    except Exception:  # noqa: BLE001
        lt_strategy = ""
    ks_color = "#f44336" if (any_stop or breach) else "#4caf50"
    g_color = "#4caf50" if str(guard).startswith("PASS") else ("#f44336" if guard == "STOP" else "#9e9e9e")
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
             f'<rect width="{W}" height="{H}" fill="#e8eef3"/>',
             '<rect x="0" y="0" width="1000" height="70" fill="#37474f"/>',
             '<text x="20" y="30" fill="#fff" font-size="20" font-weight="bold">Financial Brain · Quant Firm office (PAPER ONLY)</text>',
             f'<text x="20" y="55" fill="#cfd8dc" font-size="12">Updated {escape(str(status.get("date", "never")))} · quarter {escape(str(q.get("start", "?")))} to {escape(str(q.get("end", "?")))} · {len(msgs)} messages on the bus</text>',
             f'<circle cx="600" cy="35" r="12" fill="{ks_color}"><animate attributeName="opacity" values="1;0.5;1" dur="1.5s" repeatCount="indefinite"/></circle>',
             f'<text x="618" y="40" fill="#fff" font-size="12">Kill switch {"HALTED" if any_stop else ("limit breached (no halt)" if breach else "armed")}</text>',
             f'<circle cx="880" cy="35" r="12" fill="{g_color}"/>',
             f'<text x="898" y="40" fill="#fff" font-size="12">Guard {escape(str(guard))}</text>']
    for name, x, y, title in DESKS:
        parts.append(_desk(name, x, y, title, last.get(name)))
    # the trading floor: the two bots
    lt_end, lt_ret, dd = risk.get("end"), risk.get("return"), risk.get("current_drawdown")
    floor = [("Long-term bot (Alpaca paper)", 100, lt_end, lt_ret, f"drawdown {dd:.1%}" if dd is not None else "", _t(lt_strategy, 44)),
             ("Day-trader bot (Alpaca paper)", 540, dt_eq, (dt_eq / dt_start - 1) if dt_eq and dt_start else None, "", "")]
    parts.append('<rect x="0" y="490" width="1000" height="150" fill="#cfd8dc"/>'
                 '<text x="20" y="512" font-size="13" font-weight="bold" fill="#37474f">Trading floor</text>')
    for title, x, eq, ret, extra, strat in floor:
        pnl_color = "#2e7d32" if (ret or 0) >= 0 else "#c62828"
        parts.append(f'<g><rect x="{x}" y="520" width="360" height="105" rx="10" fill="#fff" stroke="#999"/>'
                     f'<rect x="{x + 15}" y="540" width="40" height="45" rx="6" fill="#90a4ae" stroke="#333"/>'
                     f'<circle cx="{x + 27}" cy="556" r="4" fill="#00e5ff"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></circle>'
                     f'<circle cx="{x + 43}" cy="556" r="4" fill="#00e5ff"><animate attributeName="opacity" values="0;1;0" dur="1s" repeatCount="indefinite"/></circle>'
                     f'<text x="{x + 70}" y="545" font-size="13" font-weight="bold">{escape(title)}</text>'
                     f'<text x="{x + 70}" y="568" font-size="18" fill="{pnl_color}">'
                     f'{"$" + format(eq, ",.0f") if eq else "no data"} {"(" + format(ret, "+.2%") + ")" if ret is not None else ""}</text>'
                     f'<text x="{x + 70}" y="588" font-size="11">{escape(extra)}</text>'
                     f'<text x="{x + 70}" y="606" font-size="10" fill="#555">{strat}</text></g>')
    needs = status.get("needs_owner") or []
    parts.append(f'<text x="430" y="482" font-size="12" fill="#6a1b9a">Inbox for Oliver: {len(needs)} item(s) · see 00 - Firm Dashboard</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def write() -> str:
    NOTES.mkdir(parents=True, exist_ok=True)
    (NOTES / "Firm Office.svg").write_text(render())
    (NOTES / "04 - Firm Office.md").write_text(
        "---\ncategories:\n  - \"[[Bot docs]]\"\ntags: [firm, office]\n---\n# Firm Office\n\n"
        "A live picture of the firm, redrawn on every run (weekdays after the US close) and mirrored into the vault "
        "every 15 minutes. Desk colours: green report, orange alert, red veto, purple proposal, grey idle. "
        "Read-only: nothing here can trade.\n\n![[Firm Office.svg]]\n\n"
        "Embed it anywhere in the Financial Brain, such as the home page: `![[Firm Office.svg]]`\n")
    return "Quant Firm/Firm Office.svg"
