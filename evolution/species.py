"""
Financial species: how a bot turns the shared market panel into target weights.

Each species has a parameter sampler (its DNA genes), a mutation rule and a vectorized `target` that returns
weights for every due bot of that species at once (n x A). 27 of the 30 requested species are simulated on real
price data. Three are NOT simulated because no point-in-time data exists here, and they are reported as such
rather than faked: earnings traders, news-driven traders and fundamental analysts. Value and sentiment are
price-based proxies (long-term reversal; VIX), and say so in their description.
"""
from __future__ import annotations

import numpy as np

from .features import MOM, MA, Z, VOL, DON, COV

NOT_SIMULATED = {
    "earnings": "Earnings traders: needs point-in-time earnings dates, estimates and surprises (not available)",
    "news": "News-driven traders: needs a timestamped news archive (not available)",
    "fundamental": "Fundamental analysts: needs point-in-time company financial statements (not available)",
}


def _pick(rng, opts, n):
    return np.asarray(opts)[rng.integers(0, len(opts), n)]


def _panel(dct, Ls, t):
    """n x A matrix of indicator dct[L][t] for each bot's own L."""
    Ls = np.asarray(Ls)
    out = np.empty((len(Ls), next(iter(dct.values())).shape[1]), dtype=np.float32)
    for L in np.unique(Ls):
        out[Ls == L] = dct[int(L)][t]
    return out


def _topk(score, k, allowed, min_score=None):
    """Equal weights on the k best allowed assets (score finite and above min_score)."""
    s = np.where(allowed & np.isfinite(score), score, -np.inf)
    if min_score is not None:
        s = np.where(s > min_score[:, None], s, -np.inf)
    order = np.argsort(-s, axis=1)
    w = np.zeros_like(score, dtype=np.float64)
    rows = np.arange(len(score))
    kmax = int(np.max(k)) if len(k) else 0
    for j in range(kmax):
        col = order[:, j]
        ok = (j < k) & np.isfinite(s[rows, col])
        w[rows[ok], col[ok]] = 1.0
    cnt = w.sum(1, keepdims=True)
    return np.divide(w, cnt, out=np.zeros_like(w), where=cnt > 0)


def _invvol(w, F, t):
    v = F.vol[63][t].astype(np.float64)
    iv = np.where(np.isfinite(v) & (v > 0), 1 / np.maximum(v, 0.02), 0)
    x = np.abs(w) * iv[None, :]
    tot = np.abs(w).sum(1, keepdims=True)
    s = x.sum(1, keepdims=True)
    return np.sign(w) * np.divide(x * tot, s, out=np.zeros_like(x), where=s > 0)


class Species:
    key = ""; title = ""; classes = (); rebal = (21,); complexity = 25; premium = False; shorts = False
    desc = ""

    def sample(self, rng, n):
        return {}

    def mutate(self, p, rng):
        """p: dict of scalars -> mutated copy and list of changed gene names."""
        q, changed = dict(p), []
        for g in self.genes():
            if rng.random() < 0.35:
                q[g] = self.sample(rng, 1)[g][0]
                changed.append(g)
        return q, changed

    def genes(self):
        return list(self.sample(np.random.default_rng(0), 1).keys())

    def target(self, F, t, allowed, p):
        raise NotImplementedError


# ------------------------------------------------------------------ species
class Momentum(Species):
    key, title = "momentum", "Momentum traders"
    classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (5, 21, 63)
    desc = "Buy what has risen most over a lookback; optional absolute filter (must be rising)."

    def sample(self, rng, n):
        return {"L": _pick(rng, MOM[2:9], n), "k": rng.integers(1, 6, n), "absf": rng.random(n) < 0.6, "ivol": rng.random(n) < 0.5}

    def target(self, F, t, allowed, p):
        s = _panel(F.mom, p["L"], t)
        w = _topk(s, p["k"], allowed, np.where(p["absf"], 0.0, -np.inf))
        return np.where(p["ivol"][:, None], _invvol(w, F, t), w)


class Growth(Momentum):
    key, title = "growth", "Growth investors"; classes = ("style", "sector")
    desc = "Momentum restricted to growth assets (growth index, Nasdaq-100, technology, semiconductors, consumer discretionary)."
    GROWTH = {"VIGRX", "QQQ", "FSPTX", "FSELX", "FSCPX"}

    def sample(self, rng, n):
        return {"L": _pick(rng, [126, 189, 252, 378], n), "k": rng.integers(1, 4, n), "absf": rng.random(n) < 0.7, "ivol": rng.random(n) < 0.3}


class Value(Species):
    key, title = "value", "Value investors (price proxy)"; classes = ("broad", "style", "sector", "dividend"); rebal = (21, 63, 252)
    desc = "Price-based value proxy: buy the assets that fell most over 3-5 years (long-term reversal); optional trend confirmation. No fundamentals."

    def sample(self, rng, n):
        return {"L": _pick(rng, [756, 1008, 1260], n), "k": rng.integers(1, 5, n), "conf": rng.random(n) < 0.5}

    def target(self, F, t, allowed, p):
        s = -_panel(F.mom, p["L"], t)
        ok = allowed & np.where(p["conf"][:, None], F.ma[200][t][None, :] > 0, True)
        return _topk(s, p["k"], ok)


