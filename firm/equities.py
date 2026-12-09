"""Stage 1 of the scale-up: cross-sectional stock research on the S&P 500, the $0 way. Research only: no orders.

Data (all free):
  * point-in-time S&P 500 membership from github.com/fja05680/sp500 (MIT licence), so each month only the stocks
    that were in the index then are eligible;
  * daily split- and dividend-adjusted closes from Alpaca's free market data (SIP, history from 2016), read with the
    long-term account's paper key in GitHub Actions.

Known gap (said out loud in every report): Alpaca has no prices for many delisted or renamed stocks, so some past
members are missing (survivorship bias, which flatters results). The report measures the gap year by year. Stage 2
closes it with QuantConnect's free survivorship-free data as a cross-check (firm/lean/qc_eq_momentum.py).

Family QF-EQ-1 (registered with a hash before its first test; changing a rule means a new family id):
  E1 momentum 12-1, E2 low volatility, E3 momentum + low volatility blend, E4 E1 with a market trend filter.
Monthly at month-end closes, equal weight, 50 names, 10 bps per unit of turnover. Same gates as the ETF desk, and
deflated Sharpe is reported at the family count and at the repo's trial count of record.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

from . import research
from .paths import FIRM_STATE, NOTES

MEMBERS_URL = ("https://raw.githubusercontent.com/fja05680/sp500/master/"
               "S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv")
DATA_HOST = "https://data.alpaca.markets"
START = "2016-01-01"
TOP_N = 50
COST = 0.0010
FAMILY_ID = "QF-EQ-1"
FAMILY = {
    "E1-momentum": "Top 50 S&P 500 members by 12-1 month return (12 months ago to 1 month ago), equal weight, monthly.",
    "E2-low-vol": "Lowest 50 S&P 500 members by 252-day volatility of daily returns, equal weight, monthly.",
    "E3-mom-lowvol": "Top 50 by the average of the momentum rank and the low-volatility rank, equal weight, monthly.",
    "E4-momentum-trend": "E1 while SPY closes above its 10-month average at month end, else BIL.",
}
OUT = FIRM_STATE / "equities.json"


# ------------------------------------------------------------------ data
def parse_members(text: str) -> List[Tuple[str, set]]:
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        rows.append((r["date"], {t.strip() for t in r["tickers"].split(",") if t.strip()}))
    rows.sort()
    return rows


def members_on(rows: List[Tuple[str, set]], day: str) -> set:
    cur: set = set()
    for d, s in rows:
        if d > day:
            break
        cur = s
    return cur


def _get(url: str, headers: dict) -> dict:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def fetch_daily(symbols: List[str], start: str = START, get: Callable = None) -> Dict[str, Dict[str, float]]:
    """Adjusted daily closes from Alpaca's free data. Keys come from the environment and are never printed."""
    key, sec = os.environ.get("APCA_API_KEY_ID", ""), os.environ.get("APCA_API_SECRET_KEY", "")
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec}
    get = get or (lambda u: _get(u, headers))
    out: Dict[str, Dict[str, float]] = {}
    syms = sorted(set(symbols))
    for k in range(0, len(syms), 100):
        q = {"symbols": ",".join(syms[k:k + 100]), "timeframe": "1Day", "start": start, "adjustment": "all",
             "feed": "sip", "limit": "10000", "sort": "asc"}
        token = None
        for _ in range(400):
            if token:
                q["page_token"] = token
            r = get(DATA_HOST + "/v2/stocks/bars?" + urllib.parse.urlencode(q))
            for s, bars in (r.get("bars") or {}).items():
                d = out.setdefault(s, {})
                for b in bars:
                    d[b["t"][:10]] = float(b["c"])
            token = r.get("next_page_token")
            if not token:
                break
    return out


# ------------------------------------------------------------------ signals and simulation
def month_ends(days: List[str]) -> List[str]:
    ends = []
    for i, d in enumerate(days):
        if i + 1 == len(days) or days[i + 1][:7] != d[:7]:
            ends.append(d)
    return ends


def _close_on_or_before(series: Dict[str, float], sdays: List[str], day: str) -> Optional[float]:
    import bisect
    j = bisect.bisect_right(sdays, day) - 1
    return series[sdays[j]] if j >= 0 else None


