# Where the GitHub strategies came from (provenance, read 9 Dec 2026)

Everything below was downloaded into a scratch folder outside the repo, read, and only then copied here. Nothing was
installed and no downloaded script was run as a program. The test `tests/test_gh_strategies.py` lifts only the two
indicator functions out of the je-suis-tm files (by parsing them, never importing the files; the fixture was made once, outside the repo, with pandas 2.2 because the scripts rely on chained assignment that pandas 3 ignores) to check that
`rules.py` reproduces them.

| Source | Commit | License | Copied here | sha256 of copied file |
|---|---|---|---|---|
| github.com/je-suis-tm/quant-trading `Parabolic SAR backtest.py` | 611b73f2c3f577ac5b28aaa19ac8c43d3236c7a5 | Apache-2.0 (`vendor/je-suis-tm/LICENSE`) | `vendor/je-suis-tm/parabolic_sar_backtest.py.txt` (unchanged, renamed; `.txt` so no tool imports or scans it as code) | e088853dfcc3b5181aaf44a6fd33f42b06f4e5cd44e81573fae454ca8f466e47 |
| github.com/je-suis-tm/quant-trading `Heikin-Ashi backtest.py` | same | Apache-2.0 | `vendor/je-suis-tm/heikin_ashi_backtest.py.txt` (unchanged, renamed) | bb50360b83a8c1c3256e2d1a162b1b375af4882d1d32934db32d8e64fcf76f66 |
| github.com/QuantConnect/Tutorials `04 Strategy Library/102 Option Expiration Week Effect` | 4a341890296f7e79e095508f06170c72ccaa629c | Apache-2.0 (`vendor/quantconnect/LICENSE`) | `vendor/quantconnect/option_expiration_week/` (pages 01-03, unchanged, renamed) | see `sha256sum` |
| same, `113 January Barometer` | same | Apache-2.0 | `vendor/quantconnect/january_barometer/` | |
| same, `58 VIX Predicts Stock Index Returns` | same | Apache-2.0 | `vendor/quantconnect/vix_predicts_returns/` | |
| same, `61 Lunar Cycle in Equity Market` | same | Apache-2.0 | `vendor/quantconnect/lunar_cycle/` | |
| github.com/handiko/RSI-2-Stock-Trading-Strategy notebook | 0466c03c2bedac1e0f5c0417330173837546a8bf | none stated | nothing (read only; rule already dead as H-029) | |
| github.com/kernc/backtesting.py README `SmaCross(10, 20)` | ca2e2611621e472542ba90f7243a1fa06a7d7108 | AGPL-3.0 | nothing (read only; MA crossover already dead as H-027) | |

Changes made by this repo: files renamed (spaces removed; the two scripts end in `.py.txt` so they cannot be imported by accident and their comment links are not mistaken for services the code reaches). Their content is unchanged. The rules were rewritten in
`rules.py`; the differences from the sources (long-only, next-open execution, SPY instead of OEF, computed moon phases
instead of a Dropbox file) are listed in `PREREG.md`.

Price data (Yahoo) is fetched by `.github/workflows/gh_strategies.yml`, the same route as `data/history.csv` and
H-051's prices. No licensed data set is committed.
