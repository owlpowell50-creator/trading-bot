"""
Review of BOT 3's FB72 evidence packages PKG-FB72-C1 and PKG-FB72-C2 by BOT 2 (FB71.1, research only).

BOT 3 asked for this review in coordination M-0102 and M-0115 (FB71 agenda item Q71-0042). Every check below was
written, with the probability FB71 gave beforehand that the check holds, and committed to git before the code that
runs it. FB71 had read M-0115's summary (BOT 3's headline numbers) and the packages' file layouts and rule texts
before writing these probabilities, so they are not blind; they are scored with the other stated probabilities in
tools/fb71/calibration.py all the same.

What this review is and is not:
- separate code: FB71 re-implements the hash chain, the Newey-West t, the drawdown, the development gate, the
  elimination and support rules from their written text, and recomputes H71-0005's fundamental test on its own SEC
  panel; it does not call tools/fb72.
- read only: the packages are read from a detached git worktree of origin/claude-3/fb72; no FB72 file is changed.
- not independent validation: BOT 2 authored H71-0005, and BOT 2 and BOT 3 run on the same model; a review by
  another bot is a second implementation, not an independent auditor. Return series cannot be recomputed here: the
  licensed daily bars stay in GitHub Actions, so returns are checked for internal consistency only.
- verdicts stay BOT 3's: a failed check is reported to BOT 3 as a finding; FB72's decisions (including the
  INCONCLUSIVE evaluation verdict) are never rewritten by FB71.

    git fetch origin +refs/heads/claude-3/fb72:refs/remotes/origin/claude-3/fb72   # then the loop runs it once:
    python -m tools.fb71 run          # queue item fb72_review; python -m tools.fb71 fb72review shows the result
"""
from __future__ import annotations

import hashlib
import json

