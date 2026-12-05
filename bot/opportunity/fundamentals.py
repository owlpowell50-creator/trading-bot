"""
fundamentals.py - company fundamentals for the Trading Opportunity Analyst, read from the Financial Brain's SEC warehouse.

Source: the `sec-data` branch file `sec_fundamentals.jsonl.gz`, built by tools/sec_fundamentals.py (workflow "SEC data")
from SEC companyfacts (10-K / 20-F / 40-F annual values) and SEC submissions (recent filings). Every metric below carries
the period end, the filing date, the form and the XBRL concept it came from. Nothing is estimated except the earnings
window, which is labelled as an estimate from the company's fiscal calendar.

Fundamentals move slowly: for day trading they are context and risk flags only, never a short-term price signal.

NOT POINT IN TIME (coordination finding F-004, 5 Dec 2026): the warehouse keeps the LATEST filing's value for each period
(restatements included) and only six fiscal years, with that latest filing's date. It is right for a scan of today, wrong
for any past date. metrics() therefore refuses dates more than LIVE_TOLERANCE_DAYS before the newest filing date in the file
(reported as unavailable, never approximated); a historical replay must use first-filed values (tools/factor_data.py).
"""
from __future__ import annotations

import gzip
import json
from datetime import date, timedelta
from pathlib import Path

from ..data import ROOT

SEC_FILE = ROOT / "data" / "sec_fundamentals.jsonl.gz"
STALE_DAYS = 455                 # latest annual period older than ~15 months = stale
LIVE_TOLERANCE_DAYS = 10         # how far before the warehouse's build a scan date may be and still count as "today"
SOURCE = "SEC EDGAR companyfacts and submissions via the sec-data branch (tools/sec_fundamentals.py)"


def load(path: Path | str | None = None) -> dict:
    """{ticker: record}; every ticker a company lists maps to its record. {} if the file is missing."""
    p = Path(path or SEC_FILE)
    if not p.exists():
        return {}
    out = {}
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            for t in r.get("tickers") or [r.get("ticker")]:
                if t:
                    out.setdefault(t.upper().replace("-", "."), r)
    return out


def _series(rec, label):
    return (rec.get("annual") or {}).get(label) or []


def _latest(rec, label, as_of: str):
    """Latest annual value whose filing date is on or before as_of (point-in-time)."""
    ok = [x for x in _series(rec, label) if (x.get("filed") or "9999") <= as_of]
    return ok[-1] if ok else None


def _prev(rec, label, end: str, as_of: str):
    ok = [x for x in _series(rec, label) if x["end"] < end and (x.get("filed") or "9999") <= as_of]
    return ok[-1] if ok else None


def _prov(x):
    return {k: x.get(k) for k in ("end", "filed", "form", "concept", "unit")} if x else None


def _ratio(a, b):
    try:
        return a / b if a is not None and b not in (None, 0) else None
    except TypeError:
        return None


