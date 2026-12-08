"""
The autonomous research loop (Phase 2): bounded, evidence-seeking, recorded.

One cycle: intake (the Brain finds questions itself) -> rank and approve -> pick the top approved item -> run the
investigation program for its kind through the 14 steps -> record it in memory and the registry -> enqueue the next
tasks it proposes -> stop when the budget, the queue or the permissions say so.

    python -m tools.fb71 run [N]        # N investigations at most (default: the policy budget)

The loop runs only when started. It places no order, calls no network and no model, and changes no other bot's files.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import agenda as AG
from . import analogy as AN
from . import evidence as E
from . import frameworks as F
from . import ideas as I
from . import mechanisms as MT
from . import memory as MEM
from . import policy
from . import redteam as RT
from . import roles as RO
from .registry import Registry

ROOT = Path(__file__).resolve().parents[2]
STEPS = ["observe", "why it matters", "retrieve existing knowledge", "identify missing evidence", "generate explanations",
         "investigate the strongest", "search for contradictory evidence", "investment implications", "confidence and uncertainty",
         "testable hypotheses", "next research task", "record", "update memory", "stop"]


def _atlas(q: str):
    try:
        from tools.fb68 import retrieve as R68
        if not hasattr(_atlas, "docs"):
            _atlas.docs = R68.corpus()
        r = R68.atlas(q, _atlas.docs, 5)
        return [n["note"] for n in r.get("notes", [])][:5]
    except Exception as e:  # noqa: BLE001
        return [f"retrieval failed: {type(e).__name__}"]


# ============================================================================================ programs (one per item kind)
def prog_contradiction(it, reg, ctx):
    check = it.get("check", "")
    out = {"explanations": [], "findings": [], "evidence": [], "contradictory": [], "missing": [], "next": [], "hypotheses": []}
    if check.startswith("K4"):
        uni = {m["symbol"]: m for m in json.loads((ROOT / "state/opportunity/universes/sp500.json").read_text())["members"]}
        rows = []
        for s in it["subjects"]:
            tk = s.split()[0]
            m = uni.get(tk)
            rows.append(f"{tk}: GICS {m['sector']} / {m['sub_industry']} (S&P 500 list, retrieved 2026-12-05)" if m else f"{tk}: not in today's S&P 500 list, no GICS source")
        out["findings"] = rows
        out["explanations"] = ["SIC codes describe a filer's registration, GICS describes how index providers classify it; both are approximations",
                               "a company's business changed after its SIC code was assigned"]
        out["conclusion"] = (f"{sum('GICS' in r for r in rows)} of {len(rows)} conflicting companies now have a GICS label from the S&P 500 list. "
                             "It is today's label, not a point-in-time one, so FB64's pre-registered strata stay; the GICS label is the better guide for analysis today.")
        out["missing"] = ["point-in-time GICS history (licensed, not in an allowed source)"]
        out["confidence"] = "MODERATE"
    elif check.startswith("K6"):
        ut, ind = [], []
        for c in E.companies():
            e = E.latest_end(c)
            if not e:
                continue
            d, evd = E.total_debt(c, e)
            eb, eve = E.ebitda(c, e)
            if d and eb and eb > 0:
                (ut if c["sector"] == "Utilities" else ind if c["sector"] == "Industrials" else []).append((d / eb, c, e))
        med_u, med_i = E.med([x[0] for x in ut]), E.med([x[0] for x in ind])
        share_u = sum(1 for x in ut if x[0] > 4) / len(ut) if ut else None
        share_i = sum(1 for x in ind if x[0] > 4) / len(ind) if ind else None
        out["findings"] = [f"latest fiscal year, debt / EBITDA: utilities median {med_u:.1f}x ({len(ut)} companies), industrials median {med_i:.1f}x ({len(ind)})",
                           f"share above 4x: utilities {share_u:.0%}, industrials {share_i:.0%}"]
        for x in sorted(ut, key=lambda x: x[0])[len(ut) // 2:len(ut) // 2 + 2]:
            out["evidence"] += [y for y in (E.total_debt(x[1], x[2])[1] + E.ebitda(x[1], x[2])[1]) if y]
        out["explanations"] = ["one leverage threshold for all sectors flags utilities by construction", "utilities' regulated cash flows support more debt"]
        out["conclusion"] = ("Confirmed with today's data: an industrial-style leverage threshold flags most utilities by construction. "
                             "Whether a utility-specific threshold would have changed any FB64 decision is a decision-rule change for BOT 3 (FB65 CH-4), not a research conclusion.")
        out["next"].append({"kind": "owner_question", "key": "handoff:utility-threshold", "question": "Hand BOT 3 the utility leverage evidence for FB65 challenger CH-4 (a sector-relative threshold), to be tested only on untouched data",
                            "needs": [], "source": "loop"})
        out["confidence"] = "HIGH"
    else:
        out["findings"] = [f"{len(it['subjects'])} records: {', '.join(it['subjects'][:3])}"]
        out["conclusion"] = "the fix (cap report-date estimates at the SEC filing deadline) belongs to BOT 3's tools/fb631/events.py; nothing new in the allowed sources changes the reading"
        out["confidence"] = "HIGH"
    return out


def prog_accounting(it, reg, ctx):
    c = E.company(it["cik"])
    e, p = it["end"], it["prior"]
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": []}
    rev, revp = E.fact(c, e, "revenue"), E.fact(c, p, "revenue")
    gp, gpp, cr, crp = (E.fact(c, x, f) for x, f in ((e, "gross_profit"), (p, "gross_profit"), (e, "cost_of_revenue"), (p, "cost_of_revenue")))
    lines = [f"revenue {p}: first filed ${revp['v'] / 1e9:,.2f}bn, latest presentation ${revp['lv'] / 1e9:,.2f}bn ({revp['c']})",
             f"revenue {e}: ${rev['v'] / 1e9:,.2f}bn ({rev['c']})"]
    for lab, a, b in (("gross profit", gpp, gp), ("cost of revenue", crp, cr)):
        if a or b:
            lines.append(f"{lab}: {p} {a['c'] + ' $' + format(a['v'] / 1e9, ',.2f') + 'bn' if a else 'not filed'}; {e} {b['c'] + ' $' + format(b['v'] / 1e9, ',.2f') + 'bn' if b else 'not filed'}")
    re_presented = revp.get("lv") and abs(revp["lv"] / revp["v"] - 1) > 0.05
    out["evidence"] = [x for x in (E.item(c, p, "revenue"), E.item(c, e, "revenue"), E.item(c, e, "gross_profit"), E.item(c, p, "gross_profit"),
                                   E.item(c, e, "cost_of_revenue"), E.item(c, p, "cost_of_revenue")) if x]
    out["findings"] = lines
    out["explanations"] = ["a real improvement in pricing or costs", "a change in which costs the company reports as cost of revenue (classification)",
                           "the prior year was re-presented after a divestiture (discontinued operations), so first-filed and current figures describe different businesses"]
    if re_presented:
        out["conclusion"] = (f"Not comparable as filed: {c['ticker']} later re-presented {p} revenue {revp['lv'] / revp['v'] - 1:+.0%} and changed its cost concept. "
                             "The margin jump mixes two presentations, most likely a divestiture shown as discontinued operations. Treat the expansion as UNVERIFIED until the "
                             "re-presented prior year's cost line is compared.")
        out["contradictory"] = ["the prior year's re-presented revenue differs from the first filing: the obvious reading (better margins) is contradicted by the presentation change"]
    else:
        out["conclusion"] = (f"Classification change: the cost line moved from one XBRL concept to another between {p} and {e} with no re-presentation of revenue. "
                             "The expansion may be a reclassification; confirm against the 10-K's comparative columns before using it.")
    out["missing"] = ["the prior year's cost line as re-presented in the latest 10-K (in the filing, not in the first-filed panel)"]
    out["next"].append({"kind": "owner_question", "key": f"datareq:{c['ticker']}:comparatives", "question": f"Data request to BOT 1: {c['ticker']} 10-K comparative columns for {p} (cost of revenue, gross profit) as re-presented",
                        "needs": [], "source": "loop"})
    out["confidence"] = "MODERATE"
    out["lesson"] = "a margin change across a change of XBRL concept or a re-presentation is not evidence of a better business until both years are on one basis"
    return out


def prog_restatement(it, reg, ctx):
    c = E.company(it["cik"])
    f = E.fact(c, it["end"], it["field"])
    d = f["lv"] / f["v"] - 1
    out = {"evidence": [E.item(c, it["end"], it["field"])], "missing": [], "next": [], "hypotheses": []}
    out["findings"] = [f"{it['field'].replace('_', ' ')} for {it['end']}: first filed ${f['v'] / 1e9:,.2f}bn on {f['f']} ({f['a']}); latest presentation ${f['lv'] / 1e9:,.2f}bn filed {f['lf']} ({d:+.0%})"]
    out["explanations"] = ["discontinued operations after a divestiture or spin-off (prior years re-presented without the business sold)",
                           "a merger under common control or a change of reporting entity (prior years re-presented with the business acquired)",
                           "an error correction (restatement)", "a change in revenue definition (gross vs net, excise taxes)"]
    if d < -0.15:
        out["conclusion"] = "a large DECREASE on re-presentation most often means discontinued operations after a divestiture; growth computed across the two presentations is wrong in either direction"
    elif d > 0.15:
        out["conclusion"] = "a large INCREASE on re-presentation points to an entity change (common-control merger or change of reporting entity), not organic growth"
    else:
        out["conclusion"] = "a moderate change: definition change or error correction; check the 10-K note on changes in presentation"
    out["missing"] = ["the 8-K (item 2.01 or 4.02) or the 10-K note that explains the change; FB71 cannot read filing text"]
    out["confidence"] = "LOW"
    out["lesson"] = "growth rates must be computed on one presentation: first-filed for what investors saw, latest for the business as it is now"
    return out


def prog_earnings_quality(it, reg, ctx):
    c = E.company(it["cik"])
    e = it["end"]
    tv = F.apply("temporary_vs_structural", c, e)
    ca = F.apply("capital_allocation", c, e)
    p = E.prior_end(c, e)
    wc = []
    for f in ("receivables", "inventory", "payables"):
        a, b = E.val(c, p, f), E.val(c, e, f)
        if a and b:
            wc.append(f"{f}: {b / a - 1:+.0%}")
    gr, evr = E.growth(c, e, "revenue")
    out = {"evidence": [E.item(c, p, "net_income"), E.item(c, e, "net_income"), E.item(c, p, "ocf"), E.item(c, e, "ocf")] + evr, "missing": [], "next": [], "hypotheses": []}
    out["evidence"] = [x for x in out["evidence"] if x]
    out["findings"] = [f"revenue {gr:+.0%}" if gr is not None else "revenue growth unavailable", "working capital: " + (", ".join(wc) or "not reported")] + tv["findings"][:2]
    out["explanations"] = ["working capital build (receivables or inventory growing faster than revenue)", "a non-cash or one-off gain in net income", "timing of tax or other payments"]
    build = any(x.startswith(("receivables", "inventory")) and float(x.split(": ")[1].strip("%+")) > (gr or 0) * 100 + 10 for x in wc if "%" in x)
    out["conclusion"] = ("working capital grew faster than revenue: cash is lagging profit; this is the pattern registered test T3 links to weaker next-year earnings"
                         if build else "working capital does not explain the gap; look for a non-cash gain or one-off item in the income statement")
    out["confidence"] = "LOW"
    out["missing"] = ["the income-statement detail of other income and gains (partly in XBRL, not in the panel)"]
    return out


def _hyp_cycle(mech, test, reg, ctx):
    """Generate, de-duplicate, red-team, debate and move one hypothesis; return (hid, debate, redteam)."""
    h = I.generate(mech, test, reg)
    prior = MEM.recall(h["title"] + " " + h["economic_mechanism"], h["signature"], reg)
    same = [p for p in prior["prior_hypotheses"] if p["same_signature"] and p["status"] != "MERGED"]
    if same:
        return same[0]["id"], None, None, prior
    if not ctx["budget"].take("hypotheses"):
        return None, None, None, prior
    hid = reg.create_hypothesis(h, f"generated from mechanism '{mech['key']}' after registered test {mech['test']} ({test['verdict']})")
    reg.move(hid, "RESEARCHING", f"investigation {ctx['inv_id']} started")
    rt = RT.review(h, test, registered_before_run=True)
    db = RO.debate(h, test, rt)
    status = db["status"]
    if status == "READY FOR FORMAL TESTING":
        reg.move(hid, "PLAUSIBLE BUT UNTESTED", "supported on fundamentals by its registered test")
        reg.move(hid, "READY FOR FORMAL TESTING", db["decision"])
    else:
        reg.move(hid, status, db["decision"])
    conf = "MODERATE" if test["verdict"] == "SUPPORTED" else "LOW"
    reg.confidence(hid, conf, f"registered test {mech['test']}: {test['verdict']}", "new evidence")
    reg.append("DEBATE", hid, {"label": db["label"], "status": db["status"], "decision": db["decision"],
                              "roles": {k: {"position": v["position"], "claims": v["claims"]} for k, v in db["roles"].items()}})
    reg.append("REDTEAM", hid, {k: rt[k] for k in ("objections", "open", "open_high", "deferred", "accept")})
    return hid, db, rt, prior


def prog_mechanism(it, reg, ctx):
    mech = next(m for m in I.MECHS if m["key"] == it["mechanism"])
    test = MT.run(mech["test"], reg)
    out = {"evidence": test["evidence"], "missing": [d for d in mech["data"] if re.search(r"\bnot (in|available)", d, re.I)], "next": [], "hypotheses": []}
    hid, db, rt, prior = _hyp_cycle(mech, test, reg, ctx)
    out["hypotheses"] = [hid] if hid else []
    out["prior"] = prior
    out["test"] = {k: test[k] for k in ("test", "name", "verdict", "result", "spec_hash")}
    out["findings"] = [f"registered test {test['test']}: {test['verdict']}"] + [f"{k}: {v}" for k, v in test["result"].items() if not isinstance(v, (dict, list))][:6]
    out["explanations"] = [mech["mechanism"]] + mech["alternatives"]
    out["contradictory"] = [c for c in (db["roles"]["bear"]["claims"] if db else [])][:4]
    out["implications"] = (f"strategy family '{mech['family']}': a formal test belongs to BOT 3" if db and db["status"] == "READY FOR FORMAL TESTING"
                           else "no strategy implication until the open objections or missing data are dealt with")
    out["conclusion"] = (db["decision"] if db else "already in the registry under the same mechanism: not duplicated")
    out["confidence"] = "MODERATE" if test["verdict"] == "SUPPORTED" else "LOW"
    out["debate"], out["redteam"] = db, rt
    if test["verdict"] == "SUPPORTED" and mech["test"] == "T1":
        out["next"].append({"kind": "followup_test", "key": "followup:T7", "test": "T7", "parent": hid, "question": "Red-team follow-up: is the post-restructuring recovery more than mean reversion? (registered test T7)",
                            "needs": ["read state/fb71/panel.json.gz"], "source": "red team (simpler explanation)"})
    if test["verdict"] == "SUPPORTED" and mech["test"] == "T3":
        out["next"].append({"kind": "followup_test", "key": "followup:T8", "test": "T8", "parent": hid, "question": "Red-team follow-up: does the accrual effect survive inside profitability bands? (registered test T8)",
                            "needs": ["read state/fb71/panel.json.gz"], "source": "red team (simpler explanation)"})
    if mech["test"] == "T4":
        out["next"].append({"kind": "analogy", "key": "analogy:capex", "question": "Is the 2024-2025 data-centre capex boom like the 2021 surge that ended in the 2023 supplier downturn?",
                            "needs": ["read state/fb71/panel.json.gz"], "source": "test T4"})
    for d in out["missing"]:
        out["next"].append({"kind": "owner_question", "key": f"datareq:{mech['key']}", "question": f"Data request (BOT 1 or the owner): {d}", "needs": [], "source": "missing evidence"})
    if mech["test"] == "T6":
        out["conclusion"] = ("This hypothesis is not ready because we lack credible pre-event estimates. Reported growth and price moves are measured "
                             "(registered test T6), but what investors expected is not in any allowed source; a data request is filed.")
    return out


def prog_followup(it, reg, ctx):
    test = MT.run(it["test"], reg)
    parent = it.get("parent")
    out = {"evidence": test["evidence"], "missing": [], "next": [], "hypotheses": [parent] if parent else [], "test": {k: test[k] for k in ("test", "name", "verdict", "result", "spec_hash")}}
    out["findings"] = [f"registered test {test['test']}: {test['verdict']}"] + [f"{k}: {v}" for k, v in test["result"].items() if not isinstance(v, (dict, list))][:6]
    out["explanations"] = ["the original effect is real beyond the simpler explanation", "the simpler explanation (mean reversion) accounts for it"]
    hs = reg.hypotheses()
    if parent and parent in hs:
        cur = hs[parent]["status"]
        if test["verdict"] == "FALSIFIED":
            if "FALSIFIED" in RO_moves(cur):
                reg.move(parent, "FALSIFIED", f"follow-up test {test['test']}: {test['verdict']}; the simpler explanation accounts for the effect")
            reg.confidence(parent, "LOW", f"follow-up {test['test']} {test['verdict']}", "new evidence")
            out["conclusion"] = f"the red team was right: {TESTS_NAME(test['test'])} -> FALSIFIED; {parent} is falsified and stays in memory so it is not re-proposed"
            out["lesson"] = "a recovery after a bad year is mostly mean reversion unless a matched control says otherwise"
        elif test["verdict"] == "SUPPORTED":
            if cur == "CHALLENGED":
                reg.move(parent, "PLAUSIBLE BUT UNTESTED", f"follow-up {test['test']} answered the mean-reversion objection")
                reg.move(parent, "READY FOR FORMAL TESTING", "fundamental premise survived its registered test and the red-team follow-up; hand to BOT 3")
            reg.confidence(parent, "MODERATE", f"follow-up {test['test']} SUPPORTED", "new evidence")
            out["conclusion"] = f"the effect survives the red team's simpler explanation ({test['test']} SUPPORTED); {parent} is ready for a formal strategy test by BOT 3"
        else:
            out["conclusion"] = f"{test['test']} {test['verdict']}: the objection is neither confirmed nor answered; {parent} stays {cur}"
    out["confidence"] = "MODERATE"
    return out


def RO_moves(cur):
    from .registry import MOVES
    return MOVES.get(cur, set())


def TESTS_NAME(t):
    return MT.TESTS[t]["name"]


def prog_analogy(it, reg, ctx):
    a = AN.capex_cycles()
    out = {"evidence": a["evidence"], "missing": ["dated capex guidance (8-K exhibits, earnings calls)"], "next": [], "hypotheses": []}
    out["findings"] = [f"similar: {x}" for x in a["similar"]] + [f"different: {x}" for x in a["different"]] + \
                      [f"after {a['then']}: " + ", ".join(f"{k} {v:+.0%}" for k, v in a["what_happened_after_then"].items() if v is not None)]
    out["explanations"] = a["mechanisms_that_may_transfer"]
    out["contradictory"] = a["assumptions_that_do_not_transfer"]
    mech = next(m for m in I.MECHS if m["key"] == "capex_cycle_reversal")
    test = MT.run(mech["test"], reg)
    hid, db, rt, prior = _hyp_cycle(mech, test, reg, ctx)
    out["hypotheses"] = [hid] if hid else []
    out["test"] = {k: test[k] for k in ("test", "name", "verdict", "result", "spec_hash")}
    r = test["result"]
    out["findings"].append(f"registered test T9: {test['verdict']}: supplier revenue fell after {r['supplier_fell_after']} of {r['slowdown_years']} sharp capex slowdowns; "
                           f"base rate for any two-year window {r['base_rate_any_two_year_window']:.0%}")
    out["evidence"] = a["evidence"] + test["evidence"][:4]
    out["debate"], out["redteam"] = db, rt
    out["conclusion"] = (f"Analogy, not a forecast: {a['caveat']}. The idea it generated ({hid}) was tested on every slowdown year (T9 {test['verdict']}, "
                         f"{r['supplier_fell_after']} of {r['slowdown_years']} vs a {r['base_rate_any_two_year_window']:.0%} base rate): "
                         + (db["decision"] if db else "already in the registry"))
    out["confidence"] = "LOW"
    out["analogy"] = {k: a[k] for k in ("name", "comparison", "similar", "different", "what_happened_after_then", "mechanisms_that_may_transfer",
                                        "assumptions_that_do_not_transfer", "supported_by_comparable_evidence", "testable_idea", "caveat")}
    return out


def prog_owner(it, reg, ctx):
    return {"evidence": [], "missing": [], "next": [], "hypotheses": [], "findings": [it["question"]],
            "explanations": [], "conclusion": "recorded as a handoff or data request; the loop does not act outside the research scope",
            "confidence": "n/a", "handoff": True}


def prog_bot1(it, reg, ctx):
    """A BOT 1 package arrived (or changed): validate it on intake and apply it where it changes FB71's evidence."""
    from datetime import datetime as _dt, timezone as _tz
    from . import handoff as HO
    now = _dt.now(_tz.utc)
    if it["contract"] == "FD-691":
        r = HO.intake_fd691(now)
        out = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "bot1": r,
               "findings": [f"FD-691 {r.get('version')} {r['status']}: built {r.get('built')}, verification {r.get('verification', {}).get('checks_pass')}/{r.get('verification', {}).get('checks')} checks",
                            f"{r['panel_companies_affected']} panel company affected, {r['fiscal_years_dropped']} shell fiscal years dropped before any test"],
               "explanations": ["BOT 1's identities are applied, not re-derived"], "confidence": "HIGH"}
        out["conclusion"] = ("accepted and applied: " if r["status"] == "ACCEPTED" else "rejected: " + "; ".join(r["reasons"]) + " | ") + r["how_used"]
        return out
    r = HO.intake_consensus(now)
    sm = r["summary"]
    out = {"evidence": [], "missing": ["point-in-time consensus for more than one release; coverage beyond NVDA, COST and V"], "next": [], "hypotheses": [], "bot1": sm}
    out["findings"] = [f"BOT 1's FB57 consensus interface: {sm['releases']} releases ({', '.join(sm['symbols'])}); {sm['accepted']} carry an estimate that passed BOT 1's cross-checks, "
                       f"{sm['point_in_time']} of them published before the release",
                       f"{sm['beats_followed_by_loss_vs_spy']} of {sm['beats']} beats were followed by a loss against SPY"] + \
                      [f"{a['symbol']} {a['release'][:10]}: {a['metric']} {a['direction']} {a['surprise_pct']:+.1f}%, return vs SPY {a['abnormal_return_vs_spy']:+.1%} ({a['use']})" for a in r["accepted"]]
    out["explanations"] = ["the expectations gap: beats that were smaller than the whisper or the guidance investors held", "guidance, not the quarter, moves the price",
                           "noise: five releases cannot separate any explanation"]
    out["contradictory"] = [f"{len(r['rejected'])} releases rejected as unsupported or stale; with one point-in-time estimate there is no sample"]
    hs = [h for h in reg.hypotheses().values() if h.get("mechanism_key") == "expectations_gap" and h["status"] not in ("MERGED",)]
    if hs:
        h = hs[0]
        out["hypotheses"] = [h["id"]]
        reg.append("HYP_UPDATE", h["id"], {"kind": "corrected fact about the data", "fields": {},
                                          "note": "earlier records said no allowed source holds pre-event estimates; BOT 1's FB57 interface holds "
                                                  f"{sm['point_in_time']} point-in-time estimate and {sm['accepted'] - sm['point_in_time']} post-release quotes for {', '.join(sm['symbols'])}",
                                          "evidence": [f"state/reality/consensus_{s}.json" for s in sm["symbols"]]})
        if h["status"] == "EVIDENCE INCOMPLETE":
            reg.move(h["id"], "RESEARCHING", "new evidence from BOT 1's consensus interface")
            reg.move(h["id"], "EVIDENCE INCOMPLETE", f"still too few point-in-time estimates ({sm['point_in_time']}) to test the mechanism")
        reg.confidence(h["id"], "LOW", f"{sm['beats_followed_by_loss_vs_spy']} of {sm['beats']} beats followed by a loss vs SPY: consistent with the mechanism, far too few to count",
                       "new evidence")
    out["conclusion"] = (f"This hypothesis is still not ready because we lack credible pre-event estimates: BOT 1's interface has {sm['point_in_time']} point-in-time estimate among "
                         f"{sm['releases']} releases. {sm['beats_followed_by_loss_vs_spy']} of {sm['beats']} beats were followed by a loss against SPY, which illustrates the "
                         "mechanism and proves nothing. Data request to BOT 1: extend the interface's coverage and keep pre-release previews.")
    out["mistakes"] = ["FB71's starting audit and its T6 investigation said no allowed source holds expectations; BOT 1's FB57 consensus interface does, for three companies"]
    out["lesson"] = "before declaring data unavailable, check the other bots' published state files and contracts"
    out["next"].append({"kind": "owner_question", "key": "datareq:fb57-coverage", "question": "Data request to BOT 1: extend the FB57 consensus interface beyond NVDA, COST and V, and keep pre-release previews (point-in-time estimates)",
                        "needs": [], "source": "BOT 1 package intake"})
    out["confidence"] = "LOW"
    return out


