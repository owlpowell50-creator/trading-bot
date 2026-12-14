"""The announced-deal dataset: one record per target and deal, from SEC filings only (public data, committable).

How a deal is found (no look-ahead in the SELECTION, so a back-test may use it):
  A deal enters the dataset on the day its target first files a deal document: a merger proxy or information statement
  (PREM14A, DEFM14A, PREM14C, DEFM14C) or a tender-offer statement (SC 14D9, SC14D9C), from EDGAR's quarterly form
  indexes 2008-2025. Every deal that reached that stage is in, whatever happened later. Deals that broke BEFORE the
  target filed anything are not (they are invisible to this rule, and the strategy never enters them either); the
  report says the break rate is therefore a rate for deals that reached a filing.

What is recorded (each with the filing it came from):
  terms        cash per share, stock exchange ratio, deal type (cash | stock | mixed | election), CVR, collar
               (parse.consideration on the definitive document, else the first)
  dates        first deal filing (entry signal), announcement (the merger-agreement 8-K item 1.01, a 425 or a SC14D9C
               in the 150 days before), expected close (parse.expected_close), outcome date
  outcome      completed            an 8-K with item 5.01 (change in control) or 2.01 with 3.01, else an exchange
                                    Form 25 / a Form 15 deregistration, after the first filing
               completed_late       the same, but more than max(540 days, expected close + 365 days) after the first
                                    filing: probably a later, different transaction (counted with the breaks)
               broken               an 8-K (item 1.02, or a news 8-K with 8.01/7.01 only) whose text says the merger
                                    agreement HAS BEEN terminated, and no completion within 400 days after it
               terminated_then_acquired  terminated, then completed within 400 days (usually a higher bid)
               broken_inferred      no completion and no termination 8-K, but the company still filed 10-Q/10-K more
                                    than 15 months after the first deal filing
               pending              no outcome yet and the first filing is less than 15 months before the data end
               unknown              anything else (stopped filing without a completion signal)
  renegotiated the cash price in the definitive document differs from the first, or an amended 14D-9 raises/lowers it
  size         record-date shares outstanding x cash price (equity value), when both parse
  flags        regulators, regulatory score, financing condition, go-shop, going private, hostile, acquirer-side
  role         target | acquirer (an acquirer's own share-issuance proxy is excluded from the target set)
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from typing import Callable, Dict, Iterable, List, Optional

from . import parse as P

EPISODE_DAYS = 540
OUTCOME_WINDOW = 400
INFER_DAYS = 456          # 15 months
BLANK_CHECK_SIC = "6770"
COMPLETE_FORMS = ("25-NSE", "25", "15-12B", "15-12G", "15-15D")
PERIODIC = ("10-Q", "10-K", "10-K405", "10-KT", "20-F", "40-F")
NEW_DEAL_FORMS = ("PREM14A", "PREM14C", "SC14D9C")
DEFINITIVE_FORMS = ("DEFM14A", "DEFM14C", "SC 14D9")


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def episodes(rows: Iterable[dict]) -> Dict[int, List[List[dict]]]:
    """Deal-form index rows grouped by CIK, then into episodes: a new episode starts when a filing comes more than
    EPISODE_DAYS after the current episode's first filing."""
    by: Dict[int, List[dict]] = {}
    seen = set()
    for r in rows:
        k = (r["cik"], r["accession"])
        if k in seen:
            continue
        seen.add(k)
        by.setdefault(r["cik"], []).append(r)
    out = {}
    for cik, rs in by.items():
        rs.sort(key=lambda r: (r["date"], r["accession"]))
        eps: List[List[dict]] = []
        for r in rs:
            new = not eps or (_d(r["date"]) - _d(eps[-1][0]["date"])).days > EPISODE_DAYS
            if not new and r["form"] in NEW_DEAL_FORMS:
                # a fresh preliminary proxy or announcement after a definitive one is a new deal (e.g. a second bidder)
                new = any(x["form"] in DEFINITIVE_FORMS and (_d(r["date"]) - _d(x["date"])).days > 30 for x in eps[-1])
            if new:
                eps.append([r])
            else:
                eps[-1].append(r)
        out[cik] = eps
    return out


