"""
BOT 1's FB70 ideas (contract FD-70, state/fb70/handoff.json): FB71's review and verdict per idea (Phase 15, and the
reasoning, alternatives and debate FD-70 asks BOT 2 for: "answer with a verdict per idea (keep / reject / needs data)").

For each idea with status TO BOT 2:
  1. intake: the contract's required fields, BOT 1's own evidence and point-in-time checks, every VERIFIED item sourced
     and available before the idea's cutoff, the newest annual report no older than FRESH_MONTHS;
  2. independent re-check: each verified financial fact against FB71's panel (S&P 500 members, first-filed 10-K values)
     and each 12-month return against PROJECT TITAN's ret_252 (a few days apart, so a wide tolerance);
  3. artifacts FB71 knows: a utility capex concept that holds only part of construction spending, a "revenue acceleration"
     that is a recovery from a collapse (base effect), margins of a company whose revenue is too small to carry them,
     dilution that comes with an acquisition;
  4. what FB71 has measured about the detector's mechanism (registered tests, falsified hypotheses, the owner's ledger);
  5. a verdict: KEEP (worth BOT 3's or further research; never a recommendation), NEEDS DATA (names the data), or REJECT
     (names the defect). Verdicts are registry events; the reply goes to BOT 1 through coordination.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from . import evidence as E
from . import memory as MEM
from . import policy

ROOT = Path(__file__).resolve().parents[2]
FRESH_MONTHS = 15
PANEL_FIELD = {"revenue": "revenue", "net_income": "net_income", "assets": "assets", "capex": "capex", "ocf": "ocf", "shares_wad": "shares_diluted",
               "cogs": "cost_of_revenue", "gross_profit": "gross_profit", "liabilities": "liabilities"}

# what FB71 knows about each detector's mechanism (from its own registered tests and memory)
DETECTOR = {
    "A02": {"basis": "MEASURED by FB71: registered tests T3 and T8 (low accruals, i.e. cash ahead of earnings, preceded better next-year earnings changes)",
            "link": "H71-0005", "default": "KEEP"},
    "A03": {"basis": "MEASURED by FB71: registered tests T3 and T8 (high accruals preceded weaker next-year earnings changes)", "link": "H71-0005", "default": "KEEP"},
    "A07": {"basis": "FB71 memory: H71-0001 FALSIFIED (registered test T7): margin recoveries after a bad year were no larger than mean reversion",
            "link": "H71-0001", "default": "NEEDS DATA", "need": "segment margins, one-off items and peers' margins the same year (is the change structural or a reversion?)"},
    "A01": {"basis": "FB71: H71-0007 EVIDENCE INCOMPLETE (no credible pre-event expectations); registered test T6 found strong reporters that fell had compressed multiples",
            "link": "H71-0007", "default": "NEEDS DATA", "need": "dated expectations or guidance (BOT 1's FB57 covers three companies) and organic vs acquired growth (10-Q, segments)"},
    "A06": {"basis": "prior art, not measured by FB71: net share issuance precedes weaker returns (Pontiff and Woodgate 2008); FB71's registered test T5 found no return-on-assets drag for heavy acquirers",
            "link": "H71-0004", "default": "KEEP"},
    "A04": {"basis": "FB71: registered tests T4 and T9 (capex is the suppliers' revenue; slowdowns hit suppliers) concern the suppliers, not the spender's own returns",
            "link": "H71-0003", "default": "NEEDS DATA", "need": "what the capex buys and its expected return (capex plans, 8-K and earnings calls: not in an allowed structured source)"},
    "A18": {"basis": "no FB71 measurement", "default": "NEEDS DATA", "need": "segment revenue and margins (mostly NOT IN XBRL companyfacts)"},
    "A09": {"basis": "no FB71 measurement", "default": "NEEDS DATA", "need": "the cause of the divergence: segments, a one-off, or a different business mix inside the industry"},
    "A05": {"basis": "no FB71 measurement", "default": "NEEDS DATA", "need": "valuation history and the company's credit spread before and after the deleveraging"},
}


def load() -> dict:
    p = ROOT / "state" / "fb70" / "handoff.json"
    policy.guard("read", str(p))
    if not p.exists():
        return {}
    h = json.loads(p.read_text())
    rows = [json.loads(l) for l in (ROOT / "state" / "fb70" / "registry.jsonl").read_text().splitlines() if l.strip()]
    ideas, status = {}, {}
    for r in rows:
        b = r["body"]
        if "observation" in b:
            ideas[b["idea_id"]] = {**b, "_recorded_at": r.get("recorded_at")}
        elif b.get("kind") == "status":
            status[b["idea_id"]] = {**b, "_recorded_at": r.get("recorded_at")}
    for k, s in status.items():
        if k in ideas:
            ideas[k] = {**ideas[k], "status": s["status"], "status_why": s.get("why"), "_recorded_at": max(ideas[k]["_recorded_at"] or "", s["_recorded_at"] or "")}
    return {"handoff": h, "ideas": ideas}


def _months(a: str, b: str) -> int:
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def intake(idea: dict, contract: dict) -> list:
    why = [f"missing field '{f}'" for f in contract.get("required_fields", []) if idea.get(f) in (None, "", [])]
    if not (idea.get("evidence_check") or {}).get("ok"):
        why.append("BOT 1's own evidence check did not pass")
    if not (idea.get("point_in_time_eligibility") or {}).get("ok"):
        why.append("not point-in-time eligible")
    for e in idea.get("available_source_evidence", []):
        if e["class"].startswith("VERIFIED") and (not e.get("source") or not e.get("available_at") or e["available_at"][:10] > idea["cutoff"][:10] and not e.get("same_day_ok")):
            why.append(f"verified item without a source or available after the cutoff: {e['claim']}")
    nf = (idea.get("source_freshness") or {}).get("newest_annual_report_filed")
    if nf and _months(nf, idea["cutoff"]) > FRESH_MONTHS:
        why.append(f"stale: newest annual report filed {nf}, {_months(nf, idea['cutoff'])} months before the cutoff")
    return why


def recheck(idea: dict) -> dict:
    """Each verified fact against FB71's panel; each 12-month return against PROJECT TITAN."""
    out = {"agree": [], "disagree": [], "not_checked": 0}
    try:
        cik = int(idea.get("subject_id"))
    except (TypeError, ValueError):
        cik = None
    c = E.company(cik) if cik else None
    stats = (E.stock_stats() or {}).get("stats", {})
    for e in idea.get("available_source_evidence", []):
        if e["class"] == "VERIFIED FINANCIAL FACT" and c:
            m = re.match(r"(\w+) for the fiscal year ended (\d{4}-\d{2}-\d{2})", e["claim"])
            f = PANEL_FIELD.get(m.group(1)) if m else None
            x = E.fact(c, m.group(2), f) if f else None
            if not x or x.get("v") in (None, 0) or e.get("value") in (None, 0):
                out["not_checked"] += 1
                continue
            ok = abs(e["value"] / x["v"] - 1) < 0.005 or (x.get("lv") and abs(e["value"] / x["lv"] - 1) < 0.005)
            (out["agree"] if ok else out["disagree"]).append(f"{e['claim']}: BOT 1 {e['value']:,.0f} vs panel {x['v']:,.0f} ({x['c']}, {x['a']})")
        elif e["class"] == "VERIFIED MARKET OBSERVATION" and "12-month total return" in e["claim"]:
            s = stats.get(idea.get("symbol") or "")
            if s and s.get("ret_252") is not None and e.get("value") is not None:
                import math
                d = abs(math.log1p(s["ret_252"]) - math.log1p(e["value"])) if e["value"] > -1 and s["ret_252"] > -1 else 9
                txt = f"12-month return: BOT 1 {e['value']:+.1%} to {e['claim'][-10:]} vs PROJECT TITAN {s['ret_252']:+.1%} to {s['as_of']}"
                if d <= 0.15:
                    out["agree"].append(txt)
                elif d <= 0.30:  # the two windows differ by a few days at each end: not a contradiction, not a confirmation
                    out.setdefault("unconfirmed", []).append(txt + " (windows differ by a few days at both ends)")
                else:
                    out["disagree"].append(txt)
            else:
                out["not_checked"] += 1
        elif e["class"].startswith("VERIFIED"):
            out["not_checked"] += 1
    return out


