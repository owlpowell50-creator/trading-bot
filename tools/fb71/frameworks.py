"""
The economic intuition engine (Phase 3): ten ways experienced investors look at a company, written as procedures that
need specific evidence. A framework applied to a company returns findings backed by evidence items, the evidence it
could not get, and what would change the reading. These are ways to form hypotheses, not truths: a framework never
produces a buy or sell, and SIGNAL means "worth investigating", nothing more.

    from tools.fb71 import frameworks as F; F.apply("business_quality", "MSFT")
"""
from __future__ import annotations

from statistics import pstdev

from . import evidence as E

QUESTIONS = {
    "incentives": ["Who benefits financially from the current situation, and who loses?", "What are managers paid to do, and does the share count show it?",
                   "What are customers, competitors and investors pushed to do?"],
    "second_order": ["What happens after the obvious effect?", "Which industries benefit or pay indirectly?", "Which companies inherit unexpected costs?"],
    "contrarian": ["What does the market price imply it believes?", "What if that belief is wrong?", "What evidence would show the market is mistaken?"],
    "business_quality": ["Why can this company earn money?", "What protects its margins?", "What could destroy its advantage?"],
    "capital_allocation": ["Where does management put the cash?", "Has that spending earned its keep?", "What would change if allocation improved or worsened?"],
    "temporary_vs_structural": ["Is the problem temporary or a lasting deterioration?", "How could the difference be measured?"],
    "reflexivity": ["Could investors' behaviour change the business itself (cheap equity funding growth, a falling price cutting off funding)?"],
    "optionality": ["Are there opportunities or risks not in current earnings?", "Are they meaningful after cost and uncertainty?"],
    "microstructure": ["Could liquidity, timing, volatility or market mechanics explain part of a price move?"],
    "expectations": ["Was a favourable development already expected?", "Could good results still disappoint because expectations were higher?"],
}
NEEDS = {
    "incentives": "stock-based pay, buybacks, dividends and diluted shares (10-K); executive pay targets need the proxy statement (DEF 14A), not in XBRL",
    "second_order": "the company's sector and sub-industry, PROJECT TITAN's observed sector sensitivities and documented supplier links",
    "contrarian": "the latest price-based statistics (TITAN: 252-day return, drawdown, earnings-yield rank in sector) against reported fundamentals",
    "business_quality": "ten years of gross and operating margins, revenue growth and return on assets",
    "capital_allocation": "five years of operating cash flow and its uses (capex, acquisitions, buybacks, dividends, debt repayment), goodwill impairments",
    "temporary_vs_structural": "the latest margins against the company's own history, one-off charges and the revenue trend",
    "reflexivity": "share issuance or buybacks against the valuation; financing flows; price history",
    "optionality": "research spending, cash and debt, remaining performance obligations (backlog)",
    "microstructure": "volatility, beta and drawdown (TITAN); volume and bid-ask spreads are not in an allowed source",
    "expectations": "pre-event consensus estimates (NOT in any allowed source), the valuation and the price reaction",
}


def _pct(x):
    return "n/a" if x is None else f"{x:+.1%}" if abs(x) < 10 else f"{x:+.0f}x"


def _yrs(c, n, end=None):
    es = [e for e in E.ends(c) if not end or e <= end]
    return es[-n:]


def incentives(c, end):
    f, ev, miss = [], [], ["executive pay targets and award terms (proxy statement DEF 14A, not in XBRL)", "customer and supplier contract terms"]
    rev, sbc = E.val(c, end, "revenue"), E.val(c, end, "stock_comp")
    if rev and sbc is not None:
        f.append(f"stock-based pay was {sbc / rev:.1%} of revenue in fiscal {end[:4]}")
        ev += [E.item(c, end, "stock_comp"), E.item(c, end, "revenue")]
    bb = E.val(c, end, "buybacks")
    if sbc and bb is not None:
        f.append(f"buybacks were {bb / sbc:.1f} times stock-based pay: " + ("repurchases more than offset the shares granted" if bb > sbc else "grants were not fully offset"))
        ev.append(E.item(c, end, "buybacks"))
    ys = _yrs(c, 4, end)
    if len(ys) >= 4 and E.val(c, ys[0], "shares_diluted") and E.val(c, end, "shares_diluted"):
        g = E.val(c, end, "shares_diluted") / E.val(c, ys[0], "shares_diluted") - 1
        f.append(f"diluted shares changed {_pct(g)} over three years")
        ev += [E.item(c, ys[0], "shares_diluted"), E.item(c, end, "shares_diluted")]
    status = "SIGNAL" if sbc and rev and sbc / rev > 0.08 else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE")
    return f, ev, miss, status, ["pay targets that reward per-share growth or cash flow rather than size", "a falling share count with stable stock-based pay"]


