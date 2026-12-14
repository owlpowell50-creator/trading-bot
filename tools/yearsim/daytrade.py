"""
daytrade.py - the day trader's year, replayed on real 5-minute bars (run in GitHub, where the data keys live).

The day trader's current policy is CASH / NO-TRADE (since 4 Dec 2026), so its own year is zero trades by definition. What
can be learned is what its rule family would have done: the Opening Range Breakout rules exactly as bot/daytrade_month.py
simulates them (SPY and QQQ, 2% daily stop, flat by 15:55, next-bar fills + 1 bp). Results go to
state/yearsim/daytrade_year.json; nothing is written to the live day trader's files.

Data only: the HTTP helper below refuses anything but GET requests for bars from data.alpaca.markets. It can never
reach the trading API, so it cannot place, change or cancel an order.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

from bot import daytrade_month as DM
from bot.data import ROOT

OUT = ROOT / "state" / "yearsim" / "daytrade_year.json"
DATA = "https://data.alpaca.markets"


def data_only_http(key: str, secret: str):
    def http(method, path, body=None):
        if method != "GET" or not path.startswith("/v2/stocks/bars?") or body is not None:
            raise PermissionError(f"yearsim is data-only: refused {method} {path.split('?')[0]}")
        req = urllib.request.Request(DATA + path, headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    return http


def keys():
    """The day trader's data keys, else the long-term paper account's (market data only either way)."""
    for k, s, who in (("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY", "day-trader keys"),
                      ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY", "long-term paper keys, data only")):
        if os.environ.get(k) and os.environ.get(s):
            return os.environ[k], os.environ[s], who
    raise SystemExit("no Alpaca data keys in the environment (run this in GitHub: Actions -> One-year simulation)")


def run(start: str, end: str, out: Path = OUT) -> dict:
    key, secret, who = keys()
    st = DM.simulate(data_only_http(key, secret), start, end, save=False)
    st["keys_used"] = who
    st["rule"] = "Opening Range Breakout as simulated by bot/daytrade_month.py (SPY, QQQ)"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(st, indent=1))
    return st


def summary(st: dict) -> dict:
    tr, days, cap = st["trades"], st["days"], st["capital"]
    wins = [t for t in tr if t["pnl"] > 0]
    loss = [t for t in tr if t["pnl"] <= 0]
    peak, mdd, first8 = cap, 0.0, None
    for d in days:
        peak = max(peak, d["equity"])
        dd = d["equity"] / peak - 1
        mdd = min(mdd, dd)
        if first8 is None and dd <= -0.08:
            first8 = d["date"]
    gl = abs(sum(t["pnl"] for t in loss))
    by_sym = {}
    for t in tr:
        b = by_sym.setdefault(t.get("symbol", "?"), {"trades": 0, "pnl": 0.0})
        b["trades"] += 1
        b["pnl"] = round(b["pnl"] + t["pnl"], 2)
    by_month = {}
    for t in tr:
        m = by_month.setdefault(t["date"][:7], {"trades": 0, "pnl": 0.0})
        m["trades"] += 1
        m["pnl"] = round(m["pnl"] + t["pnl"], 2)
    return {"window": [st["start"], st["end"]], "trades": len(tr), "win_rate": len(wins) / len(tr) if tr else None,
            "expectancy_r": sum(t.get("r", 0) for t in tr) / len(tr) if tr else None,
            "profit_factor": sum(t["pnl"] for t in wins) / gl if gl else None,
            "return": st["equity"] / cap - 1, "max_dd": mdd, "first_8pct_dd": first8,
            "days_hit_2pct_stop": sum(1 for d in days if d.get("pnl", 0) <= -0.02 * (d["equity"] - d.get("pnl", 0))),
            "by_symbol": by_sym, "by_month": by_month, "source": st.get("source"), "keys_used": st.get("keys_used")}


def load(path: Path = OUT):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None
