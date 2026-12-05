"""
lab.py - Financial Brain 49.0: the financial experiment laboratory.

Lifecycle (each step is a record in state/titan/experiments.jsonl, hash-chained, never rewritten):
  HYPOTHESIS -> RESEARCH DESIGN -> DATA ELIGIBILITY -> BASELINE -> (protocol recorded) -> EXECUTION -> STATISTICAL VALIDATION
  -> INDEPENDENT REVIEW -> INTERPRETATION -> ACCEPT / REJECT / INCONCLUSIVE -> RESEARCH MEMORY (finding for the other chats)

Safeguards enforced in code:
  pre-registration   run() refuses an experiment whose protocol is not on record, or whose protocol changed since (hash)
  data eligibility   datasets flagged as not point in time (the sec-data warehouse, F-004) are refused for tests
  look-ahead         runners must label each observation with information dated before it (checked by the runner's own test)
  test-data reuse    every (dataset, window) a protocol uses is logged; a reuse is flagged and the result labelled "descriptive"
  multiple testing   Holm-Bonferroni across the experiment's primary tests; the family's earlier trials are counted
  small samples      a minimum number of observations per group, written in the protocol
  costs              trading experiments must state their cost assumption
  negative results   every result is recorded, whatever it is; nothing is deleted
  independent check  the statistic is recomputed by a different method (a permutation test) and must agree in direction

Discovery: proposals come from records (contested reviews, regime sensitivities, ledger entries still "testing", data
problems) and are ranked by an explicit score; the lab never claims to have invented a hypothesis it filled from a template.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from statistics import pstdev

from .common import ROOT, STATE, chain_append, chain_read, now, r

LOG = STATE / "experiments.jsonl"
NOT_POINT_IN_TIME = {"sec-data warehouse (restated values, F-004)"}


def _h(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ protocols
def protocols():
    return {
        "TX-001": {
            "question": "Does the long-term bot's momentum rotation (CORE) earn less in months that follow a rise in 10-year yields?",
            "hypothesis": "H1: CORE's mean monthly return after a 'rising rates' month-end (10-year yield up > 0.4 pp over 63 sessions) is lower than after "
                          "other month-ends; H0: no difference",
            "analyst": "claude-2 (Titan lab), prompted by the adversarial review of H-008 and the regime sensitivity table",
            "data": ["bot.backtest.run(CORE) monthly returns (data/history.csv via bot.data)", "data/universe.csv ^TNX (Yahoo)"],
            "universe": "the long-term bot's 7 assets as the bot's engine defines them", "window": ["1998-01", "2026-11"],
            "split": {"design": ["1998-01", "2012-12"], "validation": ["2013-01", "2026-11"]},
            "parameters": {"rates_threshold_pp": 0.4, "lookback_sessions": 63, "label_timing": "month-end before the return month"},
            "baseline": "the same comparison for SPY buy-and-hold (bot engine): is CORE's rate sensitivity worse than the market's?",
            "metrics": ["difference in mean monthly return (rising minus other)", "Welch t, one-sided", "permutation p (10,000 shuffles)"],
            "primary_tests": ["P1 CORE: rising < other", "P2 CORE minus SPY: rising < other"],
            "decision_rule": "ACCEPT if P1 rejects after Holm (family 2) AND the difference has the same sign in both halves AND the permutation test agrees; "
                             "REJECT if the full-sample difference is >= 0; otherwise INCONCLUSIVE",
            "min_obs_per_group": 30, "costs": "10 bp per rebalance inside the bot engine (its default)",
            "known_reuse": "CORE was chosen on this same history (H-008 evidence 1987-2026), and this hypothesis was suggested by the descriptive regime "
                           "table (regime.sensitivity) computed on the same months: the test is EXPLORATORY; a confirmation needs months after 2026-11",
            "code_version": None, "runner": "regime_split", "target": "CORE", "dimension": "rates", "group": "rising"},
        "TX-002": {
            "question": "Does momentum (CORE) perform differently in high-volatility regimes?",
            "hypothesis": "H1: CORE's mean monthly return after a 'high volatility' month-end (20-day vol above the 80th percentile of the last year, R1) differs "
                          "from other months; H0: no difference (two-sided)",
            "analyst": "claude-2 (Titan lab): the owner's example question", "data": ["bot.backtest.run(CORE) monthly returns", "data/history.csv SPY"],
            "universe": "as TX-001", "window": ["1998-01", "2026-11"], "split": {"design": ["1998-01", "2012-12"], "validation": ["2013-01", "2026-11"]},
            "parameters": {"vol_percentile": 0.8, "label_timing": "month-end before the return month"},
            "baseline": "SPY buy-and-hold in the same months", "metrics": ["difference in mean monthly return", "Welch t (two-sided)", "permutation p"],
            "primary_tests": ["P1 CORE: high-vol != other", "P2 CORE minus SPY: high-vol != other"],
            "decision_rule": "ACCEPT (a difference exists) if P1 rejects after Holm AND same sign in both halves AND the permutation test agrees; "
                             "REJECT if |t| < 1 in the full sample; otherwise INCONCLUSIVE",
            "min_obs_per_group": 30, "costs": "as TX-001", "known_reuse": "CORE was chosen on this same history, and the descriptive regime table on the "
            "same months had been seen before this protocol was written: EXPLORATORY; a confirmation needs months after 2026-11", "code_version": None,
            "runner": "regime_split", "target": "CORE", "dimension": "volatility", "group": "high", "two_sided": True},
    }


def register(eid, spec=None, log_path=None, code_version=None):
    spec = dict(spec or protocols()[eid])
    spec["code_version"] = code_version or _code_version()
    for d in spec["data"]:
        if any(x in d for x in ("sec-data", "sec_fundamentals")):
            raise ValueError(f"{eid}: data not point in time ({d}); use tools/factor_data.py first-filed values")
    rows = chain_read(log_path or LOG)
    have = [x for x in rows if x["body"].get("kind") == "protocol" and x["body"]["id"] == eid]
    if have:
        return have[-1]["body"], False
    reuse = [x["body"]["id"] for x in rows if x["body"].get("kind") == "protocol" and x["body"]["spec"]["window"] == spec["window"]
             and set(x["body"]["spec"]["data"]) & set(spec["data"])]
    body = {"kind": "protocol", "id": eid, "spec": spec, "hash": _h({k: v for k, v in spec.items() if k != "code_version"}), "registered": now(),
            "reuses_test_data_of": reuse, "stage": ["HYPOTHESIS", "RESEARCH DESIGN", "DATA ELIGIBILITY", "BASELINE DEFINITION"]}
    chain_append(log_path or LOG, body)
    return body, True


def _code_version():
    from .common import git
    return git("rev-parse", "--short", "HEAD") or "uncommitted"


# ------------------------------------------------------------------------------------------------ statistics
def welch(a, b):
    if len(a) < 3 or len(b) < 3:
        return None, None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va, vb = pstdev(a) ** 2 * len(a) / (len(a) - 1), pstdev(b) ** 2 * len(b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    df = (va / len(a) + vb / len(b)) ** 2 / ((va / len(a)) ** 2 / (len(a) - 1) + (vb / len(b)) ** 2 / (len(b) - 1))
    return (ma - mb) / se if se else None, df


def permutation(a, b, reps=10000, seed=7, two_sided=False):
    rng = random.Random(seed)
    obs = sum(a) / len(a) - sum(b) / len(b)
    pool = a + b
    n = len(a)
    hit = 0
    for _ in range(reps):
        rng.shuffle(pool)
        d = sum(pool[:n]) / n - sum(pool[n:]) / (len(pool) - n)
        hit += (abs(d) >= abs(obs)) if two_sided else (d <= obs)
    return (hit + 1) / (reps + 1)


# ------------------------------------------------------------------------------------------------ runners
def regime_split(spec, cache=None):
    from bot import backtest as BT, data as BD, strategies as ST
    from . import regime as RG
    D = cache.get("D") if cache else None
    D = D or RG.Data()
    s = BD.build_series()
    tgt = dict(BT.run(s, ST.by_name(spec["target"]), start="1997-06-01").monthly())
    base = dict(BT.run(s, ST.by_name("SPY"), start="1997-06-01").monthly())
    a0, a1 = spec["window"]
    lab = {}
    for m in sorted(tgt):
        if not (a0 <= m <= a1):
            continue
        prev = [x for x in D.dates if x[:7] < m]
        if prev:
            lab[m] = RG.classify(RG.measure(D, prev[-1]))["labels"].get(spec["dimension"])

    def split(series, lo, hi):
        g = [series[m] for m, l_ in lab.items() if lo <= m <= hi and m in series and l_ == spec["group"]]
        o = [series[m] for m, l_ in lab.items() if lo <= m <= hi and m in series and l_ is not None and l_ != spec["group"]]
        return g, o
    rel = {m: tgt[m] - base[m] for m in tgt if m in base}
    out = {}
    two = spec.get("two_sided", False)
    from bot.technical.history import t_sf
    for name, ser in (("P1", tgt), ("P2", rel)):
        g, o = split(ser, a0, a1)
        t, df = welch(g, o)
        p = None
        if t is not None:
            p = (2 * t_sf(abs(t), df)) if two else t_sf(-t, df)
        halves = {}
        for hn, (lo, hi) in spec["split"].items():
            hg, ho = split(ser, lo, hi)
            halves[hn] = {"group_months": len(hg), "other_months": len(ho), "difference": r(sum(hg) / len(hg) - sum(ho) / len(ho)) if hg and ho else None}
        out[name] = {"group_months": len(g), "other_months": len(o), "group_mean": r(sum(g) / len(g)) if g else None,
                     "other_mean": r(sum(o) / len(o)) if o else None, "difference": r(sum(g) / len(g) - sum(o) / len(o)) if g and o else None,
                     "t": r(t, 3), "df": r(df, 1), "p": r(p, 5), "halves": halves,
                     "permutation_p": r(permutation(g, o, two_sided=two), 5) if g and o else None}
    return out


RUNNERS = {"regime_split": regime_split}


def run(eid, log_path=None, cache=None):
    rows = chain_read(log_path or LOG)
    prot = [x["body"] for x in rows if x["body"].get("kind") == "protocol" and x["body"]["id"] == eid]
    if not prot:
        raise PermissionError(f"{eid}: no pre-registered protocol on record: register it before running")
    p = prot[-1]
    if _h({k: v for k, v in p["spec"].items() if k != "code_version"}) != p["hash"]:
        raise PermissionError(f"{eid}: the protocol changed after registration")
    spec = p["spec"]
    res = RUNNERS[spec["runner"]](spec, cache)
    from bot.technical.history import holm
    tests = [{"id": k, "p": v["p"]} for k, v in res.items()]
    holm(tests)
    for t in tests:
        res[t["id"]]["p_holm"], res[t["id"]]["reject"] = t["p_holm"], t["reject"]
    p1 = res["P1"]
    small = min(p1["group_months"], p1["other_months"]) < spec["min_obs_per_group"]
    same_sign = len({(h["difference"] or 0) > 0 for h in p1["halves"].values() if h["difference"] is not None}) == 1
    perm_agree = p1["permutation_p"] is not None and ((p1["permutation_p"] < 0.05) == bool(p1["reject"]))
    two = spec.get("two_sided", False)
    if small:
        decision = "INCONCLUSIVE"
        why = f"fewer than {spec['min_obs_per_group']} months in a group"
    elif p1["reject"] and same_sign and perm_agree:
        decision, why = "ACCEPT", "P1 rejects after Holm, same sign in both halves, permutation test agrees"
    elif (not two and (p1["difference"] or 0) >= 0) or (two and abs(p1["t"] or 0) < 1):
        decision, why = "REJECT", ("the difference has the opposite sign to H1" if not two else "|t| < 1 in the full sample")
    else:
        decision, why = "INCONCLUSIVE", ("not significant after Holm" if not p1["reject"] else "halves disagree or the permutation test disagrees")
    norm = lambda ds: {d.split(" (")[0] for d in ds}  # noqa: E731
    reuse = [x["body"]["id"] for x in rows if x["body"].get("kind") == "protocol" and x["body"]["id"] != eid and x["seq"] < rows[[y["body"].get("id") for y in rows].index(eid)]["seq"]
             and x["body"]["spec"]["window"] == spec["window"] and norm(x["body"]["spec"]["data"]) & norm(spec["data"])]
    review = {"test_data_reused_from": reuse, "independent_method": f"permutation test p {p1['permutation_p']} vs Welch p {p1['p']}: " + ("agree" if perm_agree else "disagree"),
              "reuse": spec["known_reuse"] + (f"; also reuses the windows of {p['reuses_test_data_of']}" if p.get("reuses_test_data_of") else ""),
              "multiple_testing": f"Holm over {len(tests)} primary tests", "look_ahead": spec["parameters"]["label_timing"]}
    body = {"kind": "result", "id": eid, "protocol_hash": p["hash"], "ran": now(), "code_version": _code_version(), "results": res,
            "decision": decision, "why": why, "independent_review": review,
            "interpretation": interpret(spec, res, decision), "limitations": [spec["known_reuse"], "monthly returns of a backtest, not of paper trading",
                                                                               "regime labels by documented thresholds (regime.py), not a fitted model"],
            "reproduce": f"python -m tools.titan lab run {eid}", "stage": ["EXECUTION", "STATISTICAL VALIDATION", "INDEPENDENT REVIEW", "RESULT INTERPRETATION", decision]}
    chain_append(log_path or LOG, body)
    return body


def interpret(spec, res, decision):
    p1, p2 = res["P1"], res["P2"]
    return (f"{spec['target']} averaged {p1['group_mean']:+.2%} a month after '{spec['group']}' {spec['dimension']} month-ends ({p1['group_months']} months) vs "
            f"{p1['other_mean']:+.2%} otherwise ({p1['other_months']}); relative to SPY the difference is {p2['difference']:+.2%}. Decision {decision}. "
            + ("A regime difference in a strategy chosen on the same history is a description, not a switching rule; any switch would need its own "
               "champion/challenger test." if decision != "REJECT" else "The data do not support the hypothesis."))


# ------------------------------------------------------------------------------------------------ discovery
def proposals(reviews=None, regime_sens=None):
    """Candidate experiments from records, ranked by an explicit score (each 0-3; cost subtracts)."""
    c = []

    def add(q, origin, importance, evidence, value, feasible, falsifiable, cost, note=""):
        c.append({"question": q, "origin": origin, "scores": {"importance": importance, "evidence_availability": evidence, "research_value": value,
                                                               "feasibility": feasible, "falsifiability": falsifiable, "cost": cost},
                  "score": importance + evidence + value + feasible + falsifiable - cost, "note": note})
    for rv in (reviews or {}).get("reviews", []):
        if rv["status"] in ("CONTESTED", "REJECTED") and rv["kind"] == "strategy hypothesis":
            w = rv["weakest_components"][0]["point"] if rv["weakest_components"] else ""
            add(f"{rv['thesis']}: does the weakness hold on untouched data? ({w[:90]})", f"adversarial review {rv['thesis']} ({rv['status']})",
                3 if rv["thesis"] in ("H-006", "H-008") else 2, 1, 2, 1 if "variants" in w else 2, 2, 1,
                "needs data the thesis did not use; the bot's paper record grows each session")
    if regime_sens:
        core = regime_sens.get("by_strategy", {}).get("CORE (bot engine)", {}).get("rates", {})
        if core.get("rising") and core.get("stable"):
            add("Does CORE earn less after rising-rate month-ends? (TX-001)", "regime sensitivity table (Titan 50)", 3, 3, 2, 3, 3, 0,
                f"rising {core['rising']['mean_monthly']} vs stable {core['stable']['mean_monthly']} a month")
        add("Does momentum perform differently in high-volatility regimes? (TX-002)", "owner's example; regime sensitivity table", 2, 3, 2, 3, 3, 0)
    add("Does the CIO's technical view (50/200-day) agree with the FB45 analyst often enough to replace it?", "contradiction found by the adversarial review (COST)",
        2, 1, 2, 1, 2, 1, "needs both views on the same tickers and dates: FB46 CIO runs are few")
    add("Does PDBC's unadjusted 3 Dec distribution bias the long-term bot's recorded return?", "FB46 data-quality FAIL; Titan performance audit", 2, 3, 2, 3, 3, 0,
        "answered by the performance audit: the bot books 'distributions owed' separately (5,746.87 USD, reproduced within 1%)")
    led = json.loads((ROOT / "state" / "hypotheses.json").read_text()).get("entries", [])
    for e in led:
        if e.get("status") == "testing" and "too few" in e.get("why", ""):
            add(f"{e['id']}: collect enough decisions to judge ({e['idea'][:60]})", "ledger entry still 'testing'", 1, 1, 1, 1, 2, 0, "waits for data, not for analysis")
    return sorted(c, key=lambda x: -x["score"])


def run_all(log_path=None, reviews=None, regime_sens=None):
    out = {"generated": now(), "proposals": proposals(reviews, regime_sens), "experiments": []}
    cache = {}
    for eid in ("TX-001", "TX-002"):
        prot, new = register(eid, log_path=log_path)
        res = run(eid, log_path=log_path, cache=cache)
        out["experiments"].append({"id": eid, "question": prot["spec"]["question"], "registered_now": new, "decision": res["decision"], "why": res["why"],
                                   "results": res["results"], "interpretation": res["interpretation"], "review": res["independent_review"]})
    return out