def prog_correction(it, reg, ctx):
    """Re-run registered tests whose implementation was found defective; the earlier results stay on record."""
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "findings": [], "explanations": [it["defect"]], "contradictory": []}
    hs = reg.hypotheses()
    for tid in it["tests"]:
        before = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == tid][-1]
        t = MT.run(tid, reg)
        reg.append("TEST_CORRECTION", tid, {"defect": it["defect"], "superseded_result_verdict": before["verdict"], "corrected_verdict": t["verdict"],
                                           "supersedes_investigations": it["supersedes"], "change_kind": "corrected historical fact"})
        keys = [k for k in t["result"] if isinstance(t["result"][k], (int, float)) and not isinstance(t["result"][k], bool)]
        out["findings"].append(f"{tid}: {before['verdict']} -> {t['verdict']}; " + ", ".join(f"{k} {before['result'].get(k)} -> {round(t['result'][k], 3)}" for k in keys[:5]))
        out["evidence"] += t["evidence"][:3]
        for h in hs.values():
            if h.get("fundamental_test", {}).get("id") == tid:
                out["hypotheses"].append(h["id"])
                same = before["verdict"] == t["verdict"]
                reg.confidence(h["id"], h.get("confidence") or "LOW", f"{tid} corrected ({it['defect'][:80]}): verdict {'unchanged' if same else 'changed'} ({t['verdict']})",
                               "corrected historical fact")
                if not same and t["verdict"] == "FALSIFIED" and "FALSIFIED" in RO_moves(h["status"]):
                    reg.move(h["id"], "FALSIFIED", f"corrected {tid}: FALSIFIED")
    changed = [f for f in out["findings"] if f.split(";")[0].split(": ")[1].split(" -> ")[0] != f.split(";")[0].split(" -> ")[1]]
    out["conclusion"] = (("corrected and re-run; a verdict changed: " if changed else
                          "corrected and re-run; every verdict is unchanged, so no status changes, but the figures quoted earlier are superseded: ") + " | ".join(out["findings"]))
    out["mistakes"] = [it["defect"]]
    out["lesson"] = it["lesson"]
    out["confidence"] = "MODERATE"
    out["supersedes"] = it["supersedes"]
    return out