def second_order(c, end):
    net = E.network()
    rows = [r for r in (net.get("sensitivity") or {}).get("rows", []) if r["sector"] in (c["sector"], c.get("sub_industry"))]
    f, miss = [], ["company-level supplier and customer shares of revenue (10-K text, not XBRL)"]
    for r in rows:
        h = r["halves"][-1]
        if abs(h["t"]) >= 2.5:
            f.append(f"{r['sector']} ({r['proxy']}) moved with {r['factor']}: beta {h['beta']:+.3f}, t {h['t']:+.1f} in {h['window']}"
                     + (" and in the earlier window too" if r.get("kept") else "; not stable across both windows"))
    docs = [e for e in (net.get("documented") or []) if c["ticker"] in (e.get("from"), e.get("to"))]
    for e in docs:
        f.append(f"documented link: {e['from']} {e['type'].replace('_', ' ').lower()} {e['to']} ({e.get('source', '')[:80]})")
    status = "SIGNAL" if f else "INSUFFICIENT EVIDENCE"
    return f, [], miss, status, ["a sensitivity that holds at company level, not only for the sector fund", "a documented customer or supplier share of revenue"]


def contrarian(c, end):
    s = (E.stock_stats()["stats"].get(c["ticker"]) or {})
    v = (E.valuation()["rows"].get(c["ticker"]) or {})
    f, ev, miss = [], [], ["what investors expected (consensus estimates)", "short interest and fund positioning"]
    gr, evr = E.growth(c, end, "revenue")
    go, evo = E.growth(c, end, "ocf")
    if s.get("available"):
        f.append(f"price: {_pct(s.get('ret_252'))} over 252 trading days to {s.get('as_of')}, {_pct(s.get('drawdown_252'))} from the 252-day high")
    if v.get("earnings_yield_pct_in_sector") is not None:
        f.append(f"earnings-yield rank in its sector: {v['earnings_yield_pct_in_sector']:.0%} (1 = cheapest), P/E {v.get('pe')}")
    if gr is not None and go is not None:
        f.append(f"fiscal {end[:4]}: revenue {_pct(gr)}, operating cash flow {_pct(go)}")
        ev += evr + evo
    div = s.get("ret_252") is not None and gr is not None and go is not None and ((s["ret_252"] < -0.2 and gr > 0 and go > 0) or (s["ret_252"] > 0.4 and go < 0))
    status = "SIGNAL" if div else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE")
    if div:
        f.append("the price and the reported cash flows point in opposite directions: either the market sees something the filings do not yet show, or it is wrong")
    return f, ev, miss, status, ["the next 10-Q showing cash flow turning the way the price did", "evidence of forced selling (index deletion, fund outflows)"]


def business_quality(c, end):
    ys = _yrs(c, 10, end)
    gm = [(y, E.val(c, y, "gross_profit") / E.val(c, y, "revenue")) for y in ys if E.val(c, y, "gross_profit") and E.val(c, y, "revenue")]
    om = [(y, E.val(c, y, "operating_income") / E.val(c, y, "revenue")) for y in ys if E.val(c, y, "operating_income") is not None and E.val(c, y, "revenue")]
    roa = [(y, E.val(c, y, "net_income") / E.val(c, y, "assets")) for y in ys if E.val(c, y, "net_income") is not None and E.val(c, y, "assets")]
    f, ev, miss = [], [], ["pricing, market share and customer retention (not in XBRL)", "segment margins"]
    if len(om) >= 5:
        vals = [x for _, x in om]
        f.append(f"operating margin over {len(om)} years: median {sorted(vals)[len(vals) // 2]:.1%}, lowest {min(vals):.1%}, highest {max(vals):.1%}, standard deviation {pstdev(vals):.1%}")
        ev += [E.item(c, om[0][0], "operating_income"), E.item(c, om[-1][0], "operating_income"), E.item(c, om[-1][0], "revenue")]
    if len(gm) >= 5:
        vals = [x for _, x in gm]
        f.append(f"gross margin: median {sorted(vals)[len(vals) // 2]:.1%}, range {min(vals):.1%} to {max(vals):.1%}")
        ev.append(E.item(c, gm[-1][0], "gross_profit"))
    if roa:
        f.append(f"return on assets, latest: {roa[-1][1]:.1%}")
    stable = len(om) >= 5 and pstdev([x for _, x in om]) < 0.04 and min(x for _, x in om) > 0.10
    status = "SIGNAL" if stable else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE")
    if stable:
        f.append("margins have been high and steady for years: something protects them; what it is (brand, switching cost, regulation, scale) is not visible in the filings' numbers")
    return f, ev, miss, status, ["a year with falling gross margin and rising sales costs", "a competitor's price cut showing in the margin"]


