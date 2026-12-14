"""Text parsing of SEC merger filings (public US government data). Pure functions, standard library, no network.

Every function takes the plain text of a filing (HTML already stripped by `html_to_text`) and returns what it found
plus, where useful, the snippet it found it in, so a human can check any parsed number against the filing.

What is parsed (each one is a best effort and says so when it finds nothing):
  consideration(text)   cash per share, stock exchange ratio and the acquirer's name, the deal type
                        (cash | stock | mixed | election), contingent value rights, collars
  tickers(text)         every "under the symbol 'XYZ'" / "(NASDAQ: XYZ)" mention with the 200 characters before it
  expected_close(text)  the closing the filing expects ("second quarter of 2019", "by the end of 2020"), or a tender
                        offer's expiration date, as an ISO date (the END of the stated period: the latest it implies)
  shares_outstanding    the record-date share count ("there were 41,234,567 shares of common stock outstanding")
  flags(text)           regulators named (antitrust second request, CFIUS, EU, China SAMR, FCC, FERC, bank, insurance,
                        utility, nuclear), financing condition, go-shop, going private (Rule 13e-3), hostile or
                        unsolicited (the board recommends REJECTING an offer), acquirer-side filing
  price_change(text)    an amended filing that raises or lowers the offer price ("increase the Offer Price to $X")
"""
from __future__ import annotations

import html
import re
from collections import Counter
from datetime import date, timedelta
from typing import Dict, List, Optional

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v ]+")