def prog_identity(it, reg, ctx):
    """A member with no filings under its listed CIK: find what the archives say, never merge identities (BOT 1 owns identity)."""
    import gzip as _gz
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "findings": [], "explanations": [], "contradictory": []}
    raw = {}
    for p in sorted((ROOT / "data" / "fb68" / "sec").glob("CIK*.submissions.json.gz")):
        try:
            d = json.load(_gz.open(p, "rt"))
            raw[int(p.name[3:13])] = {"name": d.get("name"), "tickers": d.get("tickers") or [], "formerNames": [f.get("name") for f in d.get("formerNames") or []]}
        except Exception:  # noqa: BLE001
            pass
    for tk, cik, name in it["companies"]:
        words = {w for w in (name or "").lower().replace("mobil", " mobil").split() if len(w) > 3}
        cand = [(k, v["name"]) for k, v in raw.items() if k != cik and words and words & set((v["name"] or "").lower().split())]
        listed = {c["cik"]: c["ticker"] for c in E.companies()}
        if cand and cand[0][0] in listed:
            out["findings"].append(f"{tk} is listed under CIK {cik} with no 10-K yet; CIK {cand[0][0]} ({cand[0][1]}) is still a member as {listed[cand[0][0]]}: "
                                   f"{tk} is most likely a spin-off of it, not its successor; no history is carried over")
        elif cand:
            out["findings"].append(f"{tk} is listed under CIK {cik}, which has no 10-K in the panel; the FB68 archive holds CIK {cand[0][0]} ({cand[0][1]}), no longer listed: "
                                   "possibly a predecessor after a holding-company reorganisation; FB71 does not merge the two")
        else:
            out["findings"].append(f"{tk} ({name}) is listed under CIK {cik} with no 10-K yet: most likely a new company or spin-off; no history is invented")
    out["explanations"] = ["holding-company reorganisation (new CIK, same business)", "spin-off with no annual report yet", "a wrong ticker-to-CIK map"]
    out["conclusion"] = (f"{len(it['companies'])} members are missing from every FB71 test (stated as a bias); identity is BOT 1's to resolve: data request filed")
    out["next"].append({"kind": "owner_question", "key": "datareq:identity:" + ",".join(c[0] for c in it["companies"]),
                        "question": "Data request to BOT 1: predecessor identity for " + ", ".join(f"{c[0]} (CIK {c[1]})" for c in it["companies"]) + " (FD-691-style identity records)",
                        "needs": [], "source": "identity gap"})
    prev = [e for e in reg.of_type("INVESTIGATION") if e["data"].get("kind") == "identity_gap"]
    if prev:
        out["supersedes"] = [e["key"] for e in prev]
        out["mistakes"] = [f"{e['key']} called a spin-off's parent its predecessor (it did not check whether the parent is still listed): interpretation corrected" for e in prev]
    out["lesson"] = "a ticker's CIK can change under a holding-company reorganisation, and a spin-off gets a new CIK while its parent stays listed: check which before reading a gap"
    out["confidence"] = "HIGH"
    return out


