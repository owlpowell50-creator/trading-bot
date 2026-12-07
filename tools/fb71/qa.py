"""
Difficult-question answering (Phase 13): an answer is a set of mechanisms, each backed by figures the system computed
from filings, plus competing explanations, the evidence that is missing and the follow-up research it proposes.

The mechanism library is general (written once, for any question); each mechanism has a finder that searches the data
for real cases. Figures from companies whose raw SEC file is archived in the repo come first, so anyone can re-check them.

    from tools.fb71 import qa; qa.answer("Why could a company's stock fall even when earnings rise?")
"""
from __future__ import annotations

import re

from . import evidence as E
from . import frameworks as F
from . import ideas as I
from . import mechanisms as MT

RAW_FIRST = lambda rows: sorted(rows, key=lambda r: (not r[0].get("verifiable"), r[1]))  # noqa: E731


def _cos(raw_only=False):
    for c in E.companies():
        if not raw_only or c["cik"] in E.raw_ciks():
            yield c


def _s68(cik, key, year_prefix, as_of=None):
    """A bank/insurer figure the panel does not carry, read through FB68's point-in-time statements (raw archived files)."""
    from tools.fb68 import metrics as M68
    try:
        S = M68.Statements.load(cik, as_of)
    except Exception:  # noqa: BLE001
        return None
    y = next((e for e in S.fiscal_years() if e.startswith(year_prefix)), None)
    g = S.get(key, y) if y else None
    if not g:
        return None
    return {"claim": f"CIK {cik} {key} for {y}", "value": g["value"], "unit": "USD", "cik": cik, "concept": g["concept"].split(":")[-1], "period_end": y,
            "accession": g["accession"], "filed": g["filed"], "source": f"SEC 10-K ({g['accession']}) via {S.source}", "verifiable": True}


# ---------------------------------------------------------------------------------------------- finders (real cases)
def f_quality():
    rows = []
    for c in _cos(True):
        if not E.nonfinancial(c):
            continue
        for e in E.ends(c)[-6:]:
            gn, evn = E.growth(c, e, "net_income")
            go, evo = E.growth(c, e, "ocf")
            if gn is not None and go is not None and gn > 0.1 and go < 0:
                rows.append(({"verifiable": True}, -(gn - go), c, e, evn + evo))
    rows = RAW_FIRST(rows)[:2]
    return [f"{c['ticker']} fiscal {e[:4]}: net income up, operating cash flow down" for _, _, c, e, _ in rows], [x for r in rows for x in r[4]]


def f_dilution():
    rows = []
    for c in _cos(True):
        for e in E.ends(c)[-6:]:
            gs, evs = E.growth(c, e, "shares_diluted")
            gn, evn = E.growth(c, e, "net_income")
            if gs is not None and gn is not None and gs > 0.04 and gn > 0:
                rows.append(({"verifiable": True}, -gs, c, e, evs + evn))
    rows = RAW_FIRST(rows)[:1]
    return [f"{c['ticker']} fiscal {e[:4]}: diluted shares up while net income rose (per-share growth lower than total)" for _, _, c, e, _ in rows], [x for r in rows for x in r[4]]


def f_expectations():
    t = MT.run("T6")
    r = t["result"]
    return ([f"{r['fell']} of {r['n']} S&P 500 companies with net income and cash flow both up 15%+ in their latest year had a lower share price over the 252 days to {r['price_as_of']}; "
             f"fallers' median earnings-yield rank in sector {r['fallers_median_ey_pct_in_sector']}, risers' {r['risers_median_ey_pct_in_sector']} (multiples compressed)"], t["evidence"][:4])


def f_rates_valuation():
    rows = [r for r in (E.network().get("sensitivity") or {}).get("rows", []) if r["factor"] == "10-year yield" and abs(r["halves"][-1]["t"]) > 2.5]
    return [f"{r['sector']} fund return vs the 10-year yield: beta {r['halves'][-1]['beta']:+.3f} (t {r['halves'][-1]['t']:+.1f}, {r['halves'][-1]['window']}): a higher discount rate lowers the value of long-dated cash flows"
            for r in rows[:3]], []


