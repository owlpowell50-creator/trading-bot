"""Every 13F-HR of Polaris Wealth Advisory Group (CIK 1582968) from SEC EDGAR, position by position. GitHub Actions
only (the cloud container cannot reach the SEC). Research only: reads public filings, places no orders.

Writes data/polaris/holdings.csv: period, filed, accession, issuer, class, cusip, value_usd, shares, put_call.
13F values were reported in thousands of dollars until the end of 2022 and in dollars from 2023; both are written in
dollars here. 13Fs leave out cash, mutual funds and bonds held directly."""
from __future__ import annotations

import csv
import gzip
import json
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "polaris" / "holdings.csv"
UA = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"
CIK = 1582968


def get(url: str, tries: int = 4) -> bytes:
    last = None
    for k in range(tries):
        time.sleep(0.2)                                      # well under the SEC's 10 requests a second
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return gzip.decompress(raw) if r.headers.get("Content-Encoding") == "gzip" else raw
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(4 * (k + 1))
    raise RuntimeError(f"{url}: {last}")


def filings() -> list:
    d = json.loads(get(f"https://data.sec.gov/submissions/CIK{CIK:010d}.json"))
    blocks = [d["filings"]["recent"]]
    for f in d["filings"].get("files", []):
        blocks.append(json.loads(get("https://data.sec.gov/submissions/" + f["name"])))
    out = []
    for b in blocks:
        for form, acc, filed, per in zip(b["form"], b["accessionNumber"], b["filingDate"], b["reportDate"]):
            if form.startswith("13F-HR"):
                out.append((per, filed, acc, form))
    return sorted(out)


def table(acc: str) -> list:
    base = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/"
    items = json.loads(get(base + "index.json"))["directory"]["item"]
    for it in items:
        n = it["name"]
        if not n.lower().endswith(".xml") or n.lower() == "primary_doc.xml":
            continue
        root = ET.fromstring(get(base + n))
        rows = []
        for e in root.iter():
            if e.tag.split("}")[-1] != "infoTable":
                continue
            v = {}
            for x in e.iter():
                v.setdefault(x.tag.split("}")[-1], (x.text or "").strip())
            rows.append(v)
        if rows:
            return rows
    return []


def main() -> int:
    fs = filings()
    print(len(fs), "13F-HR filings", fs[0][:2], fs[-1][:2])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    empty = []
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["period", "filed", "accession", "form", "issuer", "class", "cusip", "value_usd", "shares", "put_call"])
        for per, filed, acc, form in fs:
            rows = table(acc)
            if not rows:
                empty.append(acc)
            mult = 1 if filed >= "2023-01-03" else 1000
            for r in rows:
                w.writerow([per, filed, acc, form, r.get("nameOfIssuer"), r.get("titleOfClass"), r.get("cusip"),
                            int(float(r.get("value") or 0) * mult), r.get("sshPrnamt"), r.get("putCall", "")])
            print(per, filed, form, len(rows), sum(int(float(r.get("value") or 0)) for r in rows) * mult)
    print("no table read:", empty)
    return 1 if len(empty) > 3 else 0


if __name__ == "__main__":
    sys.exit(main())
