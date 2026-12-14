"""The study's note, 'Research Loop/Index Rebalancing.md', generated from the result files (never edit by hand)."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "indexrebal"
NOTE = ROOT / "Research Loop" / "Index Rebalancing.md"
ORDER = ("sp_add_run", "sp_del_rebound", "russell_runup", "month_end_flows")


def _j(name: str) -> Optional[dict]:
    p = STATE / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x, d=2) -> str:
    return "n/a" if x is None else f"{x * 100:+.{d}f}%"


def pp(x, d=1) -> str:
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def num(x, d=2) -> str:
    return "n/a" if x is None else f"{x:.{d}f}"


def _t(t: Optional[dict]) -> str:
    if not t or not t.get("n"):
        return "n/a"
    s = f"{pct(t.get('mean'))} (t {num(t.get('t'), 1)}, n {t['n']})"
    return s


def _lab(t: Optional[dict]) -> str:
    """One CAR test from the event lab: mean, cross-sectional t and the clustering-robust p where it exists."""
    if not t:
        return "n/a"
    p = t.get("p_kp") if t.get("p_kp") is not None else t.get("p_bmp")
    return f"{pct(t.get('mean_car'))} (t {num(t.get('t_cs'), 1)}, p {num(p, 3)}, n {t.get('n')})"


def _era_key(g: str) -> int:
    order = ("before 2007", "2007-2010", "2011-2015", "2016-2020", "2021-2025", "Dec 2025 on (replay only)")
    return order.index(g) if g in order else 99


def strategies_table() -> list:
    rows = ["| rule | verdict | frozen parameters | CAGR | Sharpe (SPY) | worst fall | holdout Sharpe (SPY) | Sharpe at 0x / 2x costs | deflated Sharpe family / global | trades |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for sid in ORDER:
        p = STATE / "results" / f"{sid}.json"
        if not p.exists():
            rows.append(f"| {sid} | not run yet | | | | | | | | |")
            continue
        r = json.loads(p.read_text())
        s = r["results"]
        st, b = s["strategy"], s["benchmark"]
        h = (s.get("split") or {}).get("holdout") or {}
        cs = (s.get("cost_sensitivity") or {}).get("multiples") or {}
        ds = s.get("deflated_sharpe") or {}
        rows.append(f"| {r['idea']} | **{r['verdict']}** | `{r['params']}` | {pp(st.get('cagr'))} vs {pp(b.get('cagr'))} | "
                    f"{num(st.get('sharpe'))} ({num(b.get('sharpe'))}) | {pp(st.get('worst_fall'))} | "
                    f"{num(h.get('strategy_sharpe'))} ({num(h.get('benchmark_sharpe'))}) | "
                    f"{num((cs.get('0x') or {}).get('sharpe'))} / {num((cs.get('2x') or {}).get('sharpe'))} | "
                    f"{num((ds.get('family') or {}).get('value'))} / {num((ds.get('global') or {}).get('value'))} | "
                    f"{s.get('trades_frozen', '')} |")
    return rows


def reasons() -> list:
    out = []
    for sid in ORDER:
        p = STATE / "results" / f"{sid}.json"
        if not p.exists():
            continue
        r = json.loads(p.read_text())
        s = r["results"]
        rp = s.get("replay_after_last_usable") or {}
        why = re.sub(r"(-?\d+\.\d{3})\d+", r"\1", "; ".join(s.get("reasons", [])[:4]))
        out.append(f"- **{r['idea']}** ({r['experiment_id']}): {r['verdict']}. " + why[:700] + ".")
        if rp.get("days"):
            out.append(f"  - Replay {rp['from']} to {rp['to']} (reported only, decides nothing): {pct(rp['strategy_return'])} vs SPY {pct(rp['benchmark_return'])}.")
    return out


def stock_section() -> list:
    st = _j("stock_event_study.json")
    used = _j("stock_events_used.json")
    if not st:
        return ["Not run yet (needs the GitHub price job)."]
    out = []
    if used:
        out.append(f"Events with a matching price series: {used['usable']} (additions and deletions counted separately); "
                   f"refused {used['refused']}: " + ", ".join(f"{k} {v}" for k, v in sorted(used["refused_reasons"].items(), key=lambda t: -t[1])) + ".")
        out.append("")
    for key, title in (("additions", "Additions"), ("deletions_market_cap", "Deletions for market capitalisation")):
        d = st.get(key)
        if not d:
            continue
        out += [f"### {title}", "",
                "Abnormal returns against a market model (SPY, estimated over trading days -250 to -11), from the event lab. "
                "Day 0 is the first trading day after the S&P release (released after the close). *Run* = day 0 to the "
                "index funds' trade day (the closing auction before the effective date); *post* windows start on the "
                "effective date.", "",
                "| era | n | 5 days before release | day 0 | run (day 0 to auction) | auction day | post 5 days | post 20 days | post 40 days |",
                "|---|---|---|---|---|---|---|---|---|"]
        rows = [("all", d["all"])] + [(k, v) for k, v in d["by_era"].items() if v.get("n")] + \
               [(f"type: {k}", v) for k, v in d["by_type"].items() if v.get("n")]
        for name, v in rows:
            out.append(f"| {name} | {v['n']} | {_t(v.get('car_pre5'))} | {_t(v.get('car_day0'))} | {_t(v.get('car_run'))} | "
                       f"{_t(v.get('car_trade_day'))} | {_t(v.get('car_post5'))} | {_t(v.get('car_post20'))} | {_t(v.get('car_post40'))} |")
        ta = d.get("trade_day_anchor") or {}
        if ta.get("tests"):
            out += ["", f"Anchored on the funds' trade day (n {ta['n']}; clustering-robust Kolari-Pynnonen p where events share dates):", ""]
            out += [f"- CAR {k}: {_lab(v)}" for k, v in ta["tests"].items()]
        out.append("")
    return out


def etf_section() -> list:
    e = _j("etf_event_study.json")
    if not e:
        return ["Not run yet."]
    out = []
    r = e["russell_iwm_minus_spy"]
    out += ["### Russell reconstitution (IWM minus SPY, around the reconstitution close)", "",
            f"{r['n']} reconstitutions since 2001; day 0 is the reconstitution day.", "",
            "| era | 25 days before | 5 days before | recon day | 5 days after | 20 days after |", "|---|---|---|---|---|---|"]
    allr = r["tests"]
    out.append(f"| all | {_lab(allr.get('-25,-1'))} | {_lab(allr.get('-5,-1'))} | {_lab(allr.get('0,0'))} | {_lab(allr.get('1,5'))} | {_lab(allr.get('1,20'))} |")
    for g, v in sorted(r["by_group"].items(), key=lambda t: _era_key(t[0])):
        t = v.get("tests") or {}
        out.append(f"| {g} | {_lab(t.get('-25,-1'))} | {_lab(t.get('-5,-1'))} | {_lab(t.get('0,0'))} | {_lab(t.get('1,5'))} | {_lab(t.get('1,20'))} |")
    for key, title in (("quarterly_rsp_minus_spy", "Equal weight (RSP) minus SPY"), ("quarterly_mdy_minus_spy", "Mid caps (MDY) minus SPY")):
        q = e[key]
        out += ["", f"### S&P quarterly rebalance: {title}, around the third Friday of Mar/Jun/Sep/Dec", "",
                "| era | 5 days before | third Friday | next day | 5 days after |", "|---|---|---|---|---|"]
        out.append(f"| all | {_lab(q['tests'].get('-5,-1'))} | {_lab(q['tests'].get('0,0'))} | {_lab(q['tests'].get('1,1'))} | {_lab(q['tests'].get('1,5'))} |")
        for g, v in sorted(q["by_group"].items(), key=lambda t: _era_key(t[0])):
            t = v.get("tests") or {}
            out.append(f"| {g} | {_lab(t.get('-5,-1'))} | {_lab(t.get('0,0'))} | {_lab(t.get('1,1'))} | {_lab(t.get('1,5'))} |")
    m = e["month_end_spy"]
    out += ["", "### Month-end flows: SPY around the month's last trading day", "",
            "Abnormal = SPY's return minus its own average daily return over trading days -280 to -31. Split by the "
            "pension-rebalancing signal: SPY's month-to-date return minus IEF's, three trading days before month-end.", "",
            "| signal | n | last 3 days (-2..0) | last day | first 3 days of next month |", "|---|---|---|---|---|"]
    for g, v in (m.get("by_signal") or {}).items():
        out.append(f"| {g} | {(v.get('-2,0') or {}).get('n')} | {_t(v.get('-2,0'))} | {_t(v.get('0,0'))} | {_t(v.get('1,3'))} |")
    return out


def findings() -> list:
    """The headline numbers, read from the result files."""
    st, e = _j("stock_event_study.json"), _j("etf_event_study.json")
    out = []
    if st and st.get("additions"):
        a = st["additions"]
        al, er = a["all"], a["by_era"]
        ta = (a.get("trade_day_anchor") or {}).get("tests") or {}
        p40 = (ta.get("1,40") or {}).get("p_kp")
        out.append(f"- **Additions jump overnight.** Day 0 (the first session after the release) {_t(al['car_day0'])}; release to the "
                   f"funds' auction {_t(al['car_run'])}. The gap is at the first open, so a rule that buys after the release "
                   f"cannot capture it (see the S&P additions rule below).")
        eras = ", ".join(f"{g} {pct((v.get('car_day0') or {}).get('mean'))}" for g, v in er.items() if v.get("n") and "replay" not in g)
        out.append(f"- **By era** (day 0): {eras}. The published decline (about 7.4% in the 1990s to under 1% in the 2010s, "
                   f"Greenwood & Sammon 2025) shows in 2016-2020; 2021-2025 is larger again, led by a few big movers (median day 0 below the mean).")
        out.append(f"- **After the effective date additions lag**: 20 days {_t(al['car_post20'])}, 40 days {_t(al['car_post40'])}. "
                   f"Events cluster on the same dates; the clustering-robust test gives p {num(p40, 2)} for days 1-40, so the reversal "
                   f"is not established, and exploiting it needs a short sale (the accounts are long only).")
    if st and st.get("deletions_market_cap"):
        d = st["deletions_market_cap"]["all"]
        out.append(f"- **Market-cap deletions rebound** after the effective date: 40 days {_t(d['car_post40'])}, but only stocks still "
                   f"trading are in the sample (survivorship), events cluster, and the rebound rule did not beat SPY.")
    if e:
        r = e["russell_iwm_minus_spy"]["tests"].get("-25,-1") or {}
        late = ((e["russell_iwm_minus_spy"]["by_group"].get("2021-2025") or {}).get("tests") or {}).get("-25,-1") or {}
        me = ((e["month_end_spy"].get("by_signal") or {}).get("stocks ahead >2%") or {}).get("0,0")
        out.append(f"- **Russell run-up**: IWM over SPY in the 25 days before the reconstitution {_lab(r)}; in 2021-2025 {_lab(late)}.")
        out.append(f"- **Month-end rebalancing flows**: SPY on the last day of months when stocks beat bonds by more than 2% {_t(me)}: "
                   f"real, but a few basis points a few days a year, less than the cost of switching.")
    return out


def write(path: Path = NOTE) -> Path:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dc = _j("data_check.json") or {}
    lines = [
        "---", "categories:", '  - "[[Research]]"', "type: research-loop", 'title: "Index Rebalancing"',
        "tags:", "  - research-loop", "  - index-rebalancing", "generated: tools/indexrebal/note.py (never edit by hand)",
        f"updated: {now[:10]}", "---", "",
        "# Index rebalancing: additions, deletions, scheduled rebalances and month-end flows", "",
        "> [!info] Research only (owner request, 14 Dec 2026). Nothing here trades, changes a bot or a limit, or marks an "
        "idea alive. A rule that passes is only a candidate for Claude 3's and the Auditor's review and the owner's grant.", "",
        f"Generated {now} from `state/indexrebal/`. Code: `tools/indexrebal/` (PLAYBOOK section 30).", "",
        "## Findings", "", "All four rules were rejected. The flows are real and measurable; none is a rule that beats "
        "holding SPY after costs within the long-only account.", "",
    ] + findings() + ["",
        "## Strategy rules through the evidence pipeline", "",
        "Each rule and its grid were fixed in code before any result existed, registered on the evidence registry and "
        "evaluated once: walk-forward choice to 2020, validation 2021-2022 and the holdout 2023 to 28 Nov 2025 never "
        "used to choose, costs 1x (and 0x/2x/3x), deflated Sharpe at the family and repository-wide trial counts, "
        "regimes, parameter surface. Dec 2025 on is replayed only. Benchmark SPY buy and hold; the account's locked "
        "limits apply (at most 80% in one ETF, so a rule that is 'all in SPY' holds 80% SPY and 20% cash).", "",
    ] + strategies_table() + ["", "Why:", ""] + reasons() + [
        "", "## S&P 500 additions and deletions: event study", "",
    ] + stock_section() + [
        "", "## Scheduled rebalances and month-end flows: event studies", "",
    ] + etf_section() + [
        "", "## Data and its limits", "",
        "- Events: the English Wikipedia table 'Historical components of the S&P 500' (CC BY-SA 4.0; revision in "
        "`data/indexrebal/source/revisions.json`), parsed into `data/indexrebal/sp500_changes.csv`. Announcement date = "
        "the date of the S&P Dow Jones Indices release the row cites. The table is essentially complete from 2007; "
        "earlier decades rest on the published studies (Shleifer 1986; Patel & Welch 2017; Greenwood & Sammon 2025, "
        "who report the addition effect falling from about 7.4% in the 1990s to under 1% in the last decade).",
        "- Prices: Yahoo daily bars fetched in GitHub Actions and kept only in the Actions cache; the repository holds "
        "our own statistics, not the prices.",
        "- Survivorship: a stock is in the study only if Yahoo still serves it under a matching company name (tickers "
        "are reused; a name check refuses the wrong company). Companies later acquired or delisted drop out, which "
        "biases the deletion results most. "
        + (f"Coverage: {dc.get('usable')} usable event sides, {dc.get('refused')} refused." if dc else ""),
        "- Russell and S&P quarterly dates come from the published rules (`tools/indexrebal/calendar.py`); FTSE Russell's "
        "and S&P's membership files are licensed and not used, so the Russell test is at the ETF level only.",
        "- Not covered: other indexes' single-stock changes (no free structured history was found: Wikipedia has none "
        "for the Nasdaq-100, S&P 400 or 600), intraday auction imbalances (paid data).", "",
        "## Related", "", "- [[00 - Research Loop]]", "- [[Strategy Library]]",
        "- [[The S&P 500 addition jump happens overnight, before a buyer can act]]", "- [[A rule picked from many tests will do worse live]]", "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path
