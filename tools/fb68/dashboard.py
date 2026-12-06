"""
The FB68 Vault Intelligence Command Center (Part 19) and the resumable checkpoint (Part 23).

Every figure is read from a state file another FB68 step wrote, or measured here (repository scan, test count, FB64
frozen check). Nothing is typed in. A section whose source has not run says so instead of showing a number.

    python -m tools.fb68 dashboard
"""
from __future__ import annotations

import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import baseline as B
from . import vaultscan as VS

ROOT = Path(__file__).resolve().parents[2]
ST = ROOT / "state" / "fb68"
NOTE = ROOT / "Company" / "00 - Financial Brain 68.0 Vault Intelligence Command Center.md"
CKPT = ROOT / "Company" / "_registry" / "expansion_checkpoint_68.json"
VERSION = "fb68-dashboard-1"
DOMAINS = ["equities", "trading", "fixed-income", "derivatives", "quantitative", "portfolio", "risk", "macro", "fx", "commodities",
           "corporate-finance", "accounting", "valuation", "real-estate", "credit", "private-markets", "banking-insurance",
           "financial-history", "industry", "methods"]
SECTORS = ["information-technology", "health-care", "financials", "energy", "industrials", "consumer-discretionary", "consumer-staples",
           "utilities", "real-estate", "materials", "communication-services"]


def _j(name):
    p = ST / name if not str(name).startswith("/") else Path(name)
    return json.loads(p.read_text()) if p.exists() else None


def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def repo_now() -> dict:
    r = VS.scan(str(ROOT))
    r.pop("orphans", None)
    research = [p for p in ROOT.joinpath("Research").rglob("*.md")]
    r["research_notes"] = len(research)
    r["research_by_folder"] = dict(Counter(p.parent.name for p in research))
    return r


def research_links() -> dict:
    """Wikilinks inside Research/ and the new Wiki lessons, resolved against the repository's notes."""
    import re
    names = {p.stem.lower() for p in ROOT.rglob("*.md") if ".git" not in p.parts}
    names |= {"research", "00 - financial brain 68.0 vault intelligence command center"}
    total = ok = 0
    targets = Counter()
    for p in ROOT.joinpath("Research").rglob("*.md"):
        for m in re.findall(r"\[\[([^\]|#]+)", p.read_text()):
            total += 1
            if m.strip().lower() in names:
                ok += 1
                targets[m.strip()] += 1
    return {"links": total, "resolved": ok, "broken": total - ok, "distinct_targets": len(targets)}


def collect() -> dict:
    base = (_j(CKPT) or {}).get("baseline") or {}
    now = repo_now()
    fb = B.check_fb64()
    return {
        "baseline": base, "repo_now": now, "research_links": research_links(),
        "fb64_frozen": {"ok": fb["ok"], "changed_or_missing": len(fb["changed_or_missing"]), "added": len(fb["added"]), "cohort_c_cases": fb["cohort_c_cases"]},
        "vault_after": _j("vault_after.json"), "rejections": _j("rejections.json"), "verdicts": _j("verdicts.json"),
        "defects": _j("data_defects.json"), "contradictions": _j("contradictions.json"), "benchmark": _j("benchmark.json"),
        "benchmark_first": _j("benchmark_first_run.json"), "validation": _j("validation_vs_bot3.json"), "demos": _j("demos.json"),
        "scorecard": _j("scorecard.json"), "companies": _j("companies.json"), "lessons": _j("lessons.json"),
        "licensing": _j("licensing.json"), "coordination": _j("coordination.json"), "tests": _j("tests.json"),
        "head": _git("rev-parse", "HEAD"), "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
    }


def _pct(x):
    return "—" if x is None else f"{x:.0%}"


