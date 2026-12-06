"""
memory.py - source-level failure memory (Phase 12): one record per verified engineering failure of the data layer,
with its root cause, the components it touched, the evidence, the repair, the regression tests, what remains, where it
came from, and the ONE evergreen note that teaches it (an existing note is linked, never duplicated).

  python -m tools.fb691 memory     -> state/fb691/failure_memory.json
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "state" / "fb691" / "failure_memory.json"


def _j(p):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else {}


def lessons() -> list:
    reg, chk, q = _j("state/fb691/registry.json"), _j("state/fb691/checks.json"), _j("state/fb691/quality.json")
    d = [e for e in reg.get("entries", []) if e.get("supported_defect")]
    tr = (chk.get("truncation") or {}).get("months") or {}
    ident = sum(1 for m in tr.values() for v in m.values() if v.get("identical"))
    runs = sum(len(m) for m in tr.values())
    return [
        {"issue": "SPAC predecessor contamination",
         "root_cause": "FB40 keeps the first filed annual value per SEC filer; a company listed through a SPAC keeps the shell's filer "
                       "number, so the first filed values of pre-merger years are the shell's",
         "components": ["tools/factor_data.py (frozen FB40 v1)", "state/fb40_factors.json", "BOT 3 tools/fb631 (repaired in 63.1)", "BOT 2 research dossiers"],
         "evidence": f"{len(d)} companies whose shell values or trading FB40 read (state/fb691/registry.json); NuScale FY2021 net income "
                     "+3,202,748 (shell 10-K 0001104659-22-032501) against -102,493,000 (NuScale's 10-K 0001822966-23-000059)",
         "repair": "tools/fb691/classify.py classes from EDGAR evidence; FB40 rebuilt as state/fb40_factors_v2.json",
         "tests": ["tests/test_fb691.py TestClassify", "TestNuScale", "TestBuild.test_the_post_closing_shell_10k_is_shell"],
         "limitations": "a shell's status before its 8-K 5.06 is dated from that 8-K when no SPAC name or SIC code showed it",
         "provenance": "SEC EDGAR companyfacts + submissions (bulk archives and data.sec.gov), 6 Dec 2026",
         "note": "First-filed early years of a SPAC successor belong to the shell"},
        {"issue": "Presenter dated by acceptance time instead of report period",
         "root_cause": "a report describes the registrant as of its period end; a shell's 10-Q or 10-K accepted after the closing is "
                       "still the shell's report, which an acceptance-time rule attributes to the operating company",
         "components": ["BOT 3 tools/fb631/continuity.value_class (pinned by FB631/FB64 protocols)", "tools/fb691/classify.filing_class"],
         "evidence": "Enovix (ENVX): its SPAC's 10-Q for 30 Jun 2021 was accepted 13 Aug 2021, after the 13 Jul closing; it reports the "
                     "SPAC's 25,900,057 shares and net income -169,492,004 for the half year, both usable under the acceptance-time rule "
                     "(data/fb631/cases/FB631-2023-09-29-S4 snapshot)",
         "repair": "FB69.1 dates the presenter by EDGAR reportDate; handed to BOT 3 (owner of continuity.py)",
         "tests": ["tests/test_fb691.py TestClassify.test_report_period_not_filing_date_decides", "demo 5 (state/fb691/demos.json)"],
         "limitations": "BOT 3's pinned code keeps its rule until BOT 3 versions a new one",
         "provenance": "BOT 3's frozen FB63.1 case snapshots (EDGAR), 6 Dec 2026",
         "note": "A report describes the company on its period end, not on its filing date"},
        {"issue": "A shell's trading under the successor's ticker",
         "root_cause": "the broker maps the successor's ticker back over the shell's months; FB40 matched those months to the operating "
                       "filer, so ~$10 shell trading entered the universe and the 12-month volatility F3 ranks on",
         "components": ["tools/factor_data.build (universe, vol12, dollar volume)"],
         "evidence": f"{sum(len(e['universe_months_on_shell_trading']) for e in d)} universe stock-months on shell trading and "
                     f"{sum(len(e['months_with_volatility_from_shell_trading']) for e in d)} with volatility reaching into it",
         "repair": "a former shell's own trading starts the month after the closing month (3 own months to enter, 12 own returns for volatility)",
         "tests": ["tests/test_fb691.py TestBuild.test_shell_is_out_of_the_universe_and_its_trading_out_of_volatility"],
         "limitations": "a de-SPAC that registered a new filer is handled only through its first revenue and asset facts",
         "provenance": "Alpaca monthly bars (licensed, in the run only) and EDGAR closing dates",
         "note": "A shell's trading under its successor's ticker is not the successor's history"},
        {"issue": "All-time status used as a point-in-time fact",
         "root_cause": "FB40's universe asked whether a filer EVER reported revenue and assets; FB69.1's first shortcut (an IPO prospectus "
                       "plus revenue facts that existed later) repeated the error",
         "components": ["tools/factor_data.operating", "tools/fb691/facts.derive (before amendment 4)"],
         "evidence": f"the truncation test of run 47665720917: 35 of 1,000 June-2018 universe members differed between the full run and the "
                     f"run on data cut at the cutoff; after amendment 4: {ident} of {runs} month-variant runs identical",
         "repair": "operating status needs revenue and total-assets facts public before the formation date (amendment 4)",
         "tests": ["tests/test_fb691.py TestBuild.test_an_ipo_prospectus_does_not_make_a_known_operating_company", "TestBuild.test_truncated_data_gives_the_same_selection"],
         "limitations": "the candidate list itself is FB40's matched set (filers that reported revenue at some time); under the point-in-time rule this adds no look-ahead",
         "provenance": "state/fb691/checks.json (truncation)",
         "note": "Asking whether a company ever reported revenue looks into the future"},
        {"issue": "Stale SEC reporting concepts",
         "root_cause": "revenue read through a fixed concept list; a company that moves its revenue to an unlisted concept seems to stop reporting",
         "components": ["tools/factor_data.FLOW (frozen)", "BOT 3 tools/fb631/pitfund.LABELS (same list)"],
         "evidence": f"{(q.get('A_stale_concepts') or {}).get('counts')} (state/fb691/quality.json); HCA 2015-16 (FB64 cohort A)",
         "repair": "a concept outside the map is used only when equal to the mapped revenue in a year both report, from the day that evidence was public (v2.1)",
         "tests": ["tests/test_fb691.py TestBuild.test_stale_concept_used_only_when_verified_and_only_from_the_evidence"],
         "limitations": "a concept never reported beside the old one stays unverified and unused",
         "provenance": "SEC companyfacts", "note": "A revenue concept the shared map does not know makes the latest year look years old"},
        {"issue": "Duplicate corporate-action messages",
         "root_cause": "the provider reported one conversion twice: a stock merger into a new CUSIP and a split of the old CUSIP into it, same day",
         "components": ["bot/reality/secmaster.py"],
         "evidence": "Sirius XM, 10 Sep 2024; 5 such duplicates among 2023-2026 records (state/reality/secmaster_reorg_validation.json)",
         "repair": "the split is dropped when a merger of the same old CUSIP happens that day; the reason is kept",
         "tests": ["tests/test_reality_fresh.py"], "limitations": "only the duplicate shape seen so far is recognised",
         "provenance": "Alpaca corporate actions API, 6 Dec 2026", "note": "A merger and a split can be the same conversion reported twice"},
        {"issue": "Provider API schema differences",
         "root_cause": "the live payload's field names differed from the provider's documentation",
         "components": ["bot/reality/treasury.py (LIVE_NAMES, normalize)"],
         "evidence": "TreasuryDirect auction records, 6 Dec 2026 (state/reality/treasury_auctions.json)",
         "repair": "live names mapped to the documented ones; records without a date skipped and counted",
         "tests": ["tests/test_reality_fresh.py TestTreasury"], "limitations": "a future rename would again need a mapping",
         "provenance": "TreasuryDirect (owner's GRANT-0001)", "note": "A data feed's live payload can differ from its documentation"},
        {"issue": "Missing share-class conversion ratios",
         "root_cause": "a conversion can only be applied with its ratio (new per old) and, for several legs, the cost split",
         "components": ["bot/reality/secmaster.py", "bot/reality/ledger.py"],
         "evidence": "1,227 conversions checked 2023-2026, none without a ratio (state/reality/secmaster_reorg_validation.json); the Liberty "
                     "SiriusXM tracking stocks converted at 0.8375 in one grouped event",
         "repair": "ratios come from the provider's rates; a grouped reorganization is converted once",
         "tests": ["tests/test_reality_fresh.py"],
         "limitations": "a record without a ratio raises an error instead of a labelled refusal (none seen)",
         "provenance": "Alpaca corporate actions API", "note": "A merger and a split can be the same conversion reported twice"},
        {"issue": "False price-jump warnings",
         "root_cause": "a large one-day move was treated as a data error although a second source confirmed it",
         "components": ["tools/fb46/dataq.py", "BOT 3 risk review (M-0078: SMR +40.0% on 16 Oct 2024)"],
         "evidence": "FB46 data quality and the FB66 cross-bot run (M-0078)", "repair": "a move confirmed by a second source is news",
         "tests": ["tests/test_fb46.py"], "limitations": "needs a second source for the date",
         "provenance": "FB46, FB66", "note": "A big one-day move confirmed by a second source is news, not a data error"},
        {"issue": "Historical consensus published after earnings",
         "root_cause": "an estimate quoted in a results article is the pre-release consensus, but the system could only read it after the release",
         "components": ["bot/reality/consensus.py"],
         "evidence": "of 5 consensus estimates found in the feed's archive, 1 was published before its release, 4 after (state/reality/consensus_summary.json)",
         "repair": "each estimate carries point_in_time.usable_before_the_release; post-release ones only measure the surprise",
         "tests": ["tests/test_reality_fresh.py TestConsensus"], "limitations": "the archive starts April-May 2026",
         "provenance": "Alpaca news API (Fiscal.ai items), 6 Dec 2026", "note": "An estimate quoted after the release is not what the market knew before it"},
        {"issue": "Incorrect event availability assumptions",
         "root_cause": "dates without times made a 10-K accepted after the close count as known that day; a filing date was used where the acceptance time decides",
         "components": ["bot/reality/pit.py (acceptance times, UTC)", "BOT 3 tools/fb631 (63.1 repair)"],
         "evidence": "FB63.1 investigation of the 25% filter; EDGAR acceptance clock checked as UTC (6 of 6 filings)",
         "repair": "values are known from their EDGAR acceptance time; FB40 counts a value from the day after its filing date (cutoff = month end - 1 day)",
         "tests": ["tests/test_reality.py", "tests/test_fb631.py"], "limitations": "FB40 works in whole days",
         "provenance": "EDGAR", "note": "A backtest must use the numbers as first filed"},
        {"issue": "One share class reported as the company's share count",
         "root_cause": "companyfacts keeps facts without dimensions; a multi-class company's cover count is often one class",
         "components": ["tools/factor_data.shares_at (frozen)", "market value in FB40's value inputs"],
         "evidence": f"{(q.get('C_share_counts') or {}).get('counts')} (state/fb691/quality.json)",
         "repair": "a count outside 0.5-2x the latest diluted average filed no later is not used (v2.1); none is estimated",
         "tests": ["tests/test_fb691.py TestBuild.test_partial_share_count_is_dropped_not_estimated"],
         "limitations": "class-level counts need the filings' own XBRL dimensions (not in companyfacts)",
         "provenance": "SEC companyfacts", "note": "A share count far below the diluted average is often one class of several"},
    ]


def cmd_memory():
    out = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "fields": ["issue", "root_cause", "components",
           "evidence", "repair", "tests", "limitations", "provenance", "note"], "lessons": lessons()}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    missing = [x["note"] for x in out["lessons"] if not (ROOT / "Wiki" / f"{x['note']}.md").exists()]
    print(f"{len(out['lessons'])} lessons; notes missing: {missing}")