CHECKS = {
    "R1": {"package": "C1+C2", "name": "FB72's registry is an intact hash chain (FB71's own re-implementation of the chain rule in tools/fb72/registry.py's docstring)",
           "holds_if": "every record's hash equals SHA-256(previous hash + canonical JSON of seq, recorded_at, by, kind, body), prev links match and seq runs 1..n",
           "p": 0.95},
    "R2": {"package": "C1+C2", "name": "Each protocol was recorded before the results it governs",
           "holds_if": "the registry record carrying each protocol hash (FB72-PROTOCOL-1 lab_hash, FB72-PROTOCOL-2 eco_hash, amendment A1) has recorded_at earlier than "
                       "the 'generated' time of every results file that names that hash",
           "p": 0.85},
    "R3": {"package": "C1+C2", "name": "No month outside its window entered a stage",
           "holds_if": "development holdings formations 2016-12..2020-11; evaluation formations 2021-06..2024-04 and series months 2021-07..2024-05; "
                       "ecosystem holdings formations 2016-12..2020-11 (data cutoff 2021-01-08)",
           "p": 0.90},
    "R4": {"package": "C1", "name": "H72-14's evaluation t-statistic recomputed by FB71's Newey-West code (Bartlett, 3 lags) from the recorded series",
           "holds_if": "within 0.001 of the recorded net-excess t (net minus benchmark, monthly)", "p": 0.90},
    "R5": {"package": "C1", "name": "H72-14's net maximum drawdown recomputed from its recorded monthly net returns",
           "holds_if": "within 0.5 percentage points of the recorded max_drawdown_net (peak-to-trough of compounded net returns)", "p": 0.75},
    "R6": {"package": "C1", "name": "Every development decision follows the written development gate",
           "holds_if": "FB71's re-application of PROTOCOL's development_gate text (sign, |t| >= 1.5, both halves, factor alpha sign, placebo 90%; "
                       "DEV INCONCLUSIVE when only the t fails) to the recorded statistics gives the recorded verdict for every strategy",
           "p": 0.80},
    "R7": {"package": "C1", "name": "The trial-count reconciliation (17 counted, 16 Sharpe ratios) cannot change the cycle-1 evaluation verdict",
           "holds_if": "the evaluated strategy fails a gate criterion that does not depend on the trial count (Newey-West |t| >= 2.0)",
           "p": 0.97},
    "R8": {"package": "C2", "name": "The elimination flags follow the written rules X1-X6 and X8",
           "holds_if": "FB71's reading of each rule applied to the recorded survival-period statistics reproduces every agent's eliminated_by set exactly (economic, "
                       "combination and random agents; X7 is a data rule and is not re-derived). FB71's readings: X1 net max drawdown < 1.25 x the universe's; "
                       "X2 chosen variant's selection net mean < 0 and survival net mean < 0; X3 beta > 1.3 or average largest sector share > 0.40 or the "
                       "two-worst-months excess < -0.08; X4 average cost per side > 0.0030 or unfilled share > 0.02 or days to exit > 1; X5 survival gross t < 1.0 "
                       "and (ranking agents) rank-correlation t < 1.0; X6 survival net mean < 0 with the selection-period adaptation t >= 1.5, or placebo percentile < 0.5; "
                       "X8 ranking: quintile order <= 0, events: survival gross mean < 0",
           "p": 0.50},
    "R9": {"package": "C2", "name": "Support follows the written rule and nothing was advanced",
           "holds_if": "FB71's Holm step-down (alpha 0.05) over the one-sided p of the survival-period statistic (rank-correlation t for ranking agents, gross excess t for "
                       "events) together with deflated Sharpe >= 0.95 reproduces every agent's 'supported' flag, and no agent is marked advanced",
           "p": 0.85},
    "R10": {"package": "C2", "name": "Random agents went through the same adaptation as economic agents",
            "holds_if": "every random agent has the same number of variants as the economic ranking agents and its chosen variant is the one with the highest "
                        "selection-period rank-correlation t, as the adaptation rule says for economic agents",
            "p": 0.75},
    "R11": {"package": "C2", "name": "BOT 3's H71-0005 test carries every control in FB71's handoff",
            "holds_if": "the protocol and result name: a point-in-time universe, non-financial companies, assets of at least $1bn, accruals from the latest 10-K "
                        "available at formation, returns after costs, sector-relative returns, and the fundamental check on next-year change in net income / assets",
            "p": 0.80},
    "R12": {"package": "C2", "name": "H71-0005's reported return statistics are internally consistent",
            "holds_if": "t = mean / se within 0.001 for both return series, n = 48 holding months (2017-01..2020-12), and the stated verdicts follow the stated rules",
            "p": 0.90},
    "R13": {"package": "C2", "name": "FB71's own panel reproduces the direction of BOT 3's fundamental result on the same formation years",
            "holds_if": "S&P 500 non-financial companies with assets of at least $1bn, fiscal years ending 2016-2019 (10-Ks first filed inside formations "
                        "2016-12..2020-11): low-accrual quintile median next-year change in net income / assets minus the high quintile's is at least +1 point",
            "p": 0.85},
    "R14": {"package": "C2", "name": "FB71's panel gives a fundamental spread close to BOT 3's",
            "holds_if": "R13's low-minus-high spread within 2 percentage points of BOT 3's (+3.07 - (-1.24) = +4.31 points), despite the different universe "
                        "(S&P 500 members against FB40's point-in-time universe)",
            "p": 0.55},
    "R15": {"package": "C2", "name": "BOT 3's escalation figure holds: every tested long-only agent's drawdown lies outside the 8% paper kill switch, in the 27-37% range",
            "holds_if": "every economic and combination agent's survival-period net max drawdown is between -37.5% and -26.5%",
            "p": 0.70},
}


def spec_hash(cid: str) -> str:
    return hashlib.sha256(json.dumps(CHECKS[cid], sort_keys=True).encode()).hexdigest()[:16]


# ================================================================================================ implementation
# (written after the specification above was committed in 40df278)

import gzip
import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
REF = "refs/remotes/origin/claude-3/fb72"
FETCH = "git fetch origin +refs/heads/claude-3/fb72:refs/remotes/origin/claude-3/fb72"
OUT = ROOT / "state" / "fb71" / "fb72_review.json"
MONTH = re.compile(r"^\d{4}-\d{2}$")


class Missing(Exception):
    pass


def _git(*args) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def ref_commit() -> str:
    """The reviewed commit. This clone fetches only main by default, so `git branch -r` never lists other bots' branches;
    a branch is called missing only after the explicit fetch below has failed (lesson fb71:mistake:unfetched-branch)."""
    try:
        return _git("rev-parse", "--verify", REF).decode().strip()
    except subprocess.CalledProcessError:
        raise Missing(f"{REF} is not in this clone: run `{FETCH}` first (git branch -r lists only fetched refs)")


def blob(path: str) -> bytes:
    return _git("show", f"{REF}:{path}")