def _items(f: dict) -> List[str]:
    return [x.strip() for x in str(f.get("items") or "").split(",") if x.strip()]


def is_completion_8k(f: dict) -> bool:
    """A change in control (item 5.01), or a completed acquisition WITH a delisting notice (2.01 and 3.01). Item 2.01
    alone is not enough: a company also files it when it sells a division."""
    it = _items(f)
    return f.get("form") in ("8-K", "8-K/A") and ("5.01" in it or ("2.01" in it and "3.01" in it))


def is_termination_candidate(f: dict) -> bool:
    """An 8-K that may announce the end of the merger agreement: item 1.02, or a plain news 8-K (8.01 / 7.01 only).
    Its text decides (parse.merger_termination)."""
    it = set(_items(f))
    if f.get("form") != "8-K" or is_completion_8k(f):
        return False
    return "1.02" in it or (bool(it & {"8.01", "7.01"}) and it <= {"8.01", "7.01", "9.01"})


def announcement(filings: List[dict], t0: str) -> dict:
    """The announcement before the first deal filing: the EARLIEST of a 425, a SC14D9C (both filed the day a deal is
    announced) or an 8-K with item 1.01 (the merger agreement; later 1.01s are usually amendments or financing) in the
    120 days before, else the first deal filing itself."""
    lo = (_d(t0) - timedelta(days=120)).isoformat()
    c = sorted((f["filingDate"], f.get("form")) for f in filings
               if lo <= f.get("filingDate", "") <= t0 and (f.get("form") in ("425", "SC14D9C", "SC 14D9C")
                                                           or (f.get("form") == "8-K" and "1.01" in _items(f))))
    if c:
        return {"date": c[0][0], "source": f"earliest {c[0][1]}" + (" item 1.01" if c[0][1] == "8-K" else "")}
    return {"date": t0, "source": "first deal filing (no earlier announcement filing found)"}


MAX_TEXT_CHECKS = 10


def outcome(filings: List[dict], t0: str, data_end: str, is_merger_termination: Callable[[dict], Optional[bool]],
            expected_close: Optional[str] = None) -> dict:
    """Outcome after the first deal filing t0, from the company's filing list (see the module docstring)."""
    after = sorted((f for f in filings if f.get("filingDate", "") > t0), key=lambda f: f["filingDate"])
    comp = None
    for f in after:
        if is_completion_8k(f):
            comp = {"date": f["filingDate"], "evidence": f"8-K items {f.get('items')} ({f['accessionNumber']})"}
            break
    if comp is None:
        for f in after:
            if f.get("form") in COMPLETE_FORMS and (_d(f["filingDate"]) - _d(t0)).days <= 730:
                comp = {"date": f["filingDate"], "evidence": f"{f['form']} ({f['accessionNumber']})"}
                break
    term, checked = None, 0
    horizon = (_d(t0) + timedelta(days=900)).isoformat()
    for f in after:
        if (comp and f["filingDate"] > comp["date"]) or f["filingDate"] > horizon or checked >= MAX_TEXT_CHECKS:
            break
        if is_termination_candidate(f):
            checked += 1
            ok = is_merger_termination(f)
            if ok:
                term = {"date": f["filingDate"], "evidence": f"8-K items {f.get('items')}: merger agreement terminated ({f['accessionNumber']})"}
                break
    if term:
        if comp and (_d(comp["date"]) - _d(term["date"])).days <= OUTCOME_WINDOW:
            return {"status": "terminated_then_acquired", "date": term["date"], "completed_date": comp["date"],
                    "evidence": term["evidence"] + "; then " + comp["evidence"]}
        return {"status": "broken", "date": term["date"], "evidence": term["evidence"]}
    if comp:
        late = max(540, ((_d(expected_close) - _d(t0)).days + 365) if expected_close else 540)
        if (_d(comp["date"]) - _d(t0)).days > late:
            return {"status": "completed_late", "date": comp["date"],
                    "evidence": comp["evidence"] + f"; more than {late} days after the first filing: probably a later, "
                                                   "different transaction (the original deal likely failed)"}
        return {"status": "completed", "date": comp["date"], "evidence": comp["evidence"]}
    late = [f for f in after if f.get("form") in PERIODIC and (_d(f["filingDate"]) - _d(t0)).days > INFER_DAYS]
    if late:
        return {"status": "broken_inferred", "date": None,
                "evidence": f"no completion or termination filing; still filing {late[0]['form']} on {late[0]['filingDate']}"}
    if (_d(data_end) - _d(t0)).days < INFER_DAYS:
        return {"status": "pending", "date": None, "evidence": f"no outcome filing by {data_end}"}
    return {"status": "unknown", "date": None, "evidence": "stopped filing without a completion or termination signal"}


