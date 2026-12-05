"""Financial Brain 42.0: portfolio risk and crash protection agent (research only).

    python -m tools.risk42 ask "What happens if the S&P 500 drops 20%?" [--portfolio paper-longterm]
    python -m tools.risk42 report [--portfolio ...] [--out path.md] [--json state/risk42.json]
    python -m tools.risk42 check-trade --symbol QQQ --notional 20000 --portfolio paper-daytrade
    python -m tools.risk42 demo

It never places, changes or cancels an order, and never changes a bot's strategy. Prices come only from the
repo's own files (data/history.csv, data/universe.csv: Yahoo Finance daily closes, adjusted for splits and
dividends). Option prices are Black-Scholes model values from recorded VIX and T-bill levels plus labelled
assumptions: illustrations, never quotes.
"""
