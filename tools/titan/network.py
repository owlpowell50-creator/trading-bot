"""
network.py - Financial Brain 48.0: economic relationship intelligence.

Three kinds of edge, never mixed up:
  OBSERVED (membership)   SECTOR_MEMBER / INDUSTRY_MEMBER for every S&P 500 company, from
                          state/opportunity/universes/sp500.json (GICS sector and sub-industry, retrieved 5 Dec 2026)
  OBSERVED (documented)   SUPPLIES_TO / CUSTOMER_OF / COMPETES_WITH only where a filing or a dated report says so; each
                          edge keeps its source URL, source date, a short evidence quote, the last verification date and
                          whether the source is primary (the company's own filing) or secondary (a report quoting it)
  INFERRED (statistical)  EXPOSED_TO_COMMODITY / INTEREST_RATE_SENSITIVE / CURRENCY_EXPOSURE / CREDIT_SENSITIVE for a
                          SECTOR (not a company), from regressions of the sector fund's monthly return on the market and one
                          factor; kept only if |t| >= 2.5 with the same sign in BOTH halves (2000-2012 and 2013-2026)
                          (data/universe.csv, Yahoo). SHARED_RISK_FACTOR joins sectors with the same measured exposure.

Nothing here infers a company's revenue exposure from a sector link, and no customer or supplier edge is created without a
source. Graph links describe exposure, not causation: a shock trace says where to look, not what will happen.
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict

from .common import ROOT, STATE, jread, now, r, write_json

VERIFIED = "2026-12-05"
DOCUMENTED = [
    {"type": "SUPPLIES_TO", "from": "TSM", "to": "NVDA", "primary": True, "source_date": "2011-03-16",
     "source": "https://www.sec.gov/Archives/edgar/data/0001045810/000104581011000015/fy2011form10k.htm",
     "evidence": "NVIDIA 10-K: a substantial portion of its wafers are supplied by TSMC; no alternative source for most products",
     "limits": "an old filing; a 2026 secondary source quotes the current 10-K naming TSMC and Samsung as wafer foundries"},
    {"type": "SUPPLIES_TO", "from": "Samsung Electronics", "to": "NVDA", "primary": False, "source_date": "2026-08",
     "source": "https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/",
     "evidence": "secondary report quoting NVIDIA's 10-K: TSMC and Samsung produce its wafers; Samsung also supplies memory", "limits": "secondary source"},
    {"type": "SUPPLIES_TO", "from": "MU", "to": "NVDA", "primary": False, "source_date": "2026-08",
     "source": "https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/",
     "evidence": "secondary report quoting NVIDIA's annual report: SK Hynix, Micron and Samsung supply memory", "limits": "secondary source; share of Micron revenue not given"},
    {"type": "SUPPLIES_TO", "from": "SK Hynix", "to": "NVDA", "primary": False, "source_date": "2026-08",
     "source": "https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/",
     "evidence": "secondary report quoting NVIDIA's annual report: SK Hynix supplies memory", "limits": "secondary source"},
    {"type": "SUPPLIES_TO", "from": "FN", "to": "NVDA", "primary": False, "source_date": "2026-08", "materiality": "NVIDIA ~16% of Fabrinet revenue (down from 35% two years earlier)",
     "source": "https://fourweekmba.com/ai-who-supplies-nvidia-7-named-suppliers-from-tsmc-to-fabrinet/",
     "evidence": "secondary report: Hon Hai, Wistron and Fabrinet assemble, test and package NVIDIA products", "limits": "secondary source"},
    {"type": "CUSTOMER_OF", "from": "AAPL", "to": "AVGO", "primary": True, "source_date": "2023-12-14", "materiality": "about 20% of Broadcom net revenue (FY2022 and FY2023)",
     "source": "https://www.sec.gov/Archives/edgar/data/1730168/000173016823000096/avgo-20231029.htm",
     "evidence": "Broadcom 10-K FY2023: aggregate sales to Apple were approximately 20% of net revenue in FY2023 and FY2022", "limits": "share may have changed since FY2023"},
    {"type": "CUSTOMER_OF", "from": "AAPL", "to": "QCOM", "primary": True, "source_date": "2025-11", "materiality": "10% or more of Qualcomm revenues (FY2025: Apple, Samsung, Xiaomi each)",
     "source": "https://www.sec.gov/Archives/edgar/data/804328/000080432825000085/qcom-20250928.htm",
     "evidence": "Qualcomm 10-K FY2025: revenues from Apple, Samsung and Xiaomi each 10% or more of consolidated revenues", "limits": "exact share not disclosed"},
    {"type": "SUPPLIES_TO", "from": "ASML", "to": "TSM", "primary": False, "source_date": "2025-02",
     "source": "https://www.aol.com/asml-says-annual-report-export-070547882.html",
     "evidence": "Reuters on ASML's annual report: customers include TSMC, Samsung, SK Hynix, SMIC and Intel", "limits": "news report; shares not given"},
    {"type": "SUPPLIES_TO", "from": "ASML", "to": "INTC", "primary": False, "source_date": "2025-02",
     "source": "https://www.aol.com/asml-says-annual-report-export-070547882.html", "evidence": "Reuters: ASML customers include Intel", "limits": "news report"},
    {"type": "COMPETES_WITH", "from": "NVDA", "to": "AMD", "primary": True, "source_date": "2024-02-21",
     "source": "https://www.sec.gov/Archives/edgar/data/1045810/000104581024000029/nvda-20240128.htm",
     "evidence": "NVIDIA 10-K FY2024 lists AMD among current competitors in GPUs and accelerated computing", "limits": "competition, not a revenue link"},
    {"type": "COMPETES_WITH", "from": "NVDA", "to": "INTC", "primary": True, "source_date": "2018-02-28",
     "source": "https://www.sec.gov/Archives/edgar/data/0001045810/000104581018000010/nvda-2018x10k.htm",
     "evidence": "NVIDIA 10-K FY2018 lists Intel among current competitors", "limits": "older filing"},
]
SECTOR_FUND = {"Information Technology": "FSPTX", "Semiconductors": "FSELX", "Energy": "VGENX", "Health Care": "VGHCX", "Financials": "FSRBX",
               "Utilities": "FSUTX", "Consumer Discretionary": "FSCPX", "Consumer Staples": "FDFAX", "Materials": "FSDPX", "Real Estate": "VGSIX"}
FACTORS = {"oil": ("CL=F", "EXPOSED_TO_COMMODITY", "ret"), "gold": ("GC=F", "EXPOSED_TO_COMMODITY", "ret"), "US dollar": ("DX-Y.NYB", "CURRENCY_EXPOSURE", "ret"),
           "10-year yield": ("^TNX", "INTEREST_RATE_SENSITIVE", "diff"), "credit (high yield minus Treasuries)": (("VWEHX", "VFITX"), "CREDIT_SENSITIVE", "spread")}
MARKET = "VFINX"
HALVES = (("2000-01", "2012-12"), ("2013-01", "2026-11"))
MECHANISM = {"SUPPLIES_TO": "a demand change at the customer reaches the supplier through orders, revenue and utilization",
             "CUSTOMER_OF": "the supplier's revenue depends on this customer's volumes and pricing power",
             "COMPETES_WITH": "share, pricing and margins move against each other; a sector-wide demand shock can hit both",
             "INDUSTRY_MEMBER": "companies in the same sub-industry share the end demand and the capital-spending cycle",
             "SECTOR_MEMBER": "sector-wide factors (rates, commodities, regulation) apply to the member",
             "EXPOSED_TO_COMMODITY": "input costs or selling prices move with the commodity", "INTEREST_RATE_SENSITIVE": "discount rates and financing costs move with yields",
             "CURRENCY_EXPOSURE": "foreign earnings translate at a different dollar value", "CREDIT_SENSITIVE": "financing and customers' credit move with credit spreads",
             "CO_MOVES_WITH": "historically moves with the shocked sector beyond what the market explains (statistical)"}


# ------------------------------------------------------------------------------------------------ data
def monthly(symbols):
    """{symbol: {YYYY-MM: last adjclose (close for indices/futures)}} from data/universe.csv and history.csv."""
    out = defaultdict(dict)
    for f in ("universe.csv", "history.csv"):
        p = ROOT / "data" / f
        if not p.exists():
            continue
        with p.open() as fh:
            for row in csv.DictReader(fh):
                if row["symbol"] in symbols:
                    v = row.get("adjclose") or row.get("close")
                    try:
                        out[row["symbol"]][row["date"][:7]] = float(v)
                    except (TypeError, ValueError):
                        pass
    return out


def _series(m, sym, how):
    if isinstance(sym, tuple):
        a, b = _series(m, sym[0], "ret"), _series(m, sym[1], "ret")
        return {k: a[k] - b[k] for k in a if k in b}
    s = m.get(sym, {})
    ks = sorted(s)
    if how == "diff":
        return {k: s[k] - s[j] for j, k in zip(ks, ks[1:])}
    return {k: s[k] / s[j] - 1 for j, k in zip(ks, ks[1:]) if s[j]}


def ols(y, xs):
    """y = a + b.x ; returns (coefs, t-stats) with an intercept. Pure Python (normal equations, Gauss-Jordan)."""
    n, k = len(y), len(xs) + 1
    X = [[1.0] + [x[i] for x in xs] for i in range(n)]
    A = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(k)] for a in range(k)]
    v = [sum(X[i][a] * y[i] for i in range(n)) for a in range(k)]
    M = [row[:] + [v[i]] + [1.0 if j == i else 0.0 for j in range(k)] for i, row in enumerate(A)]
    for c in range(k):
        p = max(range(c, k), key=lambda i_: abs(M[i_][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        if abs(piv) < 1e-15:
            return None, None
        M[c] = [x / piv for x in M[c]]
        for i_ in range(k):
            if i_ != c:
                f = M[i_][c]
                M[i_] = [a - f * b for a, b in zip(M[i_], M[c])]
    beta = [M[i_][k] for i_ in range(k)]
    inv = [M[i_][k + 1:] for i_ in range(k)]
    res = [y[i] - sum(beta[j] * X[i][j] for j in range(k)) for i in range(n)]
    s2 = sum(e * e for e in res) / (n - k)
    se = [math.sqrt(max(s2 * inv[j][j], 1e-30)) for j in range(k)]
    return beta, [b / s for b, s in zip(beta, se)]


def sensitivities(min_t=2.5):
    syms = {MARKET} | set(SECTOR_FUND.values()) | {s for f in FACTORS.values() for s in (f[0] if isinstance(f[0], tuple) else (f[0],))}
    m = monthly(syms)
    mkt = _series(m, MARKET, "ret")
    rows, edges = [], []
    for sector, fund in SECTOR_FUND.items():
        y_all = _series(m, fund, "ret")
        for fname, (fsym, etype, how) in FACTORS.items():
            x_all = _series(m, fsym, how)
            per = []
            for a, b in HALVES:
                ks = [k for k in sorted(y_all) if a <= k <= b and k in x_all and k in mkt]
                if len(ks) < 60:
                    per.append(None)
                    continue
                beta, t = ols([y_all[k] for k in ks], [[mkt[k] for k in ks], [x_all[k] for k in ks]])
                per.append({"window": f"{ks[0]}..{ks[-1]}", "months": len(ks), "beta": r(beta[2], 4), "t": r(t[2], 2)} if beta else None)
            ok = all(p and abs(p["t"]) >= min_t for p in per) and len({p["beta"] > 0 for p in per}) == 1
            row = {"sector": sector, "proxy": fund, "factor": fname, "type": etype, "halves": per, "kept": ok}
            rows.append(row)
            if ok:
                edges.append({"type": etype, "from": sector, "to": fname, "observed": False, "kind": "inferred (statistical, sector level)",
                              "sign": "+" if per[0]["beta"] > 0 else "-", "evidence": f"{fund} monthly return on {MARKET} and {fname}: beta {per[0]['beta']} (t {per[0]['t']}) "
                              f"in {per[0]['window']}, {per[1]['beta']} (t {per[1]['t']}) in {per[1]['window']}",
                              "source": "data/universe.csv (Yahoo monthly adjusted closes)", "source_date": per[1]["window"].split("..")[1], "last_verified": VERIFIED,
                              "limits": "a sector fund, not every company in the sector; association, not causation"})
    shared = []
    by_factor = defaultdict(list)
    for e in edges:
        by_factor[(e["to"], e["sign"])].append(e["from"])
    for (f, sign), secs in by_factor.items():
        for i, a in enumerate(secs):
            for b in secs[i + 1:]:
                shared.append({"type": "SHARED_RISK_FACTOR", "from": a, "to": b, "factor": f, "sign": sign, "observed": False,
                               "kind": "inferred (both sectors measured with the same sign)", "source": "derived from the sensitivity edges", "last_verified": VERIFIED})
    return {"rows": rows, "edges": edges, "shared": shared}


def co_movement(shock_sector="Semiconductors", min_t=2.5):
    """Which sectors moved with the shocked sector's fund beyond the market, in both halves (statistical)."""
    syms = {MARKET} | set(SECTOR_FUND.values())
    m = monthly(syms)
    mkt = _series(m, MARKET, "ret")
    x_all = _series(m, SECTOR_FUND[shock_sector], "ret")
    out = []
    for sector, fund in SECTOR_FUND.items():
        if sector == shock_sector:
            continue
        y_all = _series(m, fund, "ret")
        per = []
        for a, b in HALVES:
            ks = [k for k in sorted(y_all) if a <= k <= b and k in x_all and k in mkt]
            beta, t = ols([y_all[k] for k in ks], [[mkt[k] for k in ks], [x_all[k] - mkt[k] for k in ks]]) if len(ks) >= 60 else (None, None)
            per.append({"beta": r(beta[2], 3), "t": r(t[2], 2), "months": len(ks)} if beta else None)
        kept = all(p and abs(p["t"]) >= min_t for p in per) and len({p["beta"] > 0 for p in per}) == 1
        out.append({"sector": sector, "proxy": fund, "halves": per, "kept": kept})
    return out


