"""
bot/reality/consensus.py - Financial Brain 57.0: analyst consensus with its source and its timestamp.

Source: the Alpaca news API (data.alpaca.markets/v1beta1/news) under the owner's existing Alpaca data subscription,
the feed the system already reads (bot/news/sources.alpaca_news, FB43): no new external service, account or key.
Measured on 6 Dec 2026: every item this account receives is published by Fiscal.ai (item source 'fiscal.ai'), and the
archive for NVIDIA, Costco and Visa starts in April-May 2026. Fiscal.ai states estimates in free text ("... revenue of
$X billion versus the consensus estimate of $Y billion"); Benzinga's fixed-form headlines (below) are also parsed in
case the feed carries them again.

Two kinds of Benzinga item carry an analyst estimate, and they are kept apart:
  preview    published BEFORE the release ("Analysts estimate that <company> will report an earnings per share (EPS)
             of $X ..."): as_of = the item's publication time, before the event. A point-in-time consensus that a
             decision taken before the release could have used.
  scorecard  published AFTER the release ("<company> Q3 2025 Adj EPS $0.81 Beats $0.75 Estimate, Sales $35.08B Beat
             $33.13B"): the estimate is the pre-release consensus as Benzinga quoted it, but this system could only see
             it after the event. It measures the surprise; it is never usable for a decision before the release.
The provider's own methodology (which analysts, adjusted or GAAP EPS) is Benzinga's; the basis is recorded as the
headline states it ("Adj EPS" = adjusted). Revenue is cross-checked: the headline's reported sales must match the
revenue the company filed in XBRL (bot/reality/events.expectation_checks) or the match is rejected.

Licensing: headlines, article text and the estimate values are Benzinga's. They are used inside the GitHub run only;
the repository keeps derived numbers (surprise in percent, beat/miss, timestamps, the provider's item ids).
Nothing here is typed in or guessed: a release without a matching Benzinga item has NO consensus.
"""
from __future__ import annotations

import html as H
import json
import re
from datetime import datetime, timedelta, timezone  # noqa: F401

from ..data import ROOT

PROVIDER = "Alpaca news API (Fiscal.ai / Benzinga items)"
SOURCES = ("fiscal.ai", "benzinga")
OUT = ROOT / "state" / "reality"
SCALE = {"B": 1e9, "M": 1e6, "K": 1e3, "billion": 1e9, "million": 1e6, "thousand": 1e3}
def _num(name: str) -> str:
    """A dollar amount as Benzinga writes it: $0.81, $(0.12), -$0.12, $ 4.04."""
    return rf"(?P<{name}>-?\$?\s?\(?-?\d+(?:\.\d+)?\)?)"


WORDS = r"Beats|Beat|Misses|Miss|In-Line With|Inline With|In Line With|In-Line|Inline|Meets|Matches|Vs\.?|Versus"
SCORE_EPS = re.compile(r"(?P<adj>Adj(?:usted|\.)?\s+)?(?:Diluted\s+|GAAP\s+)?EPS\s+" + _num("eps") + r"\s+(?P<word>" + WORDS + r")\s+"
                       + _num("est") + r"\s+(?:Estimate|Est\b\.?)", re.I)
SCORE_SALES = re.compile(r"(?:Sales|Revenue)\s+\$\s?(?P<v>\d+(?:\.\d+)?)\s?(?P<u>[BMK])\b\s+(?P<word>" + WORDS + r")\s+"
                         r"\$\s?(?P<e>\d+(?:\.\d+)?)\s?(?P<eu>[BMK])\b", re.I)
PERIOD = re.compile(r"\b(?P<q>Q[1-4]|FY)\s*(?P<y>(?:20)?\d\d)?\b")
PREV_EPS = re.compile(r"(?:analysts?\s+(?:estimate|expect)\w*|consensus\s+estimate\w*)[^$]{0,160}?"
                      r"(?:earnings per share \(EPS\)|EPS|earnings)\s+of\s+" + _num("eps"), re.I)
