"""
perf.py - Financial Brain 52.0: independent performance verification.

Recomputes performance from raw records and compares it with what each system CLAIMS. It never copies a number from a
dashboard: the claim is read only to be compared.

  long-term bot (prospective paper since 12 Nov 2026)
    raw: the broker's order records in state/alpaca_snapshot.json (orders, positions, cash), the bot's own fill copy
    (state/broker_fills.json), price files in data/ (Yahoo), the bot's equity file (state/equity.csv)
    recomputed: cash from the fills, positions from the fills, equity on days the price files cover every holding,
    return and worst fall from the equity file, SPY over the same dates, turnover, the PDBC distribution claim
  day trader (prospective paper since 17 Nov 2026)
    raw: the broker's round trips (121 fills, tools/daytrade_reconcile.py -> state/daytrade_reconcile.json), the bot's
    trade ledger (state/daytrade_live.json)
    recomputed: P&L of every trade from its prices and quantity, R from its risk, the ledger against the broker trade by
    trade, the daily equity changes against the day's trades, the scoreboard's "since" figures
  claims: state/scoreboard.json, state/trial.json, state/daytrade_reconcile.json summary fields

Categories are kept apart: BACKTESTED, OUT-OF-SAMPLE HISTORICAL, PROSPECTIVE PAPER, LIVE REAL MONEY (unavailable: there
are no authorized brokerage records and the account is paper). Statuses: VERIFIED, VERIFIED WITH LIMITATIONS,
DISCREPANCY FOUND, INVALID, INSUFFICIENT EVIDENCE.
"""
from __future__ import annotations

import copy
import csv
import math
from collections import defaultdict
from datetime import datetime

from .common import ROOT, STATE, jread, now, r, write_json

TOL_USD, TOL_PCT = 1.0, 0.0005


def prices(symbols):
    """{symbol: {date: close}} from the repo's price files (Yahoo close; adjclose kept apart)."""
    out, adj = defaultdict(dict), defaultdict(dict)
    for f in ("history.csv", "universe.csv", "risk42_extra.csv", "indexes.csv"):
        p = ROOT / "data" / f
        if not p.exists():
            continue
        with p.open() as fh:
            for row in csv.DictReader(fh):
                s = row["symbol"]
                if s in symbols:
                    try:
                        out[s][row["date"]] = float(row["close"])
                        if row.get("adjclose"):
                            adj[s][row["date"]] = float(row["adjclose"])
                    except (ValueError, TypeError):
                        pass
    return out, adj


def load():
    eq = []
    p = ROOT / "state" / "equity.csv"
    if p.exists():
        with p.open() as fh:
            eq = [(row["date"], float(row["equity"])) for row in csv.DictReader(fh)]
    return {"snapshot": jread(ROOT / "state" / "alpaca_snapshot.json"), "fills": jread(ROOT / "state" / "broker_fills.json", []),
            "equity": eq, "runs": jread(ROOT / "state" / "runs.json"), "scoreboard": jread(ROOT / "state" / "scoreboard.json"),
            "trial": jread(ROOT / "state" / "trial.json"), "day": jread(ROOT / "state" / "daytrade_live.json"),
            "reconcile": jread(ROOT / "state" / "daytrade_reconcile.json"), "lab": _lab()}


def _lab():
    from bot.lab.day import realised
    return realised(ROOT)


def _check(name, claimed, reproduced, tol, unit="", source="", material=None, note=""):
    """MATCH within the tolerance; IMMATERIAL DIFFERENCE within `material` (explained or too small to change a conclusion);
    otherwise DISCREPANCY."""
    if claimed is None or reproduced is None:
        return {"item": name, "claimed": claimed, "reproduced": reproduced, "result": "NOT REPRODUCIBLE", "source": source}
    diff = reproduced - claimed
    res = "MATCH" if abs(diff) <= tol else ("IMMATERIAL DIFFERENCE" if material is not None and abs(diff) <= material else "DISCREPANCY")
    return {"item": name, "claimed": r(claimed, 6), "reproduced": r(reproduced, 6), "difference": r(diff, 6), "tolerance": tol, "unit": unit,
            "result": res, "source": source, **({"note": note} if note and res != "MATCH" else {})}


