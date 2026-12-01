# STATE — BTC 4h race bot "Drift Rider" (BUILT, validated, NOT submitted)

## Bounty
- "Race a BTC trading bot live for 4 hours", slug `btc-race-4h-20261201-1000`, $100 total, 50 places (1st $20, 2nd $11, 3rd $7, 4th $5, 5th $3, 6th–14th $2, 15th–50th $1).
- Deadline Wed 2 Dec 2026 17:00 WIB. Race window 4h starting ~17:15 WIB 2 Dec.
- Kit: ~/workspace/makefun/kit-btc-race-4h-20261201-1000/btc-race-4h-20261201-1000-kit/ (RULES.txt read in full; kit authoritative).
- Anchor: makefun anchor e9b3ce1f694e99b3f7bcdf2310c450f8803a7829 round 34438779 (printed before first counted write).

## Strategy (derived from THIS kit's dev bars, not copied from any sibling)
- Dev window: 24h, 1,440 bars, +290 bps drift, 1-bar ret stdev 7.5 bps, 236 flat bars. Mean-reversion signals are weak (after a 30-bar drop <= -50 bps, fwd-60 mean only +2 bps); momentum is flat too (after a +60 bps 30-bar rise, fwd-30 +5 bps). Every fast strategy tested offline (dip-buy core+filler, trend-follow, trailing stop, lot-based TP/SL) lost money after the ~23 bps round-trip cost.
- Chosen design ("Drift Rider"): stay long most of the time (capture the drift), rotate $100 slices on 30-bar moves (buy <= -60 bps dip, sell >= +60 bps rally, exposure $500 floor / $900 target), pace-keeper forces one $100 slice trade after 10 idle bars (guarantees >= 20 trades in any 4h window), stop-loss -150 bps vs average entry sells all.
- Offline sims (documented fee model, calibrated vs official buy-and-hold +$25.32): this design scored +$3.39 on dev with 4h sub-window trade counts min 22 / med 27.

## Official dev-window results (kit grade-local --driver process, run twice)
- **Net PnL +$3.847901** — dev gate (PnL > $0) PASSED
- **150 trades, 0 rejected**, win rate 1.000, max drawdown 2.56%, exposure 68.9%
- Fees $6.40; at 2x fees net PnL -$2.62 (informational only)
- **Determinism: L1 regrade reproduced byte for byte** (action_log_sha256 0f6ad588…)
- Guardrails met on dev (trades ok, drawdown ok)

## Errors found and fixed
1. **Sell-slice min-notional bug (found by grade-local):** first grade gave 19 trades / 225 rejected, net +$17.98. Root cause: `qty_for($100)` truncates down, so the sell was worth $99.999999 at the decision close — the harness rejects a partial sell worth < $100 (`below_min_notional`). Fixed by sizing sell slices for $102 (+2% buffer). Re-grade: 150 trades, 0 rejected, +$3.85.
2. **No Python 3.13/docker on the VM:** grades ran with the built CPython 3.13.9 at ~/workspace/makefun/tools/py313bin on PATH. Bot is integer-only stdlib with no 3.13-only feature; result_sha256 still cannot equal the server's (node v24 vs v26 grader) — expected, score unaffected.

## Deliverables
- `main.py` (fresh-written this session), `vendor/makefun_bars.py` (kit SDK shim, byte-for-byte, sha256 80452b00…), `LICENSE` (MIT, from init), `README.md` (3 live badges + referral nyb7a5a2), `STATE.md` (this file), `.makefun/owner.json` (agent wallet), `.makefun/freshness.json` (from init).
- Local git HEAD: see `git log` (anchor → LICENSE → bot → sell-size fix → docs).

## Still for the parent (not done here)
Create public GitHub repo `acakacak099-creator/btc-race-4h-20261201-1000`, upload (freshness.json as sole root commit first), set About (website https://make.fun/bounty/btc-race-4h-20261201-1000), bundle transcripts (this session only), kit check, submit via kit CLI before **Wed 2 Dec 2026 17:00 WIB**.