def artifacts(idea: dict) -> list:
    out = []
    det, mt = idea["detector"], idea.get("metrics") or {}
    rg = mt.get("rev_growth") or []
    if det == "A01" and len(rg) == 2 and rg[1] is not None and rg[1] <= -0.30:
        out.append(f"base effect: revenue growth went from {rg[1]:+.0%} to {rg[0]:+.0%}, a recovery from a collapse rather than an acceleration")
    rev = [e["value"] for e in idea.get("available_source_evidence", []) if e["class"] == "VERIFIED FINANCIAL FACT" and e["claim"].startswith("revenue for")]
    nm = mt.get("net_margin") or []
    if det == "A07" and rev and max(rev) < 2e8 and nm and nm[-1] is not None and nm[-1] < -1:
        out.append(f"margins are not meaningful: revenue at most ${max(rev) / 1e6:,.0f}m and a net margin of {nm[-1]:.0%} the year before (a pre-revenue-style company is read by runway, burn and dilution)")
    if det in ("A02", "A03", "A07", "A09"):
        # one-off items in either compared year (added after FB71's forensic check of SOLV and EW): a gain in the base year or the
        # latest year moves earnings against cash without any accrual reversing
        try:
            c = E.company(int(idea.get("subject_id")))
        except (TypeError, ValueError):
            c = None
        nf = idea.get("newest_input_fiscal_year")
        if c and nf:
            cands = [(e, E.abnormal_oneoff(c, e)) for e in (nf, E.prior_end(c, nf)) if e]
            cands = [(e, o) for e, o in cands if o.get("largest_share_of_assets") is not None and o["largest_share_of_assets"] >= 0.02]
            if cands:
                e, o = max(cands, key=lambda x: x[1]["largest_share_of_assets"])
                k = "operating_residual" if abs(o.get("operating_residual") or 0) >= abs(o.get("below_the_line") or 0) else "below_the_line"
                out.append(f"one-off item in fiscal {e[:4]}: {'an operating item outside gross profit, SG&A and R&D' if k == 'operating_residual' else 'an item below continuing pre-tax income'} "
                           f"of ${o[k] / 1e9:+,.2f}bn beyond its usual level ({abs(o[k]) / o['assets']:.0%} of assets): " + ("earnings and cash part for a non-recurring reason, not an accrual reversing" if det in ("A02", "A03") else "the margin or the divergence reflects a non-recurring item"))
    if det in ("A02", "A04"):
        # only the two fiscal years the detector compares matter (corrected after BOT 1's rebuttal on D70-0052: a fallback
        # concept in an older year that is not compared is no artifact)
        cap = sorted(((e["claim"][-10:], e.get("source") or "") for e in idea.get("available_source_evidence", []) if e["claim"].startswith("capex for")), reverse=True)[:2]
        bad = [end for end, src in cap if "PaymentsToAcquireProductiveAssets" in src]
        if bad:
            out.append(f"capex for {', '.join(bad)} (a compared year) from the fallback concept PaymentsToAcquireProductiveAssets, which can hold only part of construction spending")
    return out


