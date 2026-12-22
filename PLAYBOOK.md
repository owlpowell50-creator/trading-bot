---
categories:
  - "[[Bot docs]]"
type: playbook
updated: 2026-12-05
tags:
  - playbook
  - trading-bot
---

# PLAYBOOK

How work gets done on the two paper-trading bots, by the owner, by Claude in a chat, and by the scheduled research desk. Every recurring task below has a **Done looks like** checklist.

**The rule:** nobody, human or AI, says a task is done or shows a result until every box on its checklist is checked. Boxes marked `auto` are checked by code:

```
python tools/check_done.py all          # or: safety | desk | ledger | wiki | vault-kit | evolution | learning | news | opportunity | technical | loop | golive | tests
```

It prints a ✅/❌ list to paste into the report, and fails (exit code 1) if anything is wrong. GitHub runs the same checks on every push that touches code, notes or the ledger (workflow *Checks*).

## Golden rules (every task)

1. **Paper money only.** Live trading needs a `*-live` mode **and** `live_trading_confirmed: true` in [[02 - Risk Limits]]; nobody but the owner ever sets either. `auto: safety`
2. **No secrets, no personal data.** API keys live only in GitHub secrets. No keys, tokens, account numbers, emails or personal details in notes, code, commits or chat. The repo is public. `auto: safety`
3. **The kill switch is only ever tightened.** 2% daily loss, 8% drawdown, 1% risk per order ([[A kill switch belongs in code, not in a prompt]]). Only the owner deletes `state/halt.json`. The Financial Brain 46.0 risk officer that both bots call before every order (`bot/cro_gate.py`) belongs to the same rule: it may gain checks, never lose them, and its stop is cleared only with a written reason. `auto: safety`
   The owner also has an **off switch** (`python run.py off "why"` / `on`, or Actions → *Off switch*): while it is off neither bot opens or changes a position. Only the owner flips it; agents never do.
4. **Ideas go through the ledger.** Check it before testing; record every verdict ([[Every trading idea is logged before it is tested]]). Only the owner marks an idea *alive* and adopts it as a rule.
5. **Try to kill it.** No rule trades until it survives the last 30% of history on its own, double costs, and the worst years ([[A rule must survive the try-to-kill-it tests before it trades]]).
6. **Evidence over opinion.** Every number in a note comes from a file, a run or a linked source, with its date.
7. **Fail loudly.** A step that cannot do its job turns red; it never hides an error ([[A save step must fail loudly]]).
8. **Check your own work against the checklist before showing anything.**

## Who does what

| Who | Does | Never |
|---|---|---|
| Owner | Approves rule changes, deletes `halt.json`, flips the off switch, sets risk limits, decides on real money | — |
| Bots (GitHub Actions) | Trade on paper, write state and reports, run checks | Change their own rules |
| Research desk (scheduled, 22:41 Rome) | Reviews the day, tests one idea, writes a desk note and wiki lessons | Change rules, limits, workflows, schedules, config or keys; touch `halt.json` or the off switch; place orders |
| Claude in a chat | Builds and fixes what the owner asks, following this playbook | Enable real money; type or paste keys |

---

## 1. Research desk note (every weekday evening)

- [ ] `auto: desk` The note exists at `Research Desk/Desk Note YYYY-MM-DD.md` with frontmatter `type: desk-note`, the date, and the `research-desk` tag
- [ ] `auto: desk` Sections: Morning-report summary, Market today, Four angles, Our positions, Bot health, Brain alerts explained, Day trader review, Idea tested today, Lessons for the wiki, Watch list, Needs the owner, Self-check (this checklist with results)
- [ ] `auto: desk` Every hypothesis id the note mentions (H-001 …) exists in the ledger, and the idea section names one (or says no idea was tested)
- [ ] `auto: desk` Every `[[link]]` in the note resolves
- [ ] `auto: safety` No keys, account numbers or personal details
- [ ] Every scheduled workflow run of the day is listed as ok or failed; the kill switch status is stated
- [ ] Numbers about the bots match `state/` files (equity, positions, trades)
- [ ] Four independent angles (price, fundamentals, macro, skeptic) were run without seeing each other, with sources
- [ ] Anything broken is explained with the file, the cause and the fix, under *Needs the owner*, and not fixed by the desk if it touches rules, workflows, schedules or config
- [ ] `auto: wiki` Anything new that was learned is captured as an evergreen note in `Wiki/` (see 5)
- [ ] `auto: ledger` The ledger and its notes are committed together

## 2. Test a new trading idea

- [ ] Ledger checked first: `python -c "from bot import ledger; print(ledger.check('<idea>'))"`; dead ideas and ideas out of their 5-rewrite budget are not retested
- [ ] Precheck run: `python -m tools.autopsy precheck "<idea>"` lists similar ledger entries and failure-log patterns; read them before writing code
- [ ] The hypothesis is written down before the test: what, why it should work, what result would kill it, how many variants will be tried
- [ ] No look-ahead: the rule only uses what was known at the moment of entry
- [ ] Judged on both halves of the history, then the breaker tests: last 30% alone, double costs, worst years (2020, 2022; 2008 for daily data)
- [ ] `auto: ledger` Verdict recorded with `ledger.record(...)` (status, why, numbers); the note `Hypotheses/H-xxx.md` is regenerated
- [ ] The number of variants tried is stated, and the result is read as optimistic by that much ([[A rule picked from many tests will do worse live]])
- [ ] Nothing is marked *alive*; the owner decides

## 3. Change a live trading rule (owner approval required)

- [ ] The idea is in the ledger and survived the breaker tests
- [ ] The owner approved it in writing (in the chat or the commit message)
- [ ] `auto: tests` All self-tests pass, with a new test for the rule
- [ ] `auto: safety` Paper only; kill switch unchanged or tighter
- [ ] The rule's note ([[12 - Live Day Trading]] or [[01 - How the Bot Works]]) says what changed, when and why
- [ ] The ledger entry is updated (*alive*, adopted on date)
- [ ] The first live run after the change is checked

## 4. Fix a bug

- [ ] Reproduced: a failing test, a log line or a run that shows it
- [ ] Root cause found and written in the commit message, not just the symptom
- [ ] `auto: tests` A test that fails before the fix and passes after; all tests pass
- [ ] The failed job is re-run, or the next scheduled run is checked
- [ ] If the bug could recur in a new form, an evergreen note says how to spot it (see 5)

## 5. Capture a lesson (evergreen wiki note)

- [ ] `auto: wiki` One note per idea in `Wiki/`, titled as a full claim ("A save step must fail loudly"), not a topic
- [ ] `auto: wiki` Frontmatter: `categories: [[Evergreen]]`, `created`, `source`
- [ ] `auto: wiki` Three sections: Idea, Why it matters, Related
- [ ] `auto: wiki` At least two links under Related, and every link resolves
- [ ] The source (file, note, run or URL) is named; numbers carry their date
- [ ] An existing note is updated instead of writing a near-duplicate

## 6. Dashboard or vault change

- [ ] Rendered in the test harness at desktop and narrow widths and looked at
- [ ] No stretched or blurry charts (canvas pixels = CSS size × screen density)
- [ ] With no network every panel shows a dash or a short message, never an error or 0.00%
- [ ] The GitHub token and account details are never written into notes or logs
- [ ] Files deployed to the Mac and their hashes checked; Obsidian reloaded; the Home page opens and each changed section is checked
- [ ] The plugin's health file (`diag.json` in the plugin folder) shows quotes, recession lights and thoughts loaded

## 7. Data work (bulk notes, warehouses, imports)

- [ ] Backup or undo log written before anything changes
- [ ] Counts before and after reported
- [ ] Ten random records spot-checked against the source
- [ ] Nothing deleted outright: questionable records are quarantined first

## 8. Weekly review (Friday or weekend)

- [ ] Both bots against the S&P 500, Dow and Nasdaq, for the week and since the start
- [ ] Day trader: trades, win rate and average R under the current rules, against the research expectation and the sample sizes in [[A small sample cannot tell skill from luck]]
- [ ] Kill switch: any halt or near miss
- [ ] Ledger: ideas killed or kept this week
- [ ] One decision for next week, or "no change", written as a note with `categories: [[Decisions]]`

## 9. Second-brain vault setup (2 Dec 2026)

- [ ] Vault laid out bottom-up (kepano style): Categories, Templates, Daily, Notes, References, Clippings, Attachments; the Home page still opens on start
- [ ] `auto: vault-kit` Every base parses, every category embeds its base, and every category filter points at a category that exists
- [ ] `auto: vault-kit` Templates have valid frontmatter and use existing categories; evergreen notes use Idea / Why it matters / Related
- [ ] `auto: vault-kit` The official Obsidian agent skills (obsidian-markdown, obsidian-bases, json-canvas, obsidian-cli, defuddle) are installed unmodified, with their licence, in the vault and the repo
- [ ] The bot's notes are mirrored read-only into the vault's `Bot/` folder and appear in the category bases
- [ ] This playbook and `CLAUDE.md` (repo and vault) exist and point to each other
- [ ] `auto: all` The checks run in code and in GitHub; all tests pass
- [ ] Wiki loop: the research desk writes evergreen notes, and the ledger writes a note per hypothesis
- [ ] Nothing broke: notes parse, links resolve, the Home page renders
- [ ] `auto: safety` No secrets or personal data, no orders placed, no real money
- [ ] The final report lists this checklist with the result of each item

## 10. Go-live gate: real money (owner's rule, 2 Dec 2026; replaced 14 Dec 2026)

> [!warning] Replaced by section 31 (owner, 14 Dec 2026): the quarter clock now starts only when an **approved** strategy begins paper trading, not on a fixed date. The fixed quarter below is kept for the record only; [[19 - Scoreboard]] lists its old conditions as retired. Every page takes where the quarter stands from the go-live check (`tools/golive/dashboard.py` `quarter_line`) and prints no dates of its own.

The old rule, retired: no real money before a full quarter of paper trading from 1 Dec 2026 to 26 Feb 2027, reviewed on 1 Mar 2027.

- [ ] `auto: scoreboard` The full quarter has passed
- [ ] `auto: scoreboard` Both bots ran every trading day (at most 2 missed days, each explained)
- [ ] `auto: scoreboard` The kill switch never tripped
- [ ] `auto: scoreboard` The day trader is not worse than its (deflated) backtest, and made money over the quarter after costs
- [ ] `auto: scoreboard` Measured trading costs stay within the double-cost test (4 bp a round trip)
- [ ] `auto: scoreboard` The long-term bot's worst fall stays inside its backtest's worst (-17.6%)
- [ ] `auto: scoreboard` Both bots together never fell 10% below their combined peak
- [ ] The owner reads the review and writes a decision note (`categories: [[Decisions]]`)
- [ ] If yes: start small (a fraction of the paper size), live keys added by the owner only, and the same gate repeated

Passing means "safe to try small", not "proven": a quarter is about 55 day trades.

## 11. Survival ecosystem run (evolution engine)

`python -m evolution.run --population 10000 --seed 7` then `python -m evolution.analysis --seed 7` then `python -m evolution.notes`. Simulated money only; nothing in `evolution/` may touch a broker or keys.

Day-trading ecosystem (3 Dec 2026): GitHub builds the strategy returns from 5-minute bars (Actions → *Day-trading research data*; raw bars stay in the Actions cache, derived returns go to the `research-data` branch). Then `git fetch origin research-data && git show FETCH_HEAD:daytrade_kernels.npz > out/daytrade_kernels.npz`, `python -m evolution.daytrade` (seed 7, plus seed 11 as the check) and `python -m evolution.notes`. Picks go to [[21 - Best Strategies]] and the ledger.