def prog_bot1_ideas(it, reg, ctx):
    """Review one detector family of BOT 1's FD-70 ideas: intake, independent re-check, artifacts, what FB71 measured, a verdict per idea."""
    import re as _re
    from . import bot1ideas as BI
    r = BI.review_family(it["detector"], reg)
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "findings": [], "explanations": [], "contradictory": []}
    from collections import Counter as _C
    vc = _C(v["verdict"] for v in r["reviews"])
    d = BI.load()
    for v in r["reviews"]:
        reg.append("BOT1_VERDICT", v["idea_id"], {k: v.get(k) for k in ("idea_id", "detector", "company_or_market", "symbol", "observation", "verdict", "why", "fb71_basis",
                                                                        "linked_hypothesis", "artifacts", "intake_problems", "earlier_fb71_work", "priority")}
                   | {"recheck": {k: len(x) if isinstance(x, list) else x for k, x in v["recheck"].items()}, "handoff_generated": r["handoff_generated"]})
        out["findings"].append(f"{v['idea_id']} {v['symbol']}: {v['verdict']}: {v['why'][:200]}")
        note = f"FD-70 {v['idea_id']} ({v['company_or_market']}): {v['observation']}: an instance of this mechanism; no new hypothesis created"
        if v["verdict"] == "KEEP" and v.get("linked_hypothesis") in reg.hypotheses():
            if note not in [u.get("note") for u in reg.hypotheses()[v["linked_hypothesis"]].get("updates", [])]:
                reg.append("HYP_UPDATE", v["linked_hypothesis"], {"kind": "new case from BOT 1 (lineage)", "fields": {}, "note": note,
                                                                  "evidence": ["state/fb70/handoff.json", "state/fb70/registry.jsonl"]})
            out["hypotheses"].append(v["linked_hypothesis"])
        idea = d["ideas"][v["idea_id"]]
        for e in idea["available_source_evidence"][:3]:
            m = _re.match(r"SEC EDGAR 10-K (\d{10}-\d{2}-\d{6}) \((\w+)\)", e.get("source") or "")
            if m and v["verdict"] != "NEEDS DATA":
                out["evidence"].append({"claim": f"{v['symbol']} {e['claim']} (BOT 1, FD-70 {v['idea_id']})", "value": e["value"], "cik": int(idea["subject_id"]), "concept": m.group(2),
                                        "period_end": e.get("end"), "accession": m.group(1), "filed": e.get("available_at"), "source": "BOT 1 FD-70 (state/fb70/registry.jsonl)", "verifiable": False})
        out["missing"] += [v["why"].split(";")[0]] if v["verdict"] == "NEEDS DATA" else []
    out["missing"] = sorted(set(out["missing"]))[:6]
    out["explanations"] = [r["reviews"][0]["fb71_basis"]] if r["reviews"] else []
    out["contradictory"] = sorted({a for v in r["reviews"] for a in v["alternatives"]})[:6]
    agree = sum(v["recheck"]["agree"].__len__() for v in r["reviews"])
    dis = sum(v["recheck"]["disagree"].__len__() for v in r["reviews"])
    out["conclusion"] = (f"BOT 1 detector {it['detector']} ({it['name']}): {len(r['reviews'])} ideas: " + ", ".join(f"{k} {n}" for k, n in vc.most_common())
                         + f". Independent re-check: {agree} figures agree, {dis} disagree. No idea is a recommendation; verdicts go back to BOT 1.")
    if it.get("supersedes"):
        prev = {e["key"]: e["data"]["verdict"] for e in reg.events if e["type"] == "BOT1_VERDICT" and e["seq"] < (reg.events[-1]["seq"] - len(r["reviews"]) + 1)}
        changed = [f"{v['idea_id']} {v['symbol']}: {prev.get(v['idea_id'])} -> {v['verdict']}" for v in r["reviews"] if prev.get(v["idea_id"]) and prev[v["idea_id"]] != v["verdict"]]
        out["supersedes"] = it["supersedes"]
        out["mistakes"] = [it["mistake"]] if it.get("mistake") else []
        out["lesson"] = it.get("lesson")
        out["conclusion"] += " Re-review after " + it["trigger"] + ": " + ("; ".join(changed) if changed else "no verdict changed") + "."
    out["confidence"] = "MODERATE"
    if not reg.agenda() or "fd70:reply" not in {a.get("key") for a in reg.agenda().values()}:
        out["next"].append({"kind": "owner_question", "key": "fd70:reply", "question": "Reply to BOT 1 with FB71's FD-70 verdicts (state/fb71/fd70_review.json)", "needs": [], "source": "FD-70 review"})
    return out


