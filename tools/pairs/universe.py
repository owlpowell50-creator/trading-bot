"""The candidate pairs, chosen by economic logic BEFORE any price of them was looked at (written 14 Dec 2026, before
data/pairs/prices.csv existed). Research only; nothing here trades.

Every pair is two US-listed companies (or ETFs) that sell the same kind of product to the same customers, or whose
costs and revenues are driven by the same few prices, so a lasting gap between them needs a company-specific reason.
That is the economic prior; cointegration on the build period (tools/pairs/coint.py) is the statistical check that
comes second. Every pair listed here is tested, and every one counts as trials (pairs x parameter grid) in the
deflated Sharpe, whether or not it passes the screen.

Known bias, written down before the test: these are companies that exist and are well known in Dec 2026 (survivors).
A pair whose firm was taken over or went bankrupt between 2007 and 2025 cannot be on this list, which flatters
the results; the many-stock statistical-arbitrage work (tools/statarb, point-in-time S&P 500 membership) is the
place where that bias is measured.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

# (y, x, sector, the economic reason). The first symbol is regressed on the second.
PAIRS: List[Tuple[str, str, str, str]] = [
    # consumer staples and retail
    ("KO", "PEP", "staples", "the two global soft-drink brands; same bottlers, shelves, sugar and aluminium costs"),
    ("PG", "CL", "staples", "household and personal care; same retailers, same pulp, resin and oil-based inputs"),
    ("PG", "KMB", "staples", "paper-based household goods (nappies, tissue); pulp prices and the same retailers"),
    ("CL", "KMB", "staples", "household staples sold through the same grocery and mass channels"),
    ("HSY", "MDLZ", "staples", "chocolate and snacks; cocoa and sugar costs, same confectionery aisle"),
    ("CLX", "CHD", "staples", "US household cleaning and personal care brands; same retailers and resin costs"),
    ("WMT", "TGT", "retail", "US general-merchandise discounters; the same shopper and the same suppliers"),
    ("HD", "LOW", "retail", "the US home-improvement duopoly; housing turnover and repair spending drive both"),
    ("MCD", "YUM", "restaurants", "global franchised quick-service restaurants; beef/chicken costs and franchise fees"),
    # energy
    ("XOM", "CVX", "energy", "integrated oil majors; crude and gas prices, refining margins"),
    ("SLB", "HAL", "energy", "oilfield services; both sell to the same producers' drilling budgets"),
    ("VLO", "MPC", "energy", "US independent refiners; the crack spread sets both margins"),
    # financials
    ("JPM", "BAC", "banks", "US money-centre banks; the yield curve, loan growth and credit losses"),
    ("GS", "MS", "banks", "investment banks; underwriting, trading and wealth-management cycles"),
    ("USB", "PNC", "banks", "super-regional banks; deposits, the yield curve and commercial credit"),
    ("V", "MA", "payments", "the two card networks; consumer spending volume and cross-border travel"),
    # health care
    ("MRK", "PFE", "pharma", "large US pharma; drug pricing policy, patent cliffs, the same payers"),
    ("UNH", "ELV", "insurers", "US managed-care insurers; medical cost trend and Medicare rates"),
    ("ABT", "MDT", "medtech", "diversified medical devices; hospital procedure volumes"),
    # industrials and transport
    ("UPS", "FDX", "transport", "parcel delivery duopoly; e-commerce volume, fuel and labour"),
    ("CAT", "DE", "machinery", "heavy equipment; construction, mining and farm capital spending, steel costs"),
    ("LMT", "NOC", "defence", "US defence primes; the Pentagon budget"),
    ("UNP", "CSX", "rail", "US class I railroads; industrial and coal volumes, diesel"),
    ("NSC", "CSX", "rail", "the two eastern US railroads; the same freight market"),
    ("DAL", "UAL", "airlines", "US network airlines; jet fuel and business travel"),
    # technology
    ("TXN", "ADI", "semis", "analog chip makers; the industrial and auto chip cycle"),
    ("AMAT", "LRCX", "semis", "wafer-fab equipment; the same foundries' capital spending"),
    # telecom, utilities, materials, real estate
    ("T", "VZ", "telecom", "US wireless duopoly-era carriers; subscriber pricing and spectrum costs"),
    ("DUK", "SO", "utilities", "regulated south-eastern US utilities; interest rates and allowed returns"),
    ("AEP", "XEL", "utilities", "regulated multi-state utilities; interest rates and allowed returns"),
    ("NUE", "STLD", "steel", "US electric-arc-furnace steel makers; scrap and steel prices"),
    ("PSA", "EXR", "reits", "US self-storage REITs; the same rent market"),
    ("AVB", "EQR", "reits", "coastal US apartment REITs; the same rent market"),
    # ETF pairs (classic in the literature)
    ("EWA", "EWC", "countries", "Australia and Canada: commodity-exporting economies (Chan 2013's example pair)"),
    ("GDX", "GLD", "gold", "gold miners against gold: miners' profits are a lever on the gold price"),
]

SECTOR_ETF = {"staples": "XLP", "retail": "XLY", "restaurants": "XLY", "energy": "XLE", "banks": "XLF", "payments": "XLF",
              "pharma": "XLV", "insurers": "XLV", "medtech": "XLV", "transport": "XLI", "machinery": "XLI",
              "defence": "XLI", "rail": "XLI", "airlines": "XLI", "semis": "XLK", "telecom": "XLC", "utilities": "XLU",
              "steel": "XLB", "reits": "XLRE", "countries": "SPY", "gold": "GLD"}


def symbols() -> List[str]:
    """Every symbol the pairs need, plus SPY (benchmark) and BIL (cash)."""
    out = {"SPY", "BIL"}
    for y, x, _, _ in PAIRS:
        out |= {y, x}
    return sorted(out)


def name(p: Tuple[str, str, str, str]) -> str:
    return f"{p[0]}/{p[1]}"


def by_name() -> Dict[str, Tuple[str, str, str, str]]:
    return {name(p): p for p in PAIRS}
