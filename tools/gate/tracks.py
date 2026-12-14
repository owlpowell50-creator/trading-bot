"""Daily tracks for a frozen spec: what one version would have earned each day after costs, and its target weights.

Every provider is rebuilt from the repository's own price files with the version's frozen rules and parameters; the
signals are point in time (each module only reads closes up to the signal day), so the same function serves the
history test and the forward shadow run. No network, no orders.

  provider   track spec                                         source
  loop       {"sid", "patches", "params": "a=1,b=2"}            tools/loop strategy module, tools/loop/backtest.run
  bot-core   {"name": "CORE", "vol_cap", "max_weight",         bot/strategies.py + bot/backtest.py (the long-term
              "cost_bps", "band"}                                     bot's own rule and back-test)
  cash       {}                                                 the cash ETF (BIL): the cash / no-trade paper policy
  returns    {"path": "state/...json"}                          a file {"net": {day: r}, "cost": {day: c}} (any other
                                                                producer, e.g. a rule proposal)
  none       {"why": "..."}                                     no daily track can be built: the gate fails closed

Returns {"net": {day: return after 1x costs}, "cost": {day: cost charged that day}, "weights": {day: {sym: w}}}.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

ROOT = Path(__file__).resolve().parents[2]


class NoTrack(Exception):
    pass


def _params(m, label: str) -> dict:
    p = dict(x.split("=") for x in label.split(","))
    out = {}
    for k, v in p.items():
        d = m.PARAMS.get(k)
        out[k] = type(d)(float(v)) if isinstance(d, (int, float)) and not isinstance(d, bool) else v
    return out


def _loop(t: dict, end: Optional[str]) -> dict:
    from tools.loop import backtest as B, critic, data as D, pipeline as P
    from tools.loop.strategies import load
    m = load(t["sid"])
    px = D.prices(P._universe(m), D.START, end or "2099-12-31")
    days = D.calendar(px)
    closes = D.aligned(px, days)
    bt = B.run(m, _params(m, t["params"]), days, closes, critic.filters(t.get("patches") or []))
    return {"net": dict(zip(bt["dates"], bt["returns"])), "cost": dict(zip(bt["dates"], bt["costs"])),
            "weights": dict(zip(bt["dates"], bt["weights"]))}


def _core(t: dict, end: Optional[str]) -> dict:
    from bot import backtest as BT, data as BD, strategies as ST
    s = BD.build_series()
    strat = ST.by_name(t.get("name", "CORE"), t.get("vol_cap", 0.119), t.get("max_weight", 0.60))
    bps = float(t.get("cost_bps", 10.0))
    r = BT.run(s, strat, start=t.get("start", "2007-06-01"), end=end, cost_bps=bps, band=float(t.get("band", 0.0)))
    net, cost, wts = {}, {}, {}
    for a, b, e0, e1 in zip(r.dates, r.dates[1:], r.equity, r.equity[1:]):
        net[b] = e1 / e0 - 1 if e0 else 0.0
        cost[b] = 0.0
    prev = {}
    for d, w in r.weights_log:          # cost of each rebalance on its day (turnover x bps; drift between rebalances ignored)
        if d in cost:
            cost[d] = sum(abs(w.get(k, 0) - prev.get(k, 0)) for k in set(w) | set(prev)) * bps / 1e4
        wts[d] = dict(w)
        prev = w
    return {"net": net, "cost": cost, "weights": wts}


def _cash(t: dict, end: Optional[str]) -> dict:
    from tools.loop import data as D
    px = D.prices([D.CASH, D.BENCHMARK], D.START, end or "2099-12-31")
    days = D.calendar(px)
    c = D.aligned(px, days)[D.CASH]
    net = {d: (c[i] / c[i - 1] - 1) for i, d in enumerate(days) if i and c[i] and c[i - 1]}
    return {"net": net, "cost": {d: 0.0 for d in net}, "weights": {d: {D.CASH: 1.0} for d in net}}


def _file(t: dict, end: Optional[str]) -> dict:
    p = Path(t["path"])
    p = p if p.is_absolute() else ROOT / p
    x = json.loads(p.read_text())
    net = {d: float(v) for d, v in x["net"].items() if end is None or d <= end}
    return {"net": net, "cost": {d: float(x.get("cost", {}).get(d, 0.0)) for d in net}, "weights": x.get("weights") or {}}


PROVIDERS = {"loop": _loop, "bot-core": _core, "cash": _cash, "returns": _file}


def daily(track: dict, end: Optional[str] = None) -> dict:
    p = track.get("provider")
    if p not in PROVIDERS:
        raise NoTrack(track.get("why") or f"no daily-track provider {p!r} (known: {sorted(PROVIDERS)})")
    out = PROVIDERS[p](track, end)
    if end:
        out = {k: {d: v for d, v in out[k].items() if d <= end} for k in ("net", "cost", "weights")}
    if not out["net"]:
        raise NoTrack(f"provider {p} built an empty track")
    return out


def common(a: dict, b: dict, start: str, end: str, cost_mult: float = 1.0) -> Dict[str, list]:
    """Two tracks on the same days: each is compounded to a value line, the lines are read on the days both have,
    and the returns are taken between those days (so a day one calendar lacks is folded into the next common day,
    never dropped). cost_mult re-prices the costs: 2.0 = every trade costs twice as much."""
    def nav(t):
        v, out = 1.0, {}
        for d in sorted(t["net"]):
            r = t["net"][d] - (cost_mult - 1.0) * t["cost"].get(d, 0.0)
            v *= 1 + r
            out[d] = v
        return out
    na, nb = nav(a), nav(b)
    days = sorted(d for d in set(na) & set(nb) if start <= d <= end)
    ra, rb = [], []
    for x, y in zip(days, days[1:]):
        ra.append(na[y] / na[x] - 1)
        rb.append(nb[y] / nb[x] - 1)
    return {"days": days[1:], "a": ra, "b": rb}