def run(px: Dict[str, Dict[str, float]], rows: List[Tuple[str, set]], register: bool = True) -> dict:
    spy = px.get("SPY") or {}
    days = sorted(spy)
    ends = month_ends(days)
    if ends and ends[-1] == days[-1] and len(days) > 1 and days[-1][:7] == date.today().isoformat()[:7]:
        ends = ends[:-1]  # the current month is not over
    sdays = {s: sorted(v) for s, v in px.items()}
    idx = {d: i for i, d in enumerate(days)}
    reg = _register() if register else {"family": FAMILY_ID, "trials": len(FAMILY)}

    def ret(s, a, b):
        pa = _close_on_or_before(px[s], sdays[s], a) if s in px else None
        pb = _close_on_or_before(px[s], sdays[s], b) if s in px else None
        if pa is None or pb is None or pa <= 0:
            return None
        return pb / pa - 1

    def vol(s, d):
        ser, sd = px[s], sdays[s]
        import bisect
        j = bisect.bisect_right(sd, d)
        if j < 253:
            return None
        c = [ser[x] for x in sd[j - 253:j]]
        r = [math.log(c[i + 1] / c[i]) for i in range(252) if c[i] > 0 and c[i + 1] > 0]
        if len(r) < 200:
            return None
        m = sum(r) / len(r)
        return math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))

    books = {k: {"rets": [], "w": {}, "changes": 0, "names": []} for k in FAMILY}
    bench = {"SPY": [], "EW-members": [], "BIL": []}
    dates, coverage = [], {}
    for i in range(12, len(ends) - 1):
        d, nxt = ends[i], ends[i + 1]
        mem = members_on(rows, d)
        have = [s for s in mem if s in px and sdays[s] and sdays[s][0] <= ends[i - 12] and d in px[s]]
        y = d[:4]
        cov = coverage.setdefault(y, [0, 0])
        cov[0] += len(have)
        cov[1] += len(mem)
        mom = {s: ret(s, ends[i - 12], ends[i - 1]) for s in have}
        mom = {s: v for s, v in mom.items() if v is not None}
        vols = {s: vol(s, d) for s in have}
        vols = {s: v for s, v in vols.items() if v is not None}
        both = [s for s in mom if s in vols]
        rk_m = {s: r for r, s in enumerate(sorted(both, key=lambda s: -mom[s]))}
        rk_v = {s: r for r, s in enumerate(sorted(both, key=lambda s: vols[s]))}
        picks = {
            "E1-momentum": sorted(mom, key=lambda s: -mom[s])[:TOP_N],
            "E2-low-vol": sorted(vols, key=lambda s: vols[s])[:TOP_N],
            "E3-mom-lowvol": sorted(both, key=lambda s: (rk_m[s] + rk_v[s]) / 2)[:TOP_N],
        }
        spy_hist = [spy[e] for e in ends[i - 9:i + 1]]
        trend_up = spy[d] > sum(spy_hist) / len(spy_hist)
        picks["E4-momentum-trend"] = picks["E1-momentum"] if trend_up else ["BIL"]
        fwd = {}
        for s in set(sum(picks.values(), [])) | set(have):
            r = ret(s, d, nxt)
            fwd[s] = r
        bil = ret("BIL", d, nxt) or 0.0
        dates.append(nxt)
        bench["SPY"].append(ret("SPY", d, nxt) or 0.0)
        ew = [fwd[s] for s in have if fwd.get(s) is not None]
        bench["EW-members"].append(sum(ew) / len(ew) if ew else 0.0)
        bench["BIL"].append(bil)
        for k, names in picks.items():
            b = books[k]
            w = {s: 1 / len(names) for s in names} if names else {}
            turn = sum(abs(w.get(s, 0) - b["w"].get(s, 0)) for s in set(w) | set(b["w"]))
            if set(w) != set(b["w"]):
                b["changes"] += 1
            r = sum(wt * (fwd.get(s) if fwd.get(s) is not None else (bil if s == "BIL" else 0.0)) for s, wt in w.items())
            b["rets"].append(r - COST * turn)
            b["w"], b["names"] = w, names
    rf = bench["BIL"]
    srs = [research.sharpe(books[k]["rets"], rf) for k in FAMILY] if dates else []
    results = {}
    for k in list(FAMILY) + ["SPY", "EW-members"]:
        r = books[k]["rets"] if k in FAMILY else bench[k]
        if len(r) < 24:
            continue
        cut = int(len(r) * 0.7)
        eq = 1.0
        for a in r:
            eq *= 1 + a
        res = {"months": len(r), "from": dates[0], "to": dates[-1], "cagr": eq ** (12 / len(r)) - 1,
               "sharpe_ann": research.sharpe(r, rf) * math.sqrt(12),
               "oos_sharpe_ann": research.sharpe(r[cut:], rf[cut:]) * math.sqrt(12),
               "max_drawdown": research.max_drawdown(r)}
        if k in FAMILY:
            b = books[k]
            res["changes"] = b["changes"]
            res["holdings_now"] = b["names"][:TOP_N]
            res["deflated_sharpe_family"] = research.deflated_sharpe(r, srs, rf)
            res["deflated_sharpe"] = research.deflated_sharpe(r, srs, rf, n_trials=research.REPO_WIDE_TRIALS + len(research.FAMILY) + len(FAMILY))
            fails = [g for g, bad in (("oos_sharpe", res["oos_sharpe_ann"] < research.GATES["oos_sharpe"]),
                                      ("deflated_sharpe", res["deflated_sharpe"] < research.GATES["deflated_sharpe"]),
                                      ("max_drawdown", res["max_drawdown"] > research.GATES["max_drawdown"]),
                                      ("min_changes", res["changes"] < research.GATES["min_changes"])) if bad]
            res["gate"] = "PASS" if not fails else "FAIL: " + ", ".join(fails)
            res["rule"] = FAMILY[k]
        results[k] = res
    cov = {y: round(a / b, 3) if b else None for y, (a, b) in coverage.items()}
    return {"family": reg["family"], "trials": reg["trials"], "data_through": dates[-1] if dates else None,
            "universe": "S&P 500, point in time", "coverage_by_year": cov, "results": results,
            "passed": [k for k in FAMILY if results.get(k, {}).get("gate") == "PASS"],
            "ran": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def _register(path=research.REGISTRY) -> dict:
    text = json.dumps(FAMILY, sort_keys=True) + json.dumps(research.GATES, sort_keys=True) + START + str(TOP_N) + str(COST)
    h = hashlib.sha256(text.encode()).hexdigest()
    old = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    for e in old:
        if e["family"] == FAMILY_ID:
            if e["hash"] != h:
                raise RuntimeError(f"{FAMILY_ID} changed after registration: register a new family id instead")
            return e
    e = {"family": FAMILY_ID, "registered": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "trials": len(FAMILY), "hash": h, "rules": FAMILY}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(e) + "\n")
    return e


