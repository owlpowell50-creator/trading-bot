"""
postmortem.py - FB72 cycle 1 postmortem, computed from the RECORDED results only (data/fb72/dev|eval/results.json and
the registry). It opens no window and computes no new strategy return: the evaluation window was opened once for
H72-14 and is not reused as evidence for anything.

Every statement is labelled SUPPORTED (a recorded number shows it) or POSSIBLE (an explanation the records do not test).
Discrepancies in the records are explained here and in a registry record; the records themselves are not edited.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import registry as RG, stats as ST

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "fb72"
KILL_SWITCH_DD = 0.08                      # bot/killswitch.py (read-only reference; never changed here)
Z80 = 0.8416                               # one-sided 80% power


def _j(p):
    p = OUT / p
    return json.loads(p.read_text()) if p.exists() else None


def power(se: float, gate_t: float, effects=(0.001, 0.002, 0.003, 0.005, 0.01)) -> dict:
    """Normal approximation: P(t >= gate_t) when the true monthly mean is mu and the standard error is se."""
    out = {"se": se, "gate_t": gate_t, "mde_80pct": (gate_t + Z80) * se,
           "power_at": {f"{m * 100:.1f}%/month": ST.norm_cdf(m / se - gate_t) for m in effects}}
    return out


def months_needed(sd: float, effect: float, gate_t: float) -> float:
    return ((gate_t + Z80) * sd / effect) ** 2


def dsr_sensitivity(series: list, trial_srs_sample: list, dev: dict, n_registered: int) -> dict:
    """The deflated Sharpe probability of H72-14 under each defensible reading of the trial records."""
    signed = []
    for k, s in dev["strategies"].items():
        ne = s["net_excess"]
        sr = ne["mean"] / ne["sd"]
        signed.append(sr * s["sign_predicted"])
    var = lambda xs: sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / (len(xs) - 1)  # noqa: E731
    T = len([x for x in series if x is not None])
    cases = {
        "as recorded (N=17, variance of 16 raw-sign sample Sharpe ratios)": (n_registered, var(trial_srs_sample)),
        "N=16 (only trials with a development Sharpe ratio)": (n_registered - 1, var(trial_srs_sample)),
        "variance of hypothesis-signed Sharpe ratios (avoid lists flipped)": (n_registered, var(signed)),
        "null variance 1/T (no trial dispersion used)": (n_registered, 1.0 / T),
        "a single test (N=1)": (1, None),
    }
    return {k: ST.deflated_sharpe(series, n, v).get("dsr") for k, (n, v) in cases.items()}


def run() -> dict:
    dev, ev = _j("dev/results.json"), _j("eval/results.json")
    pre, edec = _j("eval_prereg.json"), _j("eval/decisions.json")
    if not (dev and ev and pre and edec):
        raise SystemExit("postmortem needs the recorded development and evaluation results")
    s = ev["strategies"]["H72-14"]
    ne, ge = s["net_excess"], s["gross_excess"]
    series = [r["net"] - r["bench"] for r in s["series"]]
    checks = edec["gates"]["H72-14"]["checks"]
    fr = s["factor_regression"]["coef"]
    pm = {"strategy": "H72-14 (persistent cash conversion with clean working capital)", "window": "evaluation 2021-07..2024-05 (35 months), opened once",
          "rule": "computed from recorded results only; SUPPORTED = a recorded number shows it; POSSIBLE = not tested"}
    # 1. criteria
    pm["criteria"] = [{"check": c["check"], "passed": c["ok"], "value": c["value"]} for c in checks]
    pm["criteria_reading"] = {
        "SUPPORTED": [
            f"five of six checks failed; the one that passed (sign survives 25 bp per side: {s['stress_25bp']['mean'] * 100:+.3f}%/month) "
            "only shows the mean was positive",
            f"the five failures are not five independent findings: t ({ne['t']:.2f}), the Holm p (one strategy evaluated, so Holm = the "
            f"raw one-sided p {edec['holm']['H72-14']['adjusted']:.3f}), the deflated Sharpe ratio ({s['deflated_sharpe']['dsr']:.3f}), "
            f"the factor alpha (t {fr['alpha']['t']:.2f}) and the placebo percentile ({s['placebo']['percentile'] * 100:.0f}) all measure "
            f"one fact: a mean of {ne['mean'] * 100:+.2f}%/month is small next to a monthly tracking error of {ne['sd'] * 100:.2f}%",
        ]}
    # 2. power
    p_eval = power(ne["se"], 2.0)
    d1 = dev["strategies"]["H72-01:base"]["net_excess"]
    p_dev = power(d1["se"], 1.5)
    pm["power"] = {
        "evaluation_gate": p_eval, "development_gate_H72-01": p_dev,
        "months_needed_for_0.3pct": {"gate t 2.0, 80% power": months_needed(ne["sd"], 0.003, 2.0),
                                     "gate t 1.5, 80% power": months_needed(ne["sd"], 0.003, 1.5)},
        "SUPPORTED": [
            f"with a standard error of {ne['se'] * 100:.2f}%/month the evaluation could reliably (80%) detect only a true edge of "
            f"{p_eval['mde_80pct'] * 100:.2f}%/month or more (about {p_eval['mde_80pct'] * 1200:.0f}% a year)",
            f"at a true edge of 0.3%/month the chance of passing the t >= 2.0 check was {p_eval['power_at']['0.3%/month'] * 100:.0f}%; "
            f"at H72-01's development estimate ({d1['mean'] * 100:+.2f}%/month) it was {ST.norm_cdf(d1['mean'] / ne['se'] - 2.0) * 100:.0f}%",
            f"detecting 0.3%/month at this tracking error needs about {months_needed(ne['sd'], 0.003, 2.0):.0f} months; the free "
            "point-in-time daily data in the repo spans about 131 months (2016-01..2026-11), and everything after 2024-06-28 is reserved or not yet usable",
        ],
        "POSSIBLE": ["published equity anomalies of this kind are often reported at 0.2-0.6%/month before costs, and after publication "
                     "many shrink: a real edge of that size could not have been confirmed by this design"]}
    # 3. factors
    pm["factors"] = {"coef": {k: v for k, v in fr.items()}, "r2": s["factor_regression"]["r2"], "beta_to_universe": s["beta_to_universe"],
                     "SUPPORTED": [f"momentum proxy beta {fr['MOM']['b']:+.2f} (t {fr['MOM']['t']:+.1f}): the weak-price filter bought "
                                   "losers; momentum earned "
                                   f"{ev['factors']['MOM']['mean'] * 100:+.2f}%/month in the window, so the filter cost return",
                                   f"size proxy beta {fr['SMB']['b']:+.2f} (t {fr['SMB']['t']:+.1f}): a tilt toward larger stocks",
                                   f"factor alpha {fr['alpha']['b'] * 100:+.2f}%/month (t {fr['alpha']['t']:+.2f}), R2 {s['factor_regression']['r2']:.2f}"]}
    # 4. regimes
    rg = s["regime"]
    pm["regimes"] = {"by_regime": rg, "by_year": s["by_year"], "halves": s["halves"],
                     "SUPPORTED": [f"SPY above its 10-month average: {rg['above']['mean'] * 100:+.2f}%/month over {rg['above']['n']} months; "
                                   f"below: {rg['below']['mean'] * 100:+.2f}%/month over {rg['below']['n']} months (too few for a t-statistic)",
                                   "2023 +0.84%/month, 2024 (5 months) -1.08%/month: the result rests on one good year"],
                     "POSSIBLE": ["the 2022 rate shock and 2023 recovery may change how cash-flow signals are priced; two regimes in 35 months "
                                  "cannot show it"]}
    # 5. costs
    pm["costs"] = {"gross": ge["mean"], "net": ne["mean"], "drag": s["cost_drag_per_month"], "turnover": s["turnover_per_month"],
                   "stress_25bp": s["stress_25bp"]["mean"], "bot1_level2_bps": s["execution_sample"]["mean_cost_bps_per_side"],
                   "SUPPORTED": [f"costs were not the reason: gross {ge['mean'] * 100:+.2f}%/month (t {ge['t']:.2f}) vs net {ne['mean'] * 100:+.2f}%; "
                                 f"turnover {s['turnover_per_month'] * 100:.0f}% a month; BOT 1's level-2 model gives "
                                 f"{s['execution_sample']['mean_cost_bps_per_side']:.1f} bp a side against the lab's 10 bp"]}
    # 6. benchmark
    pm["benchmark"] = {"vs_equal_weight_universe_gross": ne["mean"], "vs_spy": s["vs_spy"]["mean"],
                       "universe_mean": s["bench_return_mean"], "spy_mean": s["spy_return_mean"], "sector_neutral": s["sector_neutral_gross_excess"],
                       "SUPPORTED": [f"against SPY the strategy trailed by {abs(s['vs_spy']['mean']) * 100:.2f}%/month, but the equal-weight universe "
                                     f"itself trailed SPY by {(s['spy_return_mean'] - s['bench_return_mean']) * 100:.2f}%/month (large companies "
                                     "led): SPY measures the universe, not the signal",
                                     f"sector-neutral gross excess {s['sector_neutral_gross_excess']['mean'] * 100:+.2f}%/month "
                                     f"(t {s['sector_neutral_gross_excess']['t']:.2f}): sector bets did not hide an edge",
                                     "the primary benchmark was the equal-weight universe GROSS of costs, a handicap of about the cost drag"]}
    # 7. execution
    pm["execution"] = {"unfilled": s["unfilled_entries"], "simulator": s["execution_sample"], "second_path": s["audit_second_path"],
                       "SUPPORTED": [f"{s['unfilled_entries']['unfilled']} unfilled of {s['unfilled_entries']['entries']} entries; maximum "
                                     f"participation {s['execution_sample']['max_participation']:.5f} of the fill day's volume for $100,000",
                                     f"a second code path (month-end closes) agreed: correlation {s['audit_second_path']['corr_monthly_excess']:.3f}"],
                       "LIMITS": ["daily bars only: spreads and impact are assumptions; no quotes, no order book, no intraday timing",
                                  "delisting payouts are missing from the bars"]}
    # 8. multiple testing: reconcile the trial records
    srs = pre["trial_srs"]
    pm["multiple_testing"] = {
        "registered_trials": pre["n_trials"], "trial_srs_recorded": len(srs),
        "dsr_sensitivity": dsr_sensitivity(series, srs, dev, pre["n_trials"]),
        "SUPPORTED": [
            f"the evaluation preregistration counts {pre['n_trials']} trials but lists {len(srs)} Sharpe ratios: the 16 development "
            "definitions each have one; H72-14 was counted as the 17th trial and has no development Sharpe ratio because it was never "
            "run on the development window (by design: decide.eval_plan adds it to the count)",
            "the two stages used different Sharpe ratio definitions: the development stage (lab.develop) divided by the population "
            "standard deviation, the preregistration (decide.eval_plan) by the sample standard deviation (n-1): about 1% apart",
            "both lists keep the RAW sign: the three H72-13 avoid-list trials (+0.41 to +0.50) and the H72-18 control (+0.27) enter with "
            "their raw sign, while each strategy's own deflated Sharpe ratio flips an avoid list's series; their large positive values "
            "(a factor tilt, not noise) dominate the trial variance and push the hurdle Sharpe ratio to about 0.39",
            "under every reading in dsr_sensitivity the deflated Sharpe probability of H72-14 stays far below 0.95, so the verdict "
            "does not depend on the discrepancy; the records are left as written and explained here",
        ],
        "change_for_next_cycle": "one Sharpe ratio definition (sample standard deviation), hypothesis-signed trial Sharpe ratios, and "
                                 "every counted trial listed by name with its Sharpe ratio or the reason it has none"}
    # 9. portfolio construction
    pm["portfolio"] = {"avg_names": s["avg_names"], "empty_months": s["empty_months"], "largest_sector": s["avg_largest_sector_share"],
                       "liquidity": s["liquidity_newest_cohort"],
                       "SUPPORTED": [f"about {s['avg_names']:.0f} names, equal weight, three overlapping monthly cohorts, no empty month, largest "
                                     f"sector {s['avg_largest_sector_share'] * 100:.0f}% on average, beta {s['beta_to_universe']:.2f}: a "
                                     "diversified long-only basket whose return is mostly the market's",
                                     "long-only excess returns carry the whole universe's noise in the tracking error; a long-short or "
                                     "rank-correlation test of the same signal would have more power (diagnostic only: the bots cannot sell short)"]}
    # 10. data availability
    pm["data"] = {"SUPPORTED": ["H72-14 needs three consecutive annual 10-K reports and uses values first filed 2-3 months after the "
                                "fiscal year end; non-financial firms only"],
                  "POSSIBLE": ["the market may price cash conversion from the earnings release and the 10-Q before the 10-K is filed, "
                               "so a 10-K-dated signal may arrive after the information (no release dates were used)"]}
    # 11. drawdown
    dd = s["max_drawdown_net"]
    pm["drawdown"] = {"max_drawdown_net": dd, "max_drawdown_universe": s["max_drawdown_bench"], "kill_switch": KILL_SWITCH_DD,
                      "exposure_to_stay_within_8pct": KILL_SWITCH_DD / abs(dd),
                      "SUPPORTED": [f"maximum drawdown {dd * 100:.1f}%, the same as the equal-weight universe's ({s['max_drawdown_bench'] * 100:.1f}%): "
                                    f"the strategy carries the market's drawdown; to stay within the 8% paper kill switch it would have "
                                    f"had to hold about {KILL_SWITCH_DD / abs(dd) * 100:.0f}% of capital in stocks"],
                      "decision": "REJECTED FROM ADVANCEMENT UNDER CURRENT CONSTRAINTS; escalated for independent assessment; the 8% "
                                  "threshold is not changed"}
    # 12. economic explanations
    pm["economics"] = {"SUPPORTED": ["the cash-conversion signal kept the predicted sign in both windows (development +0.10%/month, "
                                     "evaluation +0.15%/month) and in both evaluation halves, but at t 0.5 and 0.3: no evidence of an edge, "
                                     "no evidence against a small one"],
                       "POSSIBLE": ["the accrual and cash-flow anomalies are published (since 1996) and may be largely priced",
                                    "annual filings arrive late (see data)", "the momentum drag of the weak-price filter may hide a "
                                    "small cash-conversion effect (C72-01 asks this; it needs fresh data)",
                                    "a cash-conversion effect may exist only in smaller, less covered stocks, outside or at the edge of "
                                    "the 1,000 most traded"]}
    pm["lessons_for_design"] = [
        "test the signal's information with more power (monthly rank correlation across all stocks, long-short spread) beside the "
        "long-only portfolio; decide on preregistered criteria for both",
        "report the minimum detectable effect before a test runs; do not spend a held-out window on a test with under 20% power at a "
        "plausible effect size",
        "count trials by name with hypothesis-signed Sharpe ratios",
        "treat the 8% kill switch as an advancement constraint from the start: every long-only stock strategy so far carried the "
        "market's drawdown",
    ]
    return pm


def escalations() -> list:
    """Every tested FB72 strategy whose drawdown is incompatible with the 8% paper kill switch."""
    out = []
    for stage, f in (("development", "dev/results.json"), ("evaluation", "eval/results.json")):
        r = _j(f)
        if not r:
            continue
        for k, s in r["strategies"].items():
            if stage == "development" and not k.endswith(":base"):
                continue
            sid = k.split(":")[0]
            dd = s.get("max_drawdown_net")
            if s.get("sign_predicted", 1) < 0 or dd is None:
                continue
            if dd < -KILL_SWITCH_DD:
                out.append({"strategy": sid, "stage": stage, "max_drawdown": dd, "universe_drawdown": s.get("max_drawdown_bench"),
                            "kill_switch": KILL_SWITCH_DD, "exposure_needed": KILL_SWITCH_DD / abs(dd),
                            "decision": "REJECTED FROM ADVANCEMENT UNDER CURRENT CONSTRAINTS",
                            "escalated_to": ["BOT 2 (claude-2) as independent reviewer", "the owner / CEO"],
                            "note": "the threshold is not weakened; an exposure-capped design would be a new strategy with its own test"})
    return out


def record() -> dict:
    pm = run()
    p = OUT / "postmortem.json"
    p.write_text(json.dumps(pm, indent=1, default=float))
    import hashlib
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if not any(r["kind"] == "postmortem" for r in RG.load()):
        RG.append("postmortem", {"file": "data/fb72/postmortem.json", "file_hash": h, "strategy": "H72-14",
                                 "trial_reconciliation": pm["multiple_testing"]["SUPPORTED"], "dsr_sensitivity": pm["multiple_testing"]["dsr_sensitivity"],
                                 "mde_80pct": pm["power"]["evaluation_gate"]["mde_80pct"]})
        for e in escalations():
            RG.append("escalation", e)
    return pm


def _fmt(x):
    return "n/a" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))


if __name__ == "__main__":
    out = record()
    print(json.dumps({k: out[k] for k in ("criteria_reading", "power")}, indent=1, default=float)[:3000])
    print(json.dumps(out["multiple_testing"]["dsr_sensitivity"], indent=1))
