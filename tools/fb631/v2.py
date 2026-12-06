"""
v2.py - version cio-631.1: cio-631 plus the two engine defects Financial Brain 63.1 found (owner's request of
6 Dec 2026 to fix the open items). Nothing frozen is edited: tools/fb63/research.py is 63.0's engine (its SHA-256 is
in the 63.0 decision record) and tools/fb631/strategy.py is pinned by FB631-PROTOCOL-1, so the fixes live here and
apply only when this version is asked for. The 32 frozen decisions of 63.1 are not re-decided.

  1. fact sheet   63.0's fact_sheet divided the latest quarter's operating income by its revenue without checking for
                  zero revenue, which crashed 5 of 12,701 backtest decisions (Churchill Downs, Jan-Jun 2018: a quarter
                  tagged with revenue 0; CRISPR Therapeutics, Feb 2024: a quarter with no revenue). The prior-year margin
                  has the same flaw. cio-631.1 uses the same function with two guards: no margin when revenue is zero.
  2. order size   the CIO sized shares from $500 / 15% and then rounded the stop to the cent, so a rounded-down stop
                  could put the order's risk up to $1.32 over the risk officer's $500 limit (3 of 32 cases, 117
                  backtest decisions). cio-631.1 computes the shares from the rounded stop.
"""
from __future__ import annotations

import contextlib
import hashlib
import inspect
import math
import textwrap

VERSION = "cio-631.1"
FIXES = [  # (63.0 source text, the same with the zero guard); each must occur exactly once in 63.0's fact_sheet
    ('lq["operating_margin"] = lq["operating_income"] / lq["revenue"] if lq.get("operating_income") is not None else None',
     'lq["operating_margin"] = lq["operating_income"] / lq["revenue"] if lq.get("operating_income") is not None and lq.get("revenue") else None'),
    ('if prior and lq.get("operating_income_prior_year") is not None else None)',
     'if prior and prior["value"] and lq.get("operating_income_prior_year") is not None else None)')]
_FS = {}


def fact_sheet_fixed():
    """63.0's fact_sheet compiled again from its own source with the one guard; refuses if the source changed."""
    if "f" not in _FS:
        from tools.fb63 import research as R
        new = textwrap.dedent(inspect.getsource(R.fact_sheet))
        for old, fixed in FIXES:
            if new.count(old) != 1:
                raise RuntimeError("63.0's fact_sheet is not the one this fix was written for")
            new = new.replace(old, fixed)
        ns = dict(vars(R))
        exec(compile(new, "tools/fb631/v2.py:fact_sheet (63.0 source + zero-revenue guard)", "exec"), ns)  # noqa: S102
        _FS["f"] = ns["fact_sheet"]
        _FS["sha256"] = hashlib.sha256(new.encode()).hexdigest()
    return _FS["f"]


def order_for(sym: str, close: float, d):
    from tools.fb631 import strategy as ST
    o = _ORIG["order_for"](sym, close, d)          # the pinned 63.1 order, then the cap
    stop = o["stop"]
    if close > stop > 0:
        qty = math.floor(min(min(ST.MAX_NOTIONAL, ST.RISK_USD / (1 - ST.STOP)) / close, ST.RISK_USD / (close - stop)))
        o.update(qty=qty, notional=qty * close, sizing_rule=o["sizing_rule"] + "; shares capped so (close - rounded stop) x shares <= $500 (cio-631.1)")
    return o


_ORIG = {}


@contextlib.contextmanager
def patched():
    from tools.fb63 import research as R
    from tools.fb631 import strategy as ST
    _ORIG.setdefault("order_for", ST.order_for)
    old_fs, old_of = R.fact_sheet, ST.order_for
    R.fact_sheet, ST.order_for = fact_sheet_fixed(), order_for
    try:
        yield
    finally:
        R.fact_sheet, ST.order_for = old_fs, old_of


def decide(C: dict, quant=None, stop_early: bool = False, log_path=None) -> dict:
    from tools.fb631 import strategy as ST
    with patched():
        r = ST.decide("cio-631", C, quant=quant, stop_early=stop_early, log_path=log_path)
    r["version"] = VERSION
    r["fixes"] = {"fact_sheet_source_sha256": _FS.get("sha256"), "sizing": "shares from the rounded stop"}
    return r


def engine_decide(version: str, C: dict, quant=None, stop_early: bool = False) -> dict:
    """Dispatch for the backtest: cio-630 / cio-631 through the pinned strategy.decide, cio-631.1 here."""
    from tools.fb631 import strategy as ST
    if version == VERSION:
        return decide(C, quant=quant, stop_early=stop_early)
    return ST.decide(version, C, quant=quant, stop_early=stop_early)


def base(version: str) -> str:
    """The version whose fundamentals and CIO engine a version uses."""
    return "cio-631" if version == VERSION else version
