"""
FB71's notes, generated from its records (never edited by hand): Research/Cognition/ and three Wiki lessons.

  Research/Cognition/Financial Brain 71.0 Cognition hub.md      the map
  Research/Cognition/Hypotheses/      one note per hypothesis (13 fields, lifecycle, confidence, debate, red team)
  Research/Cognition/Investigations/  one note per investigation (the 14-step reasoning chain and its evidence)
  Research/Cognition/Mechanism tests/ one note per registered test (spec, hash, every result including corrections)
  Research/Cognition/Frameworks/      the ten economic-intuition frameworks, each applied to a real company
  Research/Cognition/Demonstrations/  the twelve demonstrations
  Research/Cognition/Questions/       the six hard questions, answered from computed evidence
  Research/Cognition/Knowledge/       what FB71 measured, by domain, with its evidence level
  Research/Cognition/Graph/           the cross-domain reasoning graph and the utilities-and-rates walk-through

Tags reuse the vault's existing colour groups (domain/*, sector/*, type/*); the colour registry is not touched.

    python -m tools.fb71 notes
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COG = ROOT / "Research" / "Cognition"
BAD = re.compile(r"[:?/\\#|\[\]^\"*<>]")


def clean(t: str, n: int = 90) -> str:
    t = BAD.sub("", t).replace("  ", " ").strip().rstrip(".")
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0]


def hyp_name(h: dict) -> str:
    return f"{h['id']} {clean(h['title'], 120)}"


def inv_name(r: dict) -> str:
    return f"{r['id']} {clean(r['question'], 70)}"


def test_name(tid: str, spec: dict) -> str:
    return f"Test {tid} {clean(spec['name'].split(':')[0], 60)}"


FW_TITLES = {"incentives": "Incentives", "second_order": "Second-order effects", "contrarian": "Contrarian reasoning", "business_quality": "Business quality",
             "capital_allocation": "Capital allocation", "temporary_vs_structural": "Temporary versus structural", "reflexivity": "Reflexivity",
             "optionality": "Optionality", "microstructure": "Market microstructure", "expectations": "Expectations"}
FW_EXAMPLE = {"incentives": "O", "second_order": "NVDA", "contrarian": "INTC", "business_quality": "MSFT", "capital_allocation": "META",
              "temporary_vs_structural": "INTC", "reflexivity": "SMCI", "optionality": "AMZN", "microstructure": "SO", "expectations": "FICO"}


def fw_name(k: str) -> str:
    return f"Framework - {FW_TITLES[k]}"


def fm(cat: str, typ: str, tags: list, extra: dict = None) -> list:
    L = ["---", "categories:", f'  - "[[{cat}]]"', f"type: {typ}", "generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)"]
    for k, v in (extra or {}).items():
        L.append(f"{k}: {json.dumps(v) if not isinstance(v, (int, float)) else v}")
    L += ["tags:"] + [f"  - {t}" for t in tags] + ["---", ""]
    return L


def _fmt_ev(x: dict) -> str:
    v = x.get("value")
    vs = (f"{v / 1e9:,.2f}bn" if abs(v) >= 1e9 else f"{v / 1e6:,.1f}m" if abs(v) >= 1e6 else f"{v:,.4g}") if isinstance(v, (int, float)) else str(v)
    return f"| {x.get('claim', '')} | {vs} | `{x.get('concept', '')}` | {x.get('period_end', '')} | {x.get('accession', '')} | {x.get('filed', '')} |"


def ev_table(items: list, n: int = 12) -> list:
    items = [x for x in items if x and x.get("accession")][:n]
    if not items:
        return ["No filing-level figures in this record (its evidence is a registered test result, a market-data series or a source named above)."]
    return ["| Figure | Value | XBRL concept | Period end | Accession | Filed |", "|---|---|---|---|---|---|"] + [_fmt_ev(x) for x in items]


def link_for(ref: str, names: dict) -> str:
    """INV71-0003 -> [[INV71-0003 ...]]; H71-0005 -> [[H71-0005 ...]]; leaves other text alone."""
    def rep(m):
        k = m.group(0)
        return f"[[{names[k]}]]" if k in names else k
    return re.sub(r"(?<!\[\[)\b(?:INV71-\d{4}|H71-\d{4}|HQ\d|D\d\d)\b", rep, ref)


class Writer:
    def __init__(self):
        self.files = {}

    def put(self, folder: str, name: str, lines: list):
        p = (COG / folder / f"{name}.md") if folder else (COG / f"{name}.md")
        self.files[p] = "\n".join(lines).rstrip() + "\n"

    def flush(self):
        old = set(COG.rglob("*.md")) if COG.exists() else set()
        for p, t in self.files.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists() or p.read_text() != t:
                p.write_text(t)
        stale = sorted(old - set(self.files))
        for p in stale:  # FB71 owns Research/Cognition/: a note it no longer generates is removed (its record stays in state/fb71)
            p.unlink()
        return {"written": len(self.files), "removed": [str(p.relative_to(ROOT)) for p in stale]}


def build() -> dict:
    from . import graph as G
    from . import memory as MEM
    from . import mechanisms as MT
    from . import frameworks as F
    from .registry import Registry
    reg = Registry()
    hs = reg.hypotheses()
    invs = {r["id"]: r for r in MEM.load_all()}
    demos = json.loads((ROOT / "state" / "fb71" / "demos.json").read_text())
    g = json.loads(G.OUT.read_text())
    names = {h: hyp_name(x) for h, x in hs.items()}
    names.update({i: inv_name(r) for i, r in invs.items()})
    names.update({d["id"]: f"{d['id']} - {clean(d['title'], 80)}" for d in demos["demos"]})
    names.update({q["id"]: f"{q['id']} - {clean(q['question'], 90)}" for q in demos["hard_questions"]})
    W = Writer()
    hub = "Financial Brain 71.0 Cognition hub"
    cc = "00 - Financial Brain 71.0 Autonomous Research Command Center"

    def connections(keys: list) -> list:
        out = []
        for e in g["edges"]:
            if any(k.lower() in (e["source"].lower(), e["target"].lower()) or any(k.lower() in r.lower() for r in e["refs"]) for k in keys):
                out.append(f"- **{e['source']} → {e['target']}** ({e['level']}): {e['relation']}. " + "; ".join(e["evidence"][:2]))
        return ["## Connections", ""] + (out or ["- no edge in the reasoning graph yet"]) + ["", f"Graph: [[Cross-domain reasoning graph]]", ""]

    # ------------------------------------------------------------------ hypotheses
    for hid, h in hs.items():
        rt = [e["data"] for e in reg.of_type("REDTEAM") if e["key"] == hid]
        db = [e["data"] for e in reg.of_type("DEBATE") if e["key"] == hid]
        L = fm("Research", "hypothesis", ["type/strategy", "domain/methods"], {"id": hid, "status": h["status"], "confidence": h.get("confidence")})
        L += [f"# {hyp_name(h)}", "", f"> [!info] Status **{h['status']}**, evidence support **{h.get('confidence')}**. A research hypothesis, not a strategy: "
              "FB71 never calls an idea profitable or approved; only BOT 3's formal test can validate it, and only the owner adopts anything.", ""]
        fields = [("Original intuition", "original_intuition"), ("Economic mechanism", "economic_mechanism"), ("Financial concepts", "financial_concepts"),
                  ("Supporting evidence", "supporting_evidence"), ("Alternative explanations", "alternative_explanations"), ("Works when", "works_when"),
                  ("Fails when", "fails_when"), ("Confounders", "confounders"), ("Data requirements", "data_requirements"),
                  ("Testable prediction", "testable_prediction"), ("Falsification criteria", "falsification_criteria"), ("Strategy family", "strategy_family"),
                  ("Originality assessment", "originality")]
        L += ["## The thirteen fields", ""]
        for t, k in fields:
            v = h.get(k)
            if isinstance(v, list):
                v = "; ".join(f"[[{x}]]" if k == "financial_concepts" else str(x) for x in v)
            L.append(f"- **{t}:** {v}")
        L += ["", f"Signal: {h.get('signal_definition')}. Universe: {h.get('target_universe')}. Horizon: {h.get('horizon')}.", ""]
        L += ["## Lifecycle", "", "| When (UTC) | From | To | Why |", "|---|---|---|---|"]
        for x in h["history"]:
            L.append(f"| {x['at']} | {x.get('from', '')} | {x['to']} | {link_for(str(x['reason']), names)} |")
        L += ["", "## Confidence history", "", "| When (UTC) | From | To | Kind of change | Why |", "|---|---|---|---|---|"]
        for x in h["confidence_history"]:
            L.append(f"| {x['at']} | {x.get('from')} | {x['to']} | {x['change_kind']} | {x['reason']} |")
        for u in h.get("updates", []):
            L += ["", f"> [!note] {u['kind']} ({u['at']}): {u['note']}"]
        if db:
            d = db[-1]
            L += ["", "## Debate", "", f"> [!warning] {d['label']}. Each role argues from its own evidence requirement; disagreements are kept, not averaged.", "",
                  "| Role | Position | Claims |", "|---|---|---|"]
            for role, v in d["roles"].items():
                L.append(f"| {role} | {v['position']} | {'; '.join(str(c) for c in v['claims'][:4])} |")
            L += ["", f"Director's decision: {d['decision']}", ""]
        if rt:
            r = rt[-1]
            L += ["## Red team (one round)", "", "| Question | Objection | Response | Status | Severity |", "|---|---|---|---|---|"]
            for o in r["objections"]:
                L.append(f"| {o['question']} | {o['objection']} | {o['response']} | {o['status']} | {o['severity']} |")
            L.append("")
        inv_here = [r for r in invs.values() if hid in (r.get("original_hypothesis") or [])]
        L += ["## Investigations", ""] + [f"- [[{names[r['id']]}]]: {str(r['conclusion'])[:220]}" for r in inv_here] + [""]
        hf = ROOT / "state" / "fb71" / "handoffs" / f"{hid}.json"
        if hf.exists():
            L += ["## Handoff to BOT 3", "", f"Test specification `state/fb71/handoffs/{hid}.json` (coordination message {json.loads(hf.read_text()).get('coordination_message')}): "
                  "BOT 3 owns the formal test; required controls include a point-in-time universe and returns after costs.", ""]
        L += connections([hid])
        L += ["## Related", "", f"- [[{hub}]]", f"- [[{cc}]]", f"- [[{test_name(h['fundamental_test']['id'], MT.TESTS[h['fundamental_test']['id']])}]]"]
        W.put("Hypotheses", hyp_name(h), L)

    # ------------------------------------------------------------------ investigations
    for iid, r in invs.items():
        L = fm("Research", "investigation", ["type/research", "domain/methods"], {"id": iid, "kind": r["kind"], "confidence": r.get("confidence")})
        L += [f"# {inv_name(r)}", "", f"> [!info] Chosen by {r['selected_by']} (agenda item {r['agenda_id']}), {r['started']} to {r['ended']} UTC. Stop: {r['stop_reason']}.", "",
              f"**Question.** {r['question']}", "", f"**Conclusion.** {link_for(str(r['conclusion']), names)}", ""]
        if r.get("supersedes"):
            L += [f"> [!warning] Supersedes {', '.join(('[[' + names[s] + ']]') if s in names else f'{s} (queue item)' for s in r['supersedes'])}: the earlier record stays as it was written.", ""]
        L += ["## Reasoning chain (14 steps)", "", "| Step | Note |", "|---|---|"]
        for s in r["reasoning_chain"]:
            L.append(f"| {s['step']} | {link_for(str(s['note'])[:900].replace('|', '/'), names)} |")
        L += ["", "## Verified facts", ""] + ev_table(r["verified_facts"]) + [""]
        if r.get("counterarguments"):
            L += ["## Counterarguments", ""] + [f"- {c}" for c in r["counterarguments"][:8]] + [""]
        if r.get("mistakes") or r.get("lessons"):
            L += ["## Mistakes and lessons", ""] + [f"- Mistake: {m}" for m in r.get("mistakes", [])] + [f"- Lesson: {m}" for m in r.get("lessons", [])] + [""]
        if r.get("future_questions"):
            L += ["## Next questions", ""] + [f"- {q}" for q in r["future_questions"]] + [""]
        if r.get("analogy"):
            a = r["analogy"]
            L += ["## Analogy", "", f"{a['name']}.", "", "| Measure | Now | Then |", "|---|---|---|"]
            for k, (x, y) in a["comparison"].items():
                L.append(f"| {k} | {x:.2f} | {y:.2f} |" if x is not None and y is not None else f"| {k} | {x} | {y} |")
            L += ["", "- Similar: " + "; ".join(a["similar"]), "- Different: " + "; ".join(a["different"]),
                  "- May transfer: " + "; ".join(a["mechanisms_that_may_transfer"]), "- Does not transfer: " + "; ".join(a["assumptions_that_do_not_transfer"]),
                  f"- Testable idea: {a['testable_idea']}", f"- Caveat: {a['caveat']}", ""]
        L += ["## Sources", ""] + [f"- {s}" for s in r["sources"] if s] + ["", "FB68 notes retrieved: " + ", ".join(f"[[{t}]]" for t in r.get("retrieved_notes", [])[:5]), ""]
        L += connections([iid] + (r.get("original_hypothesis") or []))
        L += ["## Related", "", f"- [[{hub}]]", f"- [[{cc}]]"] + [f"- [[{names[h]}]]" for h in (r.get("original_hypothesis") or []) if h in names]
        W.put("Investigations", inv_name(r), L)

    # ------------------------------------------------------------------ mechanism tests
    for tid, spec in MT.TESTS.items():
        res = [e for e in reg.of_type("TEST_RESULT") if e["key"] == tid]
        cor = [e for e in reg.of_type("TEST_CORRECTION") if e["key"] == tid]
        regd = [e for e in reg.of_type("TEST_REGISTER") if e["key"] == tid]
        L = fm("Research", "mechanism test", ["type/research", "domain/quantitative"], {"id": tid, "spec_hash": MT.spec_hash(tid)})
        L += [f"# {test_name(tid, spec)}", "", f"> [!info] Registered before it ran: the specification below (hash `{MT.spec_hash(tid)}`) was committed to git first "
              f"and recorded in the registry at {regd[0]['at'] if regd else 'n/a'} UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.", ""]
        L += ["## Specification", ""] + [f"- **{k}:** {v}" for k, v in spec.items()] + [""]
        L += ["## Results (every run on record)", "", "| When (UTC) | Verdict | Result |", "|---|---|---|"]
        for e in res:
            d = e["data"]
            nums = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d["result"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
            L.append(f"| {e['at']} | {d['verdict']} | {json.dumps(nums)[:600]} |")
        for e in cor:
            L += ["", f"> [!warning] Correction ({e['at']}): {e['data']['defect']} Verdict {e['data']['superseded_result_verdict']} → {e['data']['corrected_verdict']}; "
                  "the earlier result stays on record above."]
        hy = [h for h in hs.values() if h.get("fundamental_test", {}).get("id") == tid]
        L += ["", "## Hypotheses that depend on it", ""] + ([f"- [[{hyp_name(h)}]] ({h['status']})" for h in hy] or ["- a follow-up test: see the parent hypothesis"]) + [""]
        L += ["## Related", "", f"- [[{hub}]]", "- [[A small sample cannot tell skill from luck]]", "- [[Every trading idea is logged before it is tested]]"]
        W.put("Mechanism tests", test_name(tid, spec), L)

    # ------------------------------------------------------------------ frameworks (each applied to a real company)
    for k, title in FW_TITLES.items():
        a = F.apply(k, FW_EXAMPLE[k])
        L = fm("Research", "framework", ["type/concept", "domain/methods"], {"framework": k})
        L += [f"# {fw_name(k)}", "", "A structured method, not a slogan: the questions below are answered from the company's filings, and the framework says which "
              "evidence it needs and what would change its reading.", "", "## Questions", ""] + [f"- {q}" for q in a["questions"]]
        L += ["", "## Evidence it needs", "", a["needs"], "", f"## Applied: {a['company']} (fiscal year ended {a['fiscal_year_end']})", "",
              f"Status: **{a['status']}**", ""] + [f"- {f}" for f in a["findings"]] + [""] + ev_table(a["evidence"], 8)
        L += ["", "## Missing", ""] + [f"- {m}" for m in a["missing"]] + ["", "## What would change the reading", ""] + [f"- {m}" for m in a["would_change_the_reading"]]
        used = [h for h in hs.values() if k in (h.get("inspired_by") or {}).get("frameworks", [])]
        L += ["", "## Hypotheses it inspired", ""] + ([f"- [[{hyp_name(h)}]]" for h in used] or ["- none yet"]) + ["", "## Related", "", f"- [[{hub}]]", f"- [[{cc}]]"]
        W.put("Frameworks", fw_name(k), L)

    # ------------------------------------------------------------------ demonstrations
    for d in demos["demos"]:
        L = fm("Research", "demonstration", ["type/case-study", "domain/methods"], {"id": d["id"], "kind": d["type"]})
        L += [f"# {names[d['id']]}", "", f"> [!info] {d['type']}. Started from {d['started_from']}; selected by {d['selected_by']}.", "",
              f"**Trigger.** {d['trigger']}", "", f"**Why selected.** {d['why_selected']}", "", "## Steps", ""]
        L += [f"- {('[[' + names[s['investigation']] + ']]: ') if s.get('investigation') in names else ''}{link_for(str(s['conclusion'])[:400], names)}" for s in d["steps"]]
        L += ["", "## Evidence", ""] + ev_table(d["evidence"], 10) + ["", "## Explanations considered", ""] + [f"- {e}" for e in d["explanations"]]
        L += ["", "## Findings", ""] + [f"- {link_for(str(f), names)}" for f in d["findings"]] + ["", "## Counterarguments", ""] + [f"- {c}" for c in d["counterarguments"][:8]]
        L += ["", f"**Conclusion.** {link_for(str(d['conclusion']), names)}", "", f"**Uncertainty.** {d['uncertainty']}", "", "## Next research task", ""] + [f"- {q}" for q in d["next_task"]]
        if d["hypotheses"]:
            L += ["", "## Hypotheses", ""] + [f"- [[{names[h]}]]: {v['status']} ({' → '.join(v['path'])})" for h, v in d["hypotheses"].items() if h in names]
        L += ["", "## Notes created", "", "- this note; " + ", ".join(f"[[{names[x]}]]" for x in d["records"] if x in names), "", "## Related", "", f"- [[{hub}]]", f"- [[{cc}]]"]
        W.put("Demonstrations", names[d["id"]], L)

    # ------------------------------------------------------------------ hard questions
    for q in demos["hard_questions"]:
        L = fm("Research", "question", ["type/research", "domain/methods"], {"id": q["id"], "status": q["status"]})
        L += [f"# {names[q['id']]}", "", f"**Question.** {q['question']}", "", f"Answered from computed evidence: {len(q['mechanisms'])} mechanisms, "
              f"{q['verified_figures']} figures naming their filing. The answer shows each mechanism at work; it does not say which one dominates.", ""]
        for m in q["mechanisms"]:
            L += [f"## {m['name'].capitalize()}", "", m["explanation"] + ".", ""] + [f"- {f}" for f in m["facts"]] + [""] + ev_table(m["evidence"], 4) + [""]
        L += ["## Competing explanations", ""] + [f"- {c}" for c in q["competing_explanations"]] + ["", "## Missing evidence", ""] + [f"- {m}" for m in q["missing"]]
        L += ["", "## Follow-up", ""] + [f"- {f}" for f in q["follow_up"]] + ["", "## Related", "", f"- [[{hub}]]", "- [[Interest-rate changes reach every sector through a different channel]]"]
        W.put("Questions", names[q["id"]], L)

    # ------------------------------------------------------------------ knowledge (what FB71 measured, by domain)
    know = knowledge(reg, hs, g)
    for k in know:
        L = fm("Research", "knowledge", ["type/concept", k["tag"]], {"evidence_level": k["level"], "domain": k["domain"]})
        L += [f"# {k['title']}", "", f"> [!info] Evidence level: **{k['level']}**. Domain: {k['domain']}. Measured by FB71 on S&P 500 10-K filings unless stated; "
              "today's members only (survivorship).", "", "## Idea", "", k["idea"], "", "## Evidence", ""] + [f"- {link_for(e, names)}" for e in k["evidence"]]
        L += ["", "## Limits", ""] + [f"- {x}" for x in k["limits"]] + [""] + connections(k["graph_keys"])
        L += ["## Related", ""] + [f"- [[{x}]]" for x in k["related"]] + [f"- [[{hub}]]"]
        W.put("Knowledge", k["title"], L)

    # ------------------------------------------------------------------ graph notes
    L = fm("Research", "graph", ["type/research", "domain/methods"], {"edges": len(g["edges"]), "nodes": len(g["nodes"])})
    L += ["# Cross-domain reasoning graph", "", f"{len(g['nodes'])} concepts and {len(g['edges'])} links across {len(g['domains'])} domains. Every link carries its evidence and one "
          "evidence level; a link without evidence is not written, and links the data rejected are kept so they are not assumed again.", "",
          "| Level | Links |", "|---|---|"] + [f"| {k} | {v} |" for k, v in g["levels"].items()]
    L += ["", "## Links", "", "| From | To | Relation | Level | Evidence | Sources |", "|---|---|---|---|---|---|"]
    for e in g["edges"]:
        L.append(f"| {e['source']} | {e['target']} | {e['relation']} | {e['level']} | {'; '.join(e['evidence'])[:500].replace('|', '/')} | {link_for(', '.join(e['refs']), names)} |")
    L += ["", "Data: `state/fb71/graph.json`.", "", "## Related", "", f"- [[{hub}]]", "- [[How interest rates reach a utility]]"]
    W.put("Graph", "Cross-domain reasoning graph", L)
    W.put("Graph", "How interest rates reach a utility", utilities_walk(g, names, hub))

    # ------------------------------------------------------------------ BOT 1's FD-70 ideas
    fdp = ROOT / "state" / "fb71" / "fd70_review.json"
    if fdp.exists():
        fd = json.loads(fdp.read_text())
        L = fm("Research", "registry", ["type/registry", "domain/methods"], {"ideas": fd["ideas_reviewed"]})
        L += ["# Review of BOT 1's FD-70 discovery ideas", "", f"BOT 1's FB70 sent {fd['ideas_reviewed']} ideas for BOT 2's reasoning (contract FD-70). FB71's loop reviewed them by detector "
              "family: contract intake, an independent re-check of BOT 1's figures (FB71's S&P 500 panel; PROJECT TITAN's returns), artifacts FB71 knows, and what FB71 has measured "
              f"about each mechanism. Verdicts: " + ", ".join(f"{k} {v}" for k, v in fd["by_verdict"].items()) + f". Reply to BOT 1: coordination message {fd.get('coordination_message')}. "
              "KEEP means worth further research or BOT 3's test; it is never a recommendation.", "",
              "| Idea | Detector | Company | Observation | Verdict | Why |", "|---|---|---|---|---|---|"]
        for v in sorted(fd["verdicts"], key=lambda v: (v["detector"], v["idea_id"])):
            L.append(f"| {v['idea_id']} | {v['detector']} | {v['company_or_market'][:50]} | {v['observation'][:120]} | {v['verdict']} | {v['why'][:220].replace('|', '/')} |")
        wd = fd.get("withdrawn_by_bot1_since_review") or []
        if wd:
            L += ["", "## Withdrawn by BOT 1 after FB71's review", "", f"BOT 1 rejected these ideas in a later FB70 amendment (handoff built {fd.get('handoff_generated')}); "
                  f"FB71 had already rejected {sum(1 for w in wd if w['fb71_verdict'] == 'REJECT')} of them for the same reason.", "",
                  "| Idea | FB71 verdict | BOT 1 status | BOT 1's reason |", "|---|---|---|---|"]
            L += [f"| {w['idea_id']} | {w['fb71_verdict']} | {w['bot1_status']} | {str(w['bot1_why'])[:200].replace('|', '/')} |" for w in wd]
        invs_fd = [r for r in invs.values() if r["kind"] == "bot1_ideas"]
        L += ["", "## Investigations", ""] + [f"- [[{names[r['id']]}]]" for r in invs_fd] + ["", "## Related", "", f"- [[{hub}]]", f"- [[{cc}]]",
              "- [[00 - Financial Brain 70.0 Market Discovery Command Center]]"]
        W.put("", "Review of BOT 1's FD-70 discovery ideas", L)

    # ------------------------------------------------------------------ FB71.1
    t711 = fb711_notes(W, reg, names, hub, cc)

    # ------------------------------------------------------------------ agenda and hub
    W.put("", "Research agenda and question queue", agenda_note(reg, names, hub))
    W.put("", hub, hub_note(reg, hs, invs, demos, know, g, names, cc) + ["", "## FB71.1", ""] + [f"- [[{t}]]" for t in t711])
    out = W.flush()
    out["wiki"] = write_wiki(reg)
    return out


def knowledge(reg, hs, g) -> list:
    def res(t):
        return [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == t][-1]
    t1, t3, t4, t5, t6, t7, t8, t9, t2 = (res(t) for t in ("T1", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T2"))
    t4first = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == "T4"][0]["result"]
    from . import analogy as AN
    en = AN.energy_cycles()["comparison"]
    e1, e2 = en["2014->2016"], en["2019->2021"]
    from datetime import datetime, timezone
    from . import handoff as HO
    cs = HO.intake_consensus(datetime.now(timezone.utc))["summary"]
    return [
        {"title": "Earnings that run ahead of operating cash flow fade the next year in S&P 500 filings", "domain": "accounting", "tag": "domain/accounting", "level": "MEASURED",
         "idea": "Accruals (net income minus operating cash flow, scaled by assets) predicted weaker earnings changes the next year in today's S&P 500 members, and the effect held inside every profitability band.",
         "evidence": [f"T3: top accrual quintile {t3['result']['high_accrual_median_next_change']:+.2%} vs bottom {t3['result']['low_accrual_median_next_change']:+.2%} median next-year change in net income / assets, {t3['result']['n']} company-years, {t3['result']['companies']} companies",
                      f"T8: negative in {t8['result']['bands_negative']} of 3 return-on-assets bands (the red team's mean-reversion objection)", "H71-0005 is READY FOR FORMAL TESTING; BOT 3 holds the specification"],
         "limits": ["a replication of Sloan (1996), not a discovery", "fundamentals only: whether prices already reflect it is BOT 3's test", "survivorship: today's members"],
         "graph_keys": ["accruals (earnings above cash)"], "related": ["Free cash flow can fall while revenue rises", "A backtest must use the numbers as first filed"]},
        {"title": "A recovery after a restructuring year is no larger than ordinary mean reversion", "domain": "restructuring", "tag": "domain/corporate-finance", "level": "MEASURED",
         "idea": "Margins do recover after restructuring charges, but companies with an equally depressed margin and no charge recover as much: the charge is not the signal.",
         "evidence": [f"T1: median sector-relative change in underlying margin {t1['result']['median_excess_underlying_change']:+.1%} ({t1['result']['n']} cases)",
                      f"T7: restructuring minus matched control {t7['result']['median_difference']:+.2%} over {t7['result']['pairs']} pairs; restructuring better in {t7['result']['share_treated_better']:.0%}", "H71-0001 FALSIFIED"],
         "limits": ["matching within sector and year by the size of the shortfall only", "fundamentals only"], "graph_keys": ["mean reversion"],
         "related": ["A recovery after a bad year is mostly mean reversion unless a matched control says otherwise", "A strategy's own backtest is the first evidence against it"]},
        {"title": "Heavy acquirers did not earn lower returns on assets two years later", "domain": "capital allocation", "tag": "domain/corporate-finance", "level": "MEASURED",
         "idea": "A common capital-allocation belief (big acquisition spenders destroy returns) was not visible in sector-relative returns on assets two years later.",
         "evidence": [f"T5: acquirers' median sector-relative change {t5['result']['acquirers_median_excess_roa_change']:+.2%} vs {t5['result']['rest_median_excess_roa_change']:+.2%} for the rest ({t5['result']['n_acquirers']} acquirer-years); H71-0004 FALSIFIED"],
         "limits": ["return on assets mixes goodwill accounting with performance", "two years may be too short for integration costs", "share-price returns not tested"],
         "graph_keys": ["acquisition spending"], "related": ["A strategy's own backtest is the first evidence against it", "Free cash flow can fall while revenue rises"]},
        {"title": "The cloud spenders' capex moves with chip makers' revenue in the same year, not the next", "domain": "supply chains", "tag": "domain/industry", "level": "MEASURED",
         "idea": "The five largest cloud spenders' capex growth and constant-set S&P 500 semiconductor revenue growth moved together within a year; one year later the relation was weak.",
         "evidence": [f"T4 (corrected): same-year correlation {t4['result']['same_year_corr']:.2f}, one-year lag {t4['result']['lag1_corr']:.2f}, {t4['result']['years']} years", f"INV71-0022 corrected a silent loss of Alphabet from the first run ({t4first['same_year_corr']:.2f} and {t4first['lag1_corr']:.2f} then)"],
         "limits": ["13 yearly observations", "a common driver (the economy, the memory cycle) can move both", "no lead without dated capex plans"],
         "graph_keys": ["cloud spenders' capital spending"], "related": ["Semiconductor results swing with the inventory cycle, so margins are read over a cycle", "Order backlog and working capital show an industrial cycle before revenue does"]},
        {"title": "Sharp slowdowns in cloud capex growth were followed by falling chip revenue, on a tiny sample", "domain": "economic history", "tag": "domain/financial-history", "level": "ANECDOTE",
         "idea": "In three of the four years when the spenders' capex growth slowed by 15 points or more, semiconductor revenue fell that year or the next; it fell in 58% of all two-year windows anyway.",
         "evidence": [f"T9: {t9['result']['supplier_fell_after']} of {t9['result']['slowdown_years']} slowdowns, base rate {t9['result']['base_rate_any_two_year_window']:.0%}", "INV71-0018: the 2021-2023 analogy that produced the idea"],
         "limits": ["four episodes", "the base rate is high", "H71-0006 is CHALLENGED"], "graph_keys": ["capex slowdown"],
         "related": ["A small sample cannot tell skill from luck", "A hit rate means little without its base rate"]},
        {"title": "Debt maturity alone did not rank who paid more interest when rates rose in 2022-2023", "domain": "credit", "tag": "domain/credit", "level": "MEASURED",
         "idea": "The share of debt due within a year did not predict interest-expense growth from fiscal 2021 to 2023; floating-rate debt classified as long-term and new borrowing hide the repricing channel.",
         "evidence": [f"T2 {t2['verdict']}: Spearman {t2['result']['spearman']:+.3f} ({t2['result']['n']} companies); top tercile median growth {t2['result']['top_tercile_median_growth']:+.0%} vs bottom {t2['result']['bottom_tercile_median_growth']:+.0%}",
                      f"utilities: Spearman {t2['result']['utilities']['spearman']:+.3f}, median growth {t2['result']['utilities']['median_growth']:+.0%}", "the floating-rate share is NOT IN XBRL: data request sent to BOT 1"],
         "limits": ["one rate cycle", "swaps are invisible in XBRL"], "graph_keys": ["debt financing cost"],
         "related": ["Interest-rate changes reach every sector through a different channel", "Utility leverage is judged against the rate base and cash flow, not against industrial companies"]},
        {"title": "Strong reported growth did not stop a quarter of companies from falling over the year", "domain": "behavioural finance", "tag": "domain/equities", "level": "MEASURED",
         "idea": "Among S&P 500 companies whose net income and operating cash flow both grew 15% or more, about a quarter had a lower price a year later, and those were the ones whose earnings yield had risen most within their sector: the multiple fell.",
         "evidence": [f"T6: {t6['result']['fell']} of {t6['result']['n']} fell; fallers' median earnings-yield rank in sector {t6['result']['fallers_median_ey_pct_in_sector']} vs risers' {t6['result']['risers_median_ey_pct_in_sector']}",
                      f"BOT 1's consensus interface: {cs['beats_followed_by_loss_vs_spy']} of {cs['beats']} beats were followed by a loss against SPY ({cs['point_in_time']} point-in-time estimate)"],
         "limits": ["descriptive: without dated expectations the mechanism is not tested (H71-0007 EVIDENCE INCOMPLETE)", "one year of prices"],
         "graph_keys": ["strong reported growth", "reported beat"], "related": ["An estimate quoted after the release is not what the market knew before it", "Beating its own guidance is not a surprise to the market"]},
        {"title": "Oil producers cut capex by about half after each oil-price fall, but kept the cash differently", "domain": "economic history", "tag": "domain/commodities", "level": "MEASURED",
         "idea": f"S&P 500 energy producers cut capex {-e1['capex_change']:.0%} from 2014 to 2016 and {-e2['capex_change']:.0%} from 2019 to 2021; after 2016 capex still took {e1['capex_to_ocf_after']:.0%} of operating cash flow, after 2021 only {e2['capex_to_ocf_after']:.0%}, and buybacks plus dividends were ${(e2['buybacks_after'] + e2['dividends_after']) / 1e9:,.0f}bn in 2021 vs ${(e1['buybacks_after'] + e1['dividends_after']) / 1e9:,.0f}bn in 2016.",
         "evidence": ["INV71-0018 and the energy analogy (tools/fb71/analogy.py): figures from first-filed 10-Ks of today's S&P 500 energy members"],
         "limits": ["two episodes", "survivors only: bankrupt shale producers are missing", "ExxonMobil is missing (new CIK, INV71-0024)"], "graph_keys": ["oil price falls"],
         "related": ["An oil producer's cash flow follows the commodity price, so leverage is tested at low prices", "Energy sector research"]},
        {"title": "A test can lose a company silently when one company has two tickers or a new CIK", "domain": "model uncertainty", "tag": "domain/methods", "level": "MEASURED",
         "idea": "FB71's first T4 run dropped Alphabet because the panel keyed it as GOOG while the test named GOOGL; ExxonMobil, Honeywell Aerospace and Vylor are listed under CIKs with no 10-K. A test that skips a missing company reports a different sample than it registered.",
         "evidence": [f"INV71-0022: T4 same-year correlation {t4first['same_year_corr']:.2f} → {t4['result']['same_year_corr']:.2f}, lag {t4first['lag1_corr']:.2f} → {t4['result']['lag1_corr']:.2f} once Alphabet was included and growth computed over companies reporting in both years", "INV71-0024: three members without filings under their listed CIK"],
         "limits": ["found because a held-out question crashed, not by a routine check; the routine check now stops the test"], "graph_keys": ["ticker and CIK identity"],
         "related": ["A ticker is an identity only on a date", "A save step must fail loudly", "A test that silently drops a named company is a broken test"]},
        {"title": "Falling rates hurt banks' interest income and only some insurers' investment income", "domain": "macro", "tag": "domain/banking-insurance", "level": "ANECDOTE",
         "idea": "When rates were cut to zero in 2020, JPMorgan's and Bank of America's net interest income fell; insurers' investment income did not fall uniformly from 2019 to 2021, because portfolio growth can outweigh lower yields.",
         "evidence": ["HQ2: JPM and BAC 10-Ks (net interest income), PGR, TRV and CB 10-Ks (net investment income), all archived in data/fb68/sec"],
         "limits": ["two banks and three insurers, one rate-cut episode"], "graph_keys": ["bank net interest income", "insurer investment income"],
         "related": ["Banks are analysed through net interest income, credit losses and capital, not revenue and margins", "Insurers are analysed through underwriting results and reserves, not margins on revenue"]},
        *fb711_knowledge(reg),
        {"title": "Utility stocks have moved more against the 10-year yield since 2013 than before", "domain": "macro", "tag": "domain/macro", "level": "MEASURED",
         "idea": "PROJECT TITAN's sector-fund regressions show utilities' monthly return sensitivity to the 10-year yield at about -0.014 per point before 2013 and -0.052 since; REITs moved further, banks the other way.",
         "evidence": [e for e in sum((x["evidence"] for x in g["edges"] if x["source"] == "10-year Treasury yield" and x["target"] in ("utilities", "real estate (REITs)", "banks")), [])][:6],
         "limits": ["fund proxies, not companies", "not stable across the two windows (PROJECT TITAN did not keep it)"], "graph_keys": ["10-year Treasury yield"],
         "related": ["Interest-rate changes reach every sector through a different channel", "Utilities sector research", "How interest rates reach a utility"]},
    ]


def fb711_knowledge(reg) -> list:
    def res(k):
        r = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == k]
        return r[-1] if r else None
    out = []
    c1, x9 = res("C1"), res("X9")
    if c1:
        x = c1["result"]
        y = x["C1-L1"]["by_year"]
        out.append({"title": "Large companies' borrowing costs rose slowly and far less than market rates in 2022-2024", "domain": "credit", "tag": "domain/credit", "level": "MEASURED",
                    "idea": f"The implied interest rate on S&P 500 non-financial companies' debt (interest expense / average debt) was {y['2021']['implied_rate']:.2%} in fiscal 2021, "
                            f"{y['2022']['implied_rate']:.2%} in 2022, {y['2023']['implied_rate']:.2%} in 2023 and {y['2024']['implied_rate']:.2%} in 2024: about "
                            f"{x['C1-L1']['change_2021_2024_pp']:.2f} points over three years while market rates rose several points, because most of the debt is long-term and fixed.",
                    "evidence": [f"registered chain C1, link C1-L1 (INV71-0038): {y['2024']['companies']} companies in fiscal 2024"],
                    "limits": ["today's S&P 500 members", "interest expense includes capitalised-interest and swap effects as reported"],
                    "graph_keys": ["financing costs"], "related": ["Interest-rate changes reach every sector through a different channel", "How interest rates reach a utility"]})
        out.append({"title": "Higher borrowing costs did not visibly cut large companies' capex in 2021-2024; revenue growth did the work", "domain": "capital allocation",
                     "tag": "domain/corporate-finance", "level": "MEASURED",
                     "idea": f"Across {x['C1-L2']['n']} S&P 500 non-financial companies, the rise in each one's borrowing cost from fiscal 2021 to 2023 was unrelated to its capex growth to 2024 "
                             f"(Spearman {x['C1-L2']['spearman']}; {x['C1-L2']['partial_given_revenue_growth']} after revenue growth), while capex tracked revenue growth "
                             f"(Spearman {x['C1-L2']['spearman_capex_vs_revenue_growth']}). The textbook rates -> investment link did not show for large companies in this cycle.",
                     "evidence": ["registered chain C1, link C1-L2 (INV71-0038)"],
                     "limits": ["one rate cycle", "large companies with mostly fixed-rate debt; small and private companies may behave differently", "cross-sectional: it cannot see an economy-wide effect"],
                     "graph_keys": ["corporate investment"], "related": ["Interest-rate changes reach every sector through a different channel", "Free cash flow can fall while revenue rises"]})
    if x9:
        out.append({"title": "One-off items split earnings from cash without any accrual that reverses", "domain": "accounting", "tag": "domain/accounting", "level": "MEASURED",
                    "idea": f"{x9['result']['flagged_company_years']} of {x9['result']['n_full']} S&P 500 company-years carry an operating or below-the-line item of at least 2% of assets. "
                            f"They sit at both accrual extremes ({x9['result']['share_of_top_quintile_flagged']:.0%} of the top quintile, {x9['result']['share_of_bottom_quintile_flagged']:.0%} of the bottom). "
                            f"Removing them leaves the accrual effect at {x9['result']['difference_without_one_offs']:+.2%} of assets (from {x9['result']['full_difference']:+.2%}). "
                            "BOT 1's two FD-70 'earnings ahead of cash' ideas that FB71 first kept (SOLV, EW) were both one-off items.",
                    "evidence": ["registered challenge X9 (INV71-0040)", "INV71-0041, INV71-0042, INV71-0043"],
                    "limits": ["the residual needs gross profit, SG&A and R&D lines; some companies do not tag them", "a recurring 'other' line is separated by comparing with the company's usual level"],
                    "graph_keys": ["one-off items"], "related": ["Measure one-off items before calling an earnings-cash gap an accrual", "Free cash flow can fall while revenue rises"]})
    return out


def utilities_walk(g, names, hub) -> list:
    from . import graph as G
    keys = ["10-year Treasury yield", "duration of regulated cash flows", "debt financing cost", "regulated returns (allowed return on rate base)", "utility capital spending",
            "rate recovery (rate cases)", "utility leverage", "credit spreads", "yield-curve regime", "data-centre power demand"]
    L = fm("Research", "graph", ["type/research", "sector/utilities", "domain/macro"])
    L += ["# How interest rates reach a utility", "", "A worked path through the reasoning graph: each step is a link with its evidence level. The point is to see which "
          "channels are measured, which are only documented, and which the data rejected.", ""]
    seen = set()
    for k in keys:
        for e in G.edges_for(k, g):
            sig = (e["source"], e["target"], e["relation"])
            if sig in seen:
                continue
            seen.add(sig)
            L += [f"## {e['source']} → {e['target']}", "", f"{e['relation'].capitalize()} — **{e['level']}**.", ""] + [f"- {x}" for x in e["evidence"]]
            if e.get("notes"):
                L.append(f"- Note: {e['notes']}")
            L += [f"- Sources: {link_for(', '.join(e['refs']), names)}", ""]
    L += ["## Reading", "", "Rates reach a utility through its valuation (bond-like, long-dated cash flows: measured as a negative market sensitivity), through its "
          "financing (interest cost rises with new borrowing for capex: measured; the debt-maturity channel alone: rejected), and through regulation (rate cases let "
          "costs into prices with a lag: documented, not measured). High leverage is normal for the sector because returns are regulated; an industrial threshold "
          "misreads it. What FB71 cannot see: allowed returns, rate-case timing and the floating-rate share of debt (NOT IN XBRL).", "",
          "## Related", "", f"- [[{hub}]]", "- [[Cross-domain reasoning graph]]", "- [[Utilities sector research]]",
          "- [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]"]
    return L


def agenda_note(reg, names, hub) -> list:
    ag = reg.agenda()
    L = fm("Research", "registry", ["type/registry", "domain/methods"], {"items": len(ag)})
    L += ["# Research agenda and question queue", "", "Every question the loop found, proposed or received, with its ten-criterion score and what happened to it. "
          "Tier 0 (contradictions, data defects, corrections, BOT 1 packages) is always investigated first.", "",
          "| Item | Kind | Tier | Score | Status | Origin | Question |", "|---|---|---|---|---|---|---|"]
    for a in sorted(ag.values(), key=lambda a: a["id"]):
        L.append(f"| {a['id']} | {a['kind']} | {a.get('tier')} | {a.get('score')} | {a.get('status')} | {link_for(str(a.get('origin', '')), names)} | {a['question'][:200].replace('|', '/')} |")
    L += ["", "The ten criteria: analytical value, evidence quality, importance of the missing evidence, falsifiability, novelty, economic plausibility, data "
          "accessibility, financial significance, research cost and the risk of a misleading conclusion (each 1-3).", "", "## Related", "", f"- [[{hub}]]",
          "- [[00 - Financial Brain 71.0 Autonomous Research Command Center]]"]
    return L


def hub_note(reg, hs, invs, demos, know, g, names, cc) -> list:
    from collections import Counter
    from . import mechanisms as MT
    L = fm("Research", "dashboard", ["type/dashboard", "domain/methods"])
    st = Counter(h["status"] for h in hs.values())
    L += ["# Financial Brain 71.0 Cognition hub", "", "PROJECT COGNITION's notes: what the research loop asked, tested, rejected and handed on. Every note is generated from "
          "`state/fb71` (registry, investigations, graph) by `python -m tools.fb71 notes`.", "", f"Command center: [[{cc}]]", "",
          "## Hypotheses", "", "| Hypothesis | Status | Evidence support |", "|---|---|---|"] + [f"| [[{hyp_name(h)}]] | {h['status']} | {h.get('confidence')} |" for h in hs.values()]
    L += ["", "Statuses: " + ", ".join(f"{k} {v}" for k, v in st.items()), "", "## Mechanism tests (registered before they ran)", ""]
    L += [f"- [[{test_name(t, s)}]]" for t, s in MT.TESTS.items()]
    L += ["", "## Investigations", ""] + [f"- [[{names[i]}]]" for i in sorted(invs)]
    L += ["", "## Frameworks", ""] + [f"- [[{fw_name(k)}]]" for k in FW_TITLES]
    L += ["", "## Demonstrations", ""] + [f"- [[{names[d['id']]}]] ({d['type']})" for d in demos["demos"]]
    L += ["", "## Hard questions", ""] + [f"- [[{names[q['id']]}]]" for q in demos["hard_questions"]]
    L += ["", "## Knowledge added", ""] + [f"- [[{k['title']}]] ({k['level']}, {k['domain']})" for k in know]
    L += ["", "## Graph", "", "- [[Cross-domain reasoning graph]]", "- [[How interest rates reach a utility]]", "- [[Research agenda and question queue]]",
          "- [[Review of BOT 1's FD-70 discovery ideas]]", "",
          "## Related", "", "- [[A small sample cannot tell skill from luck]]", "- [[Every trading idea is logged before it is tested]]"]
    return L


WIKI = [
    {"title": "Measure one-off items before calling an earnings-cash gap an accrual",
     "source": "FB71 registered challenge X9 and investigations INV71-0041 to INV71-0043 (state/fb71, 8 Dec 2026)",
     "idea": "FB71 kept two of BOT 1's ideas because earnings had moved against operating cash flow, the pattern its accrual tests had measured. Both were one-off items: "
             "Solventum's fiscal-2025 operating income held $1.55bn outside gross profit minus SG&A and R&D, and Edwards Lifesciences' fiscal-2024 net income held $2.78bn below "
             "continuing pre-tax income. Across S&P 500 filings, about one company-year in eight carries such an item (registered test X9), at both accrual extremes.",
     "why": "A gain on a sale or a disposal leaves earnings and cash apart for one year without any accrual that will reverse. Separate the operating residual and below-the-line "
            "items, against the company's usual level, before reading an earnings-cash gap as a signal.",
     "related": ["Free cash flow can fall while revenue rises", "A test that silently drops a named company is a broken test", "One-off items split earnings from cash without any accrual that reverses"]},
    {"title": "A recovery after a bad year is mostly mean reversion unless a matched control says otherwise",
     "source": "FB71 registered tests T1 and T7 on S&P 500 10-K filings (state/fb71/registry.jsonl, 7 Dec 2026)",
     "idea": "Margins of S&P 500 companies rose after restructuring years (registered test T1: median sector-relative underlying margin change {t1} over {n1} cases), which looks like evidence that charges are temporary. "
             "But companies with an equally depressed margin and no charge recovered as much (T7: restructuring minus matched control {t7} over {p7} pairs). The recovery belongs to the low margin, not to the charge.",
     "why": "Any rule that buys after a bad year will show a recovery. Only a control group with the same starting point separates a real effect from mean reversion; without it, the backtest rewards the idea for something it did not cause.",
     "related": ["A strategy's own backtest is the first evidence against it", "A small sample cannot tell skill from luck", "A recovery after a restructuring year is no larger than ordinary mean reversion"]},
    {"title": "A test that silently drops a named company is a broken test",
     "source": "FB71 investigation INV71-0022 and INV71-0024 (state/fb71/investigations, 7 Dec 2026)",
     "idea": "FB71's registered test T4 named five cloud spenders, but its first run summed only four: the panel keyed Alphabet as GOOG and the code skipped GOOGL when it found nothing. "
             "Including Alphabet moved the same-year correlation from {c0} to {c1} and the one-year lag from {l0} to {l1}. Three S&P 500 members (ExxonMobil, Honeywell Aerospace, Vylor) are listed under CIKs with no 10-K, so every test misses them.",
     "why": "A sample that shrinks without an error reports a different test from the one registered. Tests now stop when a named company is missing, and identity gaps are research questions, not rows to skip.",
     "related": ["A ticker is an identity only on a date", "A save step must fail loudly", "A test can lose a company silently when one company has two tickers or a new CIK"]},
    {"title": "A hit rate means little without its base rate",
     "source": "FB71 registered test T9 (state/fb71/registry.jsonl, 7 Dec 2026)",
     "idea": "Semiconductor revenue fell after {f9} of {s9} sharp slowdowns in the cloud spenders' capex growth (registered test T9): a {h9} hit rate that meets the pre-registered rule. "
             "But revenue fell in {b9} of all year-or-next windows anyway. Against that base rate, four episodes say almost nothing.",
     "why": "A signal earns attention only by beating how often the outcome happens without it. Report the base rate beside every hit rate, and count overlapping windows as one episode.",
     "related": ["A small sample cannot tell skill from luck", "A rule picked from many tests will do worse live", "Sharp slowdowns in cloud capex growth were followed by falling chip revenue, on a tiny sample"]},
]


def write_wiki(reg) -> list:
    def res(t):
        return [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == t][-1]["result"]
    t1, t7, t9, t4 = res("T1"), res("T7"), res("T9"), res("T4")
    t4f = [e["data"] for e in reg.of_type("TEST_RESULT") if e["key"] == "T4"][0]["result"]
    vals = {"t1": f"{t1['median_excess_underlying_change']:+.1%}", "n1": t1["n"], "t7": f"{t7['median_difference']:+.2%}", "p7": t7["pairs"],
            "f9": t9["supplier_fell_after"], "s9": t9["slowdown_years"], "b9": f"{t9['base_rate_any_two_year_window']:.0%}", "h9": f"{t9['share']:.0%}",
            "c0": f"{t4f['same_year_corr']:.2f}", "c1": f"{t4['same_year_corr']:.2f}", "l0": f"{t4f['lag1_corr']:.2f}", "l1": f"{t4['lag1_corr']:.2f}"}
    out = []
    for w in WIKI:
        p = ROOT / "Wiki" / f"{w['title']}.md"
        L = ["---", "categories:", '  - "[[Evergreen]]"', "created: 2026-12-07", f'source: "{w["source"]}"', "tags:", "  - evergreen", "---", "", f"# {w['title']}", "",
             "## Idea", "", w["idea"].format(**vals), "", "## Why it matters", "", w["why"], "", "## Related", ""] + [f"- [[{r}]]" for r in w["related"]]
        t = "\n".join(L) + "\n"
        if not p.exists() or p.read_text() != t:
            p.write_text(t)
        out.append(str(p.relative_to(ROOT)))
    return out


# ====================================================================================== FB71.1 notes
def _tbl(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]


def fb711_notes(W, reg, names, hub, cc):
    """Notes for FB71.1's parts; each holds measured results, not descriptions of code."""
    from . import causal as CA, challenge as CH, frameworks as F, lessons as LS, sealed as SE
    titles = []

    def res(k):
        r = [e for e in reg.of_type("TEST_RESULT") if e["key"] == k]
        return r[-1] if r else None

    # --- causal chains
    for cid, ch in CA.CHAINS.items():
        r = res(cid)
        if not r:
            continue
        t = {"C1": "Causal chain C1 - from interest rates to consumer spending", "C2": "Causal chain C2 - from technology to profitability"}.get(cid, f"Causal chain {cid}")
        L = fm("Research", "causal chain", ["type/research", "domain/macro" if cid == "C1" else "domain/industry"], {"chain": cid, "spec_hash": CA.spec_hash(cid)})
        L += [f"# {t}", "", f"> [!info] Registered before measuring (spec hash `{CA.spec_hash(cid)}`, measured {r['at']} UTC). Each link keeps its own evidence level: "
              "DOCUMENTED MECHANISM (explained, not measured here), MEASURED RELATIONSHIP (an association with its confounder controlled) or SPECULATIVE. "
              "A chain is no stronger than its weakest link.", "",
              "## Links", ""] + _tbl(["Link", "From -> to", "Verdict", "Level", "P(supported) stated before", "Measured", "Timing and reverse causality", "Documented mechanism"],
                                     [[l["id"], f"{l['from']} -> {l['to']}", r["data"]["result"][l["id"]]["verdict"], r["data"]["result"][l["id"]]["level"], l["p_supported"],
                                       "; ".join(f"{k} {r['data']['result'][l['id']][k]}" for k in ("same_year_corr", "corr", "corr_without_2020", "spearman", "partial_given_revenue_growth",
                                                                                                       "partial_given_other_revenue_growth", "change_2021_2024_pp", "n", "n_years", "sub_industries")
                                                 if k in r["data"]["result"][l["id"]]) or "not measurable here",
                                       ("leads: cause->effect " + str(r["data"]["result"][l["id"]].get("A_leads_B_corr")) + ", effect->cause " + str(r["data"]["result"][l["id"]].get("B_leads_A_corr"))
                                        + (" (REVERSE CAUSALITY FLAG)" if r["data"]["result"][l["id"]].get("reverse_causality_flag") else "")) if "A_leads_B_corr" in r["data"]["result"][l["id"]] else "-",
                                       l["documented"]] for l in ch["links"]])
        L += ["", "## Measurements as registered", ""] + [f"- **{l['id']}** {l['measure']}. Supported if {l['supported_if'] or 'n/a'}; contradicted if {l['contradicted_if'] or 'n/a'}." for l in ch["links"]]
        cx = [f"- {lid}: " + "; ".join(x.get("counterexamples") or x.get("counterexamples_among_fastest") or []) for lid, x in r["data"]["result"].items() if x.get("counterexamples") or x.get("counterexamples_among_fastest")]
        L += ["", "## Counterexamples", ""] + (cx or ["- none beyond the stated thresholds"])
        if cid == "C1":
            x = r["data"]["result"]
            L += ["", "## Reading", "", f"Companies' borrowing costs rose slowly and far less than market rates: the implied rate on S&P 500 non-financial debt went from "
                  f"{x['C1-L1']['by_year']['2021']['implied_rate']:.2%} in fiscal 2021 to {x['C1-L1']['by_year']['2024']['implied_rate']:.2%} in fiscal 2024 (it was still falling in 2022), because most debt is "
                  f"long-term and fixed. Across {x['C1-L2']['n']} companies, a larger rise in borrowing cost did not go with weaker capex (Spearman {x['C1-L2']['spearman']}, "
                  f"{x['C1-L2']['partial_given_revenue_growth']} after revenue growth); capex followed revenue (Spearman {x['C1-L2']['spearman_capex_vs_revenue_growth']}). "
                  "So in this cycle the chain breaks at its second link for large companies. The later links are business-cycle co-movements: they weaken sharply once the rest of the "
                  "economy's revenue is controlled for, and jobless claims lead supplier revenue rather than follow it."]
        else:
            x = r["data"]["result"]
            L += ["", "## Reading", "", f"The first two links (cost curves, price elasticity) cannot be measured from 10-K data and stay documented mechanisms. Across "
                  f"{x['C2-L3']['sub_industries']} sub-industries, revenue growth in fiscal 2019-2024 did not go with margin gains (Spearman {x['C2-L3']['spearman']}); several of the "
                  f"fastest-growing ones lost margin. Growth in 2014-2019 went with slightly lower margins later (Spearman {x['C2-L4']['spearman']} across {x['C2-L4']['sub_industries']}), "
                  "which meets the registered rule for competition compressing margins but is far too weak and small a sample to rely on. Expansion is not profitability."]
        L += ["", f"Investigation: [[{names.get('INV71-0038' if cid == 'C1' else 'INV71-0039', 'INV71-0038')}]]", "", "## Related", "", f"- [[{hub}]]", "- [[Cross-domain reasoning graph]]",
              "- [[Interest-rate changes reach every sector through a different channel]]", "- [[How interest rates reach a utility]]"]
        W.put("Causal", t, L)
        titles.append(t)

    # --- challenge cycle
    t = "Challenge cycle - FB71's strongest conclusions under attack"
    rows = []
    for cid, sp in CH.CHALLENGES.items():
        r = res(cid)
        if r:
            nums = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r["data"]["result"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
            rows.append([cid, sp["target"], sp["name"], sp["p_survive"], r["data"]["verdict"], json.dumps(nums)[:260]])
    L = fm("Research", "challenge cycle", ["type/research", "domain/quantitative"], {"challenges": len(rows)})
    L += [f"# {t}", "", "During each authorized research run the loop attacks the Brain's strongest conclusions with registered tests. Each test's specification, "
          "including the probability that the conclusion survives, was committed to git before the code that runs it existed.", ""]
    L += _tbl(["Test", "Conclusion", "Challenge", "P(survive) stated before", "Outcome", "Result"], rows)
    surv = sum(1 for r in rows if r[4] == "SURVIVES")
    L += ["", "## Reading", "", f"{surv} of {len(rows)} challenges survived. The accrual effect (H71-0005) held in both halves of the sample, against a placebo, inside every "
          "asset-growth tercile and every sector, with average-asset scaling and without one-off items; its fundamental evidence support rose to HIGH. The cloud-capex link "
          "(H71-0003) held against the business cycle and without any single spender, but stays CHALLENGED: it is same-year only and dated capex plans are missing. "
          "The falsification of the restructuring idea (H71-0001) held when controls were also matched on size.", "",
          "> [!warning] Every challenge survived, and the stated probabilities averaged well under 1. FB71 was under-confident on this set, or its challenges were too easy: "
          "the next cycle should include tests more likely to fail (for example out-of-universe samples) [[Calibration report - FB71's stated and fitted probabilities]].", "",
          "## Related", "", f"- [[{hub}]]", "- [[A small sample cannot tell skill from luck]]", "- [[A recovery after a bad year is mostly mean reversion unless a matched control says otherwise]]"]
    W.put("Challenges", t, L)
    titles.append(t)

    # --- calibration
    t = "Calibration report - FB71's stated and fitted probabilities"
    cal = json.loads((ROOT / "state" / "fb71" / "calibration.json").read_text())
    st = cal["stated_beforehand"]
    L = fm("Research", "calibration", ["type/research", "domain/quantitative"], {"stated_n": st["n"], "stated_brier": st["brier"]})
    L += [f"# {t}", "", "Are FB71's probabilities worth their numbers? Three measurements, kept apart.", "",
          f"## 1. Probabilities stated before the result ({st['n']})", "", f"Brier score {st['brier']} (a constant 0.5 scores 0.25; lower is better). Mean stated probability "
          f"{st['mean_p']}, observed hit rate {st['hit_rate']}: **under-confident** on this set. {st['note']}.", ""]
    L += _tbl(["Bin", "n", "Mean stated", "Observed"], [[b["bin"], b["n"], b["mean_p"], b["observed"]] for b in st["reliability"]])
    L += ["", _tbl(["Prediction", "Stated p", "Outcome", "What"], [[x["id"], x["p"], x["outcome"], x["what"]] for x in st["rows"]])[0]] + _tbl(["Prediction", "Stated p", "Outcome", "What"], [[x["id"], x["p"], x["outcome"], x["what"]] for x in st["rows"]])[1:]
    L += ["", "## 2. Out of time (fitted on 2011-2016, scored on 2018-2023)", ""]
    for k, v in cal["out_of_time"].items():
        L += [f"**{k}**: Brier {v['brier_model']} vs {v['brier_base_rate']} for the training base rate, skill {v['skill_vs_base_rate']:+.1%} ({v['n_test']} company-years). "
              f"Quintile probabilities {v['quintile_probabilities']}.", ""] + _tbl(["Bin", "n", "Mean p", "Observed"], [[b["bin"], b["n"], b["mean_p"], b["observed"]] for b in v["reliability"]]) + [""]
    L += ["The probabilities stayed calibrated on years they never saw, and they beat the base rate, but only by a few per cent: the mechanisms are real and weak for any "
          "single company. The mechanisms were chosen on the full sample, so this measures the probabilities, not the discovery.", "",
          "## 3. Forward journal (resolves with filings not yet made)", ""]
    now = {}
    for e in reg.of_type("BOT1_VERDICT"):
        now[e["data"]["idea_id"]] = e["data"]["verdict"]
    def _now(claim):
        m = re.search(r"D70-\d{4}", claim)
        return f"{m.group(0)} {now[m.group(0)]}" if m and m.group(0) in now else ""
    L += _tbl(["Prediction", "p", "Claim (as recorded)", "Due", "Status", "Revises", "FD-70 verdict now"],
              [[p["id"], p["p"], p["claim"][:150], p["due"], p["status"], p.get("revises", ""), _now(p["claim"])] for p in cal["forward_journal"]])
    L += ["", "Claims keep the words they were recorded with. Where FB71 later changed its verdict on the FD-70 idea behind a prediction, the last column shows the "
          "verdict now; the prediction is still scored when its filing arrives, because a forecast is judged on what it said.",
          "", f"FB71 v1: {cal['fb71_v1']}.", "", "## Related", "", f"- [[{hub}]]", "- [[Challenge cycle - FB71's strongest conclusions under attack]]", "- [[A hit rate means little without its base rate]]"]
    W.put("Calibration", t, L)
    titles.append(t)

    # --- lessons registry
    t = "Lessons registry - what the Brain learnt from its failures"
    ls = LS.all_lessons(reg)
    sm = LS.summary(reg)
    L = fm("Research", "registry", ["type/registry", "domain/methods"], {"lessons": len(ls)})
    L += [f"# {t}", "", f"{len(ls)} lessons, each a failure with what happened, why, whether the explanation is supported, what the Brain does differently and what enforces it. "
          "They are append-only registry events: a lesson is corrected by a new one, never rewritten. The research loop retrieves the relevant ones before every investigation "
          "and records which it consulted.", "", "By kind: " + ", ".join(f"{k} {v}" for k, v in sm["by_kind"].items()) + ".", "",
          "Explanation status: " + ", ".join(f"{k} {v}" for k, v in sm["by_status"].items()) + f". Lessons that name the code, test or check that carries them: {sm['enforced']}; "
          "the rest are retrieval reminders only.", "", "## FB71's own failures and cross-bot lessons", ""]
    L += _tbl(["Lesson", "What happened", "Why", "Status", "Do differently", "Enforced by"],
              [[x["key"], x["what_happened"][:220], x["why"][:160], x["explanation_status"], x["do_differently"][:180], x["enforced_by"][:90]] for x in ls if not x["kind"].startswith("failed strategy")])
    dead = [x for x in ls if x["kind"].startswith("failed strategy")]
    L += ["", f"## The owner's dead strategies ({len(dead)})", "", "Retrieved for trading-rule questions only.", ""] + [f"- {x['what_happened'][:200]}" for x in dead]
    L += ["", "## Related", "", f"- [[{hub}]]", "- [[Every trading idea is logged before it is tested]]", "- [[A test that silently drops a named company is a broken test]]"]
    W.put("Lessons", t, L)
    titles.append(t)

    # --- intuition framework
    t = "Intuition framework - sixteen ways investors read a company"
    L = fm("Research", "framework", ["type/concept", "domain/methods"], {"frameworks": len(F.RUN)})
    L += [f"# {t}", "", "Intuition is a way to form hypotheses, not evidence. Each framework is a procedure: questions, the evidence it needs, a rule for when it signals, "
          "and a translation of any signal into competing hypotheses, a measurable prediction and the condition that would invalidate it (tools/fb71/frameworks.translate).", ""]
    L += _tbl(["Framework", "Questions", "Evidence it needs"], [[k, " / ".join(F.QUESTIONS[k]), F.NEEDS[k]] for k in F.RUN])
    L += ["", "## Worked examples (computed now)", ""]
    for tk, fw in (("NVDA", "narrative_change"), ("NVDA", "technological_disruption"), ("INTC", "technological_disruption"), ("MSFT", "competitive_advantage"), ("ON", "fear_and_greed")):
        a = F.apply(fw, tk)
        tr = F.translate(a)
        L += [f"**{tk}, {fw.replace('_', ' ')}**: {a['status']}. " + " / ".join(a["findings"][:3])]
        if tr.get("competing_hypotheses"):
            L += [f"- competing hypotheses: {tr['competing_hypotheses'][0]} | {tr['competing_hypotheses'][1]}", f"- measurable prediction: {tr['measurable_prediction']}", f"- invalidated if: {tr['invalidated_if']}"]
        L.append("")
    L += ["Positioning (short interest, fund holdings, options) has no allowed source, so that framework always answers INSUFFICIENT EVIDENCE rather than guessing from prices.", "",
          "## Related", "", f"- [[{hub}]]"] + [f"- [[{fw_name(k)}]]" for k in list(FW_TITLES)[:4]]
    W.put("Frameworks", t, L)
    titles.append(t)

    # --- perspectives lab
    recorded = {e["key"] for e in reg.of_type("LAB")}  # only labs the loop or a command recorded; a stray file never becomes a note
    for p_ in sorted((ROOT / "state" / "fb71" / "lab").glob("*.json")):
        if p_.stem not in recorded:
            continue
        o = json.loads(p_.read_text())
        t = f"Research lab - {o['company']} - ten perspectives"
        L = fm("Research", "lab", ["type/case-study", "domain/methods"], {"company": o["company"]})
        L += [f"# {t}", "", f"> [!warning] {o['label']}.", "", f"**Question.** {o['question']} (fiscal year ended {o['fiscal_year_end']})", "", f"**Reading.** {o['reading']}", ""]
        L += _tbl(["Perspective", "Method", "Stance", "Claim", "Cannot answer"], [[k, v["method"], v["stance"], v["claim"][:220], v["cannot_answer"]] for k, v in o["perspectives"].items()])
        L += ["", "## Skeptical scientist's audit", ""] + [f"- {k}: {v['filing_figures']} figures naming their filing; " + "; ".join(v["issues"]) for k, v in o["skeptical_scientist"]["audit"].items()]
        L += ["", "## Disagreements kept", ""] + [f"- {d}" for d in o["disagreements"]] + ["", "## Unresolved", ""] + [f"- {u}" for u in o["unresolved"]]
        L += ["", "## Related", "", f"- [[{hub}]]", "- [[Review of BOT 1's FD-70 discovery ideas]]"]
        W.put("Lab", t, L)
        titles.append(t)

    # --- proposals and benchmark protocol
    t = "Research proposals for BOT 3 - P71-01 and P71-02"
    L = fm("Research", "proposal", ["type/strategy", "domain/methods"])
    L += [f"# {t}", "", "> [!warning] Requests for a test, not approvals. BOT 3 owns validation; nothing here claims a return.", ""]
    for p_ in sorted((ROOT / "state" / "fb71" / "proposals").glob("*.json")):
        d = json.loads(p_.read_text())
        L += [f"## {d['id']}: {d['title']}", ""] + [f"- **{k.replace('_', ' ')}:** " + (json.dumps(v) if isinstance(v, (dict, list)) else str(v)) for k, v in d.items() if k not in ("id", "title")] + [""]
    L += ["## Related", "", f"- [[{hub}]]", f"- [[{names.get('H71-0005', 'H71-0005')}]]", "- [[Challenge cycle - FB71's strongest conclusions under attack]]"]
    W.put("Proposals", t, L)
    titles.append(t)
    t = "Independent assessment protocol - questions FB71 never sees"
    L = fm("Research", "protocol", ["type/guide", "domain/methods"])
    L += [f"# {t}", "", "FB71's own benchmark is a self-test: one author wrote its questions, its references and the system. This protocol takes that author out of the questions.", "",
          (SE.__doc__ or "").strip().replace("\n    python -m", "\n\n    python -m"), "", "## Rubric by ability", ""] + _tbl(["Ability", "How it is graded"], list(SE.RUBRIC.items()))
    L += ["", "## Status", ""] + [f"- {k}: {v}" for k, v in SE.PROTOCOL_STATUS.items()] + ["", "## Related", "", f"- [[{hub}]]", f"- [[{cc}]]"]
    W.put("Assessment", t, L)
    titles.append(t)

    # --- review of BOT 3's FB72 packages
    rp = ROOT / "state" / "fb71" / "fb72_review.json"
    if rp.exists():
        rv = json.loads(rp.read_text())
        fu_p = ROOT / "state" / "fb71" / "fb72_review_followup.json"
        fu = json.loads(fu_p.read_text()) if fu_p.exists() else {}
        t = "Review of BOT 3's FB72 evidence packages - C1 and C2"
        L = fm("Research", "review", ["type/research", "domain/quantitative", "domain/methods"],
               {"reviewed_commit": rv["reviewed_commit"][:7], "checks_hold": len(rv["holds"]), "checks": len(rv["checks"])})
        L += [f"# {t}", "", f"> [!warning] {rv['label']}.", "",
              f"BOT 3 asked for this review (M-0102, M-0115). FB71 wrote fifteen checks with the probability it gave each beforehand, committed them, then ran them with its own "
              f"code against `claude-3/fb72` at `{rv['reviewed_commit'][:7]}`, reading BOT 3's files as git objects and changing none. **{len(rv['holds'])} of {len(rv['checks'])} hold.** "
              "FB72's verdicts are BOT 3's: cycle 1's evaluation stays INCONCLUSIVE and cycle 2 advanced nothing.", "",
              "## The registered checks", ""]
        L += _tbl(["Check", "Package", "What", "Stated p", "Verdict"], [[c, r["package"], r["name"][:140], r["p"], r["verdict"]] for c, r in rv["checks"].items()])
        L += ["", "## What the misses mean (post hoc, not scored)", ""]
        u = fu.get("universe") or {}
        if u:
            L += [f"- **R11** (the H71-0005 test's universe was not named in the frozen protocol text): the code reads FB40's point-in-time universe, "
                  + " -> ".join(f"`{c['file']}:{c['line']}`" for c in u["chain"]) + ". A documentation gap, not a missing control."]
        for k, v in (fu.get("post_hoc") or {}).items():
            L.append(f"- **{k}**: {v['reading']}" + (f"; {v['consequence']}" if v.get("consequence") else ""))
        r13, r14 = rv["checks"]["R13"]["result"], rv["checks"]["R14"]["result"]
        L += ["", "## H71-0005, FB71's own hypothesis", "",
              f"BOT 3's pre-registered development test (2017-2020 returns FB71 never used, point-in-time universe, sector-relative, 10 bp a side): the fundamental "
              f"premise replicated ({r14['bot3_points']:+.2f} points low-minus-high; FB71's own panel on the same fiscal years {r13['low_minus_high_points']:+.2f}), but the "
              "long-short return was nil after costs (t 0.03) and the long-only low-accrual book trailed its sectors slightly (t -0.46). That meets the falsification rule FB71 wrote in its "
              "handoff and in P71-01, so H71-0005 is **FALSIFIED** (INV71-0045). The fundamental result stays on record; a new version on data neither bot has used "
              "needs the owner and a reason the anomaly would still be unpriced (FB71 states P = 0.10 that it would show an effect).", "",
              "## Not checked", ""] + [f"- {x}" for x in rv["not_checked"]] + ["", f"> [!note] {rv['contamination_disclosure']}.", "",
              "## Related", "", f"- [[{hub}]]", f"- [[{names.get('H71-0005', 'H71-0005')}]]", "- [[Research proposals for BOT 3 - P71-01 and P71-02]]",
              "- [[Calibration report - FB71's stated and fitted probabilities]]", "- [[Lessons registry - what the Brain learnt from its failures]]"]
        W.put("Reviews", t, L)
        titles.append(t)
    return titles