PREV_REV = re.compile(r"(?:revenue|sales)\s+of\s+\$\s?(?P<v>\d+(?:\.\d+)?)\s*(?P<u>billion|million|thousand|B|M|K)\b", re.I)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _n(s: str) -> float:
    s = s.replace("$", "").replace(" ", "")
    neg = s.startswith("-") or (s.startswith("(") and s.endswith(")"))
    v = float(s.strip("()-"))
    return -abs(v) if neg else v


def _scale(u: str) -> float:
    return SCALE[u.lower()] if len(u) > 1 else SCALE[u.upper()]


def text_of(item: dict) -> str:
    t = " ".join(x for x in (item.get("summary"), item.get("content")) if x)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", H.unescape(t))


# ---------------------------------------------------------------------------------------------------- parsing
def parse_scorecard(headline: str) -> dict | None:
    """Benzinga's results headline -> {'eps', 'eps_est', 'basis', 'sales', 'sales_est', 'period'}; None when the
    headline does not state an EPS estimate (a 'Up From $X YoY' headline has no consensus in it)."""
    h = re.sub(r"\s+", " ", headline or "")
    m = SCORE_EPS.search(h)
    if not m:
        return None
    out = {"eps": _n(m.group("eps")), "eps_est": _n(m.group("est")), "basis": "adjusted EPS" if m.group("adj") else "EPS (as headlined)",
           "eps_word": m.group("word")}
    s = SCORE_SALES.search(h)
    if s:
        out["sales"] = float(s.group("v")) * _scale(s.group("u"))
        out["sales_est"] = float(s.group("e")) * _scale(s.group("eu"))
    p = PERIOD.search(h[: m.start()] or h)
    if p:
        out["period"] = (p.group("q").upper() + (" " + p.group("y") if p.group("y") else "")).strip()
    return out


def parse_preview(text: str) -> dict | None:
    """A Benzinga earnings preview -> {'eps_est', 'sales_est'}; None without an analyst EPS estimate sentence."""
    t = re.sub(r"\s+", " ", text or "")
    m = PREV_EPS.search(t)
    if not m:
        return None
    out = {"eps_est": _n(m.group("eps"))}
    r = PREV_REV.search(t[m.start(): m.start() + 400])
    if r:
        out["sales_est"] = float(r.group("v")) * _scale(r.group("u"))
    return out


# ---------------------------------------------------------------------------------------------------- free text (Fiscal.ai)
EST_KW = re.compile(r"\b(?:consensus(?:\s+(?:estimate|forecast|expectation|view))?s?|(?:analysts?'?|Wall Street'?s?|the Street'?s?)\s+"
                    r"(?:estimate|forecast|expectation|projection)s?|estimates?|expectations?|forecasts?|expect(?:s|ed|ing)?|projected|"
                    r"anticipated?)\b", re.I)
AMOUNT = re.compile(r"(?<![\w.])\$?\s?(?P<v>\(?-?\d{1,3}(?:,\d{3})*(?:\.\d+)?\)?)(?:\s*(?P<u>billion|million|thousand|bn|mn|B|M)\b)?"
                    r"(?P<ps>\s+(?:a|per)\s+(?:diluted\s+)?share)?", re.I)
METRIC_WORDS = [("eps", re.compile(r"earnings per share|\bEPS\b|per[- ]share earnings|profit per share", re.I)),
                ("revenue", re.compile(r"\brevenues?\b|\bsales\b|\btop[- ]line\b", re.I)),
                ("other", re.compile(r"net income|operating income|EBITDA|free cash flow|gross margin|operating margin|net loss|guidance", re.I))]
SPLIT = re.compile(r"(?<=[.!?;])\s+")
EST_LEAD = re.compile(r"(?:estimates?|consensus|expectations?|forecasts?|expected|projected|calling for|view)\s*(?:of|for|at|was|were|had|is|"
                      r"stood at|called for|from analysts|by analysts|among analysts)?\s*(?:about|around|roughly|approximately)?\s*$", re.I)


def _metric(sentence: str, pos: int, ps: bool) -> str | None:
    """The metric a number belongs to: 'per share' right after it, otherwise the nearest metric word before it."""
    if ps:
        return "eps"
    best, dist = None, 10 ** 9
    for name, rx in METRIC_WORDS:
        for m in rx.finditer(sentence[:pos]):
            d = pos - m.end()
            if d < dist:
                best, dist = name, d
    return best if dist <= 90 else None