def html_to_text(raw: str) -> str:
    """Plain text from an EDGAR HTML or text document: scripts/styles dropped, tags removed, entities decoded, runs of
    whitespace collapsed (one space), paragraphs kept as newlines."""
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>", "\n", s)
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("—", "-").replace("–", "-").replace("​", "")
    s = _WS.sub(" ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def _num(s: str) -> float:
    return float(s.replace(",", ""))


# ------------------------------------------------------------------------------------------------ consideration
_CASH = [
    # "the right to receive $23.50 in cash" / "$23.50 per share in cash" / "$23.50 in cash, without interest"
    re.compile(r"\$\s?(\d{1,4}(?:,\d{3})*(?:\.\d{1,4})?)\s*(?:per\s+share\s*)?(?:of\s+[\w\s]{0,30}?common\s+stock\s*)?,?\s*(?:in\s+cash|net\s+to\s+the\s+(?:seller|holder)s?\s+in\s+cash|in\s+cash,?\s+without\s+interest)", re.I),
    # "$23.50 per Share, net to the seller in cash"
    re.compile(r"\$\s?(\d{1,4}(?:\.\d{1,4})?)\s+per\s+(?:share|Share)[^.;]{0,40}?net\s+to\s+the\s+(?:seller|holder)", re.I),
    # "(the 'Merger Consideration') of $23.50" / "cash consideration of $23.50 per share"
    re.compile(r"(?:cash\s+consideration|offer\s+price|per\s+share\s+merger\s+consideration|merger\s+consideration)[^$.;]{0,60}?(?:of|equal\s+to|is|was)\s+\$\s?(\d{1,4}(?:\.\d{1,4})?)(?!\s*(?:million|billion))", re.I),
]
_EXAMPLE = re.compile(r"(?:for\s+example|if\s+you\s+(?:own|hold)|illustrat)[^.]{0,150}$", re.I)
_NOT_PER_SHARE = re.compile(r"^\s*(?:million|billion|thousand|in\s+the\s+aggregate|aggregate)", re.I)
_RATIO = [
    re.compile(r"(\d{1,3}\.\d{2,6})\s+(?:of\s+a\s+)?(?:validly\s+issued,?\s+)?(?:fully\s+paid\s+and\s+nonassessable\s+)?(?:shares?|share)\s+of\s+(?:the\s+)?(?:common\s+stock\s+of\s+)?([A-Z][\w.,&'\- ]{1,80}?)(?:'s)?\s+(?:Class\s+[A-C]\s+)?(?:common\s+(?:stock|shares)|ordinary\s+shares|common\s+units)", re.I),
    re.compile(r"exchange\s+ratio\s+(?:of|is|equal\s+to|will\s+be)\s+(\d{1,3}\.\d{2,6})", re.I),
]
_COLLAR = re.compile(r"\bcollar\b|volume[\s-]weighted\s+average\s+(?:trading\s+)?price[^.]{0,200}(?:divided|exchange\s+ratio)|floating\s+exchange\s+ratio", re.I)
_CVR = re.compile(r"contingent\s+value\s+right", re.I)
_ELECTION = re.compile(r"cash\s+election|stock\s+election|elect\s+to\s+receive\s+(?:either\s+)?(?:cash|stock|shares)", re.I)
_RTR = re.compile(r"(?:converted\s+into\s+the\s+right\s+to\s+receive|will\s+(?:be\s+entitled\s+to\s+)?receive|right\s+to\s+receive|offer\s+to\s+purchase)", re.I)


def consideration(text: str, window: int = 250_000) -> dict:
    """Cash per share and/or stock exchange ratio. The values that appear most often in the first `window` characters
    win, with a preference for those inside a "right to receive" sentence (the merger consideration itself), so a
    stray dollar figure (a termination fee, a historical price) does not."""
    t = text[:window]
    cash, cash_rtr, ratios, ratio_rtr, names = Counter(), Counter(), Counter(), Counter(), Counter()
    snip = {}
    for rx in _CASH:
        for m in rx.finditer(t):
            after = t[m.end(1):m.end(1) + 20]
            if _NOT_PER_SHARE.match(after):
                continue
            v = _num(m.group(1))
            if not (0.05 <= v <= 5000):
                continue
            if _EXAMPLE.search(t[max(0, m.start() - 160):m.start()]):
                continue          # "if you own 100 shares ... you will receive $143 in cash" is an illustration
            cash[v] += 1
            ctx = t[max(0, m.start() - 250):m.start()]
            if _RTR.search(ctx):
                cash_rtr[v] += 1
            snip.setdefault(("cash", v), t[max(0, m.start() - 160):m.end() + 40])
    for rx in _RATIO:
        for m in rx.finditer(t):
            v = float(m.group(1))
            if not (0.001 <= v <= 50):
                continue
            ratios[v] += 1
            if m.re is _RATIO[0]:
                nm = m.group(2).strip(" ,.")
                if len(nm) > 2 and not re.match(r"(?i)^(our|the|its|such|each|new|parent|holdco|company)$", nm):
                    names[nm] += 1
            ctx = t[max(0, m.start() - 250):m.start()]
            if _RTR.search(ctx):
                ratio_rtr[v] += 1
            snip.setdefault(("ratio", v), t[max(0, m.start() - 160):m.end() + 40])

    def best(main: Counter, all_: Counter):
        src = main if main else all_
        if not src:
            return None, 0
        v, n = src.most_common(1)[0]
        return v, n

    cv, cn = best(cash_rtr, cash)
    rv, rn = best(ratio_rtr, ratios)
    # a ratio seen once with no "right to receive" next to it is noise (e.g. a historical exchange ratio in a table)
    if rv is not None and not ratio_rtr and rn < 2:
        rv = None
    if cv is not None and not cash_rtr and cn < 2:
        cv = None
    election = bool(_ELECTION.search(t))
    if cv is not None and rv is not None:
        kind = "election" if election else "mixed"
    elif cv is not None:
        kind = "cash"
    elif rv is not None:
        kind = "stock"
    else:
        kind = None
    return {
        "type": kind, "cash": cv, "ratio": rv, "acquirer_name_in_ratio": names.most_common(1)[0][0] if names else None,
        "cvr": bool(_CVR.search(t)), "collar": bool(_COLLAR.search(t)), "election": election,
        "cash_counts": dict(cash.most_common(5)), "ratio_counts": dict(ratios.most_common(5)),
        "snippet_cash": snip.get(("cash", cv)), "snippet_ratio": snip.get(("ratio", rv)),
    }


# ------------------------------------------------------------------------------------------------ tickers
_TICK = [
    re.compile(r"under\s+the\s+(?:trading\s+|ticker\s+)?symbols?\s+\"?'?\s*\"?([A-Z]{1,5}(?:[.\-][A-Z]{1,2})?)\s*\"?'?", re.S),
    re.compile(r"\((?:NYSE|Nasdaq|NASDAQ|NYSE\s+American|NYSE\s+MKT|NYSE\s+Amex|AMEX|NasdaqGS|NasdaqGM|NasdaqCM|Nasdaq\s+GS|NYSE\s+Arca)\s*:\s*([A-Z]{1,5}(?:[.\-][A-Z]{1,2})?)\)"),
]
_TICK_STOP = {"A", "I", "THE", "AND", "OR", "OF", "SEC", "NYSE", "LLC", "INC", "CUSIP"}


def tickers(text: str, window: int = 300_000) -> List[dict]:
    t = text[:window]
    out = []
    for rx in _TICK:
        for m in rx.finditer(t):
            s = m.group(1).replace("-", ".")
            if s in _TICK_STOP:
                continue
            out.append({"symbol": s, "context": t[max(0, m.start() - 200):m.start()]})
    return out


def _tokens(name: str) -> set:
    stop = {"inc", "corp", "corporation", "company", "co", "ltd", "limited", "holdings", "holding", "group", "the", "plc",
            "llc", "lp", "trust", "bancorp", "incorporated", "international", "of", "and", "&", "n.v.", "s.a.", "de", "del"}
    return {w for w in re.findall(r"[a-z0-9]+", (name or "").lower()) if w not in stop and len(w) > 1}


def _sentence(ctx: str) -> str:
    """The sentence a mention sits in: the text after the last full stop (an abbreviation such as "Inc." keeps the
    segment before it too when what follows is short)."""
    parts = re.split(r"\.\s", ctx)
    out = parts[-1]
    if len(out) < 30 and len(parts) > 1:
        out = parts[-2] + ". " + out
    return out[-200:]


def pick_ticker(mentions: List[dict], company_name: str, other_name: Optional[str] = None, own_doc: bool = True) -> Optional[str]:
    """The company's own symbol: the mention whose preceding text names the company (or says "our common stock")
    most often; a mention next to the other party's name counts against it. own_doc=False when the filing is the OTHER
    party's (an acquirer's symbol read from the target's proxy): "our common stock" then points away."""
    own, oth = _tokens(company_name), _tokens(other_name or "")
    score = Counter()
    for mm in mentions:
        ctx = _sentence(mm["context"].lower())
        words = set(re.findall(r"[a-z0-9]+", ctx))
        s = 0
        if own & words:
            s += 2
        if re.search(r"\b(our|company's|the company|partnership's)\b[^.]{0,80}(common stock|shares|common units|units|ads)", ctx):
            s += 2 if own_doc else -3
        if oth and (oth & words) and not (own & words):
            s -= 3
        score[mm["symbol"]] += s + 0.1
    if not score:
        return None
    sym, sc = score.most_common(1)[0]
    return sym if sc > 0.5 else None


# ------------------------------------------------------------------------------------------------ expected close
_Q = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4}
_MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"], 1)}
_EXPECT = re.compile(r"(?:expect|anticipate|currently\s+expect|intend|plan)s?(?:ed)?\b[^.]{0,160}?\b(?:clos(?:e|ing)|complet(?:e|ed|ion)|consummat(?:e|ed|ion)|effective)\b[^.]{0,120}", re.I)
_EXPIRE = re.compile(r"(?:offer|tender\s+offer)[^.]{0,80}?(?:will|is\s+scheduled\s+to)\s+expire[^;]{0,160}?\b(?:on|,)\s*(?:\w+day,\s*)?([A-Z][a-z]+\s+\d{1,2},\s*\d{4})", re.S | re.I)