- [ ] `auto: evolution` The engine has no broker, order or key code
- [ ] `auto: tests` Engine tests pass: no look-ahead (prices after a date changed, nothing before it changes), costs and expenses charged, death is final, a resumed run matches an unbroken one
- [ ] `auto: evolution` Counts add up (alive + dead = created = sum of categories) and no language-model calls were used
- [ ] `auto: evolution` The sealed test starts after the freeze, and nothing is bred during it
- [ ] The random-trader control group ran and its pass rate is reported next to the bots'
- [ ] Holdout numbers are reported even when they are bad; nothing is called skill unless it passed the deflated Sharpe bar
- [ ] `auto: evolution` Bulk data stays in the database (not committed); notes only for dashboards, species, generations and about 100 notable bots, each with a colour tag
- [ ] `auto: evolution` Every [[link]] in `Evolution/` resolves
- [ ] Before a finding is called a property of the markets, a second seed (`python -m evolution.run --seed 11`, then `analysis --seed 11 --side` and `robustness 11`) gives the same answer
- [ ] Any idea taken from the ecosystem is logged in the hypothesis ledger with `variants` = bots tried
- [ ] The report gives actual counts, compute time and memory, and the limitations
- [ ] Picks use the walk-forward family ranking's rule (written before the results); live strategies appear only as in-sample references over the same months; after-tax results are shown next to before-tax ones

## 12. Learning journal (Financial Brain 39.0, 4 Dec 2026)

The bots' learning system: `bot/learn` (see [[00 - Financial Brain 39.0 Self-Improving Trading Intelligence]]). The close job and the daily run call `python -m bot.learn run`; challengers are tested with `python -m tools.learn_challengers`. It records, reviews, tests and proposes; it never trades, never changes a rule, limit or switch, and never approves.

- [ ] `auto: learning` bot/learn has no order, kill-switch or off-switch code
- [ ] `auto: learning` Every log's hash chain is intact (`python -m bot.learn verify`); corrections are amendments, never edits
- [ ] `auto: learning` No synthetic demonstration record is in the real journal
- [ ] `auto: learning` No lesson is APPROVED and no version is champion without the owner's approval record
- [ ] `auto: learning` Every challenger evaluation has its acceptance criteria recorded before it; no recommendation rests on a reused holdout
- [ ] `auto: learning` Type C model training is not claimed; the Command Center, overview and checkpoint exist; every [[link]] resolves
- [ ] Decision quality is judged separately from the outcome; groups under 20 trades and forecasts under 30 get no verdict
- [ ] Every look at a test period is in the holdout register, including exploratory looks
- [ ] A lesson moves to the other bot only with its own validation (a transfer record says how)
- [ ] The report gives counts, what was measured on real records and what on synthetic fixtures, and what was not done

## 13. Strategy competition and activation (Financial Brain 40.0, 4 Dec 2026)

Which strategy each bot runs on paper lives in `state/strategy_config.json`, changed only with `python -m bot.strategy_config set|rollback` (every change is an `activation` record with the previous configuration). Competitions: `python -m tools.fb40_daytrade`, `python -m tools.fb40_longterm`; the dashboard is [[00 - Financial Brain 40.0 Strategy Optimization]].

- [ ] The activation standard and the research budget are written to the challengers log before any test (`FB40-PROTOCOL`)
- [ ] Every candidate is judged on the same data, costs, out-of-sample window and luck adjustment; data of a different quality is reported apart, not ranked with the rest
- [ ] Blocked comparisons (missing data) are marked BLOCKED with the reason, never filled in
- [ ] A strategy is activated only if it meets the standard and passes the independent risk review; otherwise the bot runs the cash / no-trade paper policy and the candidates run as shadow experiments (no orders)
- [ ] `auto: learning` The configuration is paper only, every activation names the owner's approval, and the previous configuration is kept
- [ ] `auto: tests` The end-to-end tests pass: a synthetic session in paper mode sends bracket orders to the paper API only; in no-trade mode it sends nothing and journals shadow decisions; rollback restores the old policy
- [ ] The report answers the twelve questions of the request, with a before-and-after table only where comparable data exist

## 14. Trading opportunity scan (Financial Brain 41.0, 5 Dec 2026)

The research agent in `bot/opportunity` ([[00 - Trading Opportunity Agent]]): it scans a universe, calculates rule-based setups (entry, stop, targets, reward-to-risk), passes them through an independent risk gate and records every setup to grade it later. It never places an order. Live scans run in GitHub (Actions → *Opportunity scan*): `python -m bot.opportunity scan --universe index:sp500 --horizon swing`.

- [ ] `auto: opportunity` bot/opportunity has no order, kill-switch, off-switch or strategy-activation code and no language-model calls
- [ ] `auto: opportunity` `state/learn/opportunities.jsonl` hash chain intact; corrections are amendments (`Log.amend`), never edits
- [ ] `auto: opportunity` The dashboard and checkpoint 41 exist; demonstrations stay in `state/opportunity/demo/`, never in `Company/`
- [ ] Every reported setup states its rule version, entry trigger, stop, targets with their methods, expiry, costs, size and every gate check
- [ ] No setup is called high probability and no score is turned into a probability; zero qualifying setups is reported as "stay in cash"
- [ ] Nothing reaches a bot as an order: a rule needs the owner's adoption (ledger) and an activation (`bot.strategy_config`, section 13)
- [ ] A history replay has its protocol written to the record before it runs; a "historically supported" rule is still not validated

## 15. Market intelligence (Financial Brain 43.0, 5 Dec 2026)

The news agent `bot/news` (`python -m bot.news -h`) reads the licensed news wire (Benzinga via Alpaca), Federal Reserve press releases, SEC 8-K filings and the official BLS and FOMC calendars, and writes [[00 - Daily Market Intelligence]] and `Company/Market Intelligence/`. It runs in GitHub (workflow *Market intelligence (news agent)*, weekdays 12:47 and 21:23 UTC). It is research only: it never places an order, changes a rule, a strategy or a holding, and every trading idea it writes is NOT QUALIFIED until it passes the Financial Brain 40.0 standard as a pre-registered test.

- [ ] `auto: news` No order, kill-switch, off-switch or strategy code in `bot/news`
- [ ] `auto: news` Every event keeps its sources (publisher, link, publication and retrieval times); licensed wire text is never stored, only headlines and links
- [ ] Nothing is invented: tickers come only from the provider's tags checked against the SEC ticker file, and a tag counts as the event's company only when the headline names that company (the wire tags foreign companies with symbols that belong to other US companies: [[A news ticker tag is trusted only when the headline names the company]]); prices only from Alpaca bars with their close date; without data the answer is INSUFFICIENT EVIDENCE or PRICE RANGE NOT ESTIMABLE
- [ ] One event per story: an analyst's note belongs to the company covered, not the bank; a story with no named company is identified by its own headline, so unrelated stories never share an event
- [ ] Event types: commentary (analyst notes, third-party forecasts, law-firm adverts), notices and deal or date updates are typed before events; a change to the rules bumps `RULES` in `bot/news/classify.py`, and stored events are re-typed with the change recorded in their `versions` (`python -m bot.news retype`)
- [ ] `auto: news` Every HIGH or MEDIUM event states its basis; HIGH or MEDIUM needs a US-listed company or fund with prices (at least $50M a day) or a market-wide event, and a price move is never credited to commentary
- [ ] `auto: news` Published assessments are never rewritten: outcomes and corrections are new records in `state/news/assessments.jsonl`
- [ ] Alerts only by the rules in `state/news/alert_rules.json` (events from the last 24 hours, each once, at most 3 a run), opened as a GitHub Issue by the scheduled workflow; a chat is never presented as a monitor
- [ ] `auto: tests` `tests/test_news.py` passes, including the headline shapes that were mis-typed in the first real run
- [ ] The report gives the last real run's counts by materiality and event type, names the sources that failed, and says what was not done

## 16. Technical analysis (Financial Brain 45.0, 5 Dec 2026)

The Technical Market Analyst in `bot/technical` ([[00 - Technical Analysis Command Center]]): daily and weekly charts (support and resistance zones, trendlines, moving averages, momentum, volume) reconciled into BUY CANDIDATE / HOLD / SELL-REDUCE / NO TRADE with every step shown, conditional levels after costs, and an append-only signal record graded later. It never places an order. Live runs happen in GitHub (Actions → *Technical analysis*): `analyze NVDA`, `scan watchlist:skill-pack`, `scan portfolio`, `evaluate`, `history`.

- [ ] `auto: technical` bot/technical has no order, kill-switch, off-switch or strategy-activation code, no language-model calls and no personal-brokerage connector
- [ ] `auto: technical` `state/learn/technical_signals.jsonl` hash chain intact; signals are never rewritten (observations and amendments only)
- [ ] `auto: technical` The Command Center and checkpoint 45 exist; demonstrations stay in `state/technical/demo/`, never in `Company/`
- [ ] Every assessment shows its steps, the weekly and daily trend, the evidence families (not a probability) and the data it used; stale or short history is NO TRADE
- [ ] HOLD and SELL / REDUCE appear only for a position a bot holds (or one declared hypothetical); a bearish view on an unheld stock is NO TRADE
- [ ] A BUY CANDIDATE has an entry trigger, a stop, target 1 at a real level (or a stated measured move), costs, size within the kill switch and an expiry
- [ ] Daily and weekly signals are never routed to the day trader; nothing reaches a bot without the owner's adoption and `bot.strategy_config` (section 13)
- [ ] A rule change is a new rule version with its own pre-registered replay (champion vs challenger); the old signals stay as they were

## 17. Reality checks (PROJECT REALITY, Financial Brain 55.0-62.0, 5 Dec 2026)

`bot/reality` ([[00 - PROJECT REALITY Command Center]], [[00 - Financial Brain Investment Control Center]]): point-in-time SEC records with EDGAR acceptance times, a security master with dated tickers and corporate actions, catalyst and expectation checks, an order-level execution simulator, the paper accounts' transaction ledgers reconciled with the broker, decision replay with pre-registered counterfactuals, the owner's approval registry, evidence levels and forward-test readiness. Paper only: the broker client can only GET from the paper and data hosts. Network steps run in GitHub (Actions → *Reality checks*, weekdays 22:10 UTC and on demand): `daily`, `pit CIK`, `events`, `replay`, and any Control Center command. Added 6 Dec 2026 (the owner's "do this"): `treasury` (TreasuryDirect auctions under the owner's GRANT-0001), `consensus` (estimates as the Alpaca news feed's items state them, cross-checked against the filed revenue; derived surprises only), `level4` (quote-aware simulator against every paper fill), `reorg` (share-class changes and reorganizations on real records), `official-times`, `ca-forward`, `forward-checks`, or `fresh` for all of them; `daily` runs the fresh-data parts every weekday.

- [ ] `auto: reality` bot/reality has no order-placing code; `bot/reality/brokers.py` refuses any method but GET and any host but Alpaca's paper and data hosts
- [ ] `auto: reality` No account-number-shaped token in `state/reality`, `Company/Reality` or the REALITY notes (`python -m bot.reality scan-secrets`); broker text is scrubbed before it is stored
- [ ] `auto: reality` Ledgers, approvals, replays and the owner journal: hash chains intact; corrections are VOID records, never edits
- [ ] `auto: reality` Kill-switch limits equal `state/reality/approved_limits.json` unless an INCREASE_RISK_LIMITS grant names the new value; every host the code reaches is in `state/reality/services.json` or granted
- [ ] A performance figure is shown only when the ledger reconciles with the broker; otherwise it says WITHHELD and why
- [ ] A value used by a historical decision was public before it (`pit.leak_check`); a filing-date-only value counts from the next session's open
- [ ] A ticker is resolved with its date (`secmaster.resolve`); a corporate action is applied once, by its source id
- [ ] A surprise is measured only against an expectation with a source, a type and a time before the event; consensus only from the connected feed (the Alpaca news API, whose items are Fiscal.ai's): an estimate published before the release is point-in-time, one quoted after it measures the surprise but is never usable for a decision before it; an item whose stated actual matches no filed revenue concept is dropped; estimates and item text stay in the run, only derived surprises are committed
- [ ] A replay uses only bars complete at the decision; counterfactuals come from the fixed list in `bot/reality/replay.py` and stay INCONCLUSIVE until a pre-registered test on new days
- [ ] Promoting a strategy to paper orders, starting a forward experiment, raising a limit, a new service, paid data or scheduled inference: the owner's written grant first (`python -m bot.reality approvals grant ...` with the owner's own words); a request is not a grant
- [ ] Status words are never mixed: IMPLEMENTED, TESTED WITH SYNTHETIC DATA, VALIDATED WITH HISTORICAL DATA, PROSPECTIVELY VALIDATED, OPERATIONAL, BLOCKED
- [ ] `auto: reality` The broker client's only verb is GET; the paper orders are only READ (level 4's fill check in `bot/reality/level4.py`)
- [ ] `auto: reality` Fresh-data checks are registered before their first data (`state/reality/forward_checks.jsonl`, judged by `daily`); a FAIL stays on record and a check is never re-registered to pass; PROSPECTIVELY VALIDATED needs that check's PASS
- [ ] A reconciliation counts for a session only if the broker was read after that session closed: the daily accounting line carries each ledger's broker read time and lists a ledger it leaves out under `not_observed`; a status line gives the read time, never "fresh" from the time of the comparison; a wrong line is corrected by a later line (`python -m bot.reality accounting-corrections`), never edited
- [ ] A judgment is checked against its source files, not its label; a defect found while a fresh-data check runs is recorded next to it (`forward_checks.finding`: statement and criteria unchanged) and shown in the Command Center
- [ ] One paper account that cannot be read (keys missing or refused, the broker down) is marked not read; the other account and every other step still run and are saved, and the daily run then ends red; a run belongs to the last session that has closed when it runs
- [ ] A unit's status word changes only in a dated status review in the checkpoint (`notes.write_checkpoint({"status_review": ...})`, shown in the Command Center); a check's PASS covers that check's scope, never the whole unit by itself
- [ ] Treasury auctions come from TreasuryDirect under the owner's grant; a projected auction is labelled tentative; no auction tail without when-issued yields (market data the system does not have)
- [ ] Level 4 runs only on the order window's SIP quotes and trade prints and says it has no depth; its pass criteria were written before its first run and are not changed after seeing results
- [ ] A share-class change or reorganization converts every old security of one event together (a reused ticker converts once); cost is carried over, cash reduces it, a conversion into several securities without the issuer's cost fractions is refused

