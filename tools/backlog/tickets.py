"""The 19 tickets, in the owner's order (message of 14 Dec 2026, 02:00 UTC). Titles are his words."""
from __future__ import annotations

ORDER = [
    ("T-01", "Locked risk rules"),
    ("T-02", "Overfitting audit"),
    ("T-03", "Risk scorecard"),
    ("T-04", "Go-live checklist"),
    ("T-05", "Version gate"),
    ("T-06", "Six-agent desk"),
    ("T-07", "Trade analysis"),
    ("T-08", "Pre-market briefing"),
    ("T-09", "Pairs"),
    ("T-10", "Stat arb"),
    ("T-11", "Regime clustering"),
    ("T-12", "Event-driven backtester"),
    ("T-13", "Index rebalancing"),
    ("T-14", "Merger arbitrage"),
    ("T-15", "CVaR optimisation"),
    ("T-16", "IV surface + volatility premium"),
    ("T-17", "Candlestick ML"),
    ("T-18", "Convertible arb feasibility"),
    ("T-19", "Capital structure feasibility"),
]
IDS = [t for t, _ in ORDER]
TITLE = dict(ORDER)
