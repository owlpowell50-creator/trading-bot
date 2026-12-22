"""
bot/reality/fresh.py - the GitHub-side jobs added on 6 Dec 2026 for the five items PROJECT REALITY had left undone:
Treasury auctions, consensus, level-4 execution, share-class/reorganization modelling, and confirmation on fresh data.

Each job reads through an approved channel only (TreasuryDirect under GRANT-0001; Alpaca through the read-only client;
SEC EDGAR, the Federal Reserve feed and BLS as before), saves public-domain records or derived numbers, and never
places, cancels or changes an order. Licensed data (quotes, trades, bars, Benzinga text and estimates) stays in the run.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

from ..data import ROOT
from . import brokers as BR
from .fetch import OUT, _write, bars as fetch_bars, now

START = "2026-12-07"


def _api(account: str = "day-trader"):
    return BR.ReadOnlyAlpaca(account)


# ---------------------------------------------------------------------------------------------------- Treasury
def treasury(days_back: int = 400, reaction_days: int = 200) -> dict:
    from . import forward_checks as FC
    from . import treasury as T
    d = T.fetch(days_back=days_back)
    old, prev = {}, {}
    try:
        before = json.loads(T.FILE.read_text(encoding="utf-8"))
        old = before.get("reactions") or {}
        prev = {T.auction_id(r): r for r in (T.slim(x) for x in before.get("auctions") or []) if r.get("auctionDate")}
    except (OSError, ValueError):
        pass
    merged = {**prev, **{T.auction_id(r): r for r in d["auctions"]}}      # a shorter daily window keeps the history
    d["auctions"] = sorted(merged.values(), key=lambda r: (r.get("auctionDate") or "", r.get("cusip") or ""))
    since = (datetime.now(timezone.utc).date() - timedelta(days=reaction_days)).isoformat()
    todo = [r for r in d["auctions"] if T.auction_id(r) not in old]
    try:
        rx = T.measure_reactions(_api(), todo, since, fetch_bars)
    except Exception as e:                                # noqa: BLE001 - the calendar is saved even without reactions
        rx = {"reactions": {}, "bars_sha256": {}, "error": str(e)[:160]}
    d["reactions"] = {**old, **rx["reactions"]}
    d["reaction_bars_sha256"] = rx.get("bars_sha256")
    d["summary"] = T.summary(d)
    _write("treasury_auctions.json", d)
    added = FC.register(FC.treasury_checks(d, now()[:10])) if now()[:10] < START else []
    return {"auctions": len(d["auctions"]), "announced": d["announced"], "reactions": len(d["reactions"]),
            "summary": d["summary"], "forward_checks_registered": added, "reaction_error": rx.get("error")}


# ---------------------------------------------------------------------------------------------------- consensus
CONSENSUS_SYMBOLS = {"NVDA": 1045810, "COST": 909832, "V": 1403161}


def consensus(symbols=None) -> dict:
    from . import consensus as C
    api = _api()
    res, out = [], {}
    for sym in symbols or CONSENSUS_SYMBOLS:
        try:
            r = C.for_symbol(api, sym)
        except Exception as e:                            # noqa: BLE001
            out[sym] = {"error": f"{type(e).__name__}: {str(e)[:160]}"}
            continue
        _write(f"consensus_{sym}.json", r)
        res.append(r)
        out[sym] = {"releases": len(r["rows"]), "measured": sum(1 for x in r["rows"] if x["assessment"]["status"] == "MEASURED"),
                    "earliest_item_seen": r.get("earliest_item_seen")}
    s = C.summarize(res)
    _write("consensus_summary.json", {"built": now(), "provider": C.PROVIDER, "by_symbol": out, "summary": s})
    return {"by_symbol": out, "summary": s}


REVISIT_DAYS = 6          # a results release is looked at again for this many days after EDGAR accepted it


def results_to_refresh(filings: dict, known: set, today: str) -> tuple[list, list]:
    """(new, revisit): results 8-Ks (item 2.02) not seen before, and already-seen ones EDGAR accepted in the last
    REVISIT_DAYS days. A release is read on the evening it arrives, when the next session has not traded and the
    scorecards of the following 24 hours are not written yet: read once, its reaction and a consensus item published
    after it could never be recorded."""
    from datetime import date
    res = sorted((v.get("accepted_raw") or "", a) for a, v in filings.items()
                 if v.get("form") == "8-K" and "2.02" in (v.get("items") or "") and (v.get("accepted_raw") or "") >= "2026-11-01")
    new = [a for _, a in res if a not in known]
    t = date.fromisoformat(today)
    revisit = [a for at, a in res if a in known and 0 <= (t - date.fromisoformat(at[:10])).days <= REVISIT_DAYS]
    return new, revisit


def refresh_earnings() -> dict:
    """Daily: re-read the three companies' EDGAR records; a results 8-K that is new since the last run, or that
    arrived in the last REVISIT_DAYS days, gets its release numbers, reaction and consensus."""
    from . import fetch as F
    out = {}
    for sym, cik in CONSENSUS_SYMBOLS.items():
        try:
            before = json.loads((OUT / f"earnings_{sym}.json").read_text(encoding="utf-8"))
            known = {r["accession"] for r in before.get("releases") or []}
        except (OSError, ValueError):
            known = set()
        try:
            F.company_pit(cik)
            pit = json.loads((OUT / "pit" / f"CIK{cik:010d}.json").read_text(encoding="utf-8"))
        except Exception as e:                            # noqa: BLE001
            out[sym] = {"error": str(e)[:120]}
            continue
        new, revisit = results_to_refresh(pit["filings"], known, now()[:10])
        if new or revisit:
            out[sym] = {"new_results_8k": new, **({"looked_at_again": revisit} if revisit else {}),
                        "earnings": F.earnings(cik, sym), "consensus": consensus([sym])["by_symbol"].get(sym)}
        else:
            out[sym] = {"new_results_8k": []}
    return out


# ---------------------------------------------------------------------------------------------------- level 4
def level4() -> dict:
    from . import level4 as L4
    r = L4.run(_api())
    _write("level4_validation.json", r)
    return r["summary"]


def level4_forward() -> dict:
    """Paper orders placed from 7 Dec 2026 (the bots are in no-trade mode, so normally none)."""
    from . import level4 as L4
    api = _api()
    allo = L4.orders(api, after=f"{START}T00:00:00Z")
    filled = [o for o in allo if float(o.get("filled_qty") or 0) > 0]
    res = {"built": now(), "orders_seen": len(allo), "filled": len(filled), "summary": {"market_orders": 0}}
    if filled:
        r = L4.run(api)
        rows = [x for x in r["rows"] if (x["order"].get("submitted_at") or "") >= START]
        res.update({"rows": rows, "summary": L4.summarize(rows), "data_sha256": r["data_sha256"]})
    _write("level4_forward.json", res)
    return {"orders_since": len(allo), "filled": len(filled), "status": res["summary"].get("status", "no paper orders (no-trade mode)")}


# ---------------------------------------------------------------------------------------------------- reorganizations
def reorg() -> dict:
    from . import fetch as F
    from . import secmaster as SM
    merged = {"fetched_at": now(), "source": "Alpaca market data GET /v1/corporate-actions", "windows": {}, "actions": {}}
    for name, (syms, a, b) in SM.REORG_VALIDATION.items():
        r = F.corporate_actions(symbols=syms, start=a, end=b, name="_reorg_tmp.json")
        tmp = json.loads((OUT / "_reorg_tmp.json").read_text(encoding="utf-8"))
        merged["windows"][name] = {"symbols": syms, "start": a, "end": b, "kinds": r.get("kinds"), "errors": tmp.get("errors")}
        for k, items in (tmp.get("actions") or {}).items():
            seen = {x["id"] for x in merged["actions"].get(k, [])}
            merged["actions"].setdefault(k, []).extend(x for x in items if x["id"] not in seen)
    (OUT / "_reorg_tmp.json").unlink(missing_ok=True)
    _write("corporate_actions_reorg.json", merged)
    v = SM.validate_reorganizations(merged)
    v["built"] = now()
    v["windows"] = merged["windows"]
    v["scan"] = reorg_scan()
    _write("secmaster_reorg_validation.json", v)
    sc = v["scan"]
    return {"passed": v["passed"], "total": v["total"], "groups": v["groups"], "share_class_changes": v["share_class_changes"],
            "duplicates_dropped": v.get("duplicates_dropped"), "records": v["records"],
            "windows": {k: w["kinds"] for k, w in merged["windows"].items()},
            "scan": {k: sc[k] for k in ("window", "records", "conversions_checked", "groups_ok", "multi_leg_refused")} |
                    {"share_class_changes": len(sc["share_class_changes"]), "groups": len(sc["groups"]),
                     "duplicates_dropped": len(sc["duplicates_dropped"]), "failures": len(sc["failures"])}}


def reorg_scan(start: str = "2023-01-01", end: str = "2026-12-05") -> dict:
    """Every conversion Alpaca reported for any US symbol in the window (types: stock merger, stock-and-cash merger,
    unit split, reverse and forward split), through the master and the ledger (secmaster.scan_conversions). Only the
    counts, the share-class changes found and any failures are saved."""
    from datetime import date
    from . import secmaster as SM
    api = BR.market_data_client()                           # market data: either paper key
    acts, errors = {}, []
    a = date.fromisoformat(start)
    stop = date.fromisoformat(end)
    while a <= stop:
        b = min(stop, date(a.year, 12, 31))
        token = None
        for _ in range(60):
            q = {"types": "stock_merger,stock_and_cash_merger,unit_split,reverse_split,forward_split", "start": a.isoformat(),
                 "end": b.isoformat(), "limit": 1000}
            if token:
                q["page_token"] = token
            try:
                r = api.get(BR.DATA, "/v1/corporate-actions", q) or {}
            except RuntimeError as e:
                errors.append(f"{a}..{b}: {str(e)[:120]}")
                break
            for k, items in (r.get("corporate_actions") or {}).items():
                acts.setdefault(k, []).extend(items or [])
            token = r.get("next_page_token")
            if not token:
                break
        a = b + timedelta(days=1)
    res = SM.scan_conversions({"actions": acts})
    res.update({"window": [start, end], "errors": errors, "source": "Alpaca market data GET /v1/corporate-actions (all symbols)"})
    res["groups"] = res["groups"][:40]
    res["share_class_changes"] = res["share_class_changes"][:60]
    return res


def ca_forward(start: str = START) -> dict:
    """FC-08: every stock merger, stock-and-cash merger and unit split for any US symbol from `start`, run through
    the master and the ledger on a 100-share holding at cost 100."""
    from . import ledger as L
    from . import secmaster as SM
    api = BR.market_data_client()                           # market data: either paper key
    end = datetime.now(timezone.utc).date().isoformat()
    acts, token = {}, None
    for _ in range(50):
        q = {"types": "stock_merger,stock_and_cash_merger,unit_split", "start": start, "end": end, "limit": 1000}
        if token:
            q["page_token"] = token
        r = api.get(BR.DATA, "/v1/corporate-actions", q) or {}
        for k, items in (r.get("corporate_actions") or {}).items():
            acts.setdefault(k, []).extend(items or [])
        token = r.get("next_page_token")
        if not token:
            break
    parsed, probs = SM.actions_from_alpaca({"corporate_actions": acts}, lambda s, d: f"SYM:{s}")
    SM.mark_groups(parsed)
    m = SM.Master()
    failures, checked, scc, refused = [], 0, 0, 0
    for a in parsed:
        d = a.get("effective_date") or a.get("ex_date")
        if not d or d < start:
            continue
        tx = m.ledger_transaction(a, a["symbol"])
        if tx is None:
            continue
        base = [{"type": "DEPOSIT", "at": "2000-01-03T15:00:00Z", "amount": 1e6, "source_id": "dep"},
                {"type": "FILL", "at": "2000-01-04T15:00:00Z", "symbol": a["symbol"], "side": "buy", "qty": 100, "price": 100.0, "source_id": "f"}]
        b = L.Book().apply_all(base + [tx, dict(tx)])
        legs = a.get("legs") or ([{"new_symbol": a.get("new_symbol"), "ratio": a.get("ratio"), "cost_fraction": 1.0}] if a.get("new_symbol") else [])
        cash = 100 * float(a.get("cash_per_share") or 0)
        if a["type"] == "share_class_change":
            scc += 1
            if not SM.same_issuer(a.get("old_cusip"), a.get("new_cusip")):
                failures.append({"event": a["source_id"], "why": "typed share-class change without a shared issuer number"})
        if len(legs) > 1 and any(l.get("cost_fraction") is None for l in legs):
            refused += 1
            if not any("cost-allocation" in e for e in b.errors):
                failures.append({"event": a["source_id"], "why": "multi-leg conversion without cost fractions was not refused"})
            checked += 1
            continue
        for l in legs:
            if l["new_symbol"] == a["symbol"]:
                continue
            got = b.positions().get(l["new_symbol"], {}).get("qty", 0.0)
            if abs(got - 100 * float(l["ratio"])) > 1e-6:
                failures.append({"event": a["source_id"], "why": f"{a['symbol']} -> {l['new_symbol']}: {got:g} shares, expected {100 * float(l['ratio']):g}"})
        if legs and len(legs) == 1 and legs[0]["new_symbol"] != a["symbol"]:
            p = b.positions().get(legs[0]["new_symbol"], {})
            carried = max(0.0, 10_000 - cash)
            if abs(p.get("qty", 0) * p.get("avg", 0) - carried) > 0.01:
                failures.append({"event": a["source_id"], "why": f"cost carried {p.get('qty', 0) * p.get('avg', 0):,.2f}, expected {carried:,.2f}"})
        if len([e for e in b.errors if "applied twice" in e]) != 1:
            failures.append({"event": a["source_id"], "why": "fed twice was not applied exactly once"})
        checked += 1
    res = {"fetched_at": now(), "window": [start, end], "events": len(parsed), "checked": checked, "failures": failures,
           "share_class_changes": scc, "refused_multi_leg": refused, "kinds": {k: len(v) for k, v in acts.items()},
           "problems": probs[:10], "source": "Alpaca market data GET /v1/corporate-actions (all symbols)"}
    _write("ca_forward.json", res)
    return {k: res[k] for k in ("events", "checked", "share_class_changes", "refused_multi_leg", "kinds")} | {"failures": len(failures)}


# ---------------------------------------------------------------------------------------------------- official times
CPI_RX = re.compile(r"embargoed until\s+(\d{1,2}):(\d{2})\s*([ap])\.?m\.?\s*\(ET\)\s*\w+,\s*([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})", re.I)


def official_times() -> dict:
    """When the Fed's FOMC statement and the BLS CPI release were actually published, from their own sites."""
    from zoneinfo import ZoneInfo
    from ..news import sources as S
    p = OUT / "official_times.json"
    try:
        cur = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cur = {}
    try:
        for it in S.fed_press():
            if re.search(r"FOMC statement", it["headline"], re.I):
                if it["published_at"] > (cur.get("FOMC_last_seen") or {}).get("published_at", ""):
                    cur["FOMC_last_seen"] = {"published_at": it["published_at"], "headline": it["headline"]}   # proves the parser works
            if re.search(r"FOMC statement", it["headline"], re.I) and it["published_at"] >= START:
                if "FOMC" not in cur or it["published_at"] < cur["FOMC"]["published_at"]:
                    cur["FOMC"] = {"published_at": it["published_at"], "headline": it["headline"], "url": it["url"],
                                   "source": "Federal Reserve press-release RSS (pubDate)"}
    except Exception as e:                                # noqa: BLE001
        cur.setdefault("errors", []).append(f"{now()} fed: {str(e)[:100]}")
    st, body = S.http_get("https://www.bls.gov/news.release/cpi.nr0.htm", "text/html")
    if st == 200:
        t = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", body.decode("utf-8", "replace")))
        m = CPI_RX.search(t)
        if m:
            h, mi, ap, mon, day, yr = m.groups()
            hh = int(h) % 12 + (12 if ap.lower() == "p" else 0)
            dt = datetime.strptime(f"{yr} {mon} {day} {hh}:{mi}", "%Y %B %d %H:%M").replace(tzinfo=ZoneInfo("America/New_York"))
            at = dt.astimezone(timezone.utc).isoformat()
            cur["CPI_page_now"] = {"published_at": at, "seen_at": now()}                 # proves the parser works
            if at >= START and "CPI" not in cur:
                cur["CPI"] = {"published_at": at, "source": "BLS CPI news release page (embargo time)",
                              "url": "https://www.bls.gov/news.release/cpi.nr0.htm"}
        else:
            cur.setdefault("errors", []).append(f"{now()} bls: page fetched but no embargo line found (format changed?)")
    else:
        cur.setdefault("errors", []).append(f"{now()} bls: HTTP {st}")
    cur["errors"] = (cur.get("errors") or [])[-10:]
    cur["checked_at"] = now()
    _write("official_times.json", cur)
    return {k: v for k, v in cur.items() if k != "errors"}