## 18. Titan review (PROJECT TITAN, Financial Brain 47.0-54.0, 5 Dec 2026)

`tools/titan` ([[00 - PROJECT TITAN Command Center]], [[00 - Financial Brain Production Readiness]]): adversarial review of the Brain's theses (47), the economic relationship network (48), pre-registered experiments (49), market regimes (50), role-based permissions and untrusted-content quarantine (51), performance rebuilt from raw records (52), allocation comparisons with a risk-officer dry run (53) and the production-readiness registry with its release gate (54). Research and paper only. It runs in GitHub (Actions → *Titan*, weekdays 22:47 UTC and on demand): a data step (single-stock statistics, valuation snapshot, Moody's credit labels), then `python -m tools.titan all --save`, `verify` and the security gate. Locally: `python -m tools.titan readiness | review | lab | regime | allocate | workflow | questions | security | verify`.

- [ ] `auto: titan` tools/titan has no order placement, order endpoint or personal-brokerage code; the risk-officer check is a dry run with no log
- [ ] `auto: titan` Titan journals in `state/titan/*.jsonl`: hash chains intact; corrections are new records, never edits
- [ ] `auto: titan` No licensed data is committed: no Alpaca closes, no Moody's or ICE spread values, only derived figures and labels ([[Licensed market data stays inside the run and only derived figures are committed]])
- [ ] `auto: titan` The last security gate passed; the dashboards and the Titan checkpoint exist
- [ ] An experiment's protocol is registered and committed before it runs (`python -m tools.titan lab`); a changed protocol is a new experiment, and a rejected or inconclusive result stays on record
- [ ] A component's status follows the ladder in `tools/titan/inventory.py`; code that is not on main is never rated above INTEGRATION TESTED, and nothing is called production ready without its release requirements
- [ ] An adversarial verdict (CONTESTED, REJECTED) is evidence for the owner, not a decision: only the owner marks a hypothesis alive or retires a rule (section 2), and only `bot.strategy_config` changes a bot (section 13)
- [ ] A performance figure counts as verified only when it is reproduced from the broker's orders and the repo's prices; a gap is named DISCREPANCY or EXPLAINED with its cause
- [ ] Valuation ranks profitable companies only ([[A loss has no price-earnings ratio, so it cannot rank as expensive]]); a question without data is answered INSUFFICIENT EVIDENCE, never estimated
- [ ] A new schedule, a new data service or anything that would place an order needs the owner's written approval first

## 19. Validation integration and shadow testing (Financial Brain 66.0-67.0, BOT 2, 6 Dec 2026)

`tools/fb66` and `tools/fb67` ([[00 - Financial Brain Validation Command Center]]): the shared data contracts between the three bots, point-in-time company research retrieval, the cross-bot integration test on a development case, an independent audit of BOT 3's historical cases, and the shadow-forecast journal with its readiness gate. Research only. Commands: `python -m tools.fb66 contracts | dossier COMPANY AS_OF | crossbot --save | dashboard`, `python -m tools.fb67 gate | evaluate | demo`.

- [ ] `auto: validation` tools/fb66 and tools/fb67 hold no order, kill-switch, off-switch or strategy-activation code and reach no network host
- [ ] `auto: validation` Every shared contract passes on the bots' real outputs (`state/fb66/contracts.json`, checked within 7 days); a failed contract is reported to the producing bot, not adapted around silently
- [ ] `auto: validation` The research memory and forecast journals are hash chains, intact; forecasts are never edited (resolutions and corrections are new records)
- [ ] `auto: validation` The shadow-testing gate starts nothing: no shadow-forecast workflow exists without the owner's START_FORWARD_EXPERIMENT grant
- [ ] A dossier item counts from the time it became available: public items from publication or EDGAR acceptance, the Brain's own records from when they were written, never from the date they analyse
- [ ] Integration runs use development cases only (the preserved FB63.0 case); a frozen evaluation cohort is never used to debug or tune
- [ ] An audit of another bot's work uses code that bot did not write, and says which parts reuse shared code (the FB46 risk officer)
- [ ] The Validation Command Center shows only figures read from files; a missing source is written NOT STARTED or "no file", never filled in

## 20. Historical decision challenge (Financial Brain 64.0-65.0, BOT 2 for BOT 3, 6 Dec 2026)

`tools/fb64` ([[00 - Financial Brain 64.0 100-Decision Challenge]]): up to 100 historical decisions under FB64-PROTOCOL-1 (`data/fb64/protocol.json`, frozen before any case was chosen), run with BOT 3's FB63.1 pipeline pointed at `data/fb64`; cohorts A (development), B (frozen evaluation), C (reserved). Every registration, freeze, stage, amendment and result is a new entry in the hash-chained registry `state/fb64/registry.jsonl`. Cohorts run in GitHub when `data/fb64/STAGE` changes on `claude-2/fb64` (`pilot` = A, `evaluate` = B). Reports: `python -m tools.fb64 report | improve | note`. Research only.

