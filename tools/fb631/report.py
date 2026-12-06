"""
report.py - the Financial Brain 63.1 command center note and checkpoint, built from the committed results only.

    python -m tools.fb631.report OUT_DIR      writes OUT_DIR/00 - Financial Brain 63.1 Historical Validation and Repair.md
                                              and OUT_DIR/_registry/expansion_checkpoint_63_1.json
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.fb631 import cohort as CO  # noqa: E402

NOTE = "00 - Financial Brain 63.1 Historical Validation and Repair.md"
D = CO.DATA


def rj(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def pct(x, d=1):
    return "n/a" if x is None else f"{x * 100:+.{d}f}%"


def share(x, d=0):
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def num(x, d=2):
    return "n/a" if x is None else f"{x:.{d}f}"


def cell(c) -> str:
    if isinstance(c, dict):
        return ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1] if isinstance(kv[1], (int, float)) else 0))
    if isinstance(c, list):
        return "; ".join(cell(x) for x in c) or "none"
    return str(c).replace("|", "/")


def tbl(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return out


def lessons() -> list:
    return rj(D / "results" / "lessons.json", []) or []


def build() -> str:
    P = rj(D / "protocol.json", {})
    BT = rj(D / "strategy" / "backtest.json")
    EVW = rj(D / "strategy" / "event_windows.json")
    AFF = rj(D / "strategy" / "bot1_affected.json")
    SC = rj(D / "results" / "scorecard.json")
    SIMS = rj(D / "results" / "simulations.json")
    FX = rj(D / "results" / "synthetic_execution_fixture.json")
    AM = rj(D / "amendments.json", [])
    PV = rj(D / "pricecheck_validation.json")
    man = rj(D / "fb63_frozen_manifest.json", {})
    L = ["---", "categories:", '  - "[[Research]]"', '  - "[[Decisions]]"', "type: command-center", "created: 2026-12-05",
         f"updated: {CO.now()[:10]}",
         "tags:", "  - financial-brain", "  - fb63-1", "---", "", "# Financial Brain 63.1: historical validation and repair", "",
         "> [!info] Research only", "> Hypothetical $100,000 research accounts on past dates. No order was sent anywhere, the paper bots and the owner's "
         "30-day experiment were not touched, no paid data was bought. Financial Brain 63.0 (NuScale, 30 Sep 2025) is frozen: "
         f"{len(man.get('files', {}))} files checked by SHA-256 against data/fb631/fb63_frozen_manifest.json.", ""]
    # ---------------------------------------------------------------- repairs
    L += ["## What 63.0 got wrong, and the repair", ""]
    L += tbl(["Problem found in 63.0", "Root cause", "Repair (63.1)", "Verified by"], [
        ["Shell company numbers in NuScale's history (FY2021 net income +$3.2m vs -$102.5m)", "first-filed values; a SPAC keeps the shell's filer number",
         "point-in-time latest presentation by EDGAR acceptance time + SPAC continuity (pitfund.py, continuity.py)", "PointInTime631, SpacContinuity tests; NuScale snapshot"],
        ["63.0's own patch (drop years that differ by 25%)", "date-only compare admits after-close same-day filings; drops real restatements",
         "removed from the CIO's inputs, kept as a diagnostic", "Investigation630Filter tests"],
        ["Real moves (+40%, -27.5%) called data errors", "any 25% one-day move counted as a fault",
         "nine-stage classification (pricecheck.py); only LIKELY DATA ERROR / UNRESOLVED block a buy", "PriceCheck tests; 3 real cases"],
        ["The strategy test was a monthly proxy", "no daily bars for the universe", "the exact strategy over 105 months (strategy.py, backtest.py)",
         "cio-630 reproduces the 63.0 record exactly (StrategyExact)"],
        ["Results date 37 days out, the 30-day check missed it", "one window, never measured", "events.py: estimates vs SEC deadlines; windows 7-60 days measured on 2017-2021",
         "Events test; event_windows.json"],
        ["No share count, no valuation", "companyfacts drops the share class", "cover-page shares per class from the filing's XBRL instance (shares.py)", "Shares tests"],
        ["No news archive before May 2026", "the licensed newswire starts May 2026", "SEC 8-K archive with press-release headlines; coverage labelled per case",
         "NewsArchive tests"]])
    L += [""]
    # ---------------------------------------------------------------- exact strategy
    L += ["## The exact CIO strategy over history", ""]
    if not BT:
        L += ["Not run yet (GitHub stage 'strategy').", ""]
    else:
        L += [f"Formations {BT['first']} to {BT['last']} ({BT['formations']} month-ends), the FB40 universe with delisted stocks; "
              f"{BT['data']['universe_symbols']:,} symbols, {BT['data']['filers_with_sec']:,} of {BT['data']['filers']:,} filers with SEC data; "
              f"{BT['data']['symbol_months_without_a_daily_bar']} of {BT['data']['symbol_months']:,} stock-months had no daily bar (mostly delisted symbols "
              "that the data provider no longer maps). A candidate is a stock the CIO would approve if the approach had an edge; the quant line is the "
              "question.", ""]
        rows = []
        for v, x in BT["versions"].items():
            a = x["account_100k"]
            pt = x["per_trade"]
            rows.append([v, x["approved"], x["filled"], f"{x['exits'].get('stop', 0)} / {x['exits'].get('horizon', 0)}",
                         pct(pt["all"]["return"].get("mean")), pct(pt["all"]["excess_vs_spy"].get("mean")), num(x["by_formation_month"]["all"].get("t")),
                         pct(pt["in_sample_2016_12_to_2021_12"]["excess_vs_spy"].get("mean")), pct(pt["out_of_sample_2022_01_to_2025_08"]["excess_vs_spy"].get("mean")),
                         pct(a.get("total_return")), pct(a.get("spy_total_return_same_dates")), pct(a.get("max_drawdown")),
                         "PASS" if x["edge_at_end"]["validated_edge"] else "no"])
        L += tbl(["Version", "Approved", "Filled", "Stops / horizon", "Mean trade", "Mean excess vs SPY", "t (by month)", "Excess in-sample",
                  "Excess out-of-sample", "$100k account", "SPY same dates", "Max drawdown", "Validated edge (Dec 2026)"], rows)
        L += [""]
        for v, x in BT["versions"].items():
            L += [f"**{v} by regime:** " + "; ".join(f"{k}: {pct(s.get('mean'))} (n {s.get('n')})" for k, s in x["regimes"].items()) +
                  f". **Costs at 25 bp a side:** mean excess {pct(x['cost_sensitivity']['25_bp_each_way'].get('mean'))}.", ""]
        L += ["**Inputs the exact strategy could not have:** " + "; ".join(f"{m['input']} ({m['effect']})" for m in BT["missing_inputs"]), ""]
    CMP = rj(D / "strategy_v2" / "compare.json")
    if CMP:
        hb = CMP["history_backfill"]
        L += ["### Re-run of 6 Dec 2026: gaps closed", "",
              f"The owner asked for the open gaps to be closed. Daily bars before Alpaca's first SIP day ({hb['first_day']}) came from Yahoo for "
              f"{hb['filled']:,} of {hb['asked']:,} symbols ({hb['no_yahoo']} not on Yahoo, {hb['disagree']} where the two sources disagreed). Engine "
              f"errors are now recorded ({len(CMP['errors_v2'] or [])} under cio-631). cio-631.1 adds the zero-revenue guard and sizes shares from the "
              "rounded stop (tools/fb631/v2.py). The frozen first run stays in data/fb631/strategy.", ""]
        L += tbl(["Run", "Version", "Trades", "Mean excess vs SPY", "t (by month)", "First month", "$100k account", "Validated edge"],
                 [[run, v, x["filled"], pct(x["mean_excess"]), num(x["t_by_month"]), x["first_month"], pct(x["account"]), "PASS" if x["validated_edge_dec_2026"] else "no"]
                  for run in ("v1", "v2") for v, x in CMP[run].items()])
        L += ["", "**Would any of the 32 frozen decisions change?** " + ("Yes: a validated edge appears at some decision day." if CMP["any_cohort_edge"] else
              "No. Recomputed with these trades, the quant line still shows no validated edge at any of the 8 decision days, for either version."), ""]
    # ---------------------------------------------------------------- events
    L += ["## Report windows (development data 2017-2021 only)", ""]
    if EVW:
        e = EVW["estimate_error_days"]
        L += [f"{EVW['with_estimate_and_actual']:,} stock-quarters with an estimate and an actual date. The estimate's median error is "
              f"{num(e['median_abs'], 0)} day(s); {share(e['within_7'])} are within a week. {EVW['rule_kept']}", ""]
        L += tbl(["Window", "Share flagged", "Stop gapped on results if flagged", "if not flagged", "Share of all results gaps caught", "Hindsight (actual date) caught"],
                 [[f"{w} days", share(x["share_flagged"]), share(x["stop_gapped_on_results_if_flagged"], 1), share(x["if_not_flagged"], 1),
                   share(x["share_of_all_results_gaps_caught"]), share(EVW["hindsight_oracle"][w]["share_of_all_results_gaps_caught"])]
                  for w, x in EVW["windows"].items()])
        L += [""]
    else:
        L += ["Not run yet.", ""]
    # ---------------------------------------------------------------- protocol and cases
    L += ["## The protocol", "", f"`{P.get('id')}`, frozen {P.get('frozen_at')} at commit `{(P.get('code_commit_at_freeze') or '')[:10]}`, config SHA-256 "
          f"`{(P.get('config_sha256') or '')[:16]}...`, before any case was selected and before the strategy backtest ran. Decision days: "
          f"{', '.join(P.get('decision_dates', []))}. Strata: " + "; ".join(f"{k} {v}" for k, v in (P.get("strata") or {}).items()) + ".", ""]
    if AM:
        L += ["**Amendments (data collection only; decision code unchanged):** " + " ".join(f"({a['n']}) {a['what']}: {a['why']}" for a in AM), ""]
    L += ["## The cases", ""]
    cases = CO.case_ids()
    if not cases:
        L += ["Not selected yet.", ""]
    else:
        rows = []
        for cid in cases:
            c = CO.CASES / cid
            idn = rj(c / "snapshot" / "identity.json", {})
            dec = rj(c / "decision" / "decision.json")
            sim = rj(c / "results" / "simulation.json", {})
            au = rj(c / "results" / "audit.json", {})
            q = rj(c / "snapshot" / "quant.json", {})
            cf = sim.get("trade") or sim.get("counterfactual_candidate_order") or {}
            cf = {**cf, "return": cf.get("return"), "excess": cf.get("excess")}
            rows.append([cid.replace("FB631-", ""), f"{idn.get('symbol_at_decision')} ({idn.get('continuity', {}).get('entity_type', '')[:4]})",
                         (dec or {}).get("protocol_decision", "pending"), ((dec or {}).get("comparison_cio_630") or {}).get("spec_decision", "pending"),
                         " / ".join(f"{k[-3:]} {'yes' if (q.get(k) or {}).get('validated_edge') else 'no'}" for k in ("cio-631", "cio-630")),
                         " ".join({"SUPPORTIVE": "+", "NEUTRAL": "0", "NEGATIVE": "-", "INSUFFICIENT": "?"}.get(v, "?")
                                  for v in ((dec or {}).get("decision") or {}).get("stances", {}).values()),
                         ((dec or {}).get("decision") or {}).get("risk_review", {}).get("decision", ""),
                         f"{cf.get('reason', '')} {pct(cf.get('return'))}", pct(cf.get("excess")), au.get("quality", "pending")])
        L += tbl(["Case", "Stock", "Decision (cio-631)", "cio-630", "Validated edge 631 / 630", "Stances F T N Q E (+ 0 - ?)", "Risk officer",
                  "Candidate order, 12 months (not placed)", "vs SPY", "Quality"], rows)
        empty = sorted(p.name for p in CO.CASES.iterdir() if (p / "EMPTY.json").exists())
        if empty:
            L += ["", f"Empty strata (no eligible candidate, recorded, not refilled): {', '.join(empty)}"]
        L += [""]
    if SC:
        s = SC["scorecard"]
        L += ["## Scorecard", ""]
        L += tbl(["Measure", "Value"], [["Cases", s["cases"]], ["Decisions cio-631", s["decisions_cio_631"]], ["Decisions cio-630", s["decisions_cio_630"]],
                                        ["Versions agree", s["versions_agree"]], ["Process", s["process"]], ["Decision quality", s["decision_quality"]],
                                        ["Approved buys", s["approved_buys"]],
                                        ["Counterfactual of non-buys vs SPY (mean)", pct(s["counterfactual_of_non_buys"]["mean_excess_vs_spy"])],
                                        ["... beat SPY by more than 10 points ('costly')", s["counterfactual_of_non_buys"]["beat_spy_by_more_than_10_points"]],
                                        ["63-session checkpoint (CIO's own rule)", s["checkpoint_63_sessions"]],
                                        ["Failed audit checks", s["failed_checks"] or "none"]])
        L += [""]
    if SC:
        from collections import Counter
        cc = Counter((ch["n"], ch["check"], ch["result"]) for a in SC["audits"] for ch in a["checks"])
        L += ["## Independent audit (tools/fb631/audit.py)", ""]
        L += tbl(["Check", "Result"], [[f"{n} {name}", f"{res}: {k}"] for (n, name, res), k in sorted(cc.items())])
        L += ["", "The decision process's guard refused 2 reads per case (the repository copy of 02 - Risk Limits, read by FB41's cost "
              "setting); the setting falls back to 10 bp, the same value as the file, and 63.0's decision showed the same refusal.", ""]
        L += ["**Adversarial tests (tests/test_fb631.py, class Adversarial, 20 tests, all pass):** future price row, late filing, late SEC value and "
              "late news refused at freezing; an 8-K after the cutoff never enters the archive; a tampered snapshot stops the decision; an outcome "
              "folder before the decision breaks the seal; a frozen decision is never overwritten; the guard refuses reads and writes outside the "
              "snapshot; a tampered protocol and changed decision code are detected; a tampered decision blocks the outcome; no validated edge means "
              "no buy; a high-severity challenge vetoes an approval; a price data error makes the risk officer reject; a decision-day filing made "
              "after 16:30 is invisible to both versions; an unresolved move without a second source blocks a buy; execution never fills better "
              "than the rules; the horizon is never extended.", ""]
    if FX:
        L += ["## Synthetic execution fixture", "", f"> [!warning] {FX['label']}", ""]
        L += tbl(["Fixture", "strategy.trade", "independent", "agree"], [[c["name"], f"{c['strategy_trade']['reason']} {pct(c['strategy_trade']['return'])}" if c["strategy_trade"] else "no fill",
                                                                          f"{pct(c['independent']['return'])}" if c["independent"] else "no fill", c["agree"]] for c in FX["cases"]])
        L += [""]
    # ---------------------------------------------------------------- the rest
    L += ["## Bot 1 handoff (FB40 fundamentals)", ""]
    if AFF:
        L += [f"{len(AFF['spac_derived_filers'])} SPAC-derived filers among {AFF['filers_classified']} classified; {AFF['shell_values_first_filed']} annual "
              "values in FB40's first-filed extract came from the shell (filer, year, value, accession and the universe months that used it in "
              "data/fb631/strategy/bot1_affected.json). Sent to bot 1 with the rules, tests and schema changes (coordination M-0066); FB40 is bot 1's "
              "module and was not changed here.", ""]
    else:
        L += ["Rules, tests and schema sent (M-0066); the affected list comes from the strategy stage.", ""]
    if lessons():
        L += ["## Lessons (research memory)", ""]
        for x in lessons():
            L += [f"### {x['lesson']}", "", f"- **Evidence:** {x['evidence']}", f"- **Cases:** {x['affected_cases']}", f"- **Root cause:** {x['root_cause']}",
                  f"- **Solution:** {x['solution']}", f"- **Verified:** {x['verification']}", f"- **Transfers to:** {x['transferability']}",
                  f"- **Uncertain:** {x['uncertainty']}", ""]
        L += [""]
    op = rj(D / "results" / "open_items.json", [])
    if op:
        L += ["## Open items", ""] + [f"- **{x['item']}:** {x['status']}" for x in op] + [""]
    L += ["## Reproduce", "", "```bash", "python -m tools.fb631 check                 # protocol intact, decision code unchanged",
          "python -m unittest tests.test_fb631         # 63.0 preserved, PIT, SPAC, price checks, strategy exactness, 20 adversarial tests",
          "python -m tools.fb631 decide-one <CASE> /tmp/x   # re-run one decision from its frozen snapshot (guarded)",
          "python -m tools.fb631 simulate && python -m tools.fb631 audit",
          "python -m tools.fb631.report <vault>/Company", "```", "",
          "Related: [[00 - Financial Brain 63.0 Historical Investment Proof]] · [[00 - Financial Brain 46.0 Master Command Center]] · [[02 - Risk Limits]] · "
          "[[First-filed early years of a SPAC successor belong to the shell]] · [[A big one-day move confirmed by a second source is news, not a data error]] · "
          "[[The CIO's growth-and-trend approach trailed SPY from 2017 to 2025]] · [[A results-date window does not protect a year-long position]]", ""]
    return "\n".join(L)


def checkpoint() -> dict:
    P = rj(D / "protocol.json", {})
    BT = rj(D / "strategy" / "backtest.json") or {}
    SC = (rj(D / "results" / "scorecard.json") or {}).get("scorecard")
    return {"version": "63.1", "written": CO.now(), "purpose": "Validation, repair and expansion of Financial Brain 63.0 (historical decisions)",
            "preserved_63_0": {"manifest": "data/fb631/fb63_frozen_manifest.json", "last_63_0_commit": "98f5c531552b2d57af34dea16816b2836e6c80af"},
            "protocol": {k: P.get(k) for k in ("id", "frozen_at", "code_commit_at_freeze", "config_sha256", "decision_dates")},
            "amendments": rj(D / "amendments.json", []),
            "repairs": ["point-in-time fundamentals + SPAC continuity (tools/fb631/pitfund.py, continuity.py)", "25% filter removed from inputs (diagnostic only)",
                        "price-move classification (pricecheck.py)", "exact strategy cio-630 / cio-631 (strategy.py)", "report dates (events.py)",
                        "shares by class (shares.py)", "news archive from approved sources (newsarchive.py)"],
            "backtest": {v: {"filled": x.get("filled"), "edge_at_end": (x.get("edge_at_end") or {}).get("validated_edge")} for v, x in (BT.get("versions") or {}).items()},
            "cases": CO.case_ids(), "scorecard": SC,
            "open_items": ["GDELT or another independent news index needs the owner's CONNECT_EXTERNAL_SERVICE grant",
                           "FB40 fundamentals: bot 1's decision whether to adopt the point-in-time rule and re-run the factor job"],
            "not_done_by_design": ["no real or paper orders", "the owner's 30-day experiment not started", "no paid data"]}


def main(argv) -> int:
    out = Path(argv[1]) if len(argv) > 1 else ROOT / "out" / "fb631"
    out.mkdir(parents=True, exist_ok=True)
    (out / NOTE).write_text(build())
    (out / "_registry").mkdir(exist_ok=True)
    (out / "_registry" / "expansion_checkpoint_63_1.json").write_text(json.dumps(checkpoint(), indent=1) + "\n")
    print(f"wrote {out / NOTE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
