# Did it hold up? Simple Technical Trading Rules and the Stochastic Properties of Stock Returns

Brock, Lakonishok & LeBaron (1992), *Journal of Finance*. Tested rule: the Dow above or
below its 200-day average.

**Paper's claim:** on the Dow from 1897 to 1986, days after buy signals had higher returns than days after sell signals, which had negative returns (pdf 2, abstract; pdf 10, Table II).

Education only, not financial advice.

## Verdict: did not hold up

Over 33.0 years, $1 became $3.72 with the strategy and $14.51 with buy-and-hold ^DJI. The strategy's worst fall was -42.6% (benchmark: -53.8%). The strategy was calmer than holding the index and fell less in its worst
stretch, but it grew much less. Its Sharpe ratio (return per unit of risk) was 0.20,
against 0.41 for simply holding the Dow, and none of the 14 stress variations beat
buy-and-hold either.

**Verdict (computed by fixed rules): DID NOT HOLD UP** — the base case did not beat buy-and-hold's Sharpe ratio.

**This is not a replication.** The paper tested 1897–1986; this test uses 1993–2025, all
after the paper was published, because that is the data available. So it asks a
different question: did the rule keep working after it became famous?

## What was tested

- Each day, compare the Dow's close with its 200-day simple moving average (pdf 6,
  printed 1735; the paper calls 1-200 "the most popular" rule).
- Above the average: hold the Dow. Below: move to cash, earning the 3-month Treasury bill
  rate. The paper also mentions selling short on sell days (pdf 7, 9); the long-only
  version was chosen.
- No band around the average (pdf 9, printed 1738).
- Trades happen at the next day's close and cost 0.10% of the amount traded.
- Index: Dow Jones Industrial Average price index (`^DJI` from Yahoo Finance), like the
  paper's series without dividends (pdf 11, footnote 10).

## Results

**Test window:** 1993-01-04 to 2025-12-31 (33.0 years). Requested: 1993-01-01 to 2025-12-31.
**Trading cost assumed:** 10.0 bps (hundredths of a percent) per unit traded.
**Cash rate assumed (also used in Sharpe):** time-varying, from `DTB3.csv` (column DTB3, percent); average 2.47% per year over the test window.
**Price data:** daily closes (252 periods per year used for volatility and Sharpe).
**Data source:** Yahoo Finance, downloaded with yfinance (unofficial; personal use). History may be shorter than the paper's sample; no delisted stocks.
**Execution:** signal at the close of bar t using data up to t; fill at the close of the next bar (daily data).

| Measure | Strategy | Buy-and-hold ^DJI |
|---|---|---|
| Growth of $1 | $3.72 | $14.51 |
| CAGR (yearly growth) | 4.1% | 8.4% |
| Volatility (yearly) | 11.2% | 17.6% |
| Sharpe ratio | 0.20 | 0.41 |
| t-statistic of average excess return | 1.13 | 2.37 |
| Worst fall (max drawdown) | -42.6% | -53.8% |
| Worst fall: peak to bottom | 2000-01-14 to 2003-04-16 | 2007-10-09 to 2009-03-09 |
| Recovered to old peak on | 2017-02-13 | 2013-03-05 |
| Turnover per year | 906% | 3% |
| Number of trades | 299 | 1 |
| Average net exposure (longs minus shorts) | 75% | 100% |
| Average gross exposure (longs plus shorts) | 75% | 100% |

Holding the Dow turned $1 into $14.51; the rule turned it into $3.72. The rule was in
the market about three quarters of the time (75% average exposure), so it was less
bumpy (volatility 11.2% against 17.6%), and its worst fall was smaller (-42.6% against
-53.8%). But it switched in and out 299 times, often in sideways markets, and missed
much of the rise. Its worst fall started in January 2000 and it took until February
2017 to get back to that peak.

**Low-cost run (0.05% per trade, preregistered, not counted in the verdict):**

| Measure | Strategy | Buy-and-hold ^DJI |
|---|---|---|
| Growth of $1 | $4.32 | $14.52 |
| CAGR (yearly growth) | 4.5% | 8.4% |
| Volatility (yearly) | 11.2% | 17.6% |
| Sharpe ratio | 0.24 | 0.41 |
| t-statistic of average excess return | 1.36 | 2.37 |
| Worst fall (max drawdown) | -40.7% | -53.8% |
| Worst fall: peak to bottom | 2000-01-14 to 2002-06-04 | 2007-10-09 to 2009-03-09 |
| Recovered to old peak on | 2013-12-26 | 2013-03-05 |
| Turnover per year | 906% | 3% |
| Number of trades | 299 | 1 |
| Average net exposure (longs minus shorts) | 75% | 100% |
| Average gross exposure (longs plus shorts) | 75% | 100% |