# ------------------------------------------------------------------------------------------------ graph
def build(save=False):
    u = jread(ROOT / "state" / "opportunity" / "universes" / "sp500.json")
    members = u.get("members", [])
    nodes, edges = {}, []
    for m_ in members:
        nodes[m_["symbol"]] = {"kind": "company", "name": m_.get("name"), "sector": m_.get("sector"), "sub_industry": m_.get("sub_industry"), "cik": m_.get("cik")}
        edges.append({"type": "SECTOR_MEMBER", "from": m_["symbol"], "to": m_.get("sector"), "observed": True, "kind": "observed (index membership)",
                      "source": u.get("source", "S&P 500 list"), "source_date": str(u.get("retrieved", ""))[:10], "last_verified": str(u.get("retrieved", ""))[:10]})
        edges.append({"type": "INDUSTRY_MEMBER", "from": m_["symbol"], "to": m_.get("sub_industry"), "observed": True, "kind": "observed (GICS sub-industry)",
                      "source": u.get("source", "S&P 500 list"), "source_date": str(u.get("retrieved", ""))[:10], "last_verified": str(u.get("retrieved", ""))[:10]})
    for e in DOCUMENTED:
        for n in (e["from"], e["to"]):
            nodes.setdefault(n, {"kind": "company (outside the S&P 500 list)", "name": n})
        edges.append({**e, "observed": True, "kind": "observed (" + ("company filing" if e["primary"] else "secondary report") + ")", "last_verified": VERIFIED})
    sens = sensitivities()
    for e in sens["edges"] + sens["shared"]:
        for n in (e["from"], e["to"]):
            nodes.setdefault(n, {"kind": "sector" if n in SECTOR_FUND else "factor", "name": n})
        edges.append(e)
    for s in {m_.get("sector") for m_ in members} | {m_.get("sub_industry") for m_ in members}:
        if s:
            nodes.setdefault(s, {"kind": "sector or sub-industry", "name": s})
    g = {"generated": now(), "nodes": len(nodes), "edges": len(edges),
         "by_type": {t: sum(1 for e in edges if e["type"] == t) for t in sorted({e["type"] for e in edges})},
         "observed": sum(1 for e in edges if e["observed"]), "inferred": sum(1 for e in edges if not e["observed"]),
         "documented": [e for e in edges if e["type"] in ("SUPPLIES_TO", "CUSTOMER_OF", "COMPETES_WITH")],
         "sensitivity": sens, "_nodes": nodes, "_edges": edges}
    if save:
        write_json(STATE / "network.json", {k: v for k, v in g.items() if not k.startswith("_")} | {"edges_sample": edges[:5]})
    return g


