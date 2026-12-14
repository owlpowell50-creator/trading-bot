"""Make tests/fixtures/gh_strategies_original.json: run the vendored je-suis-tm indicator functions (lifted by AST from
the .py.txt copies, never imported) on seeded synthetic bars. Needs pandas 2.2 (the scripts use chained assignment,
which pandas 3 silently ignores). Usage: python -I make_fixture.py tools/gh_strategies/vendor/je-suis-tm OUT.json"""
import ast, json, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
vend, out = sys.argv[1], sys.argv[2]

def lift(path, names):
    tree = ast.parse(open(path).read())
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    ns = {"np": np, "pd": pd}
    exec(compile(ast.Module(body=fns, type_ignores=[]), path, "exec"), ns)
    return ns

rng = np.random.default_rng(20261209)
n = 800
c = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, n)))
o = c * np.exp(rng.normal(0, 0.006, n))
h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 0.006, n)))
lo = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 0.006, n)))
dates = pd.bdate_range("2010-01-04", periods=n)
bars = {"open": o.tolist(), "high": h.tolist(), "low": lo.tolist(), "close": c.tolist()}

sar = lift(f"{vend}/parabolic_sar_backtest.py.txt", {"parabolic_sar", "signal_generation"})
df = pd.DataFrame({"Open": o, "High": h, "Low": lo, "Close": c})  # source works on a RangeIndex (it uses .at[i])
s = sar["signal_generation"](df.copy(), sar["parabolic_sar"])
ha = lift(f"{vend}/heikin_ashi_backtest.py.txt", {"heikin_ashi", "signal_generation"})
df2 = pd.DataFrame({"Open": o, "High": h, "Low": lo, "Close": c, "Adj Close": c, "Volume": 1.0}, index=dates)
df2.index.name = "Date"
t = ha["signal_generation"](df2, ha["heikin_ashi"], 3)
res = {"pandas": pd.__version__, "bars": bars,
       "sar_real": s["real sar"].tolist(), "sar_positions": s["positions"].astype(float).tolist(),
       "ha_signals": t["signals"].astype(int).tolist()}
json.dump(res, open(out, "w"))
print("sar longs", int(s["positions"].sum()), "ha buys", int((t["signals"] > 0).sum()), "ha sells", int((t["signals"] < 0).sum()))