- [ ] `auto: validation` tools/fb64 places no order and changes no strategy
- [ ] `auto: validation` The protocol, the decision code and the quant source are as frozen; any other code change is an amendment recorded before the stage that uses it (`python -c "from tools.fb64 import protocol as P; P.amend([...], kind, what, why)"`); decision code is never amended: a corrected strategy is a new, separately versioned evaluation
- [ ] `auto: validation` The registry is an intact hash chain; nothing in it is edited
- [ ] `auto: validation` No raw Yahoo or Alpaca price file is committed (they are git-ignored and stay in the run's cache `fb64-cases-*`; their SHA-256 are in the case manifests)
- [ ] `auto: validation` Cohort C stays unselected until a challenger developed on cohort A needs an untouched test
- [ ] `auto: validation` The cohort B report comes from the analysis code whose hash was registered before B was selected (`freeze-eval`)
- [ ] `auto: validation` FB65 promotes nothing: a challenger that passes is a candidate for the owner's review (section 13)
- [ ] Cohort A is for debugging and the search for recurring mistakes; cohort B is never used to adjust anything; a case is never re-decided to get a better answer
- [ ] Each stage seals its records with its own commit (snapshots, then decisions, before any outcome is downloaded), so git shows the order
- [ ] Performance is reported only on valid observations (BOT 3's A8, BOT 2's S5 and S6 pass); overlapping cases are never added up; intervals resample decision days
- [ ] A NO TRADE that missed a gain is an outcome, not a process mistake, when the rule was applied correctly; report it apart from process errors

## 21. Vault intelligence (Financial Brain 68.0 PROJECT ATLAS, BOT 2, 6 Dec 2026)

`tools/fb68` ([[00 - Financial Brain 68.0 Vault Intelligence Command Center]]): research notes in `Research/` (companies, sectors, methods, investigations, demonstrations, lessons) generated from the Brain's SEC snapshots with every figure's filing named; a router that picks sector methods and a historical cutoff for each question; retrieval with a frozen held-out benchmark; a contradiction detector; structured verdicts for the FB64 decisions; a lesson network with evidence levels. `python -m tools.fb68 all` rebuilds everything without network; `python -m tools.fb68 ask "question"` answers with routed retrieval. Research only.

- [ ] `auto: atlas` tools/fb68 places no order, changes no strategy and touches no switch
- [ ] `auto: atlas` FB64's frozen records are unchanged and cohort C is never read; a repair that would change a historical conclusion is recorded as a separate CORRECTED RESEARCH REPLAY, never written into the original record
- [ ] `auto: atlas` The retrieval benchmark's questions and retriever are frozen (hashes); a change is a new benchmark version, and the numeric answers match the independent reference calculator
- [ ] `auto: atlas` Every wikilink in `Research/` resolves; every note has tags and categories; no near-empty or duplicate notes
- [ ] `auto: atlas` `Research/` regenerates byte-identically from the snapshots (`python -m tools.fb68 reproduce`)
- [ ] Every number in a research note is computed from a filing or a sealed record and names its source; a figure that is not in XBRL is called NOT IN XBRL, a meaningless ratio is SUPPRESSED with the reason, never estimated
- [ ] A company is analysed with its sector's methods (banks: net interest income, credit, capital; insurers: underwriting; REITs: FFO; utilities: rate base and interest cover; pre-revenue: runway, burn, dilution)
- [ ] New notes use the existing `domain/*`, `sector/*` and `type/*` tags; the 136 colour groups and BOT 3's colour registry are not edited
- [ ] A lesson states its evidence level (MEASURED, TESTED IN CODE, VALIDATED ON UNTOUCHED, NOT VALIDATED); writing it down validates nothing
- [ ] Fixes to the decision engine (BOT 3) or the factor data (BOT 1) are handed to their owners through coordination, not made here
## 22. Financial data integrity (Financial Brain 69.1 PROJECT FOUNDATION, BOT 1, 6 Dec 2026)

`tools/fb691` ([[00 - Financial Brain 69.1 Data Integrity Repair]]): FB40's SEC data repaired at the source. Each SEC value gets a class from EDGAR evidence known at the time (`classify.py`: shell / accounting predecessor / post-merger / valid continuous / unresolved; the closing is the 8-K item 5.06 report date, made public at its acceptance; a report describes the registrant as of its PERIOD END, not its filing date). FB40 is rebuilt beside the frozen `tools/factor_data.py` (FB64 decision code, never edited) in variants v1 / v2-spac / v2 / v2.1 (`build.py`), in GitHub (Actions -> FB69.1 data integrity repair; SEC archives in the cache `fb691-sec-*`), with an independent re-derivation from data.sec.gov (`verify.py`). The rule, the evaluation plan and the verification sample are registered in the hash-chained `state/fb691/registry.jsonl` before any corrected result; every later change to result code is an amendment. Research only.

- [ ] `auto: foundation` tools/fb691 places no order, reads no broker and changes no strategy
- [ ] `auto: foundation` `tools/factor_data.py` stays byte-identical to its FB64-frozen hash; `state/fb40_factors.json` (the frozen FB40) is never overwritten: the repaired tracks are `state/fb40_factors_v2.json`
- [ ] `auto: foundation` The registry is an intact chain; the code that produced the results is the registered code or an amendment's (`R.amend(what, why, results_seen)` BEFORE the run that uses it)
- [ ] `auto: foundation` The rebuilt FB40 reproduces the frozen one exactly, and the rebuilt first-filed lists equal `factor_data.extract` for every SEC filer, before any corrected number is reported
- [ ] `auto: foundation` Point in time: the truncation test (each formation month recomputed from data cut at its cutoff) selects what the full run selected, apart from the documented shell-status proxy
- [ ] `auto: foundation` The pre-registered sample passes the independent re-derivation; a failed check stays on record
- [ ] `auto: foundation` No SEC archive, bar file or per-filer cache is committed (only derived results in `state/fb691`)
- [ ] A company is listed as a supported defect only when FB40 actually read the shell's values or trading (`state/fb691/registry.json`); a former shell FB40 never read is "exposure only"
- [ ] A value is never deleted or merged across presenters: unresolved years stay unresolved; a revenue concept outside the map is used only when verified equal to the mapped revenue, from the day that evidence was public; a share count inconsistent with the diluted average is dropped, never estimated
- [ ] Corrected tracks are evaluated once, as a registered holdout look (`python -m tools.fb691 evaluate`); no variant is chosen by its returns; nothing is recommended on that window
- [ ] Another bot's files are changed only by its owner: findings go out as coordination messages and handoffs (`state/fb691/handoff.json`)

## 23. Market discovery (Financial Brain 70.0 PROJECT DISCOVERY, BOT 1, 7 Dec 2026)

`tools/fb70` ([[00 - Financial Brain 70.0 Market Discovery Command Center]]): research QUESTIONS from BOT 1's point-in-time data. An anomaly scanner over FB69.1's shell-free v2.1 values and FB40's universe (`detectors.py`, detectors A01-A18 of FB70-PROTOCOL-1; categories that authorized data cannot measure are reported, never faked), artifact checks that explain anomalies away first (`artifacts.py`), causal records C1-C7 that are hypotheses until a registered test says otherwise and are never called causal without an identification design (`causal.py`), pre-registered cross-market tests X1-X8 with regime splits and a Holm adjustment (`crossmarket.py`), evidence classes with availability times (`evidence.py`), priority from recorded facts with a research budget (`prioritize.py`), and the hash-chained idea registry `state/fb70/registry.jsonl` (market memory: no duplicates, no rediscovery of a rejected idea without a newer annual report). Handoffs to BOT 2 and BOT 3 under contract FD-70 (`state/fb70/handoff.json`). Runs in GitHub on demand (Actions -> FB70 market discovery). Research only.

- [ ] `auto: discovery` tools/fb70 places no order, reads no broker and changes no strategy, and never reads FB64's cohort data
- [ ] `auto: discovery` FB70-PROTOCOL-1 is registered before any result; the code and protocol that ran are the registered ones or an amendment's (`python -m tools.fb70 amend "what" "why" yes|no` BEFORE the run)
- [ ] `auto: discovery` Point in time: the scan recomputed from the data as known at each history cutoff gives the same anomalies
- [ ] `auto: discovery` Every registered idea meets contract FD-70 (all Phase 5 fields, point-in-time eligible) and carries no trade recommendation; the research budget held
- [ ] `auto: discovery` No licensed bars or fetched series are committed (data/fb70 stays in the Actions cache)
- [ ] An anomaly is a question: no candidate is marked as a buy or sell, and no association is called a cause
- [ ] A missing input stays missing (MISSING EVIDENCE), a stale or non-comparable year blocks the detector, and the gap is reported
- [ ] The demonstrations are re-checked by `independent.py` (data.sec.gov, Alpaca daily bars, numpy) and failures stay on record
- [ ] BOT 2's and BOT 3's files are never edited: ideas go out through FD-70 and the coordination channel

## 24. Autonomous research (Financial Brain 71.0 PROJECT COGNITION, BOT 2, 7 Dec 2026)

`tools/fb71` ([[00 - Financial Brain 71.0 Autonomous Research Command Center]], [[Financial Brain 71.0 Cognition hub]]): a bounded research loop that picks questions from its own approved queue (contradictions, data defects, corrections and BOT 1 packages first), runs fourteen steps per investigation, writes each investigation once to `state/fb71/investigations/`, and keeps hypotheses, tests, debates, red teams and confidence changes in the hash-chained `state/fb71/registry.jsonl`. Ideas start from mechanisms (ten economic-intuition frameworks), carry thirteen required fields, are de-duplicated against the vault, the owner's ledger and earlier hypotheses, and are tested on fundamentals with tests registered before they run. Hypotheses READY FOR FORMAL TESTING go to BOT 3 as a specification; BOT 1's contracts (FD-691, FB57 consensus) are validated on intake. `python -m tools.fb71 run` runs the loop once; `python -m tools.fb71 all` rebuilds handoffs, demonstrations, the graph, notes and the Command Center. Research only; no scheduler: the loop runs when started.

- [ ] `auto: cognition` tools/fb71 places no order, changes no strategy and touches no switch; the policy allows no paid service and claims no scheduler
- [ ] `auto: cognition` The registry is an intact chain; every mechanism test is registered (and committed) before its result; a defect is corrected by a new investigation that names the one it supersedes, never by editing a record
- [ ] `auto: cognition` No hypothesis is marked VALIDATED FOR A SPECIFIC CONTEXT without BOT 3's validation record; no record calls an idea profitable or an approved strategy
- [ ] `auto: cognition` The reasoning benchmark is frozen; its held-out set runs once per system; every change made after that run is listed in the Command Center and claims no held-out improvement
- [ ] `auto: cognition` No investigation reads FB64 cohort C or cohort B outcomes
- [ ] `auto: cognition` Every hypothesis has the thirteen fields; BOT 3 handoffs carry their required controls (point-in-time universe, filing-date signal, returns after costs)
- [ ] `auto: cognition` Every link in the reasoning graph has evidence and an evidence level
- [ ] A registered test stops when a named company is missing from its sample; identity gaps are research questions for BOT 1, never rows dropped silently
- [ ] Missing data is a data request (state/fb71/requests.json, sent through coordination), never an estimate; the other bots' published contracts are checked before data is called unavailable
- [ ] The debate is labelled scripted role-based analysis; no independent agents are claimed
- [ ] Notes in `Research/Cognition/` are generated (never edited by hand) and use the existing `domain/*`, `sector/*` and `type/*` tags; the colour registry is not edited

FB71.1 (8 Dec 2026) added: a lessons registry harvested from every failure and read before each investigation (`python -m tools.fb71 lessons`); a challenge cycle that attacks the strongest conclusions with registered tests; causal chains measured link by link (timing, reverse causality, a confounder, counterexamples, evidence level); calibration of stated and fitted probabilities with a forward journal (`python -m tools.fb71 calibration`); sixteen intuition frameworks with a translate step; a ten-perspective lab (`python -m tools.fb71 lab TICKER`); formal research proposals for BOT 3; and the independent assessment harness (`python -m tools.fb71 sealed`).

- [ ] `auto: cognition` Every lesson records what happened, why, whether the explanation is supported, what changes and what enforces it; lessons are never rewritten
- [ ] `auto: cognition` Every challenge and causal chain carries the probability stated before its result; the specification is committed before the code that runs it
- [ ] `auto: cognition` BOT 3 proposals carry mechanism, market, prediction, data, horizon, alternatives, falsification, limitations, costs and risks
- [ ] `auto: cognition` A sealed (independent) run exists only against a recorded freeze, with the reviewer's hash committed before the freeze; FB71's own benchmark is always called a self-test
- [ ] `auto: cognition` A review of another bot's evidence states its checks and their probabilities (committed) before it runs, reads the other branch as git objects only, and never changes the other bot's verdicts; its misses are explained post hoc and labelled so
- [ ] A branch is called missing only after an explicit fetch of that ref (this clone fetches only main)
- [ ] Every BOT 3 proposal states the probability of its testable prediction before BOT 3 runs it; a falsification rule FB71 wrote is applied when it is met
- [ ] A revised forecast is a new prediction naming the one it revises; both are scored
- [ ] An earnings-versus-cash idea is checked for one-off items before it is kept
- [ ] The ten perspectives are labelled as one author's methods over the same data, never as independent validation

## 26. Identity continuity and coverage (Financial Brain 69.2 PROJECT FOUNDATION II, BOT 1, 8 Dec 2026)

`tools/fb692` ([[00 - Financial Brain 69.2 Identity Continuity and Coverage]]): every filer FB69.1's point-in-time test keeps out gets a class with its evidence (verified successor, different reporting entity, ticker reuse, foreign-filer years, revenue concept outside FB40's map, new issuer, unresolved). A predecessor is merged only when its first-filed figures EQUAL the successor's own comparatives (same reporting entity); FB40 v2.2 = v2.1 + those predecessors, built with FB69.1's own code (imported, never edited). Also: the downstream contamination and version-adoption matrix (`interfaces.py`, availability vs presenter rule), and the coverage extract (working capital, debt maturities, stock compensation, buybacks, acquisitions, restatements). Registry `state/fb692/registry.jsonl`. Runs in GitHub on demand (Actions -> FB69.2 identity continuity). Research only.

- [ ] `auto: continuity` research only; FB692-PROTOCOL-1 registered before any result; the code that ran is the registered code; imported frozen code byte-identical
- [ ] `auto: continuity` v2.1 rebuilt identically before merging; v2.2 identical when rebuilt from data as known at each test cutoff
- [ ] `auto: continuity` every predecessor verdict reproduced by the separate-code re-check; nothing from data/fb692 committed
- [ ] A name match alone never links two filers: equal reported figures do; a successor's later comparatives are identity evidence only, never a factor input before they were filed
- [ ] No concept stands in for another: a missing value stays missing and is counted
- [ ] Own tests are not called independent validation; review by BOT 2 / BOT 3 is requested through coordination
- [ ] Consumers' data versions and rules are listed with the code line that shows them; frozen consumers are reported, not edited

## 27. One-year learning simulation (owner request, 9 Dec 2026)

`tools/yearsim` ([[23 - One-Year Learning Simulation]]): the current paper model replayed day by day over the last year (9 Dec 2025 onwards) on real closes, costs included, every decision scored afterwards against SPY and against keeping the old mix; the day trader's ORB rules replayed on real 5-minute bars in GitHub (Actions -> One-year simulation, data-only keys). Mistakes and wins become PROPOSED lessons in the hash-chained `state/yearsim/lessons.jsonl`. `python -m tools.yearsim run | verify | status`. The owner's rule for this data (9 Dec 2026): **replay and learn, no new rules**.

- [ ] No orders, no broker calls except GET bars from the data host (the helper refuses anything else); no strategy, limit, kill switch or off switch touched
- [ ] Look-ahead check passes: every signal rebuilt from prices cut at its own date matches the replay
- [ ] Results compared with SPY after costs and at double costs, with a significance test; a one-year lead is not called an edge
- [ ] Lessons are DISCOVERED or HYPOTHESIS PROPOSED only; nothing tuned or selected on this year; any fix is tested on forward data first
- [ ] `python -m tools.yearsim verify` reports the lessons chain OK

## 28. Trade autopsy and failure log (owner request, 9 Dec 2026)

`tools/autopsy` ([[27 - Trade Autopsy]]), from the video the owner shared on 9 Dec 2026 (*How to build a self-improving AI trading agent*): every losing trade of a replay gets a primary failure pattern and the tags known at entry; the autopsies go into the hash-chained `state/autopsy/failures.jsonl`, queryable as SQL; a tag becomes a patch proposal only if it is rarer among the winners (permutation test, Holm correction, rule fixed in the code before the run); `precheck` searches the ledger and the failure log before a new strategy is written. `python -m tools.autopsy run | status | query [SQL] | precheck "idea" | verify`. The video's "deploy live" step is not built.

- [ ] `auto: autopsy` No order, broker, strategy, limit, kill-switch or off-switch code in tools/autopsy
- [ ] `auto: autopsy` The failure log's hash chain is intact; corrections are amendments, never edits
- [ ] `auto: autopsy` Every patch is HYPOTHESIS PROPOSED or BLOCKED BY LEDGER, with forward shadow acceptance criteria; nothing is adopted
- [ ] Tags use only what was known at entry (later trades never change earlier tags); outcome patterns are reported apart
- [ ] A pattern is judged against the winners, not the losers alone ([[A failure pattern counts only if it is rarer among the winners]])
- [ ] Data from Dec 2025 - Dec 2026 follows the owner's rule: replay and learn, no new rules