def trace(g, shock="Semiconductors", direction="down", observed=None, holdings=None):
    """Economic impact analysis of a shock to a sub-industry (or a company) through the supported edges."""
    E, N = g["_edges"], g["_nodes"]
    members = sorted({e["from"] for e in E if e["type"] in ("INDUSTRY_MEMBER",) and e["to"] == shock}) if shock not in N or N[shock]["kind"] != "company" else [shock]
    direct = [{"entity": m_, "via": "INDUSTRY_MEMBER" if m_ != shock else "the shocked company", "mechanism": MECHANISM["INDUSTRY_MEMBER"], "observed": True,
               "materiality": "end demand for the sub-industry: high for its members"} for m_ in members]
    linked = []
    mset = set(members)
    for e in g["documented"]:
        if e["to"] in mset or e["from"] in mset:
            other, rel = (e["from"], e["type"]) if e["to"] in mset else (e["to"], e["type"] + " (reverse)")
            if other in mset and e["type"] != "COMPETES_WITH":
                continue
            linked.append({"entity": other, "relation": rel, "with": e["to"] if e["to"] in mset else e["from"], "mechanism": MECHANISM[e["type"]],
                           "materiality": e.get("materiality", "not disclosed"), "source": e["source"], "source_date": e["source_date"],
                           "primary_source": e["primary"], "limits": e.get("limits")})
    two_hop = []
    up = {x["entity"] for x in linked if x["relation"] == "SUPPLIES_TO"}
    first = {x["entity"]: x["with"] for x in linked if x["relation"] == "SUPPLIES_TO"}
    for e in g["documented"]:
        if e["type"] == "SUPPLIES_TO" and e["to"] in up:
            two_hop.append({"entity": e["from"], "path": f"{e['from']} -> {e['to']} -> {first.get(e['to'], shock)}", "mechanism": "supplier of a supplier: capital spending at the "
                            "first supplier follows its customers' orders", "source": e["source"], "source_date": e["source_date"]})
    co = co_movement(shock) if shock in SECTOR_FUND else []
    sens = [e for e in g["sensitivity"]["edges"] if e["from"] == (shock if shock in SECTOR_FUND else N.get(shock, {}).get("sector"))]
    held = holdings or []
    held_hit = [h for h in held if h in mset or any(h == x["entity"] for x in linked)]
    effects = {"revenue": "members: lower unit demand and pricing; suppliers: lower orders with a lag; customers named above: lower input prices",
               "margins": "operating leverage cuts margins in a downturn (high fixed costs in fabs and equipment)",
               "cash_flow": "inventory build-ups first, then lower capital spending by foundries and memory makers",
               "investment_spending": "equipment suppliers (two hops) see capital-spending cuts last and recover last"}
    return {"shock": {"node": shock, "direction": direction, "observed_development": observed}, "directly_exposed": direct, "documented_links": linked,
            "two_hop": two_hop, "co_moving_sectors_statistical": co, "measured_factor_exposures": sens, "effects": effects,
            "materiality_note": "only disclosed revenue shares are quoted; for other links materiality is unknown, not zero",
            "uncertainty": ["graph links show exposure, not causation", "secondary sources are marked; the oldest primary source is from 2011",
                            "statistical co-movement is at fund level and can break", "companies outside the S&P 500 list (TSMC, ASML, SK Hynix) have no price data here"],
            "portfolio": {"bots' holdings": held, "directly exposed holdings": held_hit or "none"}}


