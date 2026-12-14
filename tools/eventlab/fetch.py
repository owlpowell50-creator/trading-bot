"""Download daily bars with volume for the event lab's demonstrations (runs in GitHub Actions, which can reach Yahoo;
the cloud container cannot). Research only: reads public prices, places no orders.

Writes data/eventlab/prices.csv: symbol,date,open,high,low,close,adjclose,volume. open/high/low/close are the
exchange's raw prints (close = the official closing price); adjclose is the dividend- and split-adjusted close;
tools.eventlab.data.load_ohlcv puts everything on the adjusted basis. Same host as bot/data.py and tools/loop/fetch.py
(query1.finance.yahoo.com). Symbols that fail are listed, never invented.

Symbols: the three companies whose earnings releases PROJECT REALITY already records (state/reality/earnings_*.json,
EDGAR acceptance times) and the market ETF, for the earnings event study in "Event Lab/00 - Event Lab.md"."""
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

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "eventlab" / "prices.csv"
SYMBOLS = ["SPY", "NVDA", "COST", "V"]
START = int(datetime(2023, 1, 1, tzinfo=timezone.utc).timestamp())


def fetch(symbol: str, retries: int = 3) -> dict:
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(symbol)}?period1={START}&period2={int(time.time())}"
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
                o, h, lo, c, a, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], adj[i], q["volume"][i]
                if None in (o, h, lo, c, a) or c <= 0:
                    continue
                rows[datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")] = (o, h, lo, c, a, v or 0)
            return rows
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 ** attempt)
    raise RuntimeError(f"download failed for {symbol}: {last}")


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    failed = []
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "date", "open", "high", "low", "close", "adjclose", "volume"])
        for sym in SYMBOLS:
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
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