def metrics(rec: dict, as_of: str) -> dict:
    """Fundamental metrics known on `as_of` (ISO date), each with provenance. Missing inputs give None, never a guess."""
    if not rec:
        return {"available": False, "why": "company not in the SEC warehouse (ETFs and some foreign issuers file no 10-K)"}
    newest = (rec.get("last_filing") or {}).get("date") or (rec.get("last_annual") or {}).get("date")
    if newest and (date.fromisoformat(newest) - date.fromisoformat(as_of)).days > LIVE_TOLERANCE_DAYS:
        return {"available": False, "why": f"the SEC warehouse is restated, not point in time (F-004): no fundamentals for {as_of}, "
                                           f"which is before this company's newest filing ({newest})"}
    g = lambda k: _latest(rec, k, as_of)  # noqa: E731
    rev, ni, oi, gp = g("Revenue"), g("Net income"), g("Operating income"), g("Gross profit")
    ocf, capex, ta, tl = g("Operating cash flow"), g("Capex"), g("Total assets"), g("Total liabilities")
    ca, cl, eq, ltd, ie = g("Current assets"), g("Current liabilities"), g("Shareholders' equity"), g("Long-term debt"), g("Interest expense")
    eps = g("Diluted EPS")
    prev_rev = _prev(rec, "Revenue", rev["end"], as_of) if rev else None
    v = lambda x: x["val"] if x else None  # noqa: E731
    fcf = v(ocf) - v(capex) if ocf and capex else (v(ocf) if ocf and not capex else None)
    m = {
        "available": True, "cik": rec.get("cik"), "name": rec.get("name"), "sic": rec.get("sic"), "sic_desc": rec.get("sic_desc"),
        "fiscal_year_end": rec.get("fiscal_year_end"), "source": SOURCE,
        "revenue": v(rev), "revenue_growth": _ratio(v(rev) - v(prev_rev), abs(v(prev_rev))) if rev and prev_rev and v(prev_rev) else None,
        "gross_margin": _ratio(v(gp), v(rev)), "operating_margin": _ratio(v(oi), v(rev)), "net_margin": _ratio(v(ni), v(rev)),
        "operating_cash_flow": v(ocf), "capex": v(capex), "free_cash_flow": fcf, "fcf_margin": _ratio(fcf, v(rev)),
        "capex_intensity": _ratio(v(capex), v(rev)),
        "accruals_to_assets": _ratio(v(ni) - v(ocf), v(ta)) if ni and ocf else None,
        "debt_to_assets": _ratio(v(ltd), v(ta)), "liabilities_to_assets": _ratio(v(tl), v(ta)),
        "current_ratio": _ratio(v(ca), v(cl)), "roe": _ratio(v(ni), v(eq)) if eq and v(eq) and v(eq) > 0 else None,
        "interest_coverage": _ratio(v(oi), v(ie)), "diluted_eps": v(eps), "net_income": v(ni),
        "provenance": {k: _prov(x) for k, x in (("revenue", rev), ("prior_revenue", prev_rev), ("net_income", ni), ("operating_income", oi),
                                                ("operating_cash_flow", ocf), ("capex", capex), ("total_assets", ta), ("long_term_debt", ltd),
                                                ("current_assets", ca), ("current_liabilities", cl), ("equity", eq), ("diluted_eps", eps)) if x},
    }
    latest_end = max((x["end"] for x in (rev, ni, ocf, ta) if x), default=None)
    m["latest_period_end"] = latest_end
    m["stale"] = latest_end is None or (date.fromisoformat(as_of) - date.fromisoformat(latest_end)).days > STALE_DAYS
    la = rec.get("last_annual") or {}
    m["last_annual_filing"] = {"form": la.get("form"), "date": la.get("date"), "accession": la.get("accession")} if la else None
    return m


def is_financial(m: dict) -> bool:
    """Banks, insurers, brokers and REITs (SEC SIC 6000-6799): their cash flow, debt and margins are not comparable."""
    try:
        return 6000 <= int(m.get("sic") or 0) <= 6799
    except ValueError:
        return False


def quality(m: dict) -> dict:
    """Financial-quality checks (pass / fail / unknown each) and a share of passes among the known ones. Not applied to
    financial companies (SIC 6000-6799): a bank's operating cash flow and debt mean something else (deposits, trading)."""
    if not m.get("available"):
        return {"score": None, "known": 0, "checks": {}}
    if is_financial(m):
        return {"score": None, "known": 0, "checks": {}, "why": f"not scored: financial company (SIC {m.get('sic')}, {m.get('sic_desc')}); "
                "industrial cash-flow, margin and debt checks do not apply to banks, insurers or REITs"}
    tests = {
        "revenue growing": (m["revenue_growth"], lambda x: x > 0),
        "operating profit": (m["operating_margin"], lambda x: x > 0),
        "positive free cash flow": (m["free_cash_flow"], lambda x: x > 0),
        "earnings backed by cash (accruals <= 5% of assets)": (m["accruals_to_assets"], lambda x: x <= 0.05),
        "moderate debt (long-term debt < 40% of assets)": (m["debt_to_assets"], lambda x: x < 0.40),
        "liquid (current ratio > 1)": (m["current_ratio"], lambda x: x > 1.0),
        "return on equity > 10%": (m["roe"], lambda x: x > 0.10),
    }
    checks = {k: (None if val is None else bool(fn(val))) for k, (val, fn) in tests.items()}
    known = [x for x in checks.values() if x is not None]
    return {"score": round(sum(known) / len(known), 3) if known else None, "known": len(known), "checks": checks}


