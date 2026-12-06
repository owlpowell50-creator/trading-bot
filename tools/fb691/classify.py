"""
classify.py - which entity presented each SEC value, from EDGAR evidence known at the time (standard library only).

Evidence, all from EDGAR, all dated:
  8-K item 5.06 "Change in Shell Company Status": filed when a shell (a SPAC, a dormant reverse-merger shell) completes
      the transaction that makes it an operating company. Its REPORT date is the closing (the event); its ACCEPTANCE
      time is when the market learned of it.
  EDGAR former names of a SPAC kind (ACQUISITION(S) / BLANK CHECK / SPAC, the words BOT 3's tools/fb631/continuity.py
      uses): weaker evidence; when no 8-K 5.06 exists, the date EDGAR dropped the SPAC name stands for the closing.
  SIC 6770 (blank checks) or a SPAC name still in use, with no combination: a shell for its whole history.
  Each filing's period of report (EDGAR reportDate): financial statements describe the registrant AS IT WAS ON THAT
      DATE. A 10-K filed after the closing for a year that ended before it is still the shell's report - the filing
      date alone cannot tell (BOT 3's rule used it); the report date can.

The five classes (CLASS_VERSION):
  shell                   a value in a report whose period ended before the closing (the legal predecessor's own report)
  accounting predecessor  a value for a period before the closing, presented by the registrant in a report whose
                          period ended on or after the closing (the operating company's history, as the registrant
                          presented it)
  post-merger             a value for a period ending on or after the closing, in the registrant's report (also the cover
                          share count as of a date after the closing, even on a report of the shell's last period)
  valid continuous        a filer with no shell history: every value describes the same business
  unresolved              the presenter cannot be established: no report date; or a report before a shell-status change
                          that shows operating revenue (the filer was not a plain shell then); never used, never merged

Nothing is deleted: every value keeps its class; only the usable classes feed corrected data.
"""
from __future__ import annotations

import re

from tools.fb691 import CLASS_VERSION

SPAC_NAME = re.compile(r"\b(ACQUISITIONS?|BLANK CHECK|SPAC)\b", re.I)
PROCESS_FORMS = {"S-4", "S-4/A", "F-4", "F-4/A", "DEFM14A", "PREM14A", "DEFM14C", "425"}
IPO_FORMS = {"424B1", "424B4"}
PERIODIC = {"10-K", "10-K/A", "10-Q", "10-Q/A", "10-KSB", "10-QSB", "10-KT", "20-F", "10-KSB/A", "10-QSB/A"}
DROP_FORMS = {"3", "4", "5", "3/A", "4/A", "5/A", "144", "144/A", "SC 13G", "SC 13G/A", "SC 13D", "SC 13D/A", "13F-HR",
              "13F-HR/A", "13F-NT", "424B2", "FWP", "D", "D/A", "N-PX", "SD", "CORRESP", "UPLOAD", "LETTER"}
CLASSES = ("shell", "accounting predecessor", "post-merger", "valid continuous", "unresolved")
USABLE = {"accounting predecessor", "post-merger", "valid continuous"}


def _rows(block: dict) -> list:
    n = len(block.get("accessionNumber") or [])
    col = lambda k: block.get(k) or [None] * n  # noqa: E731
    return list(zip(col("accessionNumber"), col("form"), col("filingDate"), col("reportDate"), col("acceptanceDateTime"),
                    col("items")))


def identity(sub: dict, pages: tuple = ()) -> dict:
    """The parts of an EDGAR submissions document the classes need. `pages` are the older-filings files
    (CIK##########-submissions-NNN.json) of the bulk archive: their columns have the same shape as filings.recent."""
    rows = _rows((sub.get("filings") or {}).get("recent") or {})
    for p in pages:
        rows += _rows(p)
    filings, events, process, ipo = {}, [], [], []
    for a, form, fd, rd, acc, items in rows:
        if not a or form in DROP_FORMS:
            continue
        acc = (acc or "")[:19] + "Z" if acc else None
        filings[a] = [form, rd or None, acc, fd]
        if (form or "").startswith("8-K") and "5.06" in str(items or ""):
            events.append({"accession": a, "form": form, "report_date": rd or fd, "accepted": acc or fd, "items": items})
        if form in PROCESS_FORMS:
            process.append(acc or fd)
        if form in IPO_FORMS:
            ipo.append(acc or fd)
    return {"cik": int(sub.get("cik") or 0), "name": sub.get("name") or "", "sic": str(sub.get("sic") or ""),
            "former_names": [{"name": n.get("name"), "from": (n.get("from") or "")[:10], "to": (n.get("to") or "")[:10]}
                             for n in sub.get("formerNames") or []],
            "filings": filings, "events_506": sorted(events, key=lambda e: e["accepted"] or ""),
            "process_forms": sorted(x for x in process if x), "ipo_prospectus": min(ipo) if ipo else None}


def name_at(ident: dict, at: str) -> str:
    """The EDGAR name in effect on a date (a former name covers [from, to); after the last one, the current name)."""
    for n in ident.get("former_names") or []:
        if (n.get("from") or "") <= at[:10] < (n.get("to") or "9999"):
            return n.get("name") or ""
    return ident.get("name") or ""


