"""
bot/reality/nav.py - Financial Brain 59.0: each paper account's daily net asset value, time-weighted return, drawdown
and SPY over the same days, rebuilt from the ledger (not from the broker's equity line).

For every NYSE session from the account's first transaction: the book as of that session's close (every transaction
up to the close), valued at that day's UNADJUSTED close of each holding (the ledger holds real share counts, so the
marks must be real prices). Two views: the broker's (what Alpaca shows) and the economic one, which also counts a
dividend from its ex-date (Alpaca paper never credits fund distributions). External cash flows (the opening journal)
are not returns. SPY is measured with split- and dividend-adjusted closes over the same sessions.

Prices are used inside the run (GitHub) and are not saved; the daily NAV values, which are this system's own numbers,
are saved with the SHA-256 of the bars they came from.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from . import ledger as L


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def series(txs: list[dict], sessions: list[dict], closes: dict, policy: dict | None = None) -> dict:
    """txs: the account's ledger transactions (sorted); sessions: [{date, close_utc}] oldest first; closes:
    {symbol: {date: raw close}}. Returns the daily rows, the flows, and the missing marks (never guessed)."""
    rows, missing = [], []
    flows = [(t["at"], float(t["amount"]) if t["type"] == "DEPOSIT" else -abs(float(t["amount"])))
             for t in txs if t["type"] in ("DEPOSIT", "WITHDRAWAL")]
    divs = [t for t in txs if t["type"] == "DIVIDEND" and (t.get("ca") or {}).get("ex_date")]
    voided = {t["ref"] for t in txs if t["type"] == "VOID"}
    for s in sessions:
        cut = s["close_utc"]
        upto = [t for t in txs if t["at"] <= cut and t.get("id") not in voided]
        if not any(t["type"] in ("DEPOSIT", "FILL") for t in upto):
            continue
        b = L.Book(policy).apply_all(upto)
        marks = {sym: closes.get(sym, {}).get(s["date"]) for sym in b.positions()}
        gone = [sym for sym, px in marks.items() if px is None]
        if gone:
            missing.append({"date": s["date"], "symbols": gone})
            continue
        v = b.value({k: float(px) for k, px in marks.items()})
        econ = v["nav_broker_view"]
        for t in divs:                                   # entitled from the ex-date; until paid (or forever, if never credited)
            ex = t["ca"]["ex_date"]
            paid_in_cash = t.get("broker_credited", True) and t["at"] <= cut
            if ex <= s["date"] and not paid_in_cash:
                econ += float(t["amount"])
        rows.append({"date": s["date"], "nav_broker": round(v["nav_broker_view"], 2), "nav_economic": round(econ, 2),
                     "cash": round(v["cash"], 2), "positions": len(v["positions"]), "gross": round(v["gross_exposure"], 2)})
    return {"rows": rows, "flows": flows, "missing_marks": missing}


def returns(rows: list[dict], flows: list, key: str) -> dict:
    """Time-weighted return and worst drawdown of one view, starting at the first close after the first deposit."""
    navs = [(f"{r['date']}T23:59:59Z", r[key]) for r in rows]
    if len(navs) < 2:
        return {"cumulative": None, "max_drawdown": None, "note": "fewer than two daily valuations"}
    # a deposit before the first valuation is the starting capital, not a flow inside the series
    inside = [(t, a) for t, a in flows if t > navs[0][0]]
    r = L.twr(navs, inside)
    return {"cumulative": r["cumulative"], "max_drawdown": r["max_drawdown"], "first": navs[0], "last": navs[-1], "days": len(navs)}


def benchmark(adj_closes: dict, dates: list[str]) -> dict:
    """SPY (adjusted closes) from the first to the last of the account's valuation dates."""
    pts = [(d, adj_closes.get(d)) for d in dates if adj_closes.get(d)]
    if len(pts) < 2:
        return {"cumulative": None}
    peak, mdd, first = pts[0][1], 0.0, pts[0][1]
    for _, px in pts:
        peak = max(peak, px)
        mdd = min(mdd, px / peak - 1)
    return {"cumulative": pts[-1][1] / first - 1, "max_drawdown": mdd, "from": pts[0][0], "to": pts[-1][0]}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