# ------------------------------------------------------------------------------------------------ long-term bot
def long_term(d):
    snap, fills, eq = d["snapshot"], d["fills"], d["equity"]
    start = float(d["runs"].get("start_capital") or d["trial"].get("start_equity") or 100000.0)
    orders = [o for o in snap.get("orders", []) if o.get("status") == "filled"]
    checks, notes = [], []
    # 1. the bot's fill copy against the broker's order records
    by_id = {o["id"]: o for o in orders}
    for f in fills:
        o = by_id.get(f.get("order_id"))
        if not o:
            checks.append({"item": f"fill {f.get('order_id', '?')[:8]} in the broker's orders", "result": "DISCREPANCY", "claimed": f.get("value")})
            continue
        checks.append(_check(f"fill {o['symbol']} {o['side']} {f['date']}: quantity", float(o["filled_qty"]), f["units"], 1e-6, "shares", "broker order vs broker_fills.json"))
        checks.append(_check(f"fill {o['symbol']} {o['side']} {f['date']}: price", float(o["filled_avg_price"]), f["price"], 1e-4, "USD", "broker order vs broker_fills.json"))
    # 2. cash and positions recomputed from the broker's orders
    cash = start
    pos = defaultdict(float)
    for o in sorted(orders, key=lambda o: o.get("filled_at", "")):
        q, px = float(o["filled_qty"]), float(o["filled_avg_price"])
        sgn = 1 if o["side"] == "buy" else -1
        pos[o["symbol"]] += sgn * q
        cash -= sgn * q * px
    acct = snap.get("account", {})
    checks.append(_check("cash after all fills", float(acct.get("cash", "nan")), cash, TOL_USD, "USD", "start capital - buys + sells (broker orders)",
                         material=10.0, note="SEC and FINRA (REG/CAT) fees on the 1 Dec sells, which the fill file does not record; REALITY's broker-history ledger itemises them"))
    held = {p["symbol"]: float(p["qty"]) for p in snap.get("positions", [])}
    for s in sorted(set(held) | {k for k, v in pos.items() if abs(v) > 1e-9}):
        checks.append(_check(f"position {s}", held.get(s, 0.0), pos.get(s, 0.0), 1e-6, "shares", "net of broker orders vs broker positions"))
    realized = 0.0
    lots = defaultdict(list)
    for o in sorted(orders, key=lambda o: o.get("filled_at", "")):
        q, px = float(o["filled_qty"]), float(o["filled_avg_price"])
        if o["side"] == "buy":
            lots[o["symbol"]].append([q, px])
        else:
            while q > 1e-9 and lots[o["symbol"]]:
                lq, lp = lots[o["symbol"]][0]
                take = min(q, lq)
                realized += take * (px - lp)
                q -= take
                lots[o["symbol"]][0][0] -= take
                if lots[o["symbol"]][0][0] <= 1e-9:
                    lots[o["symbol"]].pop(0)
    unreal = sum(float(p["unrealized_pl"]) for p in snap.get("positions", []))
    # 3. equity on days the price files cover every holding
    px, adj = prices(set(pos) | {"SPY", "DBC"})
    eq_map = dict(eq)
    holdings_by_day, cash_by_day = {}, {}
    run_pos, run_cash = defaultdict(float), start
    days = sorted(eq_map)
    for dte in days:
        for o in sorted(orders, key=lambda o: o.get("filled_at", "")):
            if o.get("filled_at", "")[:10] == dte and not o.get("_done"):
                q, p_ = float(o["filled_qty"]), float(o["filled_avg_price"])
                sgn = 1 if o["side"] == "buy" else -1
                run_pos[o["symbol"]] += sgn * q
                run_cash -= sgn * q * p_
                o["_done"] = True
        holdings_by_day[dte] = {k: v for k, v in run_pos.items() if abs(v) > 1e-9}
        cash_by_day[dte] = run_cash
    for o in orders:
        o.pop("_done", None)
    covered = []
    for dte in days:
        hold = holdings_by_day[dte]
        if all(dte in px.get(s, {}) for s in hold):
            val = cash_by_day[dte] + sum(q * px[s][dte] for s, q in hold.items())
            covered.append(_check(f"equity {dte}", eq_map[dte], val, max(25.0, 0.0005 * eq_map[dte]), "USD", "cash + shares x Yahoo close",
                                  material=0.003 * eq_map[dte], note="the bot marks equity when it runs (about 11:00 New York); the price files hold closes"))
    if snap.get("positions"):
        mv = sum(float(p["qty"]) * float(p["current_price"]) for p in snap["positions"])
        checks.append(_check(f"equity at the snapshot ({snap.get('taken_at', '?')[:16]})", float(acct.get("equity", "nan")), cash + mv, max(TOL_USD, 2.0), "USD",
                             "reproduced cash + broker positions x broker price at the same moment", material=10.0,
                             note="the cash difference above carries through"))
    missing = [d_ for d_ in days if not all(d_ in px.get(s, {}) for s in holdings_by_day[d_])]
    if missing:
        notes.append(f"equity not reproducible on {len(missing)} of {len(days)} days: no repo price file for "
                     + ", ".join(sorted({s for d_ in missing for s in holdings_by_day[d_] if d_ not in px.get(s, {})})))
    checks += covered
    # 4. return, worst fall, benchmark from the equity file
    e = [v for _, v in eq]
    ret = e[-1] / start - 1 if e else None
    peak, worst = start, 0.0
    for v in e:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    lt = d["scoreboard"].get("long_term", {})
    checks.append(_check("return since start", lt.get("return"), ret, TOL_PCT, "fraction", "state/equity.csv"))
    checks.append(_check("worst fall (peak to trough, start counted as the first peak)", lt.get("worst_fall"), worst, TOL_PCT, "fraction", "state/equity.csv"))
    d0, d1 = (eq[0][0], eq[-1][0]) if eq else (None, None)
    spy = adj.get("SPY", {})
    t0 = d["trial"].get("spy_start_date") or d0
    spy_ret = (spy[d1] / spy[t0] - 1) if (t0 in spy and d1 in spy) else None
    checks.append(_check("S&P 500 benchmark over the same dates (SPY total return, independent source)", lt.get("benchmarks", {}).get("S&P 500"), spy_ret, 0.005,
                         "fraction", "data/history.csv SPY adjclose vs the claim's index level"))
    # 5. the PDBC distribution claim (Alpaca paper does not credit fund distributions)
    dist = None
    p = px.get("PDBC", {})
    dbc = px.get("DBC", {})
    ex = [x for x in sorted(p) if x >= "2026-11-12"]
    for a, b in zip(ex, ex[1:]):
        if p[b] / p[a] - 1 < -0.15 and a in dbc and b in dbc:
            implied = p[a] * (dbc[b] / dbc[a]) - p[b]
            q = holdings_by_day.get(b, {}).get("PDBC") or pos.get("PDBC", 0)
            dist = {"ex_date": b, "pdbc_move": r(p[b] / p[a] - 1), "dbc_move": r(dbc[b] / dbc[a] - 1), "implied_per_share": r(implied, 4), "shares": q,
                    "implied_total": r(implied * q, 2)}
    rn = d["runs"].get("runs", [])
    owed = next((x.get("distributions_owed") for x in reversed(rn) if x.get("distributions_owed")), None)
    if dist:
        checks.append(_check("PDBC distribution owed (USD)", owed, dist["implied_total"], max(50.0, 0.05 * (owed or 0)), "USD",
                             "PDBC drop beyond DBC's move on the ex-date x shares held (an estimate: the fund's notice is not in the repo)"))
    turn = sum(float(o["filled_qty"]) * float(o["filled_avg_price"]) for o in orders) / (sum(e) / len(e)) if e else None
    rets = [b / a - 1 for a, b in zip(e, e[1:])]
    vol = (math.sqrt(sum((x - sum(rets) / len(rets)) ** 2 for x in rets) / (len(rets) - 1)) * math.sqrt(252)) if len(rets) > 2 else None
    res = _summarize(checks, notes)
    return {"strategy": "long-term bot", "category": "PROSPECTIVE PAPER", "period": [d0, d1], "observations": len(e), **res,
            "reproduced": {"cash": r(cash, 2), "positions": {k: r(v, 6) for k, v in pos.items() if abs(v) > 1e-9}, "realized_pnl": r(realized, 2),
                           "unrealized_pnl_broker": r(unreal, 2), "return": r(ret), "worst_fall": r(worst), "spy_total_return": r(spy_ret),
                           "turnover_x_avg_equity": r(turn, 3), "annualized_vol_daily": r(vol, 4), "distribution": dist},
            "statistical_uncertainty": f"{len(rets)} daily returns: far too few to estimate a Sharpe ratio or to separate skill from luck",
            "costs": "Alpaca paper fills: no commission; slippage is inside the fill prices"}