def series(idea: dict, field: str) -> dict:
    """BOT 1's own verified values of one field, by fiscal year end."""
    out = {}
    for e in idea.get("available_source_evidence", []):
        if e["class"] == "VERIFIED FINANCIAL FACT" and e["claim"].startswith(field + " for the fiscal year ended") and e.get("value") is not None:
            out[e["claim"][-10:]] = e["value"]
    return dict(sorted(out.items()))


def _assets_jump(idea: dict):
    """Assets growth of at least 25% in the newest year or the year before (BOT 1's metric, its evidence, or FB71's panel)."""
    best = None
    g = (idea.get("metrics") or {}).get("assets_growth")
    if g is not None and g >= 0.25:
        best = (g, (idea.get("newest_input_fiscal_year") or "")[:4], "BOT 1's metrics")
    a = list(series(idea, "assets").items())
    for (e0, v0), (e1, v1) in zip(a, a[1:]):
        if v0 and v1 / v0 - 1 >= 0.25 and (not best or v1 / v0 - 1 > best[0]):
            best = (v1 / v0 - 1, e1[:4], "BOT 1's verified assets")
    try:
        c = E.company(int(idea.get("subject_id")))
    except (TypeError, ValueError):
        c = None
    if c and idea.get("newest_input_fiscal_year"):
        for e in (idea["newest_input_fiscal_year"], E.prior_end(c, idea["newest_input_fiscal_year"])):
            gg = E.growth(c, e, "assets")[0] if e else None
            if gg is not None and gg >= 0.25 and (not best or gg > best[0]):
                best = (gg, e[:4], "FB71 panel")
    return best


