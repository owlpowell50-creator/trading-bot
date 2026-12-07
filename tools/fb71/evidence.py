"""
Evidence access for the research loop: every figure comes back as an evidence item naming its filing.

  item = {"claim", "value", "unit", "cik", "ticker", "concept", "period_end", "accession", "filed", "source", "verifiable"}

Sources (all allowed by policy.py): the FB71 panel (SEC 10-K, first-filed values), FRED series in state/macro.json and
state/titan/credit_history.json, PROJECT TITAN's derived stock statistics and valuation, BOT 1's FD-691 registry.
"verifiable" is True when the raw SEC file is archived in the repo (data/fb68/sec), so anyone can re-check the figure.

BOT 1's FD-691 is applied, not rebuilt: for a former SPAC or shell, fiscal years ending before the closing are dropped.
"""
from __future__ import annotations

import gzip
import json
from functools import lru_cache
from pathlib import Path
from statistics import median

from . import policy

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT / "state" / "fb71" / "panel.json.gz"
RAW_DIR = ROOT / "data" / "fb68" / "sec"


@lru_cache(maxsize=1)
def panel() -> dict:
    policy.guard("read", str(PANEL))
    with gzip.open(PANEL, "rt") as fh:
        p = json.load(fh)
    fd = fd691()
    for cik, c in p["companies"].items():
        reg = fd.get(int(cik))
        c["fd691_dropped"] = []
        if reg:
            for e in list(c["years"]):
                if e < reg["closing"]:
                    c["fd691_dropped"].append(e)
                    del c["years"][e]
    return p


@lru_cache(maxsize=1)
def fd691() -> dict:
    p = ROOT / "state" / "fb691" / "registry.json"
    if not p.exists():
        return {}
    out = {}
    for e in json.loads(p.read_text()).get("entries", []):
        if e.get("merger_date"):
            out[int(e["cik"])] = {"closing": e["merger_date"], "public": (e.get("merger_public") or "")[:10], "kind": e.get("kind")}
    return out


@lru_cache(maxsize=1)
def raw_ciks() -> frozenset:
    return frozenset(int(p.name[3:13]) for p in RAW_DIR.glob("CIK*.json.gz") if ".submissions." not in p.name)


@lru_cache(maxsize=1)
def by_ticker() -> dict:
    """Every S&P 500 member symbol (both share classes: GOOG and GOOGL, FOX and FOXA, NWS and NWSA) -> CIK; the panel keeps one ticker per CIK."""
    out = {c["ticker"]: int(k) for k, c in panel()["companies"].items()}
    u = ROOT / "state" / "opportunity" / "universes" / "sp500.json"
    if u.exists():
        for m in json.loads(u.read_text())["members"]:
            if str(int(m["cik"])) in panel()["companies"]:
                out.setdefault(m["symbol"].upper(), int(m["cik"]))
                out.setdefault(m["symbol"].upper().replace(".", "-"), int(m["cik"]))
    return out


def company(x) -> dict:
    p = panel()["companies"]
    if isinstance(x, str) and not x.isdigit():
        x = by_ticker().get(x.upper())
    c = p.get(str(int(x))) if x is not None else None
    if c is not None:
        c = {**c, "cik": int(x)}
    return c


def companies():
    for k, c in panel()["companies"].items():
        yield {**c, "cik": int(k)}


def ends(c: dict) -> list:
    return sorted(c["years"])


def fact(c: dict, end: str, field: str):
    return (c["years"].get(end) or {}).get(field)


def val(c: dict, end: str, field: str):
    f = fact(c, end, field)
    return f["v"] if f else None


def item(c: dict, end: str, field: str, claim: str = "") -> dict:
    f = fact(c, end, field)
    if not f:
        return None
    return {"claim": claim or f"{c['ticker']} {field} for the year ended {end}", "value": f["v"], "unit": "shares" if field == "shares_diluted" else "USD",
            "cik": c["cik"], "ticker": c["ticker"], "concept": f["c"], "period_end": end, "accession": f["a"], "filed": f["f"],
            "source": f"SEC 10-K as first filed ({f['a']}), via state/fb71/panel.json.gz", "verifiable": c["cik"] in raw_ciks()}