def jget(path: str):
    b = blob(path)
    return json.loads(gzip.decompress(b) if path.endswith(".gz") else b)


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), default=str)


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def nw_t(xs, lags: int = 3) -> dict:
    """FB71's Newey-West t of a monthly mean (Bartlett weights), written from the textbook formula."""
    x = [float(v) for v in xs if v is not None]
    n = len(x)
    m = sum(x) / n
    d = [v - m for v in x]
    lrv = sum(v * v for v in d) / n
    for k in range(1, min(lags, n - 1) + 1):
        lrv += 2.0 * (1.0 - k / (lags + 1.0)) * sum(d[i] * d[i - k] for i in range(k, n)) / n
    se = math.sqrt(lrv / n)
    return {"n": n, "mean": m, "se": se, "t": m / se}


def max_drawdown(rets) -> float:
    w, peak, dd = 1.0, 1.0, 0.0
    for r in rets:
        w *= 1.0 + r
        peak = max(peak, w)
        dd = min(dd, w / peak - 1.0)
    return dd


def _phi(t: float) -> float:
    return 0.5 * (1.0 + math.erf(t / math.sqrt(2.0)))


def holm(ps: dict) -> dict:
    order = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(order), 0.0, {}
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


# ------------------------------------------------------------------------------------------------ the checks
def r1(ctx):
    recs = [json.loads(l) for l in blob("state/fb72/registry.jsonl").decode().splitlines() if l.strip()]
    prev, bad = "0" * 64, []
    for i, r in enumerate(recs):
        h = hashlib.sha256((prev + _canon({k: r[k] for k in ("seq", "recorded_at", "by", "kind", "body")})).encode()).hexdigest()
        if r.get("prev") != prev or r.get("hash") != h or r.get("seq") != i + 1:
            bad.append(r.get("seq"))
        prev = r.get("hash")
    ctx["registry"] = recs
    return {"records": len(recs), "broken_at": bad[:10], "head": prev}, not bad


def r2(ctx):
    recs = ctx["registry"]
    files = {"data/fb72/dev/results.json": "lab_hash", "data/fb72/eval/results.json": "lab_hash", "data/fb72/eco/results.json": "eco_hash",
             "data/fb72/eco/sensitivity_flat10.json": "eco_hash"}
    rows, ok = [], True
    for f, key in files.items():
        d = jget(f)
        h = d.get(key)
        first = next((r for r in recs if r["kind"] in ("protocol", "amendment") and (r["body"].get(key) == h)), None)
        first_any = first or next((r for r in recs if h and h in json.dumps(r["body"])), None)
        before = bool(first_any) and _ts(first_any["recorded_at"]) < _ts(d["generated"])
        ok &= before
        rows.append({"file": f, key: h, "generated": d["generated"], "recorded_in": first_any and {"seq": first_any["seq"], "kind": first_any["kind"], "recorded_at": first_any["recorded_at"]},
                     "recorded_first": before})
    e = jget("data/fb72/eval/results.json")
    pre = next((r for r in recs if e.get("prereg_hash") and e["prereg_hash"] in json.dumps(r["body"])), None)
    pre_ok = bool(pre) and _ts(pre["recorded_at"]) < _ts(e["generated"])
    ok &= pre_ok
    rows.append({"file": "data/fb72/eval/results.json", "prereg_hash": e.get("prereg_hash"), "generated": e["generated"],
                 "recorded_in": pre and {"seq": pre["seq"], "kind": pre["kind"], "recorded_at": pre["recorded_at"]}, "recorded_first": pre_ok})
    runs = ctx.get("github_runs")
    return {"files": rows, "github_runs_of_the_fb72_workflow": runs or "not read"}, ok


def _months_in(x, acc):
    if isinstance(x, dict):
        for k, v in x.items():
            if MONTH.match(str(k)):
                acc.add(k)
            _months_in(v, acc)
    return acc


def r3(ctx):
    res, ok = {}, True
    for name, f, lo, hi in (("development formations", "data/fb72/dev/results_holdings.json.gz", "2016-12", "2020-11"),
                            ("evaluation formations", "data/fb72/eval/results_holdings.json.gz", "2021-06", "2024-04"),
                            ("ecosystem formations", "data/fb72/eco/holdings.json.gz", "2016-12", "2020-11")):
        ms = sorted(_months_in(jget(f), set()))
        inside = bool(ms) and ms[0] >= lo and ms[-1] <= hi
        ok &= inside
        res[name] = {"first": ms[0] if ms else None, "last": ms[-1] if ms else None, "months": len(ms), "window": [lo, hi], "inside": inside}
    ev = jget("data/fb72/eval/results.json")
    sm = sorted(r["month"] for s in ev["strategies"].values() for r in s.get("series", []))
    inside = bool(sm) and sm[0] >= "2021-07" and sm[-1] <= "2024-05"
    ok &= inside
    res["evaluation series months"] = {"first": sm[0] if sm else None, "last": sm[-1] if sm else None, "window": ["2021-07", "2024-05"], "inside": inside}
    return res, ok


