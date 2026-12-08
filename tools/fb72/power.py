"""
power.py - what a test can and cannot detect, stated BEFORE it runs.

FB72's postmortem said that confirming a 0.3%/month edge would take about 420 months. This module writes down the
assumptions behind that figure, shows how it moves when they change, and gives the minimum detectable effect (MDE)
for the designs FB72 can actually run. Everything is computed from recorded result files; no return is recomputed.

The figure. months = ((z_gate + z_power) * sd / effect)^2 * VIF, with
  z_gate   the t-statistic the test must reach (2.0 in FB72-PROTOCOL-1's evaluation gate; one-sided)
  z_power  the normal quantile of the wanted power (0.8416 for 80%)
  sd       standard deviation of the monthly excess return over the benchmark (tracking error)
  effect   the true mean monthly excess return
  VIF      variance inflation from serial correlation; (1+rho)/(1-rho) for AR(1); 1 if months are independent
Assumptions of the 420: independent months (VIF 1), sd fixed at H72-14's 2.17%/month, a constant effect, a normal
test statistic, ONE test (no multiple-comparison allowance), a long-only portfolio measured against the equal-weight
universe. Each is examined in `sensitivity()`.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import stats as ST

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "fb72"


def z(p: float) -> float:
    return ST.norm_ppf(p)


def months_needed(effect: float, sd: float, z_gate: float = 2.0, power: float = 0.80, vif: float = 1.0) -> float:
    return ((z_gate + z(power)) * sd / effect) ** 2 * vif


def mde(months: float, sd: float, z_gate: float = 2.0, power: float = 0.80, vif: float = 1.0) -> float:
    """The smallest true monthly effect the design detects with the given power."""
    return (z_gate + z(power)) * sd * math.sqrt(vif / months)


def power_at(effect: float, months: float, sd: float, z_gate: float = 2.0, vif: float = 1.0) -> float:
    return ST.norm_cdf(effect / (sd * math.sqrt(vif / months)) - z_gate)


def vif_ar1(rho: float) -> float:
    return (1 + rho) / (1 - rho)


def gate_for_family(k: int, alpha: float = 0.05) -> float:
    """One-sided Bonferroni gate for k tests at family-wise alpha."""
    return z(1 - alpha / max(1, k))


def autocorr(x: list, lag: int) -> float | None:
    n = len(x)
    if n <= lag + 2:
        return None
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x)
    return sum((x[i] - m) * (x[i - lag] - m) for i in range(lag, n)) / v if v > 0 else None


def recorded_inputs() -> dict:
    """What the recorded H72-14 evaluation series says about the inputs of the 420-month figure."""
    ev = json.loads((OUT / "eval" / "results.json").read_text())["strategies"]["H72-14"]
    ser = [r["net"] - r["bench"] for r in ev["series"]]
    n = len(ser)
    m = sum(ser) / n
    sd = math.sqrt(sum((a - m) ** 2 for a in ser) / (n - 1))
    se_iid = sd / math.sqrt(n)
    se_nw = ev["net_excess"]["se"]
    return {"months": n, "mean": m, "sd_sample": sd, "se_iid": se_iid, "se_newey_west_3_lags": se_nw, "variance_ratio_nw_over_iid": (se_nw / se_iid) ** 2,
            "autocorrelation": {f"lag {k}": autocorr(ser, k) for k in (1, 2, 3)},
            "effective_months": n / ((se_nw / se_iid) ** 2),
            "note": "35 months estimate a variance ratio poorly: with independent months the standard error of a lag-1 autocorrelation is "
                    f"about {1 / math.sqrt(n):.2f}, so the ratio is uncertain, not known"}


def derivation() -> dict:
    r = recorded_inputs()
    sd = r["sd_sample"]
    base = months_needed(0.003, sd)
    return {"reported": "about 420 months to detect 0.3%/month",
            "formula": "months = ((z_gate + z_power) * sd / effect)^2 * VIF", "inputs": {"z_gate": 2.0, "z_power": z(0.80), "sd": sd, "effect": 0.003, "VIF": 1.0},
            "result_months": base,
            "assumptions": [
                "independent months (VIF = 1): the formula used the plain standard deviation, not the Newey-West standard error the gate itself uses",
                f"tracking error fixed at {sd * 100:.2f}%/month, the sample value of one 35-month window; it could be higher or lower in another period",
                "the true effect is constant over time",
                "the test statistic is normal; with 35-420 months a t-distribution changes little",
                "a one-sided test at t >= 2.0 (p about 0.023), the gate of FB72-PROTOCOL-1; no allowance for testing several strategies",
                "80% power: one real edge in five would still be missed",
                "the design: 50-odd names, long only, against the equal-weight universe gross of costs"],
            "with_the_recorded_newey_west_inflation": {"variance_ratio": r["variance_ratio_nw_over_iid"],
                                                       "months": base * r["variance_ratio_nw_over_iid"],
                                                       "reading": "the evaluation's own Newey-West standard error was larger than the independent-months "
                                                                  "one; taken at face value the requirement rises from about 420 to about "
                                                                  f"{base * r['variance_ratio_nw_over_iid']:.0f} months. The earlier figure was therefore optimistic."},
            "recorded_inputs": r}


def sensitivity() -> dict:
    r = recorded_inputs()
    sd0 = r["sd_sample"]
    out = {"by_effect_and_power": {}, "by_tracking_error": {}, "by_autocorrelation": {}, "by_number_of_tests": {}, "by_gate": {}}
    for eff in (0.001, 0.002, 0.003, 0.005, 0.0075, 0.01):
        out["by_effect_and_power"][f"{eff * 100:.2f}%/month"] = {f"{int(p * 100)}% power": months_needed(eff, sd0, 2.0, p) for p in (0.5, 0.8, 0.9)}
    for sd in (0.010, 0.015, sd0, 0.030):
        out["by_tracking_error"][f"{sd * 100:.2f}%/month"] = months_needed(0.003, sd)
    for rho in (-0.1, 0.0, 0.1, 0.2, 0.3):
        out["by_autocorrelation"][f"rho {rho:+.1f}"] = {"vif": vif_ar1(rho), "months": months_needed(0.003, sd0, vif=vif_ar1(rho))}
    for k in (1, 5, 17, 51, 100):
        g = gate_for_family(k)
        out["by_number_of_tests"][f"{k} tests"] = {"bonferroni_gate_z": g, "months": months_needed(0.003, sd0, g)}
    for g, name in ((1.645, "5% one-sided"), (2.0, "FB72 gate"), (2.326, "1% one-sided"), (3.0, "3 sigma")):
        out["by_gate"][name] = months_needed(0.003, sd0, g)
    return out


def designs() -> dict:
    """Minimum detectable effects for windows FB72 could use, and for a rank-correlation (IC) test read from cycle 2."""
    r = recorded_inputs()
    sd0 = r["sd_sample"]
    out = {"long_only_excess": {}, "rank_correlation": {}}
    for months in (24, 35, 48, 60, 96, 131):
        out["long_only_excess"][f"{months} months"] = {
            "mde_80pct_gate_2.0": mde(months, sd0), "mde_with_nw_inflation": mde(months, sd0, vif=r["variance_ratio_nw_over_iid"]),
            "power_at_0.3pct": power_at(0.003, months, sd0), "power_at_0.5pct": power_at(0.005, months, sd0)}
    eco_p = OUT / "eco" / "results.json"
    if eco_p.exists():
        eco = json.loads(eco_p.read_text())
        rnd, econ = [], {}
        for k, x in eco["random"].items():
            ic = (x.get("survival") or {}).get("ic") or {}
            if ic.get("sd") and k != "RCOMBO":
                rnd.append(ic["sd"])
        for k, x in eco["agents"].items():
            ic = (x.get("survival") or {}).get("ic") or {}
            if ic.get("sd"):
                econ[k] = {"ic_sd": ic["sd"], "effective_breadth": 1 / ic["sd"] ** 2, "mde_ic_24m": mde(24, ic["sd"]), "mde_ic_60m": mde(60, ic["sd"])}
        rs = sum(rnd) / len(rnd) if rnd else None
        out["rank_correlation"] = {
            "random_scores": {"mean_monthly_ic_sd": rs, "effective_breadth": 1 / rs ** 2 if rs else None, "mde_ic_24m": mde(24, rs) if rs else None,
                              "reading": "a score with no structure has a monthly rank correlation that varies like 1/sqrt(names): close to the "
                                         "full cross-section of about 1,000 names"},
            "economic_scores": econ,
            "reading": "an economic score is correlated with common factors, so its monthly rank correlation swings far more than a random "
                       "score's. Its effective breadth (1 / variance of the monthly IC) is a few dozen to a few hundred independent bets, not "
                       "1,000. Counting names as independent observations would overstate the evidence by that ratio.",
            "why_it_matters": "a rank-correlation test uses every stock, so it has more power than a 50-name portfolio; but the gain is "
                              "limited by cross-sectional dependence, and it must be judged on the monthly series (Fama-MacBeth style), never on "
                              "pooled stock-months"}
    return out


def winners_curse() -> dict:
    """Expected best t-statistic among K independent trials of nothing."""
    return {f"{k} trials": math.sqrt(2 * math.log(k)) if k > 1 else 0.0 for k in (5, 17, 34, 51, 100)}


def build() -> dict:
    out = {"derivation_of_420": derivation(), "sensitivity": sensitivity(), "designs": designs(), "winners_curse_expected_max_t_under_null": winners_curse(),
           "rules_for_the_next_protocol": [
               "state the minimum detectable effect and the power at a plausible effect before a window is opened; record both",
               "use the Newey-West (or block-bootstrap) standard error in the power statement, not the independent-months one",
               "set the gate for the number of strategies frozen for the evaluation (family-wise), not for one",
               "judge a ranking signal on its monthly rank-correlation series and a portfolio on its monthly excess series; never pool stock-months",
               "do not open an evaluation window for a test whose power at the effect its own hypothesis claims is below 50%",
               "a failed low-power test is recorded as INCONCLUSIVE, not as evidence against the hypothesis"]}
    (OUT / "power.json").write_text(json.dumps(out, indent=1, default=float))
    return out
