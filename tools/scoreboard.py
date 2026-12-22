"""
scoreboard.py - is each bot doing what its research said it would? And is it ready for real money?

  1. Honest expectation for the day trader: the backtest's +0.084R per trade was picked as the best of 57 tested
     variants, so part of it is luck. The deflated expectation removes what the best of 57 pure-noise variants
     would have shown with the same number of trades (expected maximum of N noise Sharpe ratios, Bailey &
     Lopez de Prado). Variants share the same data, so the true number of independent tries is lower and this
     haircut is on the cautious side.
  2. Live verdict for the day trader under the current rules (since 30 Nov 2026): average R so far against the
     95% band around the deflated expectation -> too early / in line / worse than the backtest / better.
  3. The long-term bot against the S&P 500, Nasdaq and Dow since the trial began.
  4. The old go-live gate (fixed quarter 1 Dec 2026 - 26 Feb 2027), retired by the owner on 14 Dec 2026 and kept as a
     record. Whether the real-money quarter has started comes from the go-live check (tools/golive), never from here.

Writes state/scoreboard.json and "19 - Scoreboard.md". Never trades. Run: python tools/scoreboard.py
"""
from __future__ import annotations

import json
import math
import statistics as stt
import sys
from datetime import date, timedelta
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
S = ROOT / "state"
OUT = S / "scoreboard.json"
NOTE = ROOT / "19 - Scoreboard.md"

RULES_SINCE = "2026-11-30"                     # current day-trading rules live since
LIVE_RULE = "Live rule now, target 3.0x range"
QUARTER = ("2026-12-01", "2027-02-26")          # the RETIRED fixed quarter: only the old checklist still uses it
REVIEW_ON = "2027-03-01"
HOLIDAYS = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
            "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}   # NYSE full closures
MIN_TRADES = 30                                  # below this a verdict is noise
LT_WORST_FALL = -0.176                           # CORE backtest, worst month-end fall 1987-2026 (H-008)
GAMMA = 0.5772156649


def _j(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}


def trading_days(a: str, b: str) -> list:
    d, e, out = date.fromisoformat(a), date.fromisoformat(b), []
    while d <= e:
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def deflate(orb: dict) -> dict:
    """Deflated expectation of the live rule, given every variant tested in state/orb_research.json."""
    rows = orb.get("rows") or []
    live = next((r for r in rows if r.get("name") == LIVE_RULE), None)
    if not live or not live["all"].get("t"):
        return {}
    a = live["all"]; n = a["n"]; sd = a["avg"] * math.sqrt(n) / a["t"]; sr = a["avg"] / sd
    trials = sum(1 for r in rows if r.get("all", {}).get("n"))
    z = NormalDist().inv_cdf
    sr_noise_sd = math.sqrt((1 + sr * sr / 2) / n)              # spread of a Sharpe estimate from n trades of pure noise
    sr0 = sr_noise_sd * ((1 - GAMMA) * z(1 - 1 / trials) + GAMMA * z(1 - 1 / (trials * math.e)))
    prob = NormalDist().cdf((sr - sr0) / sr_noise_sd)
    return {"variants_tested": trials, "backtest_avg_r": round(a["avg"], 4), "trade_sd_r": round(sd, 3), "backtest_trades": n,
            "luck_from_choosing_r": round(sr0 * sd, 4), "deflated_avg_r": round((sr - sr0) * sd, 4),
            "prob_edge_real": round(prob, 3)}