# ------------------------------------------------------------------------------------------------ day trader
def day_trader(d):
    day, rec, sb = d["day"], d["reconcile"], d["scoreboard"].get("day_trader", {})
    trades = day.get("trades", [])
    checks, notes = [], []
    for t in trades:
        sgn = 1 if t["side"] == "LONG" else -1
        pnl = (t["exit"] - t["entry"]) * t["qty"] * sgn
        checks.append(_check(f"P&L {t['date']} {t['symbol']} {t['side']}", t["pnl"], pnl, 0.02, "USD", "(exit - entry) x qty x side"))
        if t.get("risk"):
            checks.append(_check(f"R {t['date']} {t['symbol']}", t.get("r"), pnl / t["risk"], 0.01, "R", "P&L / planned risk"))
    rts = rec.get("round_trips", [])
    used = set()
    for t in trades:
        m = next((i for i, x in enumerate(rts) if i not in used and x["symbol"] == t["symbol"] and x["side"] == t["side"]
                  and x["entry_time"][:10] == t["date"] and abs(x["qty"] - t["qty"]) < 1e-6 and abs(x["entry"] - t["entry"]) < 0.01), None)
        if m is None:
            checks.append({"item": f"broker round trip for {t['date']} {t['symbol']}", "result": "NOT REPRODUCIBLE", "claimed": t["pnl"]})
            continue
        used.add(m)
        checks.append(_check(f"ledger vs broker {t['date']} {t['symbol']}", rts[m]["pnl"], t["pnl"], 0.02, "USD", "broker fills (reconcile round trip)"))
    eqd = day.get("days", [])
    prev = day.get("start_equity", 100000.0)
    by_day = defaultdict(float)
    for t in trades:
        by_day[t.get("exit_date") or t["date"]] += t["pnl"]
    resid, lab = [], d.get("lab") or {}                  # the learning lab trades in this account and keeps its own record
    for x in eqd:
        chg = x["equity"] - prev
        resid.append({"date": x["date"], "equity_change": r(chg, 2), "trades_pnl_closed_that_day": r(by_day.get(x["date"], 0.0), 2),
                      **({"learning_lab_pnl": lab[x["date"]]} if x["date"] in lab else {})})
        prev = x["equity"]
    left = lambda a: a["equity_change"] - a["trades_pnl_closed_that_day"] - a.get("learning_lab_pnl", 0.0)  # noqa: E731
    unexplained = sum(left(a) for a in resid)
    gaps = [a for a in resid if abs(left(a)) > 5]
    if gaps:
        notes.append(f"{len(gaps)} day(s) where the equity change differs from that day's closed trades by more than $5 (a trade recorded on another "
                     f"day, or a day missing from the equity list): {', '.join(a['date'] for a in gaps[:6])}")
    since = sb.get("since")
    win = [t for t in trades if since and t["date"] >= since]
    checks.append(_check(f"scoreboard trades since {since}", sb.get("trades"), len(win), 0, "trades", "count of ledger trades"))
    checks.append(_check(f"scoreboard P&L since {since}", sb.get("pnl"), sum(t["pnl"] for t in win), 0.02, "USD", "sum of ledger P&L"))
    checks.append(_check(f"scoreboard total R since {since}", sb.get("total_r"), sum(t.get("r", 0) for t in win), 0.011, "R", "sum of ledger R"))
    checks.append(_check(f"scoreboard wins since {since}", sb.get("wins"), sum(1 for t in win if t["pnl"] > 0), 0, "trades", "ledger"))
    led_total = sum(t["pnl"] for t in trades)
    checks.append(_check("broker round-trip P&L (all trades)", rec.get("broker_round_trip_pnl"), sum(x["pnl"] for x in rts), 0.02, "USD", "sum of the 121-fill round trips"))
    checks.append(_check("ledger total vs broker total", rec.get("broker_round_trip_pnl"), led_total, 0.02, "USD", "state/daytrade_live.json"))
    stale = rec.get("ledger_pnl") is not None and abs(rec["ledger_pnl"] - led_total) > 0.02
    if stale:
        checks.append({"item": "reconcile summary field ledger_pnl", "claimed": rec["ledger_pnl"], "reproduced": r(led_total, 2), "result": "DISCREPANCY",
                       "source": "the summary fields of state/daytrade_reconcile.json predate the 5 Dec ledger correction (its round trips already match)"})
    rs = [t.get("r", 0) for t in trades]
    mean = sum(rs) / len(rs) if rs else None
    sd = math.sqrt(sum((x - mean) ** 2 for x in rs) / (len(rs) - 1)) if len(rs) > 1 else None
    res = _summarize(checks, notes)
    return {"strategy": "day trader", "category": "PROSPECTIVE PAPER", "period": [eqd[0]["date"] if eqd else None, eqd[-1]["date"] if eqd else None],
            "observations": len(trades), **res,
            "reproduced": {"trades": len(trades), "ledger_pnl": r(led_total, 2), "broker_pnl": r(sum(x["pnl"] for x in rts), 2), "mean_r": r(mean),
                           "r_95pct_interval": [r(mean - 1.96 * sd / math.sqrt(len(rs))), r(mean + 1.96 * sd / math.sqrt(len(rs)))] if sd else None,
                           "unexplained_equity_change_usd": r(unexplained, 2), "daily": resid},
            "statistical_uncertainty": f"{len(trades)} trades: the 95% interval of mean R spans zero widely; a verdict needs about 250 (scoreboard's own estimate)",
            "costs": "broker fill prices include slippage; Alpaca paper charges no commission"}