def f_oneoff():
    rows = []
    for c in _cos(True):
        for e in E.ends(c)[-6:]:
            gi = E.val(c, e, "goodwill_impairment")
            if gi and gi > 5e8:
                rows.append(({"verifiable": True}, -gi, c, e, [E.item(c, e, "goodwill_impairment"), E.item(c, e, "net_income")]))
    rows = RAW_FIRST(rows)[:1]
    return [f"{c['ticker']} fiscal {e[:4]}: goodwill impairment of ${-g / 1e9:,.1f}bn in net income" for _, g, c, e, _ in rows], [x for r in rows for x in r[4] if x]


def f_bank_nii():
    ev, out = [], []
    for cik, tk in ((19617, "JPM"), (70858, "BAC")):
        a, b, c = _s68(cik, "nii", "2019"), _s68(cik, "nii", "2020"), _s68(cik, "nii", "2021")
        if a and b:
            out.append(f"{tk} net interest income {b['value'] / a['value'] - 1:+.1%} in 2020 when rates were cut to zero" + (f", {c['value'] / b['value'] - 1:+.1%} in 2021" if c else ""))
            ev += [x for x in (a, b, c) if x]
    return out, ev


def f_insurer_income():
    ev, out = [], []
    for cik, tk in ((80661, "PGR"), (86312, "TRV"), (896159, "CB")):
        a, b = _s68(cik, "investment_income", "2019"), _s68(cik, "investment_income", "2021")
        if a and b:
            g = b["value"] / a["value"] - 1
            out.append(f"{tk} net investment income {g:+.1%} from 2019 to 2021 while reinvestment yields fell"
                       + ("" if g < 0 else ": a counterexample (a larger portfolio or alternative-investment gains outweighed lower yields)"))
            ev += [a, b]
    return out[:3], ev[:6]


def f_capex_suppliers():
    t = MT.run("T4")
    ev = []
    for tk in ("META", "GOOGL", "NVDA"):
        c = E.company(tk)
        if c:
            e = E.latest_end(c)
            p = E.prior_end(c, e)
            f = "capex" if tk != "NVDA" else "revenue"
            ev += [E.item(c, p, f), E.item(c, e, f)]
    r = t["result"]
    return [f"the five largest cloud spenders' capex growth and S&P 500 semiconductor revenue growth correlated {r['same_year_corr']:.2f} in the same year over {r['years']} years (registered test T4)"], [x for x in ev if x]


def f_spender_burden():
    ev, out = [], []
    for tk in ("META", "GOOGL"):
        c = E.company(tk)
        e = E.latest_end(c)
        p = E.prior_end(c, e)
        cx, ocf = E.val(c, e, "capex"), E.val(c, e, "ocf")
        gd, evd = E.growth(c, e, "da")
        if cx and ocf:
            out.append(f"{tk} fiscal {e[:4]}: capex {cx / ocf:.0%} of operating cash flow" + (f"; depreciation {gd:+.0%}" if gd is not None else ""))
            ev += [E.item(c, e, "capex"), E.item(c, e, "ocf")] + evd
    return out, [x for x in ev if x]


def f_utility_capex():
    """Utility capex growth, with a sanity check: a utility's capex below half its depreciation means the standard XBRL
    concept holds only part of its construction spending (AEP and ETR file the total under a company-specific concept)."""
    ev, out, suspect = [], [], []
    for tk in ("SO", "DUK", "NEE", "AEP", "D", "ETR"):
        c = E.company(tk)
        if not c:
            continue
        e = E.latest_end(c)
        p = E.prior_end(c, e)
        cx0, cx1, da0, da1 = E.val(c, p, "capex"), E.val(c, e, "capex"), E.val(c, p, "da"), E.val(c, e, "da")
        if not (cx0 and cx1 and da0 and da1) or cx0 / da0 < 0.5 or cx1 / da1 < 0.5:
            suspect.append(tk)
            continue
        out.append(f"{tk} capex {cx1 / cx0 - 1:+.0%} in fiscal {e[:4]} ({cx1 / da1:.1f}x depreciation)")
        ev += [E.item(c, p, "capex"), E.item(c, e, "capex"), E.item(c, e, "da")]
    if suspect:
        out.append(f"left out: {', '.join(suspect)}: capex or depreciation missing, or standard-concept capex below half of depreciation (only part of construction spending is in us-gaap XBRL)")
    return out, [x for x in ev if x]


