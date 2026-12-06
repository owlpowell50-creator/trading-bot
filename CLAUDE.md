# CLAUDE.md: working in the trading-bot repo

Two **paper-trading** bots plus the notes that explain them. Read [[PLAYBOOK]] (PLAYBOOK.md) before any task: it has the golden rules and a **Done looks like** checklist for every recurring job. Check your work against the checklist, and run the code checks, before you report or show anything.

## Never

- Enable real money: never set a `*-live` mode or `live_trading_confirmed: true` in `02 - Risk Limits.md`.
- Type, paste, print or commit API keys, tokens, account numbers, emails or personal details. Keys live only in GitHub secrets. The repo is public.
- Loosen the kill switch (`bot/killswitch.py`: 2% daily loss, 8% drawdown, 1% risk per order) or delete or edit `state/halt.json`. The same goes for the Financial Brain 46.0 risk officer that both bots call before every order (`bot/cro_gate.py`, `tools/fb46/cro.py`): never bypass it or loosen a check, and never clear its stop (`state/fb46/kill.json`) without the owner's written reason.
- Flip the owner's off switch: never run `python run.py off` / `on`, the *Off switch* workflow, or edit `state/off_switch.json`. Only the owner turns the bots off and back on.
- Place, cancel or change orders outside the bots' own code.
- Mark a hypothesis *alive* or adopt a rule. Only the owner does that. The same goes for an APPROVED lesson or a champion strategy version in `state/learn/`.
- Edit or delete lines in `state/learn/*.jsonl`: they are hash-chained; corrections are amendments (`python -m bot.learn amend`).
- Change which strategy a bot runs except with `python -m bot.strategy_config set|rollback`, citing the owner's written approval (PLAYBOOK section 13).
- Run `install_schedule.sh` on the Mac while the GitHub schedule is active (the bots would run twice).

## Map

| Path | What |
|---|---|
| `bot/` | The bots: long-term momentum rotation (`strategies.py`, `live.py`), day trader (`daytrade_live.py`, `skill_trader.py`), kill switch (`killswitch.py`), hypothesis ledger (`ledger.py`), brain (`brain.py`), learning journal (`learn/`: records, reviews, lessons, challengers; never trades) |
| `bot/news/` | Financial Brain 43.0 market intelligence agent (research only, never trades): news wire, Fed, SEC 8-K and official calendars → typed events, materiality with its basis, observed reactions, scenarios; notes in `Company/Market Intelligence/` (PLAYBOOK section 15) |
| `bot/opportunity/` | Financial Brain 41.0 Trading Opportunity Analyst: scans, rule setups, risk gate, setup records (`state/learn/opportunities.jsonl`); research only, never trades (PLAYBOOK section 14) |
| `bot/technical/` | Financial Brain 45.0 Technical Market Analyst: daily + weekly chart analysis, BUY / HOLD / SELL-REDUCE / NO TRADE with steps, signal records (`state/learn/technical_signals.jsonl`), pre-registered history replay; research only, never trades (PLAYBOOK section 16) |
| `bot/reality/` | PROJECT REALITY (Financial Brain 55.0-62.0): point-in-time SEC records, security master and corporate actions, catalysts and expectations, execution simulator, the paper accounts' ledgers reconciled with the broker, decision replay, the owner's approval registry, evidence levels and readiness (PLAYBOOK section 17); read-only broker client, never trades |
| `tools/titan/` | PROJECT TITAN (Financial Brain 47.0-54.0): adversarial review, economic network, experiment lab, market regimes, permissions, performance verification, allocation, production readiness; research only, never trades (PLAYBOOK section 18) |
| `tools/fb64/` | Financial Brain 64.0-65.0 (BOT 2 for BOT 3): the historical decision challenge under FB64-PROTOCOL-1 (`data/fb64/`, registry `state/fb64/registry.jsonl`), reports, FB65 mistakes and challengers; runs BOT 3's FB63.1 pipeline in GitHub; research only, never trades (PLAYBOOK section 20) |
| `tools/fb66/`, `tools/fb67/` | Financial Brain 66.0-67.0 (BOT 2): shared data contracts between the three bots, point-in-time company research retrieval, the cross-bot integration test, an independent audit of BOT 3's cases, the Validation Command Center; shadow-forecast journal and readiness gate (starts nothing without the owner's grant) (PLAYBOOK section 19) |
| `tools/` | Research and maintenance scripts; `check_done.py` = the playbook checks; `save.sh` = safe commit and push for workflows |
| `tools/fb46/` | Financial Brain 46.0 integration: risk officer gate + paper kill switch (`cro.py`, called by the bots through `bot/cro_gate.py`), daily health check (`daily.py`, workflow `fb46_health.yml`), data quality, CIO, strategy lab, leaderboard; `python -m tools.fb46 daily --no-trip | verify | kill status` |
| `tests/test_bot.py` | Self-tests: `python run.py test` |
| `state/` | Machine state the bots write and the vault reads (`hypotheses.json` is the ledger) |
| `.github/workflows/` | Schedules: daily run, day trader, research jobs, macro data, checks |
| `00 - … 18 - *.md` | Notes the bots generate or the owner keeps (do not hand-edit generated ones) |
| `Company/` | Financial Brain 39.0 / 40.0 learning and strategy notes, generated by `python -m bot.learn run` (never edit by hand) |
| `Research Desk/` | One desk note per weekday evening |
| `Hypotheses/` | One note per ledger entry, generated by `python -m bot.ledger export` (never edit by hand) |
| `Wiki/` | Evergreen lessons: one claim per note, sections Idea / Why it matters / Related |
| `Day Trades/`, `Brain/`, `Journal/` | Daily reviews written by the bots |
| `vault-kit/` | The Obsidian second-brain kit (categories, templates, bases, skills, vault CLAUDE.md) installed into the owner's vault |