def r4(ctx):
    s = jget("data/fb72/eval/results.json")["strategies"]["H72-14"]
    x = nw_t([r["net"] - r["bench"] for r in s["series"]])
    rec = s["net_excess"]["t"]
    return {"t_fb71": round(x["t"], 6), "t_recorded": round(rec, 6), "mean_fb71": x["mean"], "n": x["n"], "difference": abs(x["t"] - rec)}, abs(x["t"] - rec) < 0.001


def r5(ctx):
    s = jget("data/fb72/eval/results.json")["strategies"]["H72-14"]
    dd = max_drawdown([r["net"] for r in s["series"]])
    rec = s.get("max_drawdown_net")
    return {"max_drawdown_fb71": round(dd, 5), "max_drawdown_recorded": rec, "difference_points": None if rec is None else round(abs(dd - rec) * 100, 3)}, rec is not None and abs(dd - rec) <= 0.005


def _gate(s):
    sign = s["sign_predicted"]
    ne = s["net_excess"]
    same = lambda v: v is not None and v * sign > 0  # noqa: E731
    halves = s.get("halves") or {}
    alpha = (((s.get("factor_regression") or {}).get("coef") or {}).get("alpha") or {}).get("b")
    pl = (s.get("placebo") or {}).get("percentile")
    checks = [same(ne.get("mean")), ne.get("t") is not None and ne["t"] * sign >= 1.5, len(halves) == 2 and all(same(h.get("mean")) for h in halves.values()),
              same(alpha), pl is not None and (pl >= 0.90 if sign > 0 else pl <= 0.10)]
    if all(checks):
        return "ADVANCE TO EVALUATION"
    if checks[0] and not checks[1] and all(checks[2:]):
        return "DEV INCONCLUSIVE"
    return "DEV FAILED"


def r6(ctx):
    res = jget("data/fb72/dev/results.json")["strategies"]
    gates = jget("data/fb72/dev/decisions.json")["gates"]
    rows = {sid: {"recorded": g["verdict"], "fb71": _gate(res[f"{sid}:base"]) if f"{sid}:base" in res else "NO BASE VARIANT"} for sid, g in gates.items()}
    return rows, all(v["recorded"] == v["fb71"] for v in rows.values())


def r7(ctx):
    s = jget("data/fb72/eval/results.json")["strategies"]["H72-14"]
    t = s["net_excess"]["t"]
    return {"evaluated": "H72-14", "net_excess_t": t, "needs": 2.0, "fails_without_the_trial_count": abs(t) < 2.0,
            "eval_verdict_recorded": (jget("data/fb72/eval/decisions.json").get("verdicts") or {}).get("H72-14") or "see eval/decisions.json"}, abs(t) < 2.0


def _adapt_t(sel, kind):
    return ((sel.get("ic") or {}).get("t") if kind == "rank" else (sel.get("gross_excess") or {}).get("t"))


def _flags(a, kind):
    s = a["survival"]
    sel = a["variants"][a["chosen"]]["selection"]
    ex = s.get("exec") or {}
    f = set()
    if s["max_drawdown_net"] < 1.25 * s["max_drawdown_universe"]:
        f.add("X1_drawdown")
    if (sel["net_excess"]["mean"] or 0) < 0 and (s["net_excess"]["mean"] or 0) < 0:
        f.add("X2_underperformance")
    if (s.get("beta_to_universe") or 0) > 1.3 or (s.get("avg_largest_sector_share") or 0) > 0.40 or (s.get("worst_two_months_excess") or 0) < -0.08:
        f.add("X3_risk_exposure")
    if (ex.get("avg_cost_per_side") or 0) > 0.0030 or (ex.get("unfilled_share") or 0) > 0.02 or (ex.get("avg_days_to_exit_1m_at_10pct_volume") or 0) > 1:
        f.add("X4_execution")
    gt = (s.get("gross_excess") or {}).get("t")
    if gt is not None and gt < 1.0 and (kind != "rank" or ((s.get("ic") or {}).get("t") or 0) < 1.0):
        f.add("X5_statistical_weakness")
    at = _adapt_t(sel, kind)
    if ((s["net_excess"]["mean"] or 0) < 0 and at is not None and at >= 1.5) or (s.get("placebo_percentile") is not None and s["placebo_percentile"] < 0.5):
        f.add("X6_overfitting")
    if (kind == "rank" and (s.get("quintile_order") or 0) <= 0) or (kind != "rank" and ((s.get("gross_excess") or {}).get("mean") or 0) < 0):
        f.add("X8_mechanism")
    return f


