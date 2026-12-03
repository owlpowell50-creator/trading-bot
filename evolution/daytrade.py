"""
daytrade.py - the day-trading survival ecosystem (owner's request, 3 Dec 2026). Simulated money only: nothing here
touches a broker, keys or the network.

Thousands of simulated day-trading bots live and die on real 5-minute bars (2016 onwards). Each bot is one strategy
kernel from tools/daytrade_kernels.py (built in GitHub Actions: entry at the next bar's open, stops and targets inside
the bar or at the open when gapped through, flat by 15:55, 2 bp per round trip on ETFs and 4 bp on stocks) traded on
its own set of symbols, with its own leverage, kill switch and wash-sale habit.

Life    Every bot starts with $100,000 and dies when its equity falls below $25,000 (the pattern-day-trader minimum),
        when it is 50% below its peak, when its live-style kill switch trips (2% loss in a day or 8% below the peak;
        there is no human to reset it) or at a yearly census, where the bottom 10% by survival score are eliminated.
Births  At each census before the freeze, children of the top 20% fill the free places: same family, mutated
        parameters, symbols, leverage, kill switch or wash-sale habit. Nothing is born after the freeze.
Taxes   Every bot also keeps an after-tax shadow account. Day-trading gains are short-term (29%), netted per year;
        $3,000 of a net loss offsets salary and the rest carries forward. Wash-sale rule: a loss on a symbol that the
        bot trades again within 30 days (21 trading days) is disallowed and added to the next trade's cost, so a
        December loss washed in January moves into next year. Simplifications: the forward rule only, longs and
        shorts treated alike, no Section 475 trader election, tax paid once the January wash window has closed.
Genes   wash habit: none / december (after a loss in the last 21 sessions of a year, skip that symbol for 21 sessions
        so the loss counts this year) / always (skip it after every loss). Kill switch: none / pause (a 2% day loss
        skips the next 5 sessions) / live (2% day or 8% drawdown ends the bot, like the live day trader's halt).
Picks   evolution/ranking.py: every census picks each family's 10 best bots on data up to that day and holds them to
        the next census; the chained out-of-sample tracks are ranked by Sharpe (rule written before the results).
        The live day-trading strategies (exact replays) are shown beside them, flagged as chosen on this history.

  python -m evolution.daytrade [--population 22000] [--seed 7] [--npz out/daytrade_kernels.npz]
"""
from __future__ import annotations

import argparse
import json
import resource
import time
from datetime import date
from pathlib import Path

import numpy as np

from .engine import TAX_LT, TAX_OFFSET, TAX_ST, WASH_DAYS
from .metrics import bot_metrics, score_bots
from .ranking import RULE, family_tracks, rank, track_stats

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / "out" / "daytrade_kernels.npz"
OUT = ROOT / "state" / "daytrade_ecosystem.json"

START_EQ = 100_000.0
PDT_MIN = 25_000.0
FREEZE = "2022-12-30"                       # selection and breeding use data up to here; 2023 onwards is sealed
MIN_MONTHS = 11                             # history a bot needs before it can be picked (first census: Dec 2016)
CULL, ELITE = 0.10, 0.20
LEVS = (0.5, 1.0, 2.0, 4.0)                 # gross notional / equity (4x = the pattern-day-trader intraday limit)
KSIZES = (1, 2, 4, 8)
KS = ("none", "pause", "live")
WASH = ("none", "december", "always")
CAUSES = ("alive", "pdt", "drawdown", "kill switch", "eliminated")

FAMILIES = ["ORB", "ORB_PAIR", "SKILL_CORE", "VWAP_REVERT", "VWAP_TREND", "RSI", "STOCHASTIC", "MACD", "GAP",
            "INTRADAY_MOMENTUM", "RANDOM"]
