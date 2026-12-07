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
    "expectations": "pre-event consensus estimates (BOT 1's FB57 interface: NVDA, COST and V only, one point-in-time estimate), the valuation and the price reaction",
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
    miss = ["credible pre-event estimates: BOT 1's FB57 consensus interface covers only NVDA, COST and V (one point-in-time estimate); for other companies 'expected' cannot be measured"]
    if gn is not None:
        f.append(f"net income {_pct(gn)} in fiscal {end[:4]}; P/E {v.get('pe')}; 252-day return {_pct(s.get('ret_252'))}")
    if gn is not None and gn > 0.15 and (s.get("ret_252") or 0) < 0:
        f.append("strong reported growth with a falling price is CONSISTENT with expectations having been higher, but it is not evidence of it")
    return f, ev, miss, "INSUFFICIENT EVIDENCE", ["a dated record of what investors expected before the report"]


# ---------------------------------------------------------------------------------- FB71.1: six more ways investors read a company
QUESTIONS.update({
    "fear_and_greed": ["Is the price moving more than the business?", "Is the whole market fearful or complacent (credit spreads, financial conditions)?"],
    "management_behavior": ["Does management buy back stock with cash it earned or with debt?", "Does share-based pay grow faster than the business?", "Are dividends covered by free cash flow?"],
    "competitive_advantage": ["Has return on assets stayed above the sector's for years, against the base rate of mean reversion?", "Is the margin steadier than its peers'?"],
    "narrative_change": ["Did the price move far more, or in a different direction, than revenue and earnings?", "Was there a material company event in the record?"],
    "technological_disruption": ["Is the company gaining or losing share inside its sub-industry?", "Is it spending more on research than its peers?"],
    "positioning": ["How crowded is the trade: short interest, fund ownership, options?"],
})
NEEDS.update({
    "fear_and_greed": "the stock's drawdown and return (TITAN), its revenue and cash-flow change (10-K), credit-spread labels (TITAN) and the Chicago Fed financial conditions index (FRED)",
    "management_behavior": "buybacks, dividends, stock-based pay, operating cash flow, capex, debt raised and repaid (10-K cash flow statement)",
    "competitive_advantage": "ten years of return on assets and operating margin for the company and its sector; FB71's out-of-time base rate for return-on-assets declines",
    "narrative_change": "the 252-day return (TITAN), revenue and earnings growth (10-K), FB43 market-intelligence events for the company",
    "technological_disruption": "revenue of every S&P 500 company in the sub-industry over five years; research and development spending",
    "positioning": "short interest, 13F holdings and options open interest: none is in an allowed source",
})


def fear_and_greed(c, end):
    s = (E.stock_stats()["stats"].get(c["ticker"]) or {})
    f, ev, miss = [], [], ["sentiment surveys and fund flows (not in an allowed source)"]
    gr, evr = E.growth(c, end, "revenue")
    go, evo = E.growth(c, end, "ocf")
    dd, r = s.get("drawdown_252"), s.get("ret_252")
    if dd is not None:
        f.append(f"price {_pct(r)} over 252 days, {_pct(dd)} from its high (to {s.get('as_of')})")
    if gr is not None and go is not None:
        f.append(f"fiscal {end[:4]}: revenue {_pct(gr)}, operating cash flow {_pct(go)}")
        ev += evr + evo
    nf = [(d, v) for d, v in E.series("NFCI") if v is not None]
    if nf:
        f.append(f"financial conditions index {nf[-1][1]:+.2f} on {nf[-1][0]} (positive = tighter than average)")
    fear = dd is not None and dd <= -0.30 and r is not None and r <= -0.20 and gr is not None and go is not None and gr > -0.05 and go > -0.10
    greed = r is not None and r >= 0.80 and gr is not None and gr < 0.10
    if fear:
        f.append("the price fell far more than revenue and cash flow did: fear may exceed the change in the business, or the market sees a future the filings do not show yet")
    if greed:
        f.append("the price rose far more than revenue: enthusiasm may run ahead of the business")
    return f, ev, miss, "SIGNAL" if fear or greed else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE"), ["the next 10-Q confirming the price's direction", "credit spreads widening market-wide (fear is systemic, not specific)"]