def _end_of_month(y: int, m: int) -> date:
    return (date(y + (m == 12), 1 if m == 12 else m + 1, 1) - timedelta(days=1))


def _period_end(s: str) -> Optional[date]:
    s = s.lower()
    m = re.search(r"\b(first|second|third|fourth|1st|2nd|3rd|4th)\s+(?:calendar\s+|fiscal\s+)?quarter\s+(?:of\s+)?(?:calendar\s+|fiscal\s+(?:year\s+)?)?(\d{4})", s)
    if m:
        return _end_of_month(int(m.group(2)), 3 * _Q[m.group(1)])
    m = re.search(r"\bq([1-4])\s*(?:of\s+)?(\d{4})", s)
    if m:
        return _end_of_month(int(m.group(2)), 3 * int(m.group(1)))
    m = re.search(r"\b(first|second)\s+half\s+(?:of\s+)?(?:calendar\s+|fiscal\s+)?(?:year\s+)?(\d{4})", s)
    if m:
        return _end_of_month(int(m.group(2)), 6 if m.group(1) == "first" else 12)
    m = re.search(r"\b(?:the\s+)?(?:end|middle)\s+of\s+(?:calendar\s+|fiscal\s+)?(?:year\s+)?(\d{4})", s)
    if m:
        return date(int(m.group(1)), 12, 31) if "end" in m.group(0) else date(int(m.group(1)), 6, 30)
    m = re.search(r"\b(early|mid|mid-|late)\s*-?\s*(\d{4})", s)
    if m:
        k = m.group(1).rstrip("-")
        return {"early": _end_of_month(int(m.group(2)), 4), "mid": _end_of_month(int(m.group(2)), 8),
                "late": date(int(m.group(2)), 12, 31)}[k]
    m = re.search(r"\b(" + "|".join(_MONTHS) + r")\s+(?:\d{1,2},\s*)?(\d{4})", s)
    if m:
        return _end_of_month(int(m.group(2)), _MONTHS[m.group(1)])
    m = re.search(r"\b(?:in|during|by)\s+(?:calendar\s+|fiscal\s+)?(?:year\s+)?(\d{4})\b", s)
    if m:
        return date(int(m.group(1)), 12, 31)
    return None


