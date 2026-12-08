"""note.py - the Market Discovery Command Center (Company/00 - Financial Brain 70.0 Market Discovery Command Center.md)
and the checkpoint (Company/_registry/expansion_checkpoint_70.json), generated from state/fb70 (never edit by hand)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from tools.fb70 import VERSION
from tools.fb70 import protocol as PR
from tools.fb70 import registry as R

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb70"
NOTE = ROOT / "Company" / "00 - Financial Brain 70.0 Market Discovery Command Center.md"
CHECKPOINT = ROOT / "Company" / "_registry" / "expansion_checkpoint_70.json"
COMMANDS = ["python -m unittest tests.test_fb70             # detectors, evidence rules, registry memory, budget, PIT, contracts",
            "gh workflow run fb70.yml                        # GitHub: data -> scan (+ truncation) -> cross-market -> registry -> demos",
            "python -m tools.fb70 status                     # registry chain, protocol, ideas by status",
            "python -m tools.fb70 foundation                 # Phase 1: the data systems and open defects",
            "python -m tools.fb70 handoff && python -m tools.fb70 note",
            "python tools/check_done.py discovery && python run.py test"]


def _j(n):
    p = STATE / n
    return json.loads(p.read_text()) if p.exists() else {}


def _pct(x):
    return "-" if x is None else f"{x:+.1%}"


def gather() -> dict:
    return {"scan": _j("scan.json"), "cand": _j("candidates.json"), "xm": _j("crossmarket.json"), "causal": _j("causal.json"),
            "fam": _j("families.json"), "demos": _j("demos.json"), "hand": _j("handoff.json"), "found": _j("foundation.json"),
            "tests": _j("tests.json"), "ideas": R.ideas(), "check": R.check(),
            "runs": sum(1 for e in R.entries() if e["body"].get("kind") == "run" and e["body"].get("scan_month") == PR.SCAN_MONTH)}


DETS = ", ".join(k + " " + v["name"] for k, v in PR.DETECTORS.items())
NOTM = ", ".join(k + " " + v[0] for k, v in PR.NOT_MEASURABLE.items())


def answers(g: dict) -> list:
    S, C, X, H, F = g["scan"], g["cand"], g["xm"], g["hand"], g["found"]
    ideas = g["ideas"]
    lat = (S.get("months") or {}).get(PR.SCAN_MONTH) or {}
    hist = {m: sum(v["counts"].values()) for m, v in (S.get("months") or {}).items()}
    tr = S.get("truncation") or {}
    rej_x = [r for r in X.get("rows") or [] if r.get("class") in ("NOT DETECTED", "OBSERVED ASSOCIATION, OPPOSITE TO EXPECTED")]
    surv = [r for r in X.get("rows") or [] if (r.get("class") or "").startswith("OBSERVED")]
    ev = {}
    for c in [v for v in ideas.values() if v.get("formation_month") == PR.SCAN_MONTH and v.get("available_source_evidence")]:
        for x in c["available_source_evidence"]:
            ev[x["class"]] = ev.get(x["class"], 0) + 1
    demos = (g["demos"].get("summary") or {})
    return [
        ("Existing financial data defects and repair status",
         "; ".join(f"{d['defect']}: {d['status']}" for d in F.get("defects") or []) or "foundation not inspected"),
        ("Anomaly scanner capabilities", f"{len(PR.DETECTORS)} detectors ({DETS}); "
         f"{len(PR.NOT_MEASURABLE)} categories not measurable from authorized data and reported as such "
         f"({NOTM})"),
        ("Number of genuine anomalies found", f"{sum(lat.get('counts', {}).values())} in {PR.SCAN_MONTH} across {lat.get('usable')} companies with "
         f"usable data ({lat.get('counts')}); history months: {hist}; plus {len(S.get('supply_chain') or [])} supply-chain links, "
         f"{sum(1 for e in (S.get('earnings_reactions') or {}).get('events') or [] if e.get('anomaly'))} earnings reactions and "
         f"{sum(1 for m in S.get('market') or [] if m.get('fires'))} market-level moves. 'Genuine' here means it passed the data "
         f"checks (period, staleness, identity, financial-company exclusions) - not that it is mispriced"),
        ("Number of research hypotheses generated", f"{sum(1 for v in ideas.values() if v.get('formation_month') == PR.SCAN_MONTH and v.get('subject_type') != 'family')} "
         f"company / industry / market candidates registered for {PR.SCAN_MONTH} over {g['runs']} runs "
         f"({sum(1 for v in ideas.values() if v.get('formation_month') == PR.SCAN_MONTH and v.get('status') == 'REJECTED')} since rejected: data artifacts and BOT 2's verdicts) "
         f"(budget {PR.BUDGET['candidates_per_run']}; {len(C.get('parked') or [])} parked by the budget, {len(C.get('refused') or [])} refused by the "
         f"evidence rules, {len(C.get('duplicates') or [])} duplicates), {len(g['fam'].get('families') or [])} detector-family hypotheses, "
         f"{len((g['causal'].get('records') or []))} causal records; registry total {len(ideas)} ideas"),
        ("Evidence quality", f"evidence items in the registered candidates by class: {ev}; every verified item has a source and an "
         f"availability time before the cutoff (refusals: {len(C.get('refused') or [])})"),
        ("Historical cutoff integrity", f"truncation test: {'all identical' if tr.get('all_identical') else 'NOT all identical'} "
         f"({ {m: v.get('identical') for m, v in (tr.get('months') or {}).items()} }); FB69.1's own truncation test underlies the data"),
        ("Cross-market relationships investigated", f"{X.get('tests')} (test, target, lag) pairs in {len(PR.TESTS)} relationships: {X.get('classes')}"),
        ("Hypotheses rejected", f"{len(rej_x)} cross-market pairs not detected or opposite after Holm; "
         f"{sum(1 for v in ideas.values() if v.get('status') == 'REJECTED')} ideas REJECTED in the registry; "
         f"{len(C.get('refused') or [])} candidates refused by the evidence rules"),
        ("Hypotheses passed to Bot 2", f"{len(H.get('to_bot2') or [])}: {', '.join(H.get('to_bot2') or [])}"),
        ("Hypotheses ready for Bot 3's testing", f"{len(H.get('ready_for_bot3') or [])} detector families: {', '.join(H.get('ready_for_bot3') or [])}"),
        ("Test results", (g["tests"] or {}).get("summary") or "see Tests"),
        ("Open limitations", "see Limitations"),
        ("Exact reproduction commands", "see Commands"),
    ], surv


LIMITS = [
    "Annual 10-K values only (first filed): no quarterly trend, segments or backlogs. Working capital, debt maturities, stock "
    "compensation, buybacks and acquisitions come from FB69.2's coverage extract (amendment 3), where filers tag them.",
    "Prices are FB40's monthly bars: event windows (A16) need daily data the universe does not have here.",
    "Consensus estimates exist for 3 companies and mostly after the release: A10 is not measured; A15 uses company guidance.",
    "Institutional positioning (A13) has no authorized source.",
    "Cross-market tests have about 120 monthly observations and one large rate cycle; annual tests (X6, X8) about 10.",
    "Associations are not causes: no test here has an identification design.",
    "The scan runs when the workflow runs (on demand and weekly, if the schedule is active); no persistent autonomous operation is claimed.",
    "SIC codes are coarse industry labels; a company's real exposure needs its segment disclosures (BOT 2). The power-equipment "
    "screen (C1) finds only 5 companies in its SIC list (Vertiv, GE Vernova and Eaton file under other codes).",
    "Base rates: A07 (margins), A02 (cash flow) and A06 (dilution) fire for 9-20% of the universe each month - common events, "
    "weak as anomalies on their own; A01, A03, A04 and A09 are rarer (1-5%).",
    "Two runs of 2026-11 registered 30 candidates each before amendment 2 made the budget monthly; 11 of the 60 were then "
    "rejected as data artifacts (amendments 1 and 2), and BOT 2 rejected 8 more (M-0100). The detector-family counts handed to BOT 3 are from the first run, "
    "before those amendments; scan.json holds the current counts.",
    "FB40's monthly bars and the independent check's daily bars both come from Alpaca: the price re-check is independent code, "
    "not an independent vendor.",
]


def write_note(g: dict) -> None:
    S, C, X = g["scan"], g["cand"], g["xm"]
    ans, surv = answers(g)
    L = ["---", "categories:", '  - "[[Research]]"', '  - "[[Bot docs]]"', "type: dashboard", "generated: tools/fb70",
         f"updated: {datetime.now(timezone.utc).date().isoformat()}", "tags:", "  - financial-brain", "  - fb70", "  - discovery", "---", "",
         "# 00 - Financial Brain 70.0 Market Discovery Command Center", "",
         "> [!info] PROJECT DISCOVERY (BOT 1, claude-1): anomalies, causal and cross-market records, and research candidates built on "
         "BOT 1's point-in-time data. Research only: an anomaly is a question, not a signal; an association is not a cause. No order, "
         f"no strategy change, no paper trading. Generated by `python -m tools.fb70 note` ({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}).", ""]
    F = g["found"]
    L += ["## Foundation (Phase 1)", "", "| System | Status | As of | Detail |", "|---|---|---|---|"]
    for r in F.get("systems") or []:
        L.append(f"| {r['system']} | {r['status']} | {(r.get('as_of') or '-')[:10]} | {r.get('detail', '')} |")
    L += ["", "Open defects: " + "; ".join(f"**{d['defect']}**: {d['status']}" for d in F.get("defects") or []), ""]
    lat = (S.get("months") or {}).get(PR.SCAN_MONTH) or {}
    L += ["## Verified data coverage and integrity", "",
          f"Scan month {PR.SCAN_MONTH}: universe {lat.get('companies')} companies (FB69.1 v2.1, point in time); usable {lat.get('usable')}; "
          f"status {lat.get('status_counts')}.",
          f"Truncation test of the scan: **{'all identical' if (S.get('truncation') or {}).get('all_identical') else 'NOT all identical'}**.", "",
          "Not measurable from authorized data (reported, not faked):", ""]
    L += [f"- {k} {v[0]}: {v[1]}" for k, v in PR.NOT_MEASURABLE.items()]
    L += ["", "## Market observations (A11 credit, A12 real yields)", ""]
    for m in S.get("market") or []:
        L.append(f"- {m.get('detector')} {m.get('series_name') or m.get('series')}: " + (
            f"{m['change_bp']:+.0f} bp in {m['month']}, z {m['z']:+.1f} ({'fires' if m.get('fires') else 'within normal range'})"
            if "z" in m else m.get("status", "")))
    L += ["", "## Anomalies discovered", "", "| Detector | " + " | ".join((S.get("months") or {}).keys()) + " |",
          "|---|" + "---|" * len(S.get("months") or {})]
    for d, v in PR.DETECTORS.items():
        if d in ("A11", "A12", "A14", "A15"):
            continue
        L.append(f"| {d} {v['name']} | " + " | ".join(str((x.get("counts") or {}).get(d, 0)) for x in (S.get("months") or {}).values()) + " |")
    month = [v for k, v in sorted(g["ideas"].items()) if v.get("formation_month") == PR.SCAN_MONTH and v.get("subject_type") != "family"]
    L += ["", f"## Hypotheses proposed for {PR.SCAN_MONTH} (registry, current status)", "",
          "| Idea | Company / market | Detector | Observation | Score | Status |", "|---|---|---|---|---|---|"]
    for c in month:
        why = ""
        if c.get("status") == "REJECTED":
            why = " - " + ((c.get("history") or [{}])[-1].get("why") or "")[:120]
        L.append(f"| {c['idea_id']} | {c['company_or_market']} | {c['detector']} | {c['observation'][:140].replace('|', '/')} | "
                 f"{(c.get('priority') or {}).get('score')} | {c.get('status')}{why} |")
    L += ["", f"Last run: parked by the budget {len(C.get('parked') or [])}, refused by the evidence rules {len(C.get('refused') or [])}, "
          f"duplicates of earlier ideas {len(C.get('duplicates') or [])}.", ""]
    ideas = g["ideas"]
    by = {}
    for v in ideas.values():
        by[v.get("status")] = by.get(v.get("status"), 0) + 1
    L += ["## Hypotheses investigated, rejected and unresolved", "", f"Registry ({len(ideas)} ideas): {by}.", "",
          "| Test | Target | Lag | n | Slope (90% CI) | Holm p | Result |", "|---|---|---|---|---|---|---|"]
    for r in X.get("rows") or []:
        ci = r.get("ci")
        sl = "-" if r.get("slope") is None else "%.5f (%.5f, %.5f)" % (r["slope"], ci[0], ci[1])
        L.append(f"| {r['test']} | {r['target']} | {r['lag']} | {r.get('n')} | {sl} | {r.get('p_holm', '-')} | {r['class']} |")
    L += ["", "## Cross-market and causal relationships", ""]
    for rc in (g["causal"].get("records") or []):
        L.append(f"- **{rc['id']} {rc['cause']}** -> {', '.join(rc['affected'])}: **{rc['status']}** (tests {', '.join(rc['tests'])}; "
                 f"lag {rc['lag']}). Alternatives: {'; '.join(rc['alternatives'])}.")
    L += ["", "## Source availability", "",
          f"Cross-market data generated {X.get('data_generated')}; errors: {X.get('data_errors') or 'none'}.", ""]
    H = g["hand"]
    L += ["## BOT 2 handoffs", "", f"Contract FD-70 (`state/fb70/handoff.json`). TO BOT 2: {', '.join(H.get('to_bot2') or []) or 'none'}. "
          f"GATHER EVIDENCE (BOT 1 keeps): {', '.join(H.get('gather_evidence') or []) or 'none'}. Contract violations: {H.get('contract_violations') or 'none'}.", "",
          "## BOT 3 handoffs", "", f"READY FOR BOT 3: {', '.join(H.get('ready_for_bot3') or []) or 'none'} (detector families; BOT 3 registers "
          "and runs the tests; FB70 never computed their returns).", ""]
    D = g["demos"]
    L += ["## Demonstrations (Phase 12)", ""]
    for d in D.get("demos") or []:
        L.append(f"### {d['n']}. {d['title']}")
        L.append("")
        if d.get("status"):
            L += [d["status"], ""]
            continue
        if d.get("company"):
            L.append(f"- {d['idea_id']} {d['company']} - {d['detector']}: {d['original_data']['observation']}")
        L.append(f"- Hypothesis: {d.get('hypothesis')}")
        L.append(f"- Alternatives: {'; '.join(d.get('alternatives') or [])}")
        L.append(f"- Disproved if: {d.get('disproved_if')}")
        L.append(f"- Handoff: {d.get('handoff')}")
        L.append(f"- Independent re-check: **{'pass' if (d.get('independent') or {}).get('pass') else 'NOT passed'}**")
        L.append("")
    T = g["tests"]
    L += ["## Tests", "", f"{T.get('summary', 'not recorded')}", "", "## Limitations", ""] + [f"- {x}" for x in LIMITS]
    L += ["", "## Final report", ""]
    for i, (q, a) in enumerate(ans, 1):
        L += [f"**{i}. {q}** {a}", ""]
    L += ["## Commands", "", "```bash"] + COMMANDS + ["```", "",
          "## Related", "", "- [[00 - Financial Brain 69.1 Data Integrity Repair]] · [[00 - PROJECT TITAN Command Center]] · "
          "[[00 - PROJECT REALITY Command Center]] · [[00 - Financial Brain Validation Command Center]]", ""]
    NOTE.write_text("\n".join(L))


def write_checkpoint(g: dict) -> None:
    ans, _ = answers(g)
    cp = {"project": "FINANCIAL BRAIN 70.0 - PROJECT DISCOVERY: autonomous market intelligence, causal patterns and opportunity research",
          "version": VERSION, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "session": "claude-1 (BOT 1)",
          "protocol": PR.PROTOCOL_ID, "registry": g["check"],
          "outputs": ["tools/fb70/", "tests/test_fb70.py", ".github/workflows/fb70.yml", "state/fb70/", "Company/" + NOTE.name],
          "answers": {q: a for q, a in ans}, "limitations": LIMITS, "commands": COMMANDS}
    CHECKPOINT.write_text(json.dumps(cp, indent=1) + "\n")


def cmd_note() -> None:
    g = gather()
    write_note(g)
    write_checkpoint(g)
    print("written:", NOTE.name, CHECKPOINT.name)
