"""The event types and the time-ordered queue of the event-driven backtester. Standard library only.

Every event has a timestamp ("YYYY-MM-DD HH:MM", New York time) and a kind. Events at the same timestamp run in this
order: MARKET (new prices become known), FILL (orders executed at those prices), DECISION (the strategy runs and sees
the fills), SIGNAL, ORDER (the strategy's output). The queue refuses to go back in time: an event stamped before the
current clock is a bug, and it raises TimeTravel instead of being processed.
"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

OPEN_TIME = "09:30"        # the opening auction (US primary listing markets)
MOC_CUTOFF = "15:50"       # NYSE and Nasdaq: market-on-close orders must be in by 15:50
CLOSE_TIME = "16:00"       # the closing auction

MARKET, FILL, DECISION, SIGNAL, ORDER = "MARKET", "FILL", "DECISION", "SIGNAL", "ORDER"
RANK = {MARKET: 0, FILL: 1, DECISION: 2, SIGNAL: 3, ORDER: 4}

ORDER_TYPES = ("MOO", "MOC", "MKT", "LMT", "STP")
# MOO  market on open: the next opening auction
# MOC  market on close: the closing auction of the session whose 15:50 cut-off has not passed
# MKT  market: the next auction that exists in daily bars (submitted at the open -> that day's close auction,
#      submitted at the close -> the next open). Daily bars have no intraday prices, so nothing better can be claimed.
# LMT  limit: from the next session; fills at the open if the open is better, else at the limit if the day trades
#      THROUGH it (touching is not enough)
# STP  stop: from the next session; a gap through the stop fills at the open, else at the stop (plus costs)


class TimeTravel(Exception):
    """An event was stamped before the engine's clock."""


class LookAheadError(Exception):
    """A strategy asked for data that was not known yet at the current time."""


def ts(day: str, hhmm: str) -> str:
    return f"{day} {hhmm}"


@dataclass
class Order:
    id: int
    symbol: str
    qty: float                     # signed: + buy, - sell
    type: str = "MOO"
    limit: Optional[float] = None
    stop: Optional[float] = None
    tif: str = "DAY"               # DAY: cancelled after the first session it could fill in; GTC: stays
    submitted: str = ""            # timestamp of the decision that sent it
    tag: str = ""
    status: str = "SUBMITTED"      # SUBMITTED -> ACCEPTED -> FILLED / PARTIAL / CANCELLED / EXPIRED, or REJECTED
    reason: str = ""
    filled: float = 0.0

    @property
    def open_qty(self) -> float:
        return self.qty - self.filled


@dataclass
class Fill:
    order_id: int
    symbol: str
    qty: float
    ref_price: float               # the auction or bar price the fill is based on
    price: float                   # after half-spread, slippage and impact
    at: str                        # timestamp of the price used
    venue: str                     # "open auction" | "close auction" | "continuous"
    costs: Dict[str, float] = field(default_factory=dict)    # dollars: spread, slippage, impact, commission, sec_fee, taf


@dataclass(order=True)
class Event:
    ts: str
    rank: int
    seq: int
    kind: str = field(compare=False)
    payload: Any = field(compare=False, default=None)


class EventQueue:
    def __init__(self):
        self._h: List[Event] = []
        self._seq = itertools.count()
        self.clock = ""
        self.processed = 0

    def push(self, t: str, kind: str, payload=None) -> None:
        if t < self.clock:
            raise TimeTravel(f"{kind} event stamped {t} pushed when the clock is already {self.clock}")
        heapq.heappush(self._h, Event(t, RANK[kind], next(self._seq), kind, payload))

    def pop(self) -> Event:
        e = heapq.heappop(self._h)
        if e.ts < self.clock:
            raise TimeTravel(f"{e.kind} event at {e.ts} after the clock reached {self.clock}")
        self.clock = e.ts
        self.processed += 1
        return e

    def __len__(self) -> int:
        return len(self._h)