TITLES = {
    "ORB": "Opening-range breakout, one symbol",
    "ORB_PAIR": "ORB pair: SPY and QQQ break the same way (the live rule's family)",
    "SKILL_CORE": "Skill-pack core: 15-minute breakout, long only (the live skill pack's family)",
    "VWAP_REVERT": "VWAP reversion", "VWAP_TREND": "VWAP trend", "RSI": "RSI (intraday)",
    "STOCHASTIC": "Stochastic (intraday)", "MACD": "MACD (intraday)", "GAP": "Opening gap: fade or go",
    "INTRADAY_MOMENTUM": "Intraday momentum (first half hour)", "RANDOM": "Random entries (control group)",
    "live_orb_pair": "Live ORB pair rule, exact replay (0.5% risk, 2x cap)",
    "live_skill_core": "Live skill pack core, exact replay (no news or Monte Carlo filter)",
    "live_day_trader": "Live day trader as run: ORB pair + skill core in one account",
}


# ------------------------------------------------------------------------------------------------ inputs
def load_kernels(path=NPZ):
    z = np.load(path, allow_pickle=False)
    G = [(f, p) for f, p in json.loads(str(z["genotypes"]))]
    return {"R": z["R"], "N": z["N"], "avail": z["avail"], "dates": [str(d) for d in z["dates"]],
            "symbols": [str(s) for s in z["symbols"]], "G": G,
            "live_orb_pair": z["live_orb_pair"].astype(float), "live_skill_core": z["live_skill_core"].astype(float)}


def calendar(dates):
    """Month-end indices, year index per day, the last session of each year and the first session after each
    year's 21-session wash window (when that year's tax is settled)."""
    me = [i for i in range(len(dates)) if i == len(dates) - 1 or dates[i + 1][:7] != dates[i][:7]]
    yr = np.array([int(d[:4]) for d in dates])
    y0 = int(yr[0])
    yi = yr - y0
    last = [int(np.flatnonzero(yi == y)[-1]) for y in range(int(yi[-1]) + 1)]
    tax_day = [l + WASH_DAYS + 1 for l in last]                       # may lie past the data (settled at the end)
    to_ye = np.array([last[y] - i for i, y in enumerate(yi)])          # sessions left in the year after day i
    month_of = np.searchsorted(np.array(me), np.arange(len(dates)))
    return {"me": me, "yi": yi, "y0": y0, "last": last, "tax_day": tax_day, "to_year_end": to_ye, "month_of": month_of}


def cash_and_bench(dates, me):
    """Monthly T-bill return and the S&P 500 fund's monthly total return (and its dividend yield for the after-tax
    benchmark), from the long-term ecosystem's market file. Days after that file ends reuse its last values."""
    from .data import load
    m = load("2015-06-01")
    pos = {d: i for i, d in enumerate(m.dates)}
    j = m.symbols.index("VFINX")
    idx = np.array([pos.get(d, -1) for d in dates])
    last_ok = np.maximum.accumulate(np.where(idx >= 0, np.arange(len(idx)), 0))
    idx = np.where(idx >= 0, idx, idx[last_ok])
    cash_d = m.cash[idx]
    spx_d = np.nan_to_num(m.rets[idx, j])
    dist_d = np.nan_to_num(m.dist[idx, j]) if getattr(m, "dist", None) is not None else np.zeros(len(idx))
    spx_d[1:][idx[1:] == idx[:-1]] = 0.0                                # no market data that day: flat
    cash_m, spx_m, dist_m = np.zeros(len(me)), np.full(len(me), np.nan), np.zeros(len(me))
    for k in range(1, len(me)):
        a, b = me[k - 1] + 1, me[k] + 1
        cash_m[k] = np.prod(1 + cash_d[a:b]) - 1
        spx_m[k] = np.prod(1 + spx_d[a:b]) - 1
        dist_m[k] = dist_d[a:b].sum()
    return cash_m, spx_m, dist_m


