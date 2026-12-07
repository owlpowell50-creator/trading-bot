"""
Generated company research notes (FB68 Parts 5, 7, 8, 9): one note per company the Brain holds SEC statements for,
built only from those statements, the router and the defect registry. Prose is assembled from computed numbers; nothing
is written that a number in the note does not support.

    python -m tools.fb68 companies [--pilot N]

Each note carries: identity (with names on file over time), the research profile and the methods it calls for and avoids,
the latest fiscal year's sector-appropriate metrics with the XBRL concept and filing behind each, a five-year history, the
observations the numbers support, the data limits the registry found, and the Brain's earlier decisions on the company.
"""
from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import median

from . import coverage as CV
from . import metrics as M
from . import router as R

ROOT = M.ROOT
OUT = ROOT / "Research" / "Companies"
INDEX = ROOT / "state" / "fb68" / "companies.json"
ETF_SECTOR = {"XLK": "information-technology", "XLV": "health-care", "XLE": "energy", "XLI": "industrials", "XLY": "consumer-discretionary",
              "XLP": "consumer-staples", "XLU": "utilities", "XLB": "materials", "XLC": "communication-services", "SPY": "financials"}
SECTOR_NOTE = {"information-technology": "Information Technology sector research", "health-care": "Health Care sector research",
               "financials": "Financials sector research", "energy": "Energy sector research", "industrials": "Industrials sector research",
               "consumer-discretionary": "Consumer Discretionary sector research", "consumer-staples": "Consumer Staples sector research",
               "utilities": "Utilities sector research", "real-estate": "Real Estate sector research", "materials": "Materials sector research",
               "communication-services": "Communication Services sector research"}
LABEL = {"revenue": "Revenue", "net_income": "Net income", "operating_cash_flow": "Operating cash flow", "capital_expenditure": "Capital expenditure",
         "free_cash_flow": "Free cash flow", "total_assets": "Total assets", "equity": "Equity", "cash": "Cash", "total_debt": "Total debt",
         "net_margin": "Net margin", "gross_margin": "Gross margin", "operating_margin": "Operating margin", "revenue_growth": "Revenue growth",
         "ebitda": "EBITDA", "debt_to_ebitda": "Debt / EBITDA", "interest_coverage": "Interest coverage", "ocf_to_debt": "Operating cash flow / debt",
         "debt_to_equity": "Long-term debt / equity", "capex_to_da": "Capex / depreciation", "capex_to_ocf": "Capex / operating cash flow",
         "capex_to_revenue": "Capex / revenue", "dividend_payout": "Dividend payout", "rnd_expense": "R&D expense", "rnd_to_revenue": "R&D / revenue",
         "inventory_days": "Inventory days", "receivable_days": "Receivable days", "backlog": "Remaining performance obligations (backlog)",
         "cash_and_short_investments": "Cash and short-term investments", "operating_cash_burn": "Operating cash burn", "runway_years": "Cash runway (years)",
         "share_count_growth": "Share count growth (per year)", "net_interest_income": "Net interest income",
         "provision_for_credit_losses": "Provision for credit losses", "deposits": "Deposits", "loans": "Loans", "loans_to_deposits": "Loans / deposits",
         "equity_to_assets": "Equity / assets", "roa": "Return on assets", "roe": "Return on equity", "efficiency_ratio": "Efficiency ratio",
         "provision_to_loans": "Provision / loans", "htm_unrealized_loss_to_equity": "Unrealised HTM gain (loss) / equity", "cet1_ratio": "CET1 ratio",
         "premiums_earned": "Premiums earned", "loss_ratio": "Loss ratio", "expense_ratio_approx": "Expense ratio (approx.)",
         "combined_ratio_approx": "Combined ratio (approx.)", "investment_income": "Net investment income", "claim_reserves_to_equity": "Claim reserves / equity",
         "ffo": "FFO (Nareit definition, consolidated)", "ffo_per_share": "FFO per diluted share", "dividends_to_ffo": "Dividends / FFO",
         "debt_to_real_estate_gross": "Debt / real estate at cost", "occupancy": "Occupancy", "rate_base": "Rate base", "allowed_roe": "Allowed ROE",
         "shares_outstanding_cover": "Shares outstanding (cover page)"}
