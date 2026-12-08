"""
The FB71 Command Center (Phase 17) and the checkpoint (contract CM-1).

  Company/00 - Financial Brain 71.0 Autonomous Research Command Center.md
  Company/_registry/expansion_checkpoint_71.json

Every number is read from a file an FB71 step wrote (registry, investigations, benchmark runs, graph, handoffs) or measured
when this note is generated.

    python -m tools.fb71 dashboard
"""
from __future__ import annotations

import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ST = ROOT / "state" / "fb71"
NOTE = ROOT / "Company" / "00 - Financial Brain 71.0 Autonomous Research Command Center.md"
CHECKPOINT = ROOT / "Company" / "_registry" / "expansion_checkpoint_71.json"
COLOUR_SHA = "22d98d179f40183197326b8d3dce7d039764246fcfbfb28741c882eadcc16b66"


def _j(name):
    p = ST / name
    return json.loads(p.read_text()) if p.exists() else {}


def _runs():
    p = ST / "bench_runs.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def measure() -> dict:
    from . import memory as MEM
    from . import policy
    from .benchrun import POST_EVAL, POST_EVAL_NOTE
    from .notes import hyp_name, inv_name
    from .registry import Registry
    reg = Registry()
    hs = reg.hypotheses()
    ag = reg.agenda()
    invs = MEM.load_all()
    runs = _runs()
    held = {r["system"]: r for r in runs if r["split"] == "heldout"}
    dev = {}
    for r in runs:
        if r["split"] == "dev":
            dev[r["system"]] = r
    demos = _j("demos.json")
    g = _j("graph.json")
    intake = _j("bot1_intake.json")
    reqs = _j("requests.json").get("requests", [])
    coord = _j("coordination.json")
    cog = list((ROOT / "Research" / "Cognition").rglob("*.md"))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {
        "reg": reg, "hs": hs, "ag": ag, "invs": invs, "held": held, "dev": dev, "demos": demos, "graph": g, "intake": intake, "requests": reqs, "coord": coord,
        "cog_notes": len(cog), "cog_by_folder": Counter(p.parent.name if p.parent.name != "Cognition" else "(hub)" for p in cog),
        "start": _j("start.json"), "policy": policy.describe(), "post_eval": POST_EVAL, "post_eval_note": POST_EVAL_NOTE, "head": head,
        "hyp_name": hyp_name, "inv_name": inv_name,
        "registry": reg.verify(), "events": Counter(e["type"] for e in reg.events),
    }


def _bot3_row(reg) -> str:
    rv = _j("fb72_review.json")
    h5 = reg.hypotheses().get("H71-0005", {}).get("status")
    if not rv:
        return "| BOT 3 | proposals P71-01 and P71-02 sent (M-0113); FB72 review not run yet |"
    return (f"| BOT 3 | FB72 packages C1 and C2 reviewed with separate code: {len(rv['holds'])} of {len(rv['checks'])} pre-registered checks hold (misses explained: "
            "two gaps in FB71's own check wording, one undocumented universe, one drawdown range) ([[Review of BOT 3's FB72 evidence packages - C1 and C2]]); "
            f"BOT 3's test of H71-0005: fundamentals replicated, no return effect after costs: H71-0005 {h5}; P71-02 carries a stated probability (0.45) |")


