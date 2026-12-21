"""SEC company facts for the hunt's stock ideas (asset growth, gross profitability, earnings drift). GitHub Actions
only (the cloud container cannot reach the SEC). Research only: reads public filings, places no orders.

For every ticker in data/statarb/closes.csv.gz: the CIK from the SEC's company_tickers.json, then its companyfacts.
Kept per (concept, period): the FIRST filing that reported it (its `filed` date), so a back-test sees only what was
public then (point in time; later restatements are ignored). Hosts: www.sec.gov and data.sec.gov (both approved before
5 Dec 2026). The User-Agent comes from the SEC_USER_AGENT secret, as in tools/sec_fundamentals.py.

Writes data/loop/sec_facts.csv.gz: ticker,cik,concept,start,end,val,filed,form,fp
Known bias: tickers come from today's price file, so companies that left the market and have no price there are
missing (survivorship), and a ticker that changed hands maps to today's CIK only."""
from __future__ import annotations

import csv
import gzip
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "loop" / "sec_facts.csv.gz"
PRICES = ROOT / "data" / "statarb" / "closes.csv.gz"
UA = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"
CONCEPTS = ("Assets", "GrossProfit", "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
            "CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "EarningsPerShareDiluted",
            "EarningsPerShareBasic", "NetIncomeLoss", "StockholdersEquity")
FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT"}


def get(url: str, tries: int = 4):
    for k in range(tries):
        time.sleep(0.13)                                     # under the SEC's 10 requests a second
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(5 * (k + 1))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (k + 1))
    return None


def first_filed(facts: dict) -> list:
    """(concept, start, end, val, filed, form, fp) keeping each period's first filing only."""
    out = []
    g = (facts.get("facts") or {}).get("us-gaap") or {}
    for c in CONCEPTS:
        units = (g.get(c) or {}).get("units") or {}
        unit = "USD/shares" if c.startswith("EarningsPerShare") else "USD"
        best = {}
        for o in units.get(unit, []):
            if o.get("form") not in FORMS or not o.get("filed") or not o.get("end"):
                continue
            k = (o.get("start") or "", o["end"])
            if k not in best or o["filed"] < best[k]["filed"]:
                best[k] = o
        for (s, e), o in best.items():
            out.append((c, s, e, o["val"], o["filed"], o["form"], o.get("fp") or ""))
    return out


def tickers() -> list:
    with gzip.open(PRICES, "rt") as f:
        head = next(csv.reader(f))
    skip = {"date", "SPY", "BIL", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"}
    return [t for t in head if t not in skip]


def main() -> int:
    m = get("https://www.sec.gov/files/company_tickers.json") or {}
    cik = {v["ticker"].upper(): int(v["cik_str"]) for v in m.values()}
    if not cik:
        print("company_tickers.json not reachable", file=sys.stderr)
        return 1
    rows, missing = 0, []
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["ticker", "cik", "concept", "start", "end", "val", "filed", "form", "fp"])
    for t in tickers():
        c = cik.get(t.upper().replace(".", "-")) or cik.get(t.upper())
        if not c:
            missing.append(t)
            continue
        doc = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json")
        if not doc:
            missing.append(t)
            continue
        for r in first_filed(doc):
            w.writerow([t, c, *r])
            rows += 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt") as f:
        f.write(buf.getvalue())
    print(f"rows {rows}, tickers missing {len(missing)}: {missing[:40]}")
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