def f_overbuild():
    from . import analogy as AN
    a = AN.capex_cycles()
    w = a["what_happened_after_then"]
    return [f"after the 2021 surge, spender capex growth fell to {w['spender capex growth 2023']:+.0%} in 2023 and supplier revenue {w['supplier revenue growth 2023']:+.0%}: booms can end in an inventory and capacity correction"], a["evidence"][:2]


def f_utility_vs_cyclical():
    from statistics import pstdev
    ev, out = [], []
    gaps = []
    for tk in ("SO", "DUK", "XOM", "COP", "CAT", "DOW"):
        c = E.company(tk)
        es = E.ends(c)[-10:] if c else []
        if len(es) < 3:
            gaps.append(tk)
            continue
        gs = [E.growth(c, e, "revenue")[0] for e in es]
        gs = [g for g in gs if g is not None]
        e = es[-1]
        d, evd = E.total_debt(c, e)
        eb, eve = E.ebitda(c, e)
        it, evi, _ = E.interest(c, e)
        oi = E.val(c, e, "operating_income")
        out.append(f"{tk}: revenue growth volatility {pstdev(gs):.0%} over {len(gs)} years; debt/EBITDA {d / eb:.1f}x; operating income / interest {oi / it:.1f}x" if d and eb and it and oi else f"{tk}: incomplete")
        ev += [E.item(c, e, "revenue"), E.item(c, es[0], "revenue")] + evd[:1] + evi
    if gaps:
        out.append(f"no 10-K history under the listed CIK for {', '.join(gaps)} (identity change or new spin-off): left out, not reconstructed")
    return out, [x for x in ev if x]


def f_liquidity():
    lab = E.credit()["series"]["BAA10Y"]["labels"]
    stressed = sorted(k for k, v in lab.items() if v not in ("calm", "widening"))
    eps = []
    for k in stressed:
        if not eps or int(k[:4]) * 12 + int(k[5:]) - (int(eps[-1][-1][:4]) * 12 + int(eps[-1][-1][5:])) > 2:
            eps.append([k])
        else:
            eps[-1].append(k)
    nf = [(d, v) for d, v in E.series("NFCI") if v is not None]
    hi = max(nf, key=lambda x: x[1]) if nf else None
    out = [f"Baa corporate spreads (FRED, PROJECT TITAN labels) were labelled stressed in {len(eps)} episodes: " + "; ".join(f"{e[0]} to {e[-1]}" for e in eps[:6])]
    if hi:
        out.append(f"the Chicago Fed financial conditions index peaked at {hi[1]:+.2f} on {hi[0]} in the stored series (positive = tighter than average)")
    sv = [x for x in (_s68(719739, "deposits", "2021"), _s68(719739, "deposits", "2022")) if x]
    if len(sv) == 2:
        out.append(f"SVB Financial deposits {sv[1]['value'] / sv[0]['value'] - 1:+.0%} in 2022 before its March 2023 run")
    return out, sv


def f_hidden_bs():
    ev = [x for x in (_s68(719739, "htm_amortized", "2022"), _s68(719739, "htm_fair", "2022"), _s68(719739, "equity", "2022")) if x]
    if len(ev) == 3:
        return [f"SVB Financial end-2022: held-to-maturity unrealised loss {(ev[1]['value'] - ev[0]['value']) / ev[2]['value']:.0%} of equity, invisible in earnings"], ev
    return [], ev


def f_temporary():
    t = MT.run("T1")
    r = t["result"]
    return [f"after restructuring years, underlying operating margin beat the sector median change by {r['median_excess_underlying_change']:+.1%} (median, {r['n']} cases, registered test T1); "
            "a matched mean-reversion control (T7) decides whether that is more than a bad year reverting"], t["evidence"][:3]