def prog_challenge(it, reg, ctx):
    """The challenge cycle: run the registered challenges of one conclusion and let the outcome move its confidence and status."""
    from . import challenge as CH
    hid = it["target"]
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": [hid], "findings": [], "explanations": [], "contradictory": []}
    res = [CH.run(c, reg) for c in it["challenges"]]
    for r in res:
        nums = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r["result"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        out["findings"].append(f"{r['test']} {r['name']}: {r['verdict']} (stated beforehand: P(survive) = {r['p_survive']:.2f}); " + json.dumps(nums)[:300])
    fails = [r for r in res if r["verdict"] == "FAILS"]
    weak = [r for r in res if r["verdict"] in ("NOT SUPPORTED", "INSUFFICIENT DATA")]
    h = reg.hypotheses()[hid]
    out["explanations"] = [it["conclusion"]]
    out["contradictory"] = [f"{r['test']}: {r['name']}" for r in fails + weak]
    if h["status"] == "FALSIFIED":
        out["conclusion"] = (f"The falsification of {hid} " + ("still holds under the re-match" if not fails else "did NOT hold under the re-match: the restructuring effect reappears; a new hypothesis version is needed")
                             + ". " + " | ".join(out["findings"]))
        if fails:
            out["next"].append({"kind": "owner_question", "key": f"challenge:reopen:{hid}", "question": f"Open a new version of {hid}: the X8 re-match did not confirm its falsification", "needs": [], "source": "challenge"})
        reg.confidence(hid, h.get("confidence") or "LOW", f"challenge {', '.join(it['challenges'])}: " + ("falsification holds" if not fails else "falsification not confirmed"), "new evidence")
    elif fails:
        if h["status"] == "READY FOR FORMAL TESTING":
            reg.move(hid, "CHALLENGED", f"failed challenge(s) {', '.join(r['test'] for r in fails)}")
        reg.confidence(hid, "LOW", f"failed challenge(s) {', '.join(r['test'] for r in fails)}", "new evidence")
        out["conclusion"] = f"{hid} failed {len(fails)} of {len(res)} challenges and is downgraded. " + " | ".join(out["findings"])
    else:
        to = "HIGH" if not weak and h["status"] == "READY FOR FORMAL TESTING" else h.get("confidence") or "MODERATE"
        reg.confidence(hid, to, f"survived {len(res) - len(weak)} of {len(res)} registered challenges" + (f"; weak: {', '.join(r['test'] for r in weak)}" if weak else ""), "new evidence")
        out["conclusion"] = (f"{hid}'s fundamental premise survived {len(res) - len(weak)} of {len(res)} challenges" + (f" ({', '.join(r['test'] for r in weak)} weak)" if weak else "")
                             + f"; evidence support now {to}. This is still a fundamentals-only result: whether prices reflect it is BOT 3's test. " + " | ".join(out["findings"]))
    out["test"] = {r["test"]: {"verdict": r["verdict"], "p_survive": r["p_survive"]} for r in res}
    out["lessons_applied"] = [x["key"] for x in ctx.get("lessons", [])]
    out["confidence"] = "MODERATE"
    return out


def prog_causal(it, reg, ctx):
    """Measure a registered causal chain link by link: evidence level, timing, reverse causality, a confounder, counterexamples."""
    from . import causal as CA
    r = CA.run(it["chain"], reg)
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "findings": [], "explanations": [r["name"]], "contradictory": []}
    for l in r["links"]:
        x = l["result"]
        bits = [f"{k} {x[k]}" for k in ("same_year_corr", "corr", "corr_without_2020", "spearman", "partial_given_revenue_growth", "partial_given_other_revenue_growth",
                                            "change_2021_2024_pp", "A_leads_B_corr", "B_leads_A_corr", "reverse_causality_flag") if k in x]
        p = f"P(supported) stated beforehand {l['p_supported']:.2f}" if l["p_supported"] is not None else "not measurable"
        out["findings"].append(f"{l['id']} {l['from']} -> {l['to']}: {l['verdict']} ({l['level']}; {p}); " + ", ".join(bits))
        if x.get("counterexamples") or x.get("counterexamples_among_fastest"):
            out["contradictory"].append(f"{l['id']} counterexamples: " + "; ".join((x.get("counterexamples") or x.get("counterexamples_among_fastest"))[:4]))
        if l["verdict"] == "NOT MEASURABLE":
            out["missing"].append(f"{l['id']}: {CA.CHAINS[it['chain']]['links'][[y['id'] for y in CA.CHAINS[it['chain']]['links']].index(l['id'])]['measure']}")
    sup = [l["id"] for l in r["links"] if l["verdict"] == "SUPPORTED"]
    out["conclusion"] = (f"{r['name']}: measured links supported {', '.join(sup) or 'none'}; weakest link {r['weakest_link']}. A chain is no stronger than its weakest link: "
                         "the measured links are associations with the stated confounder controlled, the rest are documented mechanisms or unmeasurable here. " + " | ".join(out["findings"]))
    out["test"] = {l["id"]: {"verdict": l["verdict"], "p_supported": l["p_supported"]} for l in r["links"]}
    out["lessons_applied"] = [x["key"] for x in ctx.get("lessons", [])]
    out["confidence"] = "MODERATE"
    return out


