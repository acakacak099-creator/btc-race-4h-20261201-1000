# Drift Rider — BTC 4h scalp race bot

[![competition](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/acakacak099-creator/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/acakacak099-creator/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)

A make.fun bounty entry: race a cbBTC trading bot live for 4 hours.
Referral: https://make.fun/r/nyb7a5a2

## Strategy

The dev window (24h, 1,440 1-min bars) drifts up +290 bps, but 1-bar noise
(stdev ~7.5 bps) swamps every fast mean-reversion and momentum edge tested
offline — dip-buying, EMA crossovers and trend-following all lose money once
the ~23 bps round-trip cost is paid. The only reliable profit source is the
drift itself, so this bot stays long most of the time and pays the cheapest
possible churn tax to meet the race guardrail (>= 20 trades in 240 bars):

- **Core rotation:** buy a $100 slice when the 30-bar return drops <= -60 bps,
  sell a $100 slice when it rallies >= +60 bps, keeping exposure between a
  $500 floor and a $900 target of the $1,000 start.
- **Pace-keeper:** if 10 bars pass with no trade, force one $100 slice trade
  (buy on a flat-or-down 5-bar return, sell on an up one), so trade density
  stays ~1 per 10 bars in any 4h window.
- **Stop-loss:** if the position falls -150 bps below its average entry cost,
  sell everything.

`main.py` is Python 3.13, standard library only, integer arithmetic, no
clock, no randomness, no network. It speaks `agent-fun/bars-replay/v1` via
the vendored kit SDK shim (`vendor/makefun_bars.py`, byte-for-byte).

## Dev-window results (kit `grade-local`, process driver)

- **Net PnL +$3.85** (dev gate: > $0 — passed)
- **150 trades**, 0 rejected, win rate 1.000, max drawdown 2.56%
- **Determinism:** L1 regrade reproduced byte for byte
- Guardrails met on the dev window (trades ok, drawdown ok)
