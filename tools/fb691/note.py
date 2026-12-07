"""
note.py - the Obsidian note, the checkpoint and the one-screen status of Financial Brain 69.1, generated from
state/fb691/ (never edited by hand).

  python -m tools.fb691 note     -> Company/00 - Financial Brain 69.1 Data Integrity Repair.md
                                    Company/_registry/expansion_checkpoint_69_1.json (phases, results, answers)
  python -m tools.fb691 status
"""
from __future__ import annotations

import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "fb691"
NOTE = ROOT / "Company" / "00 - Financial Brain 69.1 Data Integrity Repair.md"
CHECKPOINT = ROOT / "Company" / "_registry" / "expansion_checkpoint_69_1.json"
FACTORS = ["F1 quality + value + free cash flow", "F2 growth + profitability + resilience", "F3 low volatility"]
WIKI = {"spac": "First-filed early years of a SPAC successor belong to the shell",
        "report": "A report describes the company on its period end, not on its filing date",
        "trading": "A shell's trading under its successor's ticker is not the successor's history",
        "operating": "Asking whether a company ever reported revenue looks into the future",
        "stale": "A revenue concept the shared map does not know makes the latest year look years old",
        "consensus": "An estimate quoted after the release is not what the market knew before it",
        "shares": "A share count far below the diluted average is often one class of several",
        "firstfiled": "A backtest must use the numbers as first filed",
        "merger": "A merger and a split can be the same conversion reported twice",
        "feed": "A data feed's live payload can differ from its documentation",
        "jump": "A big one-day move confirmed by a second source is news, not a data error",
        "ticker": "A ticker is an identity only on a date"}


def _j(name, default=None):
    p = STATE / name
    if not p.exists():
        return default
    if name.endswith(".gz"):
        with gzip.open(p, "rt") as fh:
            return json.load(fh)
    return json.loads(p.read_text())


def _table(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in r) + " |")
    return out


def _pct(x):
    return "—" if x is None else f"{x * 100:+.2f}%"


def context() -> dict:
    ck = json.loads(CHECKPOINT.read_text()) if CHECKPOINT.exists() else {}
    return {"ck": ck, "checks": _j("checks.json", {}), "registry": _j("registry.json", {}), "changes": _j("changes.json", {}),
            "quality": _j("quality.json", {}), "verification": _j("verification.json", {}), "evaluation": _j("evaluation.json", {}),
            "demos": _j("demos.json", {}), "handoff": _j("handoff.json", {}), "memory": _j("failure_memory.json", {}),
            "v2": json.loads((ROOT / "state" / "fb40_factors_v2.json").read_text()) if (ROOT / "state" / "fb40_factors_v2.json").exists() else {},
            "tests": _j("tests.json", {}), "reg_check": _reg_check(), "forward": _forward()}


def _reg_check():
    try:
        from tools.fb691 import registry as R
        return {**R.check(), "entries": [{"seq": e["seq"], "kind": e["body"].get("kind"), "at": e["recorded_at"],
                                          "what": e["body"].get("what") or e["body"].get("note") or ""} for e in R.entries()]}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


def _forward():
    try:
        from bot.reality import forward_checks as F
        return F.status() if F.FILE.exists() else []
    except Exception:  # noqa: BLE001
        return []


def _defects(reg):
    return [e for e in reg.get("entries", []) if e.get("supported_defect")]


def counts(c) -> dict:
    reg, ch, chk = c["registry"], c["changes"], c["checks"]
    d = _defects(reg)
    periods = sum(len(e["periods_affected"]) for e in d)
    obs = sum(len(e["original_source_records"]) for e in d)
    reads = sum(len(r.get("fb40_months_read", [])) for e in d for r in e["original_source_records"])
    stock_months = sorted({(e["cik"], m) for e in d for m in e["fb40_months_affected"]})
    tot = (ch.get("v1f -> v2") or {}).get("totals", {})
    tr = (chk.get("truncation") or {}).get("months", {})
    return {"defects": len(d), "former_shells": reg.get("former_shells"), "exposure_only": reg.get("exposure_only"),
            "periods": periods, "observations": obs, "value_reads": reads, "stock_months": len(stock_months),
            "price_months": sum(len(e["universe_months_on_shell_trading"]) for e in d),
            "vol_months": sum(len(e["months_with_volatility_from_shell_trading"]) for e in d),
            "ranking_changes": {k: v for k, v in tot.items()},
            "truncation_identical": sum(1 for m in tr.values() for v in m.values() if v.get("identical")),
            "truncation_runs": sum(len(m) for m in tr.values())}


