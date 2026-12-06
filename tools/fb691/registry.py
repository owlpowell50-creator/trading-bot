"""
registry.py - the FB69.1 experiment registry (hash-chained, state/fb691/registry.jsonl): the correction rule, the
evaluation plan and the verification sample are recorded BEFORE any corrected FB40 result exists, so that the repair
cannot be tuned to the returns it produces. Every later code change is an amendment with its reason; nothing is
rewritten.
"""
from __future__ import annotations

from pathlib import Path

from tools.fb691 import CLASS_VERSION, VERSION

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "state" / "fb691" / "registry.jsonl"

RULE = {
    "defect": "FB40 (tools/factor_data.py) keeps the first filed annual value of each fiscal year per SEC filer. A company "
              "listed through a SPAC keeps the shell's filer number, so the first filed values of the pre-merger years are the "
              "shell's, and the shell's months of trading under the successor's ticker entered the universe and the volatility "
              "inputs; the universe's 'operating filer' test also looked at all years at once.",
    "classes": {"shell": "value in a report whose period ended before the closing (8-K 5.06 report date; else the EDGAR rename "
                         "date of a SPAC name, weaker); a report showing operating revenue before a shell-status change is "
                         "'unresolved' instead",
                "accounting predecessor": "value for a period before the closing in a report whose period ended on or after it",
                "post-merger": "value for a period ending on or after the closing in such a report; also a cover share count "
                               "dated after the closing",
                "valid continuous": "a filer with no 8-K 5.06, no SPAC name, not SIC 6770",
                "unresolved": "presenter cannot be established (no report date, or revenue before a shell-status change); never used"},
    "v2-spac": "first filed value per fiscal year among the usable classes only; the filer counts only after its combination "
               "was public; its own trading starts the month after the closing month (3 own months before it can enter the "
               "universe, 12 own returns before it has a volatility); a never-combined shell is excluded",
    "v2": "v2-spac plus: revenue and total-assets facts (any report) or an IPO prospectus (424B1/424B4) public before the "
          "formation cutoff; trading before that date is not the filer's for a filer with no closing to date it; a delisted "
          "ticker needs a filing in the ~15 months before the cutoff as known then",
    "v2.1": "v2 plus: revenue from a concept outside the map only when it equals the mapped revenue in a year both report, "
            "from the day that evidence was public; cover / balance-sheet share counts outside 0.5-2x the latest diluted "
            "average filed no later are not used",
    "unchanged": "every FB40-PROTOCOL-A1 rule: universe size and price floor, composites, top 20%, equal weight, monthly, "
                 "20 bp per unit of turnover, January 2017 - November 2026",
}
EVALUATION_PLAN = {
    "primary_variant": "v2",
    "statistics": "the same as tools/fb40_factors.py: Sharpe above T-bills, CAGR, maximum drawdown, deflated Sharpe with "
                  "N = 40, worst calendar year, checks E1-E5 against the S&P 500 fund over the same months",
    "look": "one registered holdout look at fb40_factors@2026-11 for the corrected tracks (v2-spac, v2, v2.1 together); "
            "results are reported whatever they are; no correction rule changes after this look except a documented bug fix",
    "not_allowed": "choosing among variants by their returns; changing classes, thresholds or windows after seeing returns",
}
VERIFICATION_PLAN = {
    "sample": "NuScale (CIK 1822966) plus 11 former shells drawn with random.Random(691) from the registry's supported "
              "defects (sorted by CIK), and 6 filers without shell history drawn the same way from the audited controls",
    "source": "data.sec.gov per-filer APIs (companyfacts, submissions), read by tools/fb691/verify.py, which imports nothing "
              "from tools/fb691 (other than paths) or tools/factor_data.py: expected values are derived by separate code",
    "pass": "every expected first-filed value (original and corrected), closing date and class equals the registry / audit",
}


def register_rule(note: str = "") -> dict:
    from tools.fb46.common import chain_append
    from tools.fb691.pipeline import code_hashes
    return chain_append(REGISTRY, {"kind": "correction_rule_registered", "version": VERSION, "class_version": CLASS_VERSION,
                                   "rule": RULE, "evaluation_plan": EVALUATION_PLAN, "verification_plan": VERIFICATION_PLAN,
                                   "code_sha256": code_hashes(), "corrected_results_seen": False, "note": note})


def amend(what: str, why: str, results_seen: str) -> dict:
    from tools.fb46.common import chain_append
    from tools.fb691.pipeline import code_hashes
    return chain_append(REGISTRY, {"kind": "amendment", "what": what, "why": why, "results_seen_before": results_seen,
                                   "code_sha256": code_hashes()})


def record(kind: str, body: dict) -> dict:
    from tools.fb46.common import chain_append
    return chain_append(REGISTRY, {"kind": kind, **body})


def entries() -> list:
    from tools.fb46.common import chain_read
    return chain_read(REGISTRY) if REGISTRY.exists() else []


def check() -> dict:
    """The chain is intact; the code now running is the registered code or a registered amendment's."""
    from tools.fb46.common import chain_verify
    from tools.fb691.pipeline import code_hashes
    ok, why = chain_verify(REGISTRY) if REGISTRY.exists() else (False, "no registry")
    rows = entries()
    hashes = [e["body"]["code_sha256"] for e in rows if "code_sha256" in e["body"]]
    cur = code_hashes()
    changed = sorted(f for f, h in cur.items() if not hashes or hashes[-1].get(f) != h)
    reg = [e for e in rows if e["body"].get("kind") == "correction_rule_registered"]
    return {"chain": why, "chain_ok": ok, "registered": bool(reg), "registered_at": reg[0]["recorded_at"] if reg else None,
            "entries": len(rows), "code_matches_last_registration": not changed, "changed_since": changed,
            "frozen_factor_data_untouched": cur.get("tools/factor_data.py") == "a08061fed8b70f850a4b0e3184caef2d2e1bffa775f1d7de4cfc21e4df83b158"}
