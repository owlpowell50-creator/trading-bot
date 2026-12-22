"""
fetch.py - price data for the blind 2019-2024 training simulation (runs in GitHub, where the data keys live).
It ran once, on 22 Dec 2026, through a workflow on the research branch that was then removed.

Writes to OUT (never committed: exchange data):
  bars5.json.gz    real 5-minute bars, regular session, 2018-2024, SIP feed, split-adjusted, 15 symbols chosen by a
                   rule known at the end of 2018 (three index funds + the 12 most-traded stocks of July-December 2018)
  missing.json.gz  daily closes (dividends and splits included) of S&P 500 members that data/statarb/closes.csv.gz lacks,
                   asked for as of the date they left the index, so a recycled ticker is not mistaken for the old company

Data only: the helper refuses everything except GET /v2/stocks/bars on data.alpaca.markets, so it cannot reach an order.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HOST = "https://data.alpaca.markets/v2/stocks/bars?"
NY = ZoneInfo("America/New_York")
DAY = ["SPY", "QQQ", "IWM", "AMZN", "AAPL", "META", "NFLX", "MSFT", "NVDA", "TSLA", "GOOGL", "AMD", "BAC", "JPM", "MU"]


def pages(q: dict):
    h = {"APCA-API-KEY-ID": os.environ["APCA_DT_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["APCA_DT_SECRET_KEY"]}
    token = None
    while True:
        if token:
            q["page_token"] = token
        for i in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request(HOST + urllib.parse.urlencode(q), headers=h), timeout=60) as r:
                    d = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504) or i == 7:
                    raise
                time.sleep(5 * (i + 1))
        for rows in (d.get("bars") or {}).values():
            yield from rows
        token = d.get("next_page_token")
        if not token:
            return


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    five, report = {}, {}
    for s in DAY:
        rows = []
        for y in range(2018, 2025):
            q = {"symbols": s, "timeframe": "5Min", "feed": "sip", "adjustment": "split", "limit": "10000",
                 "sort": "asc", "start": f"{y}-01-01T05:00:00Z", "end": f"{y}-12-31T23:00:00Z", "asof": "2024-12-31"}
            for b in pages(q):
                t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
                hm = t.strftime("%H:%M")
                if "09:30" <= hm <= "15:55":
                    rows.append([t.strftime("%Y-%m-%d"), hm, b["o"], b["h"], b["l"], b["c"], b["v"]])
        five[s] = rows
        report[s] = [len(rows), rows[0][:2], rows[-1][:2]]
        print(s, report[s], flush=True)
    with gzip.open(out / "bars5.json.gz", "wt") as f:
        json.dump(five, f)
    miss = {}
    for t, a, b in json.loads(Path("data/blindsim/missing_request.json").read_text()):
        try:
            q = {"symbols": t, "timeframe": "1Day", "feed": "sip", "adjustment": "all", "limit": "10000", "sort": "asc",
                 "start": f"{a}T00:00:00Z", "end": f"{b}T23:59:00Z", "asof": b}
            miss[t] = [[x["t"][:10], x["c"], x["v"]] for x in pages(q)]
        except Exception as e:                                     # one bad symbol must not lose the rest
            print("failed", t, type(e).__name__, getattr(e, "code", ""))
        print(t, len(miss.get(t, [])), flush=True)
    with gzip.open(out / "missing.json.gz", "wt") as f:
        json.dump(miss, f)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
