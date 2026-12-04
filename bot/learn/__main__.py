"""
python -m bot.learn run [--broker]     ingest the bots' records, review closed trades, score forecasts, write the notes
                                       (--broker: also replay skipped skill-pack candidates on Alpaca bars, read-only)
python -m bot.learn verify             check every log's hash chain; exit 1 if anything was edited or removed
python -m bot.learn demo               rebuild demonstrations A-H in the separate demo journal (state/learn/demo/)
python -m bot.learn lessons [--bot B] [--strategy S] [--symbol X] [--all]    lessons that apply (memory retrieval)
python -m bot.learn amend <log> <id> "<reason>" key=value ...                 correct a record without editing it
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import forecast, ingest, report, review, seed
from .core import (challengers_log, holdout_log, journal, lessons_log, now_utc, relevant_lessons, strategies_log)


def run(broker: bool = False, log=print) -> dict:
    J, L = journal(), lessons_log()
    out = {"ingest": ingest.run(J, log)}

    def lessons_for(d):
        return relevant_lessons(L, bot=d.get("bot"), strategy=d.get("strategy"), symbol=(d.get("instrument") or {}).get("ticker"))
    rv = review.run(J, lessons_for)
    out["reviews_added"] = rv["added"]
    out["seed"] = seed.run(J)
    if broker:
        try:
            from ..daytrade_live import Alpaca
            api = Alpaca()
            out["skips_replayed"] = forecast.evaluate_skips(J, api, log=log)
            out["shadows_replayed"] = forecast.evaluate_shadows(J, api, log=log)
            out["entry_checks"] = ingest.backfill_orb_evidence(J, api, log=log)
        except Exception as e:  # noqa: BLE001 - the replay is research; it must never fail the close job
            out["skips_replayed"] = f"not run: {type(e).__name__}: {str(e)[:120]}"
            log(f"opportunity review not run: {type(e).__name__}")
    fc, opp = forecast.score(J), forecast.opportunity_summary(J)
    try:
        from . import optimize
        optimize.fb40_lessons()               # lessons from the FB 40.0 competitions, filed once
    except Exception as e:  # noqa: BLE001
        log(f"FB 40.0 lessons not filed: {type(e).__name__}: {e}")
    st = report.run(fc, opp, log)
    try:
        from . import optimize
        optimize.write_dashboard()
        optimize.checkpoint40({"last_learning_run": now_utc()})
    except Exception as e:  # noqa: BLE001 - the dashboard is a view; its failure is reported, never hidden
        log(f"FB 40.0 dashboard not written: {type(e).__name__}: {e}")
        out["dashboard_error"] = f"{type(e).__name__}: {e}"
    ok = all(lg.verify()[0] for lg in (J, L, strategies_log(), challengers_log(), holdout_log()))
    report.checkpoint({"last_run": now_utc(), "journal_records": st["journal_records"], "logs_verified": ok,
                       "lessons": st["lessons"], "strategy_versions": st["strategy_versions"],
                       "challenger_evaluations": st["challenger_evaluations"], "holdout_touches": st["holdout_touches"]})
    out.update(records=st["journal_records"], lessons=st["lessons"], notes=st["notes_written"], logs_verified=ok)
    log(f"learning: {st['journal_records']} journal records, {rv['added']} new reviews, {st['lessons']} lessons, "
        f"{st['notes_written']} notes, chains {'intact' if ok else 'BROKEN'}")
    return out


def verify(log=print) -> bool:
    ok = True
    for lg in (journal(), lessons_log(), strategies_log(), challengers_log(), holdout_log()):
        good, probs = lg.verify()
        n = len(lg.load())
        log(f"{lg.path.name}: {n} records, {'chain intact' if good else 'PROBLEMS'}")
        for p in probs[:10]:
            log(f"  - {p}")
        ok &= good
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bot.learn")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--broker", action="store_true")
    sub.add_parser("verify")
    sub.add_parser("demo")
    q = sub.add_parser("lessons")
    q.add_argument("--bot")
    q.add_argument("--strategy")
    q.add_argument("--symbol")
    q.add_argument("--all", action="store_true")
    a_ = sub.add_parser("amend")
    a_.add_argument("log", choices=["journal", "lessons", "strategies", "challengers"])
    a_.add_argument("id")
    a_.add_argument("reason")
    a_.add_argument("changes", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(broker=a.broker and bool(os.environ.get("APCA_DT_KEY_ID")))
        return 0
    if a.cmd == "verify":
        return 0 if verify() else 1
    if a.cmd == "demo":
        from . import demo
        res = demo.run()
        print(json.dumps({k: v.get("verdict") for k, v in res.items()}, indent=1))
        return 0
    if a.cmd == "lessons":
        for x in relevant_lessons(lessons_log(), a.bot, a.strategy, a.symbol, include_closed=a.all):
            print(f"{x['lesson']} [{x['status']}] {x['title']}")
        return 0
    if a.cmd == "amend":
        lg = {"journal": journal, "lessons": lessons_log, "strategies": strategies_log, "challengers": challengers_log}[a.log]()
        ch = {}
        for kv in a.changes:
            k, _, v = kv.partition("=")
            try:
                ch[k] = json.loads(v)
            except json.JSONDecodeError:
                ch[k] = v
        rec = lg.amend(a.id, ch, a.reason, "python -m bot.learn amend", by="owner or operator (command line)")
        print(f"recorded {rec['id']}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
