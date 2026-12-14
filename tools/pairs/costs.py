"""The pairs study's costs: the shared long/short cost model (tools/statarb/costs.py, owned by the
statistical-arbitrage thread) applied to the pairs' legs. Standard library; research only.

Per leg traded: half-spread by the previous month's median dollar volume + square-root impact (this is the slippage)
+ 0.3 bp SEC/FINRA fees on sales; the paper broker charges no commission. Per short leg held: a borrow fee of 30 bp a
year for liquid names (100 bp otherwise), charged daily on the short's value. Alpaca charges $0 to borrow its
easy-to-borrow list (docs, Dec 2026), so this is stricter than the paper account; hard-to-borrow names cannot be
shorted there at all (data/pairs/shorting.json says which of ours can be).

ACCOUNT is the notional account size the impact term is priced at: the paper accounts start at $100,000.
"""
from __future__ import annotations

try:                                    # the shared model, once the statistical-arbitrage work is on main
    from tools.statarb import costs as shared
except ImportError:                     # until then the byte-identical copy (see its header)
    from . import _statarb_costs as shared

ACCOUNT = 100_000.0


def leg_cost(weight_traded: float, adv, sigma_daily, sell: bool) -> float:
    """Cost of trading |weight_traded| of equity in one leg, as a fraction of equity."""
    w = abs(weight_traded)
    if w <= 0:
        return 0.0
    return w * shared.trade_cost_bps(w * ACCOUNT, adv, sigma_daily, sell=sell) / 1e4


def borrow_per_day(short_weight: float, adv) -> float:
    """Daily borrow fee on a short of |short_weight| of equity, as a fraction of equity (252 trading days a year)."""
    return abs(short_weight) * shared.borrow_bps_year(adv) / 1e4 / 252.0


def describe() -> str:
    return shared.describe() + f"; impact priced at a ${ACCOUNT:,.0f} account; no commission (the paper broker charges none)"