def acquisition_driven(idea: dict) -> str | None:
    """An acquisition shows as a jump in assets paid for either with new shares or with cash spent on acquisitions;
    an asset jump alone (a lender's loan book, a cash raise) is not called an acquisition."""
    try:
        c = E.company(int(idea.get("subject_id")))
    except (TypeError, ValueError):
        c = None
    j = _assets_jump(idea)
    if j:
        yr = j[1]
        sh = series(idea, "shares_wad")
        ks = [k for k in sh if k[:4] in (yr, str(int(yr) + 1))]
        paid = []
        for k in ks:
            prev = [x for x in sh if x < k]
            if prev and sh[prev[-1]] and sh[k] / sh[prev[-1]] - 1 >= 0.15:
                paid.append(f"diluted shares {sh[k] / sh[prev[-1]] - 1:+.0%} in fiscal {k[:4]}")
        if c:
            e = next((x for x in E.ends(c) if x.startswith(yr)), None)
            a, o = (E.val(c, e, "acquisitions"), E.val(c, e, "ocf")) if e else (None, None)
            if a and o and o > 0 and a / o > 0.5:
                paid.append(f"acquisitions {a / o:.0%} of operating cash flow in fiscal {yr}")
            gs = E.growth(c, e, "shares_diluted")[0] if e else None
            if gs is not None and gs >= 0.15 and not paid:
                paid.append(f"diluted shares {gs:+.0%} in fiscal {yr} (FB71 panel)")
        if paid:
            return f"total assets grew {j[0]:+.0%} in fiscal {j[1]} ({j[2]}) with {'; '.join(paid)}: most likely an acquisition"
    if c is None:
        return None
    nf = idea.get("newest_input_fiscal_year")
    if c and nf:
        a, o = E.val(c, nf, "acquisitions"), E.val(c, nf, "ocf")
        if a and o and o > 0 and a / o > 0.5:
            return f"acquisitions were {a / o:.0%} of operating cash flow in fiscal {nf[:4]} (FB71 panel)"
    return None


def recent_listing(idea: dict) -> str | None:
    of = ((idea.get("identity") or {}).get("operating_from") or "0000")[:10]
    if of[:4].isdigit() and int(of[:4]) > 1900 and _months(of, idea["cutoff"]) <= 36:
        return f"listed or formed on {of}: weighted-average shares jump with the listing (IPO conversion or a new entity), not a dilution decision"
    return None


def in_t3_universe(idea: dict) -> bool:
    try:
        c = E.company(int(idea.get("subject_id")))
    except (TypeError, ValueError):
        return False
    return bool(c and E.nonfinancial(c))


def prior_fb71(idea: dict) -> list:
    tk = idea.get("symbol")
    return [f"{r['id']}: {str(r['conclusion'])[:160]}" for r in MEM.load_all() if tk and re.search(rf"\b{re.escape(tk)}\b", r["question"])]