def valuation(m: dict, price: float) -> dict:
    """Earnings yield and free-cash-flow yield at `price`. Shares are implied as net income / diluted EPS (the warehouse
    has no share count); EPS from before a later stock split would distort this, so it is labelled an assumption."""
    if not m.get("available") or not price:
        return {"available": False}
    eps, ni, fcf = m.get("diluted_eps"), m.get("net_income"), m.get("free_cash_flow")
    out = {"available": True, "assumption": "shares implied as net income / diluted EPS from the latest 10-K; not split-checked"}
    out["pe"] = round(price / eps, 2) if eps and eps > 0 else None
    out["earnings_yield"] = round(eps / price, 4) if eps else None
    shares = ni / eps if ni and eps and eps != 0 and ni / eps > 0 else None
    out["fcf_yield"] = round(fcf / (shares * price), 4) if fcf is not None and shares else None
    return out


def earnings_window(rec: dict, start: str, end: str) -> dict:
    """Does [start, end] overlap a likely quarterly report? ESTIMATED from the fiscal year end: quarters end every three
    months from it, and companies usually report 20-60 days after a quarter ends. Not a confirmed date."""
    fye = (rec or {}).get("fiscal_year_end")
    if not fye or len(fye) != 4:
        return {"known": False, "why": "no fiscal year end in the SEC record (likely an ETF): earnings dates unknown"}
    mm, dd = int(fye[:2]), int(fye[2:])
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    hits = []
    for y in (s.year - 1, s.year, s.year + 1):
        for k in range(4):
            m = (mm - 3 * k - 1) % 12 + 1
            yy = y if m <= mm else y - 1
            try:
                qe = date(yy, m, min(dd, 28 if m == 2 else 30 if m in (4, 6, 9, 11) else 31))
            except ValueError:
                continue
            a, b = qe + timedelta(days=20), qe + timedelta(days=60)
            if a <= e and b >= s:
                hits.append({"quarter_end": qe.isoformat(), "window": [a.isoformat(), b.isoformat()]})
    recent_8k = [x for x in (rec.get("recent") or []) if x.get("form") == "8-K"]
    return {"known": True, "estimated": True, "overlaps": bool(hits), "windows": sorted(hits, key=lambda h: h["quarter_end"]),
            "method": "fiscal-calendar estimate: report 20-60 days after each quarter end (not a confirmed date)",
            "recent_8k": [{"date": x.get("date"), "accession": x.get("acc")} for x in recent_8k[:3]]}


def disclosures(rec: dict, as_of: str, days: int = 30) -> list:
    """Company filings dated within `days` before as_of (8-K, 10-Q, 10-K...). Dated facts, not 'today's news'."""
    lo = (date.fromisoformat(as_of) - timedelta(days=days)).isoformat()
    keep = {"8-K", "10-Q", "10-K", "10-K/A", "10-Q/A", "6-K", "20-F", "S-1", "S-3", "424B5", "SC 13D", "SC 13G"}
    return [{"form": x.get("form"), "filed": x.get("date"), "period": x.get("report"), "accession": x.get("acc")}
            for x in (rec or {}).get("recent") or [] if x.get("form") in keep and lo <= (x.get("date") or "") <= as_of]