def management_behavior(c, end):
    g = lambda f_: E.val(c, end, f_)  # noqa: E731
    bb, dv, sbc, ocf, cx, rev = g("buybacks"), g("dividends"), g("stock_comp"), g("ocf"), g("capex"), g("revenue")
    f, ev, miss = [], [], ["insider purchases and sales (Form 4, not in an allowed source)", "guidance history (not in XBRL)"]
    fcf = (ocf - (cx or 0)) if ocf is not None else None
    if fcf is not None and (bb or dv):
        payout = ((bb or 0) + (dv or 0)) / fcf if fcf > 0 else None
        f.append(f"buybacks plus dividends were {payout:.0%} of free cash flow in fiscal {end[:4]}" if payout is not None else "buybacks and dividends paid while free cash flow was negative")
        ev += [E.item(c, end, "ocf"), E.item(c, end, "capex")] + ([E.item(c, end, "buybacks")] if bb else []) + ([E.item(c, end, "dividends")] if dv else [])
    gs, evs = E.growth(c, end, "stock_comp")
    gr, evr = E.growth(c, end, "revenue")
    if gs is not None and gr is not None:
        f.append(f"stock-based pay {_pct(gs)} vs revenue {_pct(gr)}")
        ev += evs + evr
    flag = (fcf is not None and fcf > 0 and ((bb or 0) + (dv or 0)) > 1.2 * fcf) or (gs is not None and gr is not None and gs > gr + 0.25 and sbc and rev and sbc / rev > 0.05)
    if flag:
        f.append("payouts beyond free cash flow, or share-based pay racing ahead of revenue: management is spending more than the business produces, or paying itself faster than it grows")
    return f, ev, miss, "SIGNAL" if flag else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE"), ["debt raised to fund buybacks", "pay growth slowing to the revenue rate"]


def _sector_roa(c, years):
    peers = [p for p in E.companies() if p.get("sector") == c.get("sector")]
    out = {}
    for y in years:
        v = [E.val(p, e, "net_income") / E.val(p, e, "assets") for p in peers for e in E.ends(p) if e[:4] == y[:4] and E.val(p, e, "net_income") is not None and E.val(p, e, "assets")]
        if len(v) >= 5:
            out[y] = E.med(v)
    return out


def competitive_advantage(c, end):
    ys = _yrs(c, 10, end)
    roa = {y: E.val(c, y, "net_income") / E.val(c, y, "assets") for y in ys if E.val(c, y, "net_income") is not None and E.val(c, y, "assets")}
    sec = _sector_roa(c, list(roa))
    f, ev, miss = [], [], ["market share, pricing power and customer switching costs (not in XBRL)"]
    above = [y for y in roa if y in sec and roa[y] > sec[y]]
    if len(roa) >= 5 and sec:
        f.append(f"return on assets above the sector median in {len(above)} of {len([y for y in roa if y in sec])} years (latest {roa[ys[-1]]:.1%} vs sector {sec.get(ys[-1], float('nan')):.1%})")
        ev += [E.item(c, ys[-1], "net_income"), E.item(c, ys[-1], "assets"), E.item(c, ys[0], "net_income")]
    try:
        import json as _j
        cal = _j.loads((E.ROOT / "state" / "fb71" / "calibration.json").read_text())["out_of_time"]["return on assets -> next-year return on assets lower"]
        f.append(f"base rate: a top-quintile return on assets fell the next year in {cal['quintile_probabilities']['4']:.0%} of company-years (fitted 2011-2016); persistence is the exception")
    except Exception:  # noqa: BLE001
        pass
    moat = len(above) >= 8 and len(roa) >= 9
    if moat:
        f.append("above the sector in nearly every year for a decade: persistence well beyond the base rate, so something protects the returns")
    return f, ev, miss, "SIGNAL" if moat else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE"), ["two consecutive years below the sector median", "margin falling while revenue grows (price competition)"]


def narrative_change(c, end):
    s = (E.stock_stats()["stats"].get(c["ticker"]) or {})
    r = s.get("ret_252")
    gr, evr = E.growth(c, end, "revenue")
    gn, evn = E.growth(c, end, "net_income")
    f, ev, miss = [], evr + evn, ["the story investors tell (news text and analyst notes are not stored; FB43 keeps typed events only)"]
    if r is not None and gr is not None:
        f.append(f"price {_pct(r)} over 252 days vs revenue {_pct(gr)} and net income {_pct(gn)} in fiscal {end[:4]}")
    try:
        import json as _j
        evs = _j.loads((E.ROOT / "state" / "news" / "events.json").read_text())
        rows = evs.get("events", evs) if isinstance(evs, dict) else evs
        mine = [x for x in rows if isinstance(x, dict) and c["ticker"] in (x.get("tickers") or [x.get("ticker")])]
        if mine:
            f.append(f"FB43 recorded {len(mine)} typed events for {c['ticker']}, latest: {str(mine[-1].get('type') or mine[-1].get('kind'))} on {str(mine[-1].get('date') or mine[-1].get('time'))[:10]}")
    except Exception:  # noqa: BLE001
        miss.append("FB43 events could not be read")
    gap = r is not None and gr is not None and abs(r - gr) >= 0.6
    if gap:
        f.append("the price moved at least 60 points away from revenue growth: the market is pricing a changed story, not last year's numbers")
    return f, ev, miss, "SIGNAL" if gap else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE"), ["the next two quarters' revenue moving the way the price did", "the story's catalyst failing to appear"]