def answers(c) -> list:
    k = counts(c)
    reg, ver, ev, q, chk, h = c["registry"], c["verification"], c["evaluation"], c["quality"], c["checks"], c["handoff"]
    d = _defects(reg)
    names = ", ".join(f"{e['company']} ({'/'.join(e['symbols'][:2])})" for e in sorted(d, key=lambda e: -len(e["fb40_months_affected"]))[:25])
    vs = ver.get("summary", {})
    ctrl = [x for x in ver.get("cases", []) if x.get("role") == "control"]
    nus = next((x for x in ver.get("cases", []) if x.get("cik") == 1822966), None)
    rep = (chk.get("reproduction") or {})
    tests = c["tests"]
    fwd = c["forward"]
    done = [x for x in fwd if x["result"] not in ("PENDING",)]
    pend = [x for x in fwd if x["result"] == "PENDING"]
    rc = k["ranking_changes"]
    A = [
        ("Was the FB40 SPAC contamination fixed?",
         ("Yes, in a repaired FB40 built beside the frozen one: " if rep.get("fb691_v1_equals_factor_data_build") else "NOT YET: ") +
         f"{k['defects']} filers where FB40 actually read a shell's values or trading are corrected (v2); the frozen FB40 "
         "(tools/factor_data.py, state/fb40_factors.json) is unchanged because it is FB64 decision code, and is reproduced exactly."),
        ("Which companies were affected?", f"{k['defects']} supported defects (registry: state/fb691/registry.json); largest first: {names}" + (" ..." if len(d) > 25 else "")),
        ("How many financial periods were affected?", f"{k['periods']} filer fiscal years whose first-filed value was the shell's and was read by FB40"),
        ("How many financial observations were corrected?", f"{k['observations']} distinct shell values (label x fiscal year) replaced or left unresolved; FB40 had read them {k['value_reads']} times (stock-months x values)"),
        ("How many factor calculations were regenerated?", f"All of FB40 (119 formation months x 1,000 stocks x 3 composites, in 4 variants); "
         f"{k['stock_months']} stock-months of former shells changed their own inputs or membership"),
        ("Which factor rankings changed?", "; ".join(f"{n}: {v['entered']} entered / {v['left']} left the top 20% over {v['months_changed']} months "
                                                    f"({v['own']} own, {v['displaced']} displaced)" for n, v in rc.items()) + " (v1 on fresh data -> v2; month by month in state/fb691/changes.json)"),
        ("Did all point-in-time validation tests pass?", f"truncation test: {k['truncation_identical']} of {k['truncation_runs']} month-variant runs identical; unit tests: {tests.get('fb691', '?')}"),
        ("Did unaffected company controls remain correct?", f"{sum(1 for x in ctrl if x.get('pass'))} of {len(ctrl)} sampled controls pass every independent check" if ctrl else "verification pending"),
        ("Was the NuScale history independently verified?", ("yes: " if nus and nus.get("pass") else "not yet: ") + (f"{sum(x['pass'] for x in nus['checks'])}/{len(nus['checks'])} checks against data.sec.gov; REALITY store {ver.get('nuscale_vs_reality_store', {}).get('checks') and all(x['pass'] for x in ver['nuscale_vs_reality_store']['checks'])}" if nus else "")),
        ("Were stale SEC concept issues repaired?", f"{(q.get('A_stale_concepts') or {}).get('counts')}: verified equivalents fill missing years in v2.1 from the day the evidence was public; unverified and rejected ones are listed, not used"),
        ("Does zero-revenue handling work correctly?", f"in FB40's formulas yes (growth needs prior revenue > 0, ratios need positive denominators); the data layer labels {(q.get('B_revenue_states') or {}).get('counts')}; BOT 3's engine guard (cio-631.1, tools/fb631/v2.py) is on main since 3cba67f"),
        ("Did share-count coverage improve?", f"accuracy, not coverage: {(q.get('C_share_counts') or {}).get('counts')}: inconsistent counts are dropped in v2.1, none invented; no new share source was added"),
        ("Which data quality limitations remain?", "see Material weaknesses"),
        ("Are Treasury auction and consensus integrations intact?", "yes: unchanged code; their tests pass; wording corrected (post-release estimates are surprise measurements only)"),
        ("Is quote-aware execution still validated?", "yes, as VALIDATED WITH HISTORICAL DATA against Alpaca PAPER fills (a simulated engine): not evidence of live execution; no depth exists"),
        ("Which prospective checks have actually completed?", ", ".join(f"{x['id']} {x['result']}" for x in done) or "none: the first judgments are due from Mon 7 Dec 2026"),
        ("Which checks remain pending?", ", ".join(f"{x['id']} (deadline {x['deadline']})" for x in pend)),
        ("Did Bot 2 receive the corrected research contract?", (h.get("bot2") or {}).get("status", "pending")),
        ("Did Bot 3 receive the corrected data contract?", (h.get("bot3") or {}).get("status", "pending")),
        ("Did independent cross-bot tests pass?", tests.get("crossbot", "?")),
        ("Did the complete test suite pass?", tests.get("suite", "?")),
        ("What material weaknesses remain?", "; ".join(weaknesses(c))),
        ("Which systems should be upgraded next?", "; ".join(next_systems(c))),
        ("What exact commands reproduce the results?", "see Commands"),
    ]
    return A


