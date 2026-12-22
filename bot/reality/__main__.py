"""
python -m bot.reality <command>   PROJECT REALITY (Financial Brain 55.0-62.0). Paper only: nothing here places,
cancels or changes an order, moves money, or starts the owner's 30-day experiment.

  audit                 Phase 1 capability inventory with evidence (prints a summary)
  verify-accounting     rebuild both paper ledgers from the bots' records (and the broker's history when fetched),
                        reconcile with the broker; performance is withheld unless they reconcile
  fetch                 GitHub only (keys): broker activity histories, market calendar, corporate actions
  notes                 rewrite the checkpoint, the Command Center and the Investment Control Center
  treasury              GitHub: TreasuryDirect auctions (owner's GRANT-0001), bond-fund reactions; FC-03/FC-04 before 7 Dec
  consensus [SYM ...]   GitHub: Benzinga consensus (Alpaca news) for each earnings release; derived surprises only
  level4                GitHub: the quote-aware simulator against every day-trader paper fill (pre-registered criteria)
  reorg                 GitHub: share-class change and reorganization checks on Alpaca's real records
  official-times        GitHub: when the Fed's FOMC statement and BLS's CPI were actually published
  ca-forward            GitHub: every merger / unit split from 7 Dec 2026 through the master and the ledger (FC-08)
  forward-checks        register the pre-registered fresh-data checks and judge them on the data present
  fresh                 GitHub: all of the above once
"""
from __future__ import annotations

import argparse
import json
import sys

from . import audit as A
from . import books as B


def datetime_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _print_accounting(res: dict) -> None:
    for acct, r in res.items():
        if r.get("status") == "BLOCKED":
            print(f"{acct}: BLOCKED - {r['why']}")
            continue
        v = r["value"]
        print(f"{acct} ({r['transactions']} transactions, broker report {r['broker_as_of']}): {r['reconciliation']['status']}")
        print(f"  cash {v['cash']:,.2f} · NAV broker view {v['nav_broker_view']:,.2f} · economic {v['nav_economic']:,.2f} "
              f"(dividends owed, not credited by paper: {v['receivable_dividends']:,.2f})")
        for c in r["reconciliation"]["checks"]:
            print(f"  {'ok ' if c['ok'] else 'NO '} {c['check']}: {c['detail']}")
        p = r["performance"]
        print(f"  performance: {p['status']}" + (f" - change {p['account_change']:+,.2f} (economic {p['account_change_economic']:+,.2f})"
                                                if p["status"] == "RECONCILED" else ""))