class Quant(Species):
    key, title = "quant", "Quantitative traders"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (5, 21)
    complexity = 60
    desc = "Random linear blends of standardized signals (momentum, low volatility, short-term reversal); long the top k."

    def sample(self, rng, n):
        return {"a": rng.normal(0, 1, n), "b": rng.normal(0, 1, n), "c": rng.normal(0, 1, n), "L1": _pick(rng, MOM[3:8], n),
                "L2": _pick(rng, [10, 20, 40], n), "k": rng.integers(1, 6, n)}

    def target(self, F, t, allowed, p):
        def zs(x):
            x = np.where(allowed, x, np.nan)
            mu, sd = np.nanmean(x, 1, keepdims=True), np.nanstd(x, 1, keepdims=True)
            return np.nan_to_num((x - mu) / np.where(sd > 0, sd, 1))
        with np.errstate(all="ignore"):
            s = p["a"][:, None] * zs(_panel(F.mom, p["L1"], t)) + p["b"][:, None] * zs(-np.repeat(F.vol[63][t][None], len(p["k"]), 0)) \
                + p["c"][:, None] * zs(-_panel(F.mom, p["L2"], t))
        return _topk(s, p["k"], allowed)


class MultiFactor(Species):
    key, title = "multifactor", "Multi-factor investors"; classes = ("broad", "style", "sector", "dividend"); rebal = (21, 63); complexity = 50
    desc = "Positive blend of momentum, low volatility and value (reversal); inverse-volatility weights."

    def sample(self, rng, n):
        d = rng.dirichlet([1, 1, 1], n)
        return {"wm": d[:, 0], "wv": d[:, 1], "wr": d[:, 2], "k": rng.integers(2, 7, n)}

    def target(self, F, t, allowed, p):
        n = len(p["k"])
        def zs(x):
            x = np.where(allowed, x, np.nan)
            mu, sd = np.nanmean(x, 1, keepdims=True), np.nanstd(x, 1, keepdims=True)
            return np.nan_to_num((x - mu) / np.where(sd > 0, sd, 1))
        with np.errstate(all="ignore"):
            s = p["wm"][:, None] * zs(np.repeat(F.mom[252][t][None], n, 0)) + p["wv"][:, None] * zs(-np.repeat(F.vol[252][t][None], n, 0)) \
                + p["wr"][:, None] * zs(-np.repeat(F.mom[1008][t][None], n, 0))
        return _invvol(_topk(s, p["k"], allowed), F, t)


class Technical(Species):
    key, title = "technical", "Technical analysts"; classes = ("broad", "style", "sector", "bond", "commodity"); rebal = (1, 5, 21)
    desc = "Chart rules on each asset: moving-average crossover, breakout near an N-day high, or oversold bounce."

    def sample(self, rng, n):
        return {"rule": rng.integers(0, 3, n), "fast": _pick(rng, [10, 20, 50], n), "slow": _pick(rng, [100, 150, 200, 250], n),
                "D": _pick(rng, DON, n), "near": rng.uniform(0.0, 0.03, n), "Lz": _pick(rng, [5, 10, 20], n), "thr": rng.uniform(0.8, 2.2, n)}

    def target(self, F, t, allowed, p):
        ma_cross = _panel(F.ma, p["slow"], t) > _panel(F.ma, p["fast"], t)
        brk = _panel(F.hi, p["D"], t) > -p["near"][:, None]
        rsi = _panel(F.z, p["Lz"], t) < -p["thr"][:, None]
        sig = np.where(p["rule"][:, None] == 0, ma_cross, np.where(p["rule"][:, None] == 1, brk, rsi)) & allowed
        cnt = sig.sum(1, keepdims=True)
        return np.divide(sig.astype(float), cnt, out=np.zeros(sig.shape), where=cnt > 0)


class MeanReversion(Species):
    key, title = "meanrev", "Mean reversion traders"; classes = ("broad", "style", "sector", "bond", "commodity", "fx"); rebal = (1, 5)
    shorts = True; desc = "Buy assets stretched far below their short-term average; optionally short those far above."

    def sample(self, rng, n):
        return {"L": _pick(rng, Z, n), "thr": rng.uniform(0.6, 2.5, n), "short": rng.random(n) < 0.3, "k": rng.integers(1, 6, n)}

    def target(self, F, t, allowed, p):
        z = _panel(F.z, p["L"], t)
        lo = _topk(-z, p["k"], allowed & (z < -p["thr"][:, None]))
        hi = _topk(z, p["k"], allowed & (z > p["thr"][:, None]))
        return lo - np.where(p["short"][:, None], hi * 0.5, 0)


