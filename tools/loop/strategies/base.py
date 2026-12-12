"""Shared pieces of every strategy module: indicators on daily closes and the rebalance calendar. Standard library.

A strategy module defines
    ID, LIBRARY_ID     its name and its entry in tools/loop/library.py (the source it is coded from)
    UNIVERSE           the ETFs it may hold (anything not held is in the cash ETF, BIL)
    PARAMS             the source's own settings (version 1 uses these unless the walk-forward picks others)
    GRID               the values the walk-forward may choose from (every combination is one counted trial)
    RULES              the rules in plain English, as coded
    targets(closes, days, p, filters=())
                       a list as long as `days`: the target weights decided at that day's close (dict symbol -> weight,
                       weights >= 0 and summing to at most 1), or None on a day the strategy does not rebalance.
                       It may only use closes up to and including that day (tests/test_loop.py checks with
                       tools.evidence.truncation_check).
`filters` are the critic's patches (tools/loop/critic.py): functions (closes, days, i, symbol) -> True to block a new
or continued holding of `symbol` decided at day i.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

Col = List[Optional[float]]


def sma(col: Col, n: int) -> Col:
    out, s, q = [], 0.0, []
    for x in col:
        if x is None:
            out.append(None)
            continue
        q.append(x)
        s += x
        if len(q) > n:
            s -= q.pop(0)
        out.append(s / n if len(q) == n else None)
    return out


def ret_over(col: Col, i: int, n: int) -> Optional[float]:
    """Return from day i-n to day i (both closes known at day i)."""
    if i - n < 0 or col[i] is None or col[i - n] is None:
        return None
    return col[i] / col[i - n] - 1.0


def vol(col: Col, i: int, n: int, annual: bool = True) -> Optional[float]:
    """Standard deviation of the last n daily returns ending at day i."""
    if i - n < 0:
        return None
    rs = []
    for k in range(i - n + 1, i + 1):
        a, b = col[k - 1], col[k]
        if a is None or b is None:
            return None
        rs.append(b / a - 1.0)
    m = sum(rs) / n
    v = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1)) if n > 1 else 0.0
    return v * math.sqrt(252) if annual else v


def highest(col: Col, i: int, n: int) -> Optional[float]:
    """Highest close over the n days BEFORE day i (day i itself excluded, so a breakout compares with the past)."""
    w = col[max(0, i - n):i]
    return max(w) if len(w) == n and None not in w else None


def lowest(col: Col, i: int, n: int) -> Optional[float]:
    w = col[max(0, i - n):i]
    return min(w) if len(w) == n and None not in w else None


def rsi(col: Col, n: int) -> Col:
    """Wilder's RSI on closes."""
    out: Col = [None] * len(col)
    gain = loss = 0.0
    for i in range(1, len(col)):
        a, b = col[i - 1], col[i]
        if a is None or b is None:
            continue
        ch = b - a
        g, l = max(ch, 0.0), max(-ch, 0.0)
        if i <= n:
            gain += g / n
            loss += l / n
            if i < n:
                continue
        else:
            gain = (gain * (n - 1) + g) / n
            loss = (loss * (n - 1) + l) / n
        out[i] = 100.0 if loss == 0 else 100.0 - 100.0 / (1.0 + gain / loss)
    return out


def month_ends(days: List[str]) -> List[bool]:
    """True on the last trading day of each month (the calendar is known in advance; no price is used)."""
    return [i + 1 < len(days) and days[i + 1][:7] != d[:7] for i, d in enumerate(days)]


def apply_filters(w: Dict[str, float], closes, days, i, filters) -> Dict[str, float]:
    """Remove the weight of any symbol a patch blocks at day i (it goes to cash)."""
    if not filters:
        return w
    return {s: x for s, x in w.items() if not any(f(closes, days, i, s) for f in filters)}


def cap_gross(w: Dict[str, float], cap: float = 1.0) -> Dict[str, float]:
    """No leverage: scale weights down so they sum to at most `cap`; negative weights are not allowed (long only)."""
    w = {s: max(0.0, x) for s, x in w.items() if x and x > 0}
    g = sum(w.values())
    return {s: x * cap / g for s, x in w.items()} if g > cap else w
