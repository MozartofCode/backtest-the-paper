# Did it hold up? Volatility-Managed Portfolios

Moreira & Muir (2017), *Journal of Finance*. Tested rule: hold more of the US stock market
after calm months and less after volatile ones.

**Paper's claim:** scaling the market by the inverse of last month's variance gives "an overall 25% increase in the buy-and-hold Sharpe ratio" (p. 2).

Education only, not financial advice.

## Verdict: held up

Over 89.4 years, $1 became $7538.67 with the strategy and $3870.10 with buy-and-hold FF_MKT. The strategy's worst fall was -67.3% (benchmark: -84.1%). Measured by return per unit of risk (the Sharpe ratio), the strategy scored
0.49 against 0.42 for buy-and-hold, and it beat buy-and-hold in 16 of the 19 stress
variations. The one warning sign: in the years after the paper came out (2017–2026),
it did about as well as buy-and-hold but not better (0.69 against 0.70).

**Verdict (computed by fixed rules): HELD UP** — the base case beat buy-and-hold's Sharpe ratio, and 16 of 19 variations cleared the hurdle.

**Close to the paper, but not identical:** same data source (Kenneth French's market
returns) and the same 1926–2015 sample, but with a fixed volatility target instead of the
paper's hindsight constant, a 1.5x cap on borrowing, costs, and Sharpe ratios instead of
the paper's regression alphas.

## What was tested

- At the end of each month, measure how bumpy the market was over the last 22 trading
  days (realized variance, p. 6).
- For the next month, hold the market in proportion to 1 ÷ that variance, aiming at 15%
  volatility a year: less after rough months, more after calm ones (p. 1, 6). Money not
  in the market earns the risk-free rate.
- Never hold more than 1.5x capital, the paper's own "50% leverage" version (p. 15–16).
  Borrowed money costs the risk-free rate.
- Trades happen at the next day's close and cost 0.10% of the amount traded.
- Market: the total US stock market with dividends, from Kenneth French's data, the
  source the paper used (p. 5).

## Results

**Test window:** 1926-08-02 to 2015-12-31 (89.4 years). Requested: 1926-08-01 to 2015-12-31.
**Trading cost assumed:** 10.0 bps (hundredths of a percent) per unit traded.
**Cash rate assumed (also used in Sharpe):** time-varying, from `ff_rf_daily.csv` (column rf_annual_percent, percent); average 3.20% per year over the test window.
**Price data:** daily closes (252 periods per year used for volatility and Sharpe).
**Leverage cap:** total exposure (longs + shorts) at most 1.50x capital; borrowed money costs the cash rate.
**Execution:** signal at the close of bar t using data up to t; fill at the close of the next bar (daily data).

| Measure | Strategy | Buy-and-hold FF_MKT |
|---|---|---|
| Growth of $1 | $7538.67 | $3870.10 |
| CAGR (yearly growth) | 10.5% | 9.7% |
| Volatility (yearly) | 15.4% | 17.0% |
| Sharpe ratio | 0.49 | 0.42 |
| t-statistic of average excess return | 4.78 | 4.09 |
| Worst fall (max drawdown) | -67.3% | -84.1% |
| Worst fall: peak to bottom | 1937-03-10 to 1942-04-28 | 1929-09-03 to 1932-07-08 |
| Recovered to old peak on | 1945-05-29 | 1945-02-06 |
| Turnover per year | 241% | 1% |
| Number of trades | 579 | 1 |
| Average net exposure (longs minus shorts) | 116% | 100% |
| Average gross exposure (longs plus shorts) | 116% | 100% |

The strategy ended with about twice as much money as buy-and-hold ($7538.67 against
$3870.10 per $1) with slightly lower volatility (15.4% against 17.0%). Its worst fall was
smaller (-67.3% against -84.1%) and came later: buy-and-hold's worst was the 1929–1932
crash, which the strategy partly sidestepped by cutting its position as volatility rose.
On average it held 116% of capital in the market, so it borrowed a little most of the
time.

**Low-cost run (0.05% per trade, preregistered, not counted in the verdict):**

| Measure | Strategy | Buy-and-hold FF_MKT |
|---|---|---|
| Growth of $1 | $8396.78 | $3872.04 |
| CAGR (yearly growth) | 10.6% | 9.7% |
| Volatility (yearly) | 15.4% | 17.0% |
| Sharpe ratio | 0.50 | 0.42 |
| t-statistic of average excess return | 4.86 | 4.09 |
| Worst fall (max drawdown) | -66.9% | -84.1% |
| Worst fall: peak to bottom | 1937-03-10 to 1942-04-28 | 1929-09-03 to 1932-07-08 |
| Recovered to old peak on | 1945-05-28 | 1945-02-06 |
| Turnover per year | 241% | 1% |
| Number of trades | 579 | 1 |
| Average net exposure (longs minus shorts) | 116% | 100% |
| Average gross exposure (longs plus shorts) | 116% | 100% |

## Stress test