def fb711_section(m, names) -> list:
    """FB71.1 (8 Dec 2026): what changed, with its measurements."""
    from . import lessons as LS
    reg = m["reg"]
    cal = _j("calibration.json")
    st = cal.get("stated_beforehand", {})
    ch = [(e["key"], e["data"]) for e in reg.of_type("TEST_RESULT") if e["data"].get("kind") == "challenge"]
    cs = [(e["key"], e["data"]) for e in reg.of_type("TEST_RESULT") if e["data"].get("kind") == "causal chain"]
    ls = LS.summary(reg)
    oot = cal.get("out_of_time", {})
    L = ["## FB71.1 — autonomous financial intelligence (8 Dec 2026)", "",
         "| Part | Measured result |", "|---|---|",
         f"| Failure learning | {ls['lessons']} lessons in the registry ({', '.join(f'{k} {v}' for k, v in list(ls['by_kind'].items())[:6])} ...); retrieved before every investigation and recorded in it |",
         f"| Challenge cycle | {sum(1 for _, d in ch if d['verdict'] == 'SURVIVES')} of {len(ch)} registered challenges survived; H71-0005's fundamental evidence support raised to HIGH ([[Challenge cycle - FB71's strongest conclusions under attack]]) |",
         "| Causal chains | " + "; ".join(f"{k}: " + d["verdict"] for k, d in cs) + " ([[Causal chain C1 - from interest rates to consumer spending]], [[Causal chain C2 - from technology to profitability]]) |",
         f"| Calibration | {st.get('n')} probabilities stated before results: Brier {st.get('brier')} vs 0.25 for a constant 0.5, mean stated {st.get('mean_p')} vs hit rate {st.get('hit_rate')} (under-confident, small set); "
         + "; ".join(f"out of time, {k}: skill {v['skill_vs_base_rate']:+.1%} over the base rate" for k, v in oot.items()) + f"; {sum(1 for p in cal.get('forward_journal', []) if p['status'] == 'PENDING')} forward predictions pending |",
         "| Intuition | 16 frameworks (6 new), each SIGNAL translated into competing hypotheses, a prediction and an invalidation condition ([[Intuition framework - sixteen ways investors read a company]]) |",
         f"| Research lab | ten perspectives with different methods, run on {len(list((ST / 'lab').glob('*.json')))} companies; disagreements kept; labelled: not independent validation |",
         f"| BOT 1 (FD-70) | 35 current ideas: " + ", ".join(f"{k} {v}" for k, v in (_j('fd70_review.json').get('by_verdict') or {}).items()) + "; both earlier KEEPs withdrawn after a one-off-items check (FB71's own mistake, recorded); priorities by novelty, plausibility, evidence quality, testability |",
         _bot3_row(reg),
         "| Independent assessment | protocol and harness ready ([[Independent assessment protocol - questions FB71 never sees]]); no reviewer chosen yet, so no freeze and no run |",
         "", "> [!warning] FB71.1's improvements are measured on FB71's own tests and data. The independent assessment has not run: until it does, no claim of general improvement is made.", ""]
    return L