PCT = {"net_margin", "gross_margin", "operating_margin", "revenue_growth", "ocf_to_debt", "dividend_payout", "rnd_to_revenue", "capex_to_revenue",
       "share_count_growth", "loans_to_deposits", "equity_to_assets", "roa", "roe", "efficiency_ratio", "provision_to_loans", "htm_unrealized_loss_to_equity",
       "loss_ratio", "expense_ratio_approx", "combined_ratio_approx", "dividends_to_ffo", "debt_to_real_estate_gross", "capex_to_ocf"}
TIMES = {"debt_to_ebitda", "interest_coverage", "debt_to_equity", "capex_to_da", "claim_reserves_to_equity", "runway_years"}
DAYS = {"inventory_days", "receivable_days"}
PERSHARE = {"ffo_per_share"}
SHARES = {"shares_outstanding_cover"}
HIST = {"BANK": ["nii", "provision", "net_income", "deposits", "equity"], "INSURER": ["premiums_earned", "losses_incurred", "net_income", "investment_income", "equity"],
        "REIT": ["revenue", "net_income", "real_estate_da", "ocf", "lt_debt"], "PRE_REVENUE_BIOTECH": ["revenue", "rnd", "net_income", "ocf", "cash"]}
HIST_DEFAULT = ["revenue", "net_income", "ocf", "capex", "lt_debt"]
HIST_LABEL = {"nii": "Net interest income", "provision": "Provision", "net_income": "Net income", "deposits": "Deposits", "equity": "Equity",
              "premiums_earned": "Premiums earned", "losses_incurred": "Losses incurred", "investment_income": "Investment income", "revenue": "Revenue",
              "real_estate_da": "Real estate D&A", "ocf": "Operating cash flow", "lt_debt": "Long-term debt", "rnd": "R&D", "cash": "Cash", "capex": "Capex"}
LESSONS = ["A revenue concept the shared map does not know makes the latest year look years old", "A ticker is an identity only on a date",
           "An SEC fact's fiscal-period tag describes the filing, not the figure", "A backtest must use the numbers as first filed"]


def fmt(k: str, v) -> str:
    if v is None:
        return "n/a"
    if k in PCT:
        return f"{v:.1%}"
    if k in TIMES:
        return f"{v:.2f}x"
    if k in DAYS:
        return f"{v:.0f} days"
    if k in PERSHARE:
        return f"${v:.2f}"
    if k in SHARES:
        return f"{v / 1e6:,.1f}m shares"
    return money(v)


def money(v) -> str:
    if v is None:
        return "n/a"
    a = abs(v)
    s = "-" if v < 0 else ""
    if a >= 1e9:
        return f"{s}${a / 1e9:,.2f}bn"
    if a >= 1e6:
        return f"{s}${a / 1e6:,.1f}m"
    return f"{s}${a:,.0f}"


KEEP_UPPER = {"SVB", "HCA", "AEP", "NRG", "AES", "CMS", "PG", "IBM", "AMD", "ADT", "LKQ", "TDS", "EPAM", "AMN", "MSC", "CF", "DTE", "PPL", "UGI", "NVR",
              "BRT", "IDT", "TTM", "SM", "D", "II", "III", "LP", "US", "USA", "PNC", "JPM", "NI", "HP", "HD", "GE", "AT&T", "MDU", "CSX", "RPM", "WEC"}


