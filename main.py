"""Drift Rider — cbBTC 1-minute scalp-race bot (Python 3.13, stdlib only).

Strategy, derived from THIS kit's own 24h dev window (1,440 1-min bars):
the window drifts up +290 bps overall, but 1-bar noise (stdev ~7.5 bps)
swamps any fast mean-reversion edge: dip-buying and momentum rules tested
offline all lose money once the ~23 bps round-trip cost is paid. The only
reliable profit source is the drift itself, so this bot stays long most of
the time and pays the cheapest possible churn tax to meet the race
guardrail (>= 20 trades in 240 bars):

- Core rotation: buy a $100 slice when the 30-bar return drops <= -60 bps
  (a real dip), sell a $100 slice when it rallies >= +60 bps, keeping
  exposure between a $500 floor and a $900 target of the $1,000 start.
- Pace-keeper: if 10 bars pass with no trade, force one $100 slice trade
  (buy on a flat-or-down 5-bar return, sell on an up one), so trade
  density stays ~1 per 10 bars in any 4h window.
- Stop-loss: if the position falls -150 bps below its average entry cost,
  sell everything.

All arithmetic is integer; no clock, no randomness, no network, no files
outside the repo. Decisions depend only on bar closes and the account the
harness reports, so two executions on the same window are byte-identical.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
SLICE_USDC = 100_000_000          # $100 in quote units (6 decimals)
TARGET_BPS = 9000                 # 90% of start capital
FLOOR_BPS = 5000                  # 50% of start capital
DIP_BPS = 60                      # 30-bar drop that triggers a buy slice
RALLY_BPS = 60                    # 30-bar rise that triggers a sell slice
PACE_BARS = 10                    # max bars without a trade
STOP_BPS = 150                    # stop-loss vs average entry, in bps
MAX_SLIPPAGE_BPS = 100            # 1-bar moves reach ~52 bps; headroom
SELL_BUFFER_BPS = 200             # sell 2% over the $100 slice: the harness
                                  # rejects a partial sell worth < $100 at the
                                  # decision close, and integer truncation of
                                  # qty_for($100) lands $0.000001 under it


class Rider:
    def __init__(self):
        self.closes = []          # latest close per bar, ints (price scale)
        self.bars_since_trade = 0
        self.start_capital = 0

    def on_hello(self, state):
        self.start_capital = int(state.hello["capital"]["quote_units"])

    def position_value(self, state):
        held = state.positions.get(SYMBOL)
        if held is None or held.qty == 0:
            return 0
        return state.value(SYMBOL, held.qty)

    def avg_entry(self, state):
        """Average entry price (price-scale ints) from the harness cost basis."""
        held = state.positions.get(SYMBOL)
        if held is None or held.qty == 0:
            return None
        sym = state.symbols[SYMBOL]
        qs = state.hello["capital"]["quote_scale"]
        # value = qty * price * 10**qs // 10**(qty_scale + price_scale)
        # so price = cost * 10**(qty_scale + price_scale) // (qty * 10**qs)
        return held.cost * 10 ** (sym["qty_scale"] + sym["price_scale"]) // (
            held.qty * 10 ** qs
        )

    def qty_for(self, state, quote_units):
        """Quantity of the symbol worth quote_units at the latest close."""
        close = state.close(SYMBOL)
        sym = state.symbols[SYMBOL]
        qs = state.hello["capital"]["quote_scale"]
        return quote_units * 10 ** (sym["qty_scale"] + sym["price_scale"]) // (
            close * 10 ** qs
        )

    def ret_bps(self, n):
        """Return over the last n bars, in bps (integer math)."""
        if len(self.closes) <= n:
            return 0
        now = self.closes[-1]
        then = self.closes[-1 - n]
        return (now - then) * 10_000 // then

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        bar = state.latest.get(SYMBOL)
        if bar is None:
            return []
        self.closes.append(int(bar["c"]))
        self.bars_since_trade += 1

        target = self.start_capital * TARGET_BPS // 10_000
        floor = self.start_capital * FLOOR_BPS // 10_000
        pos_val = self.position_value(state)
        close = int(bar["c"])

        def buy_slice():
            room = min(SLICE_USDC, target - pos_val, state.cash)
            if room < SLICE_USDC:
                return None
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": SLICE_USDC,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]

        def sell_slice():
            room = min(SLICE_USDC, pos_val - floor)
            if room < SLICE_USDC:
                return None
            # Size the qty for $102, not $100: the harness values the qty
            # at the decision close and rejects a partial sell under $100.
            qty = self.qty_for(state, SLICE_USDC + SLICE_USDC * SELL_BUFFER_BPS // 10_000)
            held = state.positions.get(SYMBOL)
            if held is None or qty <= 0 or qty > held.qty:
                return None
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]

        order = None

        # 1. Stop-loss: whole position down vs average entry.
        entry = self.avg_entry(state)
        if entry is not None and pos_val > 0:
            if (close - entry) * 10_000 // entry <= -STOP_BPS:
                held = state.positions[SYMBOL]
                order = [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": held.qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]

        # 2. Core rotation on 30-bar moves.
        if order is None and len(self.closes) > 30:
            if self.ret_bps(30) <= -DIP_BPS and pos_val < target:
                order = buy_slice()
            elif self.ret_bps(30) >= RALLY_BPS and pos_val > floor:
                order = sell_slice()

        # 3. Pace-keeper: never go PACE_BARS without a trade, so the
        #    20-trade race guardrail is met in any 4h window.
        if order is None and self.bars_since_trade >= PACE_BARS and len(self.closes) > 5:
            if self.ret_bps(5) <= 0 and pos_val < target:
                order = buy_slice()
            elif self.ret_bps(5) > 0 and pos_val > floor:
                order = sell_slice()
            elif pos_val < target:
                order = buy_slice()
            elif pos_val > floor:
                order = sell_slice()

        if order is not None:
            self.bars_since_trade = 0
            return order
        return []


def main():
    rider = Rider()
    makefun_bars.run(rider.on_batch, on_hello=rider.on_hello)


if __name__ == "__main__":
    main()