def weaknesses(c) -> list:
    q = c["quality"]
    return ["FB40's universe still excludes banks and insurers without a mapped total-revenue concept "
            f"({(q.get('sector_coverage_all_filers') or {})}) and F1/F2 cannot score them (no gross profit): a definition choice of FB40, not repaired here",
            "a shell's status before its 8-K 5.06 is taken from that later 8-K when no SPAC name or SIC code showed it; the status "
            "was public in the shell's own filings, which this system does not parse (the truncation test measures the cases)",
            "multi-class share counts: companyfacts carries no class dimension, so a total across classes is often unavailable; "
            "inconsistent counts are dropped, none is summed or estimated",
            "a de-SPAC that registered a NEW filer (holding company) is caught only through its first revenue and asset facts, "
            "not through a disclosed closing date",
            "the corrected evaluation is the window's third look: no factor can be recommended on it",
            "FB40's first-filed rule ignores later restatements by design; BOT 3's CIO uses the latest presentation: both are "
            "point in time, they answer different questions"]


def next_systems(c) -> list:
    return ["BOT 3's continuity rule (tools/fb631/continuity.value_class): date the presenter by the report period, not the "
            "acceptance time (real case: Enovix's shell 10-Q accepted after the closing) - BOT 3 owns the code",
            "a parsed cover-page shell flag (dei:EntityShellCompany from the filings' inline XBRL) to date shell status without hindsight",
            "share counts by class from the filings' own XBRL (dimensions), to value multi-class companies",
            "sector-specific factor definitions for banks, insurers and REITs, as a NEW pre-registered FB40 version, not a data fix",
            "the owner's decision on which FB40 version (frozen v1 or repaired v2) the research reads by default"]


