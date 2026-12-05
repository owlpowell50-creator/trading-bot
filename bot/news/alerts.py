"""
bot/news/alerts.py - important-news alerts of the market intelligence agent (Financial Brain 43.0).

An alert is a GitHub Issue opened by the scheduled workflow (the same channel as the heartbeat and the bots' trade
notices: GitHub e-mails it and pushes it to the GitHub app). Monitoring is unattended only because a real scheduler
runs it: the "Market intelligence (news agent)" workflow, weekdays 12:47 and 21:23 UTC. A chat is not a monitor.

Rules are deliberately strict, to avoid notification spam:
  - only events first published in the last 24 hours, each event alerted once (state/news/alerts.json keeps them)
  - at most 3 alerts per run, most important first
  - each rule names the kind of event, the materiality it needs and any extra condition
The owner can switch alerts off, or change a rule, in state/news/alert_rules.json (created with these defaults).
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

from . import store as ST

RULES_FILE = ST.DIR / "alert_rules.json"
SENT_FILE = ST.DIR / "alerts.json"
LEVEL = {"INSUFFICIENT EVIDENCE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3}
DEFAULTS = {
    "enabled": True,
    "max_per_run": 3,
    "window_hours": 24,
    "rules": [
        {"id": "central-bank", "what": "Federal Reserve policy decision", "categories": ["rate decision"], "min": "HIGH"},
        {"id": "macro-release", "what": "US inflation or jobs report", "categories": ["inflation release", "employment release"],
         "min": "HIGH"},
        {"id": "filing", "what": "8-K: bankruptcy, non-reliance on past statements, change of control, delisting notice or "
                                 "accelerated debt, at a company with prices of at least $50M a day",
         "sec_items": ["1.03", "4.02", "5.01", "3.01", "2.04"], "min": "MEDIUM"},
        {"id": "earnings", "what": "results or guidance with a large price reaction", "categories": ["results"], "min": "HIGH",
         "min_abs_z": 2.0},
        {"id": "portfolio", "what": "a material event touching what the bots hold on paper", "holdings": True, "min": "MEDIUM"},
        {"id": "credit", "what": "bankruptcy, default or credit downgrade", "categories": ["bankruptcy", "credit event", "credit rating"],
         "min": "MEDIUM", "direction": "negative"},
        {"id": "commodity", "what": "large commodity supply disruption", "categories": ["commodity supply"], "min": "MEDIUM",
         "market_wide": True},
        {"id": "sector", "what": "major geopolitical or trade development", "categories": ["geopolitics or trade"], "min": "HIGH"},
    ],
}


def rules() -> dict:
    cfg = ST.load(RULES_FILE, None)
    if cfg is None:
        ST.save(RULES_FILE, DEFAULTS)
        cfg = DEFAULTS
    return cfg


def matches(rule: dict, e: dict) -> bool:
    if LEVEL.get(e.get("materiality"), 0) < LEVEL[rule.get("min", "HIGH")]:
        return False
    a = e.get("analysis") or {}
    if rule.get("categories") and e["category"] not in rule["categories"]:
        return False
    if rule.get("sec_items"):
        items = {i for art in e["articles"] if art["source"] == "sec" for i in (art.get("items") or [])}
        if not items & set(rule["sec_items"]):
            return False
    if rule.get("holdings") and not a.get("portfolio_risk"):
        return False
    if rule.get("min_abs_z") is not None:
        z = (a.get("reaction") or {}).get("z")
        if z is None or abs(z) < rule["min_abs_z"]:
            return False
    if rule.get("direction") and e.get("direction_hint") != rule["direction"]:
        return False
    if rule.get("market_wide") and any(x.get("kind", "").startswith("company") for x in e["entities"]):
        return False
    return True


def evaluate(ev_all: dict, now: datetime, cfg: dict | None = None, sent: dict | None = None) -> list[dict]:
    """New alerts for this run (not yet sent), most important first, at most max_per_run."""
    cfg = cfg or rules()
    if not cfg.get("enabled", True):
        return []
    sent = sent if sent is not None else ST.load(SENT_FILE, {"sent": {}})
    since = (now - timedelta(hours=cfg.get("window_hours", 24))).isoformat()
    out = []
    for e in ev_all.values():
        if e["id"] in sent.get("sent", {}) or (e.get("first_published") or "") < since:
            continue
        hit = [r for r in cfg.get("rules", []) if r.get("enabled", True) and matches(r, e)]
        if hit:
            a = e.get("analysis") or {}
            out.append({"event_id": e["id"], "rules": [r["id"] for r in hit], "why": "; ".join(r["what"] for r in hit),
                        "headline": e["headline"], "materiality": e["materiality"], "classification": a.get("classification"),
                        "published": e["first_published"], "url": e["articles"][0].get("url")})
    out.sort(key=lambda x: (-LEVEL[x["materiality"]], x["published"]))
    return out[: cfg.get("max_per_run", 3)]


def deliver(alerts: list[dict], now: datetime) -> Path | None:
    """Record the alerts as sent and write the Issue for the workflow's next step (it opens it with `gh issue create`).
    Returns the body file, or None when there is nothing to send."""
    if not alerts:
        return None
    sent = ST.load(SENT_FILE, {"sent": {}})
    for x in alerts:
        sent["sent"][x["event_id"]] = {"at": now.isoformat(), "rules": x["rules"], "headline": x["headline"][:160]}
    sent["last"] = now.isoformat()
    ST.save(SENT_FILE, sent)
    tmp = Path(os.environ.get("RUNNER_TEMP", "/tmp"))
    title = (f"Market intelligence: {alerts[0]['headline'][:90]}" if len(alerts) == 1 else
             f"Market intelligence: {len(alerts)} important events ({now.date().isoformat()})")
    body = ["Research alert from the market intelligence agent (Financial Brain 43.0). Research only: nothing was traded "
            "and no rule changed.", ""]
    for x in alerts:
        body += [f"### {x['headline']}", f"- Why it is an alert: {x['why']}",
                 f"- Materiality: {x['materiality']}; research classification: {x['classification'] or 'not analysed'}",
                 f"- First published: {x['published']}; source: {x['url'] or 'see the event note'}",
                 f"- Note: Company/Market Intelligence/Events/{x['event_id']}.md", ""]
    body += ["Alert rules and the off switch for alerts: state/news/alert_rules.json. At most "
             f"{rules().get('max_per_run', 3)} alerts per run; each event is alerted once."]
    (tmp / "news_alert_title.txt").write_text(title)
    (tmp / "news_alert.md").write_text("\n".join(body) + "\n")
    return tmp / "news_alert.md"