def technological_disruption(c, end):
    sub = [p for p in E.companies() if p.get("sub_industry") == c.get("sub_industry")]
    y1 = int(end[:4])
    def share(y):
        tot = 0
        mine = None
        for p in sub:
            e = next((x for x in E.ends(p) if int(x[:4]) == y), None)
            v = E.val(p, e, "revenue") if e else None
            if v:
                tot += v
                if p["cik"] == c["cik"]:
                    mine = v
        return mine / tot if mine and tot else None
    s0, s1 = share(y1 - 5), share(y1)
    rd, rev = E.val(c, end, "rnd"), E.val(c, end, "revenue")
    f, ev, miss = [], [], ["product cost curves, adoption rates and patents (not in XBRL)"]
    if s0 and s1:
        f.append(f"share of S&P 500 {c.get('sub_industry')} revenue: {s0:.1%} in fiscal {y1 - 5} -> {s1:.1%} in fiscal {y1} ({len(sub)} companies)")
        ev.append(E.item(c, end, "revenue"))
    if rd and rev:
        peers = [E.val(p, E.latest_end(p), "rnd") / E.val(p, E.latest_end(p), "revenue") for p in sub if E.latest_end(p) and E.val(p, E.latest_end(p), "rnd") and E.val(p, E.latest_end(p), "revenue")]
        f.append(f"research spending {rd / rev:.1%} of revenue (sub-industry median {E.med(peers):.1%})" if peers else f"research spending {rd / rev:.1%} of revenue")
        ev.append(E.item(c, end, "rnd"))
    shift = s0 and s1 and abs(s1 - s0) >= 0.05
    if shift:
        f.append(("gaining" if s1 > s0 else "losing") + " at least 5 points of sub-industry revenue share in five years: a shift inside the industry, from technology, acquisitions or both")
    return f, ev, miss, "SIGNAL" if shift else ("NO SIGNAL" if f else "INSUFFICIENT EVIDENCE"), ["share moving back", "the shift coming from an acquisition, not from products"]


def positioning(c, end):
    return [], [], ["short interest (exchange data), 13F fund holdings and options open interest: none is in an allowed source"], "INSUFFICIENT EVIDENCE", \
        ["any positioning data at all; FB71 does not guess it from price moves"]


RUN = {"incentives": incentives, "second_order": second_order, "contrarian": contrarian, "business_quality": business_quality,
       "capital_allocation": capital_allocation, "temporary_vs_structural": temporary_vs_structural, "reflexivity": reflexivity,
       "optionality": optionality, "microstructure": microstructure, "expectations": expectations,
       "fear_and_greed": fear_and_greed, "management_behavior": management_behavior, "competitive_advantage": competitive_advantage,
       "narrative_change": narrative_change, "technological_disruption": technological_disruption, "positioning": positioning}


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


# ---------------------------------------------------------------------------------- intuition -> testable explanation
TRANSLATE = {
    "fear_and_greed": (["fear: the price fell more than the business and will recover as results come in", "the market sees a deterioration the filings do not yet show"],
                       "the next two 10-Qs: revenue and operating cash flow hold up (first) or fall (second)", "revenue or cash flow falls by more than 10% within two quarters"),
    "management_behavior": (["payouts and pay are sustainable from future cash flow", "management is borrowing or diluting to keep payouts up"],
                            "net debt and diluted shares over the next fiscal year", "net debt rises while buybacks continue, or shares grow faster than revenue"),
    "competitive_advantage": (["a durable advantage keeps returns above the sector", "returns are high because of a cycle or an accounting choice and will revert"],
                              "return on assets against the sector median over the next three fiscal years", "two years below the sector median"),
    "narrative_change": (["the new story is right and results will follow the price", "the price over-reacted to a story results will not confirm"],
                         "revenue growth over the next four quarters against the price move", "revenue growth stays near its old rate for four quarters"),
    "technological_disruption": (["products are taking share", "share moved through acquisitions or a one-off contract"],
                                 "organic revenue share in the sub-industry (excluding acquired revenue) over the next two years", "share falls back or the gain is explained by acquisitions"),
    "contrarian": (["the market is wrong about this company", "the market sees something the filings do not yet show"],
                   "the next 10-Q cash flows against the price direction", "cash flow turns the way the price did"),
    "temporary_vs_structural": (["the problem is temporary", "the deterioration is lasting"], "margins against the company's own history for two years", "no recovery in two years"),
}


def translate(result: dict) -> dict:
    """Intuition is a way to form hypotheses, not evidence: every SIGNAL becomes competing hypotheses, a measurable prediction and a condition that would invalidate it."""
    t = TRANSLATE.get(result["framework"])
    if not t or result["status"] != "SIGNAL":
        return {"framework": result["framework"], "status": result["status"], "testable": None, "why": "no signal to translate" if t else "no translation template"}
    hyps, measure, invalid = t
    if result["framework"] == "technological_disruption" and any("losing" in f for f in result["findings"]):
        hyps = ["competitors' products are taking share from it", "it shed businesses (divestitures) or lost one-off contracts"]
        invalid = "share recovers, or the loss is explained by divestitures"
    return {"framework": result["framework"], "company": result.get("company"), "status": "SIGNAL", "competing_hypotheses": hyps, "measurable_prediction": measure,
            "invalidated_if": invalid, "evidence_so_far": result["findings"], "missing": result["missing"]}
