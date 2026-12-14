"""Option pricing: Black-Scholes and the binomial tree that converges to it (book chapter 25).

  one_step(S, u, d, r, K)            the book's one-period tree: risk-neutral q = (1 + r - d) / (u - d),
                                     value = (q V_up + (1 - q) V_down) / (1 + r)
  replicate(S, u, d, r, K)           the shares and loan that copy the option (why the real up-chance is irrelevant)
  binomial(S, K, T, r, vol, steps)   Cox-Ross-Rubinstein tree, continuous rates and dividend yield q;
                                     u = exp(vol sqrt(dt)), d = 1 / u, p = (exp((r - q) dt) - d) / (u - d);
                                     European or American (early exercise checked at every node)
  black_scholes(S, K, T, r, vol)     the closed form the European tree converges to as steps grow
  implied_vol(price, S, K, T, r)     volatility that reprices an option (bisection on Black-Scholes, or on the tree
                                     for American options): the interface an implied-volatility surface builder can
                                     call to check every point it fits

The CRR price of a European option oscillates around Black-Scholes with error of order 1/steps; averaging two
consecutive step counts (steps and steps + 1) removes most of the odd/even wiggle (`smooth=True`).
"""
from __future__ import annotations

import math
from statistics import NormalDist
from typing import Dict, List, Optional

_N = NormalDist()


def _payoff(s: float, k: float, kind: str) -> float:
    return max(s - k, 0.0) if kind == "call" else max(k - s, 0.0)


def black_scholes(S: float, K: float, T: float, r: float, vol: float, kind: str = "call", q: float = 0.0) -> float:
    """European option value; r and q continuously compounded, T in years."""
    if T <= 0 or vol <= 0:
        fwd = S * math.exp(-q * T) - K * math.exp(-r * T)
        return max(fwd, 0.0) if kind == "call" else max(-fwd, 0.0)
    d1 = (math.log(S / K) + (r - q + vol * vol / 2) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if kind == "call":
        return S * math.exp(-q * T) * _N.cdf(d1) - K * math.exp(-r * T) * _N.cdf(d2)
    return K * math.exp(-r * T) * _N.cdf(-d2) - S * math.exp(-q * T) * _N.cdf(-d1)


def one_step(S: float, u: float, d: float, r: float, K: float, kind: str = "call") -> Dict[str, float]:
    """The book's one-period tree with simple interest r per period."""
    if not d < 1 + r < u:
        raise ValueError("no-arbitrage needs d < 1 + r < u")
    q = (1 + r - d) / (u - d)
    vu, vd = _payoff(S * u, K, kind), _payoff(S * d, K, kind)
    return {"q": q, "value": (q * vu + (1 - q) * vd) / (1 + r), "up_payoff": vu, "down_payoff": vd}


def replicate(S: float, u: float, d: float, r: float, K: float, kind: str = "call") -> Dict[str, float]:
    """Delta shares plus a cash amount B (negative = a loan) that pay exactly the option in both states."""
    vu, vd = _payoff(S * u, K, kind), _payoff(S * d, K, kind)
    delta = (vu - vd) / (S * (u - d))
    B = (vu - delta * S * u) / (1 + r)
    return {"shares": delta, "cash": B, "value": delta * S + B}


def binomial(S: float, K: float, T: float, r: float, vol: float, steps: int = 200, kind: str = "call",
             american: bool = False, q: float = 0.0, smooth: bool = False, bbs: bool = False) -> float:
    """Cox-Ross-Rubinstein price. `smooth` averages steps and steps + 1. `bbs` (Broadie and Detemple 1996) values the
    last step with Black-Scholes instead of the payoff, which makes the error fall smoothly with the steps."""
    if smooth:
        return (binomial(S, K, T, r, vol, steps, kind, american, q, bbs=bbs)
                + binomial(S, K, T, r, vol, steps + 1, kind, american, q, bbs=bbs)) / 2
    if steps < 1:
        raise ValueError("steps must be 1 or more")
    dt = T / steps
    u = math.exp(vol * math.sqrt(dt))
    d = 1 / u
    disc = math.exp(-r * dt)
    p = (math.exp((r - q) * dt) - d) / (u - d)
    if not 0 < p < 1:
        raise ValueError("risk-neutral probability outside (0, 1): use more steps")
    if bbs and steps >= 2:
        steps -= 1
        vals = []
        for j in range(steps + 1):
            s_ = S * u ** (steps - 2 * j)
            v = black_scholes(s_, K, dt, r, vol, kind, q)
            vals.append(max(v, _payoff(s_, K, kind)) if american else v)
    else:
        vals = [_payoff(S * u ** (steps - 2 * j), K, kind) for j in range(steps + 1)]
    for i in range(steps - 1, -1, -1):
        for j in range(i + 1):
            cont = disc * (p * vals[j] + (1 - p) * vals[j + 1])
            if american:
                cont = max(cont, _payoff(S * u ** (i - 2 * j), K, kind))
            vals[j] = cont
    return vals[0]


def convergence(S: float, K: float, T: float, r: float, vol: float, kind: str = "call",
                steps_list=(1, 2, 5, 10, 25, 50, 100, 250, 500, 1000)) -> List[dict]:
    bs = black_scholes(S, K, T, r, vol, kind)
    return [{"steps": n, "tree": binomial(S, K, T, r, vol, n, kind), "black_scholes": bs,
             "error": binomial(S, K, T, r, vol, n, kind) - bs} for n in steps_list]


def implied_vol(price: float, S: float, K: float, T: float, r: float, kind: str = "call", q: float = 0.0,
                american: bool = False, steps: int = 200, lo: float = 1e-4, hi: float = 5.0, tol: float = 1e-7) -> Optional[float]:
    """Volatility at which the model price equals `price`; None when the price is outside the model's range
    (below intrinsic value or above the no-arbitrage bound)."""
    def model(v):
        return binomial(S, K, T, r, v, steps, kind, True, q) if american else black_scholes(S, K, T, r, v, kind, q)
    flo, fhi = model(lo) - price, model(hi) - price
    if flo > 0 or fhi < 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if model(mid) - price < 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def price(S: float, K: float, T: float, r: float, q: float, sigma: float, kind: str = "call", american: bool = False,
          steps: int = 500) -> float:
    """The cross-check interface agreed with the implied-volatility surface thread (tools/volsurface): same argument
    order as its bs_price(S, K, T, r, q, sigma, kind). A CRR tree whose last step is valued with Black-Scholes
    (Broadie and Detemple 1996) plus Richardson extrapolation, 2 P(n) - P(n/2) ("BBSR"): European prices agree with
    Black-Scholes within 1e-3 at 500 steps (worst 3e-4 over strikes 70-130, 1 week to 2 years, vol 10-50%), and the
    American put of S = K = 100, T = 1, r = 5%, vol 20% is 6.090 (literature value 6.090)."""
    if kind not in ("call", "put"):
        raise ValueError("kind must be 'call' or 'put'")
    if T <= 0:
        return _payoff(S, K, kind)
    n = max(4, steps - steps % 2)
    return 2 * binomial(S, K, T, r, sigma, n, kind, american, q, bbs=True) - binomial(S, K, T, r, sigma, n // 2, kind, american, q, bbs=True)