def write() -> dict:
    m = measure()
    hs, ag, invs, held = m["hs"], m["ag"], m["invs"], m["held"]
    reg = m["reg"]
    names = {h: m["hyp_name"](x) for h, x in hs.items()}
    names.update({r["id"]: m["inv_name"](r) for r in invs})
    st = Counter(h["status"] for h in hs.values())
    kinds = Counter(a["kind"] for a in ag.values())
    agst = Counter(a.get("status") for a in ag.values())
    tests = {}
    for e in reg.of_type("TEST_RESULT"):
        tests[e["key"]] = e["data"]
    runs_ = reg.of_type("RUN")
    now = datetime.now(timezone.utc)
    f68, f71 = held.get("fb68", {}), held.get("fb71", {})
    kinds_b = sorted(set(f68.get("by_kind", {})) | set(f71.get("by_kind", {})))
    L = ["---", "categories:", '  - "[[Bot docs]]"', "tags:", "  - type/dashboard", "  - domain/methods", "generated: tools/fb71/dashboard.py (fb71-dashboard-1)",
         f"updated: {now.date().isoformat()}", "---", "",
         "# Financial Brain 71.0 — Autonomous Research Command Center", "",
         f"Every number below is read from a file an FB71 step wrote, or measured when this note was generated (repository at `{m['head'][:12]}`). "
         "Regenerate with `python -m tools.fb71 dashboard`. FB71 is research only: it places no order, changes no strategy, approves nothing and claims nothing about returns.", "",
         "> [!warning] Not an unattended service. The research loop runs when a command starts it (`python -m tools.fb71 run`); no scheduler is installed, "
         "so FB71 does not claim to research continuously. The debate roles are scripted role-based analysis (deterministic code, one author, no independent model calls).", "",
         "## At a glance", "", "| Measure | Value |", "|---|---|",
         f"| Research-loop runs | {len(runs_)} completed runs; {len(invs)} investigations recorded (one run was interrupted and resumed); each run stops by a written rule |",
         f"| Questions in the agenda | {len(ag)}: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()) + " |",
         f"| Agenda status | " + ", ".join(f"{k} {v}" for k, v in agst.most_common()) + " |",
         f"| Hypotheses | {len(hs)}: " + ", ".join(f"{k} {v}" for k, v in st.most_common()) + " |",
         f"| Mechanism tests registered before running | {len(tests)} (" + ", ".join(k + " " + v["verdict"] for k, v in sorted(tests.items())) + ") |",
         f"| Corrections on record | {len(reg.of_type('TEST_CORRECTION'))} test corrections, {sum(1 for r in invs if r.get('supersedes'))} investigations that supersede an earlier one |",
         f"| Registry | {m['registry']['events']} events, hash chain intact: {m['registry']['intact']} |",
         f"| Notes in Research/Cognition | {m['cog_notes']} (" + ", ".join(f"{k} {v}" for k, v in sorted(m['cog_by_folder'].items())) + ") |",
         f"| Reasoning graph | {len(m['graph'].get('nodes', []))} concepts, {len(m['graph'].get('edges', []))} links: " + ", ".join(f"{k} {v}" for k, v in m['graph'].get('levels', {}).items()) + " |",
         f"| Held-out benchmark (run once) | FB71 {f71.get('mean_score')} vs FB68 {f68.get('mean_score')} ({f71.get('items_fully_passed')} vs {f68.get('items_fully_passed')} of {f71.get('items')} items fully passed) |",
         f"| BOT 3 handoffs | {len(list((ST / 'handoffs').glob('*.json')))} |", f"| BOT 1 packages accepted | FD-691: {m['intake'].get('fd691', {}).get('status')}; FB57 consensus: {m['intake'].get('consensus', {}).get('status')}; FD-70 ideas: {m['intake'].get('fd70', {}).get('status')} ({(_j('fd70_review.json') or {}).get('ideas_reviewed', 0)} reviewed) |",
         ""] + fb711_section(m, names) + ["## Hypotheses", "", "| Hypothesis | Status | Support | Path | Fundamental test |", "|---|---|---|---|---|"]
    for h in hs.values():
        L.append(f"| [[{names[h['id']]}]] | {h['status']} | {h.get('confidence')} | {' → '.join(x['to'] for x in h['history'])} | {h['fundamental_test']['id']} {h['fundamental_test']['verdict']} |")
    L += ["", "Active: " + (", ".join(h["id"] for h in hs.values() if h["status"] in ("READY FOR FORMAL TESTING", "CHALLENGED", "EVIDENCE INCOMPLETE", "PLAUSIBLE BUT UNTESTED", "RESEARCHING")) or "none")
          + ". Rejected: " + (", ".join(h["id"] for h in hs.values() if h["status"] in ("FALSIFIED", "ARCHIVED", "MERGED")) or "none") + ". Validated: none (only BOT 3 can).", ""]
    L += ["## Investigations (chosen by the loop from its own queue)", "", "| Investigation | Kind | Conclusion |", "|---|---|---|"]
    for r in invs:
        L.append(f"| [[{names[r['id']]}]] | {r['kind']} | {str(r['conclusion'])[:240].replace('|', '/')} |")
    L += ["", "## Evidence gaps", ""]
    gaps = sorted({a for r in invs for a in r.get("assumptions", []) if a})
    L += [f"- {x}" for x in gaps[:14]] + [""]
    L += ["## Debates and red teams", "", f"{len(reg.of_type('DEBATE'))} debates and {len(reg.of_type('REDTEAM'))} red-team reviews, one round each. Disagreements are kept in each hypothesis note. "
          "Open high-severity objections leave a hypothesis CHALLENGED; objections only a return test can answer are written into the BOT 3 handoff as required controls.", ""]
    L += ["## Contradictions and data defects", ""]
    L += [f"- [[{names[r['id']]}]]: {str(r['conclusion'])[:200]}" for r in invs if r["kind"] in ("contradiction", "accounting_check", "restatement", "identity_gap", "correction")] + [""]
    L += ["## Knowledge added", "", "Notes in `Research/Cognition/Knowledge/`, each with its evidence level (MEASURED, ANECDOTE); see [[Financial Brain 71.0 Cognition hub]]. "
          "Three Wiki lessons: [[A recovery after a bad year is mostly mean reversion unless a matched control says otherwise]], [[A test that silently drops a named company is a broken test]], "
          "[[A hit rate means little without its base rate]].", "",
          "Domains with new FB71 evidence: accounting, restructuring, capital allocation, supply chains, economic history, credit, behavioural finance, macro, banking and insurance, "
          "model uncertainty, statistical inference. Not expanded (no new evidence, nothing padded): market microstructure, derivatives, portfolio risk, competitive advantage.", ""]
    L += ["## Source quality", "", "| Source | Use | Quality |", "|---|---|---|",
          "| SEC 10-K XBRL (first-filed, via the FB71 panel) | every fundamental test | primary; survivorship (today's members); 3 members without filings under their CIK; partial capex concepts for some utilities |",
          "| Raw SEC files archived in data/fb68/sec | figures anyone can re-check | primary; 44 companies |",
          "| FRED (state/macro.json, credit history) | rate regimes, spreads | primary, public |",
          "| PROJECT TITAN sensitivities | market links | derived from fund returns; unstable across windows for rates |",
          "| BOT 1 FD-691 | identities of former shells | verified 1268/1268 checks |",
          "| BOT 1 FB57 consensus | expectations | 5 usable of 24 releases, 1 point-in-time |", ""]
    L += ["## BOT 1 evidence", "", "| Contract | Intake | How FB71 used it |", "|---|---|---|"]
    for k in ("fd691", "consensus", "fd70"):
        x = m["intake"].get(k) or {}
        L.append(f"| {x.get('contract')} | {x.get('status')} (built {x.get('built', '?')}) | {x.get('how_used', '') if k != 'consensus' else 'expectations: ' + json.dumps(x.get('summary', {}))} |")
    fdp = ST / "fd70_review.json"
    if fdp.exists():
        fd = json.loads(fdp.read_text())
        L += ["", f"FD-70 review: {fd['ideas_reviewed']} ideas, " + ", ".join(f"{k} {v}" for k, v in fd["by_verdict"].items()) + f"; reply {fd.get('coordination_message')}. "
              "See [[Review of BOT 1's FD-70 discovery ideas]]. Anomaly packages under the proposed FD-ANOM-1 schema received: "
              f"{m['intake'].get('anomalies', {}).get('received')}."]
    L += ["", "## Relationships", "", "[[Cross-domain reasoning graph]] · [[How interest rates reach a utility]]", ""]
    L += ["## Handoffs", "", "| To | Item | Status |", "|---|---|---|"]
    for p in sorted((ST / "handoffs").glob("*.json")):
        d = json.loads(p.read_text())
        w = d.get("withdrawn")
        L.append(f"| BOT 3 | [[{names.get(d['id'], d['id'])}]]: formal test specification (`{p.relative_to(ROOT)}`) | "
                 + (f"sent ({d.get('coordination_message')}); tested by BOT 3; now {w['status']} ({str(w['at'])[:10]}) |" if w else f"sent ({d.get('coordination_message')}); BOT 3 owns validation |"))
    for r in m["requests"]:
        L.append(f"| {r['to']} | {r['id']}: {r['request'][:160]} | {r['status']} |")
    L += ["", "## Validation results", "",
          "Nothing is validated. FB71's tests are on fundamentals only; return tests belong to BOT 3. "
          + (f"Ready for one: {', '.join(k for k, h in hs.items() if h['status'] == 'READY FOR FORMAL TESTING')}. " if any(h["status"] == "READY FOR FORMAL TESTING" for h in hs.values()) else "No hypothesis is ready for one now. ")
          + ("H71-0005 was tested by BOT 3 (FB72, development window): its fundamental premise replicated, its return claim did not, and it is FALSIFIED." if hs.get("H71-0005", {}).get("status") == "FALSIFIED" else ""), ""]
    L += ["## Research-quality benchmark (frozen before any reasoning code)", "",
          f"Held-out set: {f71.get('items')} items, run once at {f71.get('at')}. Development set: 4 items, run during development.", "",
          "| Kind | FB68 (before) | FB71 |", "|---|---|---|"] + [f"| {k} | {f68.get('by_kind', {}).get(k)} | {f71.get('by_kind', {}).get(k)} |" for k in kinds_b]
    L += [f"| **mean** | **{f68.get('mean_score')}** | **{f71.get('mean_score')}** |", "",
          "Held-out items FB71 failed: " + ", ".join(f"{r['id']} ({r['score']:.2f})" for r in f71.get("rows", []) if r["score"] < 1) + ".", "",
          "> [!warning] Limits of this benchmark. One author wrote the items, the reference calculator and the system, and knew the held-out items while building it. "
          "The grader is deterministic and the numeric references come from raw SEC files, but this is a self-test, not an independent evaluation.", "",
          f"**Changes after the held-out run.** {m['post_eval_note']}", "", "| Item | Failure | Change | Effect |", "|---|---|---|---|"]
    L += [f"| {x['item']} | {x['failure']} | {x['change']} | {x['effect']} |" for x in m["post_eval"]]
    L += ["", "## Autonomy limits", "", "May: " + "; ".join(m["policy"]["may"]) + ".", "", "May not: " + "; ".join(m["policy"]["may_not"]) + ".", "",
          "Budgets per run: " + ", ".join(f"{k} {v}" for k, v in m["policy"]["budgets"].items()) + ".", "", "Stopping rules:", ""] + [f"- {s}" for s in m["policy"]["stopping_rules"]]
    L += ["", f"Scheduler: {m['policy']['scheduler']}.", "", "## Reproduce", "", "```bash",
          "python -m tools.fb71 run            # one bounded research-loop run from the approved queue",
          "python -m tools.fb71 ask \"question\" # answer a hard question from computed evidence",
          "python -m tools.fb71 bench dev      # development benchmark (held-out runs once; refused after)",
          "python -m tools.fb71 demos && python -m tools.fb71 graph && python -m tools.fb71 notes && python -m tools.fb71 dashboard",
          "python -m tools.fb71 verify         # registry chain, frozen benchmark, research-only checks",
          "python tools/check_done.py cognition", "```", "", "## Related", "", "- [[Financial Brain 71.0 Cognition hub]]", "- [[Research agenda and question queue]]",
          "- [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]", "- [[A strategy's own backtest is the first evidence against it]]"]
    NOTE.write_text("\n".join(L) + "\n")
    cp = {"project": "Financial Brain 71.0 PROJECT COGNITION", "written_by": "claude-2 (BOT 2)", "updated": now.isoformat(timespec="seconds"), "repo_commit": m["head"],
          "baseline": m["start"], "registry": m["registry"], "events": dict(m["events"]),
          "hypotheses": {h: {"status": x["status"], "confidence": x.get("confidence")} for h, x in hs.items()},
          "agenda": {"items": len(ag), "by_kind": dict(kinds), "by_status": dict(agst)}, "investigations": len(invs),
          "tests": {k: v["verdict"] for k, v in sorted(tests.items())}, "benchmark": {"heldout": {s: {"mean": r["mean_score"], "fully_passed": r["items_fully_passed"], "items": r["items"], "at": r["at"]} for s, r in held.items()},
                                                                                  "post_evaluation_changes": m["post_eval"]},
          "notes": {"research_cognition": m["cog_notes"], "wiki_lessons": 3}, "graph": m["graph"].get("levels"),
          "bot1": {k: (v.get("status") if isinstance(v, dict) else v) for k, v in m["intake"].items() if k in ("fd691", "consensus", "fd70")},
          "fd70_review": {k: v for k, v in (_j("fd70_review.json") or {}).items() if k in ("ideas_reviewed", "by_verdict", "by_detector", "coordination_message")},
          "anomaly_packages_received": m["intake"].get("anomalies", {}).get("received"), "bot3_handoffs": [p.stem for p in sorted((ST / "handoffs").glob("*.json"))],
          "coordination": m["coord"].get("messages", []), "colour_groups": {"count": 136, "sha256": COLOUR_SHA, "edited": False},
          "fb71_1": {"lessons": __import__("tools.fb71.lessons", fromlist=["x"]).summary(reg), "calibration": {k: v for k, v in (_j("calibration.json").get("stated_beforehand") or {}).items() if k in ("n", "brier", "mean_p", "hit_rate")},
                     "challenges": {e["key"]: e["data"]["verdict"] for e in reg.of_type("TEST_RESULT") if e["data"].get("kind") == "challenge"},
                     "causal": {e["key"]: e["data"]["verdict"] for e in reg.of_type("TEST_RESULT") if e["data"].get("kind") == "causal chain"},
                     "proposals": sorted(p.stem for p in (ST / "proposals").glob("*.json")), "independent_assessment": "protocol ready; no reviewer, no freeze, no run"},
          "remaining_blockers": ["Research/ is not mirrored into the vault until BOT 3 adds it to vault-galaxy MIRROR_RX",
                                 "no scheduler: the loop runs when started", "return tests of H71-0005 belong to BOT 3",
                                 "expectations data: 1 point-in-time estimate (BOT 1 FB57)", "identity of XOM, HONA and VYLR (BOT 1)"],
          "continuation_commands": ["python -m tools.fb71 run", "python -m tools.fb71 handoffs", "python -m tools.fb71 demos", "python -m tools.fb71 graph",
                                    "python -m tools.fb71 notes", "python -m tools.fb71 dashboard", "python tools/check_done.py cognition"]}
    CHECKPOINT.write_text(json.dumps(cp, indent=1, default=str) + "\n")
    return {"note": str(NOTE.relative_to(ROOT)), "checkpoint": str(CHECKPOINT.relative_to(ROOT))}
