"""
tools/golive - the go-live readiness plan for the owner's real-money decision (owner request, 14 Dec 2026).

Nothing in this package can switch on real money, place, cancel or change an order, change a strategy, or touch a
kill switch, the off switch or a risk limit. It READS the paper bots' records and answers one question for each paper
track: has an approved strategy been paper-traded for a full quarter, and does the paper record meet every criterion
of the GO-LIVE CHECK? When every criterion passes and every threshold is approved, it assembles the evidence package
and waits. The decision, and any real-money account, are the owner's alone.

  core.py       paths, the proposed thresholds, the trading calendar, the hash-chained logs
  approvals.py  the owner's approval list (bot/approval_list.py, built by the risk-lock thread): thresholds and strategies
  clock.py      the quarter clock: starts at an approved strategy's first paper trade, never while an account sits in cash
  rules.py      rule-following: every trade checked against its strategy's own journaled decision
  drill.py      the kill-switch drill: the real stop code run against temporary files only
  check.py      the GO-LIVE CHECK: each criterion passed / failing / not yet measurable, with its evidence
  weekly.py     the Friday report
  package.py    the evidence package, built only when everything passes; then it waits for the owner
  dashboard.py  the Go-Live Check view (HTML) and its note

    python -m tools.golive status | check | drill | weekly [YYYY-MM-DD] | package | propose | dashboard
    python -m tools.golive explain BOT YYYY-MM-DD "what happened" --by NAME
    python -m tools.golive expect BOT VERSION --unit r_per_trade|daily_return --mean X --sd Y --worst-dd Z --cost-bp C --source "..."
"""
