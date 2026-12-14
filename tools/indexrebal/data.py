"""The study's inputs: the event table, the price cache (GitHub Actions only) and which series serves each event.
Standard library; no network."""
from __future__ import annotations

import csv
import gzip
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import calendar as CAL, match, wiki
from .fetch import PRICES, SYMBOLS_JSON

Bar = Tuple[float, float, float, int]          # adjusted open, adjusted close, raw close, volume


@lru_cache(maxsize=2)
def load_prices(path: str = str(PRICES)) -> Dict[str, Dict[str, Bar]]:
    out: Dict[str, Dict[str, Bar]] = {}
    with gzip.open(path, "rt") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["symbol"], {})[r["date"]] = (float(r["adj_open"]), float(r["adj_close"]), float(r["close"]),
                                                          int(float(r["volume"] or 0)))
    return out


def trading_days(prices: Dict[str, Dict[str, Bar]], market: str = "SPY") -> List[str]:
    return sorted(prices[market])


def events(days: List[str], prices: Dict[str, Dict[str, Bar]], symbols: Optional[dict] = None,
           constituents: Optional[List[dict]] = None) -> Tuple[List[dict], List[dict]]:
    """(usable, refused). One record per side of each table row (an addition and a deletion are separate events):
    {id, side, ticker, name, symbol, announced, effective, kind, quarterly, ann_i (first trading day after the
    announcement, when it is first tradable), last_i (the last trading day before the effective date: the index funds'
    closing-auction day), eff_i}. Refused records say why.

    Effective dates: S&P's releases say "effective prior to the open on <date>", so the funds trade at the close of
    the trading day before. A weekend date means the next session; a quarterly change that Wikipedia lists on the
    third Friday itself (it does so for some years) is in the index from the next session, so the funds trade at that
    Friday's close. An ad hoc change listed as "after the close" on its date would make our exit one day early; the
    table does not say which convention a row uses."""
    if symbols is None:
        symbols = json.loads(SYMBOLS_JSON.read_text())["symbols"]
    if constituents is None:
        constituents = wiki.constituents(wiki.CONSTITUENTS_WIKITEXT.read_text()) if wiki.CONSTITUENTS_WIKITEXT.exists() else []
    ok, bad = [], []
    for r in wiki.read_events():
        for side in ("added", "removed"):
            t, n = r[f"{side}_ticker"], r[f"{side}_name"]
            if not t and not n:
                continue
            rec = {"id": f"{r['effective']}:{side}:{t or n}", "side": side, "ticker": t, "name": n,
                   "announced": r["announced"], "effective": r["effective"], "kind": r["kind"], "reason": r["reason"],
                   "row": int(r["row"])}
            if r["effective"] < days[0] or r["effective"] > days[-1]:
                bad.append(dict(rec, why="outside the price calendar"))
                continue
            eff_i = CAL.first_on_or_after(days, r["effective"])
            if eff_i is not None and CAL.is_quarterly_friday(days[eff_i]) and eff_i + 1 < len(days):
                eff_i += 1      # Wikipedia sometimes lists a quarterly change on the third Friday itself (meaning
                                # "after that close"); the change is in the index from the next session's open
            last_i = eff_i - 1 if eff_i is not None else None
            ann_i = None
            if r["announced"]:
                a = CAL.first_on_or_after(days, r["announced"])
                ann_i = a + 1 if a is not None and days[a] == r["announced"] else a   # released after the close
            rec.update({"eff_i": eff_i, "last_i": last_i, "ann_i": ann_i,
                        "quarterly": CAL.is_quarterly_effective(days[eff_i], days) if eff_i is not None else False})
            need_from = days[max(0, (ann_i if ann_i is not None else last_i) - 1)]
            need_to = days[min(len(days) - 1, eff_i)]
            m = match.pick(t, n, need_from, need_to, symbols, constituents,
                           dates_of=lambda s: sorted(prices.get(s, {})))
            if not m["symbol"]:
                bad.append(dict(rec, why=m["why"]))
                continue
            rec["symbol"] = m["symbol"]
            rec["match"] = m["why"]
            ok.append(rec)
    return ok, bad


def aligned(prices: Dict[str, Dict[str, Bar]], symbols: List[str], days: List[str]) -> Dict[str, Dict[str, list]]:
    """{symbol: {"open": [...], "close": [...], "volume": [...]}} on the calendar (None where missing)."""
    out = {}
    for s in symbols:
        p = prices.get(s, {})
        out[s] = {"open": [p[d][0] if d in p else None for d in days],
                  "close": [p[d][1] if d in p else None for d in days],
                  "dollar_volume": [p[d][2] * p[d][3] if d in p else None for d in days]}
    return out