def write_note(c=None) -> str:
    c = c or context()
    k = counts(c)
    chk, reg, ch, q, ver, ev, v2 = c["checks"], c["registry"], c["changes"], c["quality"], c["verification"], c["evaluation"], c["v2"]
    rep = chk.get("reproduction") or {}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    L = ["---", "categories:", '  - "[[Research]]"', '  - "[[Bot docs]]"', "type: dashboard", "generated: tools/fb691",
         f"updated: {now[:10]}", "tags:", "  - financial-brain", "  - fb69-1", "  - data-integrity", "---", "",
         "# 00 - Financial Brain 69.1 Data Integrity Repair", "",
         "> [!info] PROJECT FOUNDATION (BOT 1, claude-1): the SPAC / shell defect in FB40's financial data, repaired at the source,",
         "> its effect on every factor measured, and the repair checked by separate code. Research only: no order, no strategy change,",
         "> the 30-day paper experiment not started. Generated by `python -m tools.fb691 note` from `state/fb691/` " + f"({now}).", ""]
    # --- verdict
    ok = rep.get("fb691_v1_equals_factor_data_build") and rep.get("factor_data_build_equals_frozen")
    L += ["## Verdict", "",
          f"> [!{'success' if ok and k['defects'] else 'warning'}] " +
          (f"FB40 read shell data for **{k['defects']} companies**; the repaired FB40 (v2) uses none of it. The frozen FB40 is reproduced "
           f"exactly ({'yes' if rep.get('factor_data_build_equals_frozen') else 'NO'}) and kept unchanged; the repair is "
           f"[[{WIKI['report']}|dated by report period]], point in time (truncation test {k['truncation_identical']}/{k['truncation_runs']} identical), "
           f"and checked independently ({(ver.get('summary') or {}).get('checks_pass', '?')}/{(ver.get('summary') or {}).get('checks', '?')} checks)."
           if chk else "The GitHub build has not produced results yet."), ""]
    # --- baseline
    st = (c["ck"].get("starting_state") or {})
    L += ["## Baseline (Phase 1)", "",
          f"Inspected {st.get('recorded_at', '?')}: main `{(st.get('git_head') or '')[:7]}`; commit 5553ede (BOT 1's last REALITY checkpoint) is on main; "
          "BOT 3's FB63.1 rule (97c2d71) and its affected list (c0bb23b) are on main; its follow-up cio-631.1 (zero-revenue guard; 39dc7cc, ef2f18a) was "
          "then only on `claude-3/fb631`; it reached main in 3cba67f (6 Dec), confirmed by BOT 3 in M-0095. M-0066 / M-0069 sent BOT 1 the list `data/fb631/strategy/bot1_affected.json`: 311 shell values of 117 "
          "SPAC-derived filers that FB40's first-filed rule keeps - an exposure list (months the filer was in the universe after a filing), not "
          "what FB40 read.", "",
          "> [!warning] `tools/factor_data.py` is decision code frozen by FB64-PROTOCOL-1 (SHA-256 a08061fe...). It is not edited: the repair "
          "> is `tools/fb691/`, which imports it, rebuilds FB40 beside it and must first reproduce it exactly.", ""]
    # --- root cause
    L += ["## Root cause (Phase 3)", "",
          "1. **Values.** FB40 keeps the first filed annual value of each fiscal year per SEC filer. A company listed through a SPAC keeps the "
          "shell's filer number, so for the years before the merger the first filed values are the shell's own (trust assets, warrant gains). "
          f"See [[{WIKI['spac']}]].",
          "2. **Presenter dated by the wrong clock.** A report describes the registrant as it was on its PERIOD END. A shell's 10-K or 10-Q "
          "accepted after the closing is still the shell's report; a rule keyed on acceptance time (BOT 3's) calls it the operating company's. "
          f"See [[{WIKI['report']}]].",
          "3. **Trading.** Alpaca maps the successor's ticker back over the shell's months, so the shell's flat ~$10 trading entered FB40's "
          f"universe and the 12-month volatility that F3 ranks on. See [[{WIKI['trading']}]].",
          "4. **All-time status.** FB40's universe asks that the filer report revenue and total assets - over all years at once, a look-ahead "
          f"that also let shells in. See [[{WIKI['operating']}]].", ""]
    # --- repair
    L += ["## The repair (Phases 3-5)", "",
          "Five classes, version `fb691-class-1` (`tools/fb691/classify.py`), from EDGAR evidence known at the time: 8-K item 5.06 (its report "
          "date is the closing, its acceptance time when it became public), SPAC former names (weaker: the rename date), SIC 6770, and each "
          "filing's report period.", ""]
    L += _table([["shell", "a value in a report whose period ended before the closing", "never used for the operating company"],
                 ["accounting predecessor", "a pre-closing period presented in the registrant's own report", "used, from that report's filing"],
                 ["post-merger", "a period ending on or after the closing, in the registrant's report (and a cover share count dated after it)", "used"],
                 ["valid continuous", "a filer with no shell history", "used: identical to the frozen data"],
                 ["unresolved", "no report date, or revenue reported before a shell-status change", "never used, never merged"]],
                ["Class", "Meaning", "In the repaired FB40"])
    L += ["", "Variants (rules registered in `state/fb691/registry.jsonl` before any corrected result; every later code change is an amendment):", ""]
    L += _table([["v1 / v1f", "the frozen rules, on the cached / on today's SEC data"],
                 ["v2-spac", "identity repair only: usable classes; the filer counts after its combination is public; its own trading starts the month after the closing"],
                 ["**v2**", "v2-spac + point-in-time operating status (revenue and assets public before the date, or an IPO prospectus) - the repaired FB40"],
                 ["v2.1", "v2 + verified revenue-concept equivalents + share counts consistent with the diluted average"]], ["Variant", "Rules"])
    # --- results
    if chk:
        dr = chk.get("data_drift_vs_cache") or {}
        par = chk.get("parity_with_factor_data_extract") or {}
        L += ["", "## Results", "", "### Reproduction and parity", ""]
        L += _table([["factor_data.build on the cached data = state/fb40_factors.json", rep.get("factor_data_build_equals_frozen")],
                     ["tools/fb691 v1 = factor_data.build", rep.get("fb691_v1_equals_factor_data_build")],
                     ["rebuilt first-filed lists = factor_data.extract, every SEC filer", f"{par.get('equal')} equal, {par.get('mismatch')} different, of {par.get('filers')}"],
                     ["SEC data drift since the cache (matched filers)", f"{dr.get('filers_differing')} of {dr.get('filers_compared')} filers; {dr.get('records_added')} values added, {dr.get('records_changed')} changed"]],
                    ["Check", "Result"])
        L += ["", "### Affected-company registry (Phase 2)", "",
              f"{reg.get('filers_classified')} listed filers classified; {reg.get('former_shells')} former shells (evidence: {reg.get('by_evidence')}); "
              f"**{k['defects']} supported defects** (FB40 read the shell's values or trading), {reg.get('exposure_only')} exposure only (never read). "
              f"{k['periods']} fiscal years, {k['observations']} distinct shell values read {k['value_reads']} times; {k['price_months']} universe "
              f"months on the shell's trading; {k['vol_months']} months whose volatility reached back into it. Full records with source accessions: "
              "`state/fb691/registry.json`.", ""]
        rows = []
        for e in sorted(_defects(reg), key=lambda e: -len(e["fb40_months_affected"]))[:40]:
            rows.append([e["company"], "/".join(e["symbols"][:3]), e["merger_date"], e["evidence"], ", ".join(x[:4] for x in e["periods_affected"]) or "—",
                         ", ".join(e["metrics_affected"]) or "—", len(e["universe_months_on_shell_trading"]), len(e["fb40_months_affected"]),
                         e["validation_status"].split(" (")[0]])
        L += _table(rows, ["Company", "Symbols", "Closing", "Evidence", "Shell years read", "Metrics", "Shell-trading months", "FB40 months", "Validation"])
        if len(_defects(reg)) > 40:
            L += ["", f"... and {len(_defects(reg)) - 40} more in the registry."]
        L += ["", "### FB40 regenerated (Phase 5)", ""]
        summ = v2.get("summary") or {}
        rows = []
        for name in FACTORS + ["EW universe (all 1,000)"]:
            rows.append([name] + [f"{(summ.get(v) or {}).get(name, {}).get('growth_pa', 0) * 100:.2f}%" if (summ.get(v) or {}).get(name) else "—"
                                  for v in ("v1f", "v2-spac", "v2", "v2.1")])
        L += _table(rows, ["Track (growth per year, 2017-01..2026-11)", "v1f", "v2-spac", "v2", "v2.1"])
        L += ["", "Holdings that changed (top 20% of each composite; universe = the 1,000), by pair of variants. 'Own' = the filer's own inputs or "
              "membership changed; 'displaced' = moved across the line by others' changes. Month by month with CIKs: `state/fb691/changes.json`.", ""]
        rows = []
        for pair in ("v1f -> v2-spac", "v2-spac -> v2", "v2 -> v2.1", "v1f -> v2"):
            for name, t in ((ch.get(pair) or {}).get("totals") or {}).items():
                rows.append([pair, name, t["entered"], t["left"], t["own"], t["displaced"], t["months_changed"]])
        L += _table(rows, ["Pair", "Set", "Entered", "Left", "Own", "Displaced", "Months with a change"])
        if ev.get("variants"):
            L += ["", "### Evaluation (one registered look; FB40's own statistics)", "",
                  f"Holdout looks at this window now: {ev.get('holdout_looks')}. Nothing is recommendable on a window looked at three times.", ""]
            rows = []
            fr = ev.get("frozen") or {}
            for name in FACTORS:
                r0 = fr.get(name) or {}
                row = [name, f"{r0.get('sharpe')} / {r0.get('cagr')}"]
                for lab in ev["variants"]:
                    r = ev["variants"][lab].get(name) or {}
                    row.append(f"{r.get('sharpe')} / {r.get('cagr')} / {'eligible' if r.get('eligible') else 'not eligible'}")
                rows.append(row)
            L += _table(rows, ["Factor (Sharpe / CAGR)", "frozen FB40"] + [x.split(" (")[0] for x in ev["variants"]])
        tr = (chk.get("truncation") or {}).get("months") or {}
        L += ["", "### Point in time (Phase 4)", "",
              "Each listed formation month recomputed from inputs cut at its cutoff (facts filed before it, EDGAR evidence accepted before it, "
              "bars up to that month) must select exactly what the full run selected.", ""]
        L += _table([[m, cut.get("v2", {}).get("cutoff"), "identical" if cut.get("v2", {}).get("identical") else f"{cut.get('v2', {}).get('differences')} differences",
                      "identical" if cut.get("v2.1", {}).get("identical") else f"{cut.get('v2.1', {}).get('differences')} differences",
                      len(cut.get("v2", {}).get("explained_by_shell_proxy") or [])] for m, cut in tr.items()],
                    ["Formation month", "Cutoff", "v2", "v2.1", "Explained by the shell-status proxy"])
        L += ["", "Unit tests (`tests/test_fb691.py`): the classes; NuScale's real records (nothing filed after a cutoff is used; amendments never "
              "reach back); v1 = factor_data.build; truncation on synthetic data; a future value rewritten changes nothing earlier.", ""]
    if ver.get("cases"):
        s = ver["summary"]
        L += ["### Independent verification (Phase 6)", "",
              f"Separate code (`tools/fb691/verify.py`: imports nothing from the repair or from factor_data) reading data.sec.gov's per-filer "
              f"APIs: {s['cases_pass']} of {s['cases']} cases and {s['checks_pass']} of {s['checks']} checks pass; PROJECT REALITY's own NuScale store "
              f"agrees: {s.get('reality_store_checks_pass')}.", ""]
        L += _table([[x["role"], x["cik"], x.get("company"), f"{sum(y['pass'] for y in x['checks'])}/{len(x['checks'])}", "PASS" if x["pass"] else "FAIL"]
                     for x in ver["cases"]], ["Role", "CIK", "Company", "Checks", "Result"])
        fails = [(x["cik"], y) for x in ver["cases"] for y in x["checks"] if not y["pass"]]
        if fails:
            L += ["", "> [!warning] Failed checks (kept as evidence):"]
            for cik, y in fails[:15]:
                L += [f"> - CIK {cik}: {y['check']}: expected `{y['expected']}`, got `{y['actual']}`"]
        L += [""]
    # --- phase 7
    if q:
        A, B, C, D = (q.get(x) or {} for x in ("A_stale_concepts", "B_revenue_states", "C_share_counts", "D_sectors"))
        L += ["## Other data defects (Phase 7)", "",
              f"- **A. Stale concepts** ({A.get('counts')}): {A.get('rule')}. See [[{WIKI['stale']}]].",
              f"- **B. Revenue states** {B.get('counts')}: zero, missing, invalid and not-applicable are kept apart; FB40's formulas never divide by "
              "zero revenue or a non-positive base. BOT 3's engine guard (cio-631.1, tools/fb631/v2.py) is on main since 3cba67f.",
              f"- **C. Share counts** {C.get('counts')}: {C.get('rule')}. See [[{WIKI['shares']}]].",
              f"- **D. Sectors** {D.get('filers_by_sector')}; with gross profit or cost of revenue: {D.get('with_gross_profit_or_cost_of_revenue')}. {D.get('meaning')}.",
              f"- Trust labels of every value FB40 read in the audited stock-months: {q.get('trust_labels_of_values_fb40_read')}", ""]
    # --- phase 8, 9
    L += ["## Market data limitations (Phase 8)", "",
          "Reviewed, not rebuilt. The REALITY Command Center's wording is now exact: quote-aware execution uses top-of-book SIP NBBO quotes and "
          "trade prints, **not order-book depth** (none exists here); level 4 agrees with Alpaca **paper** fills, a simulated engine, which is "
          "**not evidence of live execution**; of 5 consensus estimates found, **1** was published before its release, **4** after it (they "
          f"measure the surprise, never pre-earnings information; see [[{WIKI['consensus']}]]).", ""]
    if c["forward"]:
        L += ["## Prospective checks (Phase 9)", "", "Recovered from `state/reality/forward_checks.jsonl` (hash-chained, criteria as registered). "
              "Only actual outcomes are recorded; nothing is marked passed because a scheduler exists; no order was placed to make data.", ""]
        L += _table([[x["id"], x["capability"], x["statement"][:150], x["deadline"], f"**{x['result']}**"] for x in c["forward"]],
                    ["Check", "Capability", "What must happen", "Deadline", "Result"])
        L += [""]
    # --- handoffs, memory, demos
    h = c["handoff"]
    if h:
        L += ["## Handoffs (Phase 10)", ""]
        for who in ("bot2", "bot3"):
            x = h.get(who) or {}
            L += [f"- **{who.upper().replace('BOT', 'BOT ')}**: {x.get('status')}. Files: " + ", ".join(f"`{p}`" for p in x.get("files", [])[:12])]
        L += [f"- Contract: `{h.get('contract_file')}`", ""]
    mem = (c["memory"] or {}).get("lessons") or []
    if mem:
        L += ["## Failure memory (Phase 12)", "", "One record per verified failure in `state/fb691/failure_memory.json`; each links its evergreen note "
              "(no duplicates: existing notes are linked, not rewritten).", ""]
        L += _table([[m["issue"], m["root_cause"][:140], m["repair"][:120], f"[[{m['note']}]]"] for m in mem], ["Issue", "Root cause", "Repair", "Lesson"])
        L += [""]
    dm = c["demos"]
    if dm:
        L += ["## Demonstrations (Phase 13)", ""]
        for n in ("1", "2", "3", "4", "5"):
            x = dm.get(n) or {}
            L += [f"### {n}. {x.get('title', '')}", ""]
            if x.get("error") or x.get("status"):
                L += [f"{x.get('error') or x.get('status')}", ""]
                continue
            if n == "1":
                L += _table([[r["label"], r["fiscal_year_end"][:4], r["first_filed"], r["class"], r["corrected"], r["status"]]
                             for r in x["rows"] if r["fiscal_year_end"] <= "2022-12-31"],
                            ["Item", "FY", "First filed (FB40)", "Presenter", "Repaired", "Status"])
                L += ["", x.get("conclusion", ""), ""]
            elif n == "2":
                L += [f"{x.get('symbol')} (CIK {x.get('cik')}), formation month {x.get('month')}:", ""]
                ins = sorted(set(x.get("v1_inputs") or {}) | set(x.get("v2_inputs") or {}))
                L += _table([[i, (x.get("v1_inputs") or {}).get(i), (x.get("v2_inputs") or {}).get(i)] for i in ins if i not in ("fye",)],
                            ["Input", "FB40 as frozen", "Repaired"])
                L += ["", f"Composite percentiles, frozen: {x.get('v1_scores')}; repaired: {x.get('v2_scores')}.",
                      f"Independent check: {x.get('independent_check')}", ""]
            elif n == "3":
                L += _table([[r["decision_date"], r["first_filed_rule_FB40"], r["latest_presentation_known_then"], r["latest_presentation_accession"]]
                             for r in x["rows"]], ["Decision date", "FB40 (first filed)", "Latest presentation known then", "Its accession"])
                L += ["", x.get("conclusion", ""), ""]
            elif n == "4":
                L += [f"{json.dumps(x.get('case'))[:900]}", ""]
            elif n == "5":
                L += [f"Case {x.get('case')} ({x.get('company')}, {x.get('symbol')}): BOT 3's `pitfund.table` on {x.get('records')} records, before and "
                      f"after adding FB69.1 classes: table identical **{x.get('table_identical')}**; sealed decision SHA-256 unchanged "
                      f"**{x.get('decision_unchanged')}** ({(x.get('decision_sha256_sealed') or '')[:16]}...). Records whose usability the two rules "
                      f"disagree on: {len(x.get('classes_disagreeing_on_usability') or [])}. {x.get('meaning')}", ""]
    # --- final report
    L += ["## Final report: exact answers", ""]
    for i, (qq, aa) in enumerate(answers(c), 1):
        L += [f"**{i}. {qq}** {aa}", ""]
    L += ["## Commands", "", "```bash",
          "python -m unittest tests.test_fb691            # classes, NuScale real records, v1 = factor_data.build, truncation",
          "gh workflow run fb691.yml -f stage=all          # GitHub: SEC archives -> classes -> FB40 rebuilt -> truncation -> verify",
          "python -m tools.fb691 evaluate                  # FB40's statistics on the repaired tracks (registered look)",
          "python -m tools.fb691 demo                      # the five demonstrations",
          "python -m tools.fb691 trust 1822966 2022-09     # trust labels of what FB40 read for a filer in a month",
          "python -m tools.fb691 note                      # this note and the checkpoint",
          "python tools/check_done.py all && python run.py test", "```", "",
          "## Related", "", f"- [[00 - Financial Brain 40.0 Strategy Optimization]] · [[00 - PROJECT REALITY Command Center]] · "
          f"[[00 - Financial Brain 64.0 100-Decision Challenge]] · [[00 - Financial Brain Validation Command Center]]",
          "- " + " · ".join(f"[[{WIKI[x]}]]" for x in ("spac", "report", "trading", "operating", "stale", "shares", "consensus", "firstfiled", "ticker")), ""]
    NOTE.write_text("\n".join(L))
    return str(NOTE)