## 29. Research loop (Financial Brain 73.0, owner request, 12 Dec 2026)

`tools/loop` ([[00 - Research Loop]]): the self-improving research loop. A strategy library from published research (`library.py`: citation, our summary, the rules, universe, data, what the source reports, fit and status; no copied text), one module per strategy (`tools/loop/strategies/`), the owner's own rules in plain English (`english` restates, `confirm` codes it only after his written yes), and one evidence pipeline for all of them (`pipeline.py`, on top of `tools/evidence`): walk-forward parameter choice to 2020 only, validation 2021-2022 and the holdout 2023 to Nov 2025 never used to choose, costs at 1x/2x/3x, deflated Sharpe at the family and repository-wide trial counts, four regimes, a parameter-stability surface, Dec 2025 onward replayed only. The critic (`critic.py`) writes a post-mortem for every loser and at most three patches, each a new version and a new trial. The experiment memory (`memory.py`) is one SQLite database rebuilt from the loop's hash-chained log and every existing registry, which stay where they are. `bot/risk_lock.py` is the read-only view of the hard limits. Scheduled weekdays 05:20 UTC (Actions -> *Research loop*). `python -m tools.loop cycle [N] | status | library | memory ... | english "rule" | confirm E-... --by "..." | risk | verify`.

- [ ] `auto: loop` No order, broker, strategy-switch, stop or off-switch code in tools/loop; it reads the limits only through `bot.risk_lock`
- [ ] `auto: loop` The locked limits equal their sources and `state/reality/approved_limits.json`; any drift stops the cycle
- [ ] `auto: loop` The memory log's chain is intact; every experiment has a registered protocol and exactly one result
- [ ] `auto: loop` Nothing is promoted: a survivor is a candidate for Claude 3's and the Auditor's review and the owner's grant (sections 13 and 17); the ledger gets dead or testing, never alive
- [ ] `auto: tests` `tests/test_loop.py` passes: no look-ahead, costs, a greedy strategy cut to the limits, a run-time change to the kill switch caught, the generated test of an owner's rule
- [ ] Memory is checked before any test; a dead idea, the same version twice or a family out of patches is not run
- [ ] The critic studies only trades that ended by the end of the validation years; a patch is one more trial; "no pattern, no patch"
- [ ] An owner's plain-English rule is coded only after his written confirmation of the restatement
- [ ] Each cycle note lists tested, killed, patched, survivors and errors; numbers come from the run

**Strategy hunt** (owner request 12 Dec 2026). `catalogue.py` holds one entry per strategy in the owner's fields (family, sources, hypothesis and the other side of the trade, exact rules, data and whether it is free, what the source reports with its sample and whether out of sample, evidence grade A-D with the reason, risks, account and limits fit, turnover, stage); the library's first entries are brought to the same fields. `hunt.py` scores the catalogue, freezes the top 20 before any test (`state/loop/hunt_shortlist.json`, its hash in the loop log), logs every source checked (`state/loop/hunt_sources.jsonl`, hash chain) and writes [[Strategy Library]] and the dashboard's *Strategy library* view. Price data for the hunt's ETFs: `tools/loop/fetch.py` (Actions -> *Research loop data*). `python -m tools.loop hunt status | shortlist | sources | note | verify`.

- [ ] `auto: loop` Every catalogue entry has the owner's fields, a known family and an A-D grade; the hunt's logs' chains are intact; the frozen shortlist matches its logged hash
- [ ] `auto: tests` `tests/test_loop_hunt.py` passes: no look-ahead in any hunt module, long-only unlevered targets, no links in the catalogue, the watcher refuses without a grant
- [ ] Free and legal sources only; citations and our own summaries, never copied text; paid services only proposed with their cost
- [ ] Forum and social-media ideas are grade D and never evidence
- [ ] A memory match is overridden only with the reason written to the loop log before the test (`cycle.run(overrides=...)`)
- [ ] The arXiv watcher runs only under the owner's recorded grant (GRANT-0003, 13 Dec 2026); it stores ids and titles, and a paper is catalogued only after it is read

**Overfitting audit** (owner request 14 Dec 2026). `overfit.py` ([[Overfitting Check]], the dashboard's *Overfitting check* panel). Three rules. *Don't fit to noise*: every family's rules (every grid point of every version) run again on shuffled-day and correlated random-walk data made from the build period (2007 to 2020) only; the winner must beat the best noise rule in 95% of 20 draws of each kind, and every rule's in-sample Sharpe is shown next to it. *Test once*: every look at the 2023 to Nov 2025 holdout is in `state/loop/holdout_looks.jsonl` (hash chain, with its time); the pipeline refuses a second look by the same version, and any later look at an idea's holdout is one more declared trial and never a pass (the 12 Dec hunt's quick checks and the patched versions are recorded as earlier looks). *Count the tries*: registry trials plus extra looks, the Sharpe the bar needs at that count, the deflated Sharpe at the family's and the repository-wide count, PBO (CSCV) per family and over all loop rules. Regime change: each strategy against SPY in the calm before, the crash and the six months after every 15% fall (reported, not judged). Verdict per strategy; only "no sign of overfitting" passes. Other tools' gates call `overfit.verdict_for(family)` or `overfit.audit({...})`, which fail closed. `python -m tools.loop overfit [--draws N] | show | looks | verify`; runs after each loop cycle.

- [ ] `auto: loop` The holdout look log's chain is intact; no loop experiment with an earlier look at its idea's holdout is a pass
- [ ] `auto: loop` The audit file covers every tested loop family at its latest version
- [ ] `auto: tests` `tests/test_overfit.py` passes: noise keeps every move but not the order, a real timing edge beats its noise and a fake one does not, a second look is refused or counted, the bar rises with the tries
- [ ] The audit reads only build-period data for the noise test and PBO; holdout numbers come from the one recorded look
## 30. Locked risk layer (owner request, 14 Dec 2026)

`bot/risk_guard.py` ([[00 - Risk Lock]], [[Approval List]]): strategies can change, risk rules cannot. Both bots call the guard through `bot/cro_gate.check` immediately before every paper order, before the FB46 risk officer; it only adds refusals and never blocks an order that only reduces risk. (1) **Max exposure**: the limits already in force are sealed in `state/risklock/limits_lock.jsonl` (2% a day, 8% drawdown, 1% and $500 risk per order, $5,000 risk a day, 80% in one fund, no leverage, 25% long-term drawdown, 10% combined, paper only); `bot/risk_lock.verify` fails when any source file differs from the lock, and then no order that adds risk is sent. (2) **Max drawdown**: a breach pauses that account in `state/risklock/pauses.jsonl`; the bots' own halts are mirrored there, so deleting `state/halt.json` resumes nothing. (3) **Test before deploy** and (4) **human approval**: a strategy update is filed with `python -m bot.risk_guard propose BOT NAME@vN --evidence ID` and is refused unless its evidence passed the evidence pipeline (research-loop experiment, evidence-registry protocol or version gate, plus the overfitting audit when present); `bot.strategy_config` promotions and the guard both require the owner's approval. Only the owner resumes, approves or rejects, or changes a limit: Actions -> *Owner decision* (`bot/owner.py` checks the run; the Checks workflow asks GitHub to confirm every recorded run). core@v1 on the long-term account is grandfathered (owner's GRANT-0002, 9 Dec 2026).

**Owner's exception OX-0001 (paper only): `orb-pair@v1`, the day trader's SPY/QQQ rule.** It overrides (3), the evidence requirement of 14 Dec 2026, and the day trader's no-trade policy of 4 Dec 2026, because Oliver wants the day trader placing paper orders although no strategy has passed. He approved pull request 116 in his own words ("ight so do it", 22 Dec 2026 00:33 UTC), and Claude merged it on them. Everything else in this section still applies to it, the skill pack stays shadow only, and the go-live clock does not start. **To switch it off:** `python -m bot.strategy_config set day-trader no-trade --shadow orb-pair@v1 skill-pack@v1 --why "..." --approval "..."` (no approval step needed), or delete the entry in `bot/approval_list.py` `OWNER_EXCEPTIONS`; the guard then refuses its orders. No session adds, widens or restores an exception without the owner's own words on that pull request.

- [ ] `auto: lock` The sealed lock's chain is intact and every limit equals its source, the approved record and the lock (`python -m bot.risk_guard check`)
- [ ] `auto: lock` The pause, approval and trigger logs are hash-chained and append-only against main; every resume, decision and limit change carries the owner's Owner decision run
- [ ] `auto: lock` `state/strategy_config.json` matches each bot's latest activation record; every active strategy is approved on the list, grandfathered or an owner's exception
- [ ] `auto: tests` `tests/test_risk_guard.py` passes: limits cannot be edited at run time or in a file without blocking orders, the pause survives a deleted halt file or a forged resume, a strategy without passing evidence or the owner's approval cannot trade
- [ ] No session runs the Owner decision workflow, `run.py resume` or `bot.risk_guard owner`, or edits `state/risklock/` by hand
- [ ] The dashboard card and [[00 - Risk Lock]] show every limit with the last time it triggered (`python -m bot.risk_guard notes`)

## 31. Go-live readiness (owner request, 14 Dec 2026)

`tools/golive` ([[00 - Go-Live Check]]): the plan for the owner's real-money decision. **No agent ever switches to real money, opens or connects a real-money account, or changes a risk limit; the owner decides after a full quarter of paper results.** The quarter clock for a paper track (one bot, one strategy version) starts at that version's first paper trade, only when it is active on paper in `state/strategy_config.json` AND approved on the owner's approval list (`bot/approval_list.py`, the risk-lock thread's); never while an account sits in cash or no-trade, and a new version or re-activation starts a new clock. The GO-LIVE CHECK has eight criteria with PROPOSED thresholds (`tools/golive/core.py` THRESHOLDS, GL-T-1..8: 63 trading days; 50 day trades or 3 monthly rebalances; paper not more than 1.96 standard errors below the backtest expectation frozen before the quarter; drawdown inside the hard limits and the backtest's worst, no kill switch tripped; at most 2 missed runs, all misses and errors explained; a passed kill-switch drill every week; costs at most 2x the model; every trade followed its strategy exactly). Each criterion is shown as passed / failing / not yet measurable with its evidence (`Go-Live/Go-Live Check.html`, the research-loop dashboard's Go-live card, this note). Every Friday a report (`Go-Live/Weekly/`): paper P&L for the week and the quarter against the S&P 500, Nasdaq and Dow, progress against the targets, drawdown, trade count and rule-following. When every criterion passes and every threshold is approved, the evidence package (`Go-Live/Evidence/`, hashes in `state/golive/packages.jsonl`) is built, and the check waits. Scheduled weekdays 22:40 UTC (Actions -> *Go-live check*). `python -m tools.golive status | check | drill | weekly | package | propose | verify | explain BOT DATE "..." --by NAME | expect BOT VERSION ...`.

- [ ] `auto: golive` No order, broker, strategy-switch, stop-clearing or off-switch code in tools/golive; paper mode intact
- [ ] `auto: golive` The drill, explanation, expectation and package logs' chains are intact
- [ ] `auto: golive` No track is READY while any threshold waits for the owner's approval
- [ ] `auto: tests` `tests/test_golive.py` passes: cash and unapproved strategies never start the clock, a clean quarter passes all eight, each failure mode fails, the drill touches no real file, READY needs every threshold approved
- [ ] A backtest expectation is frozen (`expect`) before an approved strategy's first paper trade; it is never changed for a running quarter
- [ ] Every missed run and error gets a written explanation (`explain`); an explanation never turns a rule violation into a pass
- [ ] The Friday report's numbers come from the bots' own records, with their dates
- [ ] A threshold changed after approval is put back on the approval list (`propose`); the old approval no longer counts
- [ ] *Owner decision* → *approve all eight pass marks* covers only SA-0001 to SA-0008 with the values the owner was shown on 22 Dec 2026 (`approvals.PASS_MARKS`): all of them or none, one record each. No strategy or limit is ever added to a one-run approval
- [ ] When a package is built, the owner is told and nothing else happens

