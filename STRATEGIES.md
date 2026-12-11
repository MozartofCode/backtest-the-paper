# Strategy families

paper-checker backtests seven families of rules. Step 1 (extract-strategy) maps a paper
onto one of them. If none fits, the paper is marked `unsupported` and gets a
"could not test" report.

Window lengths (`*_window`, `lookback_days`, `skip_days`, `hold_period`,
`holding_period`, `formation_period`, `trading_period`, `vol_window`, `vol_com`) are
counted in `window_unit`: `trading_days` (default), `weeks` or `months`. The engine
converts them to bars of your data (1 month = 21 trading days) and reports any rounding.

Positions are fractions of capital: +0.5 = long 50%, -0.5 = short 50%. Every rule
decides at a bar's close using data up to that close; the trade happens at the next
bar's close.

## Which family fits which idea

| Idea in the paper | Family |
|---|---|
| Hold when price (or a short average) is above a long moving average | `ma_crossover` |
| Same, with a band to avoid whipsaws, or holding a fixed number of days after each signal, or going short on sell signals | `ma_crossover` with `band`, `hold_period`, `position_mode` |
| Buy when the price breaks above its recent high (trading-range breakout) | `breakout` |
| Each month hold the best N of a few assets | `momentum` |
| Each asset long if its own past return is positive, short (or cash) if negative, sized by volatility | `time_series_momentum` |
| Hold more when recent volatility is low and less when it is high | `volatility_managed` |
| Rank many stocks by past return, 52-week-high nearness or volatility; buy one end, sell the other | `cross_sectional` |
| Find pairs of stocks that move together and bet on gaps closing | `pairs` |
| Buy one ready-made portfolio and sell another (e.g. the top and bottom deciles from a data library) when you don't have the individual stocks | `portfolio_spread` |

## Shared settings

| Setting | Where | Meaning |
|---|---|---|
| `universe` | top level | A list of symbols, or `"all_in_data"` = every symbol in the price files except the benchmark (for many-stock papers) |
| `benchmark` | top level | A symbol held as buy-and-hold, or `"equal_weight_universe"` = the average of all universe stocks each day |
| `constraints.max_gross_leverage` | `constraints` | Most total exposure (longs + \|shorts\|) per $1 of capital. 1 = no leverage. Use the paper's limit if it states one. **Required** for strategies that can lever |
| `constraints.borrow_fee_bps_annual` | `constraints` | Yearly cost of borrowing shares to sell short, in basis points of the short value (100 = 1% a year). **Required** for strategies that sell short; 0 is allowed but optimistic |

Assumptions the engine makes for every strategy:
- Money borrowed for leverage costs the cash rate, and cash from short sales earns it.
  Real brokers charge more and pay less.
- If losses use up all the capital, the strategy stops; there are no margin calls before
  that.
- Positions drift between trades. The leverage cap applies when a trade is placed, so a
  losing short (or a winning leveraged long) can grow beyond the cap until the next trade.
  `max_gross_exposure` in results.json shows how far it went. In the walkthrough, a
  1x-capped short reached 1.41x in November 2008.
- A stock that stops trading (delisted) is sold at its last known price. Real delisting
  returns are often much worse, so results for many-stock strategies can be too
  optimistic.
- No taxes, and no dividends unless your prices are adjusted for them.

## `ma_crossover`

| Parameter | Required | Meaning |
|---|---|---|
| `fast_window` | yes | Short average length; `1` means the price itself |
| `slow_window` | yes | Long average length |
| `ma_type` | yes | `simple` or `exponential` |
| `band` | no (0) | Signal only when fast is above slow × (1 + band), or below slow × (1 − band); inside the band: no position. 0.01 = 1% |
| `hold_period` | no (none) | If set: act only on the day a new signal starts, hold for this many bars, then go to cash; other signals during the hold are ignored |
| `position_mode` | no (`long_only`) | `long_only`: sell signal = cash. `long_short`: sell signal = short |

With several symbols, each gets an equal slot (1/N).

```json
"strategy_type": {"value": "ma_crossover", ...},
"parameters": {
  "fast_window": {"value": 1, ...}, "slow_window": {"value": 10, ...},
  "ma_type": {"value": "simple", ...}
},
"window_unit": {"value": "months", ...}
```

## `breakout`

| Parameter | Required | Meaning |
|---|---|---|
| `window` | yes | Look-back for the highest and lowest close (not counting today) |
| `band` | no (0) | Price must exceed the high × (1 + band) / fall below the low × (1 − band) |
| `hold_period` | no | As above: hold a fixed number of bars after each breakout |
| `position_mode` | no (`long_only`) | `long_short`: a downside breakout opens a short; `long_only`: it means cash |

Without `hold_period`, a position lasts until the opposite breakout.

## `momentum` (rotation among a few assets)