# ---------------------------------------------------------------------------------------------------- accounting history
BROKER_HISTORY = " (broker history)"


def session_close_utc(cal: dict, session: str) -> str | None:
    """The close of one NYSE session in UTC, from the saved exchange calendar (16:00 New York; 13:00 on half days)."""
    from zoneinfo import ZoneInfo
    for x in cal.get("sessions") or []:
        if isinstance(x, dict) and x.get("date") == session:
            hh, mm = (x.get("close") or "16:00").replace(":", "")[:2], (x.get("close") or "16:00").replace(":", "")[2:4]
            dt = datetime.fromisoformat(f"{session}T{hh}:{mm}:00").replace(tzinfo=ZoneInfo("America/New_York"))
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def _utc(t) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _stale(as_of, close: str | None, session: str) -> str | None:
    """Why a reconciliation against the broker's own history is not an observation of this session, or None."""
    a, c = _utc(as_of), _utc(close)
    if c is None:
        return f"{session} has no close in the saved exchange calendar"
    if a is None:
        return "the time the broker was read is not recorded"
    if a < c:
        return (f"the broker was last read at {as_of}, before the close of {session} ({close}): the ledger was compared with an "
                f"older broker state, which says nothing about this session")
    return None


def accounting_history(acc: dict, out=None, at: str | None = None) -> dict:
    """One line per daily run: the session it closes and each ledger's reconciliation result (FC-01).

    A reconciliation against the broker's own history counts for a session only if the broker was read after that
    session closed. When an account cannot be read (9-11 Dec 2026: the long-term key was empty in the run), the saved
    file of an earlier day is still on disk and still reconciles; that ledger is then left out of the line and listed
    under `not_observed` with the reason, so the session is not counted as observed."""
    out = out or OUT
    at = at or now()
    cal = json.loads((out / "calendar.json").read_text(encoding="utf-8"))
    days = sorted(s["date"] if isinstance(s, dict) else s for s in cal.get("sessions") or [])
    # the session a run observes is the last one that has CLOSED by the time of the run, not the last one whose date
    # the UTC clock has reached: the 22:10 UTC job often starts after midnight UTC (00:45 on 22 Dec 2026), and a run
    # during a session says nothing about that session yet
    session = close = None
    for d in reversed([d for d in days if d <= at[:10]]):
        c = session_close_utc(cal, d)
        if _utc(c) is not None and _utc(c) <= _utc(at):
            session, close = d, c
            break
    accounts, missing = {}, {}
    for k, v in acc.items():
        if not isinstance(v, dict) or v.get("status") == "BLOCKED":
            continue
        why = _stale(v.get("broker_as_of"), close, session) if k.endswith(BROKER_HISTORY) else None
        if why:
            missing[k] = why
            continue
        accounts[k] = {"ok": bool((v.get("reconciliation") or {}).get("ok")), "status": (v.get("reconciliation") or {}).get("status"),
                       "broker_as_of": v.get("broker_as_of")}
    line = {"session": session, "checked_at": at, "accounts": accounts, **({"not_observed": missing} if missing else {})}
    from ..learn.core import Log
    L = Log(out / "accounting_history.jsonl")               # hash-chained like every log in state/reality
    rid = f"ACC-{line['session']}-{line['checked_at']}"
    if not L.get(rid):
        L.append("accounting", rid, line, "bot/reality/fresh.py")
    return line