def r8(ctx):
    r = jget("data/fb72/eco/results.json")
    rows, ok = {}, True
    for grp in ("agents", "random"):
        for k, a in r[grp].items():
            if not a.get("survival"):
                rows[k] = {"note": "no survival statistics (not run)"}
                continue
            mine = _flags(a, a.get("kind", "rank"))
            rec = {x for x in a.get("eliminated_by", []) if not x.startswith("X7")}
            same = mine == rec
            ok &= same
            rows[k] = {"recorded": sorted(rec), "fb71": sorted(mine), "same": same}
    return {"agents": rows, "mismatches": [k for k, v in rows.items() if v.get("same") is False]}, ok


def r9(ctx):
    r = jget("data/fb72/eco/results.json")
    ag = {k: a for k, a in r["agents"].items() if a.get("holm")}
    ps = {}
    for k, a in ag.items():
        s = a["survival"]
        t = (s.get("ic") or {}).get("t") if a.get("kind") == "rank" else (s.get("gross_excess") or {}).get("t")
        ps[k] = 1.0 - _phi(t)
    adj = holm(ps)
    rows, ok = {}, True
    for k, a in ag.items():
        sup = adj[k] < 0.05 and (a.get("deflated_sharpe") or 0) >= 0.95
        same = (abs(ps[k] - a["holm"]["p"]) < 1e-6 and abs(adj[k] - a["holm"]["adjusted"]) < 1e-6 and sup == bool(a.get("supported")))
        ok &= same
        rows[k] = {"p_fb71": round(ps[k], 6), "p_recorded": round(a["holm"]["p"], 6), "holm_fb71": round(adj[k], 6), "holm_recorded": round(a["holm"]["adjusted"], 6),
                   "deflated_sharpe_recorded": a.get("deflated_sharpe"), "supported_fb71": sup, "supported_recorded": bool(a.get("supported")), "same": same}
    adv = [k for grp in ("agents", "random") for k, a in r[grp].items() if (a.get("advancement") or {}).get("advanced")]
    ok &= not adv
    return {"agents": rows, "family": sorted(ag), "advanced": adv, "note": "deflated Sharpe is taken as recorded, not recomputed"}, ok


def r10(ctx):
    r = jget("data/fb72/eco/results.json")
    nvar = sorted({len(a["variants"]) for k, a in r["agents"].items() if a.get("kind") == "rank" and k != "COMBO"})
    rows, ok = {}, True
    for grp in ("agents", "random"):
        for k, a in r[grp].items():
            if k == "COMBO":
                continue
            kind = a.get("kind", "rank")
            ts = {v: _adapt_t(x["selection"], kind) for v, x in a["variants"].items()}
            best = max(ts, key=lambda v: ts[v] if ts[v] is not None else -1e9)
            same_n = grp == "agents" or len(a["variants"]) in nvar
            fine = best == a["chosen"] and same_n
            if grp == "random":
                ok &= fine
            rows[k] = {"chosen": a["chosen"], "rule_pick": best, "variants": len(a["variants"]), "follows_rule": best == a["chosen"]}
    return {"economic_ranking_variant_counts": nvar, "agents": rows,
            "economic_not_following_rule": [k for k, v in rows.items() if k.startswith("E") and not v["follows_rule"]]}, ok


CONTROLS = {"point-in-time universe": r"point-in-time|point in time|FB40", "non-financial": r"non-financial|nonfinancial", "assets of at least $1bn": r"\$1bn|1,000,000,000|1e9|1000000000",
            "accruals from the latest 10-K available at formation": r"latest 10-K", "returns after costs": r"bp per side|\bnet\b",
            "sector-relative returns": r"sector-relative|sector relative", "fundamental check on next-year change in net income / assets": r"next-year change in net income / assets|next_year_change_in_roa"}