def day_trader(dt: dict, defl: dict) -> dict:
    tr = [t for t in dt.get("trades", []) if t.get("date", "") >= RULES_SINCE and t.get("r") is not None]
    rs = [float(t["r"]) for t in tr]
    n = len(rs); avg = stt.mean(rs) if rs else None
    sd = defl.get("trade_sd_r", 1.2); exp = defl.get("deflated_avg_r", 0.0); band = 1.96 * sd / math.sqrt(n) if n else None
    if n < MIN_TRADES:
        v, tone = f"too early: {n} trades under the current rules; a verdict needs {MIN_TRADES}+, a firm one about 250", "wait"
    elif avg < exp - band:
        v, tone = f"worse than the backtest: {avg:+.3f}R a trade is below the range expected ({exp - band:+.3f}R or better) - review the rules", "bad"
    elif avg > defl.get("backtest_avg_r", 0) + band:
        v, tone = f"better than the backtest ({avg:+.3f}R a trade) - most likely luck at this sample size", "good"
    else:
        v, tone = f"in line with the backtest: {avg:+.3f}R a trade, inside the expected range ({exp - band:+.3f} to {exp + band:+.3f}R)", "ok"
    pnl = sum(float(t.get("pnl") or 0) for t in tr)
    return {"since": RULES_SINCE, "trades": n, "avg_r": round(avg, 4) if avg is not None else None, "total_r": round(sum(rs), 2),
            "wins": sum(r > 0 for r in rs), "pnl": round(pnl, 2), "expected_r": exp, "band_r": round(band, 4) if band else None,
            "trades_for_firm_verdict": 250, "trades_to_prove_edge": math.ceil((1.96 * sd / exp) ** 2) if exp and exp > 0 else None,
            "verdict": v, "tone": tone}


def long_term(runs: dict, bm: dict, trial: dict) -> dict:
    rr = {}
    for r in runs.get("runs", []):
        if r.get("equity"):
            rr[r["date"]] = float(r["equity"])
    if not rr:
        return {}
    start = trial.get("start", min(rr)); start_eq = float(trial.get("start_equity") or 100000)
    d_last = max(rr); eq = rr[d_last]
    pk, worst = start_eq, 0.0
    for d in sorted(rr):
        pk = max(pk, rr[d]); worst = min(worst, rr[d] / pk - 1)
    out = {"since": start, "as_of": d_last, "return": round(eq / start_eq - 1, 4), "worst_fall": round(worst, 4), "benchmarks": {}}
    names = {"^GSPC": "S&P 500", "^IXIC": "Nasdaq", "^DJI": "Dow"}
    for k, nm in names.items():
        ser = [x for x in (bm.get("series") or {}).get(k, []) if x[0] >= start]
        upto = [x for x in ser if x[0] <= d_last]
        if len(upto) >= 2:
            out["benchmarks"][nm] = round(upto[-1][1] / upto[0][1] - 1, 4)
    sp = out["benchmarks"].get("S&P 500")
    out["vs_sp500"] = round(out["return"] - sp, 4) if sp is not None else None
    try:                    # fund payouts the paper broker never credits (bot/distributions.py): reported, never a risk input
        from bot import distributions as DIST
        led = DIST.load()
        ow = DIST.owed(d_last, led=led)
        if ow:
            pk_a, worst_a = start_eq, 0.0
            for d in sorted(rr):
                v = rr[d] + DIST.owed(d, led=led)
                pk_a = max(pk_a, v); worst_a = min(worst_a, v / pk_a - 1)
            out["payouts_owed"] = round(ow, 2)
            out["return_with_payouts"] = round((eq + ow) / start_eq - 1, 4)
            out["worst_fall_with_payouts"] = round(worst_a, 4)
    except Exception:  # noqa: BLE001
        pass
    return out


