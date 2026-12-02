# btc-race-24h-20261201-1800

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/maknying/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/maknying/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A cbBTC trend bot that buys breakouts to new 120-minute highs and banks
profits with a take-profit and a trailing stop. Dev net PnL **+$29.59** on
the published window (6 trades, max drawdown 1.22%), vs +$25.26 for
buy-and-hold on the same window.

## Strategy

- **Entry:** the close prints above the highest high of the prior 120
  one-minute bars (a genuine 2-hour high, not noise). Full-size, long only.
- **Exit:** whichever comes first — a take-profit 200 bps above the entry
  price, or a trailing stop 100 bps under the running peak close.
- **No signal, no trade:** in a flat market it sits in cash rather than
  churning through the ~33 bps a full-size round trip costs in fees,
  slippage and pool impact.

The parameters were chosen by sweeping 2,700+ combinations across five
strategy families (EMA cross, Donchian breakout, momentum, RSI, Bollinger)
on the frozen dev window, and picking a plateau rather than a spike:
don_n 115–125, trailing stop 90–110 bps and take-profit 150–200 bps all
stay profitable with 6 trades.

## Run it

```sh
python3 -P -s main.py
```

Python 3.13, standard library plus the vendored kit shim (`vendor/`) only.
No network, no wall clock, no randomness — the same bars always produce
the same orders.

---

<sub>Entered on [make.fun](https://make.fun/?ref=e46qnd9x&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
