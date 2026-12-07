"""
decide.py - applies the preregistered gates (specs.PROTOCOL) to the lab's numbers. Nothing here reads a return: it
reads data/fb72/dev/results.json and data/fb72/eval/results.json and writes verdicts, failure analyses and the
evaluation preregistration. Approval states are separate: a strategy can be approved for ADDITIONAL RESEARCH, never for
trading (that needs the owner).

Failure analysis separates SUPPORTED causes (a number in the results shows it) from HYPOTHESES (a possible reason the
results do not test). Nothing is explained after the fact as if it had been measured.
"""
from __future__ import annotations

from . import risk as RK, specs as SP, stats as ST  # noqa: F401 (SP: the gates quoted in eval_plan)

DEV_T, EVAL_T, ALPHA_T, DSR_MIN = 1.5, 2.0, 1.5, 0.95


def _sgn(x, s):
    return x is not None and x * s > 0


def dev_gate(key: str, s: dict, control: dict | None = None) -> dict:
    sid = key.split(":")[0]
    sign = s["sign_predicted"]
    ne = s["net_excess"]
    checks = []

    def c(name, ok, value):
        checks.append({"check": name, "ok": bool(ok), "value": value})
    t = ne.get("t")
    c(f"mean net excess has the predicted sign ({'+' if sign > 0 else '-'})", _sgn(ne.get("mean"), sign), ne.get("mean"))
    c("Newey-West |t| >= 1.5 in that direction", t is not None and t * sign >= DEV_T, t)
    hv = s.get("halves") or {}
    c("same sign in both development halves", all(_sgn(h.get("mean"), sign) for h in hv.values()) and len(hv) == 2,
      {k: h.get("mean") for k, h in hv.items()})
    fr = ((s.get("factor_regression") or {}).get("coef") or {}).get("alpha") or {}
    c("factor alpha has the predicted sign", _sgn(fr.get("b"), sign), fr)
    pl = (s.get("placebo") or {}).get("percentile")
    c("placebo: beats 90% of random portfolios (avoid list: below 10%)", pl is not None and (pl >= 0.90 if sign > 0 else pl <= 0.10), pl)
    if sid == "H72-05" and control is not None:
        c("beats crashed stocks without the fundamental filter", (ne.get("mean") or 0) > ((control.get("net_excess") or {}).get("mean") or 0),
          {"strategy": ne.get("mean"), "control": (control.get("net_excess") or {}).get("mean")})
    ok = all(x["ok"] for x in checks)
    if ok:
        verdict = "ADVANCE TO EVALUATION"
    elif checks[0]["ok"] and [x["check"] for x in checks if not x["ok"]] == [checks[1]["check"]]:
        verdict = "DEV INCONCLUSIVE"           # protocol: right sign, |t| < 1.5, nothing else fails
    else:
        verdict = "DEV FAILED"
    return {"strategy": sid, "verdict": verdict, "checks": checks, "goes_to_evaluation": ok}


def failure_analysis(sid: str, s: dict, gate: dict, window: str) -> dict:
    sign = s["sign_predicted"]
    sup, hyp = [], []
    failed = [x["check"] for x in gate["checks"] if not x["ok"]]
    ne = s["net_excess"]
    ge = s.get("gross_excess") or {}
    if ne.get("mean") is not None and ge.get("mean") is not None and _sgn(ge["mean"], sign) and not _sgn(ne["mean"], sign):
        sup.append(f"costs: gross excess {ge['mean']:+.4f}/month had the predicted sign, net {ne['mean']:+.4f} did not "
                   f"(cost drag {s.get('cost_drag_per_month') or 0:.4f}/month)")
    fr = (s.get("factor_regression") or {}).get("coef") or {}
    big = [(k, v["b"], v["t"]) for k, v in fr.items() if k != "alpha" and abs(v.get("t") or 0) >= 2]
    if big:
        sup.append("factor exposure: " + ", ".join(f"{k} beta {b:+.2f} (t {t:+.1f})" for k, b, t in big) +
                   f"; alpha {fr.get('alpha', {}).get('b', 0):+.4f} (t {fr.get('alpha', {}).get('t', 0):+.2f})")
    by = s.get("by_year") or {}
    if by:
        ys = sorted(by.items(), key=lambda kv: kv[1]["mean"] * sign)
        worst, best = ys[0], ys[-1]
        sup.append(f"year by year: worst {worst[0]} ({worst[1]['mean']:+.4f}/month), best {best[0]} ({best[1]['mean']:+.4f}/month)")
    rg = s.get("regime") or {}
    if rg:
        sup.append("market regime (SPY vs its 10-month average): " + ", ".join(f"{k} {v.get('mean', 0):+.4f} (n {v.get('n')})" for k, v in rg.items()))
    lq = s.get("liquidity_newest_cohort") or {}
    if lq:
        sup.append("liquidity: " + ", ".join(f"{k} {v.get('mean') if v.get('mean') is None else round(v['mean'], 4)}" for k, v in lq.items()))
    if (s.get("empty_months") or 0) > 0:
        sup.append(f"{s['empty_months']} of {s['months']} months had no cohort with 10 names (held the universe instead)")
    sn = s.get("sector_neutral_gross_excess") or {}
    if sn.get("mean") is not None:
        sup.append(f"sector-neutral gross excess {sn['mean']:+.4f}/month (t {sn.get('t') if sn.get('t') is None else round(sn['t'], 2)})")
    hyp.append("the mechanism may be priced already (published anomaly, crowded) - NOT TESTED")
    hyp.append(f"{s['months']} months may be too few to see an effect of plausible size - a power limit, not evidence of absence")
    if sid in ("H72-01", "H72-03", "H72-04", "H72-14"):
        hyp.append("annual SEC values arrive late (filed 2-3 months after the year end); the market may react to the earnings "
                   "release before the 10-K - NOT TESTED (no release dates in the data)")
    return {"strategy": sid, "window": window, "failed_checks": failed, "supported_causes": sup, "hypotheses_not_tested": hyp,
            "rule": "supported = shown by a number in the results; hypotheses = possible reasons the results do not test"}


