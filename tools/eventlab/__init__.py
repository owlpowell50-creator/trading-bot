"""tools.eventlab - the event-driven backtester and the event-study tool (owner request 14 Dec 2026). Research only:
no broker, no orders to anyone, no account; nothing here trades. Standard library only.

Backtester (engine.py, events.py, data.py, costs.py)
    Events run strictly in time order: MARKET (a bar's opening print at 09:30, its high/low/close/volume at 16:00)
    -> FILL -> DECISION (the strategy) -> SIGNAL -> ORDER. The strategy sees a guarded View that raises
    LookAheadError for anything not yet known; an order fills only at a price printed after it was sent (MOO, MOC,
    MKT, LMT, STP; auction prices for MOO/MOC); costs = half-spread (continuous fills only), slippage, square-root
    impact with a participation cap when volume is known, commission, the SEC fee and FINRA TAF by trade date, short
    borrow. The paper accounts' limits (bot.risk_lock) reject breaking orders; the kill switch is measured.
    audit.lookahead() re-runs on data cut at sample days and demands the same decisions (catches strategies that
    already hold the future). evidence_inputs() hands the track to tools.evidence; adapter.compare() runs a research
    loop strategy through the engine next to the loop's own back-test. calibrate.report() checks the costs against
    the paper accounts' fills.

Event study (study.py)
    study.run(events, prices, market, estimation, window, cars, model) -> AR, CAR, AAR, CAAR and the cross-sectional
    t, Patell, BMP, Kolari-Pynnonen, Corrado rank and generalised sign tests. study.by_group(). The interface the
    index-rebalancing and merger-arbitrage research uses (see study.py).

    python -m tools.eventlab selftest | calibrate | compare STRATEGY | study EVENTS.csv PRICES.csv [--market SPY]
"""
from __future__ import annotations

from . import study
from .audit import lookahead
from .costs import CostModel
from .engine import Context, EngineError, evidence_inputs, run
from .events import LookAheadError, TimeTravel

__all__ = ["CostModel", "Context", "EngineError", "LookAheadError", "TimeTravel", "evidence_inputs", "lookahead", "run",
           "study"]