def gate(today: str, dtv: dict, lt: dict, costs: dict, halt: dict, dt: dict, runs: dict, comb: dict) -> dict:
    q0, q1 = QUARTER
    days = [d for d in trading_days(q0, min(q1, today)) if d < today]
    dt_days = {d["date"] for d in dt.get("days", [])}
    lt_days = {r["date"] for r in runs.get("runs", [])}
    miss_dt = [d for d in days if d not in dt_days]; miss_lt = [d for d in days if d not in lt_days]
    done = today >= REVIEW_ON
    qtr = [t for t in dt.get("trades", []) if q0 <= t.get("date", "") <= q1 and t.get("r") is not None]
    tot_r = sum(float(t["r"]) for t in qtr)
    rt_bp = (costs.get("all") or {}).get("avg_round_trip_bp")
    def c(name, ok, detail, final=True):
        if not final:
            return {"condition": name, "status": "met" if ok else "pending", "detail": detail}
        st = ("met" if ok else "not met") if done else ("pending" if ok else "not met so far")
        return {"condition": name, "status": st, "detail": detail}
    conds = [
        c("A full quarter of paper trading", done, f"{q0} to {q1}; review on {REVIEW_ON}; {len(days)} trading day{'s' if len(days) != 1 else ''} so far", final=False),
        c("Both bots ran every trading day (2 missed days at most)", len(miss_dt) <= 2 and len(miss_lt) <= 2,
          f"day trader missed {len(miss_dt)} ({', '.join(miss_dt[-4:]) or 'none'}); long-term bot missed {len(miss_lt)} ({', '.join(miss_lt[-4:]) or 'none'})"),
        c("Kill switch never tripped", not halt.get("halted"), "halted: " + halt.get("reason", "") if halt.get("halted") else "never tripped"),
        c("Day trader not worse than its backtest", dtv.get("tone") != "bad", dtv.get("verdict", "")),
        c("Day trader made money over the quarter, after costs", tot_r >= 0, f"{len(qtr)} trades, {tot_r:+.1f}R"),
        c("Real trading costs within the double-cost test (4 bp a round trip)", rt_bp is None or rt_bp <= 4,
          f"measured {rt_bp:.2f} bp" if rt_bp is not None else "no fills measured yet"),
        c("Long-term bot's worst fall inside its backtest's worst (-17.6%)", (lt.get("worst_fall") or 0) >= LT_WORST_FALL,
          f"worst fall so far {lt.get('worst_fall', 0):+.1%}"),
        c("Both bots together never 10% below their combined peak", (comb.get("drawdown") or 0) > -0.10,
          f"now {comb.get('drawdown', 0):+.1%} from the combined peak"),
    ]
    met = all(x["status"] in ("met", "pending") for x in conds)
    return {"quarter": QUARTER, "review_on": REVIEW_ON, "conditions": conds,
            "verdict": ("Ready for the owner to decide on a small real-money test" if done and met else
                        "Not ready: see the conditions not met" if (done or not met) else
                        "On track so far; the decision waits for the full quarter"),
            "note": "Passing means 'safe to try small', not 'proven': a quarter is about 55 day trades, far short of the "
                    "thousands needed to prove the edge. The owner decides; no agent ever switches on real money."}


def build(today: str | None = None) -> dict:
    today = today or date.today().isoformat()
    from bot import combined as CR
    defl = deflate(_j(S / "orb_research.json"))
    dt = _j(S / "daytrade_live.json"); runs = _j(S / "runs.json")
    dtv = day_trader(dt, defl)
    lt = long_term(runs, _j(S / "benchmarks.json"), _j(S / "trial.json"))
    costs = _j(S / "costs.json")
    dt_eq = (dt.get("days") or [{}])[-1].get("equity") or 0
    comb = CR.status(float(dt_eq)) if dt_eq else {}
    res = {"generated": today, "deflation": defl, "day_trader": dtv, "long_term": lt, "costs": {k: costs.get(k) for k in ("all", "verdict")},
           "combined": comb, "gate": gate(today, dtv, lt, costs, _j(S / "halt.json"), dt, runs, comb)}
    return res