def observed_development():
    """A verified development from the Brain's own records: NVIDIA's fall in Oct-Dec 2026 (FB45 record, Alpaca data) and the
    semiconductor fund's move over the same months (data/universe.csv)."""
    out = {}
    try:
        from bot.learn.core import Log
        for rec in Log(ROOT / "state" / "learn" / "technical_signals.jsonl").load():
            if rec["kind"] == "analysis" and rec["data"]["symbol"] == "NVDA":
                d = rec["data"]
                st = d["indicators"]["daily"]["trend"].get("structure", {}).get("detail", "")
                out = {"symbol": "NVDA", "as_of": d["as_of"], "close": d["reference_price"], "structure": st, "record": rec["id"],
                       "source": "state/learn/technical_signals.jsonl (Alpaca SIP daily bars, adjusted)"}
                import re
                m = re.search(r"swing highs [\d.]+ \([\d-]+\) -> ([\d.]+) \(([\d-]+)\)", st)
                hi = re.findall(r"([\d.]+) \((\d{4}-\d\d-\d\d)\)", st)
                if hi:
                    top = max(float(v) for v, _ in hi)
                    out["fall_from_recent_swing_high"] = r(d["reference_price"] / top - 1, 4)
                break
    except Exception:  # noqa: BLE001
        pass
    notes = sorted((ROOT / "Company" / "Technical").glob("NVDA 20*.md"))
    note = notes[-1] if notes else None
    if out and note:
        import re
        txt = note.read_text()
        sec = txt.split("## 2. Daily chart analysis")[-1].split("## 3.")[0]
        highs = re.findall(r"swing highs ([\d.]+) \(([\d-]+)\) -> ([\d.]+) \(([\d-]+)\)", sec)
        if highs:
            a, da, b, db = highs[0]
            top, dtop = max((float(a), da), (float(b), db))
            out.update(recent_swing_high=top, swing_high_date=dtop, fall_from_recent_swing_high=r(out["close"] / top - 1, 4),
                       source=out["source"] + f"; swing points from Company/Technical/{note.name}")
    m = monthly({"FSELX", MARKET})
    f, v = m.get("FSELX", {}), m.get(MARKET, {})
    ks = sorted(k for k in f if k >= "2026-09")
    if len(ks) >= 2:
        out["FSELX"] = {"from": ks[0], "to": ks[-1], "change": r(f[ks[-1]] / f[ks[0]] - 1, 4),
                        "market_change": r(v[ks[-1]] / v[ks[0]] - 1, 4) if ks[0] in v and ks[-1] in v else None, "source": "data/universe.csv (Yahoo)"}
    return out