def correct_accounting_history(out=None, at: str | None = None, start: str = START) -> dict:
    """Lines written before 12 Dec 2026 do not say when the broker was read. Where the broker file on disk is still
    older than a session's close, that session's line cannot have used a read made after it: a new line is appended
    for the session with that ledger moved to `not_observed` (the first line is kept; the last line of a session is
    the one FC-01 judges). Run while the old broker file is still on disk; a line already corrected is left alone."""
    from ..learn.core import Log
    out = out or OUT
    at = at or now()
    cal = json.loads((out / "calendar.json").read_text(encoding="utf-8"))
    L = Log(out / "accounting_history.jsonl")
    last = {}
    for r in L.load():
        if r.get("kind") == "accounting" and (r["data"].get("session") or "") >= start:
            last[r["data"]["session"]] = r
    fixed = []
    for session, r in sorted(last.items()):
        d = r["data"]
        if d.get("correction_of") or d.get("not_observed"):
            continue
        close = session_close_utc(cal, session)
        missing = {}
        for k, v in (d.get("accounts") or {}).items():
            if not k.endswith(BROKER_HISTORY) or v.get("broker_as_of"):
                continue                                     # a line that records the read time was judged when written
            try:
                read = json.loads((out / f"broker_{k[:-len(BROKER_HISTORY)]}.json").read_text(encoding="utf-8")).get("fetched_at")
            except (OSError, ValueError):
                continue                                     # no file: nothing can be shown either way
            why = _stale(read, close, session)
            if why and _utc(read) is not None:
                missing[k] = why
        if not missing:
            continue
        L.append("accounting", f"ACC-{session}-CORRECTION-{at}",
                 {"session": session, "checked_at": d.get("checked_at"), "corrected_at": at, "correction_of": r["id"],
                  "accounts": {k: v for k, v in (d.get("accounts") or {}).items() if k not in missing}, "not_observed": missing,
                  "why": "the first line counted a reconciliation against a broker file read before this session closed"},
                 "bot/reality/fresh.py (correction)")
        fixed.append(session)
    return {"corrected": fixed, "at": at}


