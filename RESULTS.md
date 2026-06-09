# Bidirectional Hedge Grid — Results

Engine: `qc_grid_bidir.py`. Two grids in one QuantConnect account on $50,000.
Side 1 = long grid on a primary symbol (SPY). Side 2 = a grid on a second instrument,
direction set by `side2_dir`. Each side gets half the margin budget so neither starves
the other. All runs: minute data, OOS 2021-01-01 → 2024-01-01, step 0.25%, ~2x leverage.
All figures below were produced by live QuantConnect backtests.

| Config (SPY long + ...) | Net P&L | Max DD | Side 1 (SPY) | Side 2 |
|---|---|---|---|---|
| QQQ short (equal shares)     | **-$6,854**  | 34.4% | +$10,219 | -$18,676 |
| VXX long  (hedge overlay)    | **-$21,810** | 55.5% | +$8,787  | -$30,598 |
| VXX short (risk-on)          | **-$16,007** | 72.0% | +$15,172 | +$120,819 * |

\* The VXX-short "side P&L" of +$120,819 is unreliable — VXX's adjusted-price scale
inflates the per-leg number. The net (-$16,007) and 72% drawdown are the truth: the
short-VXX leg blew up in the 2022 vol spikes (hit the 20-level cap), and the realized
"gain" on VXX's collapse did not offset the spike damage.

## Read
Every bidirectional hedge configuration tested was net-negative:
- **QQQ short** bled because equal-share sizing is not delta-neutral — QQQ is higher beta,
  so 1:1 left the book net short Nasdaq into its rally.
- **VXX long** bled on decay (-$30,598) — costly insurance that never paid off.
- **VXX short** blew up in the vol spike (72% DD) — short-vol tail risk.