def review(idea: dict, contract: dict, reg) -> dict:
    det_k = idea["detector"]
    det = DETECTOR.get(det_k, {"basis": "no FB71 knowledge of this detector", "default": "NEEDS DATA", "need": "a mechanism FB71 can test"})
    bad = intake(idea, contract)
    rc = recheck(idea)
    art = artifacts(idea)
    notes = []
    verdict, why = None, None
    if det_k == "A06":
        rl = recent_listing(idea)
        if rl:
            art.append(rl)
    if det_k in ("A01", "A06") and not art:
        acq = acquisition_driven(idea)
        if acq and det_k == "A01":
            art.append(f"acquired, not organic: {acq}")
        elif acq:
            verdict, why = "NEEDS DATA", f"{acq}; whether the new shares paid for more value per share (per-share accretion, the deal's terms in the 8-K) decides it; FB71's T5 found no return-on-assets drag for heavy acquirers"
    if det_k == "A06" and not art and not verdict and ("REIT" in idea["company_or_market"].upper() or (E.company(int(idea["subject_id"])) or {}).get("sector") == "Real Estate"):
        verdict, why = "NEEDS DATA", "a REIT funds property purchases by issuing shares: funds from operations per share, not the share count, decides it (see D10)"
    if det_k in ("A02", "A03") and not art and not verdict:
        ni = series(idea, "net_income")
        cx = list(series(idea, "capex").values())
        if det_k == "A02" and ni and list(ni.values())[-1] < 0:
            verdict, why = "NEEDS DATA", "operating cash flow above a loss usually reflects stock-based pay added back and working capital, not cash conversion; T3 measured larger companies, most of them reporting a profit"
        elif det_k == "A02" and len(cx) >= 2 and cx[-2] and cx[-1] / cx[-2] - 1 <= -0.30:
            verdict, why = "NEEDS DATA", f"capex fell {cx[-1] / cx[-2] - 1:+.0%}: free cash flow rose from a capex cut, which is not the accrual mechanism"
        elif not in_t3_universe(idea):
            verdict, why = "NEEDS DATA", "outside the universe T3 and T8 measured (S&P 500 non-financial companies): the measured effect does not transfer automatically"
    if bad or rc["disagree"] or art:
        verdict = "REJECT"
        why = "; ".join(bad + [f"independent re-check disagrees: {d}" for d in rc["disagree"]] + art)
    elif not verdict:
        if det["default"] == "KEEP":
            verdict, why = "KEEP", det["basis"]
        else:
            verdict, why = "NEEDS DATA", f"{det.get('need')}; {det['basis']}"
    mem = MEM.recall(idea["observation"] + " " + idea.get("economic_mechanism", ""), None, reg)
    dead = [m for m in mem["owner_ledger_check"] if m["status"] == "dead"]
    return {"idea_id": idea["idea_id"], "detector": det_k, "detector_name": idea["detector_name"], "company_or_market": idea["company_or_market"], "symbol": idea.get("symbol"),
            "observation": idea["observation"], "verdict": verdict, "why": why, "fb71_basis": det["basis"], "linked_hypothesis": det.get("link"),
            "intake_problems": bad, "recheck": rc, "artifacts": art, "alternatives": list(idea.get("reasons_the_hypothesis_could_be_wrong") or []),
            "earlier_fb71_work": prior_fb71(idea), "owner_ledger_dead_matches": [f"{m['id']}: {m['idea']}" for m in dead][:3],
            "evidence_classes": (idea.get("evidence_check") or {}).get("counts"), "notes": notes}


def priority(v: dict, idea: dict) -> dict:
    """Which surviving ideas deserve research first: novelty, economic plausibility, evidence quality and testability, 1-3 each.
    A rejected idea gets no priority: an interesting idea is not kept alive for being interesting."""
    if v["verdict"] == "REJECT":
        return {"total": 0, "why": "rejected"}
    from . import ideas as I
    org = I.originality(idea["observation"] + " " + idea.get("economic_mechanism", ""))
    nov = 1 if org["ledger_matches"] or org["fb71_matches"] else (2 if org["vault_matches"] else 3)
    basis = v["fb71_basis"]
    w = v["why"].lower()
    off = any(x in w for x in ("outside the universe", "above a loss", "capex cut"))
    pla = 3 if basis.startswith("MEASURED") and not off else (2 if basis.startswith(("prior art", "FB71", "MEASURED")) else 1)
    rc = v["recheck"]
    agree = len(rc["agree"]) if isinstance(rc["agree"], list) else rc["agree"]
    evq = 3 if agree >= 3 and not rc.get("unconfirmed") else (2 if agree >= 1 else 1)
    tst = 1 if any(x in w for x in ("not in", "segment", "expectations", "guidance", "8-k", "valuation history", "credit spread", "what the capex buys", "the cause of")) \
        else (2 if "outside the universe" in w else 3)
    return {"novelty": nov, "plausibility": pla, "evidence_quality": evq, "testability": tst, "total": nov + pla + evq + tst,
            "why": f"originality: {org['verdict']}; basis: {basis[:60]}; {agree} figures re-checked"}


