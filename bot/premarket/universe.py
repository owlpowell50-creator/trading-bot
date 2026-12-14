"""What the briefing covers: the instruments the bots trade, the sector ETFs and the breadth basket."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SECTORS = {"XLB": "Materials", "XLC": "Communication services", "XLE": "Energy", "XLF": "Financials",
           "XLI": "Industrials", "XLK": "Technology", "XLP": "Consumer staples", "XLRE": "Real estate",
           "XLU": "Utilities", "XLV": "Health care", "XLY": "Consumer discretionary"}
# breadth context: size and style, rates, credit, commodities, the equal-weight S&P 500 (RSP vs SPY)
CONTEXT = ["SPY", "QQQ", "DIA", "IWM", "MDY", "RSP", "EFA", "EEM", "TLT", "IEF", "SHY", "HYG", "LQD", "GLD",
           "SLV", "USO", "UUP", "VNQ"]
OPTIONS_UNDERLYINGS = ["SPY", "QQQ"]


def _literal(path: Path, name: str):
    """A module-level constant read without importing the module (no side effects, no broker code loaded)."""
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def long_term() -> dict:
    """{symbol: asset class} of the long-term bot's US instruments (bot/config.py US_INSTRUMENTS)."""
    inst = _literal(ROOT / "bot" / "config.py", "US_INSTRUMENTS") or {}
    return {v["symbol"]: k for k, v in inst.items()}


def day_trader() -> list[str]:
    return list(_literal(ROOT / "bot" / "daytrade.py", "SYMBOLS") or [])


def skill_pack() -> list[str]:
    return list(_literal(ROOT / "bot" / "skill_trader.py", "WATCH") or [])


def traded() -> dict:
    """{symbol: which bot trades it}, ETFs first. A symbol in two books lists both."""
    out: dict[str, list[str]] = {}
    for s, k in long_term().items():
        out.setdefault(s, []).append(f"long-term ({k})")
    for s in day_trader():
        out.setdefault(s, []).append("day trader (ORB pair, shadow)")
    for s in skill_pack():
        out.setdefault(s, []).append("day trader (skill pack watchlist, shadow)")
    return {s: ", ".join(v) for s, v in out.items()}


def all_symbols() -> list[str]:
    seen, out = set(), []
    for s in list(traded()) + list(SECTORS) + CONTEXT:
        if s not in seen:
            seen.add(s); out.append(s)
    return out