def _sub_filing(sub: dict, accession: str) -> Optional[dict]:
    for f in sub["filings"]:
        if f["accessionNumber"] == accession:
            return f
    return None


def build_deal(ep: List[dict], sub: dict, fetch_doc: Callable[[int, str, str], Optional[str]], data_end: str,
               fetch_header: Optional[Callable[[int, str], Optional[dict]]] = None,
               acquirer_sub: Optional[Callable[[int], Optional[dict]]] = None) -> dict:
    """One deal record from an episode of deal-form filings and the company's submissions."""
    cik = sub["cik"]
    first = ep[0]
    t0 = first["date"]
    fl = sub["filings"]
    f0 = _sub_filing(sub, first["accession"]) or {}
    lo, hi = t0, (_d(t0) + timedelta(days=EPISODE_DAYS)).isoformat()
    ep_f = sorted((f for f in fl if lo <= f["filingDate"] <= hi), key=lambda f: f["filingDate"])
    defin = [f for f in ep_f if f["form"] in ("DEFM14A", "DEFM14C")] or [f for f in ep_f if f["form"] == "SC 14D9"]
    rec = {"deal_id": f"MA-{cik}-{t0}", "target_cik": cik, "target_name": sub.get("name"), "sic": sub.get("sic"),
           "first_filing": {"form": first["form"], "date": t0, "accession": first["accession"],
                            "accepted": f0.get("acceptanceDateTime")},
           "deal_forms": sorted({f["form"] for f in ep}), "problems": []}
    doc0 = fetch_doc(cik, first["accession"], f0.get("primaryDocument")) if f0 else None
    docd = None
    if defin and defin[0]["accessionNumber"] != first["accession"]:
        docd = fetch_doc(cik, defin[0]["accessionNumber"], defin[0].get("primaryDocument"))
    main = docd or doc0
    rec["terms_source"] = (defin[0]["accessionNumber"] if docd else first["accession"])
    if not main:
        rec["problems"].append("no document text")
        main = ""
    c = P.consideration(main)
    c0 = P.consideration(doc0) if (doc0 and docd) else c
    if c["type"] is None and doc0 and docd:      # the definitive parse failed: fall back to the first document
        c, rec["terms_source"] = c0, first["accession"]
    fl_ = P.flags(main)
    keys = ("type", "cash", "ratio", "acquirer_name_in_ratio", "cvr", "collar", "election")
    rec["terms"] = {k: c[k] for k in keys}
    # what was knowable on the FIRST filing day (the back-test enters on these, never on the later definitive text)
    rec["definitive"] = ({"form": defin[0]["form"], "date": defin[0]["filingDate"], "accession": defin[0]["accessionNumber"]}
                         if docd else None)
    rec["terms_first"] = {k: c0[k] for k in keys} if doc0 else None
    rec["flags_first"] = P.flags(doc0) if doc0 else None
    rec["expected_close_first"] = P.expected_close(doc0, t0)["date"] if doc0 else None
    rec["terms_snippet"] = (c.get("snippet_cash") or c.get("snippet_ratio") or "")[:400]
    rec["flags"] = fl_
    own = P._tokens(sub.get("name") or "")
    an = c.get("acquirer_name_in_ratio")
    if an and c["type"] in ("stock", "mixed", "election"):
        role = "acquirer" if (own and (P._tokens(an) & own)) else "target"
    else:
        role = "acquirer" if fl_["acquirer_side"] else "target"
    rec["role"] = role
    rec["expected_close"] = P.expected_close(main, defin[0]["filingDate"] if docd else t0)
    if rec["expected_close"]["date"] is None and doc0 and docd:
        rec["expected_close"] = P.expected_close(doc0, t0)
    rec["shares_outstanding"] = P.shares_outstanding(main)
    rec["equity_value_usd"] = (rec["shares_outstanding"] * c["cash"]) if (rec["shares_outstanding"] and c["cash"]) else None
    # renegotiation: definitive vs first, then the latest amended 14D-9s
    reneg = None
    if docd and doc0 and c0["cash"] and c["cash"] and abs(c["cash"] / c0["cash"] - 1) > 0.005:
        reneg = {"direction": "up" if c["cash"] > c0["cash"] else "down", "from": c0["cash"], "to": c["cash"],
                 "evidence": "first vs definitive document"}
    amends = [f for f in ep_f if f["form"] in ("SC 14D9/A", "DEFR14A", "DEFM14A/A")][-3:]
    for f in amends:
        tx = fetch_doc(cik, f["accessionNumber"], f.get("primaryDocument"))
        pc = P.price_change(tx or "")
        if pc and (c["cash"] is None or abs(pc["to"] / c["cash"] - 1) > 0.005):
            reneg = dict(pc, evidence=f"{f['form']} {f['accessionNumber']}")
    rec["renegotiated"] = reneg
    rec["final_cash"] = (reneg or {}).get("to") or c["cash"]
    # tickers
    ment = P.tickers(main) + (P.tickers(doc0) if doc0 and docd else [])
    # the symbol from the filing text is used whatever the outcome (SEC's current ticker list only knows companies that
    # still trade, i.e. mostly broken deals: using it would make the sample depend on the outcome)
    rec["target_ticker"] = P.pick_ticker(ment, sub.get("name") or "", an)
    rec["target_ticker_source"] = "filing text" if rec["target_ticker"] else None
    rec["sec_current_tickers"] = sub.get("tickers") or []
    rec["announcement"] = announcement(fl, t0)
    def _term(f):
        tx = fetch_doc(cik, f["accessionNumber"], f.get("primaryDocument"))
        return None if tx is None else P.merger_termination(tx)
    rec["outcome"] = outcome(fl, t0, data_end, _term, rec.get("expected_close_first") or rec["expected_close"].get("date"))
    od = rec["outcome"].get("completed_date") or rec["outcome"].get("date")
    rec["days_first_filing_to_outcome"] = (_d(od) - _d(t0)).days if od else None
    # acquirer for stock deals: the filer of the first 425 about the target
    rec["acquirer"] = None
    if role == "target" and c["type"] in ("stock", "mixed", "election") and fetch_header:
        f425 = [f for f in fl if f["form"] == "425" and rec["announcement"]["date"] <= f["filingDate"] <= hi]
        for f in f425[:3]:
            h = fetch_header(cik, f["accessionNumber"])
            if h and h.get("filed_by_cik") and int(h["filed_by_cik"]) != cik:
                acq = {"cik": int(h["filed_by_cik"]), "name": h.get("filed_by_name"), "ticker": None}
                s2 = acquirer_sub(acq["cik"]) if acquirer_sub else None
                if s2 and s2.get("tickers"):
                    acq["ticker"] = s2["tickers"][0]
                else:
                    acq["ticker"] = P.pick_ticker(ment, acq["name"] or "", sub.get("name"), own_doc=False)
                rec["acquirer"] = acq
                break
    rec["excluded"] = exclusions(rec)
    return rec