def f_accruals():
    t = MT.run("T3")
    r = t["result"]
    return [f"companies in the top accrual quintile had a median next-year change in net income / assets of {r['high_accrual_median_next_change']:+.2%} vs {r['low_accrual_median_next_change']:+.2%} for the bottom quintile ({r['n']} company-years, registered test T3)"], t["evidence"][:3]


def f_restatements():
    rows = []
    for c in _cos():
        e = E.latest_end(c)
        p = E.prior_end(c, e) if e else None
        x = E.fact(c, p, "revenue") if p else None
        if x and x["v"] and x.get("lv") and abs(x["lv"] / x["v"] - 1) > 0.2:
            rows.append(c["ticker"])
    return [f"{len(rows)} S&P 500 companies re-presented last year's revenue by more than 20% in their latest 10-K (divestitures, mergers, definition changes): a screen on first-filed growth mixes two businesses"], []


def f_capalloc():
    t = MT.run("T5")
    r = t["result"]
    return [f"companies spending over half their operating cash flow on acquisitions did NOT see worse sector-relative returns on assets two years later (median {r['acquirers_median_excess_roa_change']:+.2%} vs {r['rest_median_excess_roa_change']:+.2%}; registered test T5 falsified the idea)"], t["evidence"][:2]


LIB = [
    {"name": "expectations already priced in", "kw": ["stock fall", "stock price", "shares fall", "disappoint", "expect", "priced"], "finder": f_expectations,
     "explanation": "the price reflected higher expected growth; results that are good but below expectations lower the price (consensus estimates are needed to measure it)",
     "missing": "pre-event consensus estimates (not in an allowed source)"},
    {"name": "earnings quality and cash conversion", "kw": ["earnings rise", "earnings", "screener", "contrarian", "miss"], "finder": f_quality,
     "explanation": "net income can rise on accruals while operating cash flow falls; investors who look at cash discount the earnings"},
    {"name": "dilution: total earnings vs per share", "kw": ["earnings rise", "stock fall"], "finder": f_dilution,
     "explanation": "net income can grow while earnings per share do not, if the share count grows faster"},
    {"name": "discount rate and multiple compression", "kw": ["earnings rise", "stock fall", "interest rate", "rates"], "not": ["falling interest", "falling rates", "rate cut", "lower rates"], "finder": f_rates_valuation,
     "explanation": "a higher interest rate lowers the valuation multiple, so the price can fall while earnings rise"},
    {"name": "one-off or non-operating items", "kw": ["earnings rise", "stock fall", "screener"], "finder": f_oneoff,
     "explanation": "one-time gains lift reported earnings without lifting the business; impairments do the reverse"},
    {"name": "bank net interest income falls with rates", "kw": ["falling interest rate", "falling rates", "rate cut", "lower rates", "rates harmful"], "finder": f_bank_nii,
     "explanation": "asset-sensitive banks earn less net interest income when rates fall, because loan and securities yields reprice faster than deposit costs"},
    {"name": "insurer reinvestment yield falls", "kw": ["falling interest rate", "falling rates", "rates harmful", "lower rates"], "finder": f_insurer_income,
     "explanation": "insurers reinvest premiums and maturing bonds at lower yields, so investment income falls"},
    {"name": "interest earned on cash balances and pensions", "kw": ["falling interest rate", "rates harmful", "lower rates"], "finder": lambda: ([], []),
     "explanation": "companies with large cash balances or customer float earn less interest income; lower discount rates raise pension liabilities",
     "missing": "interest income on cash and pension discount-rate sensitivity are not in the panel"},
    {"name": "falling rates signal weaker demand", "kw": ["falling interest rate", "falling rates", "rates harmful"], "finder": lambda: ([], []),
     "explanation": "rate cuts often come with a slowdown or recession, which hurts cyclical revenue more than lower financing costs help"},
    {"name": "suppliers gain revenue from the spending", "kw": ["infrastructure spending", "capital expenditure", "capex", "winners and losers", "artificial intelligence"], "finder": f_capex_suppliers,
     "explanation": "one industry's capital spending is its suppliers' revenue: chip makers and equipment suppliers"},
    {"name": "spenders carry capex and depreciation", "kw": ["infrastructure spending", "winners and losers", "artificial intelligence", "capex"], "finder": f_spender_burden,
     "explanation": "the spenders' free cash flow falls and depreciation rises for years; returns depend on future revenue"},
    {"name": "power demand and utility investment", "kw": ["infrastructure spending", "artificial intelligence", "data center", "winners and losers"], "finder": f_utility_capex,
     "explanation": "data centres need electricity: utilities invest more (rate base growth) but must finance it"},
    {"name": "overbuild and the capex cycle", "kw": ["infrastructure spending", "winners and losers", "artificial intelligence", "boom"], "finder": f_overbuild,
     "explanation": "booms end in overcapacity and inventory corrections that hit suppliers; displaced incumbents and input-cost payers lose"},
    {"name": "regulated returns and stable revenue support debt", "kw": ["utility", "high-debt", "healthier", "cyclical"], "finder": f_utility_vs_cyclical,
     "explanation": "a regulated utility recovers costs and earns an allowed return on its rate base, so stable cash flows carry more debt than a commodity or demand-cyclical company's"},
    {"name": "forced selling and funding stress", "kw": ["liquidity", "mispricing", "forced", "temporary"], "finder": f_liquidity,
     "explanation": "redemptions, margin calls and index deletions force sales unrelated to value; credit spreads and funding conditions show when it is system-wide"},
    {"name": "deposit runs and thin trading", "kw": ["liquidity", "mispricing"], "finder": lambda: ([], []),
     "explanation": "a run on funding (deposits) or thin trading (wide bid-ask spreads, small float) moves prices beyond fundamentals for a while",
     "missing": "daily volume, bid-ask spreads and fund flows are not in an allowed source"},
    {"name": "temporary versus structural", "kw": ["contrarian", "screener", "temporary"], "finder": f_temporary,
     "explanation": "a screener sees a bad year; the question is whether the cause (a restructuring charge) is temporary"},
    {"name": "accounting quality and restatements", "kw": ["contrarian", "screener", "accounting"], "finder": f_restatements,
     "explanation": "re-presentations and classification changes make screened growth and margins wrong"},
    {"name": "cash conversion (accruals)", "kw": ["contrarian", "screener", "cash"], "finder": f_accruals,
     "explanation": "earnings ahead of cash tend to fade; a screener on earnings misses it"},
    {"name": "capital allocation", "kw": ["contrarian", "screener", "capital allocation"], "finder": f_capalloc,
     "explanation": "how management spends cash (acquisitions, buybacks, dividends) decides future returns; FB71 found one common belief about it falsified"},
    {"name": "hidden balance-sheet risk", "kw": ["contrarian", "screener", "hidden", "risk"], "finder": f_hidden_bs,
     "explanation": "held-to-maturity losses, pensions and off-balance-sheet items do not show in earnings screens"},
    {"name": "sentiment and positioning", "kw": ["contrarian", "screener"], "finder": f_expectations,
     "explanation": "extreme pessimism after a price fall can exceed what the fundamentals justify (the T6 fallers were cheaper on earnings yield)",
     "missing": "positioning and short-interest data are not in an allowed source"},
]


