# Quant Firm cross-check for QuantConnect's free cloud backtest (paste into a new Python project there).
# Rule C1-trend-riskparity from family QF-CUSTOM-1 (registered 2026-12-09 before any test). Backtest only: no live
# trading, no brokerage link. Compare with 'Quant Firm/05 - Stock Research.md' (the firm's own result on free data).
# Monthly, near the last close of the month: every asset with 12 months of history gets a weight proportional to
# 1 / its 63-day volatility (weights sum to 100%); an asset whose close is not above its 10-month average hands its
# weight to cash (BIL). Settings are textbook defaults and must not be tuned here: any change is a new family.
from AlgorithmImports import *

ASSETS = ["XLK", "XLV", "XLF", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU", "XLRE", "XLC", "IEF", "TLT", "GLD"]


class QuantFirmTrendRiskParity(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2017, 1, 1)
        self.set_cash(100000)
        self._spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self._bil = self.add_equity("BIL", Resolution.DAILY).symbol
        self._syms = [self.add_equity(t, Resolution.DAILY).symbol for t in ASSETS]
        self.set_benchmark(self._spy)
        self.set_warm_up(400, Resolution.DAILY)
        self.schedule.on(self.date_rules.month_end(self._spy),
                         self.time_rules.before_market_close(self._spy, 10), self._rebalance)

    def _rebalance(self):
        if self.is_warming_up:
            return
        hist = self.history(self._syms, 300, Resolution.DAILY)
        if hist.empty:
            return
        close = hist["close"].unstack(level=0)
        inv, trend = {}, {}
        for s in self._syms:
            if s not in close.columns:
                continue
            c = close[s].dropna()
            if len(c) < 252:
                continue
            r = c.pct_change().dropna().iloc[-63:]
            if len(r) < 63 or r.std() <= 0:
                continue
            inv[s] = 1.0 / r.std()
            month_ends = c.groupby([c.index.year, c.index.month]).last().iloc[-10:]
            trend[s] = c.iloc[-1] > month_ends.mean()
        tot = sum(inv.values())
        if tot <= 0:
            self.set_holdings([PortfolioTarget(self._bil, 1.0)], True)
            return
        targets, cash = [], 0.0
        for s, v in inv.items():
            w = v / tot
            if trend[s]:
                targets.append(PortfolioTarget(s, w))
            else:
                cash += w
        targets.append(PortfolioTarget(self._bil, cash))
        self.set_holdings(targets, True)