def accounting(source: str = "both", save: bool = True) -> dict:
    """Both ledgers from the records, and from the broker's own history when it has been fetched; the summary is
    saved to state/reality/accounting.json for the dashboards."""
    from datetime import datetime, timezone
    out = {}
    for acct in B.ACCOUNTS:
        out[acct] = B.build(acct, source="records")
        if source == "both":
            out[acct + " (broker history)"] = B.build(acct, source="broker")
    if save:
        keep = {}
        for k, r in out.items():
            if r.get("status") == "BLOCKED":
                keep[k] = r
                continue
            keep[k] = {"transactions": r["transactions"], "reconciliation": r["reconciliation"], "performance": r["performance"],
                       "value": {x: r["value"][x] for x in ("cash", "market_value", "nav_broker_view", "nav_economic",
                                                             "receivable_dividends", "gross_exposure", "net_exposure",
                                                             "unrealized", "realized", "fees", "dividends", "missing_marks")},
                       "positions": r["positions"], "attribution": r["attribution"], "broker_as_of": r["broker_as_of"],
                       "broker_source": r["broker_source"], "notes": r["notes"], "errors": r["errors"]}
        B.save_summary({"checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "accounts": keep})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bot.reality", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    c = a.command
    if c == "audit":
        r = A.run()
        if a.json:
            print(json.dumps(r, indent=1, default=str))
        else:
            print(r["counts"])
            for x in r["capabilities"]:
                print(f"{x['id']} {x['verified_status']:<26} {x['area']}")
        return 0
    if c == "verify-accounting":
        res = accounting()
        _print_accounting(res)
        return 0
    if c == "daily":
        from . import fetch as F
        from . import forward as FW
        read = F.accounts()
        print(json.dumps({"accounts": read, "calendar": F.calendar(), "corporate_actions": F.corporate_actions()}, default=str)[:3000])
        print("shadow predictions:", FW.ingest_shadow_decisions())
        try:
            from . import brokers as BR
            print("shadow resolutions:", FW.resolve_shadow(F.bars, BR.ReadOnlyAlpaca("day-trader")))
        except Exception as e:                           # noqa: BLE001 - the accounting below must still run
            print("shadow resolutions skipped:", str(e)[:160])
        acc = accounting()
        _print_accounting(acc)
        from . import fresh as FR
        for name, fn in (("accounting corrections", FR.correct_accounting_history),
                         ("accounting history", lambda: FR.accounting_history(acc)), ("treasury", lambda: FR.treasury(days_back=45)),
                         ("earnings refresh", FR.refresh_earnings), ("official times", FR.official_times),
                         ("corporate actions from 7 Dec", FR.ca_forward), ("level 4 on new paper orders", FR.level4_forward)):
            try:
                print(f"{name}:", json.dumps(fn(), default=str)[:800])
            except Exception as e:                       # noqa: BLE001 - one source down must not stop the others
                print(f"{name} skipped: {type(e).__name__}: {str(e)[:160]}")
        from . import events as E
        from . import notes as N
        from . import control as C
        cal = E.catalyst_calendar()
        F._write("catalysts.json", cal)
        F._write("catalyst_notice.json", E.bots_notice(cal))
        print("forward checks:", json.dumps(FR.forward_checks(), default=str))
        N.refresh()
        bad = F.unread(read)
        if bad:                                           # every other step ran and is saved; the job still ends red
            print("NOT READ:", "; ".join(f"{a} ({read[a].get('why', '')[:160]})" for a in bad),
                  "- the run is marked failed so this is seen today; the steps above ran and their results are saved")
            return 1
        return 0
    if c == "accounting-corrections":
        from . import fresh as FR
        print(json.dumps(FR.correct_accounting_history(), indent=1, default=str))
        return 0
    if c in ("treasury", "consensus", "level4", "reorg", "official-times", "ca-forward", "forward-checks", "fresh", "consensus-diagnose", "treasury-raw"):
        from . import fresh as FR
        fn = {"treasury": FR.treasury, "consensus": lambda: FR.consensus(a.args or None), "level4": FR.level4, "reorg": FR.reorg,
              "official-times": FR.official_times, "ca-forward": FR.ca_forward, "forward-checks": FR.forward_checks,
              "fresh": FR.everything, "consensus-diagnose": FR.consensus_diagnose, "treasury-raw": FR.treasury_raw}[c]
        res = fn()
        if c != "fresh":
            print(json.dumps(res, indent=1, default=str)[:6000])
        if c in ("treasury", "consensus", "fresh"):
            from . import events as E
            from .fetch import _write
            cal = E.catalyst_calendar()
            _write("catalysts.json", cal)
            _write("catalyst_notice.json", E.bots_notice(cal))
        from . import notes as N
        N.refresh()
        return 0
    if c == "fetch":
        from . import fetch as F
        what = a.args or ["accounts", "calendar", "corporate-actions"]
        res = {}
        if "accounts" in what:
            res["accounts"] = F.accounts()
        if "calendar" in what:
            res["calendar"] = F.calendar()
        if "corporate-actions" in what:
            res["corporate_actions"] = F.corporate_actions()
        print(json.dumps(res, indent=1, default=str))
        return 0
    if c == "pit":
        from . import fetch as F
        res = {"edgar_clock": F.edgar_clock()}
        ciks = [int(x) for x in a.args] or [1045810]          # NVIDIA by default: two splits, recast per-share values
        res["companies"] = [F.company_pit(c) for c in ciks]
        res["validation_corporate_actions"] = F.corporate_actions(symbols=F.VALIDATION_SYMBOLS, start="2020-01-01",
                                                                  name="corporate_actions_validation.json")
        res["validation_issuers"] = F.issuers(F.VALIDATION_CIKS)
        print(json.dumps(res, indent=1, default=str)[:4000])
        return 0
    if c == "events":
        from . import fetch as F
        from . import events as E
        res = {}
        for sym, cik in (("NVDA", 1045810), ("COST", 909832), ("V", 1403161)):
            try:
                F.company_pit(cik)
                res[sym] = F.earnings(cik, sym)
            except Exception as e:                       # noqa: BLE001 - one company's failure is reported, not fatal
                res[sym] = {"error": str(e)[:200]}
        cal = E.catalyst_calendar()
        F._write("catalysts.json", cal)
        F._write("catalyst_notice.json", E.bots_notice(cal))
        res["calendar"] = cal["counts"]
        print(json.dumps(res, indent=1, default=str)[:3000])
        return 0
    if c == "secmaster":
        from . import secmaster as SM
        from .fetch import _write
        root = B.ROOT / "state" / "reality"
        load = lambda n: json.loads((root / n).read_text(encoding="utf-8")) if (root / n).exists() else None
        bots, probs = SM.bots_master(load("corporate_actions.json"))
        _write("secmaster.json", {**bots.to_json(), "problems": probs,
                                  "note": "the bots' securities with Alpaca's corporate actions; tickers are dated listings"})
        ca, iss = load("corporate_actions_validation.json"), load("issuers_validation.json")
        pit_nv = load("pit/CIK0001045810.json")
        if ca:
            v = SM.validate_history(ca, iss, pit_nv)
            _write("secmaster_validation.json", v)
            print(f"validation on source data: {v['passed']}/{v['total']} checks; NVIDIA revisions:",
                  {k: x["count"] for k, x in v["nvidia_revisions_classified"].items()})
        print(f"bots' master: {len(bots.securities)} securities, {len(bots.actions)} actions, problems {probs[:3]}")
        return 0
    if c == "approvals":
        from . import approvals as AP
        sub = (a.args or ["list"])[0]
        rest = a.args[1:]
        if sub in ("list", "pending"):
            print(json.dumps(AP.summary(), indent=1, default=str))
            return 0
        if sub == "check":
            lim, svc = AP.check_limits(), AP.check_services()
            print(json.dumps({"limits": lim, "services": svc}, indent=1, default=str))
            return 0 if lim["ok"] and svc["ok"] else 1
        if sub == "request" and len(rest) >= 3:
            print(AP.request(rest[0], json.loads(rest[1]), rest[2], by="cli"))
            return 0
        if sub in ("grant", "deny", "revoke") and len(rest) >= 4:
            # approvals grant REQ-0001 "<the owner's words, verbatim>" "<where they were written>" <recorded-by>
            fn = {"grant": AP.grant, "deny": AP.deny, "revoke": AP.revoke}[sub]
            print(fn(rest[0], rest[1], rest[2], rest[3]))
            return 0
        ap.error("approvals list | check | request ACTION '<scope json>' WHY | grant|deny|revoke ID \"owner words\" \"where\" BY")
    if c == "journal":
        from . import approvals as AP
        if (a.args or ["list"])[0] == "add" and len(a.args) >= 5:
            print(AP.journal_add(a.args[1], a.args[2], a.args[3], a.args[4]))
            return 0
        for j in AP.journal():
            print(f"{j['recorded_at'][:10]} {j['kind']}: \"{j['owner_words']}\" ({j['where']}){'' if j.get('verbatim', True) else ' [relayed, not verbatim]'}")
        return 0
    if c == "replay":
        from . import brokers as BR
        from . import events as E
        from . import fetch as F
        from . import replay as R
        api = BR.ReadOnlyAlpaca("day-trader")
        cal = E.catalyst_calendar()
        res = R.run_day_trades(api, cal, F.bars)
        res["summary"] = R.summarize(res)
        res["built"] = F.now()
        F._write("replay_day_trades.json", res)
        print("new replay records:", R.record(res))
        print(json.dumps(res["summary"], indent=1, default=str))
        return 0
    if c == "demos":
        from . import demos as D
        from .fetch import _write
        pit_smr = B.ROOT / "state" / "reality" / "pit" / "CIK0001822966.json"
        recs = json.loads(pit_smr.read_text(encoding="utf-8"))["records"] if pit_smr.exists() else None
        res = {"A": D.demo_a(pit_records=recs), "B": D.demo_b(), "C": D.demo_c(), "built": datetime_now()}
        _write("demos.json", res)
        for k, v in res.items():
            if isinstance(v, dict):
                print(k, v.get("status"), v.get("label", "")[:100])
        return 0
    if c == "nav":
        # GitHub: daily NAV, time-weighted return and drawdown of each paper account from its own ledger, and SPY
        from datetime import date as D, datetime as DT, timedelta as TD
        from . import brokers as BR
        from . import fetch as F
        from . import nav as NV
        from . import pit as P
        from . import ledger as L
        api = BR.ReadOnlyAlpaca("day-trader")          # the account whose data plan includes SIP bars
        cal = P.Calendar()
        today = D.today() - TD(days=1)                  # completed sessions only (and no 'recent SIP' request)
        out = {}
        for acct in B.ACCOUNTS:
            led = L.Ledger(acct, path=B.ROOT / "state" / "reality" / f"ledger_{acct}_broker.jsonl")
            txs = B.annotate(acct, led.transactions())    # already holds the uncredited distributions (books._from_broker)
            if not txs:
                out[acct] = {"status": "BLOCKED", "why": "no broker-history ledger"}
                continue
            d0 = D.fromisoformat(txs[0]["at"][:10])
            sessions, x = [], d0
            while x <= today:
                bb = cal.bounds(x)
                if bb:
                    sessions.append({"date": x.isoformat(), "close_utc": bb[1].isoformat().replace("+00:00", "Z")})
                x += TD(days=1)
            syms = sorted({t["symbol"] for t in txs if t["type"] == "FILL"})
            closes, hashes = {}, {}
            for s in syms:
                bars, h = F.bars(api, s, (d0 - TD(days=5)).isoformat(), today.isoformat(), timeframe="1Day", adjustment="raw")
                closes[s] = {DT.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(P.NY).date().isoformat(): float(b["c"]) for b in bars}
                hashes[f"{s} 1Day raw"] = h
            spy, h = F.bars(api, "SPY", (d0 - TD(days=5)).isoformat(), today.isoformat(), timeframe="1Day", adjustment="all")
            spy_c = {DT.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(P.NY).date().isoformat(): float(b["c"]) for b in spy}
            hashes["SPY 1Day all"] = h
            sr = NV.series(txs, sessions, closes)
            dates = [r["date"] for r in sr["rows"]]
            res = {"built": NV.now(), "account": acct, "rows": sr["rows"], "missing_marks": sr["missing_marks"],
                   "broker_view": NV.returns(sr["rows"], sr["flows"], "nav_broker"),
                   "economic_view": NV.returns(sr["rows"], sr["flows"], "nav_economic"),
                   "spy_same_days": NV.benchmark(spy_c, dates), "bars_sha256": hashes,
                   "method": "ledger rebuilt at each session close, unadjusted closes as marks; SPY adjusted; prices not saved"}
            F._write(f"nav_{acct}.json", res)
            out[acct] = {k: res[k] for k in ("broker_view", "economic_view", "spy_same_days")} | {"days": len(sr["rows"]), "missing": len(sr["missing_marks"])}
        print(json.dumps(out, indent=1, default=str))
        return 0
    if c == "catalysts":
        from . import events as E
        from .fetch import _write
        cal = E.catalyst_calendar()
        _write("catalysts.json", cal)
        n = E.bots_notice(cal)
        _write("catalyst_notice.json", n)
        print(cal["counts"])
        for e in n["upcoming"]:
            print(f"{e['at'][:16]} UTC  {e['name']}  [{e['status']}]  bots: {', '.join(e['links'].get('bots') or [])}")
        return 0
    if c == "scan-secrets":
        hits = A.scan_for_account_numbers()
        print("\n".join(hits) or "no account-number-shaped tokens in the REALITY outputs")
        return 1 if hits else 0
    if c == "notes":
        from . import notes as N
        N.refresh()
        print("notes written")
        return 0
    from . import control as C
    if c in C.COMMANDS:
        print(C.COMMANDS[c](*a.args))
        return 0
    ap.error(f"unknown command {c!r}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