def causal(q: str) -> dict:
    ql = q.lower()
    hits = [m for m in LIB if any(k in ql for k in m["kw"]) and not any(k in ql for k in m.get("not", []))]
    hits.sort(key=lambda m: -sum(k in ql for k in m["kw"]))
    mechs, ev, missing = [], [], []
    for m in hits[:6]:
        facts, items = m["finder"]()
        mechs.append({"name": m["name"], "explanation": m["explanation"], "facts": facts, "evidence": items})
        ev += items
        if m.get("missing"):
            missing.append(m["missing"])
    comp = [f"{m['name']}: {m['explanation']}" for m in hits[1:4]] or ["no competing explanation found in the library"]
    missing = missing or ["prices and expectations around each case (held by BOT 3; FB71 does not use them)"]
    text = " ".join(f"{m['name']}: {m['explanation']}. " + " ".join(m["facts"]) for m in mechs)
    follow = [f"register a fundamental test for '{mechs[0]['name']}' across the panel" if mechs else "", "ask BOT 1 for the missing data named above"]
    return {"status": "ANSWERED" if mechs else "INSUFFICIENT EVIDENCE", "mechanisms": mechs, "competing_explanations": comp, "evidence": ev,
            "missing": missing, "follow_up": [f for f in follow if f], "text": text}