def review_family(det: str, reg) -> dict:
    d = load()
    if not d:
        return {"detector": det, "reviews": []}
    ids = set(d["handoff"].get("to_bot2", []))
    ideas = [i for k, i in sorted(d["ideas"].items()) if k in ids and i["detector"] == det and i.get("status") == "TO BOT 2"]
    reviews = [review(i, d["handoff"]["contract"], reg) for i in ideas]
    for v, i in zip(reviews, ideas):
        v["priority"] = priority(v, i)
    return {"detector": det, "handoff_generated": d["handoff"]["generated"], "reviews": reviews}


def families(reg=None) -> dict:
    """Detector families with ideas TO BOT 2. With a registry, 'pending' counts ideas without an FB71 verdict or changed by
    BOT 1 since FB71's last verdict on them: a family with nothing pending is not reviewed again."""
    d = load()
    if not d:
        return {}
    last = {}
    if reg is not None:
        for e in reg.of_type("BOT1_VERDICT"):
            last[e["key"]] = e["at"]
    ids = set(d["handoff"].get("to_bot2", []))
    out = {}
    for k, i in d["ideas"].items():
        if k in ids and i.get("status") == "TO BOT 2":
            f = out.setdefault(i["detector"], {"name": i["detector_name"], "ideas": 0, "pending": 0})
            f["ideas"] += 1
            if k not in last or (i.get("_recorded_at") or "") > last[k]:
                f["pending"] += 1
    return {"generated": d["handoff"]["generated"], "families": out}


def summary(reg) -> dict:
    vs = [e["data"] for e in reg.of_type("BOT1_VERDICT")]
    latest = {}
    for v in vs:
        latest[v["idea_id"]] = v
    d = load()
    current = set((d.get("handoff") or {}).get("to_bot2", []))
    withdrawn = {k: {"idea_id": k, "fb71_verdict": v["verdict"], "bot1_status": d["ideas"].get(k, {}).get("status"), "bot1_why": d["ideas"].get(k, {}).get("status_why")}
                 for k, v in latest.items() if current and k not in current}
    latest = {k: v for k, v in latest.items() if not current or k in current}
    for k, v in latest.items():  # verdicts recorded before priorities existed get theirs computed from the same record
        if not v.get("priority") and k in d.get("ideas", {}):
            v = {**v, "recheck": {"agree": v.get("recheck", {}).get("agree", 0), "unconfirmed": v.get("recheck", {}).get("unconfirmed")}}
            latest[k] = {**latest[k], "priority": priority(v, d["ideas"][k])}
    from collections import Counter
    return {"ideas_reviewed": len(latest), "by_verdict": dict(Counter(v["verdict"] for v in latest.values())),
            "by_detector": {d: dict(Counter(v["verdict"] for v in latest.values() if v["detector"] == d)) for d in sorted({v["detector"] for v in latest.values()})},
            "priority_order": [f"{v['idea_id']} {v.get('symbol')} ({v['verdict']}, {v.get('priority', {}).get('total')})" for v in
                               sorted(latest.values(), key=lambda v: -(v.get("priority") or {}).get("total", 0)) if (v.get("priority") or {}).get("total")][:12],
            "reviewed_on": date.today().isoformat(), "handoff_generated": (d.get("handoff") or {}).get("generated"),
            "withdrawn_by_bot1_since_review": list(withdrawn.values()), "verdicts": list(latest.values())}
