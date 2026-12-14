"""The market regime at a trade's entry: a placeholder interface until the market-regime module is on main.

    regime_at(day, stored=None) -> {"label": str, "parts": {...}, "source": str, "as_of": "YYYY-MM-DD" | None}

Order of preference:
  1. a provider from PROVIDERS ("module:function", called with the day, returning a dict with at least "label"),
     the first one that imports. The regime-detection work names its module there once it is merged.
  2. the regime the learning journal stored with the decision (bot.learn.regime, method R1, computed from closes
     before the decision day).
  3. bot.learn.regime.classify(day) now (same method, same point-in-time rule).
Only data published before the trade's day is used by every option; a failing provider falls through, never guesses.
"""
from __future__ import annotations

import importlib
from typing import Callable, Dict, List, Optional

PROVIDERS: List[str] = ["tools.regime:regime_at", "bot.regime:regime_at"]
PARTS = ("volatility", "trend", "strength", "rates", "stress")
_cache: Dict[str, dict] = {}


def _provider() -> Optional[Callable]:
    for spec in PROVIDERS:
        mod, _, fn = spec.partition(":")
        try:
            f = getattr(importlib.import_module(mod), fn)
        except Exception:  # noqa: BLE001 - not on main yet
            continue
        if callable(f):
            return f
    return None


def _from_r1(reg: dict, source: str) -> dict:
    from bot.learn import regime as R1
    parts = {k: reg.get(k) for k in PARTS if reg.get(k) is not None}
    return {"label": R1.label(reg), "parts": parts, "source": source, "as_of": reg.get("as_of")}


def regime_at(day: str, stored: Optional[dict] = None) -> dict:
    p = _provider()
    if p is not None:
        try:
            out = dict(p(day))
            if out.get("label"):
                out.setdefault("parts", {})
                out.setdefault("source", "market-regime module")
                return out
        except Exception:  # noqa: BLE001 - fall through to R1
            pass
    if stored and stored.get("as_of"):
        return _from_r1(stored, "stored with the decision (bot.learn.regime R1)")
    if day not in _cache:
        try:
            from bot.learn import regime as R1
            _cache[day] = _from_r1(R1.classify(day), "bot.learn.regime R1 (computed by tradelearn)")
        except Exception as e:  # noqa: BLE001
            _cache[day] = {"label": "unclassified", "parts": {}, "source": f"unavailable ({type(e).__name__})", "as_of": None}
    return _cache[day]