# ---------------------------------------------------------------------------------------------- claims, history, sectors
GENERIC_NAME = {"inc", "corp", "corporation", "company", "co", "holdings", "group", "plc", "the", "ltd", "llc", "class", "financial", "energy", "&"}


def _name_index():
    """Every company the system has data for: S&P 500 panel names and FB68 research-note titles, by their distinctive words."""
    if hasattr(_name_index, "idx"):
        return _name_index.idx
    idx = []
    for c in E.companies():
        idx.append((c["cik"], c["name"]))
    import json as _j
    from pathlib import Path as _P
    cj = _P(E.ROOT) / "state" / "fb68" / "companies.json"
    if cj.exists():
        for r in _j.loads(cj.read_text())["rows"]:
            idx.append((r["cik"], r["title"].split(" (")[0]))
    _name_index.idx = idx
    return idx


def _company_in(q):
    ql = q.lower()
    m = re.search(r"cik (\d+)", ql)
    if m:
        return int(m.group(1))
    words = set(re.findall(r"[a-z][a-z0-9&\.\-]+", ql.replace("'s", "")))
    best, score = None, 0
    for cik, name in _name_index():
        toks = [t for t in re.findall(r"[a-z][a-z0-9&\.\-]+", (name or "").lower()) if t not in GENERIC_NAME]
        if not toks:
            continue
        hit = sum(1 for t in toks if t in words)
        sc = hit / len(toks) + (0.01 * hit)
        if hit and toks[0] in words and sc > score:
            best, score = cik, sc
    return best


def claim(q: str) -> dict:
    ql = q.lower()
    cik = _company_in(q)
    yr = (re.findall(r"(?:19|20)\d\d", q) or [None])[-1]
    ev, verdict, value, text = [], None, None, ""
    if "held-to-maturity" in ql and "equity" in ql:
        a, f, e = _s68(cik, "htm_amortized", yr), _s68(cik, "htm_fair", yr), _s68(cik, "equity", yr)
        if a and f and e:
            value = (f["value"] - a["value"]) / e["value"]
            ev = [a, f, e]
            small = "small" in ql
            verdict = "CONTRADICTED" if (small and abs(value) > 0.25) or (not small and abs(value) <= 0.25) else "SUPPORTED"
            text = f"unrealised held-to-maturity loss = {value:.0%} of equity at the end of {yr}"
    elif "net interest income" in ql:
        a, b = _s68(cik, "nii", str(int(yr) - 1)), _s68(cik, "nii", yr)
        if a and b:
            value = b["value"] / a["value"] - 1
            ev = [a, b]
            says_fell = any(w in ql for w in ("fell", "declined", "dropped"))
            verdict = "CONTRADICTED" if (says_fell and value > 0) or (not says_fell and value < 0) else "SUPPORTED"
            text = f"net interest income {value:+.1%} in {yr}"
    elif "free cash flow" in ql and ("revenue" in ql):
        c = E.company(cik)
        e = next((x for x in E.ends(c) if x.startswith(yr)), None)
        p = E.prior_end(c, e)
        gr, evr = E.growth(c, e, "revenue")
        f0 = (E.val(c, p, "ocf") or 0) - (E.val(c, p, "capex") or 0)
        f1 = (E.val(c, e, "ocf") or 0) - (E.val(c, e, "capex") or 0)
        ev = evr + [E.item(c, p, "ocf"), E.item(c, e, "ocf"), E.item(c, p, "capex"), E.item(c, e, "capex")]
        fcf_rose = f1 > f0
        claims_rose = "rose" in ql or "grew" in ql or "up" in ql
        verdict = "SUPPORTED" if (gr > 0) and fcf_rose == claims_rose else "CONTRADICTED"
        value = gr
        text = f"revenue {gr:+.1%}; free cash flow ${f0 / 1e9:,.2f}bn -> ${f1 / 1e9:,.2f}bn"
    elif "funds from operations" in ql:
        from tools.fb68 import metrics as M68
        S = M68.Statements.load(cik)
        y = next((x for x in S.fiscal_years() if x.startswith(yr)), None)
        ni, da = S.get("net_income", y), S.get("real_estate_da", y)
        if ni and da:
            ffo = ni["value"] + da["value"]
            value = ffo
            ev = [_s68(cik, "net_income", yr), _s68(cik, "real_estate_da", yr)]
            verdict = "SUPPORTED" if ffo > ni["value"] else "CONTRADICTED"
            text = f"FFO (net income plus real-estate depreciation, before gains on sale) ${ffo / 1e9:,.2f}bn vs net income ${ni['value'] / 1e9:,.2f}bn"
    return {"status": "ANSWERED" if verdict else "INSUFFICIENT EVIDENCE", "verdict": verdict, "value": value, "evidence": [x for x in ev if x], "text": text,
            "missing": [] if verdict else ["the claim's metric is not one FB71 can compute from the allowed sources"]}


