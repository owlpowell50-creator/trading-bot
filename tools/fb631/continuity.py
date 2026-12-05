"""
continuity.py - who reported what: SPAC shells, business combinations and accounting predecessors, from SEC disclosures
known at a given time. Standard library only.

Evidence used (all dated, all from EDGAR):
  - 8-K item 5.06 "Change in Shell Company Status": filed when a shell company completes the transaction that makes it
    an operating company (a SPAC's business combination, a reverse merger into a shell). Its acceptance time is the
    combination's public date.
  - 8-K item 2.01 "Completion of Acquisition or Disposition of Assets" in the same filing (supporting).
  - merger-process filings before it (S-4, DEFM14A, PREM14A, 425): supporting.
  - EDGAR former names with their dates (e.g. SPRING VALLEY ACQUISITION CORP. until 2022-04-29).

What it decides, for one registrant (CIK) at one moment:
  - the entity type then: OPERATING COMPANY, SHELL (a SPAC before its combination) or POST-COMBINATION REGISTRANT;
  - for each reported value: whether it was filed by the legal predecessor (the shell, before the combination) or by
    the registrant after it;
  - for a period that ended before the combination: the registrant's own later presentation is the accounting
    predecessor's history (in a reverse recapitalization the operating company is the accounting acquirer, so the
    registrant's comparatives are the operating company's figures; in a forward acquisition they stay the shell's and
    the two then agree). If only the shell's own filing existed at the time, the period is UNRESOLVED: the operating
    company's figures for it were not public in the registrant's filings, and the shell's must not stand in for them.

It never merges two histories on a name match alone, never deletes a record, and labels every value.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

SPAC_NAME = re.compile(r"\b(ACQUISITIONS?|BLANK CHECK|SPAC)\b", re.I)
PROCESS_FORMS = {"S-4", "S-4/A", "F-4", "F-4/A", "DEFM14A", "PREM14A", "DEFM14C", "425"}


def _t(raw: str) -> datetime:
    t = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def classify(filings: list, former_names: list, current_name: str, at: datetime) -> dict:
    """filings: EDGAR rows {accessionNumber, acceptanceDateTime, form, items}; former_names: [{name, from, to}]."""
    known = [f for f in filings if f.get("acceptanceDateTime") and _t(f["acceptanceDateTime"]) < at]
    shell_events = [f for f in known if f.get("form", "").startswith("8-K") and "5.06" in str(f.get("items") or "")]
    process = [f for f in known if f.get("form") in PROCESS_FORMS]
    names_then = [n for n in former_names or [] if (n.get("from") or "")[:10] <= at.date().isoformat()]
    spac_names = [n for n in names_then if SPAC_NAME.search(n.get("name") or "")]
    comb = min(shell_events, key=lambda f: f["acceptanceDateTime"]) if shell_events else None
    ended = [n for n in spac_names if (n.get("to") or "9999")[:10] < at.date().isoformat()]
    inferred = None
    if not comb and ended:
        # the 8-K 5.06 is not in the filing list available here (EDGAR's 'recent' block is limited); EDGAR renamed the
        # registrant away from its SPAC name on this date, which is when the combination took effect: weaker evidence
        last = max(ended, key=lambda n: n.get("to") or "")
        inferred = {"acceptanceDateTime": last["to"], "accessionNumber": None,
                    "items": f"inferred: EDGAR name changed from {last['name']} on {last['to'][:10]}"}
        comb = inferred
    if comb:
        etype = "POST-COMBINATION REGISTRANT"
    elif spac_names and not any((n.get("to") or "9999")[:10] < at.date().isoformat() for n in spac_names) or \
            (SPAC_NAME.search(current_name or "") and not shell_events):
        etype = "SHELL"
    else:
        etype = "OPERATING COMPANY"
    ev = []
    if comb:
        ev.append(f"8-K item 5.06 (change in shell company status) accepted {comb['acceptanceDateTime']} ({comb['accessionNumber']}), "
                  f"items {comb.get('items')}")
    if spac_names:
        ev.append("former name(s) of a SPAC kind: " + "; ".join(f"{n['name']} ({(n.get('from') or '')[:10]}..{(n.get('to') or '')[:10]})" for n in spac_names))
    if process:
        ev.append(f"{len(process)} merger-process filings before the cutoff ({', '.join(sorted({p['form'] for p in process}))})")
    if inferred:
        ev.append(f"combination date inferred from the EDGAR rename ({inferred['items']}): no 8-K item 5.06 in the filings available")
    status = ("RESOLVED: 8-K item 5.06" if comb and not inferred else "RESOLVED (weaker): EDGAR rename date" if inferred
              else "RESOLVED: no shell history" if not spac_names else "UNRESOLVED: a SPAC name is still in use and no combination is disclosed")
    return {"at": at.isoformat(), "entity_type": etype, "combination_at": comb["acceptanceDateTime"] if comb else None,
            "combination_accession": comb["accessionNumber"] if comb else None, "combination_basis": "rename date" if inferred else ("8-K 5.06" if comb else None),
            "evidence": ev, "status": status}


def value_class(accepted_at: str, period_end: str, cont: dict) -> str:
    """The reporting entity behind one value revision."""
    m = cont.get("combination_at")
    if not m:
        return "registrant" if cont.get("entity_type") == "OPERATING COMPANY" else "shell (no combination yet)"
    if accepted_at and _t(accepted_at) < _t(m):
        return "legal predecessor (shell) filing"
    return ("accounting predecessor, presented by the registrant after the combination" if period_end < m[:10]
            else "registrant after the combination")


def usable(cls: str) -> bool:
    """Only the registrant's own presentation describes the business the decision is about."""
    return cls in ("registrant", "registrant after the combination",
                   "accounting predecessor, presented by the registrant after the combination")
