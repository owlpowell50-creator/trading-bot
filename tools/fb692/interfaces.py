"""interfaces.py - which consumer reads which financial dataset, under which rule, and whether it names the version
(the downstream contamination and version-adoption matrix), from the repository itself: each row carries the code
line that shows it. Two different questions are kept apart:

  availability  WHEN a value could be known: the filing's acceptance time (or its filing date + 1 day)
  presenter     WHICH company a value describes: the report's period end against the combination's closing
                (FD-691: a 10-Q for a quarter ending before the closing describes the shell, even when filed after)
Using acceptance time for availability is right; using it for the presenter is the inconsistency FB69.1 found."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATASETS = {
    "FB40 v1 (frozen)": {"files": ["state/fb40_factors.json", "data/factor/sec.json.gz", "tools/factor_data.py extract"],
                         "status": "CONTAMINATED for SPAC-derived filers (FB69.1: 37 filers had shell values or shell trading "
                                   "read); frozen as FB64's decision data", "version": "factor_data.py sha a08061fe (frozen)"},
    "FB69.1 v2 / v2.1": {"files": ["state/fb40_factors_v2.json", "data/fb691/sec.json.gz", "state/fb691/registry.json (FD-691)"],
                         "status": "REPAIRED (shell values removed, point-in-time operating status); independently verified "
                                   "18/18 cases", "version": "fb691-class-1, registry state/fb691/registry.jsonl"},
    "FB69.2 v2.2": {"files": ["state/fb692/v22.json", "state/fb692/identity.json"],
                    "status": "NEW (this cycle): v2.1 + verified predecessors; own tests and a separate-code re-check; "
                              "independent review requested, not given", "version": "fb692-1"},
    "SEC warehouse (latest values)": {"files": ["sec-data branch data/sec_fundamentals.jsonl.gz", "tools/sec_fundamentals.py"],
                                      "status": "NOT POINT IN TIME (latest values; F-004): fine for today's research, wrong "
                                                "for any backtest", "version": "rebuilt by its workflow; no version stamp"},
    "PROJECT REALITY point-in-time store": {"files": ["state/reality/pit/", "bot/reality/pit.py"],
                                            "status": "POINT IN TIME by acceptance time (availability); no shell classes",
                                            "version": "frozen as FB64 decision code (bot/reality/pit.py)"},
}

CONSUMERS = [
    # (consumer, owner, file, pattern that shows the read, dataset, rule, names the version?, assessment)
    ("FB40 stock-factor competition", "BOT 1", "tools/fb40_factors.py", r"fb40_factors\.json", "FB40 v1 (frozen)",
     "first-filed, filed before the month", False, "frozen record; corrected look registered by FB69.1 (FB40-FACTORS-FB691@2026-11)"),
    ("FB63 quant decisions", "BOT 3", "tools/fb63/quant.py", r"FD\.SEC_FILE", "FB40 v1 (frozen)",
     "first-filed, filed before the month", False, "frozen decision code: CONTAMINATED for former shells; FB64 records keep it"),
    ("FB63.1 backtests / point-in-time fundamentals", "BOT 3", "tools/fb631/backtest.py", r"FD\.extract", "FB40 v1 (frozen)",
     "first-filed; presenter by acceptance time (continuity.value_class)", False,
     "frozen (FB631-PROTOCOL-1, FB64-PROTOCOL-1): 3 of 655 annual values on 8 SPAC cases differ from FD-691's rule (BOT 3 agreed, M-0095)"),
    ("FB63.1 point-in-time fund data", "BOT 3", "tools/fb631/pitfund.py", r"acceptance", "PROJECT REALITY point-in-time store",
     "availability by acceptance time", False, "frozen; availability rule correct"),
    ("FB66 contracts and research retrieval", "BOT 2", "tools/fb66/research.py", r"acceptance", "PROJECT REALITY point-in-time store",
     "availability by acceptance time", False, "no shell classes: FD-691 sent (M-0094); BOT 2's to adopt"),
    ("FB68 vault metrics and notes", "BOT 2", "tools/fb68/metrics.py", r"fb691", "FB69.1 v2 / v2.1",
     "reads FD-691's affected-company registry", True, "ADOPTED FD-691"),
    ("FB70 discovery scan", "BOT 1", "tools/fb70/panel.py", r"v21", "FB69.1 v2 / v2.1",
     "first-filed, filed before the cutoff; presenter by period end (FD-691)", True,
     "ADOPTED v2.1; version stamp of the input file added by FB69.2 (FB70 amendment 3)"),
    ("FB71 autonomous research", "BOT 2", "tools/fb71/bot1ideas.py", r"state/fb70/handoff\.json", "FB69.1 v2 / v2.1",
     "reads FD-70 (built on v2.1)", True, "ADOPTED via FD-70"),
    ("Opportunity agent fundamentals", "BOT 1", "bot/opportunity/fundamentals.py", r"sec_fundamentals", "SEC warehouse (latest values)",
     "latest values", False, "current-state research only; must not feed a backtest"),
    ("FB46 data quality / CIO", "BOT 3", "tools/fb46/cio.py", r"reality/pit|acceptance", "PROJECT REALITY point-in-time store",
     "availability by acceptance time", False, "availability rule correct"),
]


def evidence(path: str, pattern: str) -> dict:
    p = ROOT / path
    if not p.exists():
        return {"present": False}
    for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
        if re.search(pattern, line):
            return {"present": True, "line": i, "text": line.strip()[:160]}
    return {"present": True, "line": None}


def matrix() -> dict:
    rows = []
    for name, owner, path, pat, ds, rule, versioned, assess in CONSUMERS:
        rows.append({"consumer": name, "owner": owner, "file": path, "evidence": evidence(path, pat), "dataset": ds,
                     "rule": rule, "names_its_data_version": versioned, "assessment": assess})
    presenter = [
        {"interface": "FB69.1 classify (tools/fb691/classify.py)", "presenter_rule": "report period end vs closing (FD-691)", "status": "canonical"},
        {"interface": "FB63.1 continuity.value_class (BOT 3, frozen)", "presenter_rule": "acceptance time vs closing",
         "status": "differs on 3 of 655 values (Enovix Q2 2021 10-Q); frozen, recorded as a known limitation by BOT 3"},
        {"interface": "FB70 (via FB69.1 v2.1)", "presenter_rule": "inherits FD-691", "status": "consistent"},
        {"interface": "FB72 lab (BOT 3, branch)", "presenter_rule": "FD-691 registry, availability = filed before the month's last day minus one",
         "status": "consistent (M-0101)"},
        {"interface": "PROJECT REALITY / FB66", "presenter_rule": "none (no shell classes); availability by acceptance",
         "status": "availability consistent; presenter not modelled"},
    ]
    return {"datasets": DATASETS, "consumers": rows, "presenter_rule": presenter,
            "distinction": "availability (acceptance) and presenter (period end) are different questions; only using acceptance "
                           "for the presenter is inconsistent"}
