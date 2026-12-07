"""
The cognitive research laboratory (FB71.1): ten perspectives, each with its own METHOD (what it computes and from which
source), not just a name. On a question about one company, each perspective states a stance (SUPPORTS / OPPOSES /
UNCERTAIN), the evidence behind it and the question it cannot answer. The skeptical scientist then audits every other
perspective's claim (evidence count, sample size, data flags). Disagreements and unresolved questions are recorded, never
averaged away.

Label, always shown: ten deterministic functions written by one author over the same data. They differ in method, not in
independence: agreement among them is NOT independent validation.

The question every perspective answers: "Is this company's latest-year earnings strength (or weakness) a guide to next year?"

    python -m tools.fb71 lab TICKER
"""
from __future__ import annotations

import json
from pathlib import Path

from . import evidence as E
from . import frameworks as F

ROOT = Path(__file__).resolve().parents[2]
LABEL = "ten deterministic perspectives by one author over the same data: different methods, not independent validation"
QUESTION = "Is the latest fiscal year's earnings change a guide to next year's?"


def _st(sup, opp):
    return "SUPPORTS" if sup and not opp else ("OPPOSES" if opp and not sup else "UNCERTAIN")


def fundamental_investor(c, end):
    """Method: return on assets, margins and cash conversion against the company's own ten-year record."""
    bq = F.apply("business_quality", c, end)
    gn, evn = E.growth(c, end, "net_income")
    go, evo = E.growth(c, end, "ocf")
    agree = gn is not None and go is not None and (gn > 0) == (go > 0)
    claim = f"net income {F._pct(gn)} and operating cash flow {F._pct(go)} in fiscal {end[:4]}: " + ("they move together" if agree else "they disagree")
    return {"method": "own ten-year record: margins, return on assets, cash conversion (10-K)", "stance": _st(agree, not agree), "claim": claim,
            "evidence": evn + evo + bq["evidence"][:2], "cannot_answer": "why customers pay (pricing, retention are not in XBRL)"}


def behavioral_economist(c, end):
    """Method: price reaction against reported change; expectations data where BOT 1's FB57 has it."""
    ex = F.apply("expectations", c, end)
    fg = F.apply("fear_and_greed", c, end)
    sig = fg["status"] == "SIGNAL"
    return {"method": "price against fundamentals (TITAN), BOT 1's consensus interface where it covers the company", "stance": "OPPOSES" if sig else "UNCERTAIN",
            "claim": " / ".join(fg["findings"][:2] + ex["findings"][:1]) or "no price data", "evidence": fg["evidence"][:3],
            "cannot_answer": ex["missing"][0] if ex["missing"] else "what investors expected"}


def macro_strategist(c, end):
    """Method: the sector's observed sensitivities to rates, credit and the economy (PROJECT TITAN), and the current regime."""
    rows = [r for r in (E.network().get("sensitivity") or {}).get("rows", []) if r.get("sector") == c.get("sector")]
    strong = [f"{r['factor']}: beta {r['halves'][-1]['beta']:+.3f} (t {r['halves'][-1]['t']:+.1f}, stable {r['kept']})" for r in rows if abs(r["halves"][-1]["t"]) >= 2.5]
    return {"method": "sector sensitivities to macro factors (TITAN monthly regressions)", "stance": "UNCERTAIN" if strong else "SUPPORTS",
            "claim": (f"{c.get('sector')}: " + "; ".join(strong[:3])) if strong else f"{c.get('sector')}: no strong macro sensitivity in TITAN's regressions",
            "evidence": [], "cannot_answer": "next year's rates and economy (FB71 does not forecast them)"}