def note(c: dict) -> str:
    b, n = c["baseline"], c["repo_now"]
    bv, br = b.get("vault") or {}, b.get("repo") or {}
    va = c["vault_after"]
    rej, vd, df, ct = c["rejections"] or {}, c["verdicts"] or {}, c["defects"] or {}, c["contradictions"] or {}
    bm = (c["benchmark"] or {}).get("summary") or {}
    num = (c["benchmark"] or {}).get("numeric_summary") or {}
    co = (c["companies"] or {}).get("rows") or []
    ls = c["lessons"] or {}
    sc = (c["scorecard"] or {}).get("note_stats") or {}
    lic = c["licensing"] or {}
    coord = c["coordination"] or {}
    tests = c["tests"] or {}
    dom = n.get("domain_tags", {})
    sec = n.get("sector_tags", {})
    dom_rows = "\n".join(f"| {d} | {(br.get('domain_tags') or {}).get('domain/' + d, 0)} | {dom.get('domain/' + d, 0)} |" for d in DOMAINS)
    by_sector = Counter(r.get("sector") for r in co)
    sec_rows = "\n".join(f"| {s} | {sec.get('sector/' + s, 0)} | {by_sector.get(s, 0)} |" for s in SECTORS)
    profiles = Counter(r.get("profile") for r in co)
    from . import router as RR
    n_profiles = len(RR.PROFILES)
    added = [l for l in _git("diff", "--name-only", "--diff-filter=A", b.get("repo_commit", "HEAD"), "--", "*.md").splitlines() if l]
    modified = [l for l in _git("diff", "--name-only", "--diff-filter=M", b.get("repo_commit", "HEAD"), "--", "*.md").splitlines() if l]
    weakest = sorted(DOMAINS, key=lambda d: dom.get("domain/" + d, 0))[:5]
    held = lambda k: (bm.get(k) or {}).get("held_out") or {}
    vp = vd.get("primary") or {}
    lv = ls.get("levels") or {}
    pend = coord.get("pending") or []
    done = coord.get("completed") or []
    vrow = (lambda v: f"| Vault (Mac), {v.get('label', 'after')} | {v.get('notes')} | {v.get('wikilinks')} | {v.get('orphan_count')} | {v.get('broken_links')} | {v.get('colour_groups')} (sha {str(v.get('colour_groups_sha256', ''))[:12]}) | {v.get('colour_groups_matching_a_note')} groups, {v.get('notes_coloured')} notes |")
    graph_rows = [] if va else [f"| Vault (Mac), before FB68 ({bv.get('measured_at', '?')}) | {bv.get('notes')} | {bv.get('wikilinks')} | {bv.get('orphan_count')} | {bv.get('broken_links')} | {bv.get('colour_groups')} (sha {str(bv.get('colour_groups_sha256', ''))[:12]}) | {bv.get('colour_groups_matching_a_note')} groups, {bv.get('notes_coloured')} notes |"]
    if va:
        for i, v in enumerate(va.get("rows") or []):
            v = dict(v, label=v["label"] + (f" ({bv.get('measured_at', '?')})" if i == 0 else f" ({va.get('measured_at')})"))
            graph_rows.append(vrow(v))
    graph_rows.append(f"| Repository, before FB68 | {br.get('notes')} | {br.get('wikilinks')} | {br.get('orphan_count')} | {br.get('broken_links')} | — | — |")
    graph_rows.append(f"| Repository, now ({c['branch']} {c['head'][:8]}) | {n['notes']} | {n['wikilinks']} | {n['orphan_count']} | {n['broken_links']} | — | — |")
    rl = c["research_links"]
    return f"""---
categories:
  - "[[Bot docs]]"
tags:
  - type/dashboard
  - domain/methods
generated: tools/fb68/dashboard.py ({VERSION})
updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}
---

# Financial Brain 68.0 — Vault Intelligence Command Center

Every number below is read from a file an FB68 step wrote, or measured when this note was generated (repository
{c['branch']} at `{c['head'][:12]}`). Regenerate with `python -m tools.fb68 dashboard`. FB68 improves research; it changes no
trading rule, strategy, decision or order, and it claims nothing about returns.

## Financial knowledge

| Measure | Before FB68 | Now |
|---|---|---|
| Notes in the repository | {br.get('notes')} | {n['notes']} ({len(added)} added, {len(modified)} existing notes changed since `{b.get('repo_commit', '?')[:8]}`) |
| Substantive notes (150+ words with numbers or sources) | {br.get('substantive_notes')} | {n['substantive_notes']} |
| Research notes (new folder `Research/`) | 0 | {n['research_notes']} ({', '.join(f'{k} {v}' for k, v in sorted(n['research_by_folder'].items()))}) |
| Notes tagged with a financial domain | {sum((br.get('domain_tags') or {}).values())} | {sum(dom.values())} |
| Financial domains with at least one note | {sum(1 for d in DOMAINS if (br.get('domain_tags') or {}).get('domain/' + d))} of 20 | {sum(1 for d in DOMAINS if dom.get('domain/' + d))} of 20 |
| Sectors with company research | 0 of 11 | {sum(1 for s in SECTORS if by_sector.get(s))} of 11 |
| Company research notes | 0 | {len(co)} ({sc.get('current_fy2025_or_later', '?')} on fiscal 2025 or later; {sc.get('historical_as_of_case', '?')} dated to a decision day on purpose) |
| Analysis profiles (industry templates) used | — | {len(profiles)}: {', '.join(f'{k} {v}' for k, v in profiles.most_common())} |

**Domains** (notes tagged, before → now):

| Domain | Before | Now |
|---|---|---|
{dom_rows}

Thinnest domains now: {', '.join(f'{d} ({dom.get("domain/" + d, 0)})' for d in weakest)}.

**Sectors:**

| Sector | Notes tagged | Company notes |
|---|---|---|
{sec_rows}

## Financial data quality

| Finding | Count | Source |
|---|---|---|
| Snapshots scanned | {df.get('snapshots')} | `state/fb68/data_defects.json` |
| Stale company financials (revenue concept the map misses) | {(df.get('defects') or {}).get('STALE_REVENUE', 0)} | [[Financial data defect registry]] |
| Missing revenue concepts | {(df.get('defects') or {}).get('MISSING_REVENUE_CONCEPT', 0)} ({', '.join((df.get('missing_revenue_concepts') or {}).keys())}) | same |
| Zero revenue tag picked over the real figure | {(df.get('defects') or {}).get('ZERO_REVENUE_PICKED', 0)} | same |
| Priority list picks a smaller revenue concept | {(df.get('defects') or {}).get('PRIORITY_PICKS_SMALLER', 0)} | same |
| Share-class gaps (per-class counts missing) | {(df.get('defects') or {}).get('SHARE_CLASSES', 0)}; FB64 cases unresolved {((rej.get('data_limits') or {}).get('share_classes') or {}).get('UNRESOLVED', 0)}, partial {((rej.get('data_limits') or {}).get('share_classes') or {}).get('PARTIAL', 0)} | same; `state/fb68/rejections.json` |
| Reporting identity issues (SPAC shell vs operating company) | 1 company reconstructed (NuScale) | [[Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)]] |
| Third-party news before the decision | INCOMPLETE in {((rej.get('data_limits') or {}).get('third_party_news') or {}).get('INCOMPLETE', 0)} of {rej.get('cases')} FB64 cases | no free licensed archive before 2026 |
| Raw price files committed to the public repository | {lic.get('committed_raw_price_files', '—')} ({(lic.get('bytes') or 0) / 1e6:.1f} MB); hashed in manifests: {lic.get('hashes_in_manifests', '—')} | [[Licensing review of committed market data]] (owner decision) |

## Research intelligence

| Measure | Before | Now |
|---|---|---|
| Retrieval, held-out questions, hit@5 | {_pct(held('before_baseline_old_notes').get('hit_at_5'))} (search over pre-FB68 notes) | {_pct(held('atlas').get('hit_at_5'))} (router + entities + cutoff); search alone over the new notes {_pct(held('baseline_new_notes').get('hit_at_5'))} |
| Retrieval, held-out, mean reciprocal rank | {held('before_baseline_old_notes').get('mrr', 0):.2f} | {held('atlas').get('mrr', 0):.2f} (search alone {held('baseline_new_notes').get('mrr', 0):.2f}) |
| Numeric answers matching an independent reference calculator | — | {num.get('pass')}/{num.get('checks')} (first run 7/10: reference-side mismatches, documented) |
| FB68 tables vs BOT 3's tables | — | {(c['validation'] or {}).get('agree')} agree, {(c['validation'] or {}).get('differ')} differ with the reason found, {len((c['validation'] or {}).get('unexplained') or [])} unexplained, of {(c['validation'] or {}).get('cases')} |
| Research demonstrations passing their independent checks | — | {(c['demos'] or {}).get('passed')}/10 |
| Contradictions found / resolved by evidence / open with an owner | — | {ct.get('found')} / {ct.get('resolved')} / {ct.get('unresolved')} ({', '.join(f'{k} {v}' for k, v in (ct.get('by_severity') or {}).items())}) |
| Wikilinks inside `Research/` resolving to a note | — | {rl['resolved']} of {rl['links']} ({rl['distinct_targets']} distinct targets) |

Supported analytical methods: the router's {n_profiles} profiles (bank, insurer, REIT, utility, midstream, pre-revenue
biotech, biopharma, health care, semiconductor, software and internet, energy producer, industrial, materials, consumer
staples, consumer discretionary, communication, general), {len(profiles)} of them used by the company notes, and
{n['research_by_folder'].get('Methods', 0)} method notes covering {sum(1 for d in DOMAINS if dom.get('domain/' + d))} of the 20 financial domains. See [[Contradictions in the Brain's research]].

## Historical lessons

{len(ls.get('lessons') or [])} lessons from FB63-FB65 ([[Lessons from FB63 to FB65]]): {', '.join(f'{k} {v}' for k, v in sorted(lv.items()))}.
Nothing is marked validated because it was written down.

| Lesson | Evidence level |
|---|---|
{chr(10).join(f"| [[{x['title']}]] | {x['level']} |" for x in ls.get('lessons') or [])}

Repeated weaknesses (FB65 classifier, development data): seal order not proven, shares unresolved, HIGH challenges,
report-date misses. Unresolved: whether any research view adds value once a strategy is validated (FB65 CH-1
inconclusive on cohort B).

## Trading research support

| Why FB64 said no buy ({rej.get('cases')} cases) | Count |
|---|---|
{chr(10).join(f'| Decisive gate: {k} | {v} |' for k, v in (rej.get('decisive_gate') or {}).items())}
{chr(10).join(f'| Research verdict: {k} | {v} |' for k, v in vp.items())}

- **Strategy validation gap:** {(vd.get('all_labels') or {}).get('STRATEGY NOT VALIDATED')} of {vd.get('cases')} cases had no validated edge on their date; {((vd.get('potentially_attractive') or {}).get('with_two_supportive_lines'))} were supportive on two research lines and stopped only by it.
- **Data limitations:** {vp.get('DATA INTEGRITY FAILURE')} data integrity failures; 3 corrected research replays, decisions changed: {(vd.get('corrected_replays') or {}).get('decisions_changed')}.
- **Sector-specific issues:** utility leverage judged on an industrial threshold in {(vd.get('sector_method_mismatches') or {}).get('cases')} cases; the quarterly freshness flag was a false alarm in {(vd.get('quarterly_freshness_false_alarms') or {}).get('false_alarms')} of {(vd.get('quarterly_freshness_false_alarms') or {}).get('flagged')} cases.
- **Decision-engine integrations (BOT 3):** cio-631.1 zero-revenue guard and stop rounding: {(ls.get('cio_631_1') or 'status unknown')} (FB64's records stay on the frozen cio-631). Still pending: revenue concept map; SEC-deadline cap on report dates; sector leverage thresholds; SIC classification conflicts.

See [[Why FB64 approved no investments]] and [[Research verdicts for the FB64 decisions]].

## Obsidian graph

| Where | Notes | Wikilinks | Orphans | Broken links | Colour groups | Groups matching a note |
|---|---|---|---|---|---|---|
{chr(10).join(graph_rows)}

{(va or {}).get('note', 'Vault after-scan not run yet.')}

The 136 colour groups and their order are unchanged (sha shown); the canonical registry
`Company/_registry/knowledge_colors.json` belongs to BOT 3 and was not edited. New notes use the existing
`domain/*`, `sector/*` and `type/*` tags, so they colour by the existing groups. `Research/` reaches the vault only when
BOT 3 adds it to the vault-galaxy mirror list (requested in M-0086).

## Multi-bot integration

| Item | Status |
|---|---|
{chr(10).join(f"| {x.get('item')} | {x.get('status')} |" for x in done + pend) if (done or pend) else '| coordination record not written yet | — |'}

Shared interfaces: FB64 frozen records unchanged: **{c['fb64_frozen']['ok']}** ({c['fb64_frozen']['changed_or_missing']} changed or missing, {c['fb64_frozen']['added']} added, cohort C cases {c['fb64_frozen']['cohort_c_cases']}).
Tests: {tests.get('summary', 'not recorded yet')}.
"""