|---|---|---|---|---|---|

## 32. Pre-market briefing (owner request, 14 Dec 2026)

`bot/premarket` (latest note: `Pre-Market/00 - Pre-Market Briefing.md`): every weekday before the US open (Actions -> *Pre-market briefing*, 12:20 UTC = 07:20 New York in winter, 08:20 in summer) one briefing, CONTEXT ONLY. Trend up / down / sideways over 20, 50 and 200 sessions for every ETF and stock the bots trade (one fixed rule: the move must beat half a typical move for the window and the close must be on the same side of its average), the eleven sector ETFs with a price-and-volume flow proxy (not fund-flow data), breadth of the briefing's basket, swing support and resistance, today's releases (BLS, BEA, FOMC from the news agent's calendar) with an impact flag, announced earnings for traded symbols, index rebalances and option expiries (official dates in `data/premarket/index_events.json`, otherwise the provider's rule, marked *estimated by rule*), options positioning for SPY and QQQ from the free indicative feed (put/call open interest, walls, max pain, ATM implied vol, a naive dealer-gamma sign) and the VIX term structure, the game plan read from `state/strategy_config.json`, the owner's approvals and `bot/risk_lock.py`, the market regime when `state/regime/today.json` exists, and the price levels to watch. Writes `state/premarket/latest.json` (its `home` block feeds the home page panel in `vault-kit/home/`, integrated by claude-3), `Pre-Market/Briefing YYYY-MM-DD.md` and `Pre-Market/00 - Pre-Market Briefing.md`, and opens one GitHub Issue with the levels, assigned to the repository owner (yesterday's is closed). `python -m bot.premarket run [--offline] [--date YYYY-MM-DD] | show`.

- [ ] `auto: premarket` No order, strategy, stop or switch code in bot/premarket; the broker client is GET-only on an allowlist of market-data paths
- [ ] `auto: premarket` The workflow runs on weekdays before the open and sends the levels only to the repository owner; only the read-only market-data keys are used
- [ ] `auto: tests` `tests/test_premarket.py` passes: no bar from the briefing day is used, the trend and level rules, NY-time events, options maths, a stopped risk layer means no orders, a holiday sends no alert, no protected file changes, the home panel's view
- [ ] Every section says NO DATA with the reason when its data is missing; nothing is filled in by guess
- [ ] The game plan lists only strategies with the owner's approval; it never proposes a new one
- [ ] A new data source or host goes through the owner's grant (`python -m bot.reality approvals`) before the workflow uses it
- [ ] The alert holds public prices only: no account, position size or personal detail
## 33. Trading desk: six roles, one queue (owner request, 14 Dec 2026)

`tools/tradedesk` ([[00 - Trading Desk]]): the system organised as a six-role desk. Each role has one job, writes only its own outbox (`state/desk/outbox/<role>.jsonl`, hash-chained, append-only) and hands work on as tickets; the desk queue is the merge of the six outboxes, so no two roles ever write the same file. The roles run the code that already exists (and the pieces other threads are building); they do not copy it.

| Role | Job | Held by | Runs | Opens | Never |
| Researcher | Finds and writes up strategy ideas | claude-1 | loop catalogue, hunt, FB70 | IDEA → Quant | tests or tunes; marks alive |
| Quant | Exact rules and backtests through the evidence pipeline | claude-3 | loop pipeline and cycle, tools/evidence | RISK_REVIEW → Risk (only after Claude 3's `signoff`) | chooses on validation or holdout years; promotes |
| Risk manager | Locked limits, kill switch, risk officer, scorecard; vetoes | workflow | bot/risk_lock, killswitch, cro_gate, the scorecard when merged | AUDIT → Auditor; VETO on any ticket | loosens, raises or deletes a limit; clears a stop |
| Trader | Executes only approved strategies on paper | workflow (the bots' own runs) | bot/live.py, bot/daytrade_live.py, strategy_config, approvals | TRADE_REVIEW → Analyst | places an order outside the bots; runs anything unapproved; real money |
| Analyst | Reviews every trade, finds mistakes, proposes rule changes | claude-2 | firm review, autopsy, trade review, learning journal | RULE_CHANGE → Researcher | changes a rule; edits a record; approves a lesson |
| Auditor | Checks results and code before anything merges | workflow (recompute) or a reviewer | check_done, loop memory and evidence registry (read), firm auditors | APPROVAL → Oliver | audits its own work; calls a same-model review independent; approves |

The strategy path is Researcher → Quant → Risk → Auditor → Oliver. Oliver answers outside the queue: a PROMOTE_STRATEGY_TO_PAPER grant in the approvals registry with his own words, then `python -m bot.strategy_config set` (section 13). The Trader then checks every day that each active strategy carries its approval and activation record and that both accounts are paper.

**How independent is the Auditor?** The scheduled Auditor is deterministic code that re-reads the loop's memory and the evidence registry, checks the ticket's numbers against the record, the protocol registered before its result and the bar, and verifies every hash chain: independent of the Quant's code path, not of the data or of whoever wrote both (label `recompute`). A Claude session in the role is a same-model review (label `same-model`), never called independent. Only a different model or a person (`different-model`, `human`) is independent. The queue refuses an auditor verdict without its label and an auditor who worked on the ticket's chain.

`python -m tools.tradedesk status | step [ROLE|all] | verify | view | roles | act ROLE KIND --actor NAME ... | signoff IDEA --actor claude-3`. Scheduled weekdays 05:00 UTC (Actions -> *Trading desk*), before the research loop, so the loop dashboard's *Trading desk* card is fresh each morning.

- [ ] `auto: tradedesk` No order, broker, strategy-switch, halt, off-switch or approval-grant code in tools/tradedesk
- [ ] `auto: tradedesk` Six roles, each with one job, one outbox and a never-list
- [ ] `auto: tradedesk` The desk queue verifies: each outbox holds only its own role's events, chains intact, and replaying the queue passes every gate (routes, assignee only, closed tickets closed, AUDIT after a risk pass, APPROVAL after an auditor pass with Claude 3's sign-off, auditor independence)
- [ ] `auto: tradedesk` Every ticket to Oliver carries Claude 3's sign-off and an Auditor pass
- [ ] `auto: tests` `tests/test_tradedesk.py` passes
- [ ] A session acting in a role uses `act` / `signoff` under its own actor name and writes only that role's outbox; it never edits an outbox by hand
- [ ] The desk view (`Desk/`, `state/desk/status.json`) is generated, never hand-edited; with no data every panel shows a dash or a short message
- [ ] The vault's coordination queue (`Company/_coordination`, claude-3's) stays the channel between chats; the desk queue is the repository lane for the six roles, and anything a chat needs to know goes there with `coord.py send`
## 34. Strategy version gate (owner request, 14 Dec 2026)

`tools/gate` ([[Version History]]): every strategy has numbered versions (`name@vN`, the same keys as `state/strategy_config.json`), each frozen in `state/gate/versions.jsonl` (hash chain) with its rules, parameters, universe, data period, evidence results and the recipe for its daily track; the spec hash is checked on every read. A version moves: evidence pipeline pass → **gate** → **shadow** → the owner's **approval list** → promoted. The gate (`gate.py`) compares the candidate with the version live on paper for the same bot on the same out-of-sample days (2021-01-01 to 2025-11-28), after costs: Sharpe over cash at least 0.10 higher, the 95% bootstrap interval of the difference above zero, still ahead at double costs, total return not lower, holdout not worse, drawdown inside the bot's limit; plus the candidate's own pipeline pass, the overfitting audit passed (`tools/loop/overfit.py`) and its trials counted. When nothing is live the incumbent is the bot's cash / no-trade policy (`cash-policy-<bot>@v0`). Then the candidate runs in shadow beside the live version (long-term 63 market days, day trader 20 sessions): signals and returns logged every day, nothing traded. A passed shadow is filed on the owner's approval list (`bot/approval_list.py`); only his approval there promotes it, through `bot.strategy_config.activate`. Any version that was live can be restored in one command ([[A new strategy version must beat the live one on the same days after costs]]). Scheduled weekdays 05:00 UTC (Actions -> *Version gate*). `python -m tools.gate seed | daily | show [STRATEGY] | gate KEY | shadow start KEY | shadow run | sync | promote KEY SA-... | reject KEY --why | rollback BOT KEY --why | note | verify`.

- [ ] `auto: gate` No order, broker, stop or off-switch code in tools/gate; the only switch it calls is `bot.strategy_config.activate`
- [ ] `auto: gate` The version log's chain is intact and every version's spec matches its hash (frozen specs are never edited; a new rule or parameter is a new version)
- [ ] `auto: gate` Every promotion names the owner's approval on the approval list, and names a version its bot can actually run (anything else waits as "approved, needs engineering" for Claude 3 and the Auditor)
- [ ] `auto: tests` `tests/test_gate.py` passes: better version passes, worse fails, double costs and a short track fail, a missing audit fails closed, cash policy as incumbent, shadow logs only days after its start, refused or rejected proposals are logged, promotion and one-step rollback
- [ ] The gate is spent only on versions their own pipeline passed; one evaluation per candidate and live version (re-runs return the same record, so the holdout is not re-read)
- [ ] Every version that stops says why: the pipeline's reason, the gate's failed criteria, the shadow's checks or the owner's reason
- [ ] The live version changing during a shadow voids the shadow: the candidate goes through the gate again against the new one
## 35. Risk scorecard (owner request, 14 Dec 2026)

`tools/risk` ([[Risk Scorecard]]): the same five risk measures for every research-loop strategy (each family's latest version, re-run with its frozen parameters), both paper bots and the two accounts together. Volatility of log returns (daily and ×√252, rolling 60-day line); one-day VaR at 95% and 99% three ways (historical, parametric normal, Monte Carlo Student-t fitted to the track's fat tails, seeded); CVaR beyond each VaR the same three ways; max drawdown with peak, low, recovery date and time, and the current drawdown; beta against SPY from R = α + βRm + ε with alpha, its t and R², and a rolling 126-day beta. Each strategy's beta, CVaR 95% and drawdown on its latest window are flagged when they leave the backtest range (the 5th-95th percentile of the same measure on every same-length window of the backtest; "beyond extremes" when outside anything the backtest saw). Outputs: `state/risk/scorecard.json`, the note [[Risk Scorecard]] (portfolio table and every card), a *Risk* card on each strategy page in `Company/Learning/Strategies/` (written by `bot.learn`), and the *Risk scorecard* card on the loop dashboard. `python -m tools.risk run | show | verify`; GitHub: Actions -> *Risk scorecard*, weekdays 21:50 UTC (owner's decision, 14 Dec 2026) and by hand.

- [ ] `auto: risk` No order, broker, limit, stop or switch code in tools/risk; the locked limits are read only through `bot.risk_lock` and are unchanged by a run
- [ ] `auto: risk` The scorecard covers both bots, the combined accounts and every loop family; every entity has the five measures, VaR and CVaR three ways, and the three flags
- [ ] `auto: tests` `tests/test_risk_scorecard.py` passes: the measures against hand-worked and textbook values, gap days paired with the market's move over the same span, the flags, missing data shown as a dash
- [ ] A live record under 15 days is measured, not judged; under 60 days every flag says low confidence
- [ ] Fund payouts the paper broker never credits are added back from their ex-date (L-003), so a payout is not measured as a loss
- [ ] The Dec 2025 onward replay is read for measurement only: nothing selects, tunes or changes a rule, and no limit moves because of a flag (only the owner sets limits)
## 36. Learning from the bots' own paper trades (owner request, 14 Dec 2026)

