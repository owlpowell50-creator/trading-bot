"""Look-ahead test by truncation: recompute the signals on data cut at each date and compare with the full-data signals.

A signal for day D that changes when the data after D is removed was using that data. The check is of the signal
function as it is called, so it also catches leaks that hide in a preparation step (a whole-file average, a fill from
later rows, a ranking over dates not yet known)."""
from __future__ import annotations

import math
import re
from typing import Callable, List, Optional

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def cut_at(data, day: str):
    """Keep what was known on `day`: a dict keyed by ISO dates loses its later keys; a dict of such dicts is cut one by one."""
    if isinstance(data, dict):
        if data and all(isinstance(k, str) and _DATE.match(k) for k in data):
            return {k: v for k, v in data.items() if k[:10] <= day}
        return {k: cut_at(v, day) for k, v in data.items()}
    raise TypeError("truncation_check can cut dicts keyed by ISO date (or dicts of them); pass cut=(data, day) -> data for anything else")


def _same(a, b, tol: float) -> bool:
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return a == b
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol


def truncation_check(signal_fn: Callable, data, dates: List[str], tolerance: float = 0.0, cut: Optional[Callable] = None,
                     keep: int = 20) -> dict:
    """signal_fn(data) -> {date: signal}. For every date in `dates`, signal_fn(data cut at that date)[date] must equal
    signal_fn(all the data)[date] (numbers within `tolerance`, anything else exactly; a signal that disappears is a
    mismatch). Returns {"ok", "checked", "no_signal", "mismatch_count", "first_mismatch", "mismatches": the first
    `keep`}. ok is False when nothing could be checked. One call of signal_fn per date: pass a sample of dates if it is slow."""
    cut = cut or cut_at
    full = signal_fn(data)
    checked, no_signal, count, kept = 0, 0, 0, []
    for d in sorted(dates):
        if full.get(d) is None:
            no_signal += 1
            continue
        checked += 1
        got = signal_fn(cut(data, d)).get(d)
        if got is None or not _same(full[d], got, tolerance):
            count += 1
            if len(kept) < keep:
                kept.append({"date": d, "full": full[d], "truncated": got})
    return {"ok": checked > 0 and count == 0, "checked": checked, "no_signal": no_signal, "mismatch_count": count,
            "first_mismatch": kept[0]["date"] if kept else None, "mismatches": kept, "tolerance": tolerance}