def extract_free_text(text: str, before_release: bool) -> list[dict]:
    """Estimates stated in a sentence: a number is an ESTIMATE when estimate words lead into it ('consensus estimate
    of $Y', 'analysts expected $Y'), or, in an item published before the release, when its sentence is about what
    analysts expect. A number is a stated ACTUAL only after the release and only when no estimate word leads into
    it. Each value carries its metric (EPS or revenue) from its own context; other metrics are ignored."""
    out = []
    for sent in SPLIT.split(re.sub(r"\s+", " ", text or "")):
        has_est = bool(EST_KW.search(sent))
        if not has_est and before_release:
            continue                                       # before the release, only sentences about expectations count
        preview_sentence = before_release and re.search(r"analysts?|consensus|expect|estimate|forecast", sent, re.I)
        for m in AMOUNT.finditer(sent):
            raw = m.group("v")
            if "$" not in sent[max(0, m.start() - 2): m.start() + 2] and not m.group("u") and not m.group("ps"):
                continue                                   # a bare number (a year, a percent) is not an amount
            if re.match(r"\s*%", sent[m.end(): m.end() + 2]):
                continue
            metric = _metric(sent, m.start(), bool(m.group("ps")))
            if metric not in ("eps", "revenue"):
                continue
            lead = sent[max(0, m.start() - 60): m.start()]
            is_est = has_est and (bool(EST_LEAD.search(lead)) or bool(preview_sentence))
            unit = (m.group("u") or "").lower()
            scale = {"billion": 1e9, "bn": 1e9, "b": 1e9, "million": 1e6, "mn": 1e6, "m": 1e6, "thousand": 1e3}.get(unit, 1.0)
            if metric == "revenue" and scale == 1.0:
                continue                                   # a revenue figure without its unit is not used
            v = _n(raw) * scale
            out.append({"metric": metric, "role": "estimate" if is_est else ("actual" if not before_release else "estimate"), "value": v,
                        "named_source": (re.search(r"\b(LSEG|FactSet|Zacks|Visible Alpha|S&P Global|Bloomberg|Refinitiv|Capital IQ)\b", sent) or [None])[0]})
    return out


def revenue_candidates(recs: list[dict], release_at: str) -> dict:
    """The quarter's revenue as first filed under each revenue concept (a company can tag net sales and total revenue
    apart: Costco's membership fees). The concept an item's stated actual matches decides what its estimate means."""
    from .events import REVENUE_CONCEPTS, q4_from_annual, release_quarter
    q = release_quarter(recs, release_at)
    out = {}
    if q:
        for c in REVENUE_CONCEPTS:
            rs = sorted([x for x in recs if x["concept"] == c and x.get("period_start") == q[0] and x["period_end"] == q[1]],
                        key=lambda x: x["revision"])
            if rs:
                out[c] = float(rs[0]["value"])
    else:
        q4 = q4_from_annual(recs, release_at)
        if q4:
            out["fiscal year less three quarters"] = q4["value"]
    return out


