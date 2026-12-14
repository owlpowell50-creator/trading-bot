"""Pricing basics as research tools (book area 7): bonds, yields and the curve; forwards; the binomial tree and
Black-Scholes. Standard library only; pure functions; research only, never trades.

  tools.pricing.bonds     bond_price, yield_to_maturity, macaulay_duration, modified_duration, price_change,
                          forward_price, forward_rate, curve_slope, curve_shape
  tools.pricing.options   black_scholes, binomial (CRR, European or American), one_step, replicate,
                          convergence, implied_vol (bisection; the cross-check for an implied-volatility surface)

`python -m tools.pricing demo` prints the book's worked examples and the tree's convergence to Black-Scholes.
"""