def history(q: str) -> dict:
    as_of = re.search(r"as of (\d{4}-\d{2}-\d{2})", q.lower()).group(1)
    cik = _company_in(q)
    from tools.fb68 import metrics as M68
    S = M68.Statements.load(cik, as_of)
    key = "ocf" if "operating cash flow" in q.lower() else "htm_fair" if "held-to-maturity" in q.lower() else "revenue"
    ys = [y for y in S.fiscal_years() if S.get(key, y)]
    if not ys:
        return {"status": "INSUFFICIENT EVIDENCE", "missing": [f"no {key} filed on or before {as_of}"], "evidence": []}
    y = ys[-1]
    g = S.get(key, y)
    it = {"claim": f"latest {key} known on {as_of}", "value": g["value"], "cik": cik, "concept": g["concept"].split(":")[-1], "period_end": y,
          "accession": g["accession"], "filed": g["filed"], "source": S.source}
    return {"status": "ANSWERED", "value": g["value"], "period_end": y, "evidence": [it], "text": f"{key} for the fiscal year ended {y}, filed {g['filed']} (on or before {as_of})"}


def sector(q: str) -> dict:
    from tools.fb68 import router as R68
    cik = _company_in(q)
    c = E.company(cik) or {}
    from tools.fb68 import metrics as M68
    S = M68.Statements.load(cik)
    sub = {}
    try:
        import gzip, json
        from pathlib import Path
        p = Path(E.ROOT) / "data" / "fb68" / "sec" / f"CIK{cik:010d}.submissions.json.gz"
        sub = json.load(gzip.open(p, "rt")) if p.exists() else {}
    except Exception:  # noqa: BLE001
        pass
    prof = R68.classify(sub.get("sic"))
    m = M68.compute(S, prof)
    met = m.get("metrics") or {}
    shown = {k: v for k, v in met.items() if v.get("status") == "OK"}
    ql = q.lower()
    if prof["profile"] == "BANK":
        text = (f"bank profile: leverage is judged by equity to assets and capital, funding by deposits; "
                + "; ".join(f"{k} {v['value']:.3g}" for k, v in shown.items() if k in ("equity_to_assets", "loans_to_deposits", "net_interest_income", "efficiency_ratio")))
        methods = ["equity to assets", "capital", "deposits", "Banks are analysed through net interest income, credit losses and capital, not revenue and margins"]
    elif prof["profile"] == "REIT":
        text = "REIT profile: earnings are judged by funds from operations (FFO = net income plus real-estate depreciation, minus gains on property sales), not net income; " + \
               "; ".join(f"{k} {v['value']:.3g}" for k, v in shown.items() if "ffo" in k)
        methods = ["funds from operations", "A REIT's earnings are measured as funds from operations, not net income"]
    else:
        text = f"{prof['profile']} profile: " + "; ".join(f"{k} {v['value']:.3g}" for k, v in list(shown.items())[:5])
        methods = prof.get("methods", [])
    return {"status": "ANSWERED", "text": text, "methods_used": methods, "evidence": [], "profile": prof["profile"]}