def exclusions(rec: dict) -> List[str]:
    """Why a record is not a tradable target deal (empty list = in the target set)."""
    why = []
    if str(rec.get("sic")) == BLANK_CHECK_SIC:
        why.append("blank-check company (SPAC)")
    if rec.get("role") != "target":
        why.append("acquirer-side filing")
    if not rec["terms"]["type"]:
        why.append("deal terms not parsed")
    if rec["flags"].get("hostile_or_unsolicited"):
        why.append("hostile or unsolicited offer (board recommends rejecting)")
    return why



def merge_resolicitations(deals: List[dict]) -> List[dict]:
    """A second deal record of the same target whose first filing came while the first deal was still open, and that
    ended on the same day, is the SAME deal re-solicited on new terms (Tiffany 2020, Forescout 2020): the first record
    gets `renegotiated` (from its price to the new one) and the second is excluded so the deal is counted and traded
    once. A record after a termination is a new deal (a new bidder) and is kept."""
    by: Dict[int, List[dict]] = {}
    for d in deals:
        by.setdefault(d["target_cik"], []).append(d)
    for rs in by.values():
        rs.sort(key=lambda d: d["first_filing"]["date"])
        for a, b in zip(rs, rs[1:]):
            oa, ob = a["outcome"], b["outcome"]
            end_a = oa.get("completed_date") or oa.get("date")
            if not end_a or b["first_filing"]["date"] > end_a:
                continue
            if oa["status"] in ("broken",) and oa.get("date") and oa["date"] < b["first_filing"]["date"]:
                continue
            same_end = end_a == (ob.get("completed_date") or ob.get("date"))
            if not same_end:
                continue
            ca, cb = (a.get("terms") or {}).get("cash"), (b.get("terms") or {}).get("cash")
            if ca and cb and abs(cb / ca - 1) > 0.005 and not a.get("renegotiated"):
                a["renegotiated"] = {"direction": "up" if cb > ca else "down", "from": ca, "to": cb,
                                     "evidence": f"new deal filing {b['first_filing']['form']} {b['first_filing']['accession']} "
                                                 f"on {b['first_filing']['date']} while the deal was open"}
                a["final_cash"] = cb
            if "re-solicitation of an earlier open deal (counted once)" not in b["excluded"]:
                b["excluded"].append("re-solicitation of an earlier open deal (counted once)")
    return deals