## Commands

```bash
python run.py test                         # self-tests
python tools/check_done.py all             # every playbook check (or: safety | desk | ledger | wiki | vault-kit | evolution | learning | opportunity | news | technical | reality | titan | validation | tests)
python -m bot.learn run | verify | lessons | demo   # the learning journal (PLAYBOOK section 12)
python -m bot.news run | retype | catalysts | brief | selftest   # market intelligence (PLAYBOOK section 15; network steps run in GitHub)
python -m bot.strategy_config show         # which strategy each bot runs on paper (PLAYBOOK section 13)
python -m bot.opportunity status            # the opportunity agent (scans run in GitHub: Actions -> Opportunity scan)
python -m bot.technical status              # the technical analyst (runs in GitHub: Actions -> Technical analysis)
python -m bot.reality verify-accounting | review-portfolio | check-health | pending-research | audit-strategy NAME   # PLAYBOOK section 17
python -m bot.reality approvals list | check   # the owner's approvals (a grant needs the owner's own words)
python -m tools.titan readiness | review | lab | regime | verify   # PROJECT TITAN (PLAYBOOK section 18; full run in GitHub: Actions -> Titan)
python -m tools.fb64 status | report | improve | note   # FB64-65 (PLAYBOOK section 20; cohorts run in GitHub: data/fb64/STAGE on claude-2/fb64)
python -m tools.fb66 contracts | dossier COMPANY AS_OF | crossbot --save | dashboard   # FB66 (PLAYBOOK section 19)
python -m tools.fb67 gate | evaluate | demo   # FB67 shadow testing readiness (PLAYBOOK section 19)
python -m bot.ledger export                # rewrite Hypotheses/ from state/hypotheses.json
python run.py off "why" / python run.py on # OWNER ONLY: the off switch for both bots (also Actions -> "Off switch")
python -c "from bot import ledger; print(ledger.check('<idea>'))"       # before testing an idea
python -c "from bot import ledger; ledger.record('<idea>', '<day trader|long-term>', '<dead|testing>', '<why>', '<numbers>')"
```

## Writing notes

- Obsidian Flavored Markdown: frontmatter properties, `[[wikilinks]]` by note name, callouts like `> [!warning]`. The official Obsidian skills are in `.claude/skills/` (obsidian-markdown, obsidian-bases, json-canvas, obsidian-cli, defuddle); read the relevant `SKILL.md` before writing that kind of file.
- Plain English, specific numbers with dates, sources linked. No hype.
- Capture what you learn: when a session finds something reusable (a bug pattern, a test result, a data quirk), add or update one evergreen note in `Wiki/` using the template in PLAYBOOK section 5. Update an existing note instead of writing a near-duplicate.
- Frontmatter `categories` connect notes to the vault's bases: `[[Evergreen]]`, `[[Hypotheses]]`, `[[Research]]`, `[[Trades]]`, `[[Decisions]]`, `[[Bot docs]]`.

## Before you report

1. Walk the task's checklist in PLAYBOOK.md and tick each item honestly.
2. Run `python tools/check_done.py all` and `python run.py test`; fix every ❌.
3. Commit with a message that says what changed and why; push with `bash tools/save.sh "<message>" <paths>` from workflows, or `git pull --rebase --autostash && git push` by hand.
4. In the report, paste the checklist with each item's result. Say plainly what was not done.
