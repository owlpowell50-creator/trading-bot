"""
handoff.py - the Git-based handoff of the repaired financial data to BOT 2 and BOT 3 (Phase 10).

The three chats cannot call each other; they share the repo and the vault's Company/_coordination folder. This writes
the data contract FD-691 (state/fb691/handoff.json): which files hold the repaired data, what each field means, the
availability rules, the standard-library functions other bots can call, regression fixtures and reproducible commands,
plus the items each bot asked for. Nothing in another bot's files is changed: findings go out as coordination messages.

  python -m tools.fb691 handoff
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb691"
OUT = STATE / "handoff.json"


def _j(p, d=None):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else d


def fb68_notes_to_check(registry: dict) -> list:
    """BOT 2's FB68 company notes about former shells: the years up to the closing year must come from the registrant's
    own presentation (accounting predecessor) or stay blank; the generator is BOT 2's, so this is a list to check."""
    former = {e["cik"]: e for e in registry.get("entries", [])}
    out = []
    for p in sorted((ROOT / "Research" / "Companies").glob("*.md")):
        head = p.read_text()[:800]
        m = re.search(r"^cik: (\d+)", head, re.M)
        if not m or int(m.group(1)) not in former:
            continue
        e = former[int(m.group(1))]
        asof = re.search(r"^as_of: (\S+)", head, re.M)
        out.append({"note": str(p.relative_to(ROOT)), "cik": e["cik"], "company": e["company"], "closing": e["merger_date"],
                    "note_as_of": asof.group(1) if asof else None,
                    "check": f"fiscal years ending before {e['merger_date']} must come from a report whose period ended on or after "
                             f"the closing (accounting predecessor) or stay blank; years only the shell reported: "
                             f"{[r['fiscal_year_end'] for r in e['correct_source_records'] if r['status'].startswith('UNRESOLVED')] or 'none read by FB40'}"})
    return out


def shell_reports_after_closing(sec_filers: dict = None, registry: dict = None) -> list:
    """Former shells whose own reports (period before the closing) were accepted AFTER the combination was public: the
    cases an acceptance-time rule (BOT 3's tools/fb631/continuity.value_class) attributes to the operating company."""
    out = []
    for e in (registry or {}).get("entries", []):
        for r in e.get("original_source_records") or []:
            if r.get("class") == "shell" and e.get("merger_public") and (r.get("filed") or "") > e["merger_public"][:10]:
                out.append({"cik": e["cik"], "company": e["company"], "label": r["label"], "fiscal_year_end": r["fiscal_year_end"],
                            "value": r["value"], "accession": r["accession"], "filed": r["filed"], "closing_public": e["merger_public"]})
    return out


