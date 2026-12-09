# Quant Firm Stage 1 cross-check for QuantConnect's free cloud backtest (paste into a new Python project there).
# Rule E1-momentum from family QF-EQ-1, on QuantConnect's survivorship-free US equity data: each month take the
# 500 largest US stocks by market cap (a stand-in for the S&P 500 that includes companies that later vanished),
# hold the 50 with the best 12-1 month return, equal weight. Backtest only: no live trading, no brokerage link.
# Compare its result with 'Quant Firm/05 - Stock Research.md': a big gap means the free Alpaca data flattered E1.
from AlgorithmImports import *


class QuantFirmMomentumCrossCheck(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2017, 1, 1)
        self.set_cash(100000)
        self.universe_settings.resolution = Resolution.DAILY
        self._spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.set_benchmark(self._spy)
        self._month = -1
        self._picks = []
        self.add_universe(self._select)
        self.schedule.on(self.date_rules.month_end(self._spy),
                         self.time_rules.before_market_close(self._spy, 10), self._rebalance)

    def _select(self, fundamental):
        if self.time.month == self._month:
            return Universe.UNCHANGED
        self._month = self.time.month
        big = [f for f in fundamental if f.has_fundamental_data and f.price > 5 and f.market_cap > 0]
        top = sorted(big, key=lambda f: f.market_cap, reverse=True)[:500]
        syms = [f.symbol for f in top]
        hist = self.history(syms, 260, Resolution.DAILY)
        if hist.empty:
            return Universe.UNCHANGED
        close = hist["close"].unstack(level=0)
        mom = {}
        for s in syms:
            if s in close.columns:
                c = close[s].dropna()
                if len(c) >= 252:
                    mom[s] = c.iloc[-21] / c.iloc[-252] - 1
        self._picks = [s for s, _ in sorted(mom.items(), key=lambda kv: -kv[1])[:50]]
        return self._picks

    def _rebalance(self):
        if not self._picks:
            return
        w = 1.0 / len(self._picks)
        targets = [PortfolioTarget(s, w) for s in self._picks]
        self.set_holdings(targets, liquidate_existing_holdings=True)
