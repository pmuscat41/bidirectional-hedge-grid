# Notes — Why the bidirectional hedge grid was abandoned

## The idea
A grid is a short-volatility harvester that loses to buy-and-hold on a trending market
(it gives up the drift). The bidirectional version tries to be delta-neutral: long grid on
SPY, short grid on a second instrument, so the benchmark becomes cash, not buy-and-hold.

## What killed it
1. **Equal-share sizing is not delta-neutral.** The QQQ-short leg carried more Nasdaq beta
   than the SPY-long leg hedged, so the book was net-directional and bled in the Nasdaq rally.

2. **Looked for a proper hedge ratio via cointegration — SPY/QQQ are NOT cointegrated.**
   Engle-Granger over 2015-2024: coint p = 0.37 (full), 0.054 (2021-24) — fails. The hedge
   ratio (beta) is unstable across windows (~0.95 full vs ~0.69 recent), and the spread
   trends (Nasdaq outperformance). There is no stable hedge ratio to make the book neutral,
   so a fixed-ratio equity hedge grid is structurally fighting a drift.

3. **VXX as the second leg fails both ways.** Long VXX bleeds on decay; short VXX blows up
   in the vol spike. You cannot insure a short-vol book by selling (or buying) more vol.

## Conclusion
The bidirectional *equity/VXX* hedge grid has no edge — confirmed by live backtests above.
The hedge-ratio question pointed the work toward genuinely cointegrated, fast-reverting
pairs (FX), which is the live research thread; those results live in a separate writeup.

All numbers in RESULTS.md are from live QuantConnect backtests, not estimates.
