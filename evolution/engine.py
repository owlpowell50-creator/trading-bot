"""
The survival engine: a population of simulated bots trading the shared market panel day by day.

Timing (no look-ahead): on day t every living bot first earns the returns of day t on the weights it chose at
the close of t-1, pays its daily operating expenses, may die; then bots due to rebalance read indicators up to
the close of t and set weights for day t+1, paying trading costs on the change.

Money is simulated only. Nothing here can reach a broker.
"""
from __future__ import annotations

import json
import math
import pickle
import resource
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .species import BY_KEY, NULL, SPECIES

START_CAPITAL = 100_000.0
COMMISSION = 1.0                 # $ per asset traded per rebalance
BORROW = 0.01                    # yearly cost of shorting, on short notional
FINANCING = 0.01                 # yearly spread over T-bills on borrowed money (gross long above 100%)
INSOLVENT_MONTHS = 6             # dies when equity cannot cover this many months of operating expenses
HYBRID = "hybrid"


@dataclass
class Limits:
    max_active: int = 12_000
    max_total: int = 80_000
    max_births: int = 4_000
    max_seconds: float = 4 * 3600
    max_rss_gb: float = 6.0


def expense_month(sp, n_assets):
    """$ per month: operations + data (per asset, premium feeds) + computing + research, by species complexity."""
    ops, data = 150.0, 5.0 * n_assets + (150.0 if sp.premium else 0.0)
    compute, research = float(sp.complexity), 50.0 + 0.5 * sp.complexity
    return ops + data + compute + research


@dataclass
class Bots:
    """Column store of every bot ever created (alive or dead)."""
    cap: int
    A: int

    def __post_init__(self):
        c, A = self.cap, self.A
        self.n = 0
        self.species = np.zeros(c, np.int16); self.row = np.zeros(c, np.int32); self.kind = np.zeros(c, np.int8)   # 0 bred/initial 1 hybrid 2 experimental
        self.gen = np.zeros(c, np.int16); self.p1 = np.full(c, -1, np.int32); self.p2 = np.full(c, -1, np.int32)
        self.born = np.zeros(c, np.int32); self.died = np.full(c, -1, np.int32); self.cause = np.zeros(c, np.int8)
        self.equity = np.zeros(c); self.peak = np.zeros(c); self.w = np.zeros((c, A))
        self.umask = np.zeros((c, A), bool)
        self.P = np.zeros(c, np.int16); self.phase = np.zeros(c, np.int16); self.gross = np.ones(c); self.vt = np.zeros(c)
        self.ds = np.zeros(c); self.maxpos = np.ones(c); self.band = np.zeros(c); self.exp_m = np.zeros(c)
        self.turnover = np.zeros(c); self.trade_cost = np.zeros(c); self.expenses = np.zeros(c); self.n_trades = np.zeros(c, np.int32)
        self.gross_sum = np.zeros(c); self.hhi_sum = np.zeros(c); self.days = np.zeros(c, np.int32); self.short_sum = np.zeros(c)
        self.crit = np.zeros(c, np.int8)
        # after-tax shadow book (dollars of the pre-tax account; rho = after-tax wealth / pre-tax equity)
        self.tx_C = np.zeros((c, A)); self.tx_acq = np.zeros((c, A), np.float32)
        self.tx_lastbuy = np.full((c, A), -10 ** 6, np.int32); self.tx_lossday = np.full((c, A), -10 ** 6, np.int32)
        self.tx_lossamt = np.zeros((c, A)); self.tx_losslt = np.zeros((c, A), bool)
        self.tx_st = np.zeros(c); self.tx_lt = np.zeros(c); self.tx_cst = np.zeros(c); self.tx_clt = np.zeros(c)
        self.tx_dq = np.zeros(c); self.tx_do = np.zeros(c); self.tx_rho = np.ones(c)
        self.tx_paid = np.zeros(c); self.tx_credit = np.zeros(c); self.tx_wash = np.zeros(c); self.tx_harv = np.zeros(c)
        self.mut = [None] * c                              # list of mutated genes (children) / note
        self.hyb = [None] * c                              # (species_a, row_a, species_b, row_b, alpha) for hybrids

    def grow(self, need):
        if self.n + need <= self.cap:
            return
        new = max(self.cap * 2, self.n + need)
        for k, v in list(self.__dict__.items()):
            if isinstance(v, np.ndarray) and v.shape[0] == self.cap:
                pad = np.zeros((new - self.cap,) + v.shape[1:], v.dtype)
                if k in ("p1", "p2", "died"):
                    pad[:] = -1
                elif k in ("tx_lastbuy", "tx_lossday"):
                    pad[:] = -10 ** 6
                elif k == "tx_rho":
                    pad[:] = 1.0
                self.__dict__[k] = np.concatenate([v, pad])
            elif isinstance(v, list) and len(v) == self.cap:
                v.extend([None] * (new - self.cap))
        self.cap = new