def decide_dev(res: dict, selection: dict) -> dict:
    out = {"gates": {}, "risk": {}, "execution": {}, "failures": {}, "advance": []}
    st = res["strategies"]
    for sid in selection["development"]:
        key = f"{sid}:base"
        s = st[key]
        ctrl = st.get(f"{SP_CONTROL.get(sid)}:control") if SP_CONTROL.get(sid) else None
        g = dev_gate(key, s, ctrl)
        out["gates"][sid] = g
        out["risk"][sid] = RK.review(sid, s)
        out["execution"][sid] = RK.execution(sid, s)
        if g["goes_to_evaluation"]:
            out["advance"].append(sid)
        else:
            out["failures"][sid] = failure_analysis(sid, s, g, "development")
    out["variants"] = {k: {"mean": v["net_excess"].get("mean"), "t": v["net_excess"].get("t")} for k, v in st.items()}
    return out


SP_CONTROL = {"H72-01": "H72-18", "H72-05": "H72-05-control"}


def eval_plan(selection: dict, dev_dec: dict, dev_res: dict) -> dict:
    plan = list(dev_dec["advance"])
    why = {s: "passed the development gate" for s in plan}
    if "H72-01" in selection["development"]:
        plan.append("H72-14")
        why["H72-14"] = "preregistered child of H72-01 (written before H72-01 was tested): one test on the evaluation window"
    for s in selection.get("confirmatory", []):
        plan.append(s)
        why[s] = "no free parameter and too few development observations: one confirmatory test"
    srs = []
    for k, v in dev_res["strategies"].items():
        n = v.get("net_excess") or {}
        if n.get("mean") is not None and n.get("sd"):
            srs.append(n["mean"] / n["sd"])
    return {"strategies": sorted(set(plan)), "why": why, "n_trials": dev_res["n_trials"] + len(set(plan) - set(dev_dec["advance"])),
            "trial_srs": srs, "gate": SP.PROTOCOL["evaluation_gate"], "window": SP.PROTOCOL["windows"]["evaluation"],
            "rule": "each strategy is run once, base definition only; no change after this file is recorded"}


def eval_gate(sid: str, s: dict, holm_row: dict) -> dict:
    sign = s["sign_predicted"]
    ne = s["net_excess"]
    checks = []

    def c(name, ok, value):
        checks.append({"check": name, "ok": bool(ok), "value": value})
    c("mean net excess has the predicted sign, Newey-West |t| >= 2.0", ne.get("t") is not None and ne["t"] * sign >= EVAL_T, {"mean": ne.get("mean"), "t": ne.get("t")})
    c("Holm-adjusted one-sided p < 0.05", holm_row.get("reject", False), holm_row.get("adjusted"))
    ds = (s.get("deflated_sharpe") or {}).get("dsr")
    c("deflated Sharpe probability >= 0.95", ds is not None and ds >= DSR_MIN, ds)
    fa = ((s.get("factor_regression") or {}).get("coef") or {}).get("alpha") or {}
    c("factor alpha with the predicted sign, |t| >= 1.5", fa.get("t") is not None and fa["t"] * sign >= ALPHA_T, fa)
    sm = (s.get("stress_25bp") or {}).get("mean")
    c("sign survives 25 bp per side", _sgn(sm, sign), sm)
    pl = (s.get("placebo") or {}).get("percentile")
    c("placebo: beats 95% (avoid list: below 5%)", pl is not None and (pl >= 0.95 if sign > 0 else pl <= 0.05), pl)
    ok = all(x["ok"] for x in checks)
    verdict = ("EVIDENCE IN ONE HELD-OUT WINDOW - APPROVED FOR ADDITIONAL RESEARCH ONLY" if ok else
               "EVAL INCONCLUSIVE" if checks[0]["value"]["mean"] is not None and _sgn(checks[0]["value"]["mean"], sign) else "EVAL FAILED")
    return {"strategy": sid, "verdict": verdict, "checks": checks, "trading_approval": "NOT APPROVED FOR TRADING"}


def decide_eval(res: dict) -> dict:
    st = res["strategies"]
    ps = {sid: s.get("p_one_sided") for sid, s in st.items()}
    H = ST.holm(ps)
    out = {"holm": H, "gates": {}, "risk": {}, "execution": {}, "failures": {}}
    for sid, s in st.items():
        g = eval_gate(sid, s, H.get(sid) or {})
        out["gates"][sid] = g
        out["risk"][sid] = RK.review(sid, s)
        out["execution"][sid] = RK.execution(sid, s)
        if not g["verdict"].startswith("EVIDENCE"):
            out["failures"][sid] = failure_analysis(sid, s, g, "evaluation")
    return out


def ledger_status(dev_v: str | None, eval_v: str | None) -> tuple:
    """The hypothesis ledger allows dead or testing from FB72 (never alive)."""
    if eval_v and eval_v.startswith("EVIDENCE"):
        return "testing", "passed one held-out window; needs forward evidence and the owner before anything else"
    if eval_v == "EVAL INCONCLUSIVE" or dev_v == "DEV INCONCLUSIVE":
        return "testing", "right sign, not enough evidence"
    return "dead", "failed its preregistered gate"


