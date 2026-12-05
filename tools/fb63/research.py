"""
research.py - Financial Brain 63.0 research on the frozen snapshot only: fundamentals fact sheet, valuation scenarios,
technical indicators, news and macro summaries, the investment thesis, challenge checks and position risk.

Pure functions of the snapshot records: no network, no state files. Every number keeps its source (SEC accession and
filing date, price date, FRED observation date). Estimates are labelled as estimates; facts as facts.
"""
from __future__ import annotations

import gzip
import json
import math
import statistics as st
from datetime import date, timedelta

from .common import D, SNAP, read_csv, read_json

ANNUAL_FORMS = {"10-K", "10-K/A", "10-KT", "10-KT/A"}
QUARTER_FORMS = {"10-Q", "10-Q/A"}
C = {  # label: (taxonomy, [concepts in priority order], unit)
    "revenue": ("us-gaap", ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                            "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
                            "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue",
                            "OilAndGasRevenue"], "USD"),
    "gross_profit": ("us-gaap", ["GrossProfit"], "USD"),
    "operating_income": ("us-gaap", ["OperatingIncomeLoss"], "USD"),
    "pretax_income": ("us-gaap", ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                                  "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"], "USD"),
    "income_tax": ("us-gaap", ["IncomeTaxExpenseBenefit"], "USD"),
    "net_income": ("us-gaap", ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"], "USD"),
    "ocf": ("us-gaap", ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], "USD"),
    "capex": ("us-gaap", ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"], "USD"),
    "d_and_a": ("us-gaap", ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet",
                            "Depreciation"], "USD"),
    "sbc": ("us-gaap", ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"], "USD"),
    "interest_expense": ("us-gaap", ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"], "USD"),
    "dividends_paid": ("us-gaap", ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"], "USD"),
    "buybacks": ("us-gaap", ["PaymentsForRepurchaseOfCommonStock"], "USD"),
    "cash": ("us-gaap", ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"], "USD"),
    "short_investments": ("us-gaap", ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"], "USD"),
    "debt_long": ("us-gaap", ["LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"], "USD"),
    "debt_current": ("us-gaap", ["LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings", "CommercialPaper"], "USD"),
    "assets_current": ("us-gaap", ["AssetsCurrent"], "USD"),
    "liabilities_current": ("us-gaap", ["LiabilitiesCurrent"], "USD"),
    "inventory": ("us-gaap", ["InventoryNet"], "USD"),
    "receivables": ("us-gaap", ["AccountsReceivableNetCurrent"], "USD"),
    "assets": ("us-gaap", ["Assets"], "USD"),
    "liabilities": ("us-gaap", ["Liabilities"], "USD"),
    "equity": ("us-gaap", ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"], "USD"),
    "eps_diluted": ("us-gaap", ["EarningsPerShareDiluted"], "USD/shares"),
    "diluted_shares": ("us-gaap", ["WeightedAverageNumberOfDilutedSharesOutstanding"], "shares"),
    "shares_outstanding": ("dei", ["EntityCommonStockSharesOutstanding"], "shares"),
}
FLOWS = {"revenue", "gross_profit", "operating_income", "pretax_income", "income_tax", "net_income", "ocf", "capex", "d_and_a", "sbc",
         "interest_expense", "dividends_paid", "buybacks", "eps_diluted", "diluted_shares"}


# ------------------------------------------------------------------------------------------------ snapshot
def load(snap=SNAP) -> dict:
    ident = read_json(snap / "identity.json")
    sym = ident["symbol_at_decision"]
    with gzip.open(snap / "sec_companyfacts.json.gz", "rt") as fh:
        cf = json.load(fh)
    prices = {}
    for p in sorted(snap.glob("prices_*.csv")):
        prices[p.stem[len("prices_"):]] = read_csv(p)
    return {"identity": ident, "symbol": sym, "cf": cf, "prices": prices,
            "corporate_actions": {p.stem[len("corporate_actions_"):]: read_json(p) for p in snap.glob("corporate_actions_*.json")},
            "filings": read_json(snap / "sec_filings.json"), "news": read_json(snap / "news.json"),
            "news_market": read_json(snap / "news_market.json"), "macro": read_json(snap / "macro.json"),
            "quant": read_json(snap / "quant_validation.json"), "crosscheck": read_json(snap / "crosscheck.json"),
            "selection": read_json(snap / "selection.json"), "manifest": read_json(snap / "MANIFEST.json")}


def bars_fb45(rows) -> list:
    return [{"d": r["date"], "o": r["open"], "h": r["high"], "l": r["low"], "c": r["close"], "v": r["volume"]} for r in rows
            if None not in (r["open"], r["high"], r["low"], r["close"])]


# ------------------------------------------------------------------------------------------------ SEC facts
def _dur(v):
    try:
        return (date.fromisoformat(v["end"]) - date.fromisoformat(v["start"])).days
    except (KeyError, ValueError, TypeError):
        return None


def series(cf: dict, label: str, kind: str) -> dict:
    """{period end: {value, filed, form, accn, concept, start}} with the FIRST filing of each period (across the
    concepts in priority order). kind: annual | quarter | ytd | instant."""
    tax, concepts, unit = C[label]
    out = {}
    for ci, c in enumerate(concepts):
        vals = (((cf.get("facts") or {}).get(tax) or {}).get(c) or {}).get("units", {}).get(unit) or []
        for v in vals:
            if v.get("val") is None or not v.get("end") or not v.get("filed"):
                continue
            form = v.get("form") or ""
            d = _dur(v)
            if kind == "annual":
                if form not in ANNUAL_FORMS or d is None or not 330 <= d <= 400:
                    continue
            elif kind == "quarter":
                if form not in QUARTER_FORMS or d is None or not 80 <= d <= 100:
                    continue
            elif kind == "ytd":
                if form not in QUARTER_FORMS or d is None or not 170 <= d <= 285:
                    continue
            elif kind == "instant":
                if v.get("start") or (form not in ANNUAL_FORMS | QUARTER_FORMS and tax != "dei"):
                    continue
            rec = {"value": float(v["val"]), "filed": v["filed"], "form": form, "accn": v.get("accn"), "concept": c,
                   "start": v.get("start"), "end": v["end"]}
            cur = out.get(v["end"])
            if cur is None or (rec["filed"], ci) < (cur["filed"], cur["_ci"]):
                out[v["end"]] = {**rec, "_ci": ci}
    return {k: {kk: vv for kk, vv in v.items() if kk != "_ci"} for k, v in sorted(out.items())}


def _near(s: dict, end: str, tol=20):
    e0 = date.fromisoformat(end)
    best = None
    for k, v in s.items():
        dd = abs((date.fromisoformat(k) - e0).days)
        if dd <= tol and (best is None or dd < best[0]):
            best = (dd, v)
    return best[1] if best else None


def fact_sheet(cf: dict) -> dict:
    A = {k: series(cf, k, "annual") for k in FLOWS if k not in ("shares_outstanding",)}
    I = {k: series(cf, k, "instant") for k in C if k not in FLOWS}
    Q = {k: series(cf, k, "quarter") for k in ("revenue", "operating_income", "net_income", "eps_diluted", "gross_profit")}
    Y = {k: series(cf, k, "ytd") for k in ("revenue", "net_income", "ocf", "capex", "operating_income")}
    fy_ends = sorted(A["revenue"])[-5:]
    years = []
    for e in fy_ends:
        g = lambda k: (_near(A[k], e) or {}).get("value")  # noqa: E731
        gi = lambda k: (_near(I[k], e) or {}).get("value")  # noqa: E731
        y = {"fiscal_year_end": e, "filed": A["revenue"][e]["filed"], "form": A["revenue"][e]["form"], "accn": A["revenue"][e]["accn"],
             **{k: g(k) for k in A}, **{k: gi(k) for k in I if k != "shares_outstanding"}}
        years.append(y)
    for a, b in zip(years, years[1:]):
        b["revenue_growth"] = b["revenue"] / a["revenue"] - 1 if a.get("revenue") and b.get("revenue") else None
        b["diluted_shares_change"] = (b["diluted_shares"] / a["diluted_shares"] - 1) if a.get("diluted_shares") and b.get("diluted_shares") else None
        avg_assets = (a["assets"] + b["assets"]) / 2 if a.get("assets") and b.get("assets") else None
        b["accruals_to_assets"] = (b["net_income"] - b["ocf"]) / avg_assets if avg_assets and b.get("ocf") is not None and b.get("net_income") is not None else None
    for y in years:
        r, oi, ni, ocf, cx, da = (y.get(k) for k in ("revenue", "operating_income", "net_income", "ocf", "capex", "d_and_a"))
        y["gross_margin"] = y["gross_profit"] / r if r and y.get("gross_profit") is not None else None
        y["operating_margin"] = oi / r if r and oi is not None else None
        y["net_margin"] = ni / r if r and ni is not None else None
        y["fcf"] = ocf - (cx or 0) if ocf is not None else None
        y["fcf_margin"] = y["fcf"] / r if r and y["fcf"] is not None else None
        y["cash_conversion"] = ocf / ni if ocf is not None and ni and ni > 0 else None
        y["capex_to_revenue"] = cx / r if r and cx is not None else None
        y["ebitda_est"] = oi + da if oi is not None and da is not None else None
        debt = (y.get("debt_long") or 0) + (y.get("debt_current") or 0)
        cash = (y.get("cash") or 0) + (y.get("short_investments") or 0)
        y["debt_total"] = debt if (y.get("debt_long") is not None or y.get("debt_current") is not None) else None
        y["net_debt"] = debt - cash if y["debt_total"] is not None or y.get("cash") is not None else None
        y["net_debt_to_ebitda"] = y["net_debt"] / y["ebitda_est"] if y["net_debt"] is not None and y["ebitda_est"] and y["ebitda_est"] > 0 else None
        y["interest_coverage"] = oi / y["interest_expense"] if oi is not None and y.get("interest_expense") and y["interest_expense"] > 0 else None
        y["current_ratio"] = y["assets_current"] / y["liabilities_current"] if y.get("assets_current") and y.get("liabilities_current") else None
        y["working_capital"] = y["assets_current"] - y["liabilities_current"] if y.get("assets_current") is not None and y.get("liabilities_current") is not None else None
        y["debt_to_equity"] = y["debt_total"] / y["equity"] if y.get("debt_total") is not None and y.get("equity") and y["equity"] > 0 else None
        y["roe"] = ni / y["equity"] if ni is not None and y.get("equity") and y["equity"] > 0 else None
        tax_rate = (y["income_tax"] / y["pretax_income"]) if y.get("income_tax") is not None and y.get("pretax_income") and y["pretax_income"] > 0 else None
        y["effective_tax_rate"] = tax_rate
        invested = (y.get("debt_total") or 0) + (y.get("equity") or 0) - cash
        t = min(max(tax_rate, 0.0), 0.35) if tax_rate is not None else 0.21
        y["roic_est"] = oi * (1 - t) / invested if oi is not None and invested > 0 else None
    # latest quarter and year-on-year change
    lq = {}
    if Q["revenue"]:
        e = sorted(Q["revenue"])[-1]
        prior = _near(Q["revenue"], (date.fromisoformat(e) - timedelta(days=364)).isoformat())
        rec = Q["revenue"][e]
        lq = {"quarter_end": e, "filed": rec["filed"], "accn": rec["accn"], "revenue": rec["value"],
              "revenue_yoy": rec["value"] / prior["value"] - 1 if prior and prior["value"] else None}
        for k in ("operating_income", "net_income", "eps_diluted", "gross_profit"):
            cur, pr = _near(Q[k], e), _near(Q[k], (date.fromisoformat(e) - timedelta(days=364)).isoformat())
            lq[k] = cur["value"] if cur else None
            lq[k + "_prior_year"] = pr["value"] if pr else None
        lq["operating_margin"] = lq["operating_income"] / lq["revenue"] if lq.get("operating_income") is not None else None
        lq["operating_margin_prior_year"] = (lq["operating_income_prior_year"] / prior["value"]
                                             if prior and lq.get("operating_income_prior_year") is not None else None)
    # trailing twelve months: last fiscal year + this year's year-to-date - last year's year-to-date
    ttm = {}
    if years:
        fy = years[-1]["fiscal_year_end"]
        for k in ("revenue", "net_income", "ocf", "capex", "operating_income"):
            ytd = [(e, v) for e, v in Y[k].items() if e > fy]
            if ytd:
                e, v = ytd[-1]
                p = _near(Y[k], (date.fromisoformat(e) - timedelta(days=364)).isoformat())
                fyv = years[-1].get(k)
                if p and fyv is not None and (v.get("start") or "")[:4] and p.get("start"):
                    ttm[k] = fyv + v["value"] - p["value"]
                    ttm[k + "_through"] = e
            if k not in ttm and years[-1].get(k) is not None:
                ttm[k] = years[-1][k]
                ttm[k + "_through"] = fy
    so = series(cf, "shares_outstanding", "instant")
    shares = so[sorted(so)[-1]] if so else None
    return {"years": years, "latest_quarter": lq, "ttm": ttm, "shares_outstanding": shares,
            "missing": [k for k in ("revenue", "operating_income", "net_income", "ocf", "capex", "d_and_a", "cash", "debt_long", "equity",
                                    "assets_current", "liabilities_current", "interest_expense")
                        if not years or years[-1].get(k) is None],
            "rule": "first-filed values only, filed before 2025-09-30 (the snapshot holds nothing later); annual = 10-K durations of "
                    "330-400 days; quarter = 10-Q durations of 80-100 days; instants matched within 20 days of the period end"}


# ------------------------------------------------------------------------------------------------ valuation
def valuation(fs: dict, price: float, rf_pct: float) -> dict:
    """Multiples and three DCF scenarios. Every input below is an ASSUMPTION unless it is a filed number or a price."""
    ys = fs["years"]
    sh = (fs.get("shares_outstanding") or {}).get("value")
    if not ys or not sh or not price:
        return {"available": False, "why": "no shares outstanding or no annual report"}
    y = ys[-1]
    ttm = fs["ttm"]
    mcap = price * sh
    debt, cash = y.get("debt_total") or 0.0, (y.get("cash") or 0.0) + (y.get("short_investments") or 0.0)
    ev = mcap + debt - cash
    fcfs = [x["fcf"] for x in ys[-3:] if x.get("fcf") is not None]
    fcf0 = st.mean(fcfs) if fcfs else None
    rev = [x["revenue"] for x in ys if x.get("revenue")]
    cagr = (rev[-1] / rev[-4]) ** (1 / 3) - 1 if len(rev) >= 4 and rev[-4] > 0 else ((rev[-1] / rev[0]) ** (1 / (len(rev) - 1)) - 1 if len(rev) >= 2 and rev[0] > 0 else None)
    erp = 0.05
    r = rf_pct / 100 + erp
    out = {"available": True, "price": price, "shares_outstanding": sh, "shares_as_of": fs["shares_outstanding"]["end"],
           "market_cap": mcap, "enterprise_value": ev, "net_cash": cash - debt,
           "pe_ttm": mcap / ttm["net_income"] if ttm.get("net_income") and ttm["net_income"] > 0 else None,
           "ev_to_ebitda": ev / y["ebitda_est"] if y.get("ebitda_est") and y["ebitda_est"] > 0 else None,
           "ev_to_sales_ttm": ev / ttm["revenue"] if ttm.get("revenue") else None,
           "fcf_yield": fcf0 / mcap if fcf0 is not None else None,
           "earnings_yield": ttm["net_income"] / mcap if ttm.get("net_income") is not None else None,
           "assumptions": {"discount_rate": r, "built_as": f"10-year Treasury {rf_pct:.2f}% (FRED DGS10, last observation before the decision) + 5.0% equity risk premium (assumption)",
                           "base_fcf": fcf0, "base_fcf_is": f"average free cash flow of the last {len(fcfs)} fiscal years (filed)",
                           "revenue_cagr_3y": cagr, "years_explicit": 5}}
    if fcf0 is None or fcf0 <= 0 or cagr is None:
        out["dcf"] = {"available": False, "why": "free cash flow not positive or no growth history: no DCF (a price target would be invented)"}
        return out
    base_g = min(max(cagr, -0.05), 0.15)
    sc = {"bear": (min(base_g, 0.0) - 0.02, 0.015), "base": (base_g, 0.025), "bull": (min(base_g + 0.05, 0.20), 0.03)}
    dcf = {}
    for name, (g, tg) in sc.items():
        f, pv = fcf0, 0.0
        for t in range(1, 6):
            f *= 1 + g
            pv += f / (1 + r) ** t
        tv = f * (1 + tg) / (r - tg) / (1 + r) ** 5
        eq = pv + tv + cash - debt
        dcf[name] = {"growth_5y": g, "terminal_growth": tg, "value_per_share": eq / sh, "vs_price": eq / sh / price - 1}
    lo, hi = -0.5, 0.6                     # the growth the price implies (base terminal growth), by bisection
    for _ in range(80):
        mid = (lo + hi) / 2
        f, pv = fcf0, 0.0
        for t in range(1, 6):
            f *= 1 + mid
            pv += f / (1 + r) ** t
        val = (pv + f * 1.025 / (r - 0.025) / (1 + r) ** 5 + cash - debt) / sh
        lo, hi = (mid, hi) if val < price else (lo, mid)
    dcf["implied_growth_5y"] = (lo + hi) / 2
    dcf["note"] = ("ESTIMATES. The scenarios change only the 5-year free-cash-flow growth and the terminal growth; base growth = the "
                   "3-year revenue growth capped between -5% and 15%; bear = 2 points below the lower of that and 0%; bull = 5 points above "
                   "base, capped at 20%. No analyst forecast is used.")
    out["dcf"] = dcf
    return out


# ------------------------------------------------------------------------------------------------ technical indicators
def _sma(x, n):
    return sum(x[-n:]) / n if len(x) >= n else None


def _ema(x, n):
    k, e = 2 / (n + 1), None
    out = []
    for v in x:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out


def rsi(c, n=14):
    """Wilder's RSI."""
    if len(c) <= n:
        return None
    g = [max(b - a, 0) for a, b in zip(c, c[1:])]
    l_ = [max(a - b, 0) for a, b in zip(c, c[1:])]
    ag, al = sum(g[:n]) / n, sum(l_[:n]) / n
    for i in range(n, len(g)):
        ag, al = (ag * (n - 1) + g[i]) / n, (al * (n - 1) + l_[i]) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


def macd(c, a=12, b=26, s=9):
    m = [x - y for x, y in zip(_ema(c, a), _ema(c, b))]
    sig = _ema(m, s)
    return {"macd": m[-1], "signal": sig[-1], "histogram": m[-1] - sig[-1], "histogram_prev": m[-2] - sig[-2]}


def atr(rows, n=14):
    tr = []
    for a, b in zip(rows, rows[1:]):
        tr.append(max(b["high"] - b["low"], abs(b["high"] - a["close"]), abs(b["low"] - a["close"])))
    if len(tr) < n:
        return None
    v = sum(tr[:n]) / n
    for x in tr[n:]:
        v = (v * (n - 1) + x) / n
    return v


def indicators(rows) -> dict:
    c = [r["close"] for r in rows]
    tr = [r["adjclose_pit"] for r in rows]
    v = [r["volume"] or 0 for r in rows]
    ret = [b / a - 1 for a, b in zip(tr, tr[1:])]
    hi52, lo52 = max(r["high"] for r in rows[-252:]), min(r["low"] for r in rows[-252:])
    a14 = atr(rows)
    weeks = {}
    for r in rows:
        k = date.fromisoformat(r["date"]).isocalendar()[:2]
        weeks[k] = r["close"]
    wc = list(weeks.values())
    out = {"as_of": rows[-1]["date"], "close": c[-1], "sma20": _sma(c, 20), "sma50": _sma(c, 50), "sma200": _sma(c, 200),
           "rsi14": rsi(c), **{f"macd_{k}": v_ for k, v_ in macd(c).items()}, "atr14": a14, "atr14_pct": a14 / c[-1] if a14 else None,
           "vol20_annual": st.pstdev(ret[-20:]) * math.sqrt(252), "vol60_annual": st.pstdev(ret[-60:]) * math.sqrt(252),
           "vol252_annual": st.pstdev(ret[-252:]) * math.sqrt(252), "high_52w": hi52, "low_52w": lo52,
           "from_52w_high": c[-1] / hi52 - 1, "return_1m": tr[-1] / tr[-22] - 1, "return_3m": tr[-1] / tr[-64] - 1,
           "return_12m": tr[-1] / tr[-253] - 1, "momentum_12_1": tr[-22] / tr[-253] - 1,
           "volume_20d_avg": _sma(v, 20), "volume_60d_avg": _sma(v, 60),
           "dollar_volume_60d_avg": sum(a * b for a, b in zip(c[-60:], v[-60:])) / 60,
           "weekly_sma10": _sma(wc[:-1], 10), "weekly_sma40": _sma(wc[:-1], 40), "weekly_close_last_complete": wc[-2] if len(wc) > 1 else None,
           "max_drawdown_5y": max_drawdown(tr[-1260:]), "worst_day_5y": min(ret[-1260:]) if ret else None}
    out["volume_trend"] = out["volume_20d_avg"] / out["volume_60d_avg"] - 1 if out["volume_60d_avg"] else None
    lows = [r["low"] for r in rows[-60:]]
    highs = [r["high"] for r in rows[-60:]]
    out["support_60d"] = min(lows)
    out["resistance_60d"] = max(highs)
    return out


def max_drawdown(x) -> float:
    peak, mdd = x[0], 0.0
    for v in x:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    return mdd


def beta_corr(a_rows, b_rows, n=252) -> dict:
    a = {r["date"]: r["adjclose_pit"] for r in a_rows}
    b = {r["date"]: r["adjclose_pit"] for r in b_rows}
    common = sorted(set(a) & set(b))[-(n + 1):]
    ra = [a[y] / a[x] - 1 for x, y in zip(common, common[1:])]
    rb = [b[y] / b[x] - 1 for x, y in zip(common, common[1:])]
    if len(ra) < 120:
        return {"available": False}
    return {"available": True, "days": len(ra), "beta": st.covariance(ra, rb) / st.variance(rb), "corr": st.correlation(ra, rb),
            "from": common[0], "to": common[-1]}


# ------------------------------------------------------------------------------------------------ news, filings, macro
NEG_ITEMS = {"1.03": "bankruptcy or receivership", "2.04": "debt acceleration", "2.06": "material impairment",
             "3.01": "delisting notice", "4.02": "financial statements no longer reliable"}
ITEM_NAMES = {"1.01": "material agreement", "1.02": "agreement terminated", "2.01": "acquisition or disposal completed", "2.02": "results",
              "2.03": "new debt obligation", "2.05": "exit or restructuring costs", "3.02": "unregistered share sale", "5.02": "director or officer change",
              "5.03": "charter or bylaws change", "5.07": "shareholder vote", "7.01": "Regulation FD disclosure", "8.01": "other events",
              "9.01": "exhibits", **NEG_ITEMS}


def news_view(news: dict, filings: dict, cutoff) -> dict:
    fl = filings["filings"]
    recent = [x for x in fl if x["form"] in ("8-K", "8-K/A") and x["acceptanceDateTime"][:10] >= (cutoff - timedelta(days=90)).isoformat()]
    neg = [(x["acceptanceDateTime"][:10], i) for x in recent for i in str(x.get("items") or "").split(",") if i.strip() in NEG_ITEMS]
    items = [{"accepted": x["acceptanceDateTime"], "form": x["form"], "items": [f"{i.strip()} {ITEM_NAMES.get(i.strip(), '')}".strip()
                                                                            for i in str(x.get("items") or "").split(",") if i.strip()],
              "accession": x["accessionNumber"]} for x in recent]
    periodic = [x for x in fl if x["form"] in ("10-K", "10-Q")][-6:]
    n = news["items"]
    last30 = [x for x in n if x["created_at"][:10] >= (cutoff - timedelta(days=30)).isoformat()]
    stance = "NEGATIVE" if neg else "NEUTRAL"
    ev = [f"{len(n)} stories in the 180 days before the cutoff ({len(last30)} in the last 30); headlines carry no direction here "
          "(no 2025 news classifier exists)",
          f"8-K filings in the last 90 days: {len(recent)}" + (": " + "; ".join(f"{x['accepted'][:10]} {', '.join(x['items'])}" for x in items[-6:]) if items else ""),
          ("negative 8-K items: " + ", ".join(f"{d} {i} ({NEG_ITEMS[i]})" for d, i in neg)) if neg else "no negative 8-K item (1.03, 2.04, 2.06, 3.01, 4.02) in 90 days",
          "latest periodic reports: " + ", ".join(f"{x['form']} accepted {x['acceptanceDateTime'][:10]} (period {x.get('reportDate')})" for x in periodic)]
    return {"stance": stance, "evidence": ev, "eight_k": items, "periodic": periodic,
            "headlines_last_30d": [{"created_at": x["created_at"], "headline": x["headline"], "url": x.get("url")} for x in last30[-15:]],
            "stories": len(n), "updated_after_cutoff": news.get("updated_after_cutoff", 0)}


def next_report_estimate(periodic: list) -> dict:
    """When the next quarterly report was due, from the company's own filing rhythm (no future data)."""
    acc = [x["acceptanceDateTime"][:10] for x in periodic]
    if len(acc) < 2:
        return {"available": False}
    gaps = [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(acc, acc[1:])]
    g = sorted(gaps)[len(gaps) // 2]
    nxt = date.fromisoformat(acc[-1]) + timedelta(days=g)
    return {"available": True, "last_report": acc[-1], "median_gap_days": g, "expected_around": nxt.isoformat(),
            "days_after_decision": (nxt - D).days}


def macro_view(mac: dict) -> dict:
    out, ev = {}, []
    for sid, v in mac.items():
        obs = v.get("observations") or []
        if not obs:
            continue
        last = obs[-1]
        def ago(days):
            t = (date.fromisoformat(last[0]) - timedelta(days=days)).isoformat()
            prev = [o for o in obs if o[0] <= t]
            return prev[-1] if prev else None
        a3, a12 = ago(91), ago(365)
        out[sid] = {"description": v["description"], "last": last, "three_months_before": a3, "a_year_before": a12, "vintage": v.get("vintage")}
    g = lambda s: out.get(s, {}).get("last", [None, None])[1]  # noqa: E731
    if out.get("CPIAUCSL", {}).get("a_year_before"):
        out["cpi_inflation_yoy"] = g("CPIAUCSL") / out["CPIAUCSL"]["a_year_before"][1] - 1
    ev.append(f"10-year Treasury {g('DGS10')}%, 2-year {g('DGS2')}%, 3-month bill {g('DTB3')}%, fed funds {g('DFF')}% "
              f"(last observations {out.get('DGS10', {}).get('last', ['?'])[0]})")
    ev.append(f"Baa credit spread {g('BAA10Y')} points; VIX {g('VIXCLS')}")
    if "cpi_inflation_yoy" in out:
        ev.append(f"CPI inflation {out['cpi_inflation_yoy']:.1%} a year to {out['CPIAUCSL']['last'][0]}; unemployment {g('UNRATE')}% "
                  f"({out.get('UNRATE', {}).get('last', ['?'])[0]}); Sahm real-time indicator {g('SAHMREALTIME')} (recession signal at 0.50)")
    return {"series": out, "evidence": ev, "stance": "CONTEXT", "note": "macro is context for the thesis; the CIO has no macro vote"}


# ------------------------------------------------------------------------------------------------ challenges and thesis
def challenges(fs, val, ind, news, ident_check, quant, next_rep) -> list:
    y = fs["years"][-1] if fs["years"] else {}
    out = []

    def add(name, flag, sev, detail, resolution):
        out.append({"check": name, "result": "FLAG" if flag else "PASS", "severity": sev if flag else None, "detail": detail,
                    "resolution": resolution if flag else "nothing to resolve"})

    conv, ni, ocf = y.get("cash_conversion"), y.get("net_income"), y.get("ocf")
    add("Earnings quality: operating cash flow vs net income", ni is not None and ni > 0 and ocf is not None and ocf < 0.8 * ni,
        "HIGH" if (ni and ni > 0 and ocf is not None and ocf < 0.5 * ni) else "MEDIUM",
        f"operating cash flow {ocf:,.0f} vs net income {ni:,.0f} (ratio {conv:.2f})" if conv is not None else "not computable",
        "profits not backed by cash: HIGH severity blocks an approval; MEDIUM is noted in the thesis")
    acc = y.get("accruals_to_assets")
    add("Earnings quality: accruals", acc is not None and acc > 0.10, "MEDIUM", f"(net income - operating cash flow) / average assets {acc:.1%}" if acc is not None else "not computable",
        "noted: accruals above 10% of assets often reverse")
    dl = y.get("diluted_shares_change")
    add("Dilution", dl is not None and dl > 0.05, "MEDIUM", f"diluted shares {dl:+.1%} in the last fiscal year" if dl is not None else "not computable",
        "noted: per-share value grows slower than the business")
    nde = y.get("net_debt_to_ebitda")
    add("Leverage", nde is not None and nde > 3, "HIGH" if nde is not None and nde > 4 else "MEDIUM",
        f"net debt / EBITDA {nde:.2f}" if nde is not None else f"net debt {y.get('net_debt')}, EBITDA {y.get('ebitda_est')}", "above 4x blocks an approval")
    ic = y.get("interest_coverage")
    add("Interest coverage", ic is not None and ic < 3, "MEDIUM", f"operating income / interest {ic:.1f}x" if ic is not None else "no interest expense reported",
        "noted: thin coverage")
    cr = y.get("current_ratio")
    add("Liquidity", cr is not None and cr < 1.0, "MEDIUM", f"current ratio {cr:.2f}" if cr is not None else "not reported", "noted")
    fy = y.get("fiscal_year_end")
    age = (D - date.fromisoformat(fy)).days if fy else None
    add("Statement staleness", age is None or age > 457, "HIGH", f"latest annual report covers the year to {fy} ({age} days before the decision)",
        "statements more than 15 months old block an approval")
    lq = fs.get("latest_quarter") or {}
    qage = (D - date.fromisoformat(lq["quarter_end"])).days if lq.get("quarter_end") else None
    add("Quarterly freshness", qage is None or qage > 150, "MEDIUM", f"latest quarter ends {lq.get('quarter_end')} ({qage} days before)", "noted")
    dcf = (val or {}).get("dcf") or {}
    ig, bg = dcf.get("implied_growth_5y"), (dcf.get("base") or {}).get("growth_5y")
    add("Valuation: growth the price implies", ig is not None and bg is not None and ig > bg + 0.03, "MEDIUM",
        f"the price implies {ig:.1%} a year of free-cash-flow growth for 5 years vs {bg:.1%} base (3-year revenue growth)" if ig is not None and bg is not None
        else "no DCF possible", "noted: the price already assumes faster growth than the record shows")
    add("Identity of the security", not ident_check["ok"], "HIGH", ident_check["detail"], "a failed identity check blocks an approval")
    add("Quantitative support for the approach", not quant.get("validated_edge"), "MEDIUM", quant.get("verdict", "?"),
        "without a validated edge the CIO rules already answer NO TRADE")
    add("Event risk: next quarterly report within the first 30 days", bool(next_rep.get("available") and 0 <= next_rep["days_after_decision"] <= 30), "MEDIUM",
        f"next report expected around {next_rep.get('expected_around')} ({next_rep.get('days_after_decision')} days after the decision)" if next_rep.get("available") else "rhythm unknown",
        "noted: a results gap can jump the stop")
    neg = [e for e in news.get("eight_k", []) if any(i.split()[0] in NEG_ITEMS for i in e["items"])]
    add("Negative 8-K items (1.03, 2.04, 2.06, 3.01, 4.02)", bool(neg), "HIGH" if any(i.split()[0] in ("1.03", "4.02") for e in neg for i in e["items"]) else "MEDIUM",
        "; ".join(f"{e['accepted'][:10]} {', '.join(e['items'])}" for e in neg) or "none in 90 days", "1.03 / 4.02 block an approval")
    vol = ind.get("vol60_annual")
    add("Volatility vs the stop", vol is not None and vol / math.sqrt(252) * 3 > 0.15, "MEDIUM",
        f"60-day volatility {vol:.0%} a year: a 3-day 1-sigma move is {vol / math.sqrt(252) * math.sqrt(3):.1%} vs the 15% stop" if vol else "n/a",
        "noted: stop likely to be hit by noise")
    return out


def identity_check(ident: dict, news: dict, prices: dict) -> dict:
    sym = ident["symbol_at_decision"]
    words = [w for w in (ident.get("name_at_decision") or "").replace(",", " ").replace(".", " ").split()
             if len(w) > 2 and w.upper() not in {"INC", "CORP", "CORPORATION", "COMPANY", "HOLDINGS", "GROUP", "LTD", "THE", "PLC", "CO"}]
    items = news.get("items") or []
    named = sum(1 for x in items if sym in x.get("symbols", []) and (any(w.lower() in x["headline"].lower() for w in words[:2]) or sym in x["headline"]))
    tagged = sum(1 for x in items if sym in x.get("symbols", []))
    traded = bool(prices.get(sym)) and prices[sym][-1]["date"] == D.isoformat()
    ok = traded and bool(ident.get("cik")) and (tagged == 0 or named / max(tagged, 1) >= 0.2)
    return {"ok": ok, "detail": f"{sym} traded on {D} ({traded}); SEC CIK {ident.get('cik')} '{ident.get('name_at_decision')}'; "
                                f"{named} of {tagged} tagged stories name the company or ticker in the headline", "named": named, "tagged": tagged}


def thesis(sym, name, fs, val, ind, tech, fund, news, macro, chal, quant) -> dict:
    y = fs["years"][-1] if fs["years"] else {}
    dcf = (val or {}).get("dcf") or {}
    sup = [f"fundamentals {fund['stance']}: " + "; ".join(fund["evidence"][:2])] if fund["stance"] == "SUPPORTIVE" else []
    sup += [f"chart {tech['stance']}: {tech['evidence'][0]}"] if tech["stance"] == "SUPPORTIVE" else []
    con = [f"fundamentals {fund['stance']}: " + "; ".join(fund["evidence"][:2])] if fund["stance"] != "SUPPORTIVE" else []
    con += [f"chart {tech['stance']}: {tech['evidence'][0]}"] if tech["stance"] != "SUPPORTIVE" else []
    con += [f"{c['check']}: {c['detail']}" for c in chal if c["result"] == "FLAG"]
    sc = {}
    for k in ("bear", "base", "bull"):
        if k in dcf:
            sc[k] = (f"free cash flow grows {dcf[k]['growth_5y']:+.1%} a year for 5 years, then {dcf[k]['terminal_growth']:.1%}: "
                     f"value {dcf[k]['value_per_share']:,.2f} a share ({dcf[k]['vs_price']:+.0%} vs {val['price']:,.2f})")
    return {"facts_vs_estimates": "Facts: filed numbers and prices before the cutoff. Estimates: everything in the scenarios (growth, discount rate, terminal value).",
            "bull": sc.get("bull", "no DCF: free cash flow not positive or too little history"),
            "base": sc.get("base", "no DCF"), "bear": sc.get("bear", "no DCF"),
            "implied": f"the price implies {dcf['implied_growth_5y']:+.1%} a year of free-cash-flow growth for 5 years" if dcf.get("implied_growth_5y") is not None else None,
            "supporting_evidence": sup, "contradictory_evidence": con,
            "key_assumptions": ["the last fiscal year's margins and cash conversion are representative",
                                f"discount rate {val['assumptions']['discount_rate']:.1%} ({val['assumptions']['built_as']})" if val.get("available") else "no discount rate",
                                "no information after 2025-09-30 16:30 New York"],
            "main_risks": [f"single-stock risk: 60-day volatility {ind['vol60_annual']:.0%} a year, beta {(tech.get('beta') or 0):.2f}",
                           f"a 15% stop: worst single day in 5 years {ind['worst_day_5y']:.1%}, worst fall in 5 years {ind['max_drawdown_5y']:.0%}",
                           f"rates: 10-year {macro['series'].get('DGS10', {}).get('last', [None, '?'])[1]}%"],
            "time_horizon": "12 months (to the last session on or before 2026-09-30)",
            "invalidation": ["the stop: a session low at or below 85% of the 2025-09-30 close (the only automatic exit)",
                             "for reassessment only (no trade): the next quarterly report shows revenue falling year on year or the fundamental stance turns NEGATIVE",
                             "for reassessment only: weekly close below the 40-week average"],
            "quant": quant.get("verdict")}