Halving the cost helps ($4.32 instead of $3.72) but doesn't come close to buy-and-hold.

## Stress test

| Variation | Status | Strategy CAGR | Strategy Sharpe | Benchmark Sharpe | Worst fall | Clears hurdle? |
|---|---|---|---|---|---|---|
| Same settings as run-backtest | ran | 4.1% | 0.20 | 0.41 | -42.6% | no |
| Trading cost 20 bps per unit traded (base 10) | ran | 3.1% | 0.12 | 0.41 | -46.6% | no |
| Trading cost 35 bps per unit traded (base 10) | ran | 1.7% | -0.01 | 0.41 | -54.1% | no |
| Trading cost 50 bps per unit traded (base 10) | ran | 0.3% | -0.13 | 0.41 | -62.0% | no |
| slow_window = 100 (base 200) | ran | 3.2% | 0.12 | 0.41 | -48.2% | no |
| slow_window = 150 (base 200) | ran | 3.7% | 0.17 | 0.41 | -39.3% | no |
| slow_window = 250 (base 200) | ran | 4.3% | 0.21 | 0.41 | -38.0% | no |
| slow_window = 300 (base 200) | ran | 4.6% | 0.24 | 0.41 | -42.4% | no |
| ma_type = exponential (base simple) | ran | 4.1% | 0.20 | 0.41 | -47.2% | no |
| half 1 of 2: 1993-01-04 to 2009-06-26 | ran | 3.0% | 0.00 | 0.21 | -42.6% | no |
| half 2 of 2: 2009-06-29 to 2025-12-31 | ran | 5.1% | 0.38 | 0.64 | -20.7% | no |
| third 1 of 3: 1993-01-04 to 2003-12-26 | ran | 5.5% | 0.18 | 0.46 | -42.6% | no |
| third 2 of 3: 2003-12-29 to 2014-12-26 | ran | 2.8% | 0.19 | 0.29 | -17.8% | no |
| third 3 of 3: 2014-12-29 to 2025-12-31 | ran | 3.9% | 0.22 | 0.49 | -20.7% | no |
| Before publication (1992-12-01) | skipped: only 0 daily bars of data before 1992-12-01 | | | | | |
| Data after publication: 1993-01-04 to 2025-12-31 | ran | 4.1% | 0.20 | 0.41 | -42.6% | no |

The rule fell short of buy-and-hold's Sharpe ratio in every variation: with higher
costs, with averages from 100 to 300 days, with an exponential average, and in every
half and third of the period. Higher costs hurt most: at 0.35% per trade or more the
Sharpe ratio drops to zero or below. There is no data before publication inside the
test window, so that comparison was skipped.

## Things to keep in mind

- **Different period:** 1993–2025 instead of the paper's 1897–1986. The paper's own
  result is not re-checked here.
- **The result was partly known in advance:** this rule was run on similar Dow data on
  3 December 2026 for a demo, before this test was set up (see PREREGISTRATION.md).
- **Choices made by the user, not the paper:** long-only instead of short on sell days,
  a simple average, 0.10% costs, and the T-bill rate on cash.
- **No dividends** in the index. Holding the real Dow would have earned dividends too,
  which would make buy-and-hold look even better, since the rule sits out of the market
  for about a quarter of the time.
- **Not tested:** the paper's other rules (other average lengths, 1% bands, 10-day
  holds, trading-range breakouts) and its statistical tests.
- The engine trades at the next day's close, with no taxes.

## How the verdict was decided

_Rules:_ held up: the base case clears its hurdle AND at least 75% of stress variations do; did not hold up: the base case misses its hurdle OR 25% or fewer of variations clear it; mixed: anything in between; could not test: no backtest could be run. Hurdle: beat buy-and-hold's Sharpe ratio, or for market-neutral long-short strategies, a positive Sharpe ratio (base case: also a t-statistic of at least 2). Retail variations (long-only, no leverage) are not counted.

Education only, not financial advice.