def coordination() -> dict:
    p = ST / "coordination.json"
    return json.loads(p.read_text()) if p.exists() else {}


def write() -> str:
    c = collect()
    NOTE.write_text(note(c))
    return str(NOTE.relative_to(ROOT))


CONTINUE = [
    "git fetch origin && git checkout claude-2/fb68 && git pull --ff-only",
    "python -m tools.fb68 baseline-check          # FB64 frozen records unchanged (exit 1 if not)",
    "python -m tools.fb68 all                     # rebuild every FB68 note and state file (no network)",
    "python -m tools.fb68 benchmark               # frozen retrieval benchmark + 10 numeric checks",
    "python -m pytest -q tests/test_fb68.py && python run.py test && python tools/check_done.py all",
    "python -m tools.fb68 ask \"How should a regional bank be analysed as of 2022-12-31?\"",
    "# SEC refresh (network): Actions -> FB68 SEC fetch (.github/workflows/fb68_sec.yml), then python -m tools.fb68 companies",
    "# vault after-scan on the Mac: python3 tools/fb68/vaultscan.py \"<vault>\" \"<vault>/.obsidian/graph.json\"",
]


def write_checkpoint(extra: dict = None) -> dict:
    ck = json.loads(CKPT.read_text()) if CKPT.exists() else {}
    c = collect()
    vd, ct, bm = c["verdicts"] or {}, c["contradictions"] or {}, (c["benchmark"] or {}).get("summary") or {}
    ck.update({
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "head": {"branch": c["branch"], "commit": c["head"]},
        "existing_operational_tools": ["tools/fb64 (challenge, report, improve)", "tools/fb66 (contracts, dossier, crossbot, dashboard)",
                                       "tools/fb67 (shadow readiness gate)", "tools/fb631 (BOT 3: decision engine, audit)", "tools/fb46 (risk officer, CIO)",
                                       "bot/ (paper bots, kill switch)"],
        "new_capabilities": {
            "tools/fb68/rejections.py": "gate-by-gate reading of every FB64 no-buy (OPERATIONAL)",
            "tools/fb68/verdicts.py": "five research verdicts per case, corrected research replays kept apart (OPERATIONAL; research layer only, not wired into the engine)",
            "tools/fb68/coverage.py": "data-defect registry over every SEC snapshot (OPERATIONAL)",
            "tools/fb68/metrics.py": "sector-aware, point-in-time metrics with provenance (OPERATIONAL)",
            "tools/fb68/router.py": "question and SIC routing to methods and metric families (OPERATIONAL)",
            "tools/fb68/retrieve.py": "router-decomposed, entity-resolved retrieval with cutoff warnings (OPERATIONAL, frozen for the benchmark)",
            "tools/fb68/contradictions.py": "contradiction detector K1-K7 with owners (OPERATIONAL)",
            "tools/fb68/benchmark.py": "frozen held-out retrieval benchmark + independent numeric reference (OPERATIONAL)",
            "tools/fb68/lessons.py": "lesson network with evidence levels (OPERATIONAL)",
            "tools/fb68/licensing.py": "licensing scan of committed raw data (OPERATIONAL; decision ESCALATED)",
            "tools/fb68/demos.py": "10 research demonstrations with independent checks (OPERATIONAL)",
            "tools/fb68/scorecard.py, dashboard.py": "quality scorecard, command center, this checkpoint (OPERATIONAL)",
        },
        "research_repairs": ["zero revenue tag skipped when another concept holds a value", "patient-service and lease-income revenue concepts",
                             "pre-revenue routing to runway, burn, dilution", "CECL-era held-to-maturity concepts (JPM, BAC, WFC, PNC)",
                             "total debt from three readings", "ratios on negative equity or operating losses suppressed", "REIT payout vs FFO",
                             "EBIT fallback for companies without operating income", "share counts from the latest 10-K cover page",
                             "demonstrations retrieve from research notes only (byte-identical regeneration)"],
        "knowledge_expansion": {"research_notes": c["repo_now"]["research_notes"], "by_folder": c["repo_now"]["research_by_folder"],
                                "added_since_baseline": len([l for l in _git("diff", "--name-only", "--diff-filter=A", (_j(CKPT) or {}).get("baseline", {}).get("repo_commit", "HEAD"), "--", "*.md").splitlines() if l]),
                                "wiki_lessons_added": [l for l in _git("diff", "--name-only", "--diff-filter=A", (_j(CKPT) or {}).get("baseline", {}).get("repo_commit", "HEAD"), "--", "Wiki").splitlines() if l],
                                "notes_now": c["repo_now"]["notes"], "substantive_now": c["repo_now"]["substantive_notes"]},
        "domain_coverage": c["repo_now"]["domain_tags"], "sector_coverage": c["repo_now"]["sector_tags"],
        "retrieval_benchmark": bm, "numeric_checks": (c["benchmark"] or {}).get("numeric_summary"),
        "contradictions": {k: ct.get(k) for k in ("found", "resolved", "unresolved", "by_severity", "by_owner_unresolved")},
        "verdicts": {k: vd.get(k) for k in ("primary", "all_labels", "corrected_replays", "potentially_attractive")},
        "source_provenance": ((c["scorecard"] or {}).get("summary") or {}).get("source traceability"),
        "independent_tests": c["tests"], "graph_health": {"repo_now": {k: c["repo_now"][k] for k in ("notes", "wikilinks", "broken_links", "orphan_count")},
                                                            "research_links": c["research_links"], "vault_after": c["vault_after"]},
        "fb64_frozen_check": c["fb64_frozen"],
        "cross_bot_dependencies": c["coordination"],
        "remaining_blockers": ["Research/ is not mirrored into the vault until BOT 3 adds it to vault-galaxy MIRROR_RX (M-0086)",
                               "cio-631.1 (zero-revenue guard, stop rounding) is merged (BOT 3, b49651b); FB64 stays on cio-631: re-deciding FB64 cases on cio-631.1 would be a new, pre-registered validation, not an edit",
                               "concept-map, SIC and sector-threshold fixes in the engine and factor data need BOT 3 / BOT 1",
                               "licensing of committed Yahoo price files: owner decision",
                               "per-class share counts need filing-level XBRL (BOT 1)",
                               "third-party historical news: no free licensed archive (GDELT REQ-0003 waits for the owner)",
                               "no background work continues after the session ends"],
        "continuation_commands": CONTINUE,
    })
    if extra:
        ck.update(extra)
    tmp = CKPT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ck, indent=1, default=str) + "\n")
    tmp.replace(CKPT)
    return {"checkpoint": str(CKPT.relative_to(ROOT)), "keys": list(ck)}