def prior_end(c: dict, end: str):
    es = ends(c)
    i = es.index(end) if end in es else -1
    if i <= 0:
        return None
    prev = es[i - 1]
    from datetime import date
    gap = (date.fromisoformat(end) - date.fromisoformat(prev)).days
    return prev if 330 <= gap <= 400 else None


def growth(c: dict, end: str, field: str):
    p = prior_end(c, end)
    a, b = (val(c, p, field) if p else None), val(c, end, field)
    if a in (None, 0) or b is None or a < 0:
        return None, []
    return b / a - 1, [x for x in (item(c, p, field), item(c, end, field)) if x]


def ratio(c: dict, end: str, num: str, den: str):
    a, b = val(c, end, num), val(c, end, den)
    if a is None or b in (None, 0):
        return None, []
    return a / b, [x for x in (item(c, end, num), item(c, end, den)) if x]


def total_debt(c: dict, end: str):
    parts = [f for f in ("lt_debt_noncurrent", "lt_debt_current", "short_borrowings") if val(c, end, f) is not None]
    if parts:
        return sum(val(c, end, f) for f in parts), [item(c, end, f) for f in parts]
    t = val(c, end, "lt_debt_total")
    return (t, [item(c, end, "lt_debt_total")]) if t is not None else (None, [])


def short_debt_share(c: dict, end: str):
    d, ev = total_debt(c, end)
    if not d:
        return None, []
    s = sum(val(c, end, f) or 0 for f in ("lt_debt_current", "short_borrowings"))
    return s / d, ev


def interest(c: dict, end: str):
    for f in ("interest_expense", "interest_paid"):
        v = val(c, end, f)
        if v:
            return v, [item(c, end, f)], f
    return None, [], None


def ebitda(c: dict, end: str):
    oi, da = val(c, end, "operating_income"), val(c, end, "da")
    if oi is None or da is None:
        return None, []
    return oi + da, [item(c, end, "operating_income"), item(c, end, "da")]


def sector_of(c: dict) -> str:
    return c.get("sector")


FINANCIAL_SECTORS = {"Financials", "Real Estate"}


def nonfinancial(c: dict) -> bool:
    return c.get("sector") not in FINANCIAL_SECTORS


# --------------------------------------------------------------------------------------------- macro and market (derived)
@lru_cache(maxsize=1)
def macro() -> dict:
    policy.guard("read", str(ROOT / "state" / "macro.json"))
    return json.loads((ROOT / "state" / "macro.json").read_text())


@lru_cache(maxsize=1)
def credit() -> dict:
    p = ROOT / "state" / "titan" / "credit_history.json"
    policy.guard("read", str(p))
    return json.loads(p.read_text())


@lru_cache(maxsize=1)
def stock_stats() -> dict:
    p = ROOT / "state" / "titan" / "stock_stats.json"
    policy.guard("read", str(p))
    return json.loads(p.read_text())


@lru_cache(maxsize=1)
def valuation() -> dict:
    p = ROOT / "state" / "titan" / "valuation.json"
    policy.guard("read", str(p))
    return json.loads(p.read_text())


@lru_cache(maxsize=1)
def network() -> dict:
    p = ROOT / "state" / "titan" / "network.json"
    policy.guard("read", str(p))
    return json.loads(p.read_text())


def series(name: str):
    s = macro()["series"].get(name) or {}
    return list(zip(s.get("dates") or [], s.get("values") or []))


def med(xs):
    xs = [x for x in xs if x is not None]
    return median(xs) if xs else None


def latest_end(c: dict, max_end: str = None):
    es = [e for e in ends(c) if not max_end or e <= max_end]
    return es[-1] if es else None
