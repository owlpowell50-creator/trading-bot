"""H-051 tradable check (PREREG.md): Jan 2017 - Nov 2025 robustness look, Dec 2025 - Nov 2026 replay (no tuning),
kill-switch view with the pre-set volatility-scaled versions. Writes state/h051/results.json."""
from __future__ import annotations

import json

from tools.h051 import core

LOOK = ("2017-01", "2025-11")
REPLAY = ("2025-12", "2026-11")
VEHICLES = ["IJS", "VBR", "IWN", "AVUV", "DFSVX", "VISVX"]
PRIMARY = "IJS"
TARGETS = (0.05, 0.08, 0.10)
OUT = core.ROOT / "state" / "h051" / "results.json"


def _window_start(daily, vehicle, start):
    """AVUV starts Sep 2019: its window begins when 63 days of history exist."""
    first = daily[vehicle].dropna().index[0]
    import pandas as pd
    s = pd.Period(start, freq="M")
    need = (first + pd.Timedelta(days=100)).to_period("M") + 1
    return str(max(s, need))


def block(daily, start, end, cost=core.COST, targets=TARGETS):
    cash = core.cash_monthly(daily, start, end)
    vti = core.backtest(daily, core.SIGNAL, start, end)
    res = {"window": [start, end], "VTI buy and hold": core.metrics(vti["monthly"], cash, vti["daily"], vti["monthly"])}
    res["VTI buy and hold"]["kill_switch_8pct_episodes"] = core.drawdown_episodes(vti["daily"])
    res["VTI buy and hold"]["days_down_2pct"] = core.days_down(vti["daily"])
    for v in VEHICLES:
        s = _window_start(daily, v, start)
        c = core.cash_monthly(daily, s, end)
        bm = core.backtest(daily, core.SIGNAL, s, end)["monthly"]
        bh = core.backtest(daily, v, s, end)
        row = {"window": [s, end], "buy_and_hold": core.metrics(bh["monthly"], c, bh["daily"], bm),
               "VTI_same_window": core.metrics(bm, c, None, bm)}
        row["buy_and_hold"]["kill_switch_8pct_episodes"] = core.drawdown_episodes(bh["daily"])
        row["buy_and_hold"]["days_down_2pct"] = core.days_down(bh["daily"])
        for label, w, cst in [("timed", core.weights(daily, v), cost), ("timed_double_cost", core.weights(daily, v), 2 * cost)] + \
                [(f"timed_vol{int(t * 100)}", core.weights(daily, v, t), cost) for t in targets]:
            bt = core.backtest(daily, v, s, end, w, cst)
            m = core.metrics(bt["monthly"], c, bt["daily"], bm)
            m["switches"] = int((bt["turnover"] > 0.5).sum())
            m["avg_weight"] = float(bt["weight"].mean())
            m["kill_switch_8pct_episodes"] = core.drawdown_episodes(bt["daily"])
            m["days_down_2pct"] = core.days_down(bt["daily"])
            row[label] = m
        res[v] = row
    return res


def verdict(look):
    p, vti = look[PRIMARY], look["VTI buy and hold"]
    lines = {
        "1 Sharpe above VTI": p["timed"]["sharpe"] > vti["sharpe"],
        "2 worst fall shallower than VTI": p["timed"]["max_dd_month_end"] > vti["max_dd_month_end"],
        "3 CAGR above IJS buy and hold": p["timed"]["cagr"] > p["buy_and_hold"]["cagr"],
        "4 line 1 at double costs": p["timed_double_cost"]["sharpe"] > vti["sharpe"],
    }
    n = sum(lines.values())
    return {"lines": lines, "met": n, "verdict": "holds up" if n == 4 else ("mixed" if n >= 2 else "fails")}


def fund_check(daily, start="2008-01", end="2016-12"):
    """Inside the strategy search's used 1990-2016 window: does the fund version behave like the French result?
    (BIL starts mid-2007.) Shown only; not a pass line."""
    c = core.cash_monthly(daily, start, end)
    bm = core.backtest(daily, core.SIGNAL, start, end)
    out = {"window": [start, end], "VTI buy and hold": core.metrics(bm["monthly"], c, bm["daily"], bm["monthly"])}
    for v in ("IJS", "DFSVX"):
        bh = core.backtest(daily, v, start, end)
        t = core.backtest(daily, v, start, end, core.weights(daily, v))
        out[v] = {"buy_and_hold": core.metrics(bh["monthly"], c, bh["daily"], bm["monthly"]),
                  "timed": core.metrics(t["monthly"], c, t["daily"], bm["monthly"])}
    return out


def main():
    daily = core.load()
    sig = core.signal(core.month_ends(daily))
    look = block(daily, *LOOK)
    out = {"prereg": "tools/h051/PREREG.md", "look": look, "verdict": verdict(look),
           "replay_only": block(daily, *REPLAY),
           "used_window_fund_check": fund_check(daily),
           "signal_off_months_in_look": [str(m + 1) for m, v in sig.items()
                                         if v is False or v == 0.0
                                         if LOOK[0] <= str(m + 1) <= LOOK[1]],
           "signal_off_months_in_replay": [str(m + 1) for m, v in sig.items()
                                           if v is False or v == 0.0
                                           if REPLAY[0] <= str(m + 1) <= REPLAY[1]],
           "data": {s: [str(daily[s].dropna().index[0].date()), str(daily[s].dropna().index[-1].date())]
                    for s in daily.columns}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))
    v = out["verdict"]
    print(f"verdict: {v['verdict']} ({v['met']} of 4)")
    for k, ok in v["lines"].items():
        print(f"  {'PASS' if ok else 'FAIL'} {k}")
    return out


if __name__ == "__main__":
    main()