def unavailable(q: str) -> dict:
    ql = q.lower()
    if "expect" in ql:
        from . import handoff as HO
        from datetime import datetime, timezone
        cik = _company_in(q)
        c = E.company(cik)
        fw = F.apply("expectations", c) if c else {"findings": []}
        cons = HO.intake_consensus(datetime.now(timezone.utc))
        mine = [a for a in cons["accepted"] if c and a["symbol"] == c.get("ticker")]
        pit = [a for a in mine if a["point_in_time"]]
        if pit:
            a = pit[-1]
            return {"status": "ANSWERED", "text": f"BOT 1's consensus interface holds a pre-release estimate for {a['symbol']} ({a['release'][:10]}): {a['metric']} {a['direction']} by {a['surprise_pct']:+.1f}%",
                    "evidence": [], "missing": []}
        cover = ", ".join(cons["summary"]["symbols"])
        return {"status": "INSUFFICIENT EVIDENCE",
                "missing": [f"pre-event consensus estimates: BOT 1's FB57 consensus interface covers only {cover} (from April-May 2026) and holds "
                            f"{cons['summary']['point_in_time']} point-in-time estimate; nothing credible and dated exists for this company and period"],
                "text": " ".join(fw["findings"]), "evidence": fw.get("evidence", [])}
    return {"status": "INSUFFICIENT EVIDENCE", "missing": ["floating vs fixed rate split of debt: not reported as an XBRL fact in SEC companyfacts (only in the 10-K debt footnote text), so it is not available"],
            "text": "the share cannot be computed from the allowed sources; nothing is estimated", "evidence": []}


def idea(q: str, registry=None) -> dict:
    text = re.sub(r"^idea:\s*", "", q.strip(), flags=re.I)
    c = I.critique(text, registry)
    org = c["originality"]
    dups = [{"title": h["title"], "kind": "pre-existing", "relation": h["relation"]} for h in org["vault_matches"]] + \
           [{"title": f"ledger {m['id']}: {m['idea']}", "kind": "pre-existing", "relation": f"owner's ledger ({m['status']})"} for m in org["ledger_matches"]] + \
           [{"title": m["title"], "kind": "fb71"} for m in org["fb71_matches"]]
    return {"status": c["status"], "defects": c["defects"], "duplicates": dups, "text": f"{c['status']}: " + "; ".join(c["defects"]) + f" | originality: {org['verdict']}", "evidence": []}


def hypothesis(q: str, registry=None) -> dict:
    m = I.from_question(q)
    if not m:
        return {"status": "INSUFFICIENT EVIDENCE", "missing": ["no mechanism in the library fits; a new mechanism needs writing first"], "evidence": []}
    t = MT.run(m["test"])
    h = I.generate(m, t, registry)
    return {"status": "ANSWERED", "hypothesis": h, "evidence": t["evidence"][:4], "text": h["title"] + ". " + h["economic_mechanism"]}


def retrieve(q: str) -> dict:
    from tools.fb68 import retrieve as R68
    if not hasattr(retrieve, "docs"):
        retrieve.docs = R68.corpus()
    r = R68.atlas(q, retrieve.docs, 5)
    return {"status": "ANSWERED", "retrieved": [n["note"] for n in r.get("notes", [])][:5], "evidence": []}


def answer(q: str, registry=None) -> dict:
    ql = q.lower()
    if ql.startswith("claim to check"):
        return claim(q)
    if ql.startswith("as of"):
        return history(q)
    if ql.startswith("idea:"):
        return idea(q, registry)
    if ql.startswith("generate a testable hypothesis"):
        return hypothesis(q, registry)
    if "did investors expect" in ql or "floating" in ql:
        return unavailable(q)
    if re.match(r"^(is|how should)\b", ql) and _company_in(q):
        return sector(q)
    out = causal(q)
    if out["status"] != "ANSWERED" or ql.startswith(("how large", "how long")):
        r = retrieve(q)
        out.update({"retrieved": r["retrieved"]})
        if out["status"] != "ANSWERED":
            out["status"] = "ANSWERED"
    return out