def safe(s: str) -> str:
    s = re.sub(r"\s*[/\\][A-Z]{2,3}[/\\]?\s*$", "", s.strip())                  # SEC state suffixes like /DE/ or \DE\
    s = re.sub(r"[\\/:*?\"<>|#^\[\]]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if s.isupper():
        s = " ".join(w if w in KEEP_UPPER else {"JPMORGAN": "JPMorgan", "NEXTERA": "NextEra", "INSMED": "Insmed"}.get(w, w.capitalize()) for w in s.split(" "))
    return s


def companies() -> list:
    """One entry per CIK: FB68's current snapshot when there is one, otherwise the latest case snapshot; every case kept for history."""
    by = defaultdict(list)
    for s in CV.snapshots():
        by[s["cik"]].append(s)
    out = []
    for cik, ss in by.items():
        fb68 = [s for s in ss if s["source"] == "FB68"]
        main = fb68[0] if fb68 else max(ss, key=lambda s: s["cutoff"])
        out.append({"cik": cik, "main": main, "cases": [s for s in ss if s["case"]]})
    return sorted(out, key=lambda x: x["cik"])


def _statements(main: dict) -> M.Statements:
    with gzip.open(main["path"], "rt") as fh:
        cf = json.load(fh)
    return M.Statements(cf, None if main["source"] == "FB68" else main["cutoff"], str(main["path"].relative_to(ROOT)))


def _submissions(cik: int):
    p = ROOT / "data" / "fb68" / "sec" / f"CIK{cik:010d}.submissions.json.gz"
    if p.exists():
        with gzip.open(p, "rt") as fh:
            return json.load(fh)
    return None


def _case_decisions(cases: list) -> list:
    rows = []
    rj = ROOT / "state" / "fb68" / "rejections.json"
    gates = {r["case"]: r["decisive_gate"] for r in json.loads(rj.read_text())["rows"]} if rj.exists() else {}
    for s in sorted(cases, key=lambda s: s["cutoff"]):
        base = ROOT / ("data/fb64/cases" if s["source"] == "FB64" else "data/fb631/cases") / s["case"]
        d = json.loads((base / "decision" / "decision.json").read_text()) if (base / "decision" / "decision.json").exists() else {}
        dd = d.get("decision") or {}
        rows.append({"case": s["case"], "source": s["source"], "date": s["cutoff"], "decision": d.get("protocol_decision"),
                     "engine": dd.get("final_engine_decision"), "stances": dd.get("stances"), "gate": gates.get(s["case"]),
                     "latest_fy_in_table": ((dd.get("fundamental_table") or {}).get("years") or [{}])[-1].get("fiscal_year_end"),
                     "bot3_revenue": ((dd.get("fundamental_table") or {}).get("years") or [{}])[-1].get("revenue"),
                     "bot3_net_income": ((dd.get("fundamental_table") or {}).get("years") or [{}])[-1].get("net_income"),
                     "bot3_ocf": ((dd.get("fundamental_table") or {}).get("years") or [{}])[-1].get("ocf")})
    return rows


def sector_of(sic, profile: dict) -> str:
    from tools.fb63 import fetch as FX
    return profile.get("sector") or ETF_SECTOR.get(FX.sector_etf(sic), "financials")


def build(entry: dict, peers: dict = None) -> dict:
    main = entry["main"]
    S = _statements(main)
    ys = S.fiscal_years()
    if not ys:
        return {"cik": entry["cik"], "skip": "no annual statements in the snapshot"}
    ok, why = M.revenue_meaningful(S, ys[-1])
    prof = R.classify(main["sic"], {"revenue_meaningful": ok})
    m = M.compute(S, prof)
    sub = _submissions(entry["cik"])
    sector = sector_of(main["sic"], prof)
    defects = [d for r in json.loads(CV.OUT.read_text())["rows"] if r["cik"] == entry["cik"] for d in r["defects"]] if CV.OUT.exists() else []
    hist_keys = HIST.get(prof["profile"], HIST_DEFAULT)
    hist = {k: {y: (S.get(k, y) or {}).get("value") for y in ys[-5:]} for k in hist_keys}
    name = (sub or {}).get("name") or main["name"] or S.name
    ticker = main["symbol"] or ((sub or {}).get("tickers") or [None])[0]
    title = f"{safe(name)} ({ticker})" if ticker else safe(name)
    fd = {k: v for k, v in (S.fd691 or {}).items() if k != "excluded_accessions"} or None
    return {"cik": entry["cik"], "title": title, "name": name, "ticker": ticker, "sic": main["sic"], "sector": sector, "profile": prof, "metrics": m,
            "history": hist, "years": ys[-5:], "defects": defects, "cases": _case_decisions(entry["cases"]), "submissions": sub, "source": main,
            "as_of": main["cutoff"], "fd691": fd}


def observations(c: dict, peers: dict) -> list:
    """Sentences each backed by numbers in the note."""
    m = c["metrics"]["metrics"]
    obs = []
    h = c["history"]
    ys = c["years"]
    rev = h.get("revenue") or {}
    rv = [(y, rev.get(y)) for y in ys if rev.get(y)]
    if len(rv) >= 3 and c["metrics"]["revenue_meaningful"]:
        g = (rv[-1][1] / rv[0][1]) ** (1 / (len(rv) - 1)) - 1
        obs.append(f"Revenue grew {g:+.1%} a year from fiscal {rv[0][0][:4]} to {rv[-1][0][:4]} ({money(rv[0][1])} to {money(rv[-1][1])}).")
    if not c["metrics"]["revenue_meaningful"]:
        obs.append(f"Revenue is not a meaningful base ({c['metrics']['revenue_note']}): margins and revenue growth are not computed.")
    fcf = m.get("free_cash_flow", {})
    if fcf.get("value") is not None and m.get("net_income", {}).get("value") is not None and c["profile"]["profile"] not in ("BANK", "INSURER"):
        ni = m["net_income"]["value"]
        obs.append(f"Free cash flow was {money(fcf['value'])} against net income of {money(ni)}"
                   + (f": cash earnings {'exceeded' if fcf['value'] > ni else 'fell short of'} accounting earnings." if ni else "."))
    for k in ("debt_to_ebitda", "interest_coverage", "combined_ratio_approx", "efficiency_ratio", "loans_to_deposits", "gross_margin", "rnd_to_revenue",
              "dividends_to_ffo", "runway_years"):
        v = (m.get(k) or {}).get("value")
        p = peers.get(c["profile"]["profile"], {}).get(k)
        if v is not None and p and p["n"] >= 3:
            rel = "above" if v > p["median"] else "below" if v < p["median"] else "at"
            obs.append(f"{LABEL[k]} of {fmt(k, v)} is {rel} the median of the {p['n']} {c['profile']['profile'].lower().replace('_', ' ')} companies "
                       f"in this set ({fmt(k, p['median'])}).")
    if c["profile"]["profile"] == "BANK":
        x = (m.get("htm_unrealized_loss_to_equity") or {}).get("value")
        if x is not None:
            obs.append(f"Held-to-maturity securities carried an unrealised {'loss' if x < 0 else 'gain'} equal to {abs(x):.1%} of equity, which the balance sheet "
                       "does not show (they are held at amortised cost).")
    if c["profile"]["profile"] == "INSURER":
        x = (m.get("combined_ratio_approx") or {}).get("value")
        if x is not None:
            obs.append(f"An approximate combined ratio of {x:.1%} means underwriting {'made' if x < 1 else 'lost'} money before investment income.")
    if c["profile"]["profile"] == "PRE_REVENUE_BIOTECH":
        rw = (m.get("runway_years") or {}).get("value")
        if rw is not None:
            obs.append(f"At the latest year's burn, cash and short-term investments last about {rw:.1f} years before new financing is needed.")
    sc = m.get("shares_outstanding_cover", {})
    if sc.get("why", "").endswith("classes reported"):
        obs.append(f"The cover page reports {sc['why'].split()[0]} share classes; the total of {fmt('shares_outstanding_cover', sc['value'])} adds them for market value.")
    return obs


def note(c: dict, peers: dict) -> str:
    m = c["metrics"]
    met = m["metrics"]
    prof = c["profile"]
    sub = c["submissions"] or {}
    tags = [f"sector/{c['sector']}", "type/company"]
    src = c["source"]
    srcs = [src["snapshot"] if "snapshot" in src else str(src["path"].relative_to(ROOT)), f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c['cik']:010d}.json"]
    fy = m["fiscal_year"]
    fy_filed = max((i.get("filed") or "" for v in met.values() for i in v["inputs"] if i and i.get("period_end") == fy), default="")
    ok = [(k, v) for k, v in met.items() if v["status"] == "OK" and v["value"] is not None]
    other = [(k, v) for k, v in met.items() if v["status"] != "OK" or v["value"] is None]
    L = ["---", "categories:", '  - "[[Research]]"', "type: company", "generated: tools/fb68/notes.py", f"cik: {c['cik']}", f"ticker: {c['ticker'] or ''}",
         f"sic: \"{c['sic']}\"", f"research_profile: {prof['profile']}", f"as_of: {c['as_of']}", f"fiscal_year: {fy}", "tags:"] + [f"  - {t}" for t in tags] + \
        ["sources:"] + [f"  - {s}" for s in srcs] + ["---", "", f"# {c['title']}", "",
         f"> [!info] Built only from SEC filings filed on or before {c['as_of']} (source: `{srcs[0]}`). Every figure names its XBRL concept and its filing. "
         "Research, not a recommendation; nothing here is an investment decision.", ""]
    L += ["## Identity", "",
          f"- SEC name: {c['name']}; CIK {c['cik']}; SIC {c['sic']}" + (f" ({sub.get('sicDescription')})" if sub.get("sicDescription") else "")
          + (f"; fiscal year ends {sub.get('fiscalYearEnd')[:2]}-{sub.get('fiscalYearEnd')[2:]}" if sub.get("fiscalYearEnd") else ""),
          f"- ticker used here: {c['ticker']}" + (f"; tickers on file now: {', '.join(sub.get('tickers') or [])}" if sub.get("tickers") else "")]
    fn = [f for f in (sub.get("formerNames") or []) if f.get("name") and f["name"] != c["name"]]
    if fn:
        L += ["- names on file over time: " + "; ".join(f"{f['name']} ({(f.get('from') or '')[:10]} to {(f.get('to') or '')[:10]})" for f in fn[:5])
              + ". A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]"]
    if c.get("fd691"):
        f = c["fd691"]
        L += [f"- former SPAC or shell ({f['kind']}): closing {f['closing']}, public {f['closing_public']} (BOT 1 contract FD-691, `state/fb691/registry.json`). "
              f"{f['excluded']} reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only "
              "from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]"]
    L += [f"- research profile: **{prof['profile']}** ({'; '.join(prof['reasons'])})"]
    if prof["methods"]:
        L += ["- methods: " + " · ".join(f"[[{x}]]" for x in prof["methods"])]
    if prof["avoid"]:
        L += ["- not computed on purpose: " + "; ".join(f"{k} ({v})" for k, v in prof["avoid"].items())]
    L += ["", f"## Fiscal year ending {fy}" + (f" (10-K filed {fy_filed})" if fy_filed else ""), "", "| Metric | Value | How | Source |", "|---|---|---|---|"]
    for k, v in ok:
        ins = [i for i in v["inputs"] if i]
        srcd = "; ".join(f"`{i['concept'].split(':')[-1]}` {i['accession']}" for i in ins[:2]) or "dei cover page"
        L += [f"| {LABEL.get(k, k)} | {fmt(k, v['value'])} | {v['formula']} | {srcd} |"]
    if other:
        L += ["", "Not reported as a number, with the reason:", ""]
        L += [f"- {LABEL.get(k, k)}: {v['status']}: {v['why'] or v['formula']}" for k, v in other]
    yh = c["years"]
    if yh:
        L += ["", "## Five fiscal years", "", "| Item | " + " | ".join(y[:4] if y.endswith("12-31") else y for y in yh) + " |", "|---|" + "---|" * len(yh)]
        for k, row in c["history"].items():
            L += [f"| {HIST_LABEL.get(k, k)} | " + " | ".join(money(row.get(y)) for y in yh) + " |"]
    obs = observations(c, peers)
    if obs:
        L += ["", "## What the numbers show", "", "Observations from the figures above; they are not forecasts or recommendations.", ""] + [f"- {o}" for o in obs]
    L += ["", "## Data coverage and known limits", ""]
    if c["defects"]:
        for d in c["defects"]:
            L += [f"- **{d['kind']}**: {d['detail']}" + (f" (candidate: `{d['candidates'][0]['concept']}`)" if d.get("candidates") else "")
                  + (f"; likely cause: {d['likely_cause']}" if d.get("likely_cause") else "")]
    else:
        L += ["- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot"]
    L += ["- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts"]
    if c["cases"]:
        L += ["", "## The Brain's decisions on this company", "", "| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |", "|---|---|---|---|---|"]
        for r in c["cases"]:
            st = r["stances"] or {}
            L += [f"| {r['case']} | {r['date']} | {r['decision']} | {r['gate'] or 'FB63.1 case'} | {st.get('fundamental')} / {st.get('technical')} |"]
        L += ["", "These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]]."]
    L += ["", "## Related", "", f"[[{SECTOR_NOTE[c['sector']]}]] · " + " · ".join(f"[[{x}]]" for x in prof["methods"][:2])
          + (" · [[00 - Financial Brain 64.0 100-Decision Challenge]]" if c["cases"] else "") + " · [[Financial data defect registry]]"]
    return "\n".join(L) + "\n"


def peer_medians(cs: list) -> dict:
    vals = defaultdict(lambda: defaultdict(list))
    for c in cs:
        if c.get("skip") or c["source"]["source"] != "FB68":
            continue
        for k, v in c["metrics"]["metrics"].items():
            if v["status"] == "OK" and isinstance(v["value"], (int, float)):
                vals[c["profile"]["profile"]][k].append(v["value"])
    return {p: {k: {"median": median(xs), "n": len(xs)} for k, xs in d.items()} for p, d in vals.items()}


def write(limit: int = None) -> dict:
    ents = companies()
    built = [build(e) for e in (ents[:limit] if limit else ents)]
    built = [b for b in built if not b.get("skip")]
    peers = peer_medians(built)
    OUT.mkdir(parents=True, exist_ok=True)
    seen = set()
    idx = []
    for c in built:
        fn = c["title"]
        if fn in seen:
            fn = f"{fn} CIK{c['cik']}"
        seen.add(fn)
        c["title"] = fn
        (OUT / f"{fn}.md").write_text(note(c, peers))
        idx.append({"title": fn, "cik": c["cik"], "ticker": c["ticker"], "sector": c["sector"], "profile": c["profile"]["profile"], "as_of": c["as_of"],
                    "fiscal_year": c["metrics"]["fiscal_year"], "source": c["source"]["source"], "cases": [r["case"] for r in c["cases"]],
                    "metrics": {k: v["value"] for k, v in c["metrics"]["metrics"].items() if v["status"] == "OK"},
                    "checks_vs_bot3": [{"case": r["case"], "fy": r["latest_fy_in_table"], "bot3": {"revenue": r["bot3_revenue"], "net_income": r["bot3_net_income"], "ocf": r["bot3_ocf"]}}
                                       for r in c["cases"]]})
    INDEX.write_text(json.dumps({"version": "fb68-companies-1", "companies": len(idx), "peer_medians": peers, "rows": idx}, indent=1, default=str) + "\n")
    return {"written": len(idx), "dir": str(OUT.relative_to(ROOT))}