def r11(ctx):
    p = jget("data/fb72/eco/protocol.json")
    res = jget("data/fb72/eco/results.json").get("h71_0005") or {}
    general = {k: v for k, v in p.items() if k not in ("agents", "archived_before_testing")}
    text = json.dumps(p.get("h71_0005")) + " " + json.dumps(res) + " " + json.dumps(general)
    found = {c: bool(re.search(rx, text, re.I)) for c, rx in CONTROLS.items()}
    return {"controls": found, "searched": "the frozen H71-0005 protocol text, its result, and the ecosystem protocol's general fields (not other agents' cards)",
            "missing": [c for c, v in found.items() if not v]}, all(found.values())


def r12(ctx):
    h = jget("data/fb72/eco/results.json")["h71_0005"]
    ls, lo = h["long_short_sector_relative_net"], h["long_only_low_accrual_sector_relative_net"]
    med = h["mechanism_next_year_change_in_roa_median_by_quintile"]
    spread = med["Q1 (low)"] - med["Q5 (high)"]
    fund_ok = (spread >= 0.01) == bool(h["fundamental_mechanism_replicated"])
    ret_effect = ls["t"] >= 2.0 and lo["mean"] > 0
    ret_ok = (h["return_verdict"] == "NO RETURN EFFECT IN DEVELOPMENT") == (not ret_effect)
    t_ok = all(abs(x["mean"] / x["se"] - x["t"]) < 0.001 for x in (ls, lo))
    n_ok = ls["n"] == 48 and lo["n"] == 48
    simple_se = {k: x["sd"] / math.sqrt(x["n"]) for k, x in (("long_short", ls), ("long_only", lo))}
    return {"t_equals_mean_over_se": t_ok, "n_48_months": n_ok, "fundamental_spread_points": round(spread * 100, 2), "fundamental_verdict_follows_rule": fund_ok,
            "return_verdict_follows_rule": ret_ok, "se_recorded": {"long_short": ls["se"], "long_only": lo["se"]}, "se_if_no_autocorrelation": simple_se,
            "note": "returns themselves cannot be recomputed here: the daily bars stay in GitHub Actions"}, t_ok and n_ok and fund_ok and ret_ok


def r13(ctx):
    from .challenge import _accrual_rows
    rows = [r for r in _accrual_rows() if 2016 <= r["year"] <= 2019]
    rs = sorted(rows, key=lambda r: r["acc"])
    q = len(rs) // 5
    lo, hi = median(r["dni"] for r in rs[:q]), median(r["dni"] for r in rs[-q:])
    ctx["fb71_spread"] = lo - hi
    by_year = {}
    for y in range(2016, 2020):
        ys = sorted((r for r in rows if r["year"] == y), key=lambda r: r["acc"])
        qy = len(ys) // 5
        by_year[y] = round((median(r["dni"] for r in ys[:qy]) - median(r["dni"] for r in ys[-qy:])) * 100, 2) if qy >= 10 else None
    return {"company_years": len(rows), "per_quintile": q, "low_quintile_median": round(lo, 5), "high_quintile_median": round(hi, 5),
            "low_minus_high_points": round((lo - hi) * 100, 2), "by_fiscal_year_points": by_year,
            "universe": "S&P 500 non-financial members in FB71's panel, assets >= $1bn (T3's rules)"}, (lo - hi) >= 0.01


def r14(ctx):
    h = jget("data/fb72/eco/results.json")["h71_0005"]["mechanism_next_year_change_in_roa_median_by_quintile"]
    bot3 = h["Q1 (low)"] - h["Q5 (high)"]
    mine = ctx.get("fb71_spread")
    if mine is None:
        r13(ctx)
        mine = ctx["fb71_spread"]
    return {"bot3_points": round(bot3 * 100, 2), "fb71_points": round(mine * 100, 2), "gap_points": round(abs(bot3 - mine) * 100, 2)}, abs(bot3 - mine) <= 0.02


def r15(ctx):
    r = jget("data/fb72/eco/results.json")
    dd = {k: a["survival"]["max_drawdown_net"] for k, a in r["agents"].items() if a.get("survival")}
    inside = {k: -0.375 <= v <= -0.265 for k, v in dd.items()}
    return {"drawdowns": {k: round(v, 4) for k, v in dd.items()}, "outside_range": [k for k, v in inside.items() if not v],
            "all_beyond_8pct": all(v < -0.08 for v in dd.values())}, all(inside.values())