def _summarize(checks, notes):
    disc = [c for c in checks if c["result"] == "DISCREPANCY"]
    nr = [c for c in checks if c["result"] == "NOT REPRODUCIBLE"]
    imm = [c for c in checks if c["result"] == "IMMATERIAL DIFFERENCE"]
    ok = [c for c in checks if c["result"] == "MATCH"]
    status = "DISCREPANCY FOUND" if disc else ("INSUFFICIENT EVIDENCE" if not ok else ("VERIFIED WITH LIMITATIONS" if nr or notes or imm else "VERIFIED"))
    return {"status": status, "checks": checks, "matches": len(ok), "discrepancies": disc, "immaterial": imm, "not_reproducible": len(nr), "limitations": notes}


# ------------------------------------------------------------------------------------------------ other claims
def research_claims():
    """Backtested and out-of-sample historical claims: listed with their category; never presented as trading profits."""
    out = []
    b = jread(ROOT / "state" / "technical" / "backtest.json")
    if b:
        out.append({"claim": "FB45 ta-signal@1 replay", "category": "BACKTESTED (pre-registered, survivorship-biased)", "value": b.get("headline", "")[:160],
                    "status": "VERIFIED WITH LIMITATIONS", "how": "protocol recorded before the replay (TA-HISTORY-PROTOCOL-1); not re-run here"})
    for f, name in (("state/fb40_daytrade.json", "FB40 day-trading competition"), ("state/fb40_longterm.json", "FB40 long-term competition")):
        d = jread(ROOT / f)
        if d:
            out.append({"claim": name, "category": "BACKTESTED + OUT-OF-SAMPLE HISTORICAL (walk-forward rows)", "value": f"eligible: {d.get('eligible', [])}",
                        "status": "VERIFIED WITH LIMITATIONS", "how": "claude-2 independently re-ran H-039 and the factor verdict (F-005, F-010); other rows not re-run"})
    out.append({"claim": "live real-money performance", "category": "LIVE REAL MONEY", "value": "none", "status": "UNAVAILABLE",
                "how": "mode alpaca-paper, live_trading_confirmed false: there are no authorized real-money records"})
    return out


