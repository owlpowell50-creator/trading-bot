"""
trials.py - the reconciled trial registry of FB72 cycles 1 and 2, rebuilt from the recorded result files.

It changes no recorded file. Corrections to earlier statements are listed in `reconciliation()` and written to
data/fb72/trials.json; the originals stay where they are.

Vocabulary (used the same way everywhere from FB72.1 on):
  hypothesis      an economic claim with a mechanism (a card, an agent definition, a proposal). Nothing is computed.
  strategy        an executable rule set for one hypothesis: universe, signal, entry, exit, sizing, costs.
  variant         one parameter setting of a strategy. The 'base' is the variant decisions use.
  agent           (cycle 2) a strategy with a fixed adaptation procedure: three preregistered variants, one chosen on the
                  selection period by a fixed rule, then judged on the survival period.
  trial           one signal definition whose returns were computed on market data in one research window. The unit of
                  multiple-testing counts. Running the chosen variant on the survival period continues its trial.
  control arm     a trial run only to interpret another one (H72-18 beside H72-01). It counts as a trial.
  formal test     a preregistered decision rule applied once to a named statistic (a development gate, the H72-14
                  evaluation, BOT 2's H71-0005 test). A formal test uses one or more trials.
  random control  an agent with random scores put through the same procedure. It measures how often the procedure passes
                  noise. It is a computation, not a trial of an economic hypothesis, and never enters a deflated Sharpe count.
  baseline        a portfolio of an already-known factor, shown for comparison. Never a candidate.
  post-hoc run    a computation added after results were seen. It can inform design; it is never evidence.

Sharpe ratio (one definition from now on): mean / SAMPLE standard deviation (n-1) of the monthly net excess return over
the equal-weight universe, not annualised, multiplied by the hypothesis's predicted sign (so 'positive' always means
'the hypothesis's direction'). The recorded files keep their original values (two definitions, raw signs).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import stats as ST

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "fb72"


def _j(p):
    p = OUT / p
    return json.loads(p.read_text()) if p.exists() else None


def sharpe_sample(xs: list) -> float | None:
    x = [v for v in xs if v is not None]
    n = len(x)
    if n < 3:
        return None
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m / sd if sd > 0 else None


def cycle1() -> list:
    dev, ev, pre = _j("dev/results.json"), _j("eval/results.json"), _j("eval_prereg.json")
    out = []
    recorded_pre = pre["trial_srs"]
    for i, (k, s) in enumerate(dev["strategies"].items()):
        sid, var = k.split(":")
        ser = [r["net"] - r["bench"] for r in s["series"]]
        sign = s["sign_predicted"]
        sr = sharpe_sample(ser)
        out.append({"trial": f"C1-D{i + 1:02d}", "cycle": 1, "window": "development 2017-01..2020-12", "strategy": sid, "variant": var,
                    "role": "control arm" if var == "control" else ("base" if var == "base" else "variant"), "predicted_sign": sign,
                    "months": len(ser), "mean_net_excess": sum(ser) / len(ser), "sharpe_raw_sample_sd": sr,
                    "sharpe_signed": sr * sign if sr is not None else None,
                    "recorded": {"lab_develop_population_sd_raw": (s["net_excess"]["mean"] / ST.moments(ser)["sd"]) if ST.moments(ser).get("sd") else None,
                                 "deflated_sharpe_block_signed_population_sd": s["deflated_sharpe"].get("sr_monthly"),
                                 "eval_prereg_trial_srs_sample_sd_raw": recorded_pre[i] if i < len(recorded_pre) else None},
                    "source": f"data/fb72/dev/results.json strategies['{k}'].series"})
    s = ev["strategies"]["H72-14"]
    ser = [r["net"] - r["bench"] for r in s["series"]]
    sr = sharpe_sample(ser)
    out.append({"trial": "C1-E01", "cycle": 1, "window": "evaluation 2021-07..2024-05", "strategy": "H72-14", "variant": "base",
                "role": "preregistered child (evaluation only)", "predicted_sign": 1, "months": len(ser), "mean_net_excess": sum(ser) / len(ser),
                "sharpe_raw_sample_sd": sr, "sharpe_signed": sr,
                "recorded": {"deflated_sharpe_block_signed_population_sd": s["deflated_sharpe"].get("sr_monthly"),
                             "eval_prereg_trial_srs_sample_sd_raw": None},
                "note": "counted as the 17th trial in the evaluation preregistration; it has no development Sharpe ratio because it "
                        "never ran on the development window",
                "source": "data/fb72/eval/results.json strategies['H72-14'].series"})
    return out


def cycle2() -> list:
    eco = _j("eco/results.json")
    if not eco:
        return []
    out, n = [], 0
    for aid, x in eco["agents"].items():
        for v, y in (x.get("variants") or {}).items():
            n += 1
            ne = y["selection"]["net_excess"]
            sr = ne["mean"] / ne["sd"] if ne.get("sd") else None
            chosen = v == x.get("chosen")
            row = {"trial": f"C2-A{n:02d}", "cycle": 2, "window": "development: selection 2017-01..2018-12" + ("; survival 2019-01..2020-12" if chosen else ""),
                   "strategy": aid, "variant": v, "role": "combination agent" if aid == "COMBO" else ("agent variant (chosen)" if chosen else "agent variant"),
                   "predicted_sign": 1, "months": ne.get("n"), "mean_net_excess": ne.get("mean"), "sharpe_raw_sample_sd": sr, "sharpe_signed": sr,
                   "empty_months_selection": y["selection"].get("empty_months"),
                   "source": f"data/fb72/eco/results.json agents['{aid}'].variants['{v}'].selection (EXEC-2 costs)"}
            if chosen and x.get("survival"):
                sn = x["survival"]["net_excess"]
                row["survival"] = {"months": sn.get("n"), "mean_net_excess": sn.get("mean"),
                                   "sharpe_signed": (sn["mean"] / sn["sd"]) if sn.get("sd") else None,
                                   "empty_months": x["survival"].get("empty_months"), "eliminated_by": x.get("eliminated_by")}
            out.append(row)
    h = eco.get("h71_0005")
    if h:
        ls = h["long_short_sector_relative_net"]
        out.append({"trial": "C2-F01", "cycle": 2, "window": "development 2017-01..2020-12", "strategy": "H71-0005 (BOT 2)", "variant": "as specified",
                    "role": "formal test (two statistics: long-short and long-only, one decision rule)", "predicted_sign": 1, "months": ls["n"],
                    "mean_net_excess": ls["mean"], "sharpe_raw_sample_sd": ls["mean"] / ls["sd"], "sharpe_signed": ls["mean"] / ls["sd"],
                    "source": "data/fb72/eco/results.json h71_0005.long_short_sector_relative_net (flat 10 bp a side)"})
    return out


def counts() -> dict:
    eco = _j("eco/results.json") or {}
    sens = _j("eco/sensitivity_flat10.json") or {}
    c1, c2 = cycle1(), cycle2()
    from . import critique as CR, ideas as I
    verd = {}
    for c in I.CARDS:
        verd.setdefault(CR.review(c["id"])["committee"]["verdict"], []).append(c["id"])
    measured_c1 = sorted({t["strategy"] for t in c1})
    never = sorted(c["id"] for c in I.CARDS if c["id"] not in measured_c1)
    pop_e = {k: x for k, x in (eco.get("agents") or {}).items()}
    pop_r = {k: x for k, x in (eco.get("random") or {}).items()}
    x4_e = sorted(k for k, x in pop_e.items() if "X4_execution" in (x.get("eliminated_by") or []))
    x4_r = sorted(k for k, x in pop_r.items() if "X4_execution" in (x.get("eliminated_by") or []))
    return {
        "cycle_1": {
            "hypothesis_cards": len(I.CARDS), "committee_verdicts": {k: len(v) for k, v in sorted(verd.items())},
            "strategy_specifications": 11, "selected_for_development": 5, "preregistered_child": 1,
            "trials_on_development_window": len([t for t in c1 if t["trial"].startswith("C1-D")]),
            "of_which": {"base": 5, "variants": 10, "control_arm": 1},
            "trials_on_evaluation_window": 1, "registered_trial_count_for_deflated_sharpe": 17,
            "sharpe_ratios_listed_in_the_preregistration": 16,
            "hypotheses_with_any_return_computed": measured_c1, "hypotheses_never_measured": never,
            "formal_tests": {"development_gates": 5, "evaluation_gate": 1},
            "challengers_proposed_after_results": 3},
        "cycle_2": {
            "economic_agents": len([k for k in pop_e if k != "COMBO"]), "variants_per_agent": 3,
            "agent_variant_trials": len([t for t in c2 if t["trial"].startswith("C2-A") and t["strategy"] != "COMBO"]),
            "combination_trials": len([t for t in c2 if t["strategy"] == "COMBO"]), "formal_tests": 1,
            "trials_counted_on_the_development_window": (eco.get("population") or {}).get("trials_counted_on_this_window"),
            "how_51_is_made": "16 (cycle 1 development) + 33 (agent variants) + 1 (combination) + 1 (H71-0005)",
            "random_control_agents": len([k for k in pop_r if k != "RCOMBO"]), "random_definitions_computed": 3 * len([k for k in pop_r if k != "RCOMBO"]),
            "random_combination": 1 if "RCOMBO" in pop_r else 0, "baselines": len(eco.get("baselines") or {}),
            "population_entries": {"economic": len(pop_e), "random": len(pop_r), "total": len(pop_e) + len(pop_r)},
            "x4_execution_fired": {"economic": len(x4_e), "random": len(x4_r), "total": len(x4_e) + len(x4_r),
                                   "not_fired_for": sorted(set(pop_e) - set(x4_e)) + sorted(set(pop_r) - set(x4_r))},
            "survivors_preregistered": {"economic": sum(1 for k, x in pop_e.items() if x.get("survived") and k != "COMBO"),
                                        "random": sum(1 for k, x in pop_r.items() if x.get("survived") and k != "RCOMBO")},
            "post_hoc_runs": 1 if sens else 0,
            "post_hoc_would_pass": {"economic": sorted(k for k, x in (sens.get("agents") or {}).items() if x.get("survived")),
                                    "random": sorted(k for k, x in (sens.get("random") or {}).items() if x.get("survived"))},
            "max_drawdown_range_of_economic_entries": [min(x["survival"]["max_drawdown_net"] for x in pop_e.values() if x.get("survival")),
                                                       max(x["survival"]["max_drawdown_net"] for x in pop_e.values() if x.get("survival"))] if pop_e else None},
        "windows": {"development 2017-01..2020-12": "used by cycle 1 (16 trials), cycle 2 (34 trials + 1 formal test, 61 random runs, 6 baselines) and one post-hoc re-run",
                    "evaluation 2021-07..2024-05": "opened once (H72-14); factor proxies for the window were also computed and seen",
                    "after 2024-06-28": "never loaded by FB72"}}


def reconciliation() -> list:
    """Every count or statistic that was stated inconsistently, with what is correct. Originals are not edited."""
    c = counts()
    pre = _j("eval_prereg.json")
    return [
        {"item": "17 registered trials vs 16 Sharpe ratios", "where": "data/fb72/eval_prereg.json (n_trials 17, trial_srs 16 values)",
         "explanation": "16 development definitions each have a Sharpe ratio; the 17th counted trial is H72-14 itself, which never ran on the development "
                        "window and so has none. The count is right; the list is one short by construction.", "status": "explained, records unchanged"},
        {"item": "two Sharpe definitions in cycle 1", "where": "lab.develop (population sd) vs decide.eval_plan (sample sd)",
         "explanation": "about 1% apart (sqrt(48/47)); FB72.1 uses the sample standard deviation everywhere (trials.sharpe_sample)", "status": "defined going forward"},
        {"item": "raw-sign Sharpe ratios of avoid lists", "where": "trial_srs in the evaluation preregistration; lab.develop's trial list",
         "explanation": "H72-13 (three variants) and the H72-18 control predicted UNDERperformance but entered the trial variance with raw positive "
                        "values (+0.41..+0.50, +0.27). Hypothesis-signed they are negative. Signed variance changes H72-14's deflated Sharpe "
                        "probability from 0.029 to about 0.036: no change of verdict.", "status": "corrected in data/fb72/trials.json; records unchanged"},
        {"item": "'rejected before testing': 12 or 13", "where": "first FB72 report (12, though its own list summed to 13); scorecard (13)",
         "explanation": f"{len(c['cycle_1']['hypotheses_never_measured'])} cards never had a return computed "
                        f"({', '.join(c['cycle_1']['hypotheses_never_measured'])}). 13 cards were not tested as their own strategy: those 12 plus H72-18, "
                        "which was merged and measured only as H72-01's control arm. The '12' in the first report was an arithmetic slip against its own list.",
         "status": "both numbers defined; the first report's '12' was wrong as written"},
        {"item": "X4 (execution) eliminations: 'every agent' / '30 of 33'", "where": "commit 6d872bd message; one lesson (corrected by registry seq 218)",
         "explanation": f"{c['cycle_2']['x4_execution_fired']['total']} of {c['cycle_2']['population_entries']['total']} population entries: "
                        f"{c['cycle_2']['x4_execution_fired']['random']} of {c['cycle_2']['population_entries']['random']} random "
                        f"(20 agents + their combination) and {c['cycle_2']['x4_execution_fired']['economic']} of "
                        f"{c['cycle_2']['population_entries']['economic']} economic (11 agents + their combination). Not fired for "
                        f"{', '.join(c['cycle_2']['x4_execution_fired']['not_fired_for'])}.", "status": "clarification recorded (registry, CLARIFICATIONS.md)"},
        {"item": "'0 of 12 economic, 0 of 21 random' vs '0 of 11, 0 of 20'", "where": "commit 6d872bd subject vs reports and the scorecard",
         "explanation": "the same result: the commit subject counts the two combination entries, the reports count agents only", "status": "explained"},
        {"item": "drawdown range '27-37%'", "where": "FB72 cycle-2 report and messages (BOT 2's review item R15)",
         "explanation": "27.1% to 36.5% is the range of the five ESCALATED cycle-1 strategies (four development bases and the H72-14 evaluation). "
                        "H72-13's 25.3% belongs to an avoid list and was not escalated. Cycle 2's twelve economic entries ran from "
                        f"{abs(c['cycle_2']['max_drawdown_range_of_economic_entries'][1]) * 100:.1f}% to "
                        f"{abs(c['cycle_2']['max_drawdown_range_of_economic_entries'][0]) * 100:.1f}%: all beyond 8%, none advanced, none escalated one by one.",
         "status": "scope of the range clarified"},
        {"item": "E05 and E11 'net excess t -22'", "where": "data/fb72/eco/sensitivity_flat10.json",
         "explanation": "both agents held no stocks in any of the 24 survival months (fewer than 20 qualified), so their series is the universe minus "
                        "a tiny constant fee; the t-statistic is an artefact of a near-zero variance, not a result", "status": "labelled; an active-month floor is in the next protocol"},
        {"item": "X6 wording (BOT 2's review item R8)", "where": "eco.ELIM['X6_overfitting'] text: 'the selection-period t'",
         "explanation": "the code uses the selection-period NET EXCESS t; the text did not say which. Under BOT 2's other reading (rank-correlation t) "
                        "three already-eliminated entries gain a flag and no survival changes.", "status": "text gap acknowledged; the next protocol names the statistic"},
        {"item": "H71-0005 universe not named in the protocol text (BOT 2's review item R11)", "where": "eco.protocol_body()['h71_0005']",
         "explanation": "the code uses FB72's point-in-time FB40 universe (lab.Data.U) as for every agent; the frozen text did not say so", "status": "text gap acknowledged"},
        {"item": "duplicate decision record", "where": "registry seq 207 and 208", "explanation": "a recording script failed after writing and was run again; "
         "seq 209 marks 208 as the duplicate", "status": "already corrected by an appended record"},
        {"item": "trials listed in the evaluation preregistration", "where": f"n_trials {pre['n_trials']}", "explanation": "see the first item; every trial is now "
         "listed by name with its Sharpe ratio in data/fb72/trials.json", "status": "listed"},
    ]


def deflated_consistent() -> dict:
    """H72-14's deflated Sharpe probability with one Sharpe definition and hypothesis-signed trial ratios."""
    c1 = cycle1()
    dev = [t["sharpe_signed"] for t in c1 if t["trial"].startswith("C1-D") and t["sharpe_signed"] is not None]
    ev = _j("eval/results.json")["strategies"]["H72-14"]
    ser = [r["net"] - r["bench"] for r in ev["series"]]
    m = sum(dev) / len(dev)
    var = sum((x - m) ** 2 for x in dev) / (len(dev) - 1)
    d = ST.deflated_sharpe(ser, 17, var)
    return {"trials": 17, "trial_sharpe_variance_signed_sample": var, "dsr": d.get("dsr"), "recorded_dsr": ev["deflated_sharpe"]["dsr"],
            "note": "stats.deflated_sharpe itself uses the population sd for the tested series (a 1.5% difference at 35 months); the verdict "
                    "(far below 0.95) is the same under every reading"}


def build() -> dict:
    out = {"vocabulary": __doc__.split("Vocabulary")[1].split("Sharpe ratio")[0].strip(), "sharpe_definition": "mean / sample sd (n-1) of monthly net "
           "excess over the equal-weight universe, not annualised, times the predicted sign",
           "trials": cycle1() + cycle2(), "counts": counts(), "reconciliation": reconciliation(), "h72_14_deflated_sharpe_consistent": deflated_consistent()}
    (OUT / "trials.json").write_text(json.dumps(out, indent=1, default=float))
    return out