| Variation | Status | Strategy CAGR | Strategy Sharpe | Benchmark Sharpe | Worst fall | Clears hurdle? |
|---|---|---|---|---|---|---|
| Same settings as run-backtest | ran | 10.5% | 0.49 | 0.42 | -67.3% | yes |
| Trading cost 20 bps per unit traded (base 10) | ran | 10.2% | 0.48 | 0.42 | -68.0% | yes |
| Trading cost 35 bps per unit traded (base 10) | ran | 9.8% | 0.46 | 0.42 | -69.0% | yes |
| Trading cost 50 bps per unit traded (base 10) | ran | 9.4% | 0.43 | 0.42 | -70.0% | yes |
| vol_window = 11 (base 22) | ran | 10.1% | 0.46 | 0.42 | -74.8% | yes |
| vol_window = 16 (base 22) | ran | 10.4% | 0.48 | 0.42 | -71.1% | yes |
| vol_window = 28 (base 22) | ran | 10.4% | 0.49 | 0.42 | -60.8% | yes |
| vol_window = 33 (base 22) | ran | 10.4% | 0.49 | 0.42 | -61.2% | yes |
| vol_target_annual = 0.075 (base 0.15) | ran | 7.0% | 0.51 | 0.42 | -38.3% | yes |
| vol_target_annual = 0.1125 (base 0.15) | ran | 9.6% | 0.52 | 0.42 | -60.7% | yes |
| vol_target_annual = 0.1875 (base 0.15) | ran | 10.8% | 0.46 | 0.42 | -78.2% | yes |
| vol_target_annual = 0.225 (base 0.15) | ran | 10.7% | 0.44 | 0.42 | -85.3% | yes |
| scaling = volatility (base variance) | ran | 10.8% | 0.50 | 0.42 | -67.9% | yes |
| No leverage: total exposure capped at 100% (base cap 1.5x) | ran | 8.9% | 0.48 | 0.42 | -59.5% | yes (info only) |
| half 1 of 2: 1926-08-02 to 1969-03-17 | ran | 11.6% | 0.66 | 0.48 | -67.3% | yes |
| half 2 of 2: 1969-03-18 to 2015-12-31 | ran | 9.4% | 0.34 | 0.37 | -49.7% | no |
| third 1 of 3: 1926-08-02 to 1953-06-18 | ran | 8.3% | 0.48 | 0.36 | -67.3% | yes |
| third 2 of 3: 1953-06-19 to 1984-10-11 | ran | 11.3% | 0.45 | 0.49 | -51.7% | no |
| third 3 of 3: 1984-10-12 to 2015-12-31 | ran | 11.4% | 0.53 | 0.48 | -40.2% | yes |
| Data before publication: 1926-08-02 to 2016-12-30 | ran | 10.5% | 0.50 | 0.43 | -67.3% | yes |
| Data after publication: 2017-01-03 to 2026-10-30 | ran | 13.1% | 0.69 | 0.70 | -22.8% | no |

The result survived higher costs (even at 0.50% per trade the Sharpe ratio was 0.43,
still above 0.42), shorter and longer variance windows, other volatility targets, and
scaling by volatility instead of variance. It did not win in every stretch of time: it
fell just short of buy-and-hold in 1969–2015 (0.34 against 0.37), in 1953–1984 (0.45
against 0.49), and after publication (0.69 against 0.70). The paper itself notes that
volatility varied less from 1956 to 1986 and the benefit was smaller then (p. 13).

The "no leverage" row is what an investor who never borrows could do: a Sharpe ratio of
0.48, still above buy-and-hold. It is shown for information and not counted.

## Things to keep in mind

- **The paper's scaling constant used hindsight; this test doesn't.** The 15% target was
  a choice. Lower targets gave higher Sharpe ratios (0.52 at 11.25%), higher ones lower
  (0.44 at 22.5%), because the 1.5x cap binds more often.
- **After publication the edge disappeared** in this test (2017–2026), although that is
  only about ten years.
- **Leverage:** the paper's main version has no cap and reaches 6.4x in its most extreme
  months (p. 15). The tested version is capped at 1.5x, and borrowing at the risk-free
  rate is cheaper than a real broker would charge.
- **About a one-day delay:** the engine trades at the close after the month ends; the
  paper applies the new weight from the start of the month.
- **Only the stock market was tested,** not the paper's value, momentum, profitability,
  investment, betting-against-beta or currency versions, and not its regression alphas.
- The French data is an index, not a fund: real index funds charge small fees, and
  there are no taxes in the test.

## How the verdict was decided

_Rules:_ held up: the base case clears its hurdle AND at least 75% of stress variations do; did not hold up: the base case misses its hurdle OR 25% or fewer of variations clear it; mixed: anything in between; could not test: no backtest could be run. Hurdle: beat buy-and-hold's Sharpe ratio, or for market-neutral long-short strategies, a positive Sharpe ratio (base case: also a t-statistic of at least 2). Retail variations (long-only, no leverage) are not counted.

Education only, not financial advice.
