"""Daily prices for the pairs study and Alpaca's shorting flags for each stock (runs in GitHub Actions, which can reach
Yahoo and Alpaca; the cloud container cannot). Research only: reads public prices and the asset list, places no orders.

  python -m tools.pairs.fetch prices   -> data/pairs/prices.csv  symbol,date,open,high,low,close,adjclose,volume
  python -m tools.pairs.fetch shorting -> data/pairs/shorting.json  {symbol: {shortable, easy_to_borrow, marginable, ...}}

The prices use the same download as the research loop (tools/loop/fetch.py, query1.finance.yahoo.com). Symbols that
fail are listed, never invented. The shorting flags come from Alpaca's paper asset list (GET /v2/assets/{symbol})
through the read-only client bot/reality/brokers.py; no account number or balance is read or written.
"""
from __future__ import annotations

import csv
import json
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import universe as U

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "pairs" / "prices.csv"
SHORTING = ROOT / "data" / "pairs" / "shorting.json"
ASSET_FIELDS = ("symbol", "exchange", "status", "tradable", "shortable", "easy_to_borrow", "marginable", "fractionable")


def fetch(symbol: str, retries: int = 3) -> dict:
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(symbol)}?period1=0&period2={int(time.time())}"
           "&interval=1d&events=div%2Csplit&includeAdjustedClose=true")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    last = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
                d = json.loads(r.read().decode())
            res = d["chart"]["result"][0]
            q = res["indicators"]["quote"][0]
            adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
            rows = {}
            for i, t in enumerate(res.get("timestamp") or []):
                c, a = q["close"][i], adj[i]
                if c is None or a is None or c <= 0:
                    continue
                k = a / c
                o = q["open"][i] if q["open"][i] is not None else c
                h = q["high"][i] if q["high"][i] is not None else max(o, c)
                lo = q["low"][i] if q["low"][i] is not None else min(o, c)
                v = (q.get("volume") or [None] * (i + 1))[i] or 0
                rows[datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")] = (o * k, h * k, lo * k, c, a, v)
            return rows
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 ** attempt)
    raise RuntimeError(f"download failed for {symbol}: {last}")


def prices() -> int:
    PRICES.parent.mkdir(parents=True, exist_ok=True)
    failed = []
    with PRICES.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "date", "open", "high", "low", "close", "adjclose", "volume"])
        for sym in U.symbols():
            try:
                rows = fetch(sym)
            except RuntimeError as e:
                failed.append(sym)
                print(f"{sym}: FAILED {e}")
                continue
            for d in sorted(rows):
                o, h, lo, c, a, v = rows[d]
                w.writerow([sym, d, f"{o:.7g}", f"{h:.7g}", f"{lo:.7g}", f"{c:.7g}", f"{a:.7g}", int(v)])
            print(f"{sym}: {len(rows)} days {min(rows)} .. {max(rows)}")
    print(f"failed: {failed}")
    return 1 if {"SPY", "BIL"} & set(failed) else 0


def shorting(client=None) -> dict:
    """Alpaca's flags for every stock and ETF in the pairs: can the paper account short it, and is it easy to borrow."""
    from bot.reality import brokers
    c = client or brokers.market_data_client()
    out = {}
    for sym in U.symbols():
        try:
            a = c.get(brokers.PAPER, f"/v2/assets/{urllib.parse.quote(sym)}") or {}
            out[sym] = {k: a.get(k) for k in ASSET_FIELDS}
        except Exception as e:  # noqa: BLE001 - a failed symbol is recorded as unknown, never guessed
            out[sym] = {"symbol": sym, "error": str(e)[:200]}
    doc = {"fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": "Alpaca paper GET /v2/assets/{symbol}",
           "account": c.account, "assets": out}
    SHORTING.parent.mkdir(parents=True, exist_ok=True)
    SHORTING.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return doc


def main(argv) -> int:
    what = argv[0] if argv else "prices"
    if what == "prices":
        return prices()
    if what == "shorting":
        d = shorting()
        bad = [s for s, a in d["assets"].items() if not a.get("shortable")]
        print(f"not shortable or unknown: {bad}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