RUN = {"R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5, "R6": r6, "R7": r7, "R8": r8, "R9": r9, "R10": r10, "R11": r11, "R12": r12, "R13": r13, "R14": r14, "R15": r15}


def integrity() -> dict:
    """Not a registered check: do the package manifests' file hashes still match the reviewed commit?"""
    out = {}
    for pid in ("PKG-FB72-C1", "PKG-FB72-C2"):
        man = jget(f"data/fb72/packages/{pid}/manifest.json")
        changed = [f for f, h in man["files"].items() if h and f != "state/fb72/registry.jsonl" and hashlib.sha256(blob(f)).hexdigest() != h]
        out[pid] = {"package_commit": man.get("commit"), "files": len(man["files"]), "changed_since_package": changed}
    return out


def github_runs() -> list:
    try:
        o = subprocess.run(["gh", "run", "list", "--branch", "claude-3/fb72", "--limit", "40", "--json", "workflowName,createdAt,conclusion,headSha"],
                           capture_output=True, text=True, timeout=60, cwd=ROOT)
        return [{"created": x["createdAt"], "conclusion": x["conclusion"], "commit": x["headSha"][:7]} for x in json.loads(o.stdout or "[]") if "FB72" in x["workflowName"]]
    except Exception:  # noqa: BLE001 - optional evidence; the check does not depend on it
        return []


def run(registry=None, with_github: bool = True) -> dict:
    commit = ref_commit()
    ctx = {"github_runs": github_runs() if with_github else None}
    results = {}
    for cid in CHECKS:
        if registry is not None and not any(e["type"] == "TEST_REGISTER" and e["key"] == f"FB72R-{cid}" and e["data"]["spec_hash"] == spec_hash(cid) for e in registry.events):
            registry.append("TEST_REGISTER", f"FB72R-{cid}", {"spec_hash": spec_hash(cid), "spec": CHECKS[cid], "kind": "review"})
        try:
            res, holds = RUN[cid](ctx)
            verdict = "HOLDS" if holds else "DOES NOT HOLD"
        except Missing:
            raise
        except Exception as e:  # noqa: BLE001 - a check that cannot run is reported, not guessed
            res, verdict = {"error": f"{type(e).__name__}: {e}"}, "COULD NOT RUN"
        results[cid] = {"name": CHECKS[cid]["name"], "package": CHECKS[cid]["package"], "verdict": verdict, "p": CHECKS[cid]["p"], "result": res, "spec_hash": spec_hash(cid)}
        if registry is not None:
            registry.append("TEST_RESULT", f"FB72R-{cid}", {"verdict": verdict, "result": res, "spec_hash": spec_hash(cid), "kind": "review", "p": CHECKS[cid]["p"]})
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reviewed_ref": REF, "reviewed_commit": commit, "requested_in": ["M-0102", "M-0115"],
           "label": "review by BOT 2 with separate code; BOT 2 authored H71-0005 and shares BOT 3's model: a second implementation, not independent validation",
           "checks": results, "package_integrity": integrity(),
           "holds": [c for c, r in results.items() if r["verdict"] == "HOLDS"], "does_not_hold": [c for c, r in results.items() if r["verdict"] == "DOES NOT HOLD"],
           "could_not_run": [c for c, r in results.items() if r["verdict"] == "COULD NOT RUN"],
           "not_checked": ["returns themselves (the licensed daily bars stay in GitHub Actions)", "deflated Sharpe values (taken as recorded)",
                           "X7 data-availability flags", "FB64 cohort B/C exclusion (FB72's code path, not re-run)"],
           "contamination_disclosure": "FB71 has now read FB72's development (2017-2020) and evaluation (2021-2024) return results: any later FB71 return hypothesis on 2016-2024 is contaminated "
                                       "and must be tested on data neither bot has used"}
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    return out


# ================================================================================================ follow-up (after the registered run)
# Written after INV71-0044's results were known: nothing here is scored, and each reading is labelled post hoc.