_HDR_FB = re.compile(r"FILED BY:\s*COMPANY DATA:\s*COMPANY CONFORMED NAME:\s*(.+?)\s*CENTRAL INDEX KEY:\s*(\d+)", re.S)


def parse_header(text: str) -> Optional[dict]:
    m = _HDR_FB.search(text or "")
    if not m:
        return None
    return {"filed_by_name": m.group(1).strip(), "filed_by_cik": int(m.group(2))}


def summary(deals: List[dict]) -> dict:
    """Counts the report quotes: by status, by type, by year of first filing, breaks and renegotiations."""
    tgt = [d for d in deals if not d["excluded"]]
    by = lambda key: {k: sum(1 for d in tgt if key(d) == k) for k in sorted({key(d) for d in tgt}, key=str)}
    resolved = [d for d in tgt if d["outcome"]["status"] in ("completed", "broken", "terminated_then_acquired", "broken_inferred",
                                                              "completed_late")]
    br = [d for d in resolved if d["outcome"]["status"] in ("broken", "broken_inferred", "completed_late")]
    br_strict = [d for d in resolved if d["outcome"]["status"] == "broken"]
    return {"records": len(deals), "target_deals": len(tgt),
            "excluded": {r: sum(1 for d in deals if r in d["excluded"]) for r in sorted({r for d in deals for r in d["excluded"]})},
            "by_status": by(lambda d: d["outcome"]["status"]), "by_type": by(lambda d: d["terms"]["type"]),
            "by_year": by(lambda d: d["first_filing"]["date"][:4]),
            "resolved": len(resolved), "broken": len(br), "break_rate": (len(br) / len(resolved)) if resolved else None,
            "broken_with_termination_filing": len(br_strict),
            "break_rate_termination_filing_only": (len(br_strict) / len(resolved)) if resolved else None,
            "topped_or_terminated_then_acquired": sum(1 for d in resolved if d["outcome"]["status"] == "terminated_then_acquired"),
            "renegotiated": sum(1 for d in tgt if d.get("renegotiated")),
            "with_ticker": sum(1 for d in tgt if d.get("target_ticker")),
            "with_expected_close": sum(1 for d in tgt if (d.get("expected_close") or {}).get("date"))}