# ------------------------------------------------------------------ report
def note(res: dict) -> str:
    pct = lambda v: f"{v:+.1%}" if isinstance(v, (int, float)) else "n/a"  # noqa: E731
    lines = ["---", "categories:", "  - \"[[Bot docs]]\"", "tags: [firm, research, equities]", "---",
             "# Stock Research (Stage 1: S&P 500)", "",
             f"Research only, paper only: nothing here places orders. Family **{res['family']}**, "
             f"{res['trials']} rules registered before testing. Data through {res.get('data_through')}. "
             f"Universe: {res['universe']}.", "",
             "| Rule | CAGR | Sharpe | Out-of-sample Sharpe | Worst drop | Deflated Sharpe (family / of record) | Gate |",
             "|---|---|---|---|---|---|---|"]
    for k, r in res["results"].items():
        ds = (f"{r['deflated_sharpe_family']:.3f} / {r['deflated_sharpe']:.3f}" if "deflated_sharpe" in r else "benchmark")
        lines.append(f"| {k} | {pct(r['cagr'])} | {r['sharpe_ann']:.2f} | {r['oos_sharpe_ann']:.2f} | "
                     f"{r['max_drawdown']:.1%} | {ds} | {r.get('gate', '')} |")
    cov = ", ".join(f"{y}: {v:.0%}" for y, v in sorted(res["coverage_by_year"].items()) if v is not None)
    lines += ["", "## How honest is this?", "",
              f"Share of each year's index members with free price data: {cov}. Missing members are mostly stocks "
              "that were later bought out, went bust or changed ticker, so these results are flattered "
              "(survivorship bias). Stage 2 cross-checks on QuantConnect's free survivorship-free data before any "
              "rule can be proposed for paper trading.", "",
              "Gates: out-of-sample Sharpe at least 0.3 on the last 30% of months, deflated Sharpe at least 0.95, "
              "worst drop at most 25%, at least 10 changes. Costs: 10 bps per unit of turnover. A pass only makes a "
              "rule a candidate: paper trading still needs Oliver's written OK.", ""]
    for k in FAMILY:
        r = res["results"].get(k)
        if r:
            lines.append(f"- **{k}**: {r['rule']} Holds now: {', '.join(r['holdings_now'][:12])}{' …' if len(r['holdings_now']) > 12 else ''}")
    return "\n".join(lines) + "\n"


def main() -> int:
    with urllib.request.urlopen(MEMBERS_URL, timeout=60) as r:
        rows = parse_members(r.read().decode())
    syms = set()
    for d, s in rows:
        if d >= START:
            syms |= s
    syms |= {"SPY", "BIL"}
    px = fetch_daily(sorted(syms))
    res = run(px, rows)
    res["symbols_requested"], res["symbols_with_data"] = len(syms), len(px)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    NOTES.mkdir(parents=True, exist_ok=True)
    (NOTES / "05 - Stock Research.md").write_text(note(res))
    print(json.dumps({k: v.get("gate", "benchmark") for k, v in res["results"].items()}, indent=1))
    print("coverage", res["coverage_by_year"], "symbols", len(px), "of", len(syms))
    return 0
