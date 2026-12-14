"""Download the inputs of the index-rebalancing study. Runs in GitHub Actions (the cloud container and the owner's Mac
VM cannot reach Wikipedia or Yahoo). Research only: reads public pages and prices, places no orders.

  python -m tools.indexrebal.fetch wiki     the two Wikipedia articles' wikitext (CC BY-SA 4.0) with revision ids,
                                            parsed into data/indexrebal/sp500_changes.csv  (committed)
  python -m tools.indexrebal.fetch prices   daily bars from Yahoo for every ticker the events name, plus SPY, into
                                            data/indexrebal/cache/prices.csv.gz            (NOT committed: Yahoo's
                                            data stay in the Actions cache; only our own statistics are committed)

Ticker identity: Wikipedia gives the ticker at the time of the change, and tickers are reused. For each event we
fetch the ticker as written and, where the company is in today's constituents table under another symbol, that
symbol too. Yahoo's own company name for each symbol is saved (data/indexrebal/symbols.json) so the study can refuse
a symbol whose name does not match the company in the event (tools/indexrebal/match.py).
"""
from __future__ import annotations

import csv
import gzip
import json
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import wiki

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "indexrebal" / "cache"
PRICES = CACHE / "prices.csv.gz"
SYMBOLS_JSON = ROOT / "data" / "indexrebal" / "symbols.json"
REVISIONS = wiki.SOURCE_DIR / "revisions.json"
UA = "index-rebalancing-research/1.0 (python-urllib; research only)"
ARTICLES = {"historical_components_of_the_sp500": "Historical components of the S&P 500",
            "list_of_sp500_companies": "List of S&P 500 companies"}
ALWAYS = ["SPY", "RSP", "IWM", "MDY"]


def _get(url: str, retries: int = 4) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    last = None
    for a in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=40, context=ssl.create_default_context()) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 404):          # no such symbol: retrying will not help
                break
            time.sleep(2 ** a + 1)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 ** a + 1)
    raise RuntimeError(f"{url}: {last}")


def fetch_wiki() -> dict:
    wiki.SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    revs = {}
    for key, title in ARTICLES.items():
        q = urllib.parse.quote(title.replace(" ", "_"), safe="")
        meta = json.loads(_get("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
                               f"&rvprop=ids%7Ctimestamp&titles={q}"))
        page = next(iter(meta["query"]["pages"].values()))
        rev = page["revisions"][0]
        text = _get(f"https://en.wikipedia.org/w/index.php?title={q}&action=raw&oldid={rev['revid']}").decode("utf-8")
        (wiki.SOURCE_DIR / f"{key}.wikitext").write_text(text)
        revs[key] = {"title": title, "revid": rev["revid"], "timestamp": rev["timestamp"],
                     "url": f"https://en.wikipedia.org/w/index.php?title={q}&oldid={rev['revid']}",
                     "licence": "CC BY-SA 4.0 (Wikipedia contributors)",
                     "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    REVISIONS.write_text(json.dumps(revs, indent=1) + "\n")
    out = wiki.build()
    print("wiki:", out)
    return out


def yahoo_symbol(t: str) -> str:
    return t.replace(".", "-").replace("/", "-")


def wanted_symbols() -> list:
    from . import match
    ev = wiki.read_events()
    cons = wiki.constituents(wiki.CONSTITUENTS_WIKITEXT.read_text()) if wiki.CONSTITUENTS_WIKITEXT.exists() else []
    syms = set(ALWAYS)
    for e in ev:
        for side in ("added", "removed"):
            t, n = e[f"{side}_ticker"], e[f"{side}_name"]
            if not t:
                continue
            syms.add(yahoo_symbol(t))
            alt = match.current_symbol(n, cons)
            if alt:
                syms.add(yahoo_symbol(alt))
    return sorted(syms)


def fetch_symbol(sym: str) -> tuple:
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(sym)}?period1=0&period2={int(time.time())}"
           "&interval=1d&events=div%2Csplit&includeAdjustedClose=true")
    d = json.loads(_get(url, retries=3))
    res = d["chart"]["result"][0]
    meta = res.get("meta", {})
    q = res["indicators"]["quote"][0]
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
    rows = []
    for i, t in enumerate(res.get("timestamp") or []):
        c, a = q["close"][i], adj[i]
        if c is None or a is None or c <= 0:
            continue
        o = q["open"][i] if q["open"][i] is not None else c
        v = q["volume"][i] or 0
        rows.append((datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d"), o * a / c, a, c, v))
    info = {"long_name": meta.get("longName"), "short_name": meta.get("shortName"),
            "type": meta.get("instrumentType"), "first": rows[0][0] if rows else None, "last": rows[-1][0] if rows else None,
            "days": len(rows)}
    return rows, info


def fetch_prices(incremental: bool = True) -> int:
    """All wanted symbols; with `incremental`, symbols already in the cache (and Yahoo's earlier refusals) are kept
    and only new ones are downloaded."""
    CACHE.mkdir(parents=True, exist_ok=True)
    syms = wanted_symbols()
    info, failed, old_rows = {}, [], []
    if incremental and PRICES.exists() and SYMBOLS_JSON.exists():
        prev = json.loads(SYMBOLS_JSON.read_text()).get("symbols", {})
        keep = {s for s in syms if s in prev}
        with gzip.open(PRICES, "rt") as f:
            old_rows = [r for r in csv.reader(f)][1:]
        old_rows = [r for r in old_rows if r[0] in keep]
        info = {s: prev[s] for s in keep}
        failed = [s for s in keep if prev[s].get("error")]
        syms = [s for s in syms if s not in keep]
        print(f"cache: {len(keep)} symbols kept, {len(syms)} to fetch")
    with gzip.open(PRICES, "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "date", "adj_open", "adj_close", "close", "volume"])
        w.writerows(old_rows)
        for k, s in enumerate(syms):
            try:
                rows, meta = fetch_symbol(s)
            except Exception as e:  # noqa: BLE001 - a missing symbol is listed, never invented
                failed.append(s)
                info[s] = {"error": str(e)[:200]}
                continue
            info[s] = meta
            for d, o, a, c, v in rows:
                w.writerow([s, d, f"{o:.7g}", f"{a:.7g}", f"{c:.7g}", int(v)])
            if k % 50 == 0:
                print(f"{k}/{len(syms)} {s}: {meta['days']} days", flush=True)
            time.sleep(0.25)
    SYMBOLS_JSON.write_text(json.dumps({"fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                        "source": "query1.finance.yahoo.com (chart API, adjusted closes)",
                                        "requested": len(info), "failed": sorted(failed), "symbols": info},
                                       indent=0, sort_keys=True) + "\n")
    print(f"prices: {len(info) - len(failed)} of {len(info)} symbols; failed {len(failed)}")
    return 0 if "SPY" not in failed else 1


def main(argv) -> int:
    what = argv[0] if argv else "all"
    if what in ("wiki", "all"):
        fetch_wiki()
    if what in ("prices", "all"):
        return fetch_prices()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