def forensic_accountant(c, end):
    """Method: accruals, one-off items against the company's usual level, re-presented figures."""
    a, ni, ocf = E.val(c, end, "assets"), E.val(c, end, "net_income"), E.val(c, end, "ocf")
    acc = (ni - ocf) / a if a and ni is not None and ocf is not None else None
    oo = E.abnormal_oneoff(c, end)
    flags = []
    if acc is not None and acc > 0.05:
        flags.append(f"accruals {acc:+.1%} of assets (top-quintile territory; T3: such earnings fade)")
    if oo.get("largest_share_of_assets") and oo["largest_share_of_assets"] >= 0.02:
        flags.append(f"one-off item: operating residual ${(oo['operating_residual'] or 0) / 1e9:+.2f}bn, below the line ${(oo['below_the_line'] or 0) / 1e9:+.2f}bn")
    re_ = []
    p = E.prior_end(c, end)
    for f in ("revenue", "net_income"):
        x = E.fact(c, p, f) if p else None
        if x and x.get("lv") and x["v"] and abs(x["lv"] / x["v"] - 1) > 0.02:
            re_.append(f"{f} for {p[:4]} re-presented {x['lv'] / x['v'] - 1:+.1%}")
    return {"method": "accruals (net income - operating cash flow), one-off items, first-filed vs latest figures", "stance": "OPPOSES" if flags or re_ else "SUPPORTS",
            "claim": "; ".join(flags + re_) or (f"accruals {acc:+.1%} of assets; no one-off item; no re-presentation" if acc is not None else "insufficient lines"),
            "evidence": [E.item(c, end, "net_income"), E.item(c, end, "ocf"), E.item(c, end, "assets")], "cannot_answer": "the note text behind each item (10-K footnotes)"}


def industry_specialist(c, end):
    """Method: the company against its sub-industry's medians the same year (FB71 panel), and FB68's sector method."""
    sub = [p for p in E.companies() if p.get("sub_industry") == c.get("sub_industry") and p["cik"] != c["cik"]]
    yr = end[:4]
    def med_growth(f):
        g = [E.growth(p, e, f)[0] for p in sub for e in E.ends(p) if e[:4] == yr]
        g = [x for x in g if x is not None]
        return E.med(g) if len(g) >= 3 else None
    gr, gp = E.growth(c, end, "revenue")[0], med_growth("revenue")
    out = gr is not None and gp is not None and abs(gr - gp) > 0.15
    return {"method": "sub-industry medians the same fiscal year (FB71 panel); FB68 sector notes", "stance": "UNCERTAIN" if gp is None else ("OPPOSES" if out else "SUPPORTS"),
            "claim": f"revenue {F._pct(gr)} vs sub-industry median {F._pct(gp)} ({len(sub)} peers, {c.get('sub_industry')})" + (": an outlier, so company-specific causes dominate" if out else ""),
            "evidence": [E.item(c, end, "revenue")], "cannot_answer": "segment-level comparisons (segments are mostly not in XBRL)"}


def contrarian_investor(c, end):
    """Method: base rates. How often does a change like this one continue? (FB71's out-of-time quintile probabilities)."""
    cal = json.loads((ROOT / "state" / "fb71" / "calibration.json").read_text())["out_of_time"]
    a, ni = E.val(c, end, "assets"), E.val(c, end, "net_income")
    roa = ni / a if a and ni is not None else None
    m = cal["return on assets -> next-year return on assets lower"]
    p_ = None
    if roa is not None:
        q = sum(1 for cut in m["quintile_cuts"] if roa >= cut)  # the training period's own cut-offs
        p_ = m["quintile_probabilities"][str(q)]
    return {"method": "base rates from out-of-time company-years (calibration.json)", "stance": "OPPOSES" if p_ and p_ > 0.55 else "UNCERTAIN",
            "claim": f"return on assets {roa:.1%}: companies at this level saw it fall the next year in about {p_:.0%} of cases" if p_ else "no base rate",
            "evidence": [E.item(c, end, "net_income"), E.item(c, end, "assets")], "cannot_answer": "whether this company is the exception (that needs a specific reason)"}


def technological_futurist(c, end):
    """Method: share shifts inside the sub-industry and research intensity."""
    t = F.apply("technological_disruption", c, end)
    gain = any("gaining" in f for f in t["findings"])
    lose = any("losing" in f for f in t["findings"])
    return {"method": "five-year revenue share inside the sub-industry; R&D intensity (10-K)", "stance": "SUPPORTS" if gain else ("OPPOSES" if lose else "UNCERTAIN"),
            "claim": " / ".join(t["findings"][:2]) or "no share data", "evidence": t["evidence"], "cannot_answer": "the products' cost curves and adoption (not in XBRL)"}


