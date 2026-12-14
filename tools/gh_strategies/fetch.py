"""Download daily OHLC bars for the GitHub strategies check (runs in GitHub Actions, which can reach Yahoo).

Writes data/gh_strategies/prices.csv: symbol,date,open,high,low,close,adjclose. Symbols that fail are reported, not
invented; the run fails if a required symbol is missing. Research only: places no orders."""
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
OUT = ROOT / "data" / "gh_strategies" / "prices.csv"
SYMBOLS = ["SPY", "EEM", "VTI", "BIL", "OEF", "^VIX", "^IRX"]
REQUIRED = {"SPY", "EEM", "^VIX", "^IRX"}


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
            adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
            rows = {}
            for i, t in enumerate(res.get("timestamp") or []):
                c = q["close"][i]
                if c is None or adj[i] is None:
                    continue
                o = q["open"][i] if q["open"][i] is not None else c
                h = q["high"][i] if q["high"][i] is not None else max(o, c)
                lo = q["low"][i] if q["low"][i] is not None else min(o, c)
                day = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")
                rows[day] = (o, h, lo, c, adj[i])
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
                w.writerow([sym, d] + [f"{x:.7g}" for x in rows[d]])
            print(f"{sym}: {len(rows)} days {min(rows)} .. {max(rows)}")
    print(f"failed: {failed}")
    if REQUIRED & set(failed):
        print(f"required symbols missing: {sorted(REQUIRED & set(failed))}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