def prog_fb72_review(it, reg, ctx):
    """BOT 3 asked for a review of its FB72 evidence packages (M-0102, M-0115). Separate code, read only; FB72's verdicts stay BOT 3's.
    Decision rule for FB71's own hypothesis H71-0005, written before the review ran: BOT 3's result meets both falsification rules FB71
    wrote (the handoff's 'no return difference in BOT 3's test after costs' and P71-01's pre-registered, point-in-time, sector-neutral look
    at returns FB71 never used). If the test carried the handoff's controls (R11) and its statistics are internally consistent (R12),
    H71-0005 moves to FALSIFIED; otherwise to CHALLENGED, with the open questions sent to BOT 3. The fundamental premise is recorded as
    replicated either way, and a confirmatory look the owner might authorize would test a new version, not revive this one."""
    from . import fb72review as RV
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": ["H71-0005"], "findings": [], "explanations": [], "contradictory": []}
    try:
        rv = RV.run(reg)
    except RV.Missing as e:
        out["missing"].append(str(e))
        out["conclusion"] = f"stopped at EVIDENCE INCOMPLETE: {e}"
        out["confidence"] = "n/a"
        return out
    for cid, r in rv["checks"].items():
        out["findings"].append(f"{cid} {r['name']}: {r['verdict']} (stated beforehand: P(holds) = {r['p']:.2f})")
        if r["verdict"] != "HOLDS":
            out["contradictory"].append(f"{cid}: " + json.dumps(r["result"], default=str)[:400])
    h = RV.jget("data/fb72/eco/results.json")["h71_0005"]
    ls, lo = h["long_short_sector_relative_net"], h["long_only_low_accrual_sector_relative_net"]
    med = h["mechanism_next_year_change_in_roa_median_by_quintile"]
    out["evidence"].append({"claim": f"BOT 3's formal test of H71-0005 (development window 2017-2020, FB72-PROTOCOL-2): fundamental spread "
                                     f"{(med['Q1 (low)'] - med['Q5 (high)']) * 100:+.2f} points (replicated); long-short sector-relative net {ls['mean'] * 100:+.3f}%/month "
                                     f"(t {ls['t']:.2f}); long-only low accruals {lo['mean'] * 100:+.3f}%/month (t {lo['t']:.2f}): {h['return_verdict']}",
                            "source": f"data/fb72/eco/results.json via {RV.REF} at {rv['reviewed_commit'][:7]}", "value": h["return_verdict"]})
    reg.append("HYP_UPDATE", "H71-0005", {"kind": "new evidence: BOT 3's formal test (M-0115)", "note": "recorded by the FB72 review", "fields": {"bot3_formal_test": {
        "fundamental": "REPLICATED by BOT 3's separate code on a point-in-time universe (development window)",
        "returns": h["return_verdict"], "long_short_t": ls["t"], "long_only_mean": lo["mean"], "confirmatory_look": h["confirmatory_look"],
        "contamination": h["contamination"], "review": "state/fb71/fb72_review.json",
        "reading": "the return claim meets both of FB71's falsification rules (the handoff's and P71-01's); the fundamental premise replicated on BOT 3's separate code"}}})
    valid = rv["checks"]["R11"]["verdict"] == "HOLDS" and rv["checks"]["R12"]["verdict"] == "HOLDS"
    cur = reg.hypotheses()["H71-0005"]["status"]
    why = (f"BOT 3's pre-registered development test (FB72-PROTOCOL-2, returns FB71 never used, point-in-time universe, sector-relative, 10 bp a side) found no "
           f"return difference after costs: long-short t {ls['t']:.2f}, long-only low accruals {lo['mean'] * 100:+.3f}%/month; this meets the falsification rules in "
           "FB71's handoff and in P71-01. The fundamental premise replicated and stays on record")
    if cur == "READY FOR FORMAL TESTING":
        if valid:
            reg.move("H71-0005", "FALSIFIED", why, evidence=[f"data/fb72/eco/results.json at {rv['reviewed_commit'][:7]}", "state/fb71/fb72_review.json"])
        else:
            reg.move("H71-0005", "CHALLENGED", why + "; but the review could not confirm the test's controls or arithmetic (R11/R12): questions sent to BOT 3")
            out["next"].append({"kind": "owner_question", "key": "bot3:h71-0005-controls", "question": "Ask BOT 3 about the H71-0005 test's controls or arithmetic that FB71's review could not confirm (R11/R12)",
                                "needs": [], "source": "FB72 review"})
    reg.confidence("H71-0005", "LOW", "BOT 3's development test found no return effect after costs; the fundamental premise replicated. Confidence is about the hypothesis "
                   "as handed off, which includes the return claim", "new evidence")
    out["explanations"] = ["the earnings reversal is real but already priced (the market sees through accruals since Sloan 1996 was published)",
                           "the effect exists but is smaller than the development window's noise (48 months, sd 2%/month: a 0.3%/month effect has t about 1)",
                           "the effect sits in companies outside the large-cap universe (assets >= $1bn removes the small firms where it was found)"]
    if "P71-H5-CONFIRM" not in {e["key"] for e in reg.of_type("PREDICTION")}:
        reg.append("PREDICTION", "P71-H5-CONFIRM", {"id": "P71-H5-CONFIRM", "claim": "an accrual-reversal long-short (sector-relative, after costs, point-in-time universe) shows "
                   "a return effect on data neither FB71 nor BOT 3 has used", "p": 0.10, "rule": "long-short sector-relative net Newey-West t >= 2.0 under a protocol "
                   "registered before the look", "due": "only if the owner authorizes the look", "basis": "BOT 3's development t 0.03 and 30 years of publication since Sloan (1996)",
                   "status": "PENDING"})
    out["next"].append({"kind": "owner_question", "key": "owner:h71-0005-confirmatory", "question": "Owner: authorize (or not) a confirmatory look at an accrual-reversal return claim (a new version of H71-0005) on data "
                        "neither FB71 nor BOT 3 has used; FB71 states P(long-short t >= 2 there) = 0.10 in its forward journal", "needs": [], "source": "FB72 review"})
    held, failed = rv["holds"], rv["does_not_hold"] + rv["could_not_run"]
    out["conclusion"] = (f"Review of BOT 3's FB72 packages C1 and C2 ({rv['reviewed_commit'][:7]}): {len(held)} of {len(rv['checks'])} registered checks hold"
                         + (f"; not holding: {', '.join(failed)}" if failed else "") + ". FB72's verdicts are BOT 3's and are not changed: cycle 1's evaluation stays INCONCLUSIVE, "
                         f"cycle 2 advanced nothing. For H71-0005: fundamentals replicated, no return effect after costs; H71-0005 is now {reg.hypotheses()['H71-0005']['status']}. "
                         f"This is a second implementation by a bot that shares BOT 3's model and authored H71-0005, not independent validation. " + " | ".join(out["findings"]))
    out["test"] = {cid: {"verdict": r["verdict"], "p": r["p"]} for cid, r in rv["checks"].items()}
    out["lessons_applied"] = [x["key"] for x in ctx.get("lessons", [])]
    out["supersedes"] = it.get("supersedes")
    out["confidence"] = "MODERATE"
    return out


def prog_fb72_followup(it, reg, ctx):
    """R11 could not confirm from the protocol text that BOT 3's H71-0005 test used a point-in-time universe. This follow-up reads
    the code at the reviewed commit; if the universe is point in time, the pre-stated rule's condition is met and H71-0005 moves
    CHALLENGED -> FALSIFIED. It also records the post-hoc readings of R8, R10 and R15 (labelled, not scored)."""
    from . import fb72review as RV
    out = {"evidence": [], "missing": [], "next": [], "hypotheses": ["H71-0005"], "findings": [], "explanations": [], "contradictory": []}
    u, ph = RV.universe_evidence(), RV.posthoc()
    (ROOT / "state" / "fb71" / "fb72_review_followup.json").write_text(json.dumps({"universe": u, "post_hoc": ph, "label": "post hoc: written after INV71-0044's "
                                                                                     "results were known; nothing here is scored"}, indent=1, default=str) + "\n")
    for c in u["chain"]:
        out["evidence"].append({"claim": f"{c['file']}:{c['line']} `{c['code']}`: {c['means']}", "source": f"{RV.REF} at {u['commit']}", "value": c["line"]})
    out["findings"] = [f"R11 follow-up: point-in-time universe in code: {u['point_in_time_universe_in_code']}"] + [f"{k} (post hoc): {v['reading']}" for k, v in ph.items()]
    h = reg.hypotheses()["H71-0005"]
    r12 = next((e["data"]["verdict"] for e in reg.of_type("TEST_RESULT") if e["key"] == "FB72R-R12"), None)
    if u["point_in_time_universe_in_code"] and r12 == "HOLDS" and h["status"] == "CHALLENGED":
        reg.move("H71-0005", "FALSIFIED", "the one control R11 could not confirm from the protocol text is in BOT 3's code (FB40's point-in-time universe, eco.py -> "
                 "lab.py); with R12 holding, the pre-stated rule applies: BOT 3's development test found no return difference after costs, which meets the "
                 "falsification rules of FB71's handoff and of P71-01. The fundamental premise replicated and stays on record",
                 evidence=[f"state/fb71/fb72_review_followup.json", f"{RV.REF} at {u['commit']}"])
        verdict = "FALSIFIED"
    else:
        verdict = h["status"]
        out["missing"].append("the universe of BOT 3's H71-0005 test could not be confirmed from the code: ask BOT 3")
    out["conclusion"] = (f"H71-0005 is {verdict}. " + " | ".join(out["findings"]) + ". Messages for BOT 3: name the universe in the frozen protocol text; X6's "
                         "'selection-period t' should say which t; the 27-37% drawdown range is cycle 1's.")
    out["lesson"] = ("a stated falsification rule is applied when it is met, even when the fundamental half of a hypothesis replicated: the two halves are kept "
                     "apart in the record instead of letting the surviving half carry the failed one")
    out["lessons_applied"] = [x["key"] for x in ctx.get("lessons", [])]
    out["confidence"] = "MODERATE"
    return out


