# state/evidence — the evidence registry

`registry.jsonl` (created by the first registration) is the pre-registration record of every strategy test that goes
through `tools/evidence`. One line per record, hash-chained: each line carries the previous line's hash, so a line
edited or removed later breaks the chain. Research only. Nothing here trades or changes what a bot trades.

Built 8 Dec 2026. No real strategy has been tested through it yet: on that day the registry did not exist and the
repository-wide trial count read by `python -m tools.evidence trials` was 287.

## The order of work

1. Write the protocol and register it: `EV.register(spec)` (`from tools import evidence as EV`).
2. Commit the registry. Git is the outside witness: a hash chain cannot see a file rewritten from its first line.
3. Run the test once: `EV.run(protocol_id, strategy_returns, benchmark_returns, costs=...)`. It checks the data files
   still have their registered sha256, evaluates, and appends the result. A second result for the same protocol is
   refused: a rerun is a new protocol that says what it amends.
4. `python -m tools.evidence verify` recomputes the chain and names the first broken record (exit code 1 if any).

## A protocol

| field | what it states |
|---|---|
| `hypothesis` | the claim, in a sentence |
| `bot` | `day-trader` or `long-term`: selects the worst-fall limit (8% kill switch at live size, or the 25% halt) |
| `benchmark` | what the strategy is compared with |
| `metric` | what is measured |
| `criteria` | `EV.default_criteria(bot)`; stricter is allowed, looser or unknown criteria are refused |
| `data` | the files the test reads; their sha256 is taken at registration |
| `cost_assumption` | the stated cost (cite `tools.evidence.bar.COSTS`) |
| `trial_family` | `{"name", "trials"}`: how many variants this protocol tries; the family's count is the sum so far |
| `known_biases` | at least one sentence, for example "universe chosen with hindsight" |
| `risk_review_facts` | optional at registration, required for a pass: `symbols`, `selection` (`"predefined"`) or `selected_through`, `allowed_universe`, `needs`, `declared_changes`, `actual_changes` |

The record also keeps the code commit (`git rev-parse HEAD`) and whether tracked files differed from it.

## The criteria (none of them is new)

| criterion | bar | where it comes from |
|---|---|---|
| `min_track_years` | 10 calendar years | S40 E1 (`tools/fb40_daytrade.py`) |
| `dsr_family_min` | 0.95 | S40 E2, at the family's trial count |
| `dsr_global_min` | 0.95 | S40 E2, at the repository-wide trial count (`tools.research_index` + this registry) |
| `min_track_record_confidence` | 0.95 | the same confidence, for the minimum track-record length |
| `sharpe_gain_vs_benchmark_min` | 0.10 | 39.0 criteria and the FB46 promotion rule |
| `sharpe_diff_ci_level` | 0.95 | FB46 promotion rule: the interval of the Sharpe difference excludes zero |
| `worst_fall_limit` | -25% long-term, -8% day trader | S40 E4 |
| `worst_year_limit` | -25% | S40 E5 |
| `sharpe_at_double_costs_above` | 0 | S40 E5 |
| `risk_review_must_pass` | every check | S40 E6 (`bot.learn.evaluate.risk_review`, at the family's trial count) |

The numbers are read from the existing code when `tools/evidence/bar.py` is imported; this table is a description.
Not judged: S40 E7 (prospective paper trades), and the probability of backtest overfitting (reported; the repository
has no threshold for it).

## The verdict

- `pass`: every criterion holds. A historical pass only: activation still needs E7 and the owner's approval.
- `rejected`: a risk limit was broken (worst fall, worst year), or the track is full length (the years the bar asks
  for, and at least its minimum track-record length) and a criterion that could be computed fails.
- `insufficient evidence`: a required input is missing (costs, the global trial count, the risk-review facts), the
  track is shorter than the years asked for or than its minimum track-record length, or a check of the risk review has
  nothing to work on (no days after the development period, a holdout under 60 days, a protocol that does not say how
  its variant was chosen). Never a pass, and never a disproof.

Both words mean no trade. They are kept apart because `rejected` feeds the list of disproven ideas: a few bad weeks,
or a test whose data stops in 2019, must not be filed there.

`existing_bar` repeats the verdict without the one criterion this engine adds to standard S40: the deflated Sharpe at
the repository-wide trial count (`dsr_global_min`). When `verdict` is `rejected` and `existing_bar.verdict` is `pass`,
that addition alone decided. The stricter verdict is the result until the owner decides which count the bar uses.

How hard the bar is (from `min_track_record_from`, a true Sharpe with normal returns; a 50% chance of clearing 0.95):

| True yearly Sharpe | 1 trial | 100 trials | 5,696 trials | 243,883 trials |
|---|---|---|---|---|
| 0.5 | 10.8 years | 69.8 years | 115.2 years | 155.1 years |
| 1.0 | 2.7 years | 17.5 years | 28.9 years | 38.8 years |
| 1.5 | 1.2 years | 7.8 years | 12.9 years | 17.3 years |

A backtest cannot validate a realistic edge once thousands of variants have been tried on the same history. A test
registered before it runs, with a small family, and forward paper results are the evidence that can.

## What `run` / `evaluate` return

`sample`, `strategy` and `benchmark` (total return, CAGR, volatility, Sharpe, its standard error, worst fall),
`excess` (return, CAGR and Sharpe differences, the block-bootstrap interval, the p value of the mean difference),
`probabilistic_sharpe`, `deflated_sharpe` (`family` and `global`, each with its trial count), `min_track_record`,
`calendar_years`, `walk_forward` (one segment per calendar year after the first), `split` (development to 2020-12-31,
validation to 2022-12-31, holdout after, purged and embargoed), `pbo` (when variants are supplied), `regimes`
(benchmark above or below its 200-day average, VIX, 10-year yield, four fixed windows), `cost_sensitivity` (0x, 1x, 2x,
3x the stated cost), `risk_review`, `criteria` (one row each: value, threshold, holds), `missing`, `verdict`, `reasons`,
`existing_bar` (`verdict`, `reasons`, `leaves_out`).

Inputs are dicts of ISO date to daily return. The strategy track is net of the stated cost; `costs` is that cost per day.

## Look-ahead

`EV.truncation_check(signal_fn, data, dates)` recomputes the signals on data cut at each date and compares them with
the full-data signals. Run it on the signal code before registering; it is not part of the verdict.