def write_checkpoint(c=None):
    c = c or context()
    ck = c["ck"]
    ck["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ck["version"] = "fb691-1"
    k = counts(c)
    ck["results"] = {"counts": k, "reproduction": (c["checks"] or {}).get("reproduction"),
                     "parity": (c["checks"] or {}).get("parity_with_factor_data_extract"),
                     "verification": (c["verification"] or {}).get("summary"), "registry_check": {x: c["reg_check"].get(x) for x in
                                                                                                  ("chain_ok", "entries", "code_matches_last_registration", "frozen_factor_data_untouched")},
                     "evaluation_looks": (c["evaluation"] or {}).get("holdout_looks")}
    ck["answers"] = [{"n": i, "question": qq, "answer": aa} for i, (qq, aa) in enumerate(answers(c), 1)]
    ck["outputs"] = sorted(str(p.relative_to(ROOT)) for p in STATE.glob("*")) + ["state/fb40_factors_v2.json"]
    CHECKPOINT.write_text(json.dumps(ck, indent=1, default=str) + "\n")


def cmd_note():
    c = context()
    write_note(c)
    write_checkpoint(c)
    print("written:", NOTE.relative_to(ROOT), CHECKPOINT.relative_to(ROOT))


def cmd_status():
    c = context()
    k = counts(c)
    print(json.dumps({"counts": k, "reproduction": (c["checks"] or {}).get("reproduction"), "verification": (c["verification"] or {}).get("summary"),
                      "registry": {x: c["reg_check"].get(x) for x in ("chain_ok", "entries", "code_matches_last_registration")}}, indent=1, default=str))