class StatArb(Species):
    key, title = "statarb", "Statistical arbitrage"; classes = ("broad", "style", "sector", "dividend", "bond"); rebal = (1, 5)
    shorts = True; complexity = 75
    desc = "Pairs trading: when the price ratio of two related assets stretches, short the rich one and buy the cheap one."

    def sample(self, rng, n):
        return {"L": _pick(rng, [20, 40, 60, 120], n), "entry": rng.uniform(1.0, 2.5, n), "exit": rng.uniform(0.0, 0.8, n),
                "pi": rng.integers(0, 10 ** 6, n), "state": np.zeros(n)}

    def target(self, F, t, allowed, p):
        m = F.m
        n, A = len(p["L"]), m.A
        w = np.zeros((n, A))
        for b in range(n):
            ok = np.flatnonzero(allowed[b])
            if len(ok) < 2:
                continue
            i, j = ok[p["pi"][b] % len(ok)], ok[(p["pi"][b] // len(ok)) % len(ok)]
            if i == j:
                j = ok[(np.searchsorted(ok, i) + 1) % len(ok)]
            L = int(p["L"][b])
            x = np.log(m.prices[t - L + 1:t + 1, i] / m.prices[t - L + 1:t + 1, j])
            if not np.all(np.isfinite(x)) or x.std() == 0:
                continue
            z = (x[-1] - x.mean()) / x.std()
            st = p["state"][b]
            if abs(z) > p["entry"][b]:
                st = -np.sign(z)
            elif abs(z) < p["exit"][b]:
                st = 0.0
            p["state"][b] = st
            w[b, i], w[b, j] = 0.5 * st, -0.5 * st
        return w


class Macro(Species):
    key, title = "macro", "Macroeconomic traders"; classes = ("broad", "bond", "commodity"); rebal = (21, 63); premium = True
    desc = "Risk-on/off from the yield curve, rate direction, the dollar and the equity trend; risk-on buys stocks, risk-off bonds/gold."

    def sample(self, rng, n):
        d = rng.dirichlet([1, 1, 1, 1], n)
        return {"w1": d[:, 0], "w2": d[:, 1], "w3": d[:, 2], "w4": d[:, 3], "s0": rng.uniform(-0.5, 1.0, n), "Lr": _pick(rng, [63, 126, 252], n),
                "gold": rng.uniform(0, 0.6, n)}

    def target(self, F, t, allowed, p):
        m, n = F.m, len(p["s0"])
        sy = {s: m.symbols.index(s) for s in ("VFINX", "VGTSX", "VFITX", "VUSTX", "GC=F", "DX-Y.NYB") if s in m.symbols}
        eq_tr = np.sign(F.mom[252][t][sy["VFINX"]]) if np.isfinite(F.mom[252][t][sy["VFINX"]]) else 0
        dx = np.sign(F.mom[126][t][sy["DX-Y.NYB"]]) if np.isfinite(F.mom[126][t][sy["DX-Y.NYB"]]) else 0
        slope = F.slope[t]
        score = (p["w1"] * np.sign(np.nan_to_num(slope) - p["s0"]) - p["w2"] * np.sign(np.nan_to_num(_panel({L: F.d_tnx[L][:, None] for L in (63, 126, 252)}, p["Lr"], t)[:, 0]))
                 + p["w3"] * eq_tr - p["w4"] * dx)
        w = np.zeros((n, m.A))
        on = score > 0
        for s, frac in (("VFINX", 0.7), ("VGTSX", 0.3)):
            if s in sy:
                w[on, sy[s]] = frac
        g = p["gold"]
        for s, frac in (("VFITX", 0.6), ("VUSTX", 0.4)):
            if s in sy:
                w[~on, sy[s]] = frac * (1 - g[~on])
        if "GC=F" in sy:
            w[~on, sy["GC=F"]] = g[~on]
        return w * allowed


class Dividend(Species):
    key, title = "dividend", "Dividend investors"; classes = ("dividend",); rebal = (21, 63)
    desc = "Equity-income, dividend-growth, utilities and real-estate funds; prefers the calmest, optionally only above trend."

    def sample(self, rng, n):
        return {"L": _pick(rng, VOL[1:], n), "k": rng.integers(1, 4, n), "trend": rng.random(n) < 0.5}

    def target(self, F, t, allowed, p):
        s = -_panel(F.vol, p["L"], t)
        ok = allowed & np.where(p["trend"][:, None], F.ma[200][t][None, :] > 0, True)
        return _topk(s, p["k"], ok)


class Specialist(Species):
    """One asset (sector or size): hold it when its trend is up, else cash or bonds."""
    asset = "VFINX"; rebal = (5, 21)
    classes = ()

    def sample(self, rng, n):
        return {"L": _pick(rng, MA, n), "thr": rng.uniform(-0.03, 0.03, n), "rel": rng.random(n) < 0.3, "alt": rng.integers(0, 2, n),
                "always": rng.random(n) < 0.15}

    def target(self, F, t, allowed, p):
        m, n = F.m, len(p["L"])
        w = np.zeros((n, m.A))
        if self.asset not in m.symbols:
            return w
        a = m.symbols.index(self.asset)
        up = _panel(F.ma, p["L"], t)[:, a] > p["thr"]
        if "VFINX" in m.symbols:
            rel = F.mom[126][t][a] - F.mom[126][t][m.symbols.index("VFINX")]
            up &= np.where(p["rel"], np.nan_to_num(rel) > 0, True)
        up |= p["always"]
        w[:, a] = np.where(up & m.avail[t, a], 1.0, 0.0)
        if "VFITX" in m.symbols:
            b = m.symbols.index("VFITX")
            w[:, b] = np.where(~up & (p["alt"] == 1) & m.avail[t, b], 1.0, 0.0)
        return w


def _spec(key, title, asset, desc):
    return type(key, (Specialist,), {"key": key, "title": title, "asset": asset, "desc": desc})()


class Commodity(Species):
    key, title = "commodity", "Commodity traders"; classes = ("commodity",); rebal = (5, 21); shorts = True; premium = True
    desc = "Trend following in gold, commodities and precious-metal miners; long or short."

    def sample(self, rng, n):
        return {"L": _pick(rng, MOM[1:8], n), "short": rng.random(n) < 0.5}

    def target(self, F, t, allowed, p):
        s = _panel(F.mom, p["L"], t)
        sig = np.where(np.isfinite(s) & allowed, np.sign(s), 0)
        sig = np.where(p["short"][:, None], sig, np.maximum(sig, 0))
        cnt = np.abs(sig).sum(1, keepdims=True)
        return _invvol(np.divide(sig, cnt, out=np.zeros(sig.shape), where=cnt > 0), F, t)


class Currency(Commodity):
    key, title = "currency", "Currency traders"; classes = ("fx",); premium = True
    desc = "Trend following in major currencies (spot only: interest carry is not modelled)."

    def sample(self, rng, n):
        return {"L": _pick(rng, MOM[1:8], n), "short": np.ones(n, bool)}


class Volatility(Species):
    key, title = "volatility", "Volatility traders"; classes = ("broad",); rebal = (1, 5); premium = True; complexity = 40
    desc = "Stock exposure set by volatility: target a volatility, buy fear spikes, or step aside when the VIX is high. No VIX products traded."

    def sample(self, rng, n):
        return {"mode": rng.integers(0, 3, n), "vt": rng.uniform(0.06, 0.25, n), "lvl": rng.uniform(18, 40, n), "Lz": _pick(rng, [20, 63, 252], n),
                "thr": rng.uniform(0.5, 2.5, n)}

    def target(self, F, t, allowed, p):
        m, n = F.m, len(p["vt"])
        w = np.zeros((n, m.A))
        a = m.symbols.index("VFINX")
        v20 = F.vol[20][t][a]
        vix = F.vix[t]
        vz = _panel({L: F.vix_z[L][:, None] for L in (20, 63, 252)}, p["Lz"], t)[:, 0]
        e0 = np.clip(p["vt"] / max(v20, 0.03) if np.isfinite(v20) else 0, 0, 1.5)
        e1 = np.where(np.nan_to_num(vz) > p["thr"], 1.0, 0.5)
        e2 = np.where(np.nan_to_num(vix, nan=20) > p["lvl"], 0.0, 1.0)
        w[:, a] = np.where(p["mode"] == 0, e0, np.where(p["mode"] == 1, e1, e2))
        return w


class MarketNeutral(Species):
    key, title = "neutral", "Market-neutral traders"; classes = ("broad", "style", "sector", "dividend"); rebal = (5, 21); shorts = True
    desc = "Long the strongest and short the weakest in equal dollars, so the market's direction cancels out."

    def sample(self, rng, n):
        return {"L": _pick(rng, MOM[2:8], n), "k": rng.integers(1, 4, n)}

    def target(self, F, t, allowed, p):
        s = _panel(F.mom, p["L"], t)
        return 0.5 * _topk(s, p["k"], allowed) - 0.5 * _topk(-s, p["k"], allowed)


class Defensive(Species):
    key, title = "defensive", "Defensive investors"; classes = ("bond", "commodity", "dividend"); rebal = (21, 63); complexity = 100
    desc = "Minimum-variance portfolio of bonds, gold and defensive equity funds (long only)."

    def sample(self, rng, n):
        return {"C": _pick(rng, COV, n), "shrink": rng.uniform(0.1, 0.9, n)}

    def target(self, F, t, allowed, p):
        return _minvar(F, t, allowed, p["C"], p["shrink"])


def _minvar(F, t, allowed, Cs, shrink, mu=None, gamma=None):
    n, A = allowed.shape
    w = np.zeros((n, A))
    for b in range(n):
        S = F.cov_at(int(Cs[b]), t)
        ok = np.flatnonzero(allowed[b])
        if S is None or len(ok) == 0:
            continue
        s = S[np.ix_(ok, ok)].astype(np.float64)
        if not np.all(np.isfinite(s)):
            good = np.isfinite(np.diag(s))
            ok, s = ok[good], s[np.ix_(good, good)]
            if len(ok) == 0 or not np.all(np.isfinite(s)):
                continue
        d = np.diag(np.diag(s))
        s = (1 - shrink[b]) * s + shrink[b] * d + 1e-6 * np.eye(len(ok))
        rhs = np.ones(len(ok)) if mu is None else np.nan_to_num(mu[ok]) * gamma[b] + 1.0
        try:
            x = np.linalg.solve(s, rhs)
        except np.linalg.LinAlgError:
            continue
        x = np.maximum(x, 0)
        if x.sum() > 0:
            w[b, ok] = x / x.sum()
    return w


class PortfolioOpt(Species):
    key, title = "portopt", "Portfolio optimization"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (21, 63)
    complexity = 120
    desc = "Risk parity, minimum variance or a shrunk mean-variance tilt toward momentum, over a random mix of asset classes."

    def sample(self, rng, n):
        return {"method": rng.integers(0, 3, n), "C": _pick(rng, COV, n), "shrink": rng.uniform(0.1, 0.9, n), "gamma": rng.uniform(0.5, 5, n)}

    def target(self, F, t, allowed, p):
        n, A = allowed.shape
        w = np.zeros((n, A))
        rp = p["method"] == 0
        if rp.any():
            v = F.vol[63][t].astype(float)
            iv = np.where(np.isfinite(v) & (v > 0), 1 / np.maximum(v, 0.02), 0)[None, :] * allowed[rp]
            s = iv.sum(1, keepdims=True)
            w[rp] = np.divide(iv, s, out=np.zeros(iv.shape), where=s > 0)
        mv = p["method"] == 1
        if mv.any():
            w[mv] = _minvar(F, t, allowed[mv], p["C"][mv], p["shrink"][mv])
        mo = p["method"] == 2
        if mo.any():
            w[mo] = _minvar(F, t, allowed[mo], p["C"][mo], p["shrink"][mo], mu=F.mom[252][t].astype(float), gamma=p["gamma"][mo])
        return w


class Compounder(Species):
    key, title = "compounder", "Long-term compounders"; classes = ("broad", "style", "dividend", "bond", "sector"); rebal = (63, 252)
    complexity = 10
    desc = "Buy and hold a fixed mix, rebalanced quarterly or yearly. The closest thing to doing nothing."

    def sample(self, rng, n):
        return {"seed": rng.integers(0, 10 ** 9, n)}

    def mutate(self, p, rng):
        return {"seed": int(rng.integers(0, 10 ** 9))}, ["seed"]

    def target(self, F, t, allowed, p):
        n, A = allowed.shape
        w = np.zeros((n, A))
        for b in range(n):
            r = np.random.default_rng(int(p["seed"][b]))
            x = r.dirichlet(np.ones(A) * 0.7) * allowed[b]
            if x.sum() > 0:
                w[b] = x / x.sum()
        return w


class ShortSeller(Species):
    key, title = "shortseller", "Short-selling specialists"; classes = ("broad", "style", "sector", "commodity"); rebal = (5, 21); shorts = True
    desc = "Short the weakest assets in confirmed downtrends; optionally only when the whole market is below its 200-day average."

    def sample(self, rng, n):
        return {"L": _pick(rng, MOM[2:7], n), "k": rng.integers(1, 4, n), "mkt": rng.random(n) < 0.6, "size": rng.uniform(0.3, 1.0, n)}

    def target(self, F, t, allowed, p):
        m = F.m
        s = _panel(F.mom, p["L"], t)
        down = allowed & (s < 0) & (F.ma[200][t][None, :] < 0)
        w = -_topk(-s, p["k"], down) * p["size"][:, None]
        mk = F.ma[200][t][m.symbols.index("VFINX")] < 0
        return np.where(p["mkt"][:, None] & (not mk), 0.0, w)


class MachineLearning(Species):
    key, title = "ml", "Machine learning traders"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (21,)
    complexity = 250; shorts = True
    desc = "Ridge regression refitted every month on the past only (pooled across assets) to forecast 21-day returns; long the best forecasts."

    def sample(self, rng, n):
        return {"model": rng.integers(0, 36, n), "k": rng.integers(1, 6, n), "ls": rng.random(n) < 0.2}

    def target(self, F, t, allowed, p):
        pred = F.ml_pred_at(t)
        if pred is None:
            return np.zeros(allowed.shape)
        s = pred[p["model"]]                                                  # n x A forecasts from each bot's model
        long = _topk(s, p["k"], allowed, np.zeros(len(p["k"])))
        short = _topk(-s, p["k"], allowed, np.zeros(len(p["k"])))
        return long - np.where(p["ls"][:, None], 0.5 * short, 0)


class Sentiment(Species):
    key, title = "sentiment", "Sentiment analysts (VIX proxy)"; classes = ("broad", "style"); rebal = (1, 5); premium = True
    desc = "Contrarian on fear measured by the VIX: buy stocks when fear spikes, trim when it is unusually calm. No text or survey data."

    def sample(self, rng, n):
        return {"Lz": _pick(rng, [20, 63, 252], n), "hi": rng.uniform(0.5, 2.5, n), "lo": rng.uniform(0.5, 2.0, n), "base": rng.uniform(0.2, 0.9, n)}

    def target(self, F, t, allowed, p):
        m, n = F.m, len(p["hi"])
        vz = np.nan_to_num(_panel({L: F.vix_z[L][:, None] for L in (20, 63, 252)}, p["Lz"], t)[:, 0])
        e = np.where(vz > p["hi"], 1.0, np.where(vz < -p["lo"], p["base"] * 0.5, p["base"]))
        eq = allowed & np.array([c in ("broad", "style") for c in m.cls])[None, :]
        cnt = eq.sum(1, keepdims=True)
        return np.divide(eq * e[:, None], cnt, out=np.zeros(eq.shape), where=cnt > 0)



# ------------------------------------------------------------------ oscillator species (added 3 Dec 2026)
def _bits_to_mask(bits, A):
    return ((np.asarray(bits, np.int64)[:, None] >> np.arange(A)) & 1).astype(bool)


def _mask_to_bits(mask):
    return (mask.astype(np.int64) << np.arange(mask.shape[1])).sum(1).astype(np.float64)


def _choose(cand, keep, score, k):
    """Up to k assets per bot: kept holdings first, then the best new candidates by score (higher = better)."""
    s = np.where(cand, score, -np.inf) + np.where(keep & cand, 1e6, 0.0)
    order = np.argsort(-s, axis=1)
    sel = np.zeros_like(cand)
    rows = np.arange(len(cand))
    for j in range(int(np.max(k)) if len(k) else 0):
        col = order[:, j]
        ok = (j < k) & np.isfinite(s[rows, col])
        sel[rows[ok], col[ok]] = True
    cnt = sel.sum(1, keepdims=True)
    return sel, np.divide(sel.astype(float), cnt, out=np.zeros(sel.shape), where=cnt > 0)


class RSITrader(Species):
    key, title = "rsi", "RSI traders"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (1, 5)
    desc = ("Relative Strength Index on daily closes. Reversion: buy oversold assets (RSI below a level, optionally only above "
            "their 200-day average, as in Connors' RSI-2) and sell once RSI recovers; momentum: hold the strongest RSI readings.")

    def sample(self, rng, n):
        return {"n": _pick(rng, [2, 5, 14, 21], n), "mode": rng.integers(0, 2, n), "level": _pick(rng, [10, 20, 30], n),
                "exit": _pick(rng, [50, 70], n), "trend": rng.random(n) < 0.6, "k": rng.integers(1, 6, n), "state": np.zeros(n)}

    def target(self, F, t, allowed, p):
        A = allowed.shape[1]
        r = _panel(F.rsi, p["n"], t).astype(np.float64)
        trend = np.where(p["trend"][:, None], F.ma[200][t][None, :] > 0, True)
        held = _bits_to_mask(p["state"], A)
        lvl, ex = p["level"][:, None].astype(float), p["exit"][:, None].astype(float)
        fin = np.isfinite(r) & allowed
        rev = p["mode"][:, None] == 0
        keep = held & fin & np.where(rev, r <= ex, r > 50)
        new = fin & trend & np.where(rev, r < lvl, r > 100 - lvl)
        sel, w = _choose(keep | new, keep, np.where(rev, -r, r), p["k"])
        p["state"] = _mask_to_bits(sel)
        return w


class StochasticTrader(Species):
    key, title = "stochastic", "Stochastic traders"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (1, 5)
    desc = ("Stochastic oscillator (%K/%D) on daily closes (close-only: the data has no daily highs and lows). Reversion: buy "
            "when %K crosses up through %D from oversold, sell when overbought; momentum: hold assets pinned near the top of their range.")

    def sample(self, rng, n):
        return {"n": _pick(rng, [5, 14, 21], n), "mode": rng.integers(0, 2, n), "level": _pick(rng, [10, 20, 30], n),
                "trend": rng.random(n) < 0.5, "k": rng.integers(1, 6, n), "state": np.zeros(n)}

    def target(self, F, t, allowed, p):
        A = allowed.shape[1]
        K, D = _panel(F.stoch_k, p["n"], t).astype(float), _panel(F.stoch_d, p["n"], t).astype(float)
        Kp, Dp = _panel(F.stoch_k, p["n"], t - 1).astype(float), _panel(F.stoch_d, p["n"], t - 1).astype(float)
        trend = np.where(p["trend"][:, None], F.ma[200][t][None, :] > 0, True)
        held = _bits_to_mask(p["state"], A)
        lvl = p["level"][:, None].astype(float)
        fin = np.isfinite(K) & np.isfinite(D) & allowed
        rev = p["mode"][:, None] == 0
        cross_up = (Kp <= Dp) & (K > D)
        keep = held & fin & np.where(rev, K < 100 - lvl, K > 50)
        new = fin & trend & np.where(rev, cross_up & (K < lvl + 10), K > 100 - lvl)
        sel, w = _choose(keep | new, keep, np.where(rev, -K, K), p["k"])
        p["state"] = _mask_to_bits(sel)
        return w


class MACDTrader(Species):
    key, title = "macd", "MACD traders"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (1, 5, 21)
    desc = ("Moving Average Convergence Divergence on daily closes, as a percent of price so assets compare. Hold assets whose "
            "MACD is above its signal line, or above zero, or turning up while still below zero; strongest first.")
    SETS = ((12, 26, 9), (6, 13, 5), (24, 52, 18))

    def sample(self, rng, n):
        return {"set": rng.integers(0, 3, n), "mode": rng.integers(0, 3, n), "trend": rng.random(n) < 0.5, "k": rng.integers(1, 6, n),
                "ivol": rng.random(n) < 0.4}

    def target(self, F, t, allowed, p):
        n, A = len(p["set"]), allowed.shape[1]
        line, hist = np.full((n, A), np.nan), np.full((n, A), np.nan)
        for i, fsg in enumerate(self.SETS):
            m = p["set"] == i
            line[m] = F.macd[fsg][t]; hist[m] = F.macd_hist[fsg][t]
        trend = np.where(p["trend"][:, None], F.ma[200][t][None, :] > 0, True)
        mode = p["mode"][:, None]
        cand = allowed & np.isfinite(hist) & trend & np.where(mode == 0, hist > 0, np.where(mode == 1, line > 0, (hist > 0) & (line < 0)))
        _, w = _choose(cand, np.zeros_like(cand), np.where(mode == 1, line, hist), p["k"])
        return np.where(p["ivol"][:, None], _invvol(w, F, t), w)


# ------------------------------------------------------------------ buy-and-sleep, tax-loss harvesting, the live rule
CORES = {   # slot weights; anything not allocated stays in T-bills
    "S&P 500 only": {"VFINX": 1.0},
    "60/40": {"VFINX": 0.6, "VBMFX": 0.4},
    "Three-fund (US, international, bonds)": {"VFINX": 0.5, "VGTSX": 0.3, "VBMFX": 0.2},
    "Growth tilt": {"VFINX": 0.4, "QQQ": 0.4, "NAESX": 0.2},
    "Permanent portfolio (stocks, long bonds, gold, cash)": {"VFINX": 0.25, "VUSTX": 0.25, "GC=F": 0.25},
    "Equal world (US, international, bonds, real estate)": {"VFINX": 0.25, "VGTSX": 0.25, "VBMFX": 0.25, "VGSIX": 0.25},
}
CORE_NAMES = list(CORES)
# Tax-loss substitutes: correlated but not identical funds. Where both funds existed before 1995 the partner is the most
# correlated fund on 1990-1994 daily returns (S&P 500 <-> US growth 0.94, value <-> equity income 0.92, total bonds <->
# 5-10y Treasuries 0.86, long Treasuries -> total bonds 0.84); younger funds get a same-class partner by judgement.
SUBSTITUTE = {"VFINX": "VIGRX", "VIGRX": "VFINX", "VIVAX": "VEIPX", "VEIPX": "VIVAX", "NAESX": "VIMSX", "VIMSX": "NAESX",
              "VGTSX": "VEIEX", "VEIEX": "VGTSX", "VBMFX": "VFITX", "VFITX": "VBMFX", "VUSTX": "VBMFX", "QQQ": "VIGRX",
              "GC=F": "VGPMX", "VGPMX": "GC=F", "VGSIX": "VEIPX"}
PURE = dict(gross=1.0, vt=0.0, ds=0.0, maxpos=1.0, band=0.0)


def _core_weights(m, core_idx, allowed_row):
    """Weights of one core on today's tradable assets: a missing fund's slot goes to its substitute, else stays in cash."""
    w = np.zeros(m.A)
    for sym, x in CORES[CORE_NAMES[int(core_idx)]].items():
        for cand in (sym, SUBSTITUTE.get(sym)):
            if cand in m.symbols and allowed_row[m.symbols.index(cand)]:
                w[m.symbols.index(cand)] += x
                break
    return w


class RipVanWinkle(Species):
    key, title = "ripvanwinkle", "Rip Van Winkle investors (buy and sleep)"
    classes = (); rebal = (252, 756, 1260, 2520, 30000); complexity = 3
    full_universe = True; fixed_generic = PURE
    desc = ("Buy a fixed mix once and go to sleep: rebalance back to it every 1, 3, 5 or 10 years, or never. No signals, no "
            "volatility target, no stops. The benchmark every active species has to beat after its costs.")

    def sample(self, rng, n):
        return {"core": rng.integers(0, len(CORES), n)}

    def mutate(self, p, rng):
        q = dict(p); q["core"] = int(rng.integers(0, len(CORES)))
        return q, ["core"]

    def target(self, F, t, allowed, p):
        return np.stack([_core_weights(F.m, c, allowed[i]) for i, c in enumerate(p["core"])])


class TaxLossHarvester(Species):
    key, title = "taxloss", "Tax-loss harvesters (wash-sale aware)"
    classes = (); rebal = (5, 21); complexity = 12
    full_universe = True; fixed_generic = PURE; needs_tax = True
    desc = ("Hold a fixed mix; when a holding falls a set percentage below its cost, sell it to realise the loss and buy its "
            "substitute fund so the market exposure stays. Never buys a fund back within 30 days of selling it at a loss (the "
            "wash-sale rule), optionally swaps back later. Winners are never sold. Its edge, if any, is after tax.")

    def sample(self, rng, n):
        return {"core": rng.integers(0, len(CORES), n), "h": _pick(rng, [0.05, 0.10, 0.15, 0.20, 0.30], n),
                "back": rng.random(n) < 0.5, "swap_t": np.full(n, -10 ** 6, dtype=np.float64)}

    def target(self, F, t, allowed, p, ctx=None):
        m = F.m
        n = len(p["core"])
        W = np.zeros((n, m.A))
        for b in range(n):
            w = ctx["w"][b].copy() if ctx is not None else np.zeros(m.A)
            if np.abs(w).sum() < 1e-9:                               # new bot: buy the core
                W[b] = _core_weights(m, p["core"][b], allowed[b]); continue
            E = ctx["E"][b]; C = ctx["C"][b]; lossday = ctx["loss_day"][b]
            for sym in CORES[CORE_NAMES[int(p["core"][b])]]:
                sub = SUBSTITUTE.get(sym)
                if sym not in m.symbols or sub not in m.symbols:
                    continue
                i, j = m.symbols.index(sym), m.symbols.index(sub)
                cur, oth = (i, j) if w[i] >= w[j] else (j, i)
                V = w[cur] * E
                if V <= 0 or C[cur] <= 0:
                    continue
                gain = V / C[cur] - 1
                can_buy = allowed[b, oth] and (t - lossday[oth]) > 21          # wash-sale rule: not within 30 days of a loss sale
                if gain < -p["h"][b] and can_buy:
                    w[oth] += w[cur]; w[cur] = 0.0; p["swap_t"][b] = t
                elif p["back"][b] and cur == j and can_buy and t - p["swap_t"][b] > 22 and gain < 0.02:
                    w[oth] += w[cur]; w[cur] = 0.0; p["swap_t"][b] = t         # back to the original fund, little gain realised
            W[b] = w
        return W


LIVE_MAP = {"US": "VFINX", "INTL": "VGTSX", "BONDS": "VFITX", "LONGBONDS": "VUSTX", "REIT": "VGSIX", "GOLD": "GC=F", "COMMOD": "DBC"}


class LiveCore(Species):
    key, title = "livecore", "Live long-term rule (CORE) on proxy funds"
    classes = (); rebal = (21,); complexity = 20
    full_universe = True; fixed_generic = dict(gross=1.0, vt=0.0, ds=0.0, maxpos=1.0, band=0.10)
    desc = ("The long-term bot's live rule on the ecosystem's funds: average of 3/6/12-month returns over US, international, "
            "Treasuries, long Treasuries, real estate, gold and commodities; keep the top 3 that beat T-bills; inverse-volatility "
            "weights; scale to the volatility cap; at most 80% in one asset; the rest in T-bills. The first bot of each batch is the "
            "exact live setting, the others are neighbours (2-4 picks, other lookbacks, other caps).")
    LBS = ((63, 126, 252), (20, 63, 126), (126, 252, 378), (63, 252), (20, 126, 252))

    def sample(self, rng, n):
        p = {"k": rng.integers(2, 5, n), "lb": rng.integers(0, len(self.LBS), n), "cap": rng.uniform(0.10, 0.30, n),
             "maxw": _pick(rng, [0.6, 0.8, 1.0], n)}
        p["k"][:1] = 3; p["lb"][:1] = 0; p["cap"][:1] = 0.2234; p["maxw"][:1] = 0.8      # the exact live setting
        return p

    def target(self, F, t, allowed, p):
        m = F.m
        n = len(p["k"])
        idx = [m.symbols.index(s) for s in LIVE_MAP.values() if s in m.symbols]
        W = np.zeros((n, m.A))
        S = F.cov_at(63, t)
        for b in range(n):
            lbs = self.LBS[int(p["lb"][b])]
            sc, ok = {}, []
            for i in idx:
                if not allowed[b, i]:
                    continue
                v = [F.mom[L][t][i] for L in lbs]
                if all(np.isfinite(v)):
                    sc[i] = float(np.mean(v))
            cash = float(np.mean([np.prod(1 + m.cash[max(0, t - L + 1):t + 1]) - 1 for L in lbs]))
            picks = [i for i, v in sorted(sc.items(), key=lambda kv: -kv[1])[: int(p["k"][b])] if v > cash]
            if not picks:
                continue
            vols = np.array([F.vol[63][t][i] for i in picks], float)
            if not np.all(np.isfinite(vols)) or np.any(vols <= 0):
                continue
            iv = 1 / vols
            w = np.zeros(m.A)
            w[picks] = (len(picks) / p["k"][b]) * iv / iv.sum()
            if S is not None:
                Sx = np.nan_to_num(S.astype(float))
                pv = float(np.sqrt(max(w @ Sx @ w, 0)))
                if pv > 0:
                    w *= min(1.0, p["cap"][b] / pv)
            W[b] = np.minimum(w, p["maxw"][b])
        return W


SPECIES = [Value(), Growth(), Momentum(), Quant(), StatArb(), MeanReversion(), Macro(), Dividend(),
           _spec("smallcap", "Small-cap specialists", "NAESX", "US small caps when their trend is up, else cash or bonds."),
           _spec("largecap", "Large-cap specialists", "VFINX", "US large caps (S&P 500) when their trend is up, else cash or bonds."),
           _spec("tech", "Technology specialists", "FSPTX", "Technology when its trend is up, else cash or bonds."),
           _spec("semis", "Semiconductor specialists", "FSELX", "Semiconductors when their trend is up, else cash or bonds."),
           _spec("energy", "Energy specialists", "VGENX", "Energy when its trend is up, else cash or bonds."),
           _spec("health", "Healthcare specialists", "VGHCX", "Health care when its trend is up, else cash or bonds."),
           _spec("financials", "Financial sector specialists", "FSRBX", "Banks when their trend is up, else cash or bonds."),
           Commodity(), Currency(), Volatility(), MarketNeutral(), Defensive(), Compounder(), ShortSeller(), MachineLearning(),
           Sentiment(), Technical(), MultiFactor(), PortfolioOpt(),
           RSITrader(), StochasticTrader(), MACDTrader(), RipVanWinkle(), TaxLossHarvester(), LiveCore()]
BY_KEY = {s.key: s for s in SPECIES}
for _s in SPECIES:
    if isinstance(_s, Specialist):
        _s.classes = ("broad", "sector", "bond")


class NullRandom(Species):
    """Control group, never part of the ecosystem: random weights at each rebalance. Measures pure luck."""
    key, title = "null", "Random traders (control group)"; classes = ("broad", "style", "sector", "bond", "commodity", "dividend"); rebal = (5, 21, 63)
    desc = "No information at all: new random weights at every rebalance."

    def sample(self, rng, n):
        return {"seed": rng.integers(0, 10 ** 9, n)}

    def target(self, F, t, allowed, p):
        n, A = allowed.shape
        w = np.zeros((n, A))
        for b in range(n):
            r = np.random.default_rng(int(p["seed"][b]) + t)
            x = r.dirichlet(np.ones(A) * 0.5) * allowed[b]
            if x.sum() > 0:
                w[b] = x / x.sum()
        return w


NULL = NullRandom()