def capital_allocation(c, end):
    ys = _yrs(c, 5, end)
    tot = {k: sum(E.val(c, y, k) or 0 for y in ys) for k in ("ocf", "capex", "acquisitions", "buybacks", "dividends_paid", "debt_repaid", "debt_issued", "goodwill_impairment")}
    f, ev, miss = [], [], ["the price paid per acquisition and its expected return (8-K and proxy text)"]
    if tot["ocf"] > 0:
        f.append(f"five fiscal years to {end[:4]}: operating cash flow ${tot['ocf'] / 1e9:,.1f}bn; capex {tot['capex'] / tot['ocf']:.0%}, acquisitions {tot['acquisitions'] / tot['ocf']:.0%}, "
                 f"buybacks {tot['buybacks'] / tot['ocf']:.0%}, dividends {tot['dividends_paid'] / tot['ocf']:.0%} of it")
        ev += [E.item(c, y, "ocf") for y in ys[-2:]] + [E.item(c, ys[-1], k) for k in ("capex", "buybacks", "acquisitions") if E.val(c, ys[-1], k)]
    if tot["goodwill_impairment"]:
        f.append(f"goodwill impairments ${tot['goodwill_impairment'] / 1e9:,.2f}bn in the period: earlier acquisitions were written down")
        ev += [E.item(c, y, "goodwill_impairment") for y in ys if E.val(c, y, "goodwill_impairment")]
    status = "SIGNAL" if tot["ocf"] > 0 and (tot["acquisitions"] / tot["ocf"] > 0.5 or tot["goodwill_impairment"]) else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE")
    return f, ev, miss, status, ["returns on the acquired assets (segment results) two to three years later", "buybacks timed at high or low valuations"]