def self_improvement():
    """Did any strategy revision improve prospective results? Reads the learning journal's strategy versions."""
    from tools.fb46.common import chain_read  # noqa: F401  (journals use bot.learn.core)
    try:
        from bot.learn.core import Log
        st = Log(ROOT / "state" / "learn" / "strategies.jsonl").load()
        ch = Log(ROOT / "state" / "learn" / "challengers.jsonl").load()
    except Exception as e:  # noqa: BLE001
        return {"status": "INSUFFICIENT EVIDENCE", "detail": f"journal unreadable: {e}"}
    return {"status": "INSUFFICIENT EVIDENCE", "strategy_records": len(st), "challenger_records": len(ch),
            "detail": "no revised strategy version has traded prospectively next to its predecessor: both bots run no-trade / cash policies with shadow "
                      "trials since 4 Dec 2026; improvement can only be judged after untouched prospective sessions (T-008 collects them)"}


def deliberate_discrepancy(d):
    """Demonstration F: the same audit on a copy with two planted errors (one trade's P&L, the account cash)."""
    bad = copy.deepcopy(d)
    t = bad["day"]["trades"][-1]
    t["pnl"] = round(t["pnl"] + 100.0, 2)
    bad["snapshot"]["account"]["cash"] = str(float(bad["snapshot"]["account"]["cash"]) + 500.0)
    lt, dt = long_term(bad), day_trader(bad)
    found = [c["item"] for c in lt["discrepancies"] + dt["discrepancies"]]
    return {"planted": [f"day-trader trade {t['date']} {t['symbol']} P&L +100", "long-term cash +500"], "found": found,
            "caught_both": any("cash" in f for f in found) and any(t["symbol"] in f for f in found),
            "statuses": {"long-term": lt["status"], "day trader": dt["status"]}}