def forward_checks() -> dict:
    from . import forward_checks as FC
    added = FC.register()
    res = FC.evaluate()
    return {"registered_now": added, "results": {k: v["result"] for k, v in res.items()}}


def everything() -> dict:
    """The first run of every new job (each guarded: one failure does not stop the rest)."""
    out = {}
    for name, fn in (("treasury", treasury), ("consensus", consensus), ("level4", level4), ("reorg", reorg),
                     ("official_times", official_times), ("ca_forward", ca_forward), ("level4_forward", level4_forward),
                     ("forward_checks", forward_checks)):
        try:
            out[name] = fn()
        except Exception as e:                            # noqa: BLE001
            out[name] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        print(f"== {name}:", json.dumps(out[name], default=str)[:1500], flush=True)
    return out


# ---------------------------------------------------------------------------------------------------- diagnosis (stdout only)
KEEP_WORDS = {"EPS", "Adj", "Adj.", "Adjusted", "Beats", "Beat", "Misses", "Miss", "Estimate", "Estimates", "Est", "Est.", "Sales", "Revenue",
              "vs", "vs.", "Vs", "Versus", "In-Line", "Inline", "With", "Up", "Down", "From", "YoY", "Q1", "Q2", "Q3", "Q4", "FY", "Reports",
              "Guidance", "Sees", "Above", "Below", "Consensus", "consensus", "Analyst", "Analysts", "analysts", "Expect", "Expected",
              "expected", "expect", "estimate", "estimates", "estimated", "of", "on", "the", "a", "for", "per", "share", "earnings", "Earnings",
              "Preview", "preview", "Results", "results", "revenue", "sales", "EPS,", "beat", "missed", "topped", "Street", "Wall"}


