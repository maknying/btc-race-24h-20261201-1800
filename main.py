"""cbBTC trend bot for make.fun btc-race-24h-20261201-1800.

Idea: buy a genuine 2-hour high and bank the move. The bot watches the
one-minute bars of CBBTC and goes long, full size, the first time a close
prints above the highest high of the previous 120 bars. Once in, it rides
the trend under a trailing stop 100 bps below the best close seen so far,
and takes profit outright at 200 bps above its entry price. In a flat
market it simply stays in cash: a full-size round trip costs roughly
33 bps in fees, slippage and pool impact, so churning on noise would
bleed the account dry.

The numbers (120 bars, 200 bps take-profit, 100 bps trailing stop) come
from sweeping 2,700+ parameter combinations on the frozen dev window;
see BUILD_REPORT.md. Neighbouring values all stay profitable with the
same 6 trades, so this is a plateau, not a spike.

Runtime: Python 3.13, standard library plus the vendored kit shim only.
No network, no wall clock, no randomness, no files: the same bars always
produce the same orders. All prices are integers at price_scale=5
(USDC * 1e5) and all percentage math is integer basis points, so there
is no float drift to diverge between runs.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

# --- strategy constants ---------------------------------------------------
DONCHIAN_BARS = 120      # breakout window: highest high of the prior 120 bars
TAKE_PROFIT_BPS = 200    # exit: 200 bps above the entry price
TRAILING_STOP_BPS = 100  # exit: 100 bps under the running peak close
MAX_SLIPPAGE_BPS = 500   # max slippage vs the decided close, on every order
MIN_CASH_QUOTE_UNITS = 1_000_000  # $1.00 of cash: below this, never enter.
# (Matches the harness minimum notional of 1 USDC, so a buy this small
# would be rejected anyway; the guard just keeps us from trying.)

BPS = 10_000
# cost (quote units, 6 decimals) -> price (price_scale 5) given qty
# (qty_scale 8): price = cost * 10**(8 + 5 - 6) // qty = cost * 10**7 // qty.
COST_TO_PRICE = 10 ** 7


class DonchianBot:
    """Long-only 120-bar Donchian breakout with TP + trailing stop.

    The bot keeps its own view of the position and re-syncs it from the
    account the harness reports each bar, so a fill that lands between
    batches is picked up exactly once and never double-counted.
    """

    def __init__(self):
        self.highs = []          # high of every bar seen, oldest first
        self.in_position = False
        self.entry_price = 0     # fill price of the current position
        self.peak_close = 0      # best close since entry (trailing stop anchor)

    # -- per-bar bookkeeping -----------------------------------------------
    def note_bar(self, close, high):
        """Record a bar. Must be called before decide() for that bar."""
        self.highs.append(high)
        if self.in_position and close > self.peak_close:
            self.peak_close = close

    # -- signals ------------------------------------------------------------
    def _is_breakout(self, close):
        """True when the close beats every high of the prior 120 bars.

        Needs 121 bars of history: the current bar plus the 120 before it.
        The slice [-(120 + 1):-1] is exactly those prior 120 highs.
        """
        if len(self.highs) <= DONCHIAN_BARS:
            return False
        prior_high = max(self.highs[-DONCHIAN_BARS - 1:-1])
        return close > prior_high

    def _exit_reason(self, close):
        """Why to exit now ("trailing_stop" / "take_profit"), or None.

        Trailing stop first, then take-profit; either one sells the whole
        position, so the reason is only for readability, not for sizing.
        """
        if self.peak_close > 0 and close * BPS < self.peak_close * (BPS - TRAILING_STOP_BPS):
            return "trailing_stop"
        if self.entry_price > 0 and close * BPS >= self.entry_price * (BPS + TAKE_PROFIT_BPS):
            return "take_profit"
        return None

    # -- decision -----------------------------------------------------------
    def decide(self, close, cash, qty, cost):
        """Return 0 or 1 order (backtest form: side + notional/qty)."""
        # Sync the position with what the account actually holds.
        if qty > 0 and not self.in_position:
            self.in_position = True
            self.entry_price = cost * COST_TO_PRICE // qty
            self.peak_close = close
        elif qty == 0 and self.in_position:
            self.in_position = False

        if self.in_position:
            if self._exit_reason(close) is not None:
                self.in_position = False
                return [{"side": "sell", "qty": qty,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []

        # Flat: only enter on a breakout, and only with real cash.
        if cash < MIN_CASH_QUOTE_UNITS:
            return []
        if self._is_breakout(close):
            return [{"side": "buy", "notional": cash,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []


_BOT = DonchianBot()


def _to_wire(order):
    """A backtest-form order (side + notional/qty) as a protocol order."""
    if order["side"] == "buy":
        return {"side": "buy", "symbol": SYMBOL,
                "notional_quote_units": int(order["notional"]),
                "max_slippage_bps": int(order["max_slippage_bps"])}
    return {"side": "sell", "symbol": SYMBOL,
            "qty": int(order["qty"]),
            "max_slippage_bps": int(order["max_slippage_bps"])}


def on_batch(state, batch):
    """One reply per batch: feed the bar to the bot, answer its orders."""
    bars = [b for b in batch.get("bars", []) if b["symbol"] == SYMBOL]
    if not bars:
        return []
    bar = bars[0]
    close = int(bar["c"])
    _BOT.note_bar(close, int(bar["h"]))
    holding = state.positions.get(SYMBOL)
    orders = _BOT.decide(close, state.cash,
                          holding.qty if holding else 0,
                          holding.cost if holding else 0)
    return [_to_wire(order) for order in orders]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
