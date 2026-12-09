# LEAN: the firm's second backtest engine

The firm tests every rule in its own simulator (`firm/research.py`). LEAN, QuantConnect's open-source engine, is
an independent second opinion: if the two disagree, the rule cannot pass the gate until the difference is explained.
LEAN is used for **research only**. Orders stay in the bots (Alpaca paper), past the kill switch and the risk officer.

## Generate an algorithm

```bash
python -m firm lean F3-rotation-top3      # or F1-faber-10m, F2-dual-momentum, F4-monthly-breakout
```

This writes `firm/lean/<rule>/main.py` (the rule plus the playbook limits: kill switch 2% day / 8% drawdown,
no holding above 25%, no leverage), `config.json`, and `firm-data/*.csv` (our own adjusted closes, not committed).

## Run it for free (no QuantConnect account, nothing to buy)

1. Install the .NET SDK version named in the LEAN README, and Python 3.11 with `pythonnet`.
2. `git clone https://github.com/QuantConnect/Lean.git` next to this repo and build it (`dotnet build QuantConnect.Lean.sln`).
3. Copy `firm/lean/<rule>/config.json` over `Lean/Launcher/config.json` (keep LEAN's other keys), then run the Launcher.
4. Compare LEAN's yearly return and worst drawdown with `python -m firm research`. Write the comparison in the
   weekly report; a gap above 1 point a year needs an explanation before the rule can pass.

Docker Desktop with the `quantconnect/lean` image is the easier route; it is free for personal use but is a
download on the Mac, so it waits for Oliver's yes.

## What costs money (ask Oliver first)

- The **LEAN CLI** and **live trading through LEAN** need a QuantConnect organization on a paid tier
  ([docs](https://www.quantconnect.com/docs/v2/lean-cli/live-trading/brokerages/alpaca)).
- QuantConnect's own **market data** is paid. The firm uses its own CSVs instead.

Live or paper execution through LEAN is not planned: it would be a second order path that bypasses the bots'
kill switch and risk officer.