def historical_researcher(c, end):
    """Method: the company's own worst years and FB71's lessons about similar situations."""
    from . import lessons as LS
    from .registry import Registry
    es = E.ends(c)
    gs = [(e, E.growth(c, e, "net_income")[0]) for e in es]
    gs = [(e, g) for e, g in gs if g is not None]
    worst = min(gs, key=lambda x: x[1]) if gs else None
    ls = LS.relevant({"kind": "mechanism", "question": f"{c['name']} earnings change accruals one-off margin"}, Registry(), 3)
    return {"method": "the company's own history (first-filed 10-Ks) and the lessons registry", "stance": "UNCERTAIN",
            "claim": (f"worst net income change on record: {F._pct(worst[1])} in fiscal {worst[0][:4]} ({len(gs)} years)" if worst else "short history")
                     + ("; lessons: " + "; ".join(x["do_differently"][:90] for x in ls) if ls else ""),
            "evidence": [], "cannot_answer": "how this cycle differs from the recorded ones"}


def systems_thinker(c, end):
    """Method: links in FB71's reasoning graph and PROJECT TITAN's documented supplier and customer links that touch the company or its sector."""
    try:
        g = json.loads((ROOT / "state" / "fb71" / "graph.json").read_text())
        ed = [e for e in g["edges"] if (c.get("sector") or "").lower() in (e["source"] + e["target"]).lower() or (c.get("sub_industry") or "").lower().split()[0] in (e["source"] + e["target"]).lower()]
    except Exception:  # noqa: BLE001
        ed = []
    return {"method": "graph links touching the sector or sub-industry, with their evidence levels", "stance": "UNCERTAIN",
            "claim": "; ".join(f"{e['source']} -> {e['target']} ({e['level']})" for e in ed[:3]) or "no graph link touches this sector yet",
            "evidence": [], "cannot_answer": "feedback loops the graph does not hold"}


PERSPECTIVES = {"fundamental investor": fundamental_investor, "behavioral economist": behavioral_economist, "macroeconomic strategist": macro_strategist,
                "forensic accountant": forensic_accountant, "industry specialist": industry_specialist, "contrarian investor": contrarian_investor,
                "technological futurist": technological_futurist, "historical researcher": historical_researcher, "systems thinker": systems_thinker}


def skeptical_scientist(views: dict) -> dict:
    """Method: audit each claim: evidence items that name a filing, data flags, base rates, and whether a stance rests on one figure."""
    audit = {}
    for k, v in views.items():
        n_ev = sum(1 for x in v["evidence"] if x and x.get("accession"))
        issues = []
        if v["stance"] != "UNCERTAIN" and n_ev == 0:
            issues.append("a stance with no figure that names its filing")
        if v["stance"] != "UNCERTAIN" and n_ev == 1:
            issues.append("a stance resting on one figure")
        if "base rate" not in v["claim"] and k == "fundamental investor":
            issues.append("no base rate: how often does agreement between earnings and cash continue?")
        audit[k] = {"filing_figures": n_ev, "issues": issues or ["none found"]}
    return {"method": "audit of evidence, sample and base rates in every other perspective's claim", "audit": audit}


def lab(ticker: str, registry=None, save: bool = True) -> dict:
    """Run the ten perspectives on one company. save=False (tests) writes nothing to state/."""
    c = E.company(ticker)
    end = E.latest_end(c)
    views = {k: f(c, end) for k, f in PERSPECTIVES.items()}
    sci = skeptical_scientist(views)
    stances = {k: v["stance"] for k, v in views.items()}
    sup = [k for k, s in stances.items() if s == "SUPPORTS"]
    opp = [k for k, s in stances.items() if s == "OPPOSES"]
    disagreements = [f"{a} ({views[a]['claim'][:90]}) vs {b} ({views[b]['claim'][:90]})" for a in sup for b in opp][:6]
    unresolved = sorted({v["cannot_answer"] for v in views.values()})
    out = {"company": ticker, "fiscal_year_end": end, "question": QUESTION, "label": LABEL, "perspectives": views, "skeptical_scientist": sci,
           "stances": stances, "disagreements": disagreements, "unresolved": unresolved,
           "reading": (f"{len(sup)} perspectives support, {len(opp)} oppose, {len(stances) - len(sup) - len(opp)} uncertain; the disagreement is kept: "
                       + ("the forensic and base-rate views say this year's change is not a guide" if "forensic accountant" in opp or "contrarian investor" in opp else "no perspective found a reason to distrust the change"))}
    if registry is not None:
        registry.append("LAB", ticker, {k: out[k] for k in ("question", "label", "stances", "disagreements", "unresolved", "reading")})
    if save:
        p = ROOT / "state" / "fb71" / "lab"
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{ticker}.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    return out