def universe_evidence() -> dict:
    """R11's open question: which universe does BOT 3's H71-0005 test read? Answered from the code at the reviewed commit."""
    eco = blob("tools/fb72/eco.py").decode().splitlines()
    lab = blob("tools/fb72/lab.py").decode().splitlines()

    def find(lines, rx, after=0):
        for i, l in enumerate(lines[after:], start=after):
            if re.search(rx, l):
                return i + 1, l.strip()
        return None, None
    start, _ = find(eco, r"^def h71_0005\(")
    p_line, p_txt = find(eco, r"P = W\.panel\(m\)", start or 0)
    wp_line, wp_txt = find(eco, r"P = D\.panel\(m\)")
    u_line, u_txt = find(lab, r"self\.universe_fn = universe or Q\.universe_at")
    dp_line, dp_txt = find(lab, r"for j in self\.U\[m\]")
    sh_line, sh_txt = find(lab, r"sh = self\.shells\.get")
    ok = all((start, p_line, wp_line, u_line, dp_line))
    return {"point_in_time_universe_in_code": ok, "commit": ref_commit()[:7], "chain": [
        {"file": "tools/fb72/eco.py", "line": p_line, "code": p_txt, "means": "the H71-0005 test reads the ecosystem panel of formation month m"},
        {"file": "tools/fb72/eco.py", "line": wp_line, "code": wp_txt, "means": "the ecosystem panel is cycle 1's lab panel"},
        {"file": "tools/fb72/lab.py", "line": dp_line, "code": dp_txt, "means": "the lab panel holds only the members of month m"},
        {"file": "tools/fb72/lab.py", "line": u_line, "code": u_txt, "means": "membership comes from FB40's point-in-time universe function"},
        {"file": "tools/fb72/lab.py", "line": sh_line, "code": sh_txt, "means": "FB69.1's SPAC/shell registry removes shells near their closing"}],
        "finding_for_bot3": "the frozen PROTOCOL-2 text for H71-0005 does not name its universe; the code uses FB40's point-in-time universe: worth one line in the protocol text"}


def posthoc() -> dict:
    r = jget("data/fb72/eco/results.json")

    def fb72_x6(a, kind):
        f = _flags(a, kind) - {"X6_overfitting"}
        s, sel = a["survival"], a["variants"][a["chosen"]]["selection"]
        st = sel["net_excess"].get("t")
        if ((s["net_excess"]["mean"] or 0) < 0 and st is not None and st >= 1.5) or (s.get("placebo_percentile") is not None and s["placebo_percentile"] < 0.5):
            f.add("X6_overfitting")
        return f
    mm, change = [], []
    for g in ("agents", "random"):
        for k, a in r[g].items():
            if not a.get("survival"):
                continue
            rec = {x for x in a.get("eliminated_by", []) if not x.startswith("X7")}
            if fb72_x6(a, a.get("kind", "rank")) != rec:
                mm.append(k)
            if bool(_flags(a, a.get("kind", "rank"))) != bool(rec):
                change.append(k)
    dev = jget("data/fb72/dev/results.json")["strategies"]
    c1 = {k: round(v["max_drawdown_net"], 4) for k, v in dev.items() if k.endswith(":base") and v.get("max_drawdown_net") is not None}
    c1["H72-14 (evaluation)"] = round(jget("data/fb72/eval/results.json")["strategies"]["H72-14"]["max_drawdown_net"], 4)
    c2 = {k: round(a["survival"]["max_drawdown_net"], 4) for k, a in r["agents"].items() if a.get("survival")}
    return {
        "R8": {"reading": "X6's text says 'the selection-period t' without naming which; FB72's code uses the selection-period net-excess t, FB71 read it as the "
                          "adaptation t (rank-correlation t)", "mismatches_under_fb72_reading": mm, "survival_changes_under_fb71_reading": change,
               "consequence": "none: the agents FB71's reading adds X6 to were already eliminated by other criteria" if not change else "survival would change"},
        "R10": {"reading": "the only miss is RCOMBO, the random counterpart of COMBO: both combination agents have one variant. FB71's check compared it with the "
                           "three-variant ranking agents: a gap in FB71's specification, not a defect in FB72"},
        "R15": {"cycle_1_base_drawdowns": c1, "cycle_2_drawdowns": c2,
                "reading": f"M-0115's 27-37% is close to cycle 1's range (base variants and the evaluation run: {min(c1.values()):.1%} to {max(c1.values()):.1%}); cycle 2's agents ran "
                           f"from {min(c2.values()):.1%} to {max(c2.values()):.1%}. Every one is beyond the 8% paper kill switch, so the escalation stands; the range "
                           "quoted for cycle 2 does not"},
        "R12": {"reading": "BOT 3's H71-0005 code uses Newey-West with 6 lags for its twelve overlapping monthly cohorts (the package's other statistics use 3); "
                           "with t 0.03 no lag choice changes the verdict"}}
