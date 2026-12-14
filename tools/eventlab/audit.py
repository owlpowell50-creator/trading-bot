"""The look-ahead audit of an event-driven run, by truncation. Standard library only.

The View blocks a strategy that ASKS for the future. A strategy that already HAS it (it pre-computed something from
the whole data set it was built with, or filled a gap from later rows) is caught here: the strategy is built again on
data cut after each sample day, run to that day, and every decision it made up to that day (orders and signals,
with their timestamps, sizes and prices) must be identical to the full run's. One difference fails the audit.

The strategy must be given as a factory, make(bars, side) -> strategy, so that each run builds it from the data it is
allowed to know. A strategy that reads data from anywhere else (a global, a file) is outside what any audit can see;
tools/eventlab strategies take data only from the factory's arguments and the View.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional

from . import engine as E
from .data import Bars, check_side, side_cut


def _same(a: tuple, b: tuple, tol: float) -> bool:
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if isinstance(x, float) and isinstance(y, float):
            if abs(x - y) > tol * max(1.0, abs(x)):
                return False
        elif x != y:
            return False
    return True


def lookahead(make: Callable, bars, side: Optional[Dict[str, list]] = None, sample: Optional[List[str]] = None,
              n: int = 12, tol: float = 1e-9, **kw) -> dict:
    """{"ok", "checked", "decisions", "first_mismatch", "mismatches"}. ok is False when nothing was checked.

    The decisions compared are sizes in shares, which depend on equity and so on earlier fills; a sizing difference
    that comes only from a different earlier fill is still a difference, because the earlier fill would differ only if
    an earlier decision did. kw goes to engine.run (cost, cash, limits ...)."""
    bars = bars if isinstance(bars, Bars) else Bars(bars)
    side = check_side(side or {})
    full = E.run(make(bars, side), bars, side, **kw)
    cal = [d for d in bars.calendar if (kw.get("start") is None or d >= kw["start"]) and (kw.get("end") is None or d <= kw["end"])]
    if sample is None:
        step = max(1, len(cal) // n)
        sample = cal[step - 1::step][:n]
    mismatches, checked = [], 0
    for d in sorted(sample):
        cb, cs = bars.cut(d), side_cut(side, d)
        kw2 = {**kw, "end": d}
        try:
            part = E.run(make(cb, cs), cb, cs, **kw2)
        except E.LookAheadError as e:
            mismatches.append({"date": d, "why": f"LookAheadError on cut data: {e}"})
            continue
        checked += 1
        want = [x for x in full["decisions"] if x[0][:10] <= d]
        got = part["decisions"]
        bad = None
        for i in range(max(len(want), len(got))):
            a = want[i] if i < len(want) else None
            b = got[i] if i < len(got) else None
            if a is None or b is None or not _same(a, b, tol):
                bad = {"date": d, "index": i, "full_run": a, "cut_run": b}
                break
        if bad:
            mismatches.append(bad)
    return {"ok": checked > 0 and not mismatches, "checked": checked, "sample": sorted(sample),
            "decisions": len(full["decisions"]), "first_mismatch": mismatches[0] if mismatches else None,
            "mismatches": mismatches[:20]}
