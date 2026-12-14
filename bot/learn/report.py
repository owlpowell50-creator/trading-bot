"""
report.py - the learning scorecard, the research queue, the Obsidian notes and the checkpoint. Every number comes
from the journal and registries (which come from the bots' own records); groups smaller than the minimum sample
show their count and a confidence interval instead of a verdict.
"""
from __future__ import annotations

import json
import re
from datetime import date
from statistics import fmean

from ..data import ROOT
from .tdist import t_critical
from .core import (COMPANY, LEARNING, REGISTRY, Log, challengers_log, fold_lessons, holdout_log, journal, lessons_log,
                   now_utc, strategies_log, versions)

MIN_GROUP = 20          # trades needed before a group's average is called anything
VERSION = "39.0"


def _ci(v):
    """95% range of the average R: Student-t with n - 1 degrees of freedom (1.96 was too narrow for small groups)."""
    if len(v) < 2:
        return None
    m = fmean(v)
    sd = (sum((a - m) ** 2 for a in v) / (len(v) - 1)) ** 0.5
    t = t_critical(len(v) - 1)
    return (round(m - t * sd / len(v) ** 0.5, 2), round(m + t * sd / len(v) ** 0.5, 2))


def _usd(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"+${x:,.0f}"


def _fmt_ci(v):
    c = _ci(v)
    return "—" if c is None else f"{c[0]:+.2f} to {c[1]:+.2f}"


def _load_state(name, default=None):
    try:
        return json.loads((ROOT / "state" / name).read_text())
    except Exception:  # noqa: BLE001
        return default


def reviews(J: Log) -> list:
    """Every post-trade review with its amendments applied (corrections never edit the original record)."""
    recs = J.load()
    fixes = {}
    for r in recs:
        if r["kind"] == "amendment" and r.get("ref"):
            fixes.setdefault(r["ref"], []).append(r["data"]["changes"])
    out = []
    for r in recs:
        if r["kind"] == "review":
            d = json.loads(json.dumps(r["data"]))
            for ch in fixes.get(r["id"], []):
                d.update(ch)
            out.append(d)
    return out


def group_stats(rows: list, key) -> list:
    g = {}
    for rv in rows:
        if rv.get("r") is not None:
            g.setdefault(key(rv), []).append(rv["r"])
    out = []
    for k, v in sorted(g.items(), key=lambda kv: str(kv[0])):
        out.append({"group": k, "n": len(v), "avg_r": round(fmean(v), 3), "ci95": _ci(v), "win_rate": round(sum(x > 0 for x in v) / len(v), 2),
                    "enough": len(v) >= MIN_GROUP})
    return out


def scorecard(J: Log, L: Log, V: Log, C: Log, fc: dict, opp: dict) -> dict:
    rv = reviews(J)
    les = fold_lessons(L)
    mistakes = [m for r in rv for m in r["mistakes"]]
    by_cat = {}
    for m in mistakes:
        by_cat[m["category"]] = by_cat.get(m["category"], 0) + 1
    # recurring mistake rate: share of mistakes whose kind had already happened on an earlier trade
    seen, repeats = set(), 0
    for r in sorted(rv, key=lambda x: x["trade"]):
        for m in r["mistakes"]:
            k = (m["category"], m["kind"])
            repeats += k in seen
            seen.add(k)
    evals = [r["data"] for r in C.load() if r["kind"] == "evaluation"]
    st = {s: sum(1 for x in les.values() if x["status"] == s) for s in
          ("DISCOVERED", "UNDER INVESTIGATION", "HYPOTHESIS PROPOSED", "BACKTESTED", "OUT-OF-SAMPLE TESTED", "PAPER VALIDATED",
           "APPROVED", "REJECTED", "SUPERSEDED", "INSUFFICIENT EVIDENCE")}
    rs = [r["r"] for r in rv if r.get("r") is not None]
    after_fix = [r for r in rv if r["date"] >= "2026-11-27"]
    before_fix = [r for r in rv if r["date"] < "2026-11-27"]
    carried = lambda rows: sum(1 for r in rows for m in r["mistakes"] if m["kind"] == "position carried overnight")  # noqa: E731
    return {
        "process": {
            "trades_reviewed": len(rv), "trades_with_a_mistake": sum(1 for r in rv if r["mistakes"]),
            "mistakes_by_category": by_cat, "recurring_mistake_share": round(repeats / len(mistakes), 2) if mistakes else None,
            "rule_compliance": round(sum(1 for r in rv if not r["mistakes"]) / len(rv), 2) if rv else None,
            "carried_overnight_before_27_nov": f"{carried(before_fix)} of {len(before_fix)}",
            "carried_overnight_since_27_nov": f"{carried(after_fix)} of {len(after_fix)}",
            "lessons_by_status": st, "lessons_total": len(les),
            "challengers_evaluated": len(evals), "challengers_rejected": sum(1 for e in evals if e["decision"] == "REJECT"),
            "challengers_recommended": sum(1 for e in evals if e["decision"].startswith("RECOMMEND")),
            "forecasts_registered": fc.get("registered"), "forecasts_scored": fc.get("scored"),
            "skipped_candidates_replayed": opp.get("skipped_replayed"),
        },
        "performance": {
            "day_trades": len(rs), "avg_r": round(fmean(rs), 3) if rs else None, "ci95": _ci(rs),
            "win_rate": round(sum(x > 0 for x in rs) / len(rs), 2) if rs else None,
            "pnl_usd": round(sum(r.get("pnl_usd") or 0 for r in rv), 2),
            "by_version": group_stats(rv, lambda r: r["version"]),
            "note": f"{len(rs)} trades: far too few to tell skill from luck (a +0.03R edge needs thousands of trades)",
        },
        "forecasts": fc, "opportunities": opp,
        "distinction": "Process measures (mistakes, compliance, lessons) can improve without any change in returns; "
                       "they are reported separately and neither is used to claim the other.",
    }


def research_queue(J: Log, L: Log, sc: dict, fc: dict, opp: dict) -> list:
    """Rank open problems by expected research value x reliability of the evidence (documented, simple)."""
    items = []
    les = fold_lessons(L)
    impact = {"high": 3, "medium": 2, "low": 1}
    for lid, x in les.items():
        if x["status"] in ("APPROVED", "REJECTED", "SUPERSEDED", "PAPER VALIDATED") or \
                (x["status"] == "OUT-OF-SAMPLE TESTED" and x.get("negative_knowledge")):
            continue                     # done, or waiting only for the owner's decision (listed separately)
        imp = "high" if x.get("category") in ("execution", "risk") else "medium" if x.get("category") in ("strategy", "research") else "low"
        rel = 3 if x.get("supporting") or "run" in (x.get("evidence") or "") else 2
        items.append({"item": f"{lid}: {x['title']}", "status": x["status"], "next": x.get("validation") or x.get("correction"),
                      "impact": imp, "reliability": rel, "score": impact[imp] * rel})
    if (fc.get("scored") or 0) < fc.get("min_to_judge", 30):
        items.append({"item": "Score the time machine: too few forecasts with outcomes", "status": "collecting",
                      "next": f"{fc.get('scored', 0)} of {fc.get('min_to_judge', 30)} scored forecasts; the close job replays skipped candidates daily",
                      "impact": "medium", "reliability": 2, "score": 4})
    rv = reviews(J)
    if rv and sum(1 for r in rv if "not verifiable" in r["checks"].get("entry_rule", "")) > len(rv) / 2:
        items.append({"item": "Most entries cannot be checked against their rule (no stored signal evidence)", "status": "fix proposed",
                      "next": "L-008: log every ORB decision with its evidence", "impact": "medium", "reliability": 3, "score": 6})
    return sorted(items, key=lambda x: -x["score"])


# ------------------------------------------------------------------------------------------------ notes
def _front(title, kind, extra=None):
    f = {"type": kind, "categories": ["[[Research]]"], "updated": date.today().isoformat(), "tags": ["financial-brain-39", "learning"]}
    f.update(extra or {})
    lines = ["---"]
    for k, v in f.items():
        if isinstance(v, list):
            lines.append(f"{k}:")
            lines += [f'  - "{x}"' if isinstance(x, str) and ("[" in x or ":" in x) else f"  - {x}" for x in v]
        elif isinstance(v, bool):
            lines.append(f"{k}: {'true' if v else 'false'}")
        elif v is None:
            lines.append(f"{k}:")
        else:
            lines.append(f'{k}: "{v}"' if isinstance(v, str) and (":" in v or "[" in v) else f"{k}: {v}")
    return lines + ["---", "", f"# {title}", ""]


def _safe(s: str) -> str:
    return re.sub(r"[\\/:*?\"<>|#^\[\]]", "-", s)


def lesson_note(x: dict) -> str:
    L_ = _front(f"{x['lesson']} - {x['title']}", "lesson", {
        "status": x["status"], "lesson_kind": x.get("kind"), "category": x.get("category"), "subcategory": x.get("subcategory"),
        "bots": x.get("bots") or [], "strategies": x.get("strategies") or [], "scope": x.get("scope"),
        "transferable": x.get("transferable"), "recorded": x.get("date_recorded"), "categories": ["[[Research]]", "[[Decisions]]"]})
    L_ += [f"> [!info] Status: **{x['status']}** · {x.get('category')} / {x.get('subcategory')} · scope: {x.get('scope')}", "",
           "## Evidence", "", x.get("evidence") or "—", "", f"**Statistical confidence:** {x.get('confidence') or '—'}", ""]
    if x.get("supporting"):
        L_ += ["**Supporting records** (ids in `state/learn/`): " + ", ".join(f"`{s}`" for s in x["supporting"]), ""]
    L_ += ["## Proposed correction", "", x.get("correction") or "—", "", "## Validation", "", x.get("validation") or "—", "",
           "## History", "", "| When | Status | Why |", "|---|---|---|"]
    L_ += [f"| {h['at'][:10]} | {h['status']} | {(h.get('why') or '').replace('|', '/')} |" for h in x["history"]]
    if x.get("transfers"):
        L_ += ["", "## Knowledge transfer (never automatic)", "", "| To | Scope check | Validated | How |", "|---|---|---|---|"]
        L_ += [f"| {t['target']} | {t['scope_check']} | {t['validated']} | {t['how']} |" for t in x["transfers"]]
    if x.get("evidence_log"):
        L_ += ["", "## Evidence log", ""] + [f"- {e['at'][:10]}: {e.get('note', '')}" for e in x["evidence_log"]]
    L_ += ["", "Related: [[Lesson Registry]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]", ""]
    return "\n".join(L_)


def strategy_note(v: dict, evals: list | None = None) -> str:
    L_ = _front(f"Strategy {v['strategy']} {v['version']}", "strategy-version", {
        "role": v.get("role"), "family": v.get("family"), "bot": v.get("bot"), "hypothesis": v.get("hypothesis"),
        "categories": ["[[Bot docs]]", "[[Decisions]]"]})
    L_ += [f"> [!info] Role: **{v.get('role')}**" + (f" · approved by the {v['approval']['by']}: {v['approval']['ref']}" if v.get("approval") else ""),
           "", "## Specification", "", v.get("spec") or "—", "", "## Parameters", "", "| Parameter | Value |", "|---|---|"]
    L_ += [f"| {k} | {json.dumps(val) if not isinstance(val, str) else val} |" for k, val in (v.get("params") or {}).items()]
    L_ += ["", f"**Code:** {v.get('code_ref')}  ", f"**Data:** {v.get('dataset')}  ",
           f"**Hypothesis:** [[{v.get('hypothesis')}]]" if v.get("hypothesis") else "", "",
           "## Validation", "", "| Measure | Value |", "|---|---|"]
    L_ += [f"| {k} | {val} |" for k, val in (v.get("validation") or {}).items()]
    for e in evals or []:
        L_ += [f"| validation Sharpe {e['bounds']['validation'][0]} to {e['bounds']['validation'][1]} | "
               f"{e['validation']['challenger']['sharpe']} (champion {e['validation']['champion']['sharpe']}) |",
               f"| champion vs challenger | {e['decision']}: {e['reason']} |"]
    L_ += ["", "## Limitations", ""] + [f"- {x}" for x in v.get("limitations", [])] + ["", f"**Reason for this version:** {v.get('reason')}", ""]
    L_ += __import__("tools.risk.cards", fromlist=["card_for_strategy"]).card_for_strategy(v["strategy"], v["version"])
    if v.get("roles"):
        L_ += ["## Role changes", ""] + [f"- {r['at'][:10]}: {r['role']} - {r['why']}" for r in v["roles"]] + [""]
    L_ += ["Versions are never overwritten: a change is a new version with its own record.", "",
           "Related: [[Champion vs Challenger]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]", ""]
    return "\n".join(L_)


def _lt_label() -> str:
    """CORE while the long-term bot trades its rule; the paper policy once the owner switched it to cash."""
    try:
        from .. import strategy_config as SC
        c = SC.get("long-term")
        return "cash paper policy; CORE as shadow" if c.get("mode") == "cash" else "CORE"
    except Exception:  # noqa: BLE001
        return "CORE"


def command_center(J, L, V, C, H, sc, queue, fc, opp, regimes, verify) -> str:
    rv = sorted(reviews(J), key=lambda r: r["trade"])
    les = fold_lessons(L)
    vers = versions(V)
    evals = [r["data"] for r in C.load() if r["kind"] == "evaluation"]
    sb = _load_state("scoreboard.json", {}) or {}
    lt = sb.get("long_term") or {}
    snap = _load_state("alpaca_snapshot.json", {}) or {}
    runs = (_load_state("runs.json", {}) or {}).get("runs", [])
    last = runs[-1] if runs else {}
    dt = _load_state("daytrade_live.json", {}) or {}
    eq = [d["equity"] for d in dt.get("days", []) if d.get("equity")]
    peak, dt_dd = (dt.get("start_equity") or 100000.0), 0.0
    for e in eq:
        peak = max(peak, e)
        dt_dd = min(dt_dd, e / peak - 1)
    p = sc["process"]
    perf = sc["performance"]
    L_ = _front("00 - Financial Brain 39.0 Trading Learning Command Center", "dashboard", {"categories": ["[[Research]]", "[[Bot docs]]"]})
    L_ += ["Paper money only. Every figure below comes from the bots' own records through the learning journal "
           f"(`state/learn/journal.jsonl`, {len(J.load())} records, hash chain {'intact' if verify[0] else 'BROKEN'}). "
           "Nothing here is a forecast of profit, and no lesson changes a rule without the owner's approval.", "",
           "> [!warning] Too early for performance verdicts",
           f"> {perf['note']}. Process numbers (mistakes, rule compliance, lessons) are meaningful sooner and are kept separate.", "",
           "## The two bots", "",
           "| Bot | Since | Result | Worst fall | Notes |", "|---|---|---|---|---|",
           f"| Long-term ({_lt_label()}) | {lt.get('since', '2026-11-12')} | " +
           ((f"**{last['equity_with_distributions'] / 100000 - 1:+.2%} counting the fund payouts the paper account never "
             f"credited**; broker equity {last['equity'] / 100000 - 1:+.2%} on {last['date']}")
            if last.get("equity_with_distributions") else
            (f"{last['equity'] / 100000 - 1:+.2%} broker equity on {last['date']}" if last.get("equity") else "—")) +
           (f" | {lt['worst_fall_with_payouts']:.1%} counting payouts; {(lt.get('worst_fall') or 0):.1%} broker (to {lt.get('as_of', '—')})"
            if lt.get("worst_fall_with_payouts") is not None else
            f" | {(lt.get('worst_fall') or 0):.1%} (broker, to {lt.get('as_of', '—')})") +
           f" | S&P 500 {(lt.get('benchmarks') or {}).get('S&P 500', 0):+.2%} to {lt.get('as_of', '—')} (price index) |",
           f"| Day trader | 2026-11-17 | {perf['day_trades']} closed trades, {_usd(perf['pnl_usd'])}, average "
           f"{perf['avg_r'] if perf['avg_r'] is not None else 0:+.2f}R (95% range {_fmt_ci([r['r'] for r in rv if r.get('r') is not None])}) "
           f"| {dt_dd:.1%} | {perf['win_rate'] or 0:.0%} winners |", "",
           "## Strategies: champions, trials and challengers", "",
           "| Version | Role | Hypothesis | Live from | Validation |", "|---|---|---|---|---|"]
    ev_by = {e["challenger"]: e for e in evals}
    for vid, v in sorted(vers.items()):
        val = v.get("validation") or {}
        key = next((f"{k} {val[k]}" for k in ("deflated_avg_r", "avg_r", "mechanical_core_avg_r", "cagr_1987_2026", "test_sharpe") if k in val), "")
        if vid in ev_by:
            e = ev_by[vid]
            key = (f"validation Sharpe {e['validation']['challenger']['sharpe']:.2f} vs {e['validation']['champion']['sharpe']:.2f} "
                   f"(live rule): {e['decision']}")
        L_.append(f"| [[Strategy {v['strategy']} {v['version']}\\|{vid}]] | {v.get('role')} | {v.get('hypothesis') or '—'} | "
                  f"{v.get('live_from') or '—'} | {key} |")
    L_ += ["", f"Challengers evaluated: {len(evals)} ({p['challengers_rejected']} rejected, {p['challengers_recommended']} recommended to the owner). "
           "See [[Champion vs Challenger]].", "", "## Recent completed trades (post-trade reviews)", "",
           "| Date | Trade | Version | R | Decision | Execution | Classification |", "|---|---|---|---|---|---|---|"]
    for r in rv[-10:][::-1]:
        cls = ", ".join(f"{m['category']}: {m['kind']}" for m in r["mistakes"]) or f"non-error: {r['non_error']['kind']}"
        L_.append(f"| {r['date']} | {r['symbol']} | {r['version']} | {r['r']:+.2f} | {r['decision_quality']} | {r['execution_quality']} | {cls} |")
    pos = [f"{x['symbol']} {float(x.get('qty', 0)):,.2f}" for x in snap.get("positions", [])]
    L_ += ["", "## Open positions", "", f"- Long-term: {', '.join(pos) or 'none'} (from the last snapshot; theses are judged at the next month-end, not daily)",
           "- Day trader: flat every night by rule (open trades during the session are closed at 15:55)", "",
           "## Mistakes identified (from real records)", "",
           f"- {p['trades_with_a_mistake']} of {p['trades_reviewed']} trades had a recorded mistake; rule compliance {p['rule_compliance']:.0%}" if p["rule_compliance"] is not None else "- no trades reviewed yet",
           f"- By category: " + (", ".join(f"{k} {v}" for k, v in p["mistakes_by_category"].items()) or "none"),
           f"- Positions carried overnight: {p['carried_overnight_before_27_nov']} trades before the 27 Nov close fixes, {p['carried_overnight_since_27_nov']} since",
           f"- Repeated mistakes: {p['recurring_mistake_share']:.0%} of mistakes repeated an earlier kind" if p["recurring_mistake_share"] is not None else "- Repeated mistakes: none", "",
           "## Lessons", "", "| Lesson | Status | Category | Scope | Bots |", "|---|---|---|---|---|"]
    for lid, x in sorted(les.items()):
        L_.append(f"| [[{lid}]] {x['title']} | {x['status']} | {x.get('category')} | {x.get('scope')} | {', '.join(x.get('bots') or [])} |")
    L_ += ["", "Improvements proposed: " + str(p["lessons_by_status"]["HYPOTHESIS PROPOSED"]) + " · validated on paper: " +
           str(p["lessons_by_status"]["PAPER VALIDATED"]) + " · tested out of sample: " + str(p["lessons_by_status"]["OUT-OF-SAMPLE TESTED"]) +
           " · rejected: " + str(p["lessons_by_status"]["REJECTED"]) + " · approved by the owner: " + str(p["lessons_by_status"]["APPROVED"]), "",
           "## Risk violations", ""]
    risk = [(r, m) for r in rv for m in r["mistakes"] if m["category"] == "risk"]
    try:
        from .. import killswitch as _KS
        halt = bool(_KS.halted())
    except Exception:  # noqa: BLE001
        halt = None
    L_ += [f"- {r['date']} {r['symbol']}: {m['kind']} - {m['evidence']}" for r, m in risk] or ["- none recorded"]
    L_ += [f"- Kill switch: {'TRIPPED' if halt else 'unknown' if halt is None else 'not tripped'}", "", "## Market regimes (method R1, point-in-time)", "",
           "| Regime at entry | Trades | Average R | 95% range |", "|---|---|---|---|"]
    for g in regimes:
        L_.append(f"| {g['group']} | {g['n']} | {g['avg_r']:+.2f} | {'too few' if not g['enough'] else _fmt_ci([])} |" if not g["enough"]
                  else f"| {g['group']} | {g['n']} | {g['avg_r']:+.2f} | {g['ci95'][0]:+.2f} to {g['ci95'][1]:+.2f} |")
    L_ += ["", f"Groups below {MIN_GROUP} trades show no verdict. The regime classification is described in `bot/learn/regime.py`.", "",
           "## Performance by strategy version", "", "| Version | Trades | Average R | Winners | Enough to judge |", "|---|---|---|---|---|"]
    L_ += [f"| {g['group']} | {g['n']} | {g['avg_r']:+.3f} | {g['win_rate']:.0%} | {'yes' if g['enough'] else f'no (needs {MIN_GROUP})'} |"
           for g in perf["by_version"]]
    cuts = [("symbol", lambda r: r["symbol"]), ("side", lambda r: (J.get(r["trade"]) or {}).get("data", {}).get("side", "?")),
            ("entry hour (UTC)", lambda r: r["trade"].rsplit("-", 1)[-1][:2] + ":00")]
    L_ += ["", "## Other cuts (counts only until a group reaches 20 trades)", "", "| Cut | Group | Trades | Average R | Winners |",
           "|---|---|---|---|---|"]
    for name, fn in cuts:
        L_ += [f"| {name} | {g['group']} | {g['n']} | {g['avg_r']:+.2f} | {g['win_rate']:.0%} |" for g in group_stats(rv, fn)]
    L_ += ["", "## Forecasts and skipped candidates", "",
           f"- Time machine forecasts: {fc.get('registered', 0)} registered, {fc.get('scored', 0)} scored - {fc.get('verdict')}",
           f"- Skipped skill-pack candidates replayed: {opp.get('skipped_replayed', 0)} ({opp.get('skipped_with_outcome', 0)} with an outcome) - {opp.get('verdict')}",
           "- Long-term forecasts: none were registered before 4 Dec 2026, so forecast evaluation is unavailable for that bot.",
           "", "Details: [[Forecasts and Missed Opportunities]]", "", "## Unresolved research problems (ranked)", "",
           "| # | Problem | Status | Next step |", "|---|---|---|---|"]
    L_ += [f"| {i + 1} | {q['item']} | {q['status']} | {q['next']} |" for i, q in enumerate(queue[:8])]
    waiting = [(lid, x) for lid, x in sorted(les.items()) if x["status"] in ("PAPER VALIDATED", "OUT-OF-SAMPLE TESTED")]
    if waiting:
        L_ += ["", "**Waiting for the owner's decision** (validated as far as the bots can; approval is yours): " +
               "; ".join(f"[[{lid}]] {x['status'].lower()}" for lid, x in waiting)]
    L_ += ["", "## Learning scorecard", "", "| Process | Value |", "|---|---|"]
    L_ += [f"| {k.replace('_', ' ')} | {v} |" for k, v in p.items() if not isinstance(v, dict)]
    L_ += ["", sc["distinction"], "", "Related: [[00 - Financial Brain 39.0 Self-Improving Trading Intelligence]] · [[Lesson Registry]] · "
           "[[Post-Trade Reviews]] · [[Research Queue]] · [[Demonstrations]] · [[19 - Scoreboard]] · [[21 - Best Strategies]]", ""]
    return "\n".join(L_)


def overview_note(J, L, V, C, H, verify) -> str:
    les = fold_lessons(L)
    vers = versions(V)
    ev = [r for r in C.load() if r["kind"] == "evaluation"]
    L_ = _front("00 - Financial Brain 39.0 Self-Improving Trading Intelligence", "overview", {"categories": ["[[Bot docs]]", "[[Research]]"]})
    L_ += ["The learning system of the two paper bots (owner's request, 4 Dec 2026). It records every decision and outcome in a "
           "journal that cannot be edited, reviews each closed trade, files what the records teach as lessons with a stage, "
           "tests proposed changes against the live rule with rules written down first, and reports. **It never trades, never "
           "changes a strategy, a risk limit or the kill switch, and never approves anything: the owner does.**", "",
           "> [!warning] Paper money only", "> No real-money trading, no live brokerage execution, and the 30-day paper "
           "experiment is not started (it needs the owner's authorization).", "",
           "## How it fits together", "", "```mermaid", "flowchart LR",
           "  A[Bots' records<br/>state/*.json] --> B[Journal<br/>append-only, hash-chained]",
           "  B --> C[Post-trade review<br/>15 questions, RV1]",
           "  C --> D[Lesson registry<br/>10 stages]",
           "  D --> E[Challenger version<br/>never overwrites]",
           "  E --> F[Walk-forward test<br/>criteria first, holdout register]",
           "  F --> G[Independent risk review]",
           "  G --> H{Owner decides}",
           "  B --> I[Forecast scoring<br/>skipped-candidate replay]",
           "  I --> D", "```", "",
           "## The three kinds of learning", "",
           "| Kind | What it means here | Status |", "|---|---|---|",
           f"| A. Memory | Lessons stored with scope, evidence and stage, and retrieved for a bot, strategy, symbol and regime "
           f"(`python -m bot.learn lessons`); every review lists the lessons on file | implemented: {len(les)} lessons |",
           f"| B. Strategy improvement | A change is a new version with a parent; it is tested as a challenger against the "
           f"champion and can only be recommended | implemented: {len(vers)} versions, {len(ev)} challenger evaluations |",
           "| C. Model training | Fitting a model's weights to data | **research only, not deployed**: one logistic filter for the "
           "ORB pair, retrained yearly on earlier days (`state/learn/models/`), failed its out-of-sample test ([[L-011]]); the bots "
           "are fixed rules. Notes and JSON do not change weights. See `bot/learn/training.py` |", "",
           "## Safeguards against learning the wrong thing", "",
           "- **Records cannot be rewritten.** Each line carries the hash of the one before; `python -m bot.learn verify` finds any edit "
           f"or deletion (now: {'intact' if verify[0] else 'BROKEN'}). Corrections are amendments on top of the original.",
           "- **Decision quality is judged apart from the outcome.** A stop-out inside the plan is a non-error; a win that broke a rule "
           "is a mistake.",
           "- **Small samples get no verdict.** Groups under 20 trades and forecasts under 30 show counts and ranges only.",
           "- **Criteria before results.** A challenger's acceptance criteria are written to the log before it is measured; validation "
           "decides whether the holdout is opened at all; every look at the holdout is registered, and a second look in the same "
           "family can no longer count as independent evidence.",
           "- **Luck is priced in.** Searched candidates are judged by a deflated Sharpe that accounts for how many were tried.",
           "- **No change after a loss without evidence.** Reviews point at lessons, never straight at the strategy.",
           "- **Knowledge transfer is never automatic.** A lesson moves to the other bot only with its own validation.",
           "- **Dead ideas stay dead.** Rejected ideas are kept as negative knowledge so they are not retried by accident.",
           "- **The owner approves.** APPROVED lessons and champion versions require an owner approval record; the code refuses otherwise.",
           "- **Synthetic stays synthetic.** Demonstration fixtures live in `state/learn/demo/`, never in the real journal.", "",
           "## Where things are", "",
           "| What | Where |", "|---|---|",
           "| Journal, lessons, versions, challengers, holdout register | `state/learn/*.jsonl` |",
           "| Code | `bot/learn/` (stdlib only), `tools/learn_challengers.py` (research) |",
           "| Notes | [[00 - Financial Brain 39.0 Trading Learning Command Center]], [[Lesson Registry]], [[Post-Trade Reviews]], "
           "[[Champion vs Challenger]], [[Forecasts and Missed Opportunities]], [[Research Queue]], [[Demonstrations]] |",
           "| Checkpoint | `Company/_registry/expansion_checkpoint_39.json` |", "",
           "## Commands", "", "```bash", "python -m bot.learn run            # what the workflows call after each session",
           "python -m bot.learn verify         # check every log's hash chain",
           "python -m bot.learn lessons --bot day-trader --strategy orb-pair",
           "python -m bot.learn demo           # rebuild demonstrations A-H",
           "python -m tools.learn_challengers  # champion vs challenger on the day-trading kernels (needs numpy)", "```", "",
           "## Limits", "",
           "- Before 4 Dec 2026 the bots stored only fills for ORB trades, so most entries cannot be checked against their rule (L-008).",
           "- The long-term bot registered no return forecasts before 4 Dec 2026; its theses are judged at month-ends from its fills.",
           "- The day-trading history 2016-2026 was already used to choose the live rule, so it cannot validate that rule again: only "
           "sessions from 7 Dec 2026 can (L-009).",
           "- Regime liquidity is not classified (no volume in the daily data).", ""]
    return "\n".join(L_)


def write_notes(J, L, V, C, H, sc, queue, fc, opp, regimes, verify) -> list:
    LEARNING.mkdir(parents=True, exist_ok=True)
    (LEARNING / "Lessons").mkdir(exist_ok=True)
    (LEARNING / "Strategies").mkdir(exist_ok=True)
    written = []

    def w(path, text):
        path.write_text(text, encoding="utf-8")
        written.append(str(path.relative_to(ROOT)))
    w(COMPANY / "00 - Financial Brain 39.0 Trading Learning Command Center.md", command_center(J, L, V, C, H, sc, queue, fc, opp, regimes, verify))
    w(COMPANY / "00 - Financial Brain 39.0 Self-Improving Trading Intelligence.md", overview_note(J, L, V, C, H, verify))
    les = fold_lessons(L)
    for lid, x in les.items():
        w(LEARNING / "Lessons" / f"{lid}.md", lesson_note(x))
    evs = [r["data"] for r in C.load() if r["kind"] == "evaluation"]
    for vid, v in versions(V).items():
        w(LEARNING / "Strategies" / f"Strategy {v['strategy']} {v['version']}.md",
          strategy_note(v, [e for e in evs if e["challenger"] == vid]))
    # registry
    R = _front("Lesson Registry", "registry")
    R += ["Every lesson the bots' records support, with its stage. Search by the properties (status, category, bots, "
          "strategies, scope) in Obsidian, or open a lesson note.", "",
          "| Lesson | Status | Category | Kind of mistake | Scope | Transferable | Recorded |", "|---|---|---|---|---|---|---|"]
    R += [f"| [[{lid}]] {x['title']} | {x['status']} | {x.get('category')} | {x.get('subcategory')} | {x.get('scope')} | "
          f"{x.get('transferable')} | {x.get('date_recorded')} |" for lid, x in sorted(les.items())]
    R += ["", "Statuses: DISCOVERED → UNDER INVESTIGATION → HYPOTHESIS PROPOSED → BACKTESTED → OUT-OF-SAMPLE TESTED → PAPER "
          "VALIDATED → APPROVED (owner only), or REJECTED / SUPERSEDED / INSUFFICIENT EVIDENCE.", ""]
    w(LEARNING / "Lesson Registry.md", "\n".join(R))
    # reviews
    P = _front("Post-Trade Reviews", "reviews")
    rv = sorted(reviews(J), key=lambda r: r["trade"])
    P += [f"{len(rv)} completed trades reviewed (method RV1). Decision quality and outcome are judged separately; a loss "
          "inside the plan is a non-error outcome.", "", "| Date | Trade | Version | R | Grid | Classification |", "|---|---|---|---|---|---|"]
    for r in rv[::-1]:
        cls = ", ".join(f"{m['category']}: {m['kind']}" for m in r["mistakes"]) or f"non-error: {r['non_error']['kind']}"
        P.append(f"| {r['date']} | {r['symbol']} | {r['version']} | {r['r']:+.2f} | {r['grid']} | {cls} |")
    P += ["", "## The 15 questions, latest trades", ""]
    for r in rv[::-1][:6]:
        P += [f"> [!note]- {r['date']} {r['symbol']} {r['version']} {r['r']:+.2f}R", ">"]
        P += [f"> **{k}:** {v}  " for k, v in r["questions"].items()] + [""]
    w(LEARNING / "Post-Trade Reviews.md", "\n".join(P))
    # forecasts and opportunities
    F = _front("Forecasts and Missed Opportunities", "forecasts")
    F += ["## The skill pack's time machine", "", f"Registered forecasts: {fc.get('registered', 0)}; scored: {fc.get('scored', 0)} "
          f"(a verdict needs {fc.get('min_to_judge', 30)}). {fc.get('verdict')}.", ""]
    if fc.get("calibration") and (fc.get("scored") or 0) >= fc.get("min_to_judge", 30):
        F += ["| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |", "|---|---|---|---|"]
        F += [f"| {c['p_target']} | {c['n']} | {c['mean_forecast']:.2f} | {c['observed_target_first']:.2f} |" for c in fc["calibration"]]
        F += ["", f"Brier score {fc.get('brier')} (base-rate reference {fc.get('brier_reference')}), log loss {fc.get('log_loss')}.", ""]
    F += ["## Skipped candidates", "", f"Replayed: {opp.get('skipped_replayed', 0)}; with an outcome: {opp.get('skipped_with_outcome', 0)}; "
          f"skipped average {opp.get('skipped_avg_r')}R (95% range {opp.get('skipped_ci95')}) vs taken {opp.get('taken_avg_r')}R over "
          f"{opp.get('taken_n', 0)} trades. {opp.get('verdict')}.", "",
          "Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at "
          "15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.", ""]
    if opp.get("by_reason"):
        F += ["| Skip reason | Candidates | Average R if taken |", "|---|---|---|"]
        F += [f"| {k} | {v['n']} | {v['avg_r']:+.2f} |" for k, v in opp["by_reason"].items()]
    F += ["", "## Long-term bot", "", "No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. "
          "Holdings theses are judged at the next month-end signal from the account's own fills.", ""]
    w(LEARNING / "Forecasts and Missed Opportunities.md", "\n".join(F))
    # champion vs challenger
    E = _front("Champion vs Challenger", "evaluation")
    ev = [r["data"] for r in C.load() if r["kind"] == "evaluation"]
    E += ["Acceptance criteria are written to `state/learn/challengers.jsonl` before each challenger is measured. The test period "
          "(holdout) is touched only when validation passes, and every touch is logged in `state/learn/holdout.jsonl`. "
          "The best possible verdict is RECOMMEND; promotion is the owner's decision.", "",
          "| Challenger | Family | Validation gain | Test gain | Decision | Why |", "|---|---|---|---|---|---|"]
    E += [f"| {e['challenger']} | {e['family']} | {e.get('validation_gain', 0):+.2f} | "
          f"{e['test_gain'] if e.get('test_gain') is not None else 'not touched'} | {e['decision']} | {e['reason']} |" for e in ev]
    touches = {}
    for h in H.load():
        k = (h["data"]["dataset"], tuple(h["data"]["period"]), h["data"]["family"])
        touches[k] = touches.get(k, 0) + 1
    if touches:
        E += ["", "## Holdout use", "", "| Data set | Holdout period | Family | Looks |", "|---|---|---|---|"]
        E += [f"| {k[0]} | {k[1][0]} to {k[1][1]} | {k[2]} | {n}{' (reused: no longer independent)' if n > 1 else ''} |" for k, n in touches.items()]
    for rr in [r["data"] for r in C.load() if r["kind"] == "risk_review"]:
        E += ["", f"## Independent risk review: {rr['subject']}", "",
              f"Verdict: **{'pass' if rr['pass'] else 'does not pass'}**. Recomputed from the raw daily returns by "
              f"{rr['reviewer']}; it is never given the proposal's own summary.", "", "| Check | Result | Detail |", "|---|---|---|"]
        E += [f"| {c['check']} | {'pass' if c['pass'] else '**fail**'} | {c['detail']} |" for c in rr["checks"]]
        if rr.get("stats"):
            E += ["", "| Period | Days | Sharpe | Total | Worst fall |", "|---|---|---|---|---|"]
            E += [f"| {k} | {v['n']} | {(v['sharpe'] or 0):.2f} | {(v['total'] or 0):+.1%} | {(v['maxdd'] or 0):.1%} |" for k, v in rr["stats"].items()]
    for wf in [r["data"] for r in C.load() if r["kind"] == "walk_forward"]:
        E += ["", f"## Walk-forward selection inside the {wf['family']} family", "", wf["note"][0].upper() + wf["note"][1:] +
              f" (embargo {wf['embargo']} sessions).", "",
              "| Year | Variant picked on the years before | Its Sharpe before | Its Sharpe that year |", "|---|---|---|---|"]
        E += [f"| {x['year']} | {x['picked']} | {x['train_sharpe']} | {x['oos_sharpe']} |" for x in wf["picks"]]
        E += ["", f"Chained out-of-sample Sharpe of picking that way: {wf['selection_oos']['sharpe']:.2f}; the fixed live rule over "
              f"the same days: {wf['champion_same_days']['sharpe']:.2f}. Re-picking each year did not beat keeping the rule."]
    for sr in [r["data"] for r in C.load() if r["kind"] == "search_regression"]:
        E += ["", "## What a broad search finds (regression to the mean)", "",
              f"{sr['searched']} kernel x symbol combinations ranked by their 2016-2020 Sharpe. The 20 best averaged "
              f"{sr['top_dev_avg']} there and **{sr['top_validation_avg']}** in 2021-2022; {sr['top_negative_in_validation']} of 20 "
              "were negative. The holdout stays sealed.", "", "| Kernel | Sharpe 2016-2020 | Sharpe 2021-2022 |", "|---|---|---|"]
        E += [f"| {t['kernel']} | {t['dev_sharpe']} | {t['validation_sharpe']} |" for t in sr["top"][:10]]
    for stb in [r["data"] for r in C.load() if r["kind"] == "stability"]:
        ch = stb.get("champion") or {}
        E += ["", f"## Stability (method {stb.get('method', 'S1')}): {stb['candidate']} and the live rule", "",
              f"{stb['period'][0]} to {stb['period'][1]} only (the holdout stays sealed). Yearly Sharpe ratios swing by about 1.0 "
              f"from noise alone; spread here: {stb.get('yearly_spread')} (candidate), {ch.get('yearly_spread')} (live rule). "
              f"Rolling one-year Sharpe below 0 for half a year from: {stb.get('below_from') or 'never'} (candidate), "
              f"{ch.get('below_from') or 'never'} (live rule).", "",
              f"- {stb['candidate']}: **{'unstable' if stb.get('unstable') else 'stable'}**" +
              (": " + "; ".join(stb.get("why") or []) if stb.get("why") else ""),
              f"- orb-pair@v1 (live): **{'unstable' if ch.get('unstable') else 'not flagged by S1'}**" +
              (": " + "; ".join(ch.get("why") or []) if ch.get("why") else ""), "",
              "| Year | " + stb["candidate"] + " Sharpe | Live rule Sharpe |", "|---|---|---|"]
        E += [f"| {y} | {v} | {(ch.get('yearly') or {}).get(y)} |" for y, v in (stb.get("yearly") or {}).items()]
    pcs = [r for r in C.load() if r["kind"] == "prospective_criteria"]
    for r in pcs:
        d = r["data"]
        from .evaluate import prospective_check
        if "review_points" not in d:                       # the long-term shadow NAV: judged in months, not trades
            from .. import shadow as _SH
            sm = _SH.summary()
            E += ["", f"## Prospective test of {d['subject']} (criteria registered {r['recorded_at'][:10]}, before the data)", "",
                  (f"Shadow NAV {sm['return']:+.2%} since {sm['started']} ({sm['days']} days, worst fall {sm['worst_fall']:.1%}; "
                   "simulated from closing prices)" if sm.get("started") else "The shadow NAV starts at the first daily run after the push.")
                  + f" Expectation: {d['expected_note']}. Review points: {', '.join(str(x) for x in d['review_points_months'])} months.",
                  "", f"Rule: {d['rule']}."]
            continue
        rs = [x["r"] for x in reviews(J) if x.get("version") == d["subject"] and x["date"] >= d["from"] and x.get("r") is not None]
        for so in [r for r in J.load() if r["kind"] == "shadow_outcome" and r["data"].get("strategy") == d["subject"]
                   and r["data"].get("r") is not None]:
            dec = J.get(so["ref"])
            if dec and (dec["data"].get("decision_ts") or "")[:10] >= d["from"]:
                rs.append(so["data"]["r"])                  # experimental (shadow) entries count, labelled as such below
        pc = prospective_check(rs, d["expected_avg_r"], tuple(d["review_points"]))
        E += ["", f"## Prospective test of {d['subject']} (criteria registered {r['recorded_at'][:10]}, before the data)", "",
              "Counts paper trades and, under the no-trade policy, shadow entries replayed on 5-minute bars (no fills).", "",
              f"From {d['from']}: {pc['trades']} trades so far" + (f", average {pc['avg_r']:+.2f}R" if pc.get("avg_r") is not None else "") +
              f". Expected {d['expected_avg_r']:+.3f}R a trade ({d['expected_note']}). Review points: "
              f"{', '.join(str(x) for x in d['review_points'])} trades. Verdict: **{pc['verdict']}**.", "",
              f"Rule: {d['rule']}. Excluded: {d['excluded']}."]
    E += ["", "Related: [[Strategy orb-pair v1]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]]", ""]
    w(LEARNING / "Champion vs Challenger.md", "\n".join(E))
    Q = _front("Research Queue", "queue")
    Q += ["Ranked by expected research value (impact: execution and risk 3, strategy and research 2, other 1) times the "
          "reliability of the evidence (logged runs or trades 3, otherwise 2). Not by the size of the last loss.", "",
          "| # | Problem | Status | Impact | Reliability | Next step |", "|---|---|---|---|---|---|"]
    Q += [f"| {i + 1} | {q['item']} | {q['status']} | {q['impact']} | {q['reliability']} | {q['next']} |" for i, q in enumerate(queue)]
    w(LEARNING / "Research Queue.md", "\n".join(Q) + "\n")
    return written


def checkpoint(extra: dict) -> dict:
    REGISTRY.mkdir(parents=True, exist_ok=True)
    p = REGISTRY / "expansion_checkpoint_39.json"
    old = {}
    if p.exists():
        try:
            old = json.loads(p.read_text())
        except Exception:  # noqa: BLE001
            old = {}
    doc = dict(old, **extra, version=VERSION, updated=now_utc())
    p.write_text(json.dumps(doc, indent=1, default=str))
    return doc


def run(fc: dict, opp: dict, log=print) -> dict:
    from .review import recurring
    J, L, V, C, H = journal(), lessons_log(), strategies_log(), challengers_log(), holdout_log()
    verify = J.verify()
    sc = scorecard(J, L, V, C, fc, opp)
    queue = research_queue(J, L, sc, fc, opp)
    regimes = group_stats(reviews(J), lambda r: r.get("regime") or "unclassified")
    written = write_notes(J, L, V, C, H, sc, queue, fc, opp, regimes, verify)
    state = {"journal_records": len(J.load()), "journal_chain_ok": verify[0], "lessons": len(fold_lessons(L)),
             "strategy_versions": len(versions(V)), "challenger_evaluations": len([r for r in C.load() if r["kind"] == "evaluation"]),
             "holdout_touches": len(H.load()), "recurring_mistakes": recurring(reviews(J)), "scorecard": sc, "queue": queue[:10],
             "notes_written": len(written)}
    (ROOT / "state" / "learn" / "status.json").write_text(json.dumps(state, indent=1, default=str))
    return state