def from_free_text(items: list[dict], symbol: str, release_at: str, revenue) -> dict:
    """Estimates for one release from free-text items, each kept only when it passes its cross-checks:
    a revenue estimate within 25% of the filed revenue; an item whose stated revenue is not the filed revenue (within
    1%) is about something else and is dropped whole; an EPS estimate within a factor of two (same sign) of the actual
    EPS the items state after the release (a preview's EPS estimate is judged against that later actual)."""
    t0 = _t(release_at)
    cands = revenue if isinstance(revenue, dict) else ({"filed revenue": revenue} if revenue else {})
    found = {"preview": [], "post": []}
    rejected, eps_actuals, matched = [], [], []
    for i in items:
        if symbol not in (i.get("symbols") or []) or (i.get("source") or "").lower() != "fiscal.ai":
            continue
        ti = _t(i["created_at"])
        if not (t0 - timedelta(days=7) <= ti <= t0 + timedelta(hours=36)):
            continue
        before = ti < t0
        vals = extract_free_text((i.get("headline") or "") + ". " + text_of(i), before)
        if not vals:
            continue
        act_rev = [v["value"] for v in vals if v["metric"] == "revenue" and v["role"] == "actual"]
        hit = None
        if act_rev and cands:
            hit = min(((c, abs(a - x) / x) for a in act_rev for c, x in cands.items()), key=lambda z: z[1])
            if hit[1] > 0.01:
                rejected.append({"item_id": str(i.get("id")), "why": "the item's stated revenue matches no filed revenue concept: another period or company"})
                continue
            if not before:
                matched.append((ti, hit[0]))
        act_eps = [v["value"] for v in vals if v["metric"] == "eps" and v["role"] == "actual"]
        if act_eps and not before:
            eps_actuals.append((ti, act_eps[0]))
        rec = {"item_id": str(i.get("id")), "published_at": ti.isoformat(), "before_release": before, "source": "fiscal.ai",
               "eps_actual_stated": act_eps[0] if act_eps and not before else None}
        if hit:
            rec["revenue_concept"] = hit[0]
        for v in vals:
            if v["role"] != "estimate":
                continue
            if v["metric"] == "revenue":
                if not cands or min(abs(v["value"] - x) / x for x in cands.values()) > 0.25:
                    rejected.append({"item_id": rec["item_id"], "why": "revenue estimate not within 25% of any filed revenue (or none filed yet)"})
                    continue
                rec.setdefault("revenue_est", v["value"])
            if v["metric"] == "eps":
                rec.setdefault("eps_est", v["value"])
            if v.get("named_source"):
                rec["named_source"] = v["named_source"]
        if "revenue_est" in rec or "eps_est" in rec:
            found["preview" if before else "post"].append(rec)
    actual = min(eps_actuals)[1] if eps_actuals else None      # the first actual EPS stated after the release
    concept = min(matched)[1] if matched else None             # the revenue definition the first report after the release used
    for kind in ("preview", "post"):
        for rec in found[kind]:
            e = rec.get("eps_est")
            if e is None:
                continue
            if actual is None or actual == 0 or not (0.5 <= abs(e / actual) <= 2.0) or (e > 0) != (actual > 0):
                rejected.append({"item_id": rec["item_id"], "why": "EPS estimate dropped: no actual EPS stated after the release, or not within a factor of two of it"})
                rec.pop("eps_est")
        found[kind] = [r for r in found[kind] if "revenue_est" in r or "eps_est" in r]
    return {"preview": max(found["preview"], key=lambda r: r["published_at"]) if found["preview"] else None,
            "post": min(found["post"], key=lambda r: r["published_at"]) if found["post"] else None,
            "eps_actual_stated": actual, "revenue_concept": concept, "revenue_candidates": cands,
            "n_preview": len(found["preview"]), "n_post": len(found["post"]), "rejected": rejected}