# ------------------------------------------------------------------------------------------------ the ecosystem
class DayEcosystem:
    def __init__(self, K, seed=7, capacity=80_000, freeze=FREEZE):
        self.K, self.rng = K, np.random.default_rng(seed)
        self.dates, self.syms, self.G = K["dates"], K["symbols"], K["G"]
        self.D, self.S = len(self.dates), len(self.syms)
        self.Rt = np.ascontiguousarray(np.transpose(K["R"], (2, 0, 1)))      # (D, G, S)
        self.Nt = np.ascontiguousarray(np.transpose(K["N"], (2, 0, 1)) > 0)
        self.avail = K["avail"]
        self.cal = calendar(self.dates)
        self.freeze_day = max([i for i, d in enumerate(self.dates) if d <= freeze] or [0])
        self.gfam = np.array([FAMILIES.index(f) if f in FAMILIES else len(FAMILIES) for f, _ in self.G])
        self.by_fam = {fi: np.flatnonzero((self.gfam == fi) & self.avail.any(1)) for fi in range(len(FAMILIES))}
        T, Y, C, S = len(self.cal["me"]), len(self.cal["last"]), capacity, self.S
        self.n = 0
        z = lambda dt=float: np.zeros(C, dt)  # noqa: E731
        self.g, self.k, self.ks, self.wash = z(np.int16), z(np.int8), z(np.int8), z(np.int8)
        self.lev, self.eq, self.peak, self.wa = z(), z(), z(), z()
        self.born, self.died, self.cause, self.parent = z(np.int32), np.full(C, -1, np.int32), z(np.int8), np.full(C, -1, np.int32)
        self.halt_until, self.taxed_y = z(np.int32), z(np.int16)
        self.cf, self.taxes, self.refunds, self.harvested, self.trades = z(), z(), z(), z(), z(np.int32)
        self.disallowed, self.deferred = z(), z()     # 1099-B style total (chains count again) / moved into a later tax year
        self.mask = np.zeros((C, S), bool)
        self.block = np.zeros((C, S), np.int32)
        self.carry = np.zeros((C, S))
        self.pend = np.full((C, S), -1, np.int32)
        self.real = np.zeros((C, Y))
        self.Mpre = np.full((T, C), np.nan)
        self.Mat = np.full((T, C), np.nan)
        self.census_log, self.t = [], 0

    # --- births ---------------------------------------------------------------------------------------------
    def _symbols(self, g, k):
        ok = np.flatnonzero(self.avail[g])
        k = int(min(k, len(ok)))
        return self.rng.choice(ok, k, replace=False)

    def add(self, g, k, lev, ks, wash, day, parent=-1, syms=None):
        i = self.n
        if i >= len(self.eq):
            raise RuntimeError("bot capacity reached")
        self.n += 1
        s = self._symbols(g, k) if syms is None else np.asarray(syms)
        self.g[i], self.k[i], self.lev[i], self.ks[i], self.wash[i] = g, len(s), lev, ks, wash
        self.mask[i] = False
        self.mask[i, s] = True
        self.eq[i] = self.peak[i] = self.wa[i] = START_EQ
        self.born[i], self.parent[i], self.taxed_y[i] = day, parent, self.cal["yi"][min(day + 1, self.D - 1)]
        mo = self.cal["month_of"][day]
        self.Mpre[mo, i] = self.Mat[mo, i] = START_EQ
        return i

    def seed_population(self, per_family, day):
        r = self.rng
        for fi in range(len(FAMILIES)):
            gs = self.by_fam.get(fi)
            if gs is None or len(gs) == 0:
                continue
            for _ in range(per_family):
                self.add(int(r.choice(gs)), int(r.choice(KSIZES)), float(r.choice(LEVS)),
                         int(r.choice(3, p=[0.4, 0.3, 0.3])), int(r.choice(3, p=[0.5, 0.25, 0.25])), day)

    def child(self, p, day):
        r = self.rng
        g, k, lev, ks, wash = int(self.g[p]), int(self.k[p]), float(self.lev[p]), int(self.ks[p]), int(self.wash[p])
        syms = np.flatnonzero(self.mask[p])
        changed = False
        if r.random() < 0.4:
            gs = self.by_fam[int(self.gfam[g])]
            g2 = int(r.choice(gs))
            changed |= g2 != g
            g = g2
        ok = np.flatnonzero(self.avail[g])
        syms = syms[np.isin(syms, ok)]
        if r.random() < 0.5 or len(syms) == 0:
            if r.random() < 0.5 and len(ok) > len(syms) > 0:            # swap one symbol
                out_ = r.choice(syms)
                in_ = r.choice(np.setdiff1d(ok, syms))
                syms = np.append(syms[syms != out_], in_)
            else:
                syms = r.choice(ok, int(min(r.choice(KSIZES), len(ok))), replace=False)
            changed = True
        if r.random() < 0.3:
            lev = float(np.clip(lev * (2.0 if r.random() < 0.5 else 0.5), LEVS[0], LEVS[-1])); changed = True
        if r.random() < 0.15:
            ks = int(r.integers(3)); changed = True
        if r.random() < 0.15:
            wash = int(r.integers(3)); changed = True
        if not changed and len(ok) > len(syms):
            syms = np.append(syms[1:], r.choice(np.setdiff1d(ok, syms)))
        return self.add(g, len(syms), lev, ks, wash, day, parent=p, syms=syms)

    # --- taxes ------------------------------------------------------------------------------------------------
    def _tax(self, ids, y):
        """Settle tax year y for these bots (their realized P&L for y is final)."""
        ids = ids[self.taxed_y[ids] <= y]
        if len(ids) == 0:
            return
        net = self.real[ids, y] + self.cf[ids]
        off = np.minimum(TAX_OFFSET, np.maximum(-net, 0.0))
        tax = np.where(net > 0, TAX_ST * net, -TAX_ST * off)
        self.cf[ids] = np.where(net > 0, 0.0, net + off)
        self.wa[ids] -= tax
        self.taxes[ids] += np.maximum(tax, 0.0)
        self.refunds[ids] += np.maximum(-tax, 0.0)
        self.harvested[ids] += np.maximum(-self.real[ids, y], 0.0)
        self.taxed_y[ids] = y + 1

    def _settle(self, ids, d):
        """A bot that stops (death or the end of the data): pending losses count in their own year, then every
        untaxed year up to now is settled - its after-tax value as if closed out today."""
        if len(ids) == 0:
            return
        pend = self.pend[ids]
        has = pend >= 0
        if has.any():
            r_, c_ = np.nonzero(has)
            np.add.at(self.real, (ids[r_], self.cal["yi"][pend[r_, c_]]), self.carry[ids[r_], c_])
            self.pend[ids[r_], c_] = -1
            self.carry[ids[r_], c_] = 0.0
        for y in range(int(self.taxed_y[ids].min()), int(self.cal["yi"][d]) + 1):
            self._tax(ids, y)

    def _die(self, ids, d, cause):
        ids = ids[self.died[ids] < 0]
        if len(ids) == 0:
            return
        self.died[ids], self.cause[ids] = d, CAUSES.index(cause)
        self._settle(ids, d)
        mo = self.cal["month_of"][d]
        self.Mpre[mo, ids] = self.eq[ids]
        self.Mat[mo, ids] = self.wa[ids]

    # --- one session --------------------------------------------------------------------------------------------
    def step(self, d):
        n = self.n
        alive = np.flatnonzero((self.died[:n] < 0) & (self.born[:n] < d))
        cal = self.cal
        if len(alive) == 0:
            return
        g = self.g[alive]
        Rd = self.Rt[d][g].astype(float)                           # (nA, S) net return on 1x notional
        Nd = self.Nt[d][g]
        active = self.mask[alive] & (self.block[alive] <= d) & (self.halt_until[alive] <= d)[:, None]
        w = (self.lev[alive] / np.maximum(self.k[alive], 1))[:, None]
        contrib = np.where(active, w * Rd, 0.0)
        r = contrib.sum(1)
        traded = active & Nd
        self.trades[alive] += traded.sum(1).astype(np.int32)
        # after-tax shadow account: dollar P&L per symbol, wash-sale rule
        pnl = self.wa[alive][:, None] * contrib
        pend, carry = self.pend[alive], self.carry[alive]
        expired = (pend >= 0) & (d - pend > WASH_DAYS)                 # no trade within 21 sessions: the loss counts
        if expired.any():                                              # in the year it was taken
            r_, c_ = np.nonzero(expired)
            np.add.at(self.real, (alive[r_], cal["yi"][pend[r_, c_]]), carry[r_, c_])
            pend = np.where(expired, -1, pend); carry = np.where(expired, 0.0, carry)
        washed = traded & (pend >= 0)                                  # traded again inside the window: disallowed
        self.disallowed[alive] += np.where(washed, -carry, 0.0).sum(1)
        later = washed & (cal["yi"][np.maximum(pend, 0)] != cal["yi"][d])
        self.deferred[alive] += np.where(later, -carry, 0.0).sum(1)
        p = np.where(traded, pnl + np.where(washed, carry, 0.0), 0.0)
        loss, gain = traded & (p < 0), traded & (p >= 0)
        self.real[alive, cal["yi"][d]] += np.where(gain, p, 0.0).sum(1)
        self.pend[alive] = np.where(loss, d, np.where(traded, -1, pend))
        self.carry[alive] = np.where(loss, p, np.where(traded, 0.0, carry))
        # wash habit: skip the symbol for 21 sessions after a loss (december: only when the window crosses the year)
        wsh = self.wash[alive]
        skip = loss & ((wsh == 2) | ((wsh == 1) & (cal["to_year_end"][d] < WASH_DAYS)))[:, None]
        if skip.any():
            self.block[alive] = np.where(skip, d + WASH_DAYS + 1, self.block[alive])
        # equity
        self.wa[alive] *= 1 + r
        eq = self.eq[alive] * (1 + r)
        self.eq[alive] = eq
        self.peak[alive] = np.maximum(self.peak[alive], eq)
        dd = eq / self.peak[alive] - 1
        ksg = self.ks[alive]
        pause = (ksg == 1) & (r <= -0.02)
        if pause.any():
            self.halt_until[alive[pause]] = d + 6
        mo = cal["month_of"][d]
        if d == cal["me"][mo]:
            self.Mpre[mo, alive] = self.eq[alive]
            self.Mat[mo, alive] = self.wa[alive]
        self._die(alive[eq < PDT_MIN], d, "pdt")
        self._die(alive[dd <= -0.5], d, "drawdown")
        self._die(alive[(ksg == 2) & ((r <= -0.02) | (dd <= -0.08))], d, "kill switch")
        for y, td in enumerate(cal["tax_day"]):                    # year y's last wash window closed today: pay its tax
            if td == d:
                self._tax(alive[self.died[alive] < 0], y)

    # --- census -------------------------------------------------------------------------------------------------
    def census(self, d, cash_m, breed=True, max_births=6000, target=None):
        mo = int(self.cal["month_of"][d])
        n = self.n
        alive = np.flatnonzero((self.died[:n] < 0) & (self.born[:n] <= d))
        hist = np.isfinite(self.Mpre[: mo + 1, alive]).sum(0)
        elig = alive[hist >= MIN_MONTHS + 1]
        rec = {"date": self.dates[d], "alive_before": int(len(alive)), "eligible": int(len(elig)), "eliminated": 0, "born": 0}
        if len(elig) >= 10:
            met = bot_metrics(self.Mpre[: mo + 1, elig], cash_m[: mo + 1], None)
            sc = score_bots(met)
            order = elig[np.argsort(sc)]
            if breed:
                cut = order[: int(len(order) * CULL)]
                self._die(cut, d, "eliminated")
                rec["eliminated"] = int(len(cut))
                parents = order[-max(int(len(order) * ELITE), 1):]
                free = (target or len(alive)) - int((self.died[: self.n] < 0).sum())
                for p in self.rng.choice(parents, max(0, min(free, max_births))):
                    self.child(int(p), d)
                rec["born"] = int(max(0, min(free, max_births)))
        rec["alive_after"] = int((self.died[: self.n] < 0).sum())
        self.census_log.append(rec)
        return rec

    def run(self, per_family=2000, cash_m=None, log=print):
        cal = self.cal
        d0 = cal["me"][0]
        self.seed_population(per_family, d0)
        target = self.n
        census_days = [cal["last"][y] for y in range(len(cal["last"])) if cal["last"][y] <= self.freeze_day]
        t0 = time.time()
        for d in range(d0 + 1, self.D):
            self.step(d)
            if d in census_days:
                rec = self.census(d, cash_m, breed=d < self.freeze_day, target=target)
                log(f"census {self.dates[d]}: alive {rec['alive_after']:,}, eliminated {rec['eliminated']:,}, "
                    f"born {rec['born']:,}, total {self.n:,}, {time.time() - t0:.0f}s", flush=True)
        end = np.flatnonzero(self.died[: self.n] < 0)
        self._settle(end, self.D - 1)                                  # after-tax value if closed out on the last day
        self.Mat[len(cal["me"]) - 1, end] = self.wa[end]
        self.seconds = time.time() - t0
        return census_days


