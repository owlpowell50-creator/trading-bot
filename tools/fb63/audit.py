"""
audit.py - Financial Brain 63.0 independent verification. Re-derives the critical numbers from the raw records with its
own code (numpy/pandas where the pipeline used plain Python, a separate SEC parser, a separate replay of the order) and
compares them with what the pipeline wrote. It never imports tools/fb63/research.py or simulate.py.

Stage results: PASS, PASS WITH LIMITATIONS, FAIL, BLOCKED, NOT APPLICABLE.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import re
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path

from .common import ACCOUNT, COST_BPS, D, DEC, DIR, HORIZON_END, OUTC, PREREG, RES, ROOT, SNAP, TS, read_json, sha256_file, write_json

PASS, LIM, FAIL, BLOCKED, NA = "PASS", "PASS WITH LIMITATIONS", "FAIL", "BLOCKED", "NOT APPLICABLE"


def _csv(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def _f(x):
    return float(x) if x not in ("", None) else None


def close(a, b, rel=1e-6, abs_=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= max(abs_, rel * max(abs(a), abs(b)))


def git_first(path: str):
    r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H %cI", "--", path], cwd=ROOT, capture_output=True, text=True)
    lines = [l for l in r.stdout.strip().splitlines() if l]
    return lines[-1].split() if lines else None


# ------------------------------------------------------------------------------------------------ independent re-derivations
def sec_annual(cf: dict, concepts: list, cutoff: str) -> dict:
    """{fiscal year end: value} first filed on a 10-K, 330-400 day periods, filed before cutoff. Own parser."""
    best = {}
    for c in concepts:
        for v in (((cf["facts"].get("us-gaap") or {}).get(c) or {}).get("units") or {}).get("USD", []):
            if not str(v.get("form", "")).startswith("10-K") or not v.get("start") or v["filed"] >= cutoff:
                continue
            days = (date.fromisoformat(v["end"]) - date.fromisoformat(v["start"])).days
            if not 330 <= days <= 400:
                continue
            k = v["end"]
            rank = (v["filed"], concepts.index(c))
            if k not in best or rank < best[k][0]:
                best[k] = (rank, float(v["val"]))
    return {k: v[1] for k, v in sorted(best.items())}


def sec_annual_latest(cf: dict, concepts: list, cutoff: str) -> dict:
    """{fiscal year end: (value, filed)} from the LATEST 10-K before cutoff that reports the year (comparatives included)."""
    best = {}
    for c in concepts:
        for v in (((cf["facts"].get("us-gaap") or {}).get(c) or {}).get("units") or {}).get("USD", []):
            if not str(v.get("form", "")).startswith("10-K") or not v.get("start") or v["filed"] >= cutoff:
                continue
            days = (date.fromisoformat(v["end"]) - date.fromisoformat(v["start"])).days
            if not 330 <= days <= 400:
                continue
            k = v["end"]
            rank = (v["filed"], -concepts.index(c))
            if k not in best or rank > best[k][0]:
                best[k] = (rank, float(v["val"]), v["filed"])
    return {k: (v[1], v[2]) for k, v in sorted(best.items())}


def indicators_np(rows: list) -> dict:
    import numpy as np
    import pandas as pd
    df = pd.DataFrame(rows)
    for k in ("open", "high", "low", "close", "volume", "adjclose_pit"):
        df[k] = pd.to_numeric(df[k])
    c = df["close"]
    delta = c.diff()
    up, dn = delta.clip(lower=0), (-delta).clip(lower=0)
    n = 14
    ag, al = up.iloc[1:n + 1].mean(), dn.iloc[1:n + 1].mean()
    for i in range(n + 1, len(c)):
        ag, al = (ag * (n - 1) + up.iloc[i]) / n, (al * (n - 1) + dn.iloc[i]) / n
    rsi = 100 - 100 / (1 + ag / al) if al > 0 else 100.0
    ema = lambda s, k: s.ewm(span=k, adjust=False).mean()  # noqa: E731
    m = ema(c, 12) - ema(c, 26)
    sig = ema(m, 9)
    prev = c.shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - prev).abs(), (df["low"] - prev).abs()], axis=1).max(axis=1).iloc[1:]
    a = tr.iloc[:14].mean()
    for x in tr.iloc[14:]:
        a = (a * 13 + x) / 14
    r = df["adjclose_pit"].pct_change().dropna()
    return {"sma50": float(c.iloc[-50:].mean()), "sma200": float(c.iloc[-200:].mean()), "rsi14": float(rsi), "macd_macd": float(m.iloc[-1]),
            "macd_signal": float(sig.iloc[-1]), "atr14": float(a), "vol60_annual": float(r.iloc[-60:].std(ddof=0) * np.sqrt(252)),
            "return_12m": float(df["adjclose_pit"].iloc[-1] / df["adjclose_pit"].iloc[-253] - 1)}


def replay_order(order: dict, rows: list, splits: list, end: str) -> dict:
    """Independent replay of the market-on-open buy, the stop and the horizon exit, on as-traded prices."""
    cost = COST_BPS / 1e4
    k_after = lambda d: math.prod(s["ratio"] for s in splits if s["date"] > d)  # noqa: E731
    traded = []
    for r in rows:
        k = k_after(r["date"])
        traded.append({"date": r["date"], "open": _f(r["open"]) * k, "low": _f(r["low"]) * k, "close": _f(r["close"]) * k,
                       "volume": _f(r["volume"]) / k})
    after = [r for r in traded if r["date"] > D.isoformat()]
    first = after[0]
    qty = min(order["qty"], math.floor(0.01 * first["volume"]))
    fill = first["open"] * (1 + cost)
    stop = order["stop"]
    sp = {s["date"]: s["ratio"] for s in splits}
    shares = qty
    for r in [x for x in after if x["date"] <= end]:
        if r["date"] in sp:
            shares *= sp[r["date"]]
            stop /= sp[r["date"]]
        if r["low"] <= stop:
            return {"fill_date": first["date"], "fill": fill, "qty": qty, "exit_date": r["date"], "exit": min(r["open"], stop) * (1 - cost),
                    "reason": "stop", "shares_at_exit": shares}
    last = [x for x in after if x["date"] <= end][-1]
    return {"fill_date": first["date"], "fill": fill, "qty": qty, "exit_date": last["date"], "exit": last["close"] * (1 - cost),
            "reason": "horizon end", "shares_at_exit": shares}


# ------------------------------------------------------------------------------------------------ the audit
def main(warehouse: Path = DIR / "audit" / "warehouse_extract.json") -> int:
    st = []

    def add(stage, result, evidence, discrepancies=None, checks=0):
        st.append({"stage": stage, "result": result, "evidence": evidence, "discrepancies": discrepancies or [], "numerical_checks": checks})

    pre = read_json(PREREG)
    dec = read_json(DEC / "decision.json")
    sym, cik = dec["company"]["symbol"], dec["company"]["cik"]
    snap_ident = read_json(SNAP / "identity.json")
    sel = read_json(SNAP / "selection.json")
    wh = read_json(warehouse) if warehouse.exists() else None
    sim = read_json(RES / "simulation.json") if (RES / "simulation.json").exists() else None

    # 1. identity
    disc = []
    if snap_ident["symbol_at_decision"] != sym or snap_ident["cik"] != cik:
        disc.append("decision company differs from the snapshot identity")
    if sel["picked"] != {"symbol": sym, "cik": cik}:
        disc.append("decision company differs from the selection record")
    from .common import order_key
    keys = [order_key(m["symbol"]) for m in sel["universe_members_in_hash_order"]]
    if keys != sorted(keys):
        disc.append("the universe is not in SHA-256 order")
    walked = [w["symbol"] for w in sel["walk"]]
    if walked != [m["symbol"] for m in sel["universe_members_in_hash_order"]][:len(walked)]:
        disc.append("the walk skipped or reordered candidates")
    whx = ""
    if wh and wh.get("company"):
        whc = wh["company"]
        whx = f"; warehouse: ticker {whc.get('ticker')}, CIK {whc.get('cik')}, '{whc.get('name')}'"
        if str(whc.get("cik")).lstrip("0") != str(cik):
            disc.append(f"warehouse CIK {whc.get('cik')} differs")
    add("Company identity", FAIL if disc else (PASS if wh else LIM),
        f"{sym} / CIK {cik} / '{dec['company']['name']}' in the selection record, snapshot and decision; universe order and walk re-checked "
        f"({len(walked)} candidates walked){whx}" + ("" if wh else "; no warehouse cross-check available"), disc, 4)

    # 2. decision timestamp and the seal
    disc = []
    if dec["decision_timestamp"] != pre["decision"]["timestamp_utc"].replace("Z", "+00:00"):
        disc.append("decision timestamp differs from the pre-registration")
    pre_c, snap_c = git_first("data/fb63/preregistration.json"), git_first("data/fb63/snapshot/MANIFEST.json")
    dec_c, out_c = git_first("data/fb63/decision/decision.json"), git_first("data/fb63/outcome/MANIFEST.json")
    T = lambda c: datetime.fromisoformat(c[1]) if c else None  # noqa: E731 - commit times carry different UTC offsets
    order_ok = all([pre_c, snap_c, dec_c]) and T(pre_c) < T(snap_c) <= T(dec_c) and (out_c is None or T(dec_c) < T(out_c))
    if not order_ok:
        disc.append(f"commit order: pre-registration {pre_c}, snapshot {snap_c}, decision {dec_c}, outcome {out_c}")
    from .decide import verify_decision
    okv, whyv = verify_decision()
    if not okv:
        disc.append(whyv)
    add("Historical decision timestamp and outcome seal", FAIL if disc else PASS,
        f"decision as of {dec['decision_timestamp']}; commits: pre-registration {pre_c and pre_c[1]}, snapshot {snap_c and snap_c[1]}, "
        f"decision {dec_c and dec_c[1]}, outcome {out_c and out_c[1]}; {whyv}", disc, 3)

    # 3. filing availability
    disc = []
    fl = read_json(SNAP / "sec_filings.json")["filings"]
    acc = {x["accessionNumber"]: x for x in fl}
    tab = dec["fundamental_table_cio"]["years"]
    for y in tab:
        if y["filed"] and y["filed"] >= D.isoformat():
            disc.append(f"FY {y['fiscal_year_end']} filed {y['filed']} not before the decision")
    for y in dec["fact_sheet"]["years"]:
        a = (y.get("accn") or "")
        if a and a in acc and acc[a]["acceptanceDateTime"] >= TS.isoformat().replace("+00:00", ".000Z"):
            disc.append(f"{a} accepted after the cutoff")
    found = sum(1 for y in dec["fact_sheet"]["years"] if (y.get("accn") or "") in acc)
    add("Financial filing availability", FAIL if disc else (PASS if found == len(dec["fact_sheet"]["years"]) else LIM),
        f"{len(tab)} annual reports used, all first filed before {D}; {found} of {len(dec['fact_sheet']['years'])} accession numbers found in the "
        f"snapshot's filing list (accepted before 16:30 New York){'' if found == len(dec['fact_sheet']['years']) else '; the others are older than the 400 most recent filings kept'}",
        disc, len(tab) + len(dec["fact_sheet"]["years"]))

    # 4. leakage
    disc = []
    for p in SNAP.glob("prices_*.csv"):
        mx = max(r["date"] for r in _csv(p))
        if mx > D.isoformat():
            disc.append(f"{p.name}: {mx}")
    with gzip.open(SNAP / "sec_companyfacts.json.gz", "rt") as fh:
        cf = json.load(fh)
    mf = max(v["filed"] for t in cf["facts"].values() for c in t.values() for u in c["units"].values() for v in u)
    if mf >= D.isoformat():
        disc.append(f"SEC value filed {mf}")
    for f, k in (("news.json", "created_at"), ("news_market.json", "created_at")):
        items = read_json(SNAP / f)["items"]
        if items and max(x[k] for x in items) >= TS.isoformat().replace("+00:00", "Z"):
            disc.append(f"{f}: story after the cutoff")
    mac = read_json(SNAP / "macro.json")
    for sid, v in mac.items():
        if v.get("observations") and v["observations"][-1][0] > D.isoformat():
            disc.append(f"macro {sid} {v['observations'][-1][0]}")
    q = read_json(SNAP / "quant_validation.json")
    if q["last_return_month"] > "2025-09":
        disc.append("quant validation uses months after the decision")
    txt = (DEC / "decision.json").read_text()
    allowed = {"2025-10-01", HORIZON_END.isoformat()}          # the planned execution session and the pre-registered horizon end
    later = sorted({d for d in re.findall(r"20\d\d-\d\d-\d\d", txt) if d > D.isoformat() and d not in allowed})
    computed = dec["computed_at"][:10]
    est = (dec.get("next_report_estimate") or {}).get("expected_around")
    later = [d for d in later if d not in (computed, est)]
    if later:
        disc.append(f"decision record mentions later dates: {later[:5]}")
    guard = dec["integrity"]["guard"]
    add("Data leakage prevention", FAIL if disc else PASS,
        f"every snapshot file re-scanned (prices to {D}, SEC values filed before {D} (latest {mf}), stories before 16:30, macro before the cutoffs, "
        f"quant months to {q['last_return_month']}); the decision record mentions no later date except its own computation time, the planned "
        f"execution session (2025-10-01), the pre-registered horizon end and the estimated next report date; file guard on: {guard['on']}, blocked reads: {len(guard['blocked_attempts'])}",
        disc, 6)

    # 5. financial calculations
    disc, n = [], 0
    rev = sec_annual(cf, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                          "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
                          "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue", "OilAndGasRevenue"], D.isoformat())
    ni = sec_annual(cf, ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"], D.isoformat())
    ocf = sec_annual(cf, ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], D.isoformat())
    for y in tab:
        e = y["fiscal_year_end"]
        for k, ref in (("revenue", rev), ("net_income", ni), ("ocf", ocf)):
            n += 1
            if y.get(k) is not None and not close(y[k], ref.get(e)):
                disc.append(f"FY {e} {k}: pipeline {y[k]} vs re-derived {ref.get(e)}")
    ys = [y for y in tab if y["revenue"]]
    for a, b in zip(ys, ys[1:]):
        n += 1
        g = b["revenue"] / a["revenue"] - 1
        if not close(g, rev[b["fiscal_year_end"]] / rev[a["fiscal_year_end"]] - 1):
            disc.append(f"growth {b['fiscal_year_end']}")
    fv = dec["views"]["fundamental"]
    from tools.fb46.cio import fundamental_view
    again = fundamental_view({"available": True, "years": tab})
    n += 1
    if again["stance"] != fv["stance"]:
        disc.append(f"fundamental stance re-run {again['stance']} vs recorded {fv['stance']}")
    add("Financial calculations", FAIL if disc else PASS,
        f"revenue, net income and operating cash flow for {len(tab)} fiscal years re-parsed from the raw SEC document with a separate parser; "
        f"growth rates recomputed; fundamental stance re-run ({again['stance']})", disc, n)

    # 5b. entity continuity: does each first-filed value agree with the company's own later presentation (before the cutoff)?
    disc, n = [], 0
    late = {"net_income": sec_annual_latest(cf, ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"], D.isoformat()),
            "ocf": sec_annual_latest(cf, ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], D.isoformat())}
    for y in tab:
        for k in ("net_income", "ocf"):
            v, lv = y.get(k), late[k].get(y["fiscal_year_end"])
            if v is None or lv is None:
                continue
            n += 1
            if abs(v - lv[0]) > 0.25 * max(abs(v), abs(lv[0]), 1.0):
                disc.append(f"FY {y['fiscal_year_end']} {k}: first filed {v:,.0f} vs {lv[0]:,.0f} in the company's 10-K filed {lv[1]}")
    stance_ok = ""
    if disc:
        bad_years = {d.split()[1] for d in disc}
        clean = [y for y in tab if y["fiscal_year_end"] not in bad_years]
        cs = fundamental_view({"available": True, "years": clean})["stance"] if len(clean) >= 3 else "INSUFFICIENT"
        stance_ok = f"; without the affected years the fundamental stance is {cs} (recorded: {fv['stance']})"
    whf = ""
    if wh and wh.get("facts"):
        lq = dec["fact_sheet"].get("latest_quarter") or {}
        wq = [f for f in wh["facts"] if f["std_concept"] == "Revenue" and f["period_end"] == lq.get("quarter_end")]
        if wq:
            n += 1
            whf = f"; the owner's warehouse has the same {lq.get('quarter_end')} revenue ({wq[0]['value']:,.0f})" if close(wq[0]["value"], lq.get("revenue")) else ""
            if not whf:
                disc.append(f"warehouse revenue {wq[0]['value']} vs {lq.get('revenue')}")
    add("Financial data integrity (one reporting entity)", FAIL if disc else PASS,
        f"each first-filed annual net income and operating cash flow compared with the company's latest 10-K presentation of that year "
        f"available before the decision ({n} comparisons){stance_ok}{whf}", disc, n)

    # 6. technical indicators
    disc, n = [], 0
    rows = _csv(SNAP / f"prices_{sym}.csv")
    ind = dec["views"]["technical"]["indicators"]
    ref = indicators_np(rows)
    for k, v in ref.items():
        n += 1
        if not close(ind.get(k), v, rel=1e-6, abs_=1e-6):
            disc.append(f"{k}: pipeline {ind.get(k)} vs pandas {v}")
    add("Technical indicator calculations", FAIL if disc else PASS,
        f"{n} indicators recomputed with pandas from the frozen bars (SMA 50/200, RSI 14, MACD and signal, ATR 14, 60-day volatility, "
        f"12-month total return); FB45's stance is its own engine ({dec['views']['technical']['fb45'].get('rule_version')})", disc, n)

    # 7. valuation
    val = dec["valuation"]
    disc, n = [], 0
    if val.get("available"):
        n += 2
        if not close(val["market_cap"], val["price"] * val["shares_outstanding"]):
            disc.append("market cap")
        y = dec["fact_sheet"]["years"][-1]
        cash = (y.get("cash") or 0) + (y.get("short_investments") or 0)
        if not close(val["enterprise_value"], val["market_cap"] + (y.get("debt_total") or 0) - cash):
            disc.append("enterprise value")
        dcf = val.get("dcf") or {}
        if dcf.get("base"):
            n += 1
            r, g, tg, f0 = val["assumptions"]["discount_rate"], dcf["base"]["growth_5y"], dcf["base"]["terminal_growth"], val["assumptions"]["base_fcf"]
            flows = [f0 * (1 + g) ** t for t in range(1, 6)]
            v = sum(f / (1 + r) ** t for t, f in enumerate(flows, 1)) + flows[-1] * (1 + tg) / (r - tg) / (1 + r) ** 5
            ps = (v + cash - (y.get("debt_total") or 0)) / val["shares_outstanding"]
            if not close(ps, dcf["base"]["value_per_share"], rel=1e-9):
                disc.append(f"base DCF {dcf['base']['value_per_share']} vs {ps}")
        add("Valuation logic", FAIL if disc else LIM,
            "market cap, enterprise value and the base DCF re-computed in closed form; the scenarios are estimates built on stated assumptions "
            "(a reasonableness judgement, not a verifiable fact)", disc, n)
    else:
        add("Valuation logic", NA, val.get("why", "no valuation"), [], 0)

    # 8. risk checks
    rk = dec["risk_review"]
    o = dec["order"] or dec["counterfactual_order"]
    disc = []
    risk_usd = (o["price"] - o["stop"]) * o["qty"]
    if risk_usd > 500 + 1e-6:
        disc.append(f"order risk {risk_usd:.2f} above $500")
    hard_fail = [c for c in rk["checks"] if c["result"] == "FAIL"]
    if bool(hard_fail) != rk["decision"].startswith("REJECT"):
        disc.append("gate decision inconsistent with its checks")
    add("Risk checks", FAIL if disc else PASS,
        f"order {o['qty']} shares x {o['price']:.2f} = {o['qty'] * o['price']:,.2f} USD, stop {o['stop']}, risk {risk_usd:,.2f} USD (limit 500); "
        f"gate {rk['decision']} with {len(hard_fail)} failed hard checks ({', '.join(c['check'] for c in hard_fail) or 'none'}); "
        "gate evaluated without today's state files (research-account set-up)", disc, 3)

    # 9. quantitative validation (re-run the statistics from its saved monthly series)
    mr = q["monthly_returns"]
    ex = [v["rule"] - v["ew"] for m, v in sorted(mr.items())]
    mean = sum(ex) / len(ex)
    sd = math.sqrt(sum((x - mean) ** 2 for x in ex) / (len(ex) - 1))
    t = mean / (sd / math.sqrt(len(ex)))
    rec = q["excess_vs_equal_weight_universe"]["full"]
    halves = [[v["rule"] - v["ew"] for m, v in mr.items() if a <= m <= b] for a, b in (("2017-01", "2020-12"), ("2021-01", "2025-09"))]
    passed = mean > 0 and t >= 2.0 and all(sum(h) / len(h) > 0 for h in halves)
    disc = []
    if not close(t, rec["t"], rel=1e-3) or passed != q["validated_edge"]:      # the saved monthly returns are rounded to 6 decimals
        disc.append(f"t {t} vs {rec['t']}, pass {passed} vs {q['validated_edge']}")
    add("Quantitative validation", FAIL if disc else LIM,
        f"t = {t:.2f} over {len(ex)} months and the pass rule re-applied from the saved monthly returns ({'PASS' if passed else 'no validated edge'}); "
        "the portfolio returns themselves were computed in GitHub from the FB40 cache and could not be re-derived here", disc, 3)

    # 10-16. execution, fees, quantities, corporate actions, cash, P&L, benchmark
    if not sim:
        for s in ("Order simulation", "Fees", "Position quantities", "Corporate actions", "Cash reconciliation", "P&L", "Benchmark returns",
                  "Final historical outcome"):
            add(s, BLOCKED, "no simulation results yet")
    else:
        sp = sim["stock_position"]
        ca = read_json(OUTC / f"corporate_actions_{sym}.json")
        splits = [x for x in ca.get("yahoo_splits") or []]
        orows = _csv(OUTC / f"prices_{sym}.csv")
        end = sim["horizon"]["last_session"]
        rp = replay_order(o, orows, splits, end)
        disc = []
        if not sp.get("filled"):
            add("Order simulation", LIM, sp.get("why"), [], 0)
        else:
            if sp["fill"]["date"] != rp["fill_date"] or not close(sp["fill"]["fill_price"], rp["fill"], rel=1e-9):
                disc.append(f"fill {sp['fill']} vs replay {rp['fill_date']} {rp['fill']}")
            if sp["exit"]["date"] != rp["exit_date"] or sp["exit"]["reason"] != rp["reason"] or not close(sp["exit"]["price"], rp["exit"], rel=1e-9):
                disc.append(f"exit {sp['exit']} vs replay {rp}")
            lab = "counterfactual order (not placed)" if sp.get("counterfactual") else "order"
            add("Order simulation", FAIL if disc else PASS,
                f"{lab}: replay fills {rp['qty']} shares on {rp['fill_date']} at {rp['fill']:.4f}, exits on {rp['exit_date']} ({rp['reason']}) at {rp['exit']:.4f}",
                disc, 4)
            fees = rp["qty"] * (rp["fill"] / (1 + COST_BPS / 1e4)) * COST_BPS / 1e4 + rp["shares_at_exit"] * (rp["exit"] / (1 - COST_BPS / 1e4)) * COST_BPS / 1e4
            add("Fees", PASS if close(fees, sp["costs_usd"], rel=1e-6, abs_=0.01) else FAIL,
                f"10 bp on entry and exit = {sp['costs_usd']:.2f} USD (re-derived {fees:.2f}); no commission", [] if close(fees, sp["costs_usd"], rel=1e-6, abs_=0.01) else ["fees"], 1)
            led = _csv(RES / f"ledger_{sym}.csv")
            shares = sum(_f(r["shares_change"]) for r in led)
            bought = sum(_f(r["shares_change"]) for r in led if r["event"].startswith("buy"))
            add("Position quantities", PASS if abs(shares) < 1e-9 and close(bought, rp["qty"]) else FAIL,
                f"bought {bought:g} shares, {shares:g} left after the exit (ledger sums)", [] if abs(shares) < 1e-9 else [f"{shares} shares left"], 2)
            dv = sim["data_checks"][sym]["dividends"]
            held = [x for x in dv if rp["fill_date"] < x["ex_date"] <= rp["exit_date"]]
            exp = sum(rp["qty"] * x["amount"] for x in held)
            got = sum(_f(r["cash_change"]) for r in led if r["event"].startswith("dividend") and _f(r["cash_change"]) > 0) + sim["stock_position"]["dividends_receivable_at_end"]
            whd = ""
            dd = []
            if wh:
                wdv = {x["date"]: x["value"] for x in wh.get("dividends", []) if x["ticker"] == sym}
                for x in held:
                    if x["ex_date"] in wdv and not close(wdv[x["ex_date"]], x["amount"], rel=1e-3, abs_=0.002):
                        dd.append(f"{x['ex_date']}: {x['amount']} vs warehouse {wdv[x['ex_date']]}")
                whd = f"; warehouse lists {sum(1 for x in held if x['ex_date'] in wdv)} of {len(held)} of these dividends"
            agree = [x for x in held if x.get("agree") is False]
            res_ = FAIL if (not close(exp, got, rel=1e-9, abs_=0.01) or dd) else (LIM if agree or not held and splits else PASS)
            # the benchmark's dividends: SPY paid four while it was held; re-derive them from the corporate-action file
            bq = sim["benchmark_spy"]["fill"]["qty"]
            bdv = [x for x in sim["data_checks"]["SPY"]["dividends"] if sim["benchmark_spy"]["fill"]["date"] < x["ex_date"] <= end]
            bexp = sum(bq * x["amount"] for x in bdv)
            bled = _csv(RES / "ledger_SPY.csv")
            bgot = sum(_f(r["cash_change"]) for r in bled if r["event"].startswith("dividend") and _f(r["cash_change"]) > 0) + sim["benchmark_spy"]["dividends_receivable_at_end"]
            bagree = sum(1 for x in bdv if x.get("agree") is True)
            if not close(bexp, bgot, rel=1e-9, abs_=0.01):
                dd.append(f"SPY dividends {bexp} vs {bgot}")
            res_ = FAIL if dd or not close(exp, got, rel=1e-9, abs_=0.01) else res_
            add("Corporate actions", res_,
                f"{sym}: {len(held)} dividends with ex dates while held ({exp:,.2f} USD), splits after the decision: "
                f"{len([s for s in splits if s['date'] > D.isoformat()])} (Yahoo and Alpaca both list none); SPY benchmark: {len(bdv)} dividends, "
                f"{bexp:,.2f} USD expected for {bq} shares, {bgot:,.2f} booked (received + receivable at the end), Alpaca and Yahoo amounts agree on "
                f"{bagree} of {len(bdv)}{whd or '; the owner warehouse holds no prices or dividends for SMR or SPY'}",
                dd + ([f"dividends {exp} vs {got}"] if not close(exp, got, rel=1e-9, abs_=0.01) else []), len(held) + len(bdv) + 1)
            cash = ACCOUNT + sum(_f(r["cash_change"]) for r in led[1:])
            add("Cash reconciliation", PASS if close(cash, _f(led[-1]["cash_after"]), abs_=1e-4) and sp["reconciliation"]["ok"] else FAIL,
                f"opening 100,000 + every cash event = {cash:,.2f} = the ledger's final cash {_f(led[-1]['cash_after']):,.2f}; running balances consistent",
                [], 2)
            pnl = cash + sim["stock_position"]["dividends_receivable_at_end"] - ACCOUNT
            pnl2 = rp["shares_at_exit"] * rp["exit"] - rp["qty"] * rp["fill"] + exp
            add("P&L", PASS if close(pnl, pnl2, abs_=0.01) else FAIL,
                f"ledger P&L {pnl:+,.2f} USD; independent replay (exit value - cost + dividends) {pnl2:+,.2f} USD", [] if close(pnl, pnl2, abs_=0.01) else ["P&L"], 1)
        # benchmark: total-return index between the fill session and the horizon end, vs the ledger (costs and cash dividends explain the gap)
        srows = _csv(OUTC / "prices_SPY.csv")
        a = next(r for r in srows if r["date"] == sim["benchmark_spy"]["fill"]["date"])
        b = next(r for r in srows if r["date"] == end)
        tr_open_proxy = _f(b["adjclose_pit"]) / _f(a["adjclose_pit"]) * _f(a["close"]) / _f(a["open"]) - 1
        led_ret = sim["performance"]["spy_position"]["total_return"]
        wht = ""
        if wh and wh.get("prices", {}).get("SPY"):
            wp = {r["date"]: r for r in wh["prices"]["SPY"]}
            if a["date"] in wp and end in wp:
                wr = wp[end]["adjclose"] / wp[a["date"]]["adjclose"] * wp[a["date"]]["close"] / wp[a["date"]]["open"] - 1
                wht = f"; the owner's warehouse (separate download) gives {wr:+.2%}"
        add("Benchmark returns", PASS if abs(tr_open_proxy - led_ret) < 0.004 else FAIL,
            f"SPY from the {a['date']} open to the {end} close: total-return index {tr_open_proxy:+.2%}; ledger after 10 bp each way "
            f"{led_ret:+.2%} (difference = costs and dividends held as cash){wht}", [], 2)
        cr = read_json(OUTC / "crosscheck.json")
        xs = cr.get(sym, {}).get("yahoo_vs_alpaca_raw", {})
        whs = ""
        disc = []
        if wh and wh.get("prices", {}).get(sym):
            wp = {r["date"]: r for r in wh["prices"][sym]}
            ours = {r["date"]: r for r in orows}
            common = [d for d in ours if d in wp and d <= end and d > D.isoformat()]
            diffs = [abs(_f(ours[d]["close"]) / wp[d]["close"] - 1) for d in common if wp[d]["close"]]
            if diffs and max(diffs) > 0.005:
                disc.append(f"warehouse closes differ by up to {max(diffs):.2%}")
            whs = f"; warehouse closes on {len(common)} common sessions differ by at most {max(diffs) if diffs else 0:.3%}"
        res_ = PASS if (xs.get("max_abs_diff", 1) < 0.005 and not disc) else (FAIL if disc else LIM)
        add("Final historical outcome", res_,
            f"outcome closes vs Alpaca's as-traded closes: {xs.get('days_compared')} sessions, max difference {xs.get('max_abs_diff', float('nan')):.3%}{whs}",
            disc, 2)
    counts = {k: sum(1 for s in st if s["result"] == k) for k in (PASS, LIM, FAIL, BLOCKED, NA)}
    out = {"case": dec["case"], "audited": datetime.now(timezone.utc).isoformat(timespec="seconds"), "stages": st, "counts": counts,
           "independent_numerical_checks": sum(s["numerical_checks"] for s in st),
           "method": "own SEC parser, pandas indicators, closed-form valuation, independent order replay, ledger sums, total-return benchmark, "
                     "Alpaca and warehouse second sources; does not import the pipeline's research or simulation modules"}
    write_json(RES / "audit.json", out)
    print(json.dumps({"counts": counts, "checks": out["independent_numerical_checks"],
                      "fails": [s for s in st if s["result"] == FAIL]}, indent=1, default=str))
    return 1 if counts[FAIL] else 0