def temporary_vs_structural(c, end):
    ys = _yrs(c, 8, end)
    om = {y: E.val(c, y, "operating_income") / E.val(c, y, "revenue") for y in ys if E.val(c, y, "operating_income") is not None and E.val(c, y, "revenue")}
    f, ev, miss = [], [], ["management's own explanation of the charges (10-K text)", "segment detail"]
    if end not in om or len(om) < 5:
        return f, ev, miss + ["at least five years of margins"], "INSUFFICIENT EVIDENCE", []
    hist = sorted(v for y, v in om.items() if y != end)
    medh = hist[len(hist) // 2]
    gap = om[end] - medh
    rev = E.val(c, end, "revenue")
    one = sum(E.val(c, end, k) or 0 for k in ("restructuring", "goodwill_impairment")) / rev if rev else 0
    gr, evr = E.growth(c, end, "revenue")
    f.append(f"fiscal {end[:4]} operating margin {om[end]:.1%} against a {len(hist)}-year median of {medh:.1%} ({gap:+.1%})")
    f.append(f"one-off charges (restructuring, goodwill impairment) were {one:.1%} of revenue; revenue {_pct(gr)}")
    ev += [E.item(c, end, "operating_income"), E.item(c, end, "revenue")] + [E.item(c, end, k) for k in ("restructuring", "goodwill_impairment") if E.val(c, end, k)] + evr
    if gap < -0.02:
        tmp = one >= -gap * 0.6 and (gr or 0) > -0.05
        f.append("most of the shortfall is one-off charges with revenue intact: looks TEMPORARY" if tmp else "the shortfall is not explained by one-off charges, or revenue is falling: may be STRUCTURAL")
        status = "SIGNAL"
    else:
        status = "NO SIGNAL"
    return f, ev, miss, status, ["the next year's margin with the charge gone", "revenue and gross margin trend for two more years (registered test T1)"]


def reflexivity(c, end):
    v = (E.valuation()["rows"].get(c["ticker"]) or {})
    ys = _yrs(c, 4, end)
    f, ev, miss = [], [], ["price at each share issuance or buyback (not in an allowed source)", "credit ratings and covenants"]
    if len(ys) >= 4 and E.val(c, ys[0], "shares_diluted") and E.val(c, end, "shares_diluted"):
        g = E.val(c, end, "shares_diluted") / E.val(c, ys[0], "shares_diluted") - 1
        f.append(f"diluted shares {_pct(g)} over three years; earnings-yield rank in sector {v.get('earnings_yield_pct_in_sector')}")
        ev += [E.item(c, ys[0], "shares_diluted"), E.item(c, end, "shares_diluted")]
        if g > 0.10 and (v.get("earnings_yield_pct_in_sector") or 1) < 0.3:
            f.append("the company issued many shares while richly valued: growth may depend on investors' willingness to fund it (a reflexive loop to watch)")
            return f, ev, miss, "SIGNAL", ["issuance stopping when the price fell"]
    return f, ev, miss, "INSUFFICIENT EVIDENCE" if not f else "NO SIGNAL", ["issuance at high valuations followed by funding stress"]


def optionality(c, end):
    rev, rnd, cash = E.val(c, end, "revenue"), E.val(c, end, "rnd"), E.val(c, end, "cash")
    d, evd = E.total_debt(c, end)
    f, ev, miss = [], [], ["what the research spending is aimed at and its odds (not in XBRL)"]
    if rev and rnd:
        f.append(f"research and development {rnd / rev:.1%} of revenue")
        ev += [E.item(c, end, "rnd"), E.item(c, end, "revenue")]
    if cash is not None:
        f.append(f"cash ${cash / 1e9:,.1f}bn against debt ${(d or 0) / 1e9:,.1f}bn")
        ev += [E.item(c, end, "cash")] + evd
    bl = E.val(c, end, "backlog")
    if bl and rev:
        f.append(f"remaining performance obligations (contracted, not yet recognised) {bl / rev:.1f} times annual revenue")
        ev.append(E.item(c, end, "backlog"))
    status = "SIGNAL" if (rev and rnd and rnd / rev > 0.15) or (bl and rev and bl / rev > 1.5) else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE")
    return f, ev, miss, status, ["the spending producing revenue in a new line within the period management gives", "cash running down without new revenue"]


def microstructure(c, end):
    s = (E.stock_stats()["stats"].get(c["ticker"]) or {})
    f, miss = [], ["daily volume, bid-ask spread, short interest, index rebalance dates (not in an allowed source)"]
    if s.get("available"):
        f.append(f"63-day volatility {s.get('vol_63'):.0%}, beta to SPY {s.get('beta_spy_252')}, drawdown {_pct(s.get('drawdown_252'))} (as of {s.get('as_of')})")
    status = "SIGNAL" if s.get("vol_63") and s["vol_63"] > 0.5 else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE")
    return f, [], miss, status, ["volume data showing a move on unusual volume or an index event"]


def expectations(c, end):
    v = (E.valuation()["rows"].get(c["ticker"]) or {})
    s = (E.stock_stats()["stats"].get(c["ticker"]) or {})
    gn, evn = E.growth(c, end, "net_income")
    f, ev = [], evn
    miss = ["credible pre-event estimates (analyst consensus or company guidance in a dated, licensed source): none is allowed or available, so 'expected' cannot be measured"]
    if gn is not None:
        f.append(f"net income {_pct(gn)} in fiscal {end[:4]}; P/E {v.get('pe')}; 252-day return {_pct(s.get('ret_252'))}")
    if gn is not None and gn > 0.15 and (s.get("ret_252") or 0) < 0:
        f.append("strong reported growth with a falling price is CONSISTENT with expectations having been higher, but it is not evidence of it")
    return f, ev, miss, "INSUFFICIENT EVIDENCE", ["a dated record of what investors expected before the report"]


RUN = {"incentives": incentives, "second_order": second_order, "contrarian": contrarian, "business_quality": business_quality,
       "capital_allocation": capital_allocation, "temporary_vs_structural": temporary_vs_structural, "reflexivity": reflexivity,
       "optionality": optionality, "microstructure": microstructure, "expectations": expectations}


def apply(name: str, who, end: str = None) -> dict:
    c = E.company(who) if not isinstance(who, dict) else who
    if c is None:
        return {"framework": name, "status": "INSUFFICIENT EVIDENCE", "findings": [], "evidence": [], "missing": [f"{who} is not in the panel"]}
    end = end or E.latest_end(c)
    f, ev, miss, status, change = RUN[name](c, end)
    return {"framework": name, "company": c["ticker"], "cik": c["cik"], "fiscal_year_end": end, "questions": QUESTIONS[name], "needs": NEEDS[name],
            "findings": f, "evidence": [x for x in ev if x], "missing": miss, "status": status, "would_change_the_reading": change}


def profile(who, end: str = None) -> dict:
    return {n: apply(n, who, end) for n in RUN}
