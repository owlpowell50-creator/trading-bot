"""Run a research-loop strategy module (tools/loop/strategies) through the event-driven engine, so the loop's
close-to-close back-test can be checked against realistic execution. Research only.

The loop's back-test (tools/loop/backtest.py) decides at day i's close and trades AT that close: an idealisation,
because a market-on-close order must be sent by 15:50, before the close it uses is known. Here the same targets are
traded at the next opening auction (MOO, the default) or the next closing auction (MOC), with the cost model's fills.
Uninvested cash earns the cash ETF's (BIL) daily return, as in the loop.

    from tools.eventlab import adapter
    out = adapter.compare("volmanaged", {"var_days": 21, "target_vol": 0.15})
"""
from __future__ import annotations

from typing import Dict, List, Optional

from bot import risk_lock as _RL

from . import engine as E
from .costs import CostModel
from .data import ROOT, Bars, load_ohlcv

LOOP_PRICES = ROOT / "data" / "loop" / "prices.csv"


class LoopStrategy:
    """Targets of a loop module, computed from the closes it is given, sent as orders at each decision close."""

    def __init__(self, module, p: dict, days: List[str], closes: Dict[str, list], order_type: str = "MOO",
                 band: Optional[float] = None, filters=()):
        from tools.loop import backtest as B
        self.tg = module.targets(closes, days, p, filters)
        self.idx = {d: i for i, d in enumerate(days)}
        self.type = order_type
        self.band = B.BAND if band is None else band

    def on_close(self, ctx):
        i = self.idx.get(ctx.data.today)
        if i is None or self.tg[i] is None:
            return
        t, _ = _RL.clip_weights(self.tg[i])
        ctx.target_weights(t, type=self.type, band=self.band)


def loop_inputs(module, start: str, end: str):
    """(days, closes, bars, cash_returns): the loop's own closes for the signals, OHLC bars from data/loop/prices.csv
    for the fills, the cash ETF's daily returns for uninvested cash."""
    from tools.loop import data as D
    from tools.loop import pipeline as P
    px = D.prices(P._universe(module), start, end)
    days = D.calendar(px)
    closes = D.aligned(px, days)
    held = sorted(set(module.UNIVERSE) | {D.CASH})
    raw = load_ohlcv(LOOP_PRICES, held, start, end)
    missing = [s for s in module.UNIVERSE if s not in raw]
    if missing:
        raise KeyError(f"no OHLC bars in data/loop/prices.csv for {missing}")
    bars = Bars(raw, days)
    rc = D.returns(closes[D.CASH])
    cash = {d: r for d, r in zip(days, rc) if r is not None}
    return days, closes, bars, cash


def compare(strategy_id: str, p: Optional[dict] = None, start: Optional[str] = None, end: Optional[str] = None,
            cash: float = 100_000.0) -> dict:
    """The loop's track next to the engine's (MOO next open and MOC next close, at the calibrated cost model and at
    the loop's flat 10 bp), with CAGR, Sharpe and worst fall of each. Nothing is registered: this is an execution
    check of an existing back-test, not a new trial."""
    from tools.loop import backtest as B
    from tools.loop import data as D
    from tools.loop.strategies import load
    m = load(strategy_id)
    p = dict(p or m.PARAMS)
    start, end = start or D.START, end or D.LAST_USABLE
    days, closes, bars, cash_r = loop_inputs(m, start, end)
    loop = B.run(m, p, days, closes)
    out = {"strategy": strategy_id, "params": p, "window": [days[0], days[-1]],
           "loop (decide and trade at the same close, 10 bp per unit of turnover)": _summ(loop["dates"], loop["returns"], loop["costs"])}
    flat = CostModel(half_spread_bps=0, slippage_bps=0, auction_slippage_bps=B.COST_BPS, impact_coef=0,
                     regulatory_fees=False)
    runs = {"engine MOO next open, calibrated costs": ("MOO", CostModel()),
            "engine MOC next close, calibrated costs": ("MOC", CostModel()),
            "engine MOO next open, loop's 10 bp": ("MOO", flat)}
    for label, (ot, cm) in runs.items():
        res = E.run(LoopStrategy(m, p, days, closes, ot), bars, cost=cm, cash=cash, cash_returns=cash_r,
                    start=days[0], end=days[-1])
        s = _summ(res["dates"][1:], res["returns"][1:], res["costs"][1:])
        s["fills"] = len(res["fills"])
        s["rejected"] = len(res["rejected"])
        s["cost_totals"] = {k: round(v, 2) for k, v in res["cost_totals"].items()}
        out[label] = s
    return out


def _summ(dates, r, c) -> dict:
    from tools.loop import backtest as B
    st = B.stats(list(r))
    return {"days": len(r), "cagr": st["cagr"], "sharpe": st["sharpe"], "worst_fall": st["worst_fall"],
            "cost_per_year": (sum(c) / len(c) * 252) if c else None, "first": dates[0] if dates else None}