def write_note(r: dict):
    from tools.golive.dashboard import quarter_now
    d, dv, lt, g = r["deflation"], r["day_trader"], r["long_term"], r["gate"]
    pc = lambda v: "—" if v is None else f"{v:+.1%}"  # noqa: E731
    icon = {"met": "✅", "pending": "⏳", "not met": "❌", "not met so far": "❌"}
    L = ["---", "type: scoreboard", "categories:", '  - "[[Bot docs]]"', f"updated: {r['generated']}", "generated: tools/scoreboard.py",
         "tags:", "  - trading-bot", "  - scoreboard", "---", "", "# 19 - Scoreboard", "",
         "Is each bot doing what its research said it would, and is it ready for real money? Rewritten after every trading day.", "",
         "## Day trader (rules since 30 Nov 2026)", "",
         f"> [!{'warning' if dv['tone'] == 'bad' else 'info'}] {dv['verdict'][0].upper() + dv['verdict'][1:]}", "",
         f"- Trades: {dv['trades']} ({dv['wins']} winners), average {dv['avg_r'] if dv['avg_r'] is not None else '—'}R, total {dv['total_r']:+.2f}R, ${dv['pnl']:,.0f}",
         f"- Honest expectation: **{d.get('deflated_avg_r', 0):+.3f}R a trade**. The backtest showed {d.get('backtest_avg_r', 0):+.3f}R, but it was the best of "
         f"{d.get('variants_tested', '?')} variants; about {d.get('luck_from_choosing_r', 0):+.3f}R of that is what choosing the best of that many would show by luck. "
         f"Chance the edge is real: {d.get('prob_edge_real', 0):.0%}.",
         f"- About {dv['trades_for_firm_verdict']} trades are needed to spot a rule clearly worse than its backtest, and about "
         f"{dv['trades_to_prove_edge'] or 0:,} to prove the edge exists at the honest expectation (about "
         f"{(dv['trades_to_prove_edge'] or 0) / 217:.0f} years at ~217 trades a year): the day trader can be watched for damage, not proven.", "",
         "## Long-term bot", "",
         f"- Since {lt.get('since')}: {pc(lt.get('return'))} (to {lt.get('as_of')}), worst fall {pc(lt.get('worst_fall'))}; "
         + ", ".join(f"{k} {pc(v)}" for k, v in lt.get("benchmarks", {}).items()), ""]
    if lt.get("payouts_owed"):          # the fair figure first, the broker's own second (owner, 22 Dec 2026)
        L[-2:] = [f"- Since {lt.get('since')}: **{pc(lt.get('return_with_payouts'))}** with fund payouts counted (to {lt.get('as_of')}), worst fall "
                  f"{pc(lt.get('worst_fall_with_payouts'))}; " + ", ".join(f"{k} {pc(v)}" for k, v in lt.get("benchmarks", {}).items()),
                  f"- The broker's own figure is {pc(lt.get('return'))}, worst fall {pc(lt.get('worst_fall'))}. It leaves out ${lt['payouts_owed']:,.0f} of fund "
                  "payouts (`state/distributions.json`): Alpaca's paper accounts do not pay dividends; a real account would. Risk limits "
                  "and the old checklist below use this lower figure.", ""]
    L += [
         "## Real trading costs", "", f"- {r['costs'].get('verdict') or 'not measured yet'} (from the day trader's fills; `tools/costs.py`)", "",
         "## Both bots together", "",
         f"- Combined equity ${r['combined'].get('combined_equity') or 0:,.0f}, {pc(r['combined'].get('drawdown'))} from the combined peak (limit -10%). "
         f"Long-term bot in US stocks: {r['combined'].get('lt_us_stock_share', 0):.0%}" + (" - long day trades at half risk." if r['combined'].get('same_direction_halving') else "."), "",
         "## Real money", "", quarter_now(), "", "The checks that decide it: [[00 - Go-Live Check]]", "",
         "## Old checklist (retired 14 Dec 2026, kept as a record)", "",
         "It counted a fixed quarter from a date on the calendar. You replaced that rule on 14 Dec 2026, so nothing here decides anything.", ""]
    L += [f"- {icon.get(c['status'], '•')} {c['condition']}: {c['detail']}" for c in g["conditions"]]
    L += ["", g["note"], "", "Related: [[A small sample cannot tell skill from luck]] · [[A rule picked from many tests will do worse live]] · [[PLAYBOOK]]", ""]
    NOTE.write_text("\n".join(L))


def main():
    r = build()
    OUT.write_text(json.dumps(r, indent=1))
    write_note(r)
    print(r["day_trader"]["verdict"]); print(r["gate"]["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