def combination(ident: dict, at: str = None) -> dict:
    """The filer's shell history as known at `at` (ISO date or time; None = everything in the record).

    kind: continuous (no shell evidence) | combined (closing known) | shell (a shell with no combination yet).
    Order of evidence: an 8-K 5.06 accepted before `at`; a SPAC name in effect at `at` (still a shell); SIC 6770 today
    with no 5.06 (a blank check that never combined: a shell throughout); a SPAC name EDGAR dropped before `at` (weaker:
    the rename date stands for the closing)."""
    at = at or "9999"
    spac_names = [n for n in ident.get("former_names") or []
                  if (n.get("from") or "") <= at[:10] and SPAC_NAME.search(n.get("name") or "")]
    ev = [e for e in ident.get("events_506") or [] if (e.get("accepted") or "") < at]
    out = {"version": CLASS_VERSION, "as_of": None if at == "9999" else at, "kind": "continuous", "basis": None,
           "closing": None, "known_at": None, "accession": None, "events": len(ev), "spac_names": spac_names, "notes": []}
    if ev:
        # one closing may be reported again in an 8-K/A: events within 31 days of each other are the same combination
        groups = []
        for e in sorted(ev, key=lambda e: e["report_date"] or ""):
            if groups and _days(groups[-1][0]["report_date"], e["report_date"]) <= 31:
                groups[-1].append(e)
            else:
                groups.append([e])
        last = min(groups[-1], key=lambda e: e["accepted"])
        out.update(kind="combined", basis="8-K 5.06", closing=(last["report_date"] or last["accepted"])[:10],
                   known_at=last["accepted"], accession=last["accession"])
        if len(groups) > 1:
            out["notes"].append(f"{len(groups)} shell-status changes ({', '.join(g[0]['report_date'] for g in groups)}): "
                                "the latest is the closing; earlier reports that show revenue are unresolved")
        return out
    if SPAC_NAME.search(name_at(ident, at)):
        out.update(kind="shell", basis="SPAC name in use")
        out["notes"].append("a SPAC name is in effect and no combination is disclosed: every report is the shell's")
        return out
    if ident.get("sic") == "6770":
        out.update(kind="shell", basis="SIC 6770 (blank checks), no 8-K 5.06")
        out["notes"].append("a blank check that never disclosed a combination: every report is the shell's")
        return out
    ended = [n for n in spac_names if n.get("to") and n["to"] <= at[:10]]
    if ended:
        last = max(ended, key=lambda n: n["to"])
        # a SPAC files periodic reports as a public shell under its SPAC name; a private-equity acquisition vehicle that
        # later listed (Petco's PET Acquisition LLC, NXP's KASLION Acquisition B.V.) or a merger holdco that never closed
        # files none (amendment 5): without one, the name alone is not evidence of a shell
        periodic = [a for a, f in (ident.get("filings") or {}).items()
                    if (f[0] or "") in PERIODIC and (last.get("from") or "") <= (f[3] or "") <= last["to"] and (f[3] or "") < at[:10]]
        if not periodic:
            out["notes"].append(f"SPAC-like former name {last['name']} ({last.get('from')}..{last['to']}) but no periodic report "
                                "filed under it: an acquisition vehicle, not a public shell")
            return out
        out.update(kind="combined", basis="rename date (weaker)", closing=last["to"], known_at=last["to"])
        out["notes"].append(f"no 8-K 5.06 in EDGAR's list; EDGAR dropped the SPAC name {last['name']} on {last['to']} after "
                            f"{len(periodic)} periodic reports filed under it")
    return out


def _days(a: str, b: str) -> int:
    from datetime import date
    try:
        return abs((date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days)
    except (TypeError, ValueError):
        return 10 ** 6


def report_date(accn: str, ident: dict, maxend: dict) -> tuple:
    f = (ident.get("filings") or {}).get(accn)
    if f and f[1]:
        return f[1], "EDGAR reportDate"
    if maxend.get(accn):
        return maxend[accn], "latest period end among the filing's facts"
    return None, None


def filing_class(accn: str, comb: dict, ident: dict, maxend: dict, posrev: dict) -> str:
    """continuous | registrant | shell | unresolved, for one filing (accession)."""
    if comb["kind"] == "continuous":
        return "continuous"
    if comb["kind"] == "shell":
        return "unresolved" if posrev.get(accn) else "shell"
    rd, _ = report_date(accn, ident, maxend)
    if rd is None:
        return "unresolved"
    if rd < comb["closing"]:
        return "unresolved" if posrev.get(accn) else "shell"
    return "registrant"


def fact_class(end: str, fcls: str, comb: dict, cover_shares: bool = False) -> str:
    if fcls == "continuous":
        return "valid continuous"
    if fcls == "registrant":
        return "accounting predecessor" if end < comb["closing"] else "post-merger"
    if fcls == "shell":
        return "post-merger" if cover_shares and comb.get("closing") and end >= comb["closing"] else "shell"
    return "unresolved"


def first_registrant_month(comb: dict):
    """The first calendar month whose trading is entirely the registrant's (the month after the closing month)."""
    if comb["kind"] != "combined":
        return None
    y, m = int(comb["closing"][:4]), int(comb["closing"][5:7])
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y:04d}-{m:02d}"
