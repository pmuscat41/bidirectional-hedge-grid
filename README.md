# Bidirectional Hedge Grid

A two-sided grid on QuantConnect: a long grid on a primary symbol (SPY) plus a second grid
on a different instrument (QQQ short, or VXX long/short), each given half the margin budget.
The goal was a delta-neutral, cash-benchmarked grid instead of a buy-and-hold-dominated one.

- **`qc_grid_bidir.py`** — the engine (pure QuantConnect algorithm, no credentials).
- **`RESULTS.md`** — live backtest results for every configuration tested.
- **`NOTES.md`** — why it was abandoned (no stable hedge ratio; short-vol tail).

**Bottom line:** every configuration was net-negative out-of-sample. See NOTES.md.