# ------------------------------------------------------------------------------------------------ live references
def monthly(r_d, me):
    out = np.full(len(me), np.nan)
    for k in range(1, len(me)):
        out[k] = np.prod(1 + r_d[me[k - 1] + 1: me[k] + 1]) - 1
    return out


def after_tax_account(r_d, cal, start=START_EQ):
    """An account-level daily return series after day-trading tax (29% on each year's net gain, $3,000 salary
    offset, losses carried forward; no wash-sale deferral - per-symbol trades are not in these series)."""
    w, cf, real = start, 0.0, 0.0
    out = np.zeros(len(r_d))
    years = cal["yi"]
    for i, x in enumerate(r_d):
        if i and years[i] != years[i - 1]:
            net = real + cf
            off = min(TAX_OFFSET, max(-net, 0.0))
            tax = TAX_ST * net if net > 0 else -TAX_ST * off
            cf = 0.0 if net > 0 else net + off
            real = 0.0
            w_new = w - tax
            out[i] = (w_new * (1 + x)) / w - 1
            real += w_new * x
            w = w_new * (1 + x)
            continue
        out[i] = x
        real += w * x
        w *= 1 + x
    return out


# ------------------------------------------------------------------------------------------------ analysis
def _med(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(np.median(x)) if len(x) else None


def summarize(E, census_days, cash_m, spx_m, dist_m, live=None):
    cal, n = E.cal, E.n
    me = cal["me"]
    mes_dates = [E.dates[i] for i in me]
    fam = np.array([FAMILIES[E.gfam[g]] if E.gfam[g] < len(FAMILIES) else "other" for g in E.g[:n]])
    Mpre, Mat = E.Mpre[:, :n], E.Mat[:, :n]
    census_k = [int(cal["month_of"][d]) for d in census_days]
    born, died = E.born[:n], E.died[:n]
    alive_at = {int(cal["month_of"][d]): (born <= d) & ((died < 0) | (died > d)) for d in census_days}
    tr_pre, picks = family_tracks(Mpre, fam, census_k, cash_m, k=10, min_months=MIN_MONTHS, families=FAMILIES,
                                  alive_at=alive_at)
    tr_at, _ = family_tracks(Mat, fam, census_k, cash_m, families=FAMILIES, fixed_picks=picks)
    bench_pre = spx_m
    bench_at = spx_m - TAX_LT * dist_m
    extra_pre, extra_at = {}, {}
    for name, r_d in (live or {}).items():
        extra_pre[name] = monthly(r_d, me)
        extra_at[name] = monthly(after_tax_account(r_d, cal), me)
    split = "2023-01-01"
    ranking = {"pre_tax": rank(tr_pre, cash_m, mes_dates, bench_pre, split, TITLES, extra_pre),
               "after_tax": rank(tr_at, cash_m, mes_dates, bench_at, split, TITLES, extra_at),
               "selection": f"each yearly census up to {E.dates[census_days[-1]]}, the 10 best bots per family by the "
                            "survival score on data up to that day, held until the next census (the last picks are "
                            "held through the sealed years)",
               "benchmark": "S&P 500 fund (VFINX) bought and held; after tax its dividends are taxed at 20%",
               "picks_bots": {f: [(mes_dates[k0], [int(b) for b in top]) for k0, top in v] for f, v in picks.items()}}
    # per family
    with np.errstate(all="ignore"):
        life = np.array([(E.died[i] if E.died[i] >= 0 else E.D - 1) - E.born[i] for i in range(n)]) / 252
        cagr_pre = np.where(life > 0.5, (np.maximum(E.eq[:n], 1) / START_EQ) ** (1 / np.maximum(life, 1e-9)) - 1, np.nan)
        cagr_at = np.where(life > 0.5, (np.maximum(E.wa[:n], 1) / START_EQ) ** (1 / np.maximum(life, 1e-9)) - 1, np.nan)
    fams = []
    for f in FAMILIES:
        m_ = fam == f
        if not m_.any():
            continue
        dead = m_ & (E.died[:n] >= 0)
        fams.append({"family": f, "title": TITLES[f], "ever": int(m_.sum()), "alive": int((m_ & (E.died[:n] < 0)).sum()),
                     "deaths": {c: int((dead & (E.cause[:n] == CAUSES.index(c))).sum()) for c in CAUSES[1:]},
                     "median_cagr": _med(cagr_pre[m_]), "median_cagr_after_tax": _med(cagr_at[m_]),
                     "median_trades_per_year": _med(E.trades[:n][m_] / np.maximum(life[m_], 0.1)),
                     "median_taxes_paid": _med(E.taxes[:n][m_]), "median_wash_disallowed_1099b": _med(E.disallowed[:n][m_]),
                     "median_loss_moved_to_next_year": _med(E.deferred[:n][m_]),
                     "share_with_wash_sales": float((E.disallowed[:n][m_] > 0).mean()),
                     "share_with_loss_moved_to_next_year": float((E.deferred[:n][m_] > 0).mean())})
    # genes: survival and after-tax result by gene value (all families together)
    genes = {}
    for name, arr, labels in (("wash habit", E.wash[:n], WASH), ("kill switch", E.ks[:n], KS)):
        genes[name] = {lab: {"bots": int((arr == i).sum()), "alive": int(((arr == i) & (E.died[:n] < 0)).sum()),
                             "median_cagr": _med(cagr_pre[arr == i]), "median_cagr_after_tax": _med(cagr_at[arr == i]),
                             "median_loss_moved_to_next_year": _med(E.deferred[:n][arr == i]),
                             "median_taxes_paid": _med(E.taxes[:n][arr == i])}
                       for i, lab in enumerate(labels)}
    genes["leverage"] = {f"{lv:g}x": {"bots": int((E.lev[:n] == lv).sum()), "alive": int(((E.lev[:n] == lv) & (E.died[:n] < 0)).sum()),
                                      "median_cagr": _med(cagr_pre[E.lev[:n] == lv])} for lv in LEVS}
    rnd = fam == "RANDOM"
    others = ~rnd
    control = {"random_bots": int(rnd.sum()), "random_alive": int((rnd & (E.died[:n] < 0)).sum()),
               "random_survival": float((rnd & (E.died[:n] < 0)).sum() / max(rnd.sum(), 1)),
               "others_survival": float((others & (E.died[:n] < 0)).sum() / max(others.sum(), 1)),
               "random_best_cagr": float(np.nanmax(cagr_pre[rnd])) if rnd.any() else None,
               "random_median_cagr": _med(cagr_pre[rnd])}
    totals = {"bots_ever": int(n), "alive": int((E.died[:n] < 0).sum()),
              "deaths": {c: int(((E.died[:n] >= 0) & (E.cause[:n] == CAUSES.index(c))).sum()) for c in CAUSES[1:]},
              "sessions": E.D, "from": E.dates[0], "to": E.dates[-1], "freeze": E.dates[E.freeze_day],
              "symbols": E.syms, "genotypes": len(E.G), "families": len(fams)}
    totals["counts_add_up"] = totals["alive"] + sum(totals["deaths"].values()) == totals["bots_ever"]
    tax = {"rates": {"short_term": TAX_ST, "salary_offset_usd": TAX_OFFSET, "wash_sale_sessions": WASH_DAYS},
           "taxes_paid_all_bots": float(E.taxes[:n].sum()), "salary_offset_refunds_all_bots": float(E.refunds[:n].sum()),
           "wash_sale_disallowed_all_bots_1099b": float(E.disallowed[:n].sum()),
           "losses_moved_to_next_year_all_bots": float(E.deferred[:n].sum()),
           "bots_with_wash_sales": int((E.disallowed[:n] > 0).sum()),
           "note": "1099-B style totals count a loss again each time a chain of wash sales carries it forward; "
                   "'moved to next year' is the part that changes the tax year, which is what costs money",
           "median_cagr_pre": _med(cagr_pre), "median_cagr_after": _med(cagr_at)}
    return {"generated": date.today().isoformat(), "totals": totals, "families": fams, "genes": genes,
            "control_group": control, "tax": tax, "ranking": ranking, "census": E.census_log, "rule": RULE,
            "limitations": [
                "Kernel returns are per symbol and per day; a bot's day is the sum over its symbols, so intraday "
                "interaction between its symbols (shared buying power, order of fills) is not modelled.",
                "Costs are 2 bp per round trip on ETFs and 4 bp on stocks; no borrow fees on shorts, no data or "
                "platform fees.",
                "The live skill pack's news filter and Monte Carlo check cannot be replayed on history.",
                "The live strategies were designed on this same 2016-2026 history, so their rows are in-sample "
                "references, not out-of-sample picks.",
                "Wash-sale rule: forward window only, longs and shorts alike, no trader (Section 475) election.",
                "Survivorship: the 30 stocks are today's large companies, which favours long stock strategies before 2020.",
            ]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--population", type=int, default=22000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--also", default="11", help="extra seeds for the robustness check, comma-separated ('' for none)")
    ap.add_argument("--npz", default=str(NPZ))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    t0 = time.time()
    K = load_kernels(Path(a.npz))
    E = DayEcosystem(K, seed=a.seed, capacity=max(80_000, a.population * 4))
    cash_m, spx_m, dist_m = cash_and_bench(E.dates, E.cal["me"])
    print(f"{E.D} sessions {E.dates[0]}..{E.dates[-1]}, {E.S} symbols, {len(E.G)} genotypes", flush=True)
    census_days = E.run(per_family=max(1, a.population // len(FAMILIES)), cash_m=cash_m)
    live = {"live_orb_pair": K["live_orb_pair"], "live_skill_core": K["live_skill_core"],
            "live_day_trader": K["live_orb_pair"] + K["live_skill_core"]}
    s = summarize(E, census_days, cash_m, spx_m, dist_m, live)
    s["compute"] = {"seconds": round(time.time() - t0, 1), "simulation_seconds": round(E.seconds, 1),
                    "max_rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
                    "seed": a.seed, "population_start": a.population, "language_model_calls": 0}
    del E
    s["other_seeds"] = []
    for sd in [int(x) for x in a.also.split(",") if x.strip()]:
        E2 = DayEcosystem(K, seed=sd, capacity=max(80_000, a.population * 4))
        days2 = E2.run(per_family=max(1, a.population // len(FAMILIES)), cash_m=cash_m)
        s2 = summarize(E2, days2, cash_m, spx_m, dist_m, live)
        rk = s2["ranking"]
        s["other_seeds"].append({
            "seed": sd, "totals": {k: s2["totals"][k] for k in ("bots_ever", "alive", "deaths", "counts_add_up")},
            "picks_pre_tax": rk["pre_tax"]["picks"], "picks_after_tax": rk["after_tax"]["picks"],
            "family": {r["family"]: {"sharpe": round(r["sharpe"], 3), "cagr": round(r["cagr"], 4), "maxdd": round(r["maxdd"], 4),
                                     "before": round((r.get("before") or {}).get("sharpe", float("nan")), 3),
                                     "after": round((r.get("after") or {}).get("sharpe", float("nan")), 3),
                                     "after_tax_sharpe": next((round(x["sharpe"], 3) for x in rk["after_tax"]["rows"] if x["family"] == r["family"]), None)}
                       for r in rk["pre_tax"]["rows"]},
            "control_group": s2["control_group"], "simulation_seconds": round(E2.seconds, 1)})
        del E2
    s["compute"]["seconds"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(s, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps(s["totals"], indent=1))
    for side in ("pre_tax", "after_tax"):
        print(side, "picks:", s["ranking"][side]["picks"])
    return s


if __name__ == "__main__":
    main()
