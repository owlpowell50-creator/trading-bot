"""Download daily prices of every past and present S&P 500 member since 2006 for the statistical-arbitrage research
(runs in GitHub Actions, which can reach Yahoo; the cloud container cannot). Research only: reads public prices, places
no orders.

Inputs  data/statarb/membership.csv   point-in-time S&P 500 membership (ticker, start, end), from the MIT-licensed
                                      GitHub repository fja05680/sp500 (sp500_ticker_start_end.csv, commit a2430f2, 7 Sep 2026)
Outputs data/statarb/closes.csv.gz    wide table: date, one column per ticker, adjusted close (6 significant digits)
        data/statarb/monthly.csv      ticker, month, median daily dollar volume (raw close x volume), last raw close
        data/statarb/fetch_report.json  which tickers came back, which failed (never filled in or invented)

A ticker Yahoo no longer serves (most companies that were taken over or went bust) fails and is listed: that is the
survivorship gap of a free data set, measured in tools/statarb/data.py and stated in the note. The same host as
bot/data.py and tools/loop/fetch.py (query1.finance.yahoo.com)."""
from __future__ import annotations

import csv
import gzip
import json
import ssl
import statistics
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "statarb"
MEMBERS = DIR / "membership.csv"
START = "2006-01-01"
ETFS = ["SPY", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "BIL"]


def yahoo(t: str) -> str:
    return t.replace(".", "-")


def fetch(symbol: str, retries: int = 3) -> dict:
    p1 = int(datetime(2006, 1, 1, tzinfo=timezone.utc).timestamp())
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(yahoo(symbol))}?period1={p1}&period2={int(time.time())}"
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
                c, a, v = q["close"][i], adj[i], (q.get("volume") or [None] * (i + 1))[i]
                if c is None or a is None or c <= 0 or a <= 0:
                    continue
                rows[datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")] = (c, a, v or 0)
            if not rows:
                raise RuntimeError("no rows")
            return rows
        except urllib.error.HTTPError as e:  # 404: Yahoo does not serve the ticker; no point retrying
            last = e
            if e.code == 404:
                break
            time.sleep(2 ** attempt)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 ** attempt)
    raise RuntimeError(f"{symbol}: {last}")


def main() -> int:
    tickers = sorted({r["ticker"] for r in csv.DictReader(MEMBERS.open())})
    syms = ETFS + [t for t in tickers if t not in ETFS]
    data, failed = {}, {}
    for k, s in enumerate(syms):
        try:
            data[s] = fetch(s)
        except RuntimeError as e:
            failed[s] = str(e)[:160]
        if k % 50 == 0:
            print(f"{k}/{len(syms)} done, {len(failed)} failed", flush=True)
        time.sleep(0.25)
    dates = sorted({d for s in data for d in data[s] if d >= START})
    cols = [s for s in syms if s in data]
    with gzip.open(DIR / "closes.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date"] + cols)
        for d in dates:
            w.writerow([d] + [f"{data[s][d][1]:.6g}" if d in data[s] else "" for s in cols])
    with (DIR / "monthly.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "month", "median_dollar_volume", "last_close"])
        for s in cols:
            by = {}
            for d, (c, a, v) in sorted(data[s].items()):
                if d >= START:
                    by.setdefault(d[:7], []).append((c, c * v))
            for mth, xs in sorted(by.items()):
                w.writerow([s, mth, f"{statistics.median(x[1] for x in xs):.4g}", f"{xs[-1][0]:.6g}"])
    rep = {"fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "asked": len(syms),
           "got": len(cols), "failed": failed, "first_date": dates[0] if dates else None,
           "last_date": dates[-1] if dates else None, "source": "query1.finance.yahoo.com v8 chart, adjusted close"}
    (DIR / "fetch_report.json").write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
    print(f"got {len(cols)} of {len(syms)}; failed {len(failed)}")
    return 0 if all(e in data for e in ETFS) else 1


if __name__ == "__main__":
    sys.exit(main())
