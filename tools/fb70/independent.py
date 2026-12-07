"""independent.py - recomputes the demonstrations' numbers with SEPARATE code and, where possible, a separate source:
SEC data straight from data.sec.gov's companyfacts API (not the bulk archive FB69.1 parsed), prices from Alpaca's
daily bars (not FB40's monthly arrays), the cross-market slope with numpy's least squares (not the pure-Python OLS).
Imports nothing from tools/fb70's computing modules, tools/factor_data.py or tools/fb691."""
from __future__ import annotations

import json
import os
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

UA = os.environ.get("SEC_USER_AGENT") or "TradingBotResearch admin@tradingbot-research.example"
REVENUE = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
           "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
           "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue", "OilAndGasRevenue"]
CONCEPTS = {"revenue": REVENUE, "net_income": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
            "ocf": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
            "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
            "assets": ["Assets"], "liabilities": ["Liabilities"],
            "shares_wad": ["WeightedAverageNumberOfDilutedSharesOutstanding"]}
FLOWS = {"revenue", "net_income", "ocf", "capex", "shares_wad"}
_cache = {}


def companyfacts(cik: str) -> dict:
    if cik in _cache:
        return _cache[cik]
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json"
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                _cache[cik] = json.loads(r.read())
                time.sleep(0.15)
                return _cache[cik]
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"data.sec.gov companyfacts {cik}: unreachable")


def first_filed(cf: dict, label: str, end: str, before: str) -> dict:
    """The earliest-filed annual (10-K family) value for the fiscal year ending within 20 days of `end`, filed before
    `before`; concepts tried in order, the first concept with any value wins."""
    e0 = date.fromisoformat(end)
    for concept in CONCEPTS[label]:
        node = (cf.get("facts") or {}).get("us-gaap", {}).get(concept)
        if not node:
            continue
        best = None
        for unit, obs in (node.get("units") or {}).items():
            for o in obs:
                if not str(o.get("form", "")).startswith("10-K") or o.get("filed", "9999") >= before:
                    continue
                try:
                    e = date.fromisoformat(o["end"])
                except (KeyError, ValueError):
                    continue
                if abs((e - e0).days) > 20:
                    continue
                if label in FLOWS:
                    try:
                        d = (e - date.fromisoformat(o["start"])).days
                    except (KeyError, ValueError):
                        continue
                    if not 330 <= d <= 400:
                        continue
                elif o.get("start"):
                    continue
                key = (o["filed"], abs((e - e0).days))
                if best is None or key < best[0]:
                    best = (key, {"value": float(o["val"]), "filed": o["filed"], "end": o["end"], "accession": o.get("accn"), "concept": concept})
        if best:
            return best[1]
    return {}


def daily_closes(symbols: list, start: str) -> dict:
    from bot.opportunity.marketdata import AlpacaData
    bars = AlpacaData().daily_bars(symbols, start, datetime.now(timezone.utc))
    return {s: {b["d"]: b["c"] for b in v} for s, v in bars.items()}


def period_return(closes: dict, start_month_end: str, end_month_end: str):
    """Total return between the last closes on or before two dates (adjusted 'all': dividends included)."""
    ds = sorted(closes)
    a = [d for d in ds if d <= start_month_end]
    b = [d for d in ds if d <= end_month_end]
    if not a or not b:
        return None
    return closes[b[-1]] / closes[a[-1]] - 1


def slope(x: list, y: list):
    import numpy as np
    A = np.vstack([np.asarray(x, float), np.ones(len(x))]).T
    coef, *_ = np.linalg.lstsq(A, np.asarray(y, float), rcond=None)
    return float(coef[0])


def month_end(m: str) -> str:
    y, mo = int(m[:4]), int(m[5:])
    nxt = date(y + (mo == 12), 1 if mo == 12 else mo + 1, 1)
    return (nxt - timedelta(days=1)).isoformat()