def expected_close(text: str, filed: str, window: int = 300_000) -> dict:
    """The END of the closing period the filing expects, as an ISO date, and the sentence. A date before the filing
    date (a stale sentence) is ignored; the first usable sentence wins (the summary comes first in a proxy)."""
    t = text[:window]
    f = date.fromisoformat(filed)
    m = _EXPIRE.search(t)
    if m:
        try:
            mo, rest = m.group(1).split(" ", 1)
            d = date(int(rest.split(",")[1]), _MONTHS[mo.lower()], int(rest.split(",")[0]))
            if f <= d <= f + timedelta(days=400):
                return {"date": d.isoformat(), "how": "tender offer expiration", "sentence": m.group(0)[:300]}
        except (KeyError, ValueError, IndexError):
            pass
    for m in _EXPECT.finditer(t):
        d = _period_end(m.group(0))
        if d and f <= d <= f + timedelta(days=900):
            return {"date": d.isoformat(), "how": "stated expectation", "sentence": m.group(0)[:300]}
    return {"date": None, "how": "not found", "sentence": None}


# ------------------------------------------------------------------------------------------------ size
_SHARES = re.compile(r"there\s+were\s+([\d,]{5,})\s+shares\s+of\s+(?:our\s+|the\s+company's\s+|[A-Z][\w.,&' ]{0,60}?'s\s+)?(?:class\s+a\s+)?(?:common\s+stock|ordinary\s+shares|common\s+shares)[^.]{0,60}?(?:issued\s+and\s+)?outstanding", re.I)
_SHARES2 = re.compile(r"([\d,]{5,})\s+shares\s+of\s+(?:our\s+)?(?:class\s+a\s+)?common\s+stock\s+(?:were\s+)?(?:issued\s+and\s+)?outstanding\s+(?:and\s+entitled\s+to\s+vote|as\s+of\s+the\s+(?:record\s+date|close\s+of\s+business))", re.I)


def shares_outstanding(text: str, window: int = 400_000) -> Optional[int]:
    t = text[:window]
    for rx in (_SHARES, _SHARES2):
        m = rx.search(t)
        if m:
            n = int(_num(m.group(1)))
            if n >= 10_000:
                return n
    return None


# ------------------------------------------------------------------------------------------------ flags
_REG = {
    "antitrust_second_request": r"second\s+request",
    "cfius": r"\bCFIUS\b|Committee\s+on\s+Foreign\s+Investment",
    "eu_commission": r"European\s+Commission",
    "china_samr": r"\bSAMR\b|State\s+Administration\s+for\s+Market\s+Regulation|\bMOFCOM\b|Ministry\s+of\s+Commerce\s+of\s+the\s+People",
    "fcc": r"\bFCC\b|Federal\s+Communications\s+Commission",
    "ferc": r"\bFERC\b|Federal\s+Energy\s+Regulatory\s+Commission",
    "bank_regulators": r"Board\s+of\s+Governors\s+of\s+the\s+Federal\s+Reserve|\bOCC\b|Comptroller\s+of\s+the\s+Currency|\bFDIC\b",
    "insurance_regulators": r"insurance\s+(?:commissioner|department|regulator)|Department\s+of\s+Insurance|Form\s+A\s+(?:approval|filing|statement)",
    "utility_commissions": r"[Pp]ublic\s+(?:Utilit(?:y|ies)|Service)\s+Commission|Utilities\s+Commission",
    "nuclear_nrc": r"Nuclear\s+Regulatory\s+Commission",
    "uk_cma": r"Competition\s+and\s+Markets\s+Authority",
}
_REG_RX = {k: re.compile(v) for k, v in _REG.items()}
_FIN_NONE = re.compile(r"not\s+(?:subject\s+to|conditioned\s+(?:up)?on)\s+(?:any\s+|a\s+)?(?:financing|the\s+receipt\s+of\s+(?:any\s+)?financing|.{0,40}financing\s+condition)", re.I)
_FIN_COND = re.compile(r"(?:subject\s+to|conditioned\s+(?:up)?on)\s+(?:the\s+)?(?:receipt\s+of\s+|obtaining\s+)?(?:the\s+)?(?:debt\s+)?financing\b|financing\s+condition", re.I)
_REJECT = re.compile(r"recommends?\s+that\s+(?:you|(?:the\s+)?(?:stock|share|unit)holders)\s+(?:reject|not\s+tender|take\s+no\s+action)", re.I)
_ACCEPT = re.compile(r"recommends?\s+that\s+(?:you|(?:the\s+)?(?:stock|share)holders)\s+(?:accept|tender|vote\s+[\"']?for)", re.I)
_ISSUANCE = re.compile(r"(?:share|stock)\s+issuance\s+proposal|issuance\s+of\s+(?:shares\s+of\s+)?(?:our|parent)\s+common\s+stock\s+(?:to\s+[\w\s]{0,40})?(?:in\s+connection\s+with|pursuant\s+to)\s+the\s+merger", re.I)
_YOUR_CONV = re.compile(r"(?:each|your)\s+share[s]?\s+of\s+(?:our\s+|the\s+company's\s+)?(?:class\s+a\s+)?common\s+stock[^.]{0,200}(?:converted\s+into|right\s+to\s+receive)", re.I)