def build() -> dict:
    reg = _j("state/fb691/registry.json", {})
    ver = _j("state/fb691/verification.json", {})
    chk = _j("state/fb691/checks.json", {})
    from tools.fb691 import classify as CL
    late = shell_reports_after_closing(registry=reg)
    notes = fb68_notes_to_check(reg)
    contract = {
        "id": "FD-691", "version": "fb691-1", "class_version": CL.__dict__.get("CLASS_VERSION", "fb691-class-1"),
        "producer": "BOT 1 (claude-1), tools/fb691", "consumers": ["BOT 2 research and retrieval (FB66/FB68)", "BOT 3 decisions and audits (FB63.1/FB64)", "the CIO and the risk officer (FB46)"],
        "files": {
            "state/fb40_factors_v2.json": "repaired FB40 monthly tracks: 'tracks' = v2 (primary), 'variants' = v1f / v2-spac / v2.1; same shape as state/fb40_factors.json (which stays the frozen v1)",
            "state/fb691/registry.json": "affected-company registry: per former shell, canonical identity (CIK, names over time, SIC), closing date and its 8-K accession, reporting and accounting predecessors, the shell values FB40 read (accession, value, filing date, class, months read) and the correct records (registrant's first presentation, or UNRESOLVED), validation status",
            "state/fb691/audit.json.gz": "per stock-month of every former shell plus 25 seeded controls: inputs and composite percentiles in each variant; the SEC records read before and after, each with accession, filing date, class and evidence basis",
            "state/fb691/changes.json": "holdings that entered / left each composite and the universe, month by month, per pair of variants (CIKs), split into own and displaced",
            "state/fb691/quality.json": "stale revenue concepts (verified / unverified / rejected), revenue states (zero / missing / invalid / not applicable), share-count checks, sectors, trust-label counts",
            "state/fb691/verification.json": "the independent re-derivation from data.sec.gov (sample registered before the results)",
            "state/fb691/checks.json": "reproduction of the frozen FB40, parity with factor_data.extract for every SEC filer, SEC data drift, truncation test",
            "state/fb691/demos.json": "the five demonstrations",
        },
        "classes": {"shell": "value in a report whose period ended before the closing: never used for the operating company",
                    "accounting predecessor": "pre-closing period presented in the registrant's own report (period ended on or after the closing): usable from that report's filing",
                    "post-merger": "period ending on or after the closing in the registrant's report; also a cover share count dated after the closing",
                    "valid continuous": "filer with no shell history",
                    "unresolved": "presenter cannot be established (no report date; revenue reported before a shell-status change): never used, never merged"},
        "availability_rules": ["a value is usable at a decision time only if its filing was accepted before it (FB40: filed before the formation cutoff, the month's last day minus one)",
                               "the presenter is dated by the report's PERIOD END (EDGAR reportDate), not by its acceptance time",
                               "a combination is known from the 8-K item 5.06 acceptance (closing = its report date); the EDGAR rename date is weaker evidence",
                               "a former shell's own trading starts the month after the closing month; it enters FB40 after 3 such months, has a volatility after 12 own returns",
                               "a filer is an operating company at a date only if revenue and total-assets facts (any report) or an IPO prospectus were public before it",
                               "a revenue concept outside the map is used only once verified equal to the mapped revenue, from the day that evidence was public",
                               "a share count outside 0.5-2x the latest diluted average filed no later is not used; no count is estimated"],
        "functions": {"tools/fb691/classify.py": "identity(submissions, pages) / combination(ident, at) / filing_class(...) / fact_class(...): standard library, bare Python 3.11",
                      "tools/fb691/trust.py": "label(record, as_of) -> VERIFIED / VERIFIED WITH LIMITATIONS / UNRESOLVED / INVALID / MISSING with components; profile(filer): standard library",
                      "tools/fb691/facts.py": "rawlite(companyfacts, ident) and derive(rawlite, at): v1 / corrected lists with provenance (needs numpy through tools/factor_data)"},
        "fixtures": ["state/reality/pit/CIK0001822966.json - NuScale (real SEC records): FY2021 net income 3,202,748 shell (0001104659-22-032501) vs -102,493,000 registrant (0001822966-23-000059)",
                     "data/fb631/cases/FB631-2023-09-29-S4/snapshot - Enovix (real): its SPAC's 10-Q for 30 Jun 2021 accepted 13 Aug 2021, after the 13 Jul closing (25,900,057 shares = the SPAC's)",
                     "tests/fb691_synth.py - synthetic SPAC with a post-closing shell 10-K, a stale revenue concept, a one-class-of-two share count"],
        "commands": ["python -m unittest tests.test_fb691", "gh workflow run fb691.yml -f stage=all", "python -m tools.fb691 evaluate",
                     "python -m tools.fb691 demo", "python -m tools.fb691 trust CIK [YYYY-MM]", "python tools/check_done.py foundation"],
    }
    bot3 = {"status": "SENT (Git handoff on main + coordination message); acknowledgment pending", "files": list(contract["files"]) + ["tools/fb691/classify.py", "tools/fb691/trust.py"],
            "items": {"corrected FB40 factor outputs": "state/fb40_factors_v2.json (frozen v1 untouched)",
                      "point-in-time source contracts": "FD-691 availability rules above; FS-1 records can carry fb691_class without changing tools/fb631/pitfund.table (demo 5: table and sealed decision unchanged)",
                      "SPAC history classifications": "state/fb691/registry.json (all former shells) and audit.json.gz",
                      "regression fixtures": contract["fixtures"],
                      "corrected availability rules": "report period, not acceptance time, dates the presenter: " + f"{len(late)} shell values FB40 read were accepted after their combination was public (an acceptance-time rule would call them the operating company's)",
                      "company identity mappings": "registry canonical_identity (CIK, names with dates, symbols) per former shell",
                      "reproducible validation commands": contract["commands"]},
            "shell_reports_accepted_after_the_combination": late[:60],
            "not_changed": "tools/fb631 (pinned by FB631-PROTOCOL-1 and FB64-PROTOCOL-1), data/fb631, data/fb64: untouched"}
    bot2 = {"status": "SENT (Git handoff on main + coordination message); acknowledgment pending", "files": list(contract["files"]),
            "items": {"corrected company identities": "registry canonical_identity per former shell",
                      "revised financial histories": "registry original vs correct source records; audit records_v1 / records_v2",
                      "source provenance": "every record: accession, filing date, concept, class, evidence basis",
                      "financial concept corrections": "quality.json A (verified equivalents with the date their evidence was public)",
                      "company-specific reporting issues": "registry notes (multiple shell-status changes, rename-date evidence), quality.json C (share counts)",
                      "sector-specific financial limitations": "quality.json D: banks, insurers and REITs have no gross profit, so FB40's F1/F2 leave them unscored; FB40's universe drops filers without a mapped total-revenue concept",
                      "research notes that require correction": notes},
            "not_changed": "tools/fb68, Research/ (generated by BOT 2), the vault: untouched"}
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "contract_file": "state/fb691/handoff.json",
           "contract": contract, "bot2": bot2, "bot3": bot3,
           "evidence": {"verification": ver.get("summary"), "reproduction": chk.get("reproduction")}}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    return out


def cmd_handoff():
    out = build()
    print(json.dumps({"bot2_notes_to_check": len(out["bot2"]["items"]["research notes that require correction"]),
                      "bot3_late_shell_reports": len(out["bot3"]["shell_reports_accepted_after_the_combination"])}))
