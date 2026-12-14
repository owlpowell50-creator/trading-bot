"""Download daily OHLC bars for the strategy hunt (runs in GitHub Actions, which can reach Yahoo; the cloud container
cannot). Research only: reads public prices, places no orders.

Writes data/loop/prices.csv: symbol,date,open,high,low,close,adjclose. Open, high and low are scaled by adjclose/close
so that they sit on the same adjusted basis as adjclose. Symbols that fail are listed, never invented. The host is the
same one bot/data.py has used since before 5 Dec 2026 (query1.finance.yahoo.com)."""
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
OUT = ROOT / "data" / "loop" / "prices.csv"

# sector SPDRs, size and style, countries, bonds, commodities, currencies, factor ETFs, volatility indexes
SYMBOLS = ["SPY", "QQQ", "DIA", "IWM", "MDY", "RSP",
           "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY",
           "IWD", "IWF", "IWN", "IWO", "MTUM", "USMV", "QUAL", "VLUE", "SPLV",
           "EFA", "EEM", "EWJ", "EWG", "EWU", "EWC", "EWA", "EWZ", "EWH", "EWS", "EWT", "EWY", "EWW", "EWQ", "EWL", "EWP", "EWI", "EWN", "EWD",
           "SHY", "IEF", "TLT", "AGG", "LQD", "HYG", "TIP", "BIL",
           "GLD", "SLV", "DBC", "USO", "DBA", "UUP", "FXE", "FXY", "VNQ",
           "^VIX", "^VIX3M", "^GSPC"]
REQUIRED = {"SPY", "XLK", "IWM", "^VIX"}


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
                rows[datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")] = (o * k, h * k, lo * k, c, a)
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
        w.writerow(["symbol", "date", "open", "high", "low", "close", "adjclose"])
        for sym in SYMBOLS:
            try:
                rows = fetch(sym)
            except RuntimeError as e:
                failed.append(sym)
                print(f"{sym}: FAILED {e}")
                continue
            for d in sorted(rows):
                o, h, lo, c, a = rows[d]
                w.writerow([sym, d, f"{o:.7g}", f"{h:.7g}", f"{lo:.7g}", f"{c:.7g}", f"{a:.7g}"])
            print(f"{sym}: {len(rows)} days {min(rows)} .. {max(rows)}")
    print(f"failed: {failed}")
    return 1 if REQUIRED & set(failed) else 0


if __name__ == "__main__":
    sys.exit(main())