def _mask(text: str) -> str:
    """The structure of a sentence without its content: words outside a short finance vocabulary become 'x'
    (numbers stay as '#'). Used to diagnose a feed's format without reproducing licensed text."""
    out = []
    for t in text.split():
        core = t.strip(",.:;()\"'")
        if core in KEEP_WORDS:
            out.append(core)
        elif re.match(r"^[\$\(\-]?[\d.,]+[BMK%)]?$", core):
            out.append("$#" if "$" in core else "#")
        else:
            out.append("x")
    return re.sub(r"(x )+x", "x…", " ".join(out))


def consensus_diagnose(symbols=("NVDA", "COST", "V"), per_window: int = 6) -> dict:
    """What the connected news feed actually carries around each results release: counts by publisher and the
    masked shape of items that mention estimates. Printed to the run log only; nothing is saved."""
    import collections
    from . import consensus as C
    api = _api()
    out = {}
    for sym in symbols:
        d = json.loads((OUT / f"earnings_{sym}.json").read_text(encoding="utf-8"))
        rows = []
        for rel in d.get("releases") or []:
            t0 = C._t(rel["at"])
            if t0.isoformat() < "2026-04-01":
                continue
            items = C.news(api, sym, (t0 - timedelta(days=7)).isoformat().replace("+00:00", "Z"), (t0 + timedelta(days=2)).isoformat().replace("+00:00", "Z"))
            pubs = collections.Counter((i.get("source") or "?") + "/" + (i.get("author") or "?")[:20] for i in items)
            hits = []
            for i in items:
                txt = (i.get("headline") or "") + " || " + C.text_of(i)
                if re.search(r"\bestimate|\bconsensus|analysts? expect|\bEPS\b|\bbeat|\bmiss", txt, re.I):
                    sent = [s for s in re.split(r"(?<=[.!?])\s+", txt) if re.search(r"estimate|consensus|expect|EPS|beat|miss", s, re.I)][:2]
                    hits.append({"at": i["created_at"], "offset_h": round((C._t(i["created_at"]) - t0).total_seconds() / 3600, 1),
                                 "headline_shape": _mask(i.get("headline") or ""), "sentence_shapes": [_mask(s)[:220] for s in sent]})
            rows.append({"release": rel["at"], "items": len(items), "publishers": dict(pubs.most_common(4)), "estimate_mentions": len(hits),
                         "examples": hits[:per_window]})
        out[sym] = rows
        print(f"== {sym}:", json.dumps(rows, default=str)[:6000], flush=True)
    return {"symbols": list(out), "note": "printed to the log only"}


def treasury_raw() -> dict:
    """Print the real field names of TreasuryDirect's records and one record's dates, times and results (public
    domain), to map the service's names onto the parser."""
    from . import treasury as T
    out = {}
    for path, q in (("announced", {"format": "json"}), ("auctioned", {"format": "json", "type": "Note", "days": 40})):
        try:
            rows = T._get(path, q)
        except Exception as e:                            # noqa: BLE001
            print(f"== {path}: error {e}")
            continue
        keys = sorted({k for r in rows for k in r})
        for i in range(0, len(keys), 40):
            print(f"== {path} keys {i}:", ",".join(keys[i:i + 40]), flush=True)
        if rows:
            r = rows[0]
            pick = {k: v for k, v in r.items() if re.search(r"auction|date|time|high|bid|dealer|total|term|type|cusip|offering|reopen|soma|award",
                                                              k, re.I) and v not in (None, "")}
            items = sorted(pick.items())
            for i in range(0, len(items), 25):
                print(f"== {path} first {i}:", json.dumps(dict(items[i:i + 25])), flush=True)
        out[path] = {"rows": len(rows), "keys": len(keys)}
    return out