# US taxes for the after-tax shadow account, matching the long-term bot's own settings (bot/config.py: short-term 29%,
# long-term 20%, qualified dividends at the long-term rate, other distributions at the short-term rate), plus two rules
# its backtest leaves out: the wash-sale rule and the $3,000 a year that net capital losses may offset against salary.
TAX_ST, TAX_LT, TAX_OFFSET = 0.29, 0.20, 3000.0
WASH_DAYS = 21                     # 30 calendar days ~ 21 trading days
LT_DAYS = 252                      # held more than a year

CAUSES = {1: "insolvent: could not cover 6 months of operating costs", 2: "wiped out: equity fell to zero",
          3: "eliminated: critical (below 60% of starting capital) at two censuses in a row"}
CRITICAL = 0.60


class Ecosystem:
    def __init__(self, m, F, seed=7, limits: Limits | None = None, census_years=2, start="1995-01-03",
                 holdout="2017-01-01", end=None, null=False):
        self.m, self.F, self.seed = m, F, seed
        self.rng = np.random.default_rng(seed)
        self.lim = limits or Limits()
        self.sp = [NULL] if null else list(SPECIES)
        BY_KEY.setdefault(NULL.key, NULL)
        self.sp_index = {s.key: i for i, s in enumerate(self.sp)}
        self.tables = {s.key: {} for s in self.sp}
        self.bots = Bots(16_384, m.A)
        self.t0 = next(i for i, d in enumerate(m.dates) if d >= start)
        self.t_hold = next((i for i, d in enumerate(m.dates) if d >= holdout), m.T)
        self.t_end = m.T - 1 if end is None else max(i for i, d in enumerate(m.dates) if d <= end)
        self.census_t = self._census_days(census_years)
        self.month_end = [t for t in F.month_end if self.t0 <= t <= self.t_end]
        self.meq = {}                                       # month-end index -> equity snapshot (array over bots)
        self.meq_at = {}                                    # the same for the after-tax shadow account
        self._dist_any = (m.dist > 0).any(1) if getattr(m, "dist", None) is not None else None
        self.log, self.census_log, self.mutation_log = [], [], []
        self.t = self.t0
        self.generation = 0
        self.wall = 0.0
        self.null = null

    # ------------------------------------------------------------------ population
    def _census_days(self, every):
        ds, out, y0 = self.m.dates, [], int(self.m.dates[self.t0][:4])
        for i in range(self.t0 + 1, len(ds)):
            y = int(ds[i][:4])
            if ds[i][:4] != ds[i - 1][:4] and (y - y0) % every == 0:
                out.append(i)
        return out

    def _add_rows(self, key, params):
        tab = self.tables[key]
        n0 = len(next(iter(tab.values()))) if tab else 0
        for g, v in params.items():
            v = np.asarray(v)
            tab[g] = v if g not in tab else np.concatenate([tab[g], v])
        return np.arange(n0, n0 + len(next(iter(params.values()))))

    def _universe(self, sp, rng):
        if getattr(sp, "full_universe", False):           # fixed mixes and the live rule pick their own funds
            return np.ones(self.m.A, bool)
        cls = np.array(self.m.cls)
        pool = np.flatnonzero(np.isin(cls, sp.classes)) if sp.classes else np.arange(self.m.A)
        k = int(rng.integers(max(2, len(pool) // 3), len(pool) + 1))
        mask = np.zeros(self.m.A, bool)
        mask[rng.choice(pool, size=min(k, len(pool)), replace=False)] = True
        if getattr(sp, "asset", None) in self.m.symbols:                 # specialists always see their asset and bonds
            mask[self.m.symbols.index(sp.asset)] = True
        return mask

    def _generic(self, sp, rng, n):
        g = dict(P=np.asarray(sp.rebal)[rng.integers(0, len(sp.rebal), n)], gross=rng.uniform(0.5, 1.6 if sp.shorts else 1.2, n),
                 vt=np.where(rng.random(n) < 0.35, rng.uniform(0.06, 0.25, n), 0.0), ds=np.where(rng.random(n) < 0.35, rng.uniform(0.1, 0.4, n), 0.0),
                 maxpos=rng.uniform(0.25, 1.0, n), band=rng.uniform(0.0, 0.08, n))
        for k_, v in (getattr(sp, "fixed_generic", None) or {}).items():   # buy-and-sleep etc.: no overlays
            g[k_] = np.full(n, v)
        return g

    def spawn(self, sp_key, n, t, kind=0, gen=0, params=None, generic=None, masks=None, parents=None, muts=None, hyb=None):
        if self.bots.n + n > self.lim.max_total:
            n = max(0, self.lim.max_total - self.bots.n)
        if n <= 0:
            return np.array([], int)
        B = self.bots; B.grow(n); rng = self.rng
        sp = BY_KEY.get(sp_key)
        ids = np.arange(B.n, B.n + n); B.n += n
        if sp_key == HYBRID:
            B.species[ids] = -1; B.row[ids] = -1
        else:
            B.species[ids] = self.sp_index[sp_key]
            B.row[ids] = self._add_rows(sp_key, params if params is not None else sp.sample(rng, n))
        g = generic if generic is not None else self._generic(sp, rng, n)
        for k_, v in g.items():
            getattr(B, k_)[ids] = v
        B.umask[ids] = masks if masks is not None else np.array([self._universe(sp, rng) for _ in range(n)])
        B.kind[ids] = kind; B.gen[ids] = gen; B.born[ids] = t
        B.equity[ids] = START_CAPITAL; B.peak[ids] = START_CAPITAL
        B.phase[ids] = rng.integers(0, 10 ** 4, n) % np.maximum(B.P[ids], 1)
        for j, i in enumerate(ids):
            if parents is not None:
                B.p1[i], B.p2[i] = parents[j]
            if muts is not None:
                B.mut[i] = muts[j]
            if hyb is not None:
                B.hyb[i] = hyb[j]
            spx = sp if sp is not None else BY_KEY[hyb[j][0]]
            B.exp_m[i] = expense_month(spx, int(B.umask[i].sum())) if sp is not None else \
                0.5 * (expense_month(BY_KEY[hyb[j][0]], int(B.umask[i].sum())) + expense_month(BY_KEY[hyb[j][2]], int(B.umask[i].sum()))) + 50
        return ids

    def seed_population(self, n_total=10_000, species=None):
        keys = species or [s.key for s in self.sp]
        per = np.full(len(keys), n_total // len(keys)); per[: n_total - per.sum()] += 1
        for k, c in zip(keys, per):
            self.spawn(k, int(c), self.t0, kind=0, gen=0)

    @property
    def alive(self):
        B = self.bots
        return np.flatnonzero(B.died[:B.n] < 0)

    # ------------------------------------------------------------------ one trading day
    def _targets(self, idx, t):
        B, m, F = self.bots, self.m, self.F
        W = np.zeros((len(idx), m.A))
        allowed = B.umask[idx] & m.avail[t][None, :]
        sp_of = B.species[idx]
        for s in np.unique(sp_of):
            if s < 0:
                continue
            sel = np.flatnonzero(sp_of == s)
            spc = self.sp[s]; rows = B.row[idx[sel]]
            tab = self.tables[spc.key]
            prm = {g: v[rows].copy() for g, v in tab.items()}
            if getattr(spc, "needs_tax", False):
                ids = idx[sel]
                w = spc.target(F, t, allowed[sel], prm, dict(w=B.w[ids], C=B.tx_C[ids], E=B.equity[ids], loss_day=B.tx_lossday[ids]))
                tab["swap_t"][rows] = prm["swap_t"]
            else:
                w = spc.target(F, t, allowed[sel], prm)
            if "state" in prm:
                tab["state"][rows] = prm["state"]
            W[sel] = w if spc.shorts else np.maximum(w, 0)
        hy = np.flatnonzero(sp_of < 0)
        for h in hy:
            a_key, a_row, b_key, b_row, alpha = B.hyb[idx[h]]
            al = allowed[h:h + 1]
            out = 0
            for key, row, wt in ((a_key, a_row, alpha), (b_key, b_row, 1 - alpha)):
                spc = BY_KEY[key]; tab = self.tables[key]
                prm = {g: v[[row]].copy() for g, v in tab.items()}
                if getattr(spc, "needs_tax", False):
                    i_ = idx[h:h + 1]
                    w = spc.target(F, t, al, prm, dict(w=B.w[i_], C=B.tx_C[i_], E=B.equity[i_], loss_day=B.tx_lossday[i_]))
                    tab["swap_t"][[row]] = prm["swap_t"]
                else:
                    w = spc.target(F, t, al, prm)
                if "state" in prm:
                    tab["state"][row] = prm["state"][0]
                out = out + wt * (w if spc.shorts else np.maximum(w, 0))
            W[h] = out[0]
        return np.nan_to_num(W)

    def step(self, t):
        B, m = self.bots, self.m
        a = self.alive
        if len(a) == 0:
            return
        r, c = m.rets[t], m.cash[t]
        w = B.w[a]
        if self._dist_any is not None and self._dist_any[t]:
            dd = np.clip(w, 0, None) * m.dist[t][None, :] * B.equity[a][:, None]          # cash paid on yesterday's holdings
            B.tx_dq[a] += dd[:, m.qualified].sum(1); B.tx_do[a] += dd[:, ~m.qualified].sum(1)
        net = w.sum(1); longs = np.clip(w, 0, None).sum(1); shorts = -np.clip(w, None, 0).sum(1)
        pr = w @ r + (1 - net) * c - shorts * BORROW / 252 - np.maximum(longs - 1, 0) * (c + FINANCING / 252)
        eq = B.equity[a] * (1 + pr)
        daily_exp = B.exp_m[a] * 12 / 252
        eq -= daily_exp
        B.expenses[a] += daily_exp
        grow = 1 + w @ r + (1 - net) * c
        with np.errstate(all="ignore"):
            B.w[a] = np.where(grow[:, None] > 0, w * (1 + r)[None, :] / grow[:, None], 0)
        B.equity[a] = eq
        B.peak[a] = np.maximum(B.peak[a], eq)
        B.days[a] += 1; B.gross_sum[a] += np.abs(w).sum(1); B.short_sum[a] += shorts
        g = np.abs(w).sum(1, keepdims=True)
        B.hhi_sum[a] += np.where(g[:, 0] > 0, ((np.abs(w) / np.where(g > 0, g, 1)) ** 2).sum(1), 0)
        dead = a[(eq <= 0) | (eq < INSOLVENT_MONTHS * B.exp_m[a])]
        if len(dead):
            B.died[dead] = t
            B.cause[dead] = np.where(B.equity[dead] <= 0, 2, 1)
            B.equity[dead] = np.maximum(B.equity[dead], 0); B.w[dead] = 0
        a = a[B.died[a] < 0]
        if t > self.t0 and m.dates[t][:4] != m.dates[t - 1][:4]:
            self._tax_year(t)                                  # last year's tax bill, paid on the first trading day
        due = a[((t - B.born[a]) % np.maximum(B.P[a], 1)) == B.phase[a] % np.maximum(B.P[a], 1)]
        if t >= self.t_end or len(due) == 0:
            return
        T = self._targets(due, t)
        T = np.clip(T, -B.maxpos[due, None], B.maxpos[due, None])
        S = self.F.cov_at(63, t)
        if S is not None:
            Sx = np.nan_to_num(S.astype(np.float64))
            pv = np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", T, Sx, T), 0))
            vt = B.vt[due]
            scale = np.where((vt > 0) & (pv > 1e-6), np.minimum(vt / np.maximum(pv, 1e-6), 2.0), 1.0)
            T *= scale[:, None]
        dd = B.equity[due] / B.peak[due] - 1
        T *= np.where((B.ds[due] > 0) & (dd < -B.ds[due]), 0.5, 1.0)[:, None]
        gsum = np.abs(T).sum(1)
        T *= np.where(gsum > B.gross[due], B.gross[due] / np.maximum(gsum, 1e-12), 1.0)[:, None]
        dW = T - B.w[due]
        turn = np.abs(dW).sum(1)
        trade = turn > B.band[due]
        if not trade.any():
            return
        due, T, dW, turn = due[trade], T[trade], dW[trade], turn[trade]
        n_assets = (np.abs(dW) > 1e-4).sum(1)
        cost = B.equity[due] * (np.abs(dW) @ m.cost) + COMMISSION * n_assets
        B.equity[due] -= cost; B.trade_cost[due] += cost; B.turnover[due] += turn; B.n_trades[due] += n_assets
        self._tax_trades(due, B.w[due], T, t)
        B.w[due] = T

    # ------------------------------------------------------------------ after-tax shadow account
    def _tax_trades(self, ids, W0, W1, t):
        """Realised gains at average cost, short/long term by average holding time, and the wash-sale rule: a loss on a
        long position is disallowed (added to the cost of the shares still or newly held) when the same fund was bought
        within 30 days before the sale (shares still held) or is bought back within 30 days after it."""
        B = self.bots
        E = B.equity[ids][:, None]
        V0, V1 = W0 * E, W1 * E
        C = B.tx_C[ids]; acq = B.tx_acq[ids].astype(np.float64)
        lastbuy = B.tx_lastbuy[ids]; lossday = B.tx_lossday[ids]; lossamt = B.tx_lossamt[ids].copy(); losslt = B.tx_losslt[ids]
        same = np.sign(V0) == np.sign(V1)
        with np.errstate(all="ignore"):
            f = np.where(V0 != 0, np.where(same, np.where(np.abs(V1) < np.abs(V0), 1 - V1 / V0, 0.0), 1.0), 0.0)
        f = np.clip(np.nan_to_num(f), 0.0, 1.0)
        realized = f * (V0 - C)
        long0 = V0 > 0
        is_lt = long0 & ((t - acq) >= LT_DAYS)                 # short sales are always short-term
        Ca = C * (1 - f)
        w1 = (realized < 0) & long0 & (f < 1) & ((t - lastbuy) <= WASH_DAYS)
        dis1 = np.where(w1, -realized, 0.0)
        Ca = Ca + dis1
        realized = np.where(w1, 0.0, realized)
        st_add = np.where(is_lt, 0.0, realized).sum(1); lt_add = np.where(is_lt, realized, 0.0).sum(1)
        harv = np.where(realized < 0, -realized, 0.0).sum(1)
        rec = (realized < 0) & long0
        lossamt = np.where(rec, np.where((t - lossday) <= WASH_DAYS, lossamt, 0.0) - realized, lossamt)
        lossday = np.where(rec, t, lossday); losslt = np.where(rec, is_lt, losslt)
        buy = np.where(same, np.where(np.abs(V1) > np.abs(V0), V1 - V0, 0.0), V1)
        rebuy = (buy > 0) & (lossamt > 0) & ((t - lossday) <= WASH_DAYS)
        dis2 = np.where(rebuy, lossamt, 0.0)
        st_add += np.where(losslt, 0.0, dis2).sum(1); lt_add += np.where(losslt, dis2, 0.0).sum(1)
        Ca = Ca + dis2
        lossamt = np.where(rebuy, 0.0, lossamt)
        newC = Ca + buy
        with np.errstate(all="ignore"):
            acq = np.where(buy > 0, np.where(newC > 0, (acq * np.maximum(Ca, 0) + t * buy) / np.where(newC > 0, newC, 1.0), t), acq)
        newC = np.where(V1 == 0, 0.0, newC)
        B.tx_C[ids] = newC; B.tx_acq[ids] = acq; B.tx_lastbuy[ids] = np.where(buy > 0, t, lastbuy)
        B.tx_lossday[ids] = lossday; B.tx_lossamt[ids] = lossamt; B.tx_losslt[ids] = losslt
        B.tx_st[ids] += st_add; B.tx_lt[ids] += lt_add
        B.tx_wash[ids] += (dis1 + dis2).sum(1); B.tx_harv[ids] += harv

    def _tax_year(self, t):
        """Net the year's short- and long-term results with carried losses; tax distributions; up to $3,000 of net loss
        offsets salary at the short-term rate; the rest carries forward. Paid from the after-tax account."""
        B = self.bots
        a = np.flatnonzero(B.died[:B.n] < 0)
        if len(a) == 0:
            return
        E, rho = B.equity[a], B.tx_rho[a]
        ST, LT = B.tx_st[a] + B.tx_cst[a], B.tx_lt[a] + B.tx_clt[a]
        z = np.zeros(len(a))
        net = ST + LT
        both = (ST >= 0) & (LT >= 0); c2 = (ST < 0) & (LT >= 0); c3 = (ST >= 0) & (LT < 0); c4 = (ST < 0) & (LT < 0)
        tst = np.where(both, ST, np.where(c3 & (net >= 0), net, z))
        tlt = np.where(both, LT, np.where(c2 & (net >= 0), net, z))
        lst = np.where(c2 & (net < 0), -net, np.where(c4, -ST, z))
        llt = np.where(c3 & (net < 0), -net, np.where(c4, -LT, z))
        tax = TAX_ST * tst + TAX_LT * tlt + TAX_LT * B.tx_dq[a] + TAX_ST * B.tx_do[a]
        used_real = np.minimum(TAX_OFFSET, rho * (lst + llt))
        credit = TAX_ST * used_real
        used = np.divide(used_real, rho, out=np.zeros_like(rho), where=rho > 0)
        use_st = np.minimum(lst, used); use_lt = used - use_st
        B.tx_cst[a] = -(lst - use_st); B.tx_clt[a] = -(llt - use_lt)
        ok = E > 0
        frac = np.divide(tax, E, out=np.zeros_like(E), where=ok); cr = np.divide(credit, E, out=np.zeros_like(E), where=ok)
        B.tx_rho[a] = np.where(ok, np.maximum(rho * (1 - frac) + cr, 0.0), rho)
        B.tx_paid[a] += rho * tax; B.tx_credit[a] += credit
        B.tx_st[a] = 0.0; B.tx_lt[a] = 0.0; B.tx_dq[a] = 0.0; B.tx_do[a] = 0.0

    def liquidation_value(self, ids, t=None):
        """After-tax wealth if each bot sold everything at the end: unrealised and this year's results netted with
        carried losses (no $3,000 offset), dividends of the unfinished year taxed."""
        B = self.bots
        t = self.t_end if t is None else t
        E = B.equity[ids]; rho = B.tx_rho[ids]
        V = B.w[ids] * E[:, None]; C = B.tx_C[ids]
        unr = V - C
        lt_mask = (V > 0) & ((t - B.tx_acq[ids]) >= LT_DAYS)
        ST = np.where(lt_mask, 0.0, unr).sum(1) + B.tx_st[ids] + B.tx_cst[ids]
        LT = np.where(lt_mask, unr, 0.0).sum(1) + B.tx_lt[ids] + B.tx_clt[ids]
        net = ST + LT
        tst = np.where((ST >= 0) & (LT >= 0), ST, np.where((ST >= 0) & (LT < 0) & (net >= 0), net, 0.0))
        tlt = np.where((ST >= 0) & (LT >= 0), LT, np.where((ST < 0) & (LT >= 0) & (net >= 0), net, 0.0))
        tax = TAX_ST * tst + TAX_LT * tlt + TAX_LT * B.tx_dq[ids] + TAX_ST * B.tx_do[ids]
        return rho * np.maximum(E - tax, 0.0)

    # ------------------------------------------------------------------ census, selection, reproduction
    def snapshot(self, t):
        self.meq[t] = self.bots.equity[: self.bots.n].copy()
        self.meq_at[t] = (self.bots.equity * self.bots.tx_rho)[: self.bots.n].copy()

    def monthly(self, ids, upto, after_tax=False):
        """Monthly equity (rows: month-ends <= upto) for given bots; nan before birth / after death."""
        src = self.meq_at if after_tax else self.meq
        mes = [t for t in self.month_end if t <= upto and t in src]
        M = np.full((len(mes), len(ids)), np.nan)
        B = self.bots
        for k, t in enumerate(mes):
            snap = src[t]
            v = np.where(ids < len(snap), snap[np.minimum(ids, len(snap) - 1)], np.nan)
            born, died = B.born[ids], B.died[ids]
            M[k] = np.where((born <= t) & ((died < 0) | (died >= t)), v, np.nan)
        return np.array(mes), M

    def evaluate(self, ids, upto, since=None):
        from .metrics import bot_metrics
        mes, M = self.monthly(ids, upto)
        if since is not None:
            keep = mes >= since
            mes, M = mes[keep], M[keep]
        cash_m = np.array([np.prod(1 + self.m.cash[max(a + 1, 0):b + 1]) - 1 for a, b in zip(np.r_[mes[0] - 21 if len(mes) else 0, mes[:-1]], mes)]) if len(mes) else np.array([])
        B = self.bots
        days = np.maximum(B.days[ids], 1)
        extra = dict(gross=B.gross_sum[ids] / days, hhi=B.hhi_sum[ids] / days, short=B.short_sum[ids] / days)
        return bot_metrics(M, cash_m, extra)

    def census(self, t):
        from .metrics import score_bots, bh_fdr
        B, rng = self.bots, self.rng
        a = self.alive
        last = self.census_log[-1]["t"] if self.census_log else self.t0
        born_since = int(((B.born[:B.n] > last) & (B.born[:B.n] <= t)).sum())
        died_since = np.flatnonzero((B.died[:B.n] > last) & (B.died[:B.n] <= t))
        crit = B.equity[a] < CRITICAL * START_CAPITAL
        B.crit[a] = np.where(crit, B.crit[a] + 1, 0)
        out = a[B.crit[a] >= 2]
        if len(out):
            B.died[out] = t; B.cause[out] = 3; B.w[out] = 0
            died_since = np.union1d(died_since, out)
        a = self.alive
        age_y = (t - B.born[a]) / 252
        elig = a[age_y >= 1.9]
        rec = {"t": t, "date": self.m.dates[t], "generation": self.generation, "alive": int(len(a)), "born": born_since, "died": int(len(died_since)),
               "total_ever": int(B.n), "capital": float(B.equity[a].sum()), "eligible": int(len(elig))}
        # mutation outcomes for the window that just ended: child vs its parent over the same days
        for mu in self.mutation_log:
            if mu.get("child_ret") is None and mu["t_born"] == last:
                c, p = mu["child"], mu["parent"]
                mu["child_ret"] = self._window_return(c, last, t); mu["parent_ret"] = self._window_return(p, last, t)
        parents_rec = {}
        if len(elig) and t < self.t_hold and not self.null:
            met = self.evaluate(elig, t)
            sc = score_bots(met)
            sig = bh_fdr(met["p"], 0.10)
            order = np.argsort(-sc)
            top = order[: max(1, int(0.10 * len(order)))]
            top = top[met["sharpe"][top] > 0]
            rec.update(score_top=float(np.median(sc[top])) if len(top) else None, significant=int(sig.sum()))
            room = min(self.lim.max_births, self.lim.max_active - len(a), self.lim.max_total - B.n)
            if room > 0 and len(top):
                self.generation += 1
                n_h, n_x = int(room * 0.20), int(room * 0.05)
                n_m = room - n_h - n_x
                wts = np.linspace(1.0, 0.2, len(top)); wts /= wts.sum()
                pidx = elig[top[rng.choice(len(top), n_m, p=wts)]]
                self._breed(pidx, t)
                self._hybrids(elig[top], wts, n_h, t)
                exp_keys = rng.choice([s.key for s in self.sp], n_x)
                for k in np.unique(exp_keys):
                    self.spawn(k, int((exp_keys == k).sum()), t, kind=2, gen=self.generation)
            parents_rec = {"parents": int(len(set(pidx.tolist()))) if room > 0 and len(top) else 0}
        if len(elig) and t >= self.t_hold and not getattr(self, "frozen", None) and not self.null:
            self.freeze(elig, t - 1)
            rec["candidates"] = int(len(self.frozen["candidates"]))
        rec.update(parents_rec)
        rec["species_alive"] = {s.key: int((B.species[a] == i).sum()) for i, s in enumerate(self.sp)}
        rec["species_alive"][HYBRID] = int((B.species[a] < 0).sum())
        rec["wall_s"] = round(self.wall, 1); rec["rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
        self.census_log.append(rec)
        return rec

    def freeze(self, elig, upto):
        """At the start of the sealed period: pick research candidates using data up to `upto` only."""
        from .metrics import score_bots, bh_fdr, deflated_sharpe
        met = self.evaluate(elig, upto)
        sc = score_bots(met)
        sig = bh_fdr(met["p"], 0.10)
        dsr = deflated_sharpe(met["sharpe"], met["months"], max(int(self.bots.n), 2))
        ok = sig & (dsr > 0.95) & (met["months"] >= 48) & (met["luck"] <= 0.5) & (met["maxdd"] > -0.5)
        order = np.argsort(-sc)
        cands = [int(elig[i]) for i in order if ok[i]][:200]
        self.frozen = {"t": int(upto), "date": self.m.dates[upto], "candidates": cands, "evaluated": int(len(elig)),
                       "trials": int(self.bots.n), "significant": int(sig.sum()), "dsr95": int((dsr > 0.95).sum()),
                       "pre": {int(elig[i]): {k: float(v[i]) for k, v in met.items()} | {"score": float(sc[i]), "dsr": float(dsr[i])} for i in order[:400]}}

    def _window_return(self, i, t_a, t_b):
        mes = sorted(k for k in self.meq if t_a <= k <= t_b)
        if not mes:
            return None
        s0, s1 = self.meq[mes[0]], self.meq[mes[-1]]
        if i >= len(s0) or s0[i] <= 0:
            return None
        e1 = s1[i] if i < len(s1) else np.nan
        d = self.bots.died[i]
        if d >= 0 and d <= t_b:
            e1 = 0.0 if self.bots.cause[i] == 2 else self.bots.equity[i]
        return float(e1 / s0[i] - 1)

    def _breed(self, pidx, t):
        B, rng = self.bots, self.rng
        for s in np.unique(B.species[pidx]):
            par = pidx[B.species[pidx] == s]
            if int(s) < 0:
                for p in par:                                   # hybrids breed as hybrids with a jittered blend
                    a_key, a_row, b_key, b_row, al = B.hyb[p]
                    ra = self._add_rows(a_key, {g: v[[a_row]] for g, v in self.tables[a_key].items()})[0]
                    rb = self._add_rows(b_key, {g: v[[b_row]] for g, v in self.tables[b_key].items()})[0]
                    alpha = float(np.clip(al + rng.normal(0, 0.1), 0.1, 0.9))
                    gm = self._mut_generic(np.array([p]), rng); gm.pop("_changed")
                    self.spawn(HYBRID, 1, t, kind=1, gen=self.generation, generic=gm, masks=B.umask[[p]],
                               parents=[(p, -1)], muts=[["alpha"]], hyb=[(a_key, ra, b_key, rb, alpha)])
                continue
            spc = self.sp[s]; tab = self.tables[spc.key]
            new_rows, muts = {g: [] for g in tab}, []
            for p in par:
                row = {g: v[B.row[p]] for g, v in tab.items()}
                q, changed = spc.mutate(row, rng)
                for g in tab:
                    new_rows[g].append(q.get(g, row[g]) if g != "state" else 0.0)
                muts.append(changed)
            gen_ = self._mut_generic(par, rng)
            masks = B.umask[par].copy()
            for j in range(len(par)):
                if rng.random() < 0.3:                          # mutate the universe: flip one asset in or out
                    pool = np.flatnonzero(np.isin(np.array(self.m.cls), spc.classes)) if spc.classes else np.arange(self.m.A)
                    k = rng.choice(pool); masks[j, k] = ~masks[j, k]; muts[j].append("universe")
                if not masks[j].any():
                    masks[j] = B.umask[par[j]]
                muts[j] += gen_["_changed"][j]
            gen_.pop("_changed")
            ids = self.spawn(spc.key, len(par), t, kind=0, gen=self.generation, params={g: np.array(v) for g, v in new_rows.items()},
                             generic=gen_, masks=masks, parents=[(p, -1) for p in par], muts=muts)
            for c, p, mu in zip(ids, par, muts):
                self.mutation_log.append({"child": int(c), "parent": int(p), "genes": mu, "species": spc.key, "t_born": t})

    def _mut_generic(self, par, rng):
        B = self.bots; n = len(par)
        out = dict(P=B.P[par].copy(), gross=B.gross[par].copy(), vt=B.vt[par].copy(), ds=B.ds[par].copy(), maxpos=B.maxpos[par].copy(), band=B.band[par].copy())
        changed = [[] for _ in range(n)]
        for j in range(n):
            for g, sd, lo, hi in (("gross", 0.15, 0.3, 2.0), ("vt", 0.03, 0.0, 0.3), ("ds", 0.05, 0.0, 0.5), ("maxpos", 0.1, 0.1, 1.0), ("band", 0.01, 0.0, 0.1)):
                if rng.random() < 0.25:
                    out[g][j] = float(np.clip(out[g][j] + rng.normal(0, sd), lo, hi)); changed[j].append(g)
            if rng.random() < 0.15:
                out["P"][j] = int(rng.choice([1, 5, 21, 63])); changed[j].append("rebalance")
            si = B.species[par[j]]
            spx = self.sp[si] if si >= 0 else None
            fixed = getattr(spx, "fixed_generic", None) if spx is not None else None
            if fixed:                                        # a sleeper stays a sleeper: only its sleep length can change
                for k_, v in fixed.items():
                    out[k_][j] = v
                if out["P"][j] not in spx.rebal:
                    out["P"][j] = int(rng.choice(spx.rebal))
                changed[j] = [c for c in changed[j] if c not in fixed]
        out["_changed"] = changed
        return out

    def _hybrids(self, pool, wts, n, t):
        B, rng = self.bots, self.rng
        made = 0
        tries = 0
        while made < n and tries < n * 20:
            tries += 1
            a, b = pool[rng.choice(len(pool), 2, p=wts)]
            if B.species[a] < 0 or B.species[b] < 0 or B.species[a] == B.species[b]:
                continue
            ka, kb = self.sp[B.species[a]].key, self.sp[B.species[b]].key
            ra = self._add_rows(ka, {g: v[[B.row[a]]] for g, v in self.tables[ka].items()})[0]
            rb = self._add_rows(kb, {g: v[[B.row[b]]] for g, v in self.tables[kb].items()})[0]
            gen_ = {g: np.array([getattr(B, g)[a] if rng.random() < 0.5 else getattr(B, g)[b]]) for g in ("P", "gross", "vt", "ds", "maxpos", "band")}
            mask = (B.umask[a] | B.umask[b])[None, :]
            ids = self.spawn(HYBRID, 1, t, kind=1, gen=self.generation, generic=gen_, masks=mask, parents=[(a, b)], muts=[["hybrid"]],
                             hyb=[(ka, ra, kb, rb, float(rng.uniform(0.3, 0.7)))])
            if len(ids):
                self.mutation_log.append({"child": int(ids[0]), "parent": int(a), "parent2": int(b), "genes": ["hybrid"], "species": HYBRID, "t_born": t})
            made += 1

    # ------------------------------------------------------------------ run with checkpoints
    def run(self, until=None, checkpoint_dir: Path | None = None, verbose=True):
        until = self.t_end if until is None else until
        tick = time.time()
        me_set = set(self.month_end)
        cs = set(self.census_t)
        while self.t <= until:
            t = self.t
            self.step(t)
            if t in me_set:
                self.snapshot(t)
            if t in cs:
                rec = self.census(t)
                if verbose:
                    print(f"census {rec['date']}: alive {rec['alive']}, born {rec['born']}, died {rec['died']}, total {rec['total_ever']}, "
                          f"gen {rec['generation']}, {rec['wall_s']}s, rss {rec['rss_gb']}GB", flush=True)
            self.t += 1                                      # advance before saving, so a resume starts on the next day
            if t in cs and checkpoint_dir:
                self.save(Path(checkpoint_dir) / "checkpoint.pkl")
            self.wall += time.time() - tick; tick = time.time()
            if self.wall > self.lim.max_seconds:
                print("time limit reached - checkpoint saved, resume with --resume"); break
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6 > self.lim.max_rss_gb:
                print("memory limit reached - checkpoint saved"); break
        if checkpoint_dir:
            self.save(Path(checkpoint_dir) / "checkpoint.pkl")

    def __getstate__(self):
        st = dict(self.__dict__)
        st["sp"] = [s.key for s in self.sp]                 # species are code, not state
        return st

    def __setstate__(self, st):
        st["sp"] = [NULL if k == NULL.key else BY_KEY[k] for k in st["sp"]]
        self.__dict__.update(st)

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        m, F = self.m, self.F
        self.m = self.F = None
        tmp = path.with_suffix(".tmp")
        with tmp.open("wb") as f:
            pickle.dump(self, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(path)
        self.m, self.F = m, F

    @staticmethod
    def load(path: Path, m, F):
        with Path(path).open("rb") as f:
            e = pickle.load(f)
        e.m, e.F = m, F
        return e
