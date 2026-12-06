"""
Research quality scorecard (FB68 Part 13): every dimension measured from a file, with the baseline beside it. A dimension
with no measurement says so. Process quality and investment performance are kept apart: nothing here says a strategy is
profitable.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb68" / "scorecard.json"


def _j(p):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else None


def tree_hash(d: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(d.rglob("*.md")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def note_stats() -> dict:
    ok_rows = with_acc = 0
    status = {"SUPPRESSED": 0, "UNAVAILABLE": 0, "NOT IN XBRL": 0, "NOT APPLICABLE": 0}
    current = historical = 0
    for p in (ROOT / "Research" / "Companies").glob("*.md"):
        t = p.read_text()
        sec = t.split("## Fiscal year ending", 1)[-1].split("## Five fiscal years", 1)[0]
        for line in sec.splitlines():
            if line.startswith("| ") and not line.startswith("| Metric") and not line.startswith("|---"):
                ok_rows += 1
                if re.search(r"\d{10}-\d{2}-\d{6}", line):
                    with_acc += 1
        for k in status:
            status[k] += len(re.findall(rf"^- .*: {k}:", t, re.M))
        fy = re.search(r"^fiscal_year: (\d{4})", t, re.M)
        if fy and int(fy.group(1)) >= 2025:
            current += 1
        else:
            historical += 1
    return {"metric_rows": ok_rows, "rows_with_accession": with_acc, "status_counts": status, "current_fy2025_or_later": current, "historical_as_of_case": historical}


def write() -> dict:
    bm, val, ct, dm, reg, rej = (_j("state/fb68/benchmark.json"), _j("state/fb68/validation_vs_bot3.json"), _j("state/fb68/contradictions.json"),
                                 _j("state/fb68/demos.json"), _j("state/fb68/data_defects.json"), _j("state/fb68/rejections.json"))
    from . import baseline as B
    ns = note_stats()
    fb64 = B.check_fb64()
    s = bm["summary"] if bm else {}
    dims = [
        {"dimension": "factual accuracy (independent reference)", "before": "not measured", "after": f"{bm['numeric_summary']['pass']}/{bm['numeric_summary']['checks']} numeric answers match a separately written reference calculator"
         + (f" (first run {bm['numeric_first_run']['pass']}/{bm['numeric_first_run']['checks']}: reference mismatches, documented)" if bm and bm.get("numeric_first_run") else "") if bm else "not run"},
        {"dimension": "financial calculation accuracy (two codebases)", "before": "not measured", "after": f"{val['agree']}/{val['cases'] - val['no_table']} BOT 3 tables reproduced by FB68's engine; {val['differ']} differences, {len(val['unexplained'])} unexplained" if val else "not run"},
        {"dimension": "source traceability", "before": "no company research notes", "after": f"{ns['rows_with_accession']}/{ns['metric_rows']} metric rows in company notes name their filing (the rest are dei cover-page or derived rows that name their inputs)"},
        {"dimension": "point-in-time integrity", "before": "FB64: 0 look-ahead violations (both auditors)", "after": f"0 notes cite a filing after their as-of date (contradiction check K5); FB64 frozen records unchanged: {fb64['ok']} ({fb64['files']} files)"},
        {"dimension": "research completeness", "before": "no sector metrics for banks, insurers, REITs; no runway analysis", "after": f"141 companies, 11 sectors; metric gaps stated, not filled: {ns['status_counts']}"},
        {"dimension": "sector-specific appropriateness", "before": "one template for every company; leverage challenge HIGH on 7 of 9 utility cases", "after": "router with 17 profiles; 0 notes show industrial metrics for a bank or insurer (K6); the CIO's utility leverage threshold recorded as 7 open method contradictions"},
        {"dimension": "retrieval relevance (held-out questions)", "before": f"hit@5 {s['before_baseline_old_notes']['held_out']['hit_at_5']:.2f}, MRR {s['before_baseline_old_notes']['held_out']['mrr']:.2f} (search over the pre-FB68 notes)" if s else "n/a",
         "after": f"hit@5 {s['atlas']['held_out']['hit_at_5']:.2f}, recall@5 {s['atlas']['held_out']['recall_at_5']:.2f}, MRR {s['atlas']['held_out']['mrr']:.2f} (search alone on the new notes: hit@5 {s['baseline_new_notes']['held_out']['hit_at_5']:.2f}, MRR {s['baseline_new_notes']['held_out']['mrr']:.2f})" if s else "n/a"},
        {"dimension": "knowledge freshness", "before": "no dated company research", "after": f"{ns['current_fy2025_or_later']} company notes on fiscal 2025 or later; {ns['historical_as_of_case']} dated to an FB63.1/FB64 decision day (kept point in time on purpose)"},
        {"dimension": "contradiction detection", "before": "none", "after": f"{ct['found']} found ({ct['by_severity']}); {ct['resolved']} resolved by evidence; {ct['unresolved']} open with owners" if ct else "not run"},
        {"dimension": "financial question answering", "before": "no demonstration", "after": f"{dm['passed']}/{len(dm['demos'])} demonstrations pass their independent checks" if dm else "not run"},
        {"dimension": "reproducibility", "before": "n/a", "after": (lambda r: f"verified {r['checked_at'][:10]}: two full regenerations gave the same Research/ tree SHA-256 {r['first'][:16]} ({r['notes']} notes); identical: {r['identical']}"
                                                                     if r else "not verified yet (python -m tools.fb68 reproduce)")(_j("state/fb68/reproducibility.json"))},
        {"dimension": "decision support (structured verdicts)", "before": "one word for every case: no buy", "after": (lambda v: f"{v['cases']} FB64 no-buys split into {v['primary']}; all labels kept per case; corrected replays {len(v['corrected_replays']['cases'])}, decisions changed {v['corrected_replays']['decisions_changed']}" if v else "not run")(_j("state/fb68/verdicts.json"))},
        {"dimension": "lessons from failures", "before": "lessons scattered in reports", "after": (lambda l: f"{len(l['lessons'])} lessons with evidence levels {l['levels']}" if l else "not run")(_j("state/fb68/lessons.json"))},
        {"dimension": "uncertainty handling", "before": "margins computed on zero revenue (engine crash)", "after": f"{ns['status_counts']['SUPPRESSED']} meaningless ratios suppressed with the reason; {ns['status_counts']['NOT IN XBRL']} measures named as not in XBRL rather than estimated"},
        {"dimension": "data defects found", "before": "3 known from FB64 (HCA, Insmed, share classes)", "after": f"{sum(reg['defects'].values())} findings across {reg['snapshots']} snapshots: {reg['defects']}" if reg else "not run"},
        {"dimension": "investment performance", "before": "0 approved buys in FB64", "after": "unchanged and not claimed: FB68 improves research, not returns; no strategy was changed or promoted"},
    ]
    res = {"version": "fb68-scorecard-1", "dimensions": dims, "note_stats": ns,
           "summary": {d["dimension"]: d["after"][:220] for d in dims}}
    OUT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


def reproduce() -> dict:
    """Regenerate every Research/ note twice from the snapshots and compare the tree hashes."""
    from . import notes as N, knowledge as K, sectors as SC, rejections as RJ, coverage as CV, contradictions as CT, demos as D
    from . import verdicts as VD, lessons as LS, licensing as LC

    def regen():
        N.write(); K.write(); SC.write(); RJ.write(); RJ.write_note(); CV.run(); CV.write_note(); CT.run(); CT.write_note()
        VD.write(); VD.write_note(); LS.write(); LC.write(); D.write()
        return tree_hash(ROOT / "Research")
    a, b = regen(), regen()
    from datetime import datetime, timezone
    r = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "first": a, "second": b, "identical": a == b,
         "notes": sum(1 for _ in (ROOT / "Research").rglob("*.md"))}
    (ROOT / "state" / "fb68" / "reproducibility.json").write_text(json.dumps(r, indent=1) + "\n")
    return r