`lookback_days`, `skip_days`, `top_n`, `absolute_filter` (hold only if the past return is
above 0). Equal weight 1/top_n. Long-only.

## `time_series_momentum`

| Parameter | Required | Meaning |
|---|---|---|
| `lookback_days` | yes | Past-return window (e.g. 12 months) |
| `skip_days` | no (0) | Ignore the most recent bars |
| `vol_target_annual` | no | If set, each asset's position = (target ÷ its recent volatility) ÷ N; e.g. 0.40 |
| `vol_com` | no (60 trading days) | "Centre of mass" of the exponentially weighted volatility estimate |
| `position_mode` | no (`long_short`) | `long_only`: negative past return = cash instead of short |

Signals use raw past returns, not returns above the cash rate. Needs `max_gross_leverage`
when volatility scaling is on.

## `volatility_managed`

| Parameter | Required | Meaning |
|---|---|---|
| `vol_window` | yes | Bars of returns used to measure recent volatility (e.g. 1 month of daily data) |
| `vol_target_annual` | yes | Target volatility, e.g. 0.15 |
| `scaling` | no (`variance`) | `variance`: weight = (target ÷ recent vol)²; `volatility`: weight = target ÷ recent vol |

Weight is divided by the number of assets and capped by `max_gross_leverage`. Some papers
pick the scaling constant using the whole sample (hindsight); paper-checker uses a fixed
target instead. The Sharpe ratio doesn't depend on that constant unless the leverage cap
binds.

## `cross_sectional` (many stocks)

| Parameter | Required | Meaning |
|---|---|---|
| `signal` | yes | `past_return`, `nearness_to_high` (price ÷ highest price over the lookback), `volatility` (stdev of returns), `residual_volatility` (stdev of returns not explained by the benchmark, single-factor market model) |
| `lookback_days` | yes | Window for the signal |
| `skip_days` | no (0) | Gap between the end of the window and the decision (e.g. skip a month) |
| `direction` | yes | `long_high`: buy the highest signal, sell the lowest. `long_low`: buy the lowest (reversal, low volatility) |
| `select` + `select_value` | yes | `fraction` 0.1 = top/bottom 10% (deciles); `count` 35 = top/bottom 35 stocks |
| `holding_period` | yes | How long each portfolio is held |
| `overlap` | no (false) | true: start a new portfolio every rebalance and hold the average of the live ones (overlapping portfolios). false: form a new one only when the last one ends |
| `position_mode` | no (`long_short`) | `long_only`: buy leg only |
| `weighting` | no (`equal`) | `value`: weight by market cap (needs a `market_cap` column, see DATA.md) |

Each leg is $1 per $1 of capital: long-short means $1 long and $1 short, so
`max_gross_leverage` is 2 by default. Long-short versions are judged against zero
(does the long-minus-short return beat zero reliably?) rather than against buy-and-hold.
Ranking by return in excess of the market gives the same order as raw return, because
the market return is the same for every stock on a date. Residual volatility uses one
market factor, not three.

## `pairs`

| Parameter | Required | Meaning |
|---|---|---|
| `formation_period` | yes | Window used to find pairs (e.g. 12 months) |
| `trading_period` | yes | Window in which pairs are traded (e.g. 6 months) |
| `n_pairs` | yes | Number of closest pairs traded (e.g. 20) |
| `entry_threshold_sd` | yes | Open when the gap between normalised prices exceeds this many formation-period standard deviations (e.g. 2) |
| `overlap` | no (false) | true: start a new set of pairs every month (overlapping portfolios) |

Pairs are found by the smallest sum of squared differences of normalised prices over the
formation period, using stocks with a price on every bar of it. When the gap opens, it
shorts the richer stock and buys the cheaper one ($1 / n_pairs each). It closes when the
prices cross, and closes everything at the end of the trading period. Checked every bar.
Searching pairs takes time that grows with the square of the number of stocks: about 200
stocks is quick, 1,000 is slow in pure Python.

## `portfolio_spread` (ready-made portfolios)

| Parameter | Required | Meaning |
|---|---|---|
| `long` | yes | List of portfolio symbols to buy, $1 in total per $1 of capital, split equally |
| `short` | no (none) | List of portfolio symbols to sell short, $1 in total, split equally. Without it the strategy is long only |

Use it when a paper ranks individual stocks but you only have portfolios already sorted on
the same signal (for example the Kenneth French deciles on past returns). The portfolios do
the ranking; the engine only holds them. The weights are reset on every rebalance bar, so
the book trades the drift back each month. With a short leg it needs
`constraints.max_gross_leverage` and `constraints.borrow_fee_bps_annual`, and it is judged
against zero rather than buy-and-hold. A report on such a test must say it is an
**approximation, not a replication**: the portfolios' rules (breakpoints, weighting,
holding period) are the data library's, not the paper's.