def _intake_fb72_followup(reg):
    r11 = next((e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == "FB72R-R11"), None)
    if not r11 or r11["verdict"] == "HOLDS" or any(e["data"].get("kind") == "fb72_followup" for e in reg.of_type("INVESTIGATION")):
        return []
    return [{"kind": "fb72_followup", "key": "fb72-review:followup:R11", "question": "R11 follow-up: which universe did BOT 3's H71-0005 test read (from its code), and "
             "what do R8, R10 and R15's misses mean?", "source": "state/fb71/fb72_review.json", "needs": ["read state/fb71/fb72_review.json"]}]


def queue_rereview(reg: Registry, det: str, trigger: str, mistake: str, lesson: str, supersedes: list) -> str:
    """Another bot's rebuttal reopens one FD-70 family: a new investigation that supersedes the earlier one."""
    from . import bot1ideas as BI
    f = BI.families(reg)["families"].get(det)
    key = f"fd70:{det}:rereview:{trigger[:40]}"
    if not f or key in {a.get("key") for a in reg.agenda().values()}:
        return None
    it = {"kind": "bot1_ideas", "detector": det, "name": f["name"], "key": key, "trigger": trigger, "mistake": mistake, "lesson": lesson, "supersedes": supersedes,
          "question": f"Re-review BOT 1's FD-70 detector {det} ({f['name']}) after {trigger}", "source": "state/fb70/registry.jsonl", "needs": ["read state/fb70/handoff.json"]}
    sc = AG.score(it)
    aid = reg.agenda_add({**it, "tier": 0, "score": sc["score"], "criteria": sc["criteria"], "origin": trigger})
    reg.agenda_status(aid, AG.approve(it), "policy check")
    return aid


def queue_correction(reg: Registry, tests: list, defect: str, lesson: str, supersedes: list, origin: str) -> str:
    key = "correction:" + ",".join(tests) + ":" + defect[:40]
    if key in {a.get("key") for a in reg.agenda().values()}:
        return None
    it = {"kind": "correction", "key": key, "tests": tests, "defect": defect, "lesson": lesson, "supersedes": supersedes,
          "question": f"Correct registered tests {', '.join(tests)}: {defect}", "source": origin, "needs": ["read state/fb71/panel.json.gz"]}
    sc = AG.score(it)
    aid = reg.agenda_add({**it, "tier": sc["tier"], "score": sc["score"], "criteria": sc["criteria"], "origin": origin})
    reg.agenda_status(aid, AG.approve(it), "policy check")
    return aid


PROGRAMS = {"challenge": prog_challenge, "causal": prog_causal, "contradiction": prog_contradiction, "bot1_package": prog_bot1, "correction": prog_correction, "identity_gap": prog_identity, "bot1_ideas": prog_bot1_ideas, "accounting_check": prog_accounting, "restatement": prog_restatement,
            "earnings_quality": prog_earnings_quality, "mechanism": prog_mechanism, "expectations": prog_mechanism,
            "followup_test": prog_followup, "analogy": prog_analogy, "owner_question": prog_owner, "fb72_review": prog_fb72_review, "fb72_followup": prog_fb72_followup}


# ============================================================================================ the loop
def _intake_contradictions():
    p = ROOT / "state" / "fb68" / "contradictions.json"
    if not p.exists():
        return []
    groups = {}
    for x in json.loads(p.read_text()).get("items", []):
        if not x.get("resolved"):
            groups.setdefault(x["check"].split()[0], []).append(x)
    out = []
    for k, xs in groups.items():
        out.append({"kind": "contradiction", "key": f"contradiction:{k}", "check": xs[0]["check"], "subjects": [x["subject"] for x in xs],
                    "question": f"Resolve {len(xs)} open FB68 contradiction(s) '{xs[0]['check']}': {xs[0].get('resolution', '')[:160]}",
                    "source": "state/fb68/contradictions.json", "needs": ["read state/fb68/contradictions.json"], "owner": xs[0].get("owner")})
    return out


def _intake_bot1(reg=None):
    """A new or rebuilt BOT 1 package is a queue item (keyed by its build time, so a rebuild is investigated again)."""
    out = []
    fh = ROOT / "state" / "fb691" / "handoff.json"
    if fh.exists():
        b = json.loads(fh.read_text())["generated"]
        out.append({"kind": "bot1_package", "contract": "FD-691", "key": f"bot1:FD-691:{b}", "question": f"BOT 1 package FD-691 (built {b}): does it pass intake, and what does it change?",
                    "source": "state/fb691/handoff.json", "needs": ["read state/fb691/handoff.json"]})
    cs = sorted((ROOT / "state" / "reality").glob("consensus_*.json"))
    if cs:
        b = max(json.loads(p.read_text())["built"] for p in cs if p.name != "consensus_summary.json")
        out.append({"kind": "bot1_package", "contract": "FB57", "key": f"bot1:FB57:{b}", "question": f"BOT 1's consensus interface (built {b}): does it pass intake, and does it change the expectations hypothesis?",
                    "source": "state/reality/consensus_*.json", "needs": ["read state/reality/consensus_NVDA.json"]})
    fd = ROOT / "state" / "fb70" / "handoff.json"
    if fd.exists():
        from . import bot1ideas as BI
        f = BI.families(reg)
        for det, x in sorted(f.get("families", {}).items()):
            if not x["pending"]:
                continue  # every idea in the family already has a verdict and is unchanged since
            out.append({"kind": "bot1_ideas", "detector": det, "name": x["name"], "key": f"fd70:{det}:{f['generated']}",
                        "question": f"BOT 1 sent {x['ideas']} FD-70 ideas from detector {det} ({x['name']}): keep, reject or needs data?",
                        "source": "state/fb70/handoff.json", "needs": ["read state/fb70/handoff.json"]})
    return out


def _intake_challenges(reg):
    """The challenge cycle: each registered challenge not yet run becomes part of one queue item per conclusion."""
    from . import challenge as CH
    done = {e["key"] for e in reg.of_type("TEST_RESULT")}
    by = {}
    for cid, sp in CH.CHALLENGES.items():
        if cid not in done:
            by.setdefault(sp["target"], []).append(cid)
    return [{"kind": "challenge", "target": t, "challenges": cs, "conclusion": CH.CHALLENGES[cs[0]]["conclusion"], "key": f"challenge:{t}:{','.join(cs)}",
             "question": f"Challenge cycle: does '{CH.CHALLENGES[cs[0]]['conclusion']}' ({t}) survive {len(cs)} registered challenges (mean reversion, time, placebo, confounders)?",
             "source": "tools/fb71/challenge.py", "needs": ["read state/fb71/panel.json.gz"]} for t, cs in sorted(by.items())]


def _intake_causal(reg):
    from . import causal as CA
    done = {e["key"] for e in reg.of_type("TEST_RESULT")}
    return [{"kind": "causal", "chain": cid, "key": f"causal:{cid}:{CA.spec_hash(cid)}", "question": f"Causal chain {cid}: {ch['name']}: which links can be measured, and do they hold?",
             "source": "tools/fb71/causal.py", "needs": ["read state/fb71/panel.json.gz", "read state/macro.json"]} for cid, ch in CA.CHAINS.items() if cid not in done]