def flags(text: str, window: int = 600_000) -> dict:
    t = text[:window]
    regs = sorted(k for k, rx in _REG_RX.items() if rx.search(t))
    fin_none = bool(_FIN_NONE.search(t))
    fin = (not fin_none) and bool(_FIN_COND.search(t))
    reject, accept = bool(_REJECT.search(t[:120_000])), bool(_ACCEPT.search(t[:120_000]))
    issuance, own_conv = len(_ISSUANCE.findall(t[:200_000])), bool(_YOUR_CONV.search(t[:200_000]))
    score = len([r for r in regs if r != "antitrust_second_request"]) + (2 if "china_samr" in regs else 0) + \
        (1 if "antitrust_second_request" in regs else 0)
    return {
        "regulators": regs, "regulatory_score": score, "regulatory_high": score >= 3 or "china_samr" in regs,
        "financing_condition": fin, "no_financing_condition_stated": fin_none,
        "go_shop": bool(re.search(r"go[\s-]shop", t, re.I)),
        "going_private": bool(re.search(r"Rule\s+13e-3|Schedule\s+13E-3", t)),
        "hostile_or_unsolicited": reject and not accept,
        "acquirer_side": issuance >= 2 and not own_conv,
    }


_PRICE_UP = re.compile(r"(increase|raise|amend|revise|reduc|lower|decrease)\w*\s+(?:the\s+)?(?:offer\s+price|merger\s+consideration|per\s+share\s+(?:merger\s+)?consideration|cash\s+consideration|price\s+per\s+share)[^.$]{0,80}?(?:from\s+\$\s?([\d.]+)\s+)?to\s+\$\s?(\d{1,4}(?:\.\d{1,4})?)", re.I)


def price_change(text: str, window: int = 200_000) -> Optional[dict]:
    m = _PRICE_UP.search(text[:window])
    if not m:
        return None
    verb = m.group(1).lower()
    return {"direction": "down" if verb.startswith(("reduc", "lower", "decrease")) else "up",
            "from": float(m.group(2)) if m.group(2) else None, "to": float(m.group(3)), "sentence": m.group(0)[:300]}


_AGR = r"(?:merger\s+agreement|agreement\s+and\s+plan\s+of\s+merger|plan\s+of\s+merger|acquisition\s+agreement|transaction\s+agreement|arrangement\s+agreement|offer\s+agreement)"
_TERM_DONE = [
    re.compile(r"(?:has|have|had|was|were|been|mutually\s+agreed\s+to|agreed\s+to|elected\s+to|exercised\s+its\s+right\s+to|"
               r"delivered\s+(?:a\s+)?(?:written\s+)?notice\s+(?:of\s+its\s+intent\s+)?to)\s+(?:\w+\s+){0,2}terminat\w*\s+(?:the\s+)?"
               r"(?:[\w\s,]{0,40}?)" + _AGR, re.I),
    re.compile(_AGR + r"(?:(?!agreement)[^.]){0,80}?\b(?:was|has\s+been|had\s+been)\s+(?:\w+\s+)?terminated", re.I),
    re.compile(r"\bterminated\s+(?:the\s+|its\s+|their\s+)?(?:(?!agreement)[\w\s,]){0,40}?" + _AGR, re.I),
    re.compile(r"(?:announced|entered\s+into|executed)\s+(?:a\s+|an\s+)?(?:mutual\s+)?termination\s+(?:agreement|of\s+the\s+" + _AGR + ")", re.I),
]


def merger_termination(text: str, window: int = 120_000) -> bool:
    """The text says the MERGER agreement HAS BEEN terminated (past tense or a termination agreement), not that it may
    be (boilerplate) and not that another agreement (a credit agreement at closing) was."""
    t = text[:window]
    return any(rx.search(t) for rx in _TERM_DONE)