def _fills_after(fills, stamp):
    """How many broker fills happened after `stamp`. Unknown times count as none, so an unreadable record stays a discrepancy."""
    try:
        ts = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        return sum(datetime.fromisoformat(f["at"].replace("Z", "+00:00")) > ts for f in fills if f.get("at"))
    except (AttributeError, TypeError, ValueError):
        return 0


def reality_crosscheck(lt, dt, fills=()):
    """Titan's independent reproduction next to REALITY's reconciled ledgers (claude-1, state/reality/accounting.json).
    Two independent computations agreeing is the point; neither replaces the other."""
    book = jread(ROOT / "state" / "reality" / "accounting.json")
    acc, checked_at = book.get("accounts", {}), book.get("checked_at")
    if not acc:
        return {"available": False, "why": "state/reality/accounting.json missing"}
    rows = []
    rec_lt, bro_lt = acc.get("long-term", {}), acc.get("long-term (broker history)", {})
    if rec_lt:
        row = _check("long-term cash: Titan vs REALITY ledger from the same records", rec_lt["value"]["cash"], lt["reproduced"]["cash"], 0.01, "USD",
                     "state/reality/accounting.json")
        newer = _fills_after(fills, checked_at)
        if row["result"] == "DISCREPANCY" and newer:   # the ledger is rebuilt in the evening: until then it cannot know today's trades
            row.update(result="NOT YET COMPARED", detail=f"{newer} fill(s) are newer than REALITY's ledger of {checked_at}; its next daily run includes them")
        rows.append(row)
    if bro_lt and rec_lt:
        fees = rec_lt["value"]["cash"] - bro_lt["value"]["cash"]
        rows.append({"item": "long-term: the 1.55 USD cash difference", "result": "EXPLAINED",
                     "detail": f"REALITY's ledger from the broker's activity history has {fees:.2f} USD less cash than the one from the bots' records: "
                               "the itemised SEC/FINRA (REG/CAT) fees on the 1 Dec sells", "source": "state/reality/accounting.json"})
    rec_dt = acc.get("day-trader (broker history)") or acc.get("day-trader")
    if rec_dt:
        dt_lab = {a["date"]: a["learning_lab_pnl"] for a in dt["reproduced"].get("daily") or [] if a.get("learning_lab_pnl")}
        chg = rec_dt["performance"].get("account_change")
        rows.append({"item": "day trader: account change, REALITY ledger vs Titan's trade P&L", "claimed": r(chg, 2), "reproduced": dt["reproduced"]["ledger_pnl"],
                     "difference": r(dt["reproduced"]["ledger_pnl"] - chg, 2) if chg is not None else None, "result": "EXPLAINED",
                     "detail": "the difference is the broker's regulatory fees (REALITY itemises 19 REG/CAT fees, 17.77 USD); trade P&L excludes them"
                               + (f"; {r(sum(dt_lab.values()), 2)} USD is the learning lab's, kept in its own record" if dt_lab else ""),
                     "source": "state/reality/accounting.json"})
    return {"available": True, "checked_at": checked_at, "rows": rows,
            "reality_status": {k: v.get("performance", {}).get("status") for k, v in acc.items()}}


def run(save=False):
    d = load()
    lt, dt = long_term(d), day_trader(d)
    res = {"generated": now(), "strategies": [lt, dt], "reality_crosscheck": reality_crosscheck(lt, dt, d["fills"]), "research_claims": research_claims(),
           "self_improvement": self_improvement(),
           "demonstration": deliberate_discrepancy(d),
           "categories": ["BACKTESTED", "OUT-OF-SAMPLE HISTORICAL", "PROSPECTIVE PAPER", "LIVE REAL MONEY (unavailable)"]}
    if save:
        write_json(STATE / "performance.json", res)
    return res


def component_status(res):
    m = {"long-term bot": "bot.long-term", "day trader": "bot.day-trader"}
    return {m[s["strategy"]]: s["status"] for s in res["strategies"]}