def _intake_fb72(reg):
    """BOT 3's review request becomes a queue item once its branch is fetched; it supersedes the deferral Q71-0042."""
    from . import fb72review as RV
    if any(e["key"].startswith("FB72R-") for e in reg.of_type("TEST_RESULT")):
        return []
    try:
        c = RV.ref_commit()
    except RV.Missing:
        return []
    return [{"kind": "fb72_review", "key": f"fb72-review:{c[:7]}", "supersedes": ["Q71-0042"],
             "question": f"Review BOT 3's FB72 evidence packages PKG-FB72-C1 and PKG-FB72-C2 (claude-3/fb72 at {c[:7]}) with separate code, and record their bearing on H71-0005",
             "source": "coordination M-0102, M-0115", "needs": ["read state/fb71/panel.json.gz"]}]


def refresh_agenda(reg: Registry) -> list:
    """Add newly found items to the registry (by key), then rank everything not yet done."""
    known = {a.get("key"): a for a in reg.agenda().values()}
    items = _intake_challenges(reg) + _intake_causal(reg) + _intake_fb72(reg) + _intake_fb72_followup(reg) + _intake_contradictions() + _intake_bot1(reg) + [i for i in AG.intake() if i["kind"] != "contradiction"]
    items = [i for i in items if not (i["kind"] == "earnings_quality" and not E.nonfinancial(E.company(i["cik"])))]
    for i in items:
        if i["key"] not in known:
            sc = AG.score(i)
            aid = reg.agenda_add({**i, "tier": sc["tier"], "score": sc["score"], "criteria": sc["criteria"], "origin": "self-generated (intake scan)"})
            reg.agenda_status(aid, AG.approve(i), "policy check at intake")
    open_ = [a for a in reg.agenda().values() if a.get("status") in ("APPROVED", "PROPOSED")]
    return sorted(open_, key=lambda a: (a["tier"], -a["score"], a["id"]))


def investigate(item: dict, reg: Registry, ctx: dict, inv_dir=MEM.INV) -> dict:
    inv_id = reg.next_id("INV71")
    ctx["inv_id"] = inv_id
    t0 = datetime.now(timezone.utc).isoformat(timespec="seconds")
    reg.agenda_status(item["id"], "IN PROGRESS", f"selected by the loop as {inv_id}")
    retrieved = _atlas(item["question"])
    prior = MEM.recall(item["question"], None, reg, inv_dir)
    from . import lessons as LS
    consulted = LS.relevant(item, reg)  # lessons from earlier failures, read before the investigation starts
    ctx["lessons"] = consulted
    try:
        res = PROGRAMS[item["kind"]](item, reg, ctx)
        stop = "question answered within budget" if res.get("conclusion") else "no conclusion"
    except PermissionError as e:
        res, stop = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "conclusion": f"stopped: {e}", "confidence": "n/a"}, "permission"
    except Exception as e:  # noqa: BLE001 - a failed investigation is recorded and its item blocked, never left half-done
        res, stop = {"evidence": [], "missing": [], "next": [], "hypotheses": [], "conclusion": f"stopped by an error: {type(e).__name__}: {e}", "confidence": "n/a",
                     "mistakes": [f"{type(e).__name__}: {e}"]}, "error"
    ev = [x for x in res.get("evidence", []) if x]
    chain = [{"step": s, "note": n} for s, n in zip(STEPS, [
        item["question"], f"tier {item['tier']} score {item['score']}: " + json.dumps(item.get("criteria", {})),
        f"FB68 retrieval: {retrieved}; memory: {len(prior['prior_hypotheses'])} prior hypotheses, {len(prior['prior_investigations'])} prior investigations, {len(prior['recorded_failures'])} recorded failures; "
        f"lessons consulted: {', '.join(x['key'] for x in consulted) or 'none matched'}",
        "; ".join(res.get("missing", [])) or "none beyond the stated biases",
        " | ".join(res.get("explanations", [])[:4]), " | ".join(res.get("findings", [])[:4]),
        " | ".join(res.get("contradictory", [])[:3]) or "none found in the allowed sources",
        res.get("implications", "none: research only"), res.get("confidence", ""), ", ".join(h for h in res.get("hypotheses", []) if h) or "none",
        " | ".join(n["question"] for n in res.get("next", [])) or "none", f"registry + state/fb71/investigations/{inv_id}.json", "recall index updated", stop])]
    rec = {"id": inv_id, "kind": item["kind"], "agenda_id": item["id"], "selected_by": "the loop, from its own approved queue (highest tier, then score)",
           "started": t0, "ended": datetime.now(timezone.utc).isoformat(timespec="seconds"), "question": item["question"],
           "original_hypothesis": res.get("hypotheses") or None, "signature": item.get("mechanism"), "reasoning_chain": chain,
           "sources": sorted({x["source"].split(" via ")[-1] if "via" in x["source"] else x["source"] for x in ev} | {item.get("source", "")}),
           "verified_facts": ev, "assumptions": res.get("missing", []), "counterarguments": res.get("contradictory", []),
           "conclusion": res.get("conclusion"), "test_outcomes": res.get("test"), "mistakes": res.get("mistakes", []),
           "lessons": [res["lesson"]] if res.get("lesson") else [], "future_questions": [n["question"] for n in res.get("next", [])],
           "retrieved_notes": retrieved, "memory_recall": prior, "confidence": res.get("confidence"), "stop_reason": stop,
           "analogy": res.get("analogy"), "debate": res.get("debate"), "redteam": res.get("redteam"), "supersedes": res.get("supersedes"),
           "lessons_consulted": consulted, "lessons_applied": res.get("lessons_applied", [])}
    MEM.save(inv_id, rec, inv_dir)
    reg.append("INVESTIGATION", inv_id, {"agenda_id": item["id"], "kind": item["kind"], "conclusion": rec["conclusion"], "confidence": rec["confidence"],
                                         "hypotheses": res.get("hypotheses", []), "stop_reason": stop})
    reg.agenda_status(item["id"], "BLOCKED" if stop == "error" else "DONE", f"{inv_id}: {str(rec['conclusion'])[:160]}")
    for n in res.get("next", []):
        if n["key"] not in {a.get("key") for a in reg.agenda().values()}:
            sc = AG.score(n)
            aid = reg.agenda_add({**n, "tier": sc["tier"], "score": sc["score"], "criteria": sc["criteria"], "origin": f"proposed by {inv_id}"})
            st = "DEFERRED" if n["kind"] == "owner_question" else AG.approve(n)
            reg.agenda_status(aid, st, "handoff or data request (outside the loop's scope)" if st == "DEFERRED" else "policy check")
    return rec


def run(n: int = None, reg: Registry = None, inv_dir=MEM.INV) -> dict:
    reg = reg or Registry()
    budget = policy.Budget(**({"max_investigations_per_run": n} if n else {}))
    ctx = {"budget": budget}
    done = []
    from . import lessons as LS
    LS.harvest(reg)  # new failures since the last run become lessons before anything is investigated
    done_ids = {e["data"].get("agenda_id") for e in reg.of_type("INVESTIGATION")}
    for a in reg.agenda().values():  # an item left IN PROGRESS by an interrupted run is resumed, with the interruption on record
        if a.get("status") == "IN PROGRESS" and a["id"] not in done_ids:
            reg.agenda_status(a["id"], "APPROVED", "the previous run stopped before recording this investigation; resumed (its partial events stay on record)")
    while True:
        queue = refresh_agenda(reg)
        approved = [a for a in queue if a.get("status") == "APPROVED"]
        if not approved:
            budget.stopped = budget.stopped or "no approved item left in the queue"
            break
        if not budget.take("investigations"):
            break
        rec = investigate(approved[0], reg, ctx, inv_dir)
        done.append({"id": rec["id"], "kind": rec["kind"], "question": rec["question"], "conclusion": rec["conclusion"]})
    reg.append("RUN", f"RUN-{len(reg.of_type('RUN')) + 1}", {"investigations": [d["id"] for d in done], "stopped": budget.stopped, "budget": budget.used})
    return {"investigations": done, "stopped": budget.stopped, "used": budget.used, "registry": reg.verify()}