def free_text_surprise(f: dict, release_at: str, symbol: str, revenue: float | None) -> dict | None:
    """Derived numbers only: the revenue surprise of the FILED revenue against the estimate (the point-in-time preview
    when there is one), and the EPS surprise against the stated actual. No estimate value is returned."""
    src = f.get("preview") or f.get("post")
    if not src:
        return None
    out = {"provider": "Fiscal.ai (Alpaca news API)", "release": release_at, "symbol": symbol,
           "estimate_from": "preview before the release" if f.get("preview") else "item after the release quoting the estimate",
           "item_id": src["item_id"], "published_at": src["published_at"], "named_consensus_source": src.get("named_source"),
           "point_in_time": {"usable_before_the_release": bool(f.get("preview")),
                             **({} if f.get("preview") else {"why": "only items after the release state the estimate"})}}
    rev_src = f.get("preview") if (f.get("preview") or {}).get("revenue_est") else f.get("post")
    cands = f.get("revenue_candidates") or ({"filed revenue": revenue} if revenue else {})
    concept = f.get("revenue_concept") or ("us-gaap:Revenues" if "us-gaap:Revenues" in cands else next(iter(cands), None))
    actual = cands.get(concept) if concept else None
    if actual and rev_src and rev_src.get("revenue_est"):
        e = rev_src["revenue_est"]
        out["revenue"] = {"surprise_pct": (actual - e) / e * 100, "direction": "beat" if actual > e else "miss" if actual < e else "in line",
                          "actual_source": f"filed XBRL value ({concept})", "estimate_published_at": rev_src["published_at"],
                          "definition": "matched: an item after the release stated this concept's value" if f.get("revenue_concept")
                                        else "assumed: no item stated the actual, so total revenue is used"}
    eps_src = next((x for x in (f.get("preview"), f.get("post")) if x and x.get("eps_est") is not None), None)
    if eps_src and f.get("eps_actual_stated") is not None:
        e, a = eps_src["eps_est"], f["eps_actual_stated"]
        out["eps"] = {"surprise_pct": (a - e) / abs(e) * 100, "direction": "beat" if a > e else "miss" if a < e else "in line",
                      "basis": "as the items state it (actual and estimate on the same basis is not guaranteed)",
                      "estimate_published_at": eps_src["published_at"], "item_id": eps_src["item_id"],
                      "observed_after_event": not eps_src["before_release"]}
    if f.get("preview") and f.get("post") and f["preview"].get("revenue_est") and f["post"].get("revenue_est"):
        out["preview_vs_post_estimate_gap_pct"] = (f["post"]["revenue_est"] / f["preview"]["revenue_est"] - 1) * 100
    return out if ("revenue" in out or "eps" in out) else None


def is_preview(item: dict) -> bool:
    return bool(re.search(r"earnings preview|what to expect|ahead of (?:its |q\d )?earnings|earnings outlook|before (?:the|its) "
                          r"(?:q\d )?earnings", item.get("headline") or "", re.I))