`tools/tradelearn` ([[00 - Trade Lessons]]): every paper trade is recorded in full in the hash-chained `state/tradelearn/trades.jsonl` (signal, reason, entry, exit, size, slippage against the research cost model, the market regime at entry, the outcome, rule checks, entry-time features, and what the bots did not store), built from the learning journal that the bots' close job fills. Shadow entries and replayed skipped candidates are separate classes, never mixed with fills. Every Saturday (Actions -> *Trade lessons*) the week's wins and losses are analysed: what winners and losers had in common, rule breaks, slippage problems and regime effects (permutation tests, Holm across every test, no verdict under 20 trades). A finding becomes a PROPOSED rule change in `state/tradelearn/proposals.jsonl` with forward-only acceptance criteria, then goes through the experiment memory and ledger, the evidence pipeline (`tools.evidence`) on trades entered after the proposal, the overfitting audit (`tools.loop.overfit`) and the version gate (`tools.gate`). A stage that cannot run is PENDING, never a pass. The weekly note goes in `Trade Lessons/`; the open proposals are on the research loop dashboard. `python -m tools.tradelearn record | weekly [--week YYYY-Www] | gates | status | verify`.

- [ ] `auto: tradelearn` No order, broker, strategy-switch, stop or off-switch code in tools/tradelearn
- [ ] `auto: tradelearn` Both hash chains intact; corrections are amendments; every record has every field (missing data named, never filled in)
- [ ] `auto: tradelearn` Every proposal has forward-only acceptance criteria written before any stage; none counts as passed unless all four stages passed
- [ ] `auto: tests` `tests/test_tradelearn.py` passes
- [ ] Only entry-time features become proposals; outcome-only patterns are reported apart; rule breaks go to section 4 as bugs
- [ ] Data from Dec 2025 on follows the owner's rule: replay and learn, no new rules; a proposal is tested only on later trades
- [ ] A proposal that passes every stage is a candidate for Claude 3's and the Auditor's review and the owner's approval (sections 3 and 13); nothing changes live behaviour
## 37. Market regimes (owner request, 14 Dec 2026)

`tools/regime` ([[Market Regimes]]): today's market regime and its history in plain words (*calm uptrend*, *sideways*, *volatile*, *crash*). Six daily features (S&P 500 one-month return and volatility, trend vs the 200-day average, sector breadth, HYG minus IEF as the credit-spread proxy, VIX over VIX3M), K-Means and a Gaussian hidden Markov model written in numpy, re-fitted on the first trading day of every quarter on earlier days only, a fit never redone (`state/regime/fits.json`). The HMM's word is its filtered probability (no later data). One label source for every tool: `from tools import regime; regime.today() | regime.history(method) | regime.label_on(day)` (standard library; `state/regime/labels.csv`, `today.json`). The study (`study.py`) tests strategies by regime and switching vs always-on, rules fixed on 2010-2020, judged on 2021 to Nov 2025 after costs, each switching portfolio once through the evidence harness. Scheduled weekdays 22:30 UTC (Actions -> *Market regime*). `python -m tools.regime today | study [--register] | note | status | verify`.

- [ ] `auto: regime` No order, broker, strategy-switch, stop or off-switch code in tools/regime
- [ ] `auto: regime` Every fit used only days before its refit date; every label comes from a fit made on or before its day
- [ ] `auto: regime` today.json says it is a description, not a trading signal; no bot reads it to trade
- [ ] `auto: tests` `tests/test_regime.py` passes: features and HMM filter unchanged when later data is removed, planted regimes recovered, naming rule, switch costs, label of the previous close
- [ ] Any regime-based switching or sizing is a strategy change: version gate, Claude 3 and the Auditor, then the owner's written approval (section 13); the ledger gets dead or testing, never alive
- [ ] The switching study is evaluated once; a new switching rule is a new trial family, written down before it runs
## 38. Pairs trading (owner request, 14 Dec 2026)

`tools/pairs` ([[Pairs Trading]]): daily pairs trading on same-industry pairs chosen by economic logic before any price was fetched (`universe.py`, 35 pairs). Engle-Granger and Johansen cointegration on the build period only (to 2020-12-31; `coint.py`, standard library, equal to statsmodels to 8 decimals), hedge ratio by rolling least squares or a Kalman filter (`hedge.py`), z-score entries at +-k, exit at 0, stops, a quarterly re-test that retires pairs (`screen.py`), costs and short borrow from the shared long/short model (`costs.py` -> `tools/statarb/costs.py`), Alpaca's shortable list (`data/pairs/shorting.json`, read-only GET), and the evidence pipeline (`study.py`: walk-forward to 2020 only, `tools.evidence.run` once per protocol, holdout register, loop memory, ledger). Data: `data/pairs/prices.csv` (Actions -> *Pairs research data*). `python -m tools.pairs run | status | screen`.

- [ ] `auto: pairs` No order code in tools/pairs; the only broker call is the read-only asset list through `bot/reality/brokers.py`
- [ ] `auto: pairs` Every protocol in family `pairs:cointegration` declares trials = every candidate pair x every grid point, and has exactly one result
- [ ] `auto: tests` `tests/test_pairs.py` passes: tests equal statsmodels', no look-ahead in signals or the book, costs and borrow charged, unshortable legs blocked, retirement
- [ ] Pairs are chosen by economic logic before their prices are seen; adding a pair later means a new protocol and more trials
- [ ] Cointegration that chooses pairs uses the build period only; the re-test uses only data up to its own day
- [ ] A surviving book is only a candidate: short selling needs the owner to change a locked limit, and no strategy merges without Claude 3's and the Auditor's review
## 39. Event-driven backtests and event studies (owner request, 14 Dec 2026)

`tools/eventlab` ([[00 - Event Lab]]): the event-driven backtester and the event-study tool. Events run in time order (market data at the 09:30 open print and the 16:00 close print, fills, the strategy's decision, signals, orders); the strategy sees only a guarded View that raises `LookAheadError` for anything not yet known; an order fills only at a price printed after it was sent (opening and closing auction prices for MOO/MOC, continuous fills for limits and stops); costs are deterministic and listed with every result (auction slippage, half-spread, slippage, square-root impact and a participation cap when volume is known, the SEC fee and FINRA TAF by trade date, short borrow). `audit.lookahead()` re-runs on data cut at sample days and demands the same decisions. `study.run()` gives AR, CAR, AAR, CAAR and the cross-sectional t, Patell, BMP, Kolari-Pynnonen, Corrado rank and generalised sign tests; the index-rebalancing and merger-arbitrage research use it. `engine.evidence_inputs()` hands a track to `tools.evidence`; `adapter.compare()` re-runs a research-loop strategy with realistic fills. `python -m tools.eventlab selftest | calibrate | demo | compare STRATEGY | study EVENTS.csv PRICES.csv`.

- [ ] `auto: eventlab` No order, broker, strategy-switch, stop or off-switch code in tools/eventlab
- [ ] `auto: eventlab` The self-test passes: the engine runs, an honest strategy passes the look-ahead audit, the event study keeps its events
- [ ] `auto: eventlab` The leak tests exist and pass: every deliberate attempt to use future data fails (tests/test_eventlab.py, TestLeaksMustFail)
- [ ] `auto: eventlab` The default limits are the accounts' (bot.risk_lock); a run that shorts or levers says account_compliant: False
- [ ] `auto: tests` `tests/test_eventlab.py` passes: fills, fees by date, limits, the kill-switch report, the audit, the event study's size under the null and its power
- [ ] A strategy is given to the audit as a factory that takes its data only from its arguments and the View
- [ ] Every cost that is an assumption is named as one; measured fills are preferred to estimates (state/costs.json)
- [ ] An event study names its event-date source and timing (before the open, during, after the close) and reports exclusions, clustering and contamination
- [ ] A backtest or study here is research: a result becomes a trading rule only through the ledger, the evidence pipeline, Claude 3's and the Auditor's review and the owner's grant
## 40. Statistical arbitrage across stocks (owner request, 14 Dec 2026)

`tools/statarb` ([[Statistical Arbitrage]]): Oliver's extension of pairs trading to many stocks, coded from Avellaneda and Lee (2010). Data `data/statarb/`: the point-in-time S&P 500 membership since 2006 (fja05680/sp500, MIT) and daily closes and monthly dollar volume of every member Yahoo still serves (Actions -> *Stat arb data*; the missing member-days are counted and stated). Residual returns after SPY and a statistically assigned sector SPDR (`etf`) or 15 eigenportfolios (`pca`), an Ornstein-Uhlenbeck fit, the s-score rules, a book hedged market- and sector-neutral with SPY and the SPDRs, costs from `tools/statarb/costs.py` (spread tiers, square-root impact, borrow; shared with the pairs research). One registered run through `tools.evidence` with the loop's walk-forward and windows; capacity, half-life, turnover and beta reported. The book needs short selling, which the paper accounts' locked limits forbid, so it is research only. `python -m tools.statarb run | note | status | verify`.

- [ ] `auto: statarb` No order, broker, strategy-switch, stop or off-switch code in tools/statarb
- [ ] `auto: statarb` The result names a registered protocol with one recorded result; the ledger entry is dead or testing, never alive
- [ ] `auto: statarb` The membership file is well formed and the survivorship gap is stated in the result and the note
- [ ] `auto: tests` `tests/test_statarb.py` passes: no look-ahead in the scores, the OU fit recovers a known half-life, a random walk does not pay after costs, the book's beta is near zero
- [ ] Numbers in the note come from `state/statarb/result.json`; a rerun is a new protocol
- [ ] Nothing selected on Dec 2025 onward (replay only); nothing promoted without Claude 3, the Auditor and the owner
## 41. Index rebalancing research (owner request, 14 Dec 2026)

`tools/indexrebal` ([[Index Rebalancing]]): S&P 500 additions and deletions, scheduled rebalances (S&P quarterly, Russell reconstitution) and month-end flows. Events come from Wikipedia's S&P 500 change table (CC BY-SA, pinned revision, announcement dates from the cited S&P releases); prices from Yahoo in GitHub Actions only, kept in the Actions cache, never committed (Actions -> *Index rebalancing research*, stage in `state/indexrebal/ci_stage.txt`: fetch | check | final | done). Event studies use the event lab (`tools/eventlab/study.py`); the four rules run through the research loop's pipeline functions (`evidence_run.py`) and log to `state/indexrebal/experiments.jsonl`; ledger verdicts are proposals in `state/indexrebal/ledger_proposals.json` for the ledger's owner. `python -m tools.indexrebal build | ci`.

- [ ] `auto: tests` `tests/test_indexrebal.py` passes: the parser on a fixture, the published Russell and quarterly dates, a reused ticker refused by the name check, the event track's gain and costs, no look-ahead in the ETF rules, no order or broker code, prices never committed
- [ ] Rules and grids fixed in code before any result; each registered and evaluated once; the descriptive event studies after
- [ ] Free and legal sources only: Wikipedia (with attribution) and public releases; S&P and FTSE Russell membership files are licensed and not used
- [ ] Survivorship and ticker reuse stated with the counts refused; every number in the note comes from `state/indexrebal/`
- [ ] Nothing is promoted: the ledger gets dead or testing through its owner, never alive
## 42. The owner's 19-task backlog (owner request, 14 Dec 2026)

`tools/backlog` ([[00 - Backlog]]): bookkeeping for the owner's 19 tasks of 14 Dec 2026, one ticket each, in his order (locked risk rules first, capital structure feasibility last). The tickets live in the hash-chained, append-only `state/backlog/tickets.jsonl`, written only by the backlog thread (actor `backlog-thread`). A ticket is filed only after the one before it, starts only after the one before it reported unless the start records why (tickets 1 to 15 ran in parallel because the prompts arrived before the ordering message), and its REPORT must hold what was built, the test results, the decisions made without asking, and whether any strategy passed the evidence pipeline. `notes` writes `Backlog/00 - Backlog.md`, one note per finished ticket in `Backlog/Reports/`, and the hand-off for the coordination queue (`Backlog/Coordination hand-off.md`, `state/backlog/coord_handoff.json`): coord.py belongs to Claude 3 and accepts only claude-1/2/3 and the oversight roles, so the backlog thread never posts there or edits it. Nothing here builds a task, trades, or changes a strategy, a limit, a stop or a switch. `python -m tools.backlog status | verify | notes | post KIND TICKET --data FILE`.

- [ ] `auto: backlog` The ledger's chain is intact, it has one writer, and the tickets are filed in the owner's order
- [ ] `auto: backlog` Every finished ticket has its report note
- [ ] `auto: tests` `tests/test_backlog.py` passes: order, honest out-of-order starts, required report fields, tampering, secrets, notes
- [ ] A report states the evidence result plainly; a ticket that tested no strategy says so
- [ ] A ticket is MERGED only when its pull request is merged on GitHub; corrections are AMEND events
## 43. Tail-risk portfolio construction (owner request, 14 Dec 2026)

`tools/tailrisk` ([[Tail-Risk Portfolio]]): minimum-CVaR weights (Rockafellar-Uryasev linear programme, CVXPY) against mean-variance on the research loop's multi-asset ETFs, long only, fully invested, each ETF inside the locked cap (`bot.risk_lock`). Monthly walk-forward: weights from the past 756 days only, judged on the month after, with the loop's costs; development, validation, holdout (looked at once per protocol, logged before the numbers exist) and replay shown apart. Both efficient frontiers are drawn in CVaR and volatility space. The weights go to the research-loop dashboard as a **proposal**: a live change needs a strategy version through the version gate, Claude 3's and the Auditor's review and the owner's approval on the approval list. Needs `pip install cvxpy`. `python -m tools.tailrisk run | status | verify`. (Section number chosen to avoid the open PRs' 30-31; renumber at merge.)