# ---------------------------------------------------------------------------------------------------- matching
def _t(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def match_release(items: list[dict], symbol: str, release_at: str, revenue: float | None = None, tol: float = 0.01) -> dict:
    """The consensus for one release from the news items of its window: the latest preview before the release
    (point in time) and the first scorecard after it (observed after the event). The scorecard's reported sales
    must agree with the filed revenue within `tol` when that revenue is known."""
    t0 = _t(release_at)
    mine = [i for i in items if symbol in (i.get("symbols") or []) and (i.get("source") or "benzinga").lower() in SOURCES]
    previews, scores = [], []
    for i in mine:
        ti = _t(i["created_at"])
        if t0 - timedelta(days=7) <= ti < t0 and is_preview(i):
            p = parse_preview(text_of(i))
            if p:
                previews.append((ti, i, p))
        if t0 - timedelta(minutes=60) <= ti <= t0 + timedelta(hours=24):
            s = parse_scorecard(i.get("headline") or "")
            if s:
                scores.append((ti, i, s))
    out = {"release": release_at, "symbol": symbol, "provider": PROVIDER, "preview": None, "scorecard": None, "rejected": []}
    if previews:
        ti, i, p = max(previews, key=lambda x: x[0])
        out["preview"] = {"item_id": str(i.get("id")), "published_at": ti.isoformat(), "before_release": True, **p}
    for ti, i, s in sorted(scores, key=lambda x: x[0]):
        if revenue and s.get("sales"):
            d = abs(s["sales"] - revenue) / revenue
            if d > tol:
                out["rejected"].append({"item_id": str(i.get("id")), "why": f"headline sales {s['sales']:,.0f} differ from the filed revenue "
                                        f"{revenue:,.0f} by {d:.1%}: another company's or another period's numbers"})
                continue
            s["sales_check"] = f"headline sales match the filed revenue within {d:.2%}"
        out["scorecard"] = {"item_id": str(i.get("id")), "published_at": ti.isoformat(), "before_release": ti < t0,
                            "observed_after_event": ti >= t0, "url": i.get("url"), **s}
        break
    return out


def surprise(m: dict, revenue: float | None = None) -> dict | None:
    """Derived numbers only (what the repository keeps). EPS surprise against the scorecard's estimate (or the
    preview's), revenue surprise of the FILED revenue against the estimate. Estimates themselves are not returned."""
    sc, pv = m.get("scorecard"), m.get("preview")
    if not sc and not pv:
        return None
    out = {"provider": PROVIDER, "release": m["release"], "symbol": m["symbol"]}
    if sc and sc.get("eps_est") not in (None, 0):
        e, a = sc["eps_est"], sc["eps"]
        out["eps"] = {"surprise_pct": (a - e) / abs(e) * 100, "direction": "beat" if a > e else "miss" if a < e else "in line",
                      "basis": sc.get("basis"), "estimate_source": "scorecard (estimate quoted after the release)",
                      "published_at": sc["published_at"], "item_id": sc["item_id"], "observed_after_event": sc["observed_after_event"]}
    if pv and pv.get("eps_est") not in (None, 0) and sc and sc.get("eps") is not None:
        out["eps_vs_preview_pct"] = (sc["eps"] - pv["eps_est"]) / abs(pv["eps_est"]) * 100
        out["preview_agrees_with_scorecard"] = abs(pv["eps_est"] - (sc.get("eps_est") or pv["eps_est"])) <= 0.011
    est = (sc or {}).get("sales_est") or (pv or {}).get("sales_est")
    actual = revenue if revenue else (sc or {}).get("sales")
    if est and actual:
        out["revenue"] = {"surprise_pct": (actual - est) / est * 100, "direction": "beat" if actual > est else "miss" if actual < est else "in line",
                          "actual_source": "filed XBRL revenue" if revenue else "headline", "estimate_source": "scorecard" if (sc or {}).get("sales_est") else "preview",
                          "check": (sc or {}).get("sales_check")}
    if pv:
        out["point_in_time"] = {"preview_published_at": pv["published_at"], "item_id": pv["item_id"],
                                "usable_before_the_release": True}
    else:
        out["point_in_time"] = {"usable_before_the_release": False,
                                "why": "only the post-release scorecard quotes the estimate: it measures the surprise but a "
                                       "decision before the release could not have used it"}
    return out


def assess(s: dict | None, reaction: dict | None) -> dict:
    """Surprise against the observed reaction. A beat is never read as a rise."""
    if not s or ("eps" not in s and "revenue" not in s):
        r = {"status": "NO CONSENSUS", "why": "no item in the release window states an analyst estimate that passes the cross-checks: none is guessed"}
        if reaction and reaction.get("abnormal") is not None:
            r["abnormal_return"] = reaction["abnormal"]      # the measured reaction is kept; without an estimate there is no surprise to read it against
        return r
    lead = s.get("eps") or s.get("revenue")
    metric = "EPS" if "eps" in s else "revenue"
    r = {"status": "MEASURED", "metric": metric, "eps_direction": (s.get("eps") or {}).get("direction"),
         "eps_surprise_pct": (s.get("eps") or {}).get("surprise_pct"), "revenue_direction": (s.get("revenue") or {}).get("direction"),
         "revenue_surprise_pct": (s.get("revenue") or {}).get("surprise_pct")}
    if reaction and reaction.get("abnormal") is not None:
        ab = reaction["abnormal"]
        r["abnormal_return"] = ab
        r["reaction_matches_surprise"] = (lead["surprise_pct"] > 0) == (ab > 0) if lead["surprise_pct"] != 0 else None
        r["reading"] = ((f"a {metric} beat followed by a gain over SPY" if ab > 0 else f"a {metric} BEAT followed by a LOSS against SPY: a beat is not a rise")
                        if lead["direction"] == "beat" else
                        (f"a {metric} miss followed by a loss against SPY" if ab < 0 else f"a {metric} MISS followed by a GAIN over SPY")
                        if lead["direction"] == "miss" else "in line")
    else:
        r["reaction"] = "not measured"
    return r


# ---------------------------------------------------------------------------------------------------- the read (GitHub)
def news(api, symbol: str, start: str, end: str, include_content: bool = True, max_pages: int = 10) -> list[dict]:
    """Alpaca news items for one symbol (Benzinga). Used in the run; never saved."""
    from . import brokers as BR
    out, token = [], None
    for _ in range(max_pages):
        q = {"symbols": symbol, "start": start, "end": end, "limit": 50, "sort": "asc", "include_content": str(include_content).lower()}
        if token:
            q["page_token"] = token
        r = api.get(BR.DATA, "/v1beta1/news", q) or {}
        out += r.get("news") or []
        token = r.get("next_page_token")
        if not token:
            break
    return out


def for_symbol(api, symbol: str, root=None) -> dict:
    """Every release in state/reality/earnings_<SYMBOL>.json with its consensus surprise and reaction."""
    root = root or ROOT
    d = json.loads((root / "state" / "reality" / f"earnings_{symbol}.json").read_text(encoding="utf-8"))
    checks = {c["release"]: c for c in d.get("checks") or []}
    try:
        pit_recs = json.loads((root / "state" / "reality" / "pit" / f"CIK{int(d['cik']):010d}.json").read_text(encoding="utf-8"))["records"]
    except (OSError, ValueError, KeyError):
        pit_recs = []
    rows, earliest_item = [], None
    for rel in d.get("releases") or []:
        at = rel["at"]
        c = checks.get(at) or {}
        actual = ((c.get("vs_model_baseline") or {}).get("actual") or (c.get("vs_company_guidance") or {}).get("actual") or {})
        revenue = actual.get("value")
        t0 = _t(at)
        items = news(api, symbol, (t0 - timedelta(days=7)).isoformat().replace("+00:00", "Z"),
                     (t0 + timedelta(days=1)).isoformat().replace("+00:00", "Z"))
        for i in items:
            if earliest_item is None or i["created_at"] < earliest_item:
                earliest_item = i["created_at"]
        m = match_release(items, symbol, at, revenue)
        s = surprise(m, revenue)
        ft = None
        if s is None:
            cands = revenue_candidates(pit_recs, at) if pit_recs else {}
            if revenue and not cands:
                cands = {"press release (validated)": revenue}
            ft = from_free_text(items, symbol, at, cands)
            s = free_text_surprise(ft, at, symbol, revenue)
        rx = (d.get("reactions") or {}).get(at)
        rows.append({"release": at, "accession": rel.get("accession"), "quarter": c.get("quarter"), "items_in_window": len(items),
                     "sources_in_window": sorted({(i.get("source") or "?").lower() for i in items}),
                     "consensus": s, "assessment": assess(s, rx), "rejected_items": m["rejected"] + ((ft or {}).get("rejected") or [])[:6],
                     "free_text_candidates": {"preview": (ft or {}).get("n_preview"), "post": (ft or {}).get("n_post")} if ft else None,
                     "guidance_surprise": ((c.get("vs_company_guidance") or {}).get("surprise") or {}).get("relative")})
    return {"symbol": symbol, "provider": PROVIDER, "built": now(), "rows": rows, "earliest_item_seen": earliest_item,
            "licence": "estimates and headlines used in the run only; derived numbers saved"}


def summarize(results: list[dict]) -> dict:
    rows = [r for x in results for r in x["rows"]]
    measured = [r for r in rows if r["assessment"]["status"] == "MEASURED"]
    with_rx = [r for r in measured if r["assessment"].get("abnormal_return") is not None]
    beats = [r for r in measured if (r["assessment"].get("eps_direction") or r["assessment"].get("revenue_direction")) == "beat"]
    beat_fell = [r for r in beats if (r["assessment"].get("abnormal_return") or 0) < 0 and r["assessment"].get("abnormal_return") is not None]
    pit = [r for r in measured if ((r["consensus"] or {}).get("point_in_time") or {}).get("usable_before_the_release")]
    return {"releases": len(rows), "with_consensus": len(measured), "no_consensus": len(rows) - len(measured),
            "with_point_in_time_preview": len(pit), "beats": len(beats), "beats_with_reaction": sum(1 for r in beats if r in with_rx),
            "beats_followed_by_loss_vs_spy": len(beat_fell),
            "reaction_same_sign_as_surprise": sum(1 for r in with_rx if r["assessment"].get("reaction_matches_surprise")),
            "with_reaction": len(with_rx)}