- [ ] `auto: tailrisk` Protocol TRP-1 is registered unchanged and the log's chain is intact; every run logged its holdout look first
- [ ] `auto: tailrisk` No order, broker, strategy-switch, approval-filing, stop or off-switch code; the proposal says no live change is possible
- [ ] `auto: tailrisk` Every proposed portfolio is inside the locked limits
- [ ] `auto: tests` `tests/test_tailrisk.py` passes: the LP optimum equals the empirical CVaR, long only and capped, no look-ahead, costs charged, a changed protocol refused
- [ ] A changed choice (assets, window, level, costs) is a new protocol id, never an edit; the holdout is a fresh test only on the first look
- [ ] The note says plainly which strategies were included and why, and never presents a rejected strategy as a survivor
## 44. Merger arbitrage (owner request, 14 Dec 2026)

`tools/mergerarb` ([[Merger Arbitrage]]): a dataset of announced US deals built from SEC filings only (merger proxies, information statements and tender-offer statements in EDGAR's indexes 2008-2025: cash or stock terms, deal price, expected close, announcement, outcome completed / broken / renegotiated), the exact rules for which deals qualify and how much each may hold (`rules.py`), a daily simulator (`sim.py`), and one evaluation of the rules through the research loop's evidence pipeline (`evaluate.py`). SEC and Alpaca are reached only from GitHub (Actions -> *Merger arbitrage data*, stage named in `data/mergerarb/STAGE`); Alpaca's bars stay in the Actions cache. `python -m tools.mergerarb sec | prices | evaluate | status | verify`.

- [ ] `auto: mergerarb` No order, broker-write, strategy-switch, stop or off-switch code in tools/mergerarb; limits read only through `bot.risk_lock`
- [ ] `auto: mergerarb` No price series committed under `data/mergerarb` (only derived spreads, returns and counts)
- [ ] `auto: tests` `tests/test_mergerarb.py` passes: parsing, outcomes, no look-ahead, the outcome label unused by the rules, a break capped near 1% of equity, the 100% limit
- [ ] Deals enter on their first deal filing, whatever happened later; the symbol comes from the filing text or Alpaca's asset names, never from today's ticker list (it would select on the outcome)
- [ ] Every grid point is a counted trial; the rule is chosen by walk-forward to 2020 only; Dec 2025 onward is reported only
- [ ] A short sale (the hedged stock-deal variant) is research only: both accounts are long only
- [ ] Nothing is promoted; the ledger gets dead or testing
## 45. Implied volatility surface and volatility premium (owner request, ticket 16, 14 Dec 2026)

`tools/volsurface` ([[00 - Vol Surface]], [[Volatility Premium Findings]]). **Part A** builds the SPY and QQQ implied volatility surfaces every weekday after the close (Actions -> *Vol surface*, 21:30 UTC): option chains from the free Alpaca indicative feed through a GET-only, path-allowlisted client (`chain.py`, the read-only `APCA_DT_*` keys), forward and discount per expiry from put-call parity, out-of-the-money mid prices inverted with Black-Scholes by Newton-Raphson inside a bracket with bisection fallback (`bs.py`), bad quotes dropped and counted, a grid on moneyness and tenor (never extrapolated), the 3D surface, skew and term-structure charts and a drag-to-rotate page. The same run reads each paper account's options level (only the options fields are kept). **Part B** measures the VIX against the next 30 days' realised S&P 500 vol since 1990, crash-tests selling defined-risk put spreads (modelled prices) first, and runs one registered evaluation (family `volpremium`). Findings only: no options strategy is built from it without the owner. `python -m tools.volsurface surface | demo | levels | premium | note | verify`.

- [ ] `auto: volsurface` No order, broker write, strategy-switch, stop or off-switch code; the client is GET-only on an allowlist and never reads the live host
- [ ] `auto: volsurface` Committed files hold derived numbers only (implied vols, forwards); no bid, ask or trade from the feed; the account file holds only options fields
- [ ] `auto: volsurface` The premium result is its registered protocol's one result; nothing is a candidate while the overfitting audit is absent
- [ ] `auto: tests` `tests/test_volsurface.py` passes: inversion round trip, bad-quote checks, a known smile recovered, parity forward, no extrapolation, read-only client, the spread loss capped at 1%
- [ ] Option prices in Part B are labelled as modelled wherever they appear; paid data is proposed with its cost, never bought
- [ ] Options stay out of both bots: turning on or raising an options level is an account change only the owner makes
## 46. Quant foundations (owner request, 14 Dec 2026)

The free eBook *Quantitative Finance From Scratch* (QuantFinanceToGo) used as a foundations checklist. `tools/evidence/foundations.py` holds the book's formulas once (returns, compounding, present value, square-root-of-time, volatility, Sharpe over cash, volatility drag, correlation, diversification, frontier, beta/CAPM, Kelly, seeded Monte Carlo, kurtosis, normal vs historical VaR/ES, confidence intervals with Student-t, t tests, regression, half-life, best-of-m Sharpe, costs). `tools/evidence/errorbars.py` adds the "could this be luck?" layer to every evaluation (bootstrap 95% ranges on Sharpe, CAGR and mean return; autocorrelation, Ljung-Box, Lo's Sharpe, variance ratio; volatility drag), reported only, never a pass criterion. `tools/evidence/kelly.py` is Kelly research, a recommendation only: capped at the locked limits, never used to size an order; a sizing change goes through the version gate and the owner's approval list. `tools/pricing/` has bonds, duration, forwards, the yield-curve shape and the binomial tree (`options.price` is the implied-volatility surface's cross-check). Every evaluation now carries a yield-curve-shape regime table. `python -m tools.loop foundations` rebuilds `state/loop/foundations.json`, [[Quant Foundations]] and the dashboard card; `python -m tools.evidence audit-foundations` reprints the before-and-after numbers of the 14 Dec fixes. The study library is in the vault: `Learning/Quant Foundations/`.

- [ ] `auto: quant` Nothing in the foundations, error-bar, Kelly or pricing modules places an order or writes a limit; Kelly's recommendation never exceeds `bot.risk_lock.LIMITS`
- [ ] `auto: quant` `state/loop/foundations.json` exists and lists core@v1, SPY and every tested loop family
- [ ] `auto: tests` `tests/test_quant_foundations.py` passes: each chapter's worked example, the fixes, seeded simulations, the tree converging to Black-Scholes
- [ ] Say what Kelly was computed on (no strategy has survived the pipeline: core@v1 and the tested back-tests, for study)
- [ ] A formula fix that changes recorded numbers is reported with before-and-after values; registries stay append-only
## 47. Candlestick patterns and machine learning (owner request, ticket 17, 14 Dec 2026)

`tools/candles` ([[Candlestick Patterns]]): can machine learning recognise candlestick patterns, and does recognising them predict anything? Candles as numbers (wick and body shares of the day's range, size against the last 20 days, three candles stacked; the `full` set adds each price's place in the 3-day range and the trend before), 17 rule-based patterns with thresholds frozen in `tools/candles/PREREG.md`, multinomial logistic regression and a 64-unit neural network in numpy trained on candles to 2020 and scored on unseen candles 2021 to Nov 2025 (accuracy, balanced accuracy, confusion matrix). The real test: entry next open, exit close 1/5/20 days later, against the same ETF's average over the same calendar year and `tools.regime` label, 20 bp a round trip (40 bp double), random-date and Newey-West p values, Holm over 102 trading trials declared on the evidence registry; choose on 2010-2020, confirm 2021-2022, holdout 2023 to 28 Nov 2025 looked at once, replay after. `python -m tools.candles run | status | note | verify`.

- [ ] `auto: candles` No order, broker, ledger-file, strategy-switch, kill-switch or off-switch code in tools/candles
- [ ] `auto: candles` The results recompute: 102 trials, Holm p values, every pass/fail decision and the verdict
- [ ] `auto: candles` The holdout was looked at once per version (`state/learn/holdout.jsonl`); the ledger proposal is never *alive*
- [ ] `auto: tests` `tests/test_candles.py` passes: no look-ahead in the encoding or labels, entry at the next open, a planted edge found and random events mostly not, costs charged, fail closed without regime labels, one holdout look per version
- [ ] Recognition accuracy is reported as recognition only; only a pattern that passes every window and the overfitting audit goes to the strategy library
- [ ] The ledger verdict is proposed for claude-1, not written by this tool

---

See also: [[CLAUDE]] · [[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[17 - Day Trader Research]]

## 48. Learning lab (owner request, 22 Dec 2026)

`bot/lab` ([[Learning Lab]]). Oliver, 22 Dec 2026: "the whole point is to have them tradin gi dont care if they lose money or take risks the biggest thing is having them learn". Many small paper trades, kept apart from the long-term bot, the SPY/QQQ rule and the theme baskets. **Day book** (`day.py`, inside the day trader's session): up to 9 entries on a normal day and never more than 12, in 30 large stocks, $50 of planned risk each, flat at 15:55. **Swing book** (`swing.py`, after the baskets' run): up to three $1,000 buys a day in names the baskets hold, sold within three sessions. Every idea uses the same stop, target and size, and one is a coin flip, so only the choice of trade is tested.

Each trade stores why it was made, what was expected and the conditions, before the order; the result comes from the broker's fills. After the close `learn.py` compares every idea with the coin flip: a lesson changes the size or number of that idea's next trades, or mostly skips a condition, and is dropped when later trades stop supporting it. No idea is switched off, because it would stop teaching. About two false lessons a quarter come from luck alone, and small edges stay hidden (figures in `learn.py`).

It overrides the 14 Dec 2026 tests-first rule for these paper trades only, by the owner's exceptions OX-0002 and OX-0003 (`bot/approval_list.py`), which are in force only while `approved` holds his own words. All limits, stops and guards of section 30 apply to the day book as to any order. The lab adds its own: it opens nothing once the day's loss plus open risk reaches $1,200. The runaway check in `tools/fb46/cro.py` (six trades a day) reads the day trader's own ledger, which these trades are not in, so the cap of 12 is the lab's guard against a fault. **To switch it off:** empty `approved` in both entries, and `python -m bot.strategy_config set day-trader paper --active orb-pair@v1 --shadow skill-pack@v1 --why "..." --approval "..."`.

- [ ] `auto: tests` `tests/test_lab.py` passes: a full synthetic day through the real guard and risk officer, nothing sent without his words, no look-ahead, the baskets' shares untouched, the rehearsal cannot reach an account
- [ ] `python -m bot.lab verify`: the three hash chains hold; records are never edited
- [ ] An idea is never added, changed or dropped after looking at the lab's results without a new name, so its record stays honest
- [ ] An idea with 100 or more trades that still beats the coin flip goes to the evidence pipeline (sections 2 and 29); the lab's record alone changes no other bot and never counts towards real money

