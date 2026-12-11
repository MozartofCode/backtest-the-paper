# Learn the ideas behind paper-checker

**Education only, not financial advice.**

Each section: what it is, a tiny example, and where the code handles it.

---

## Backtest

A **backtest** asks: "If I had followed these rules in the past, what would have
happened?" It replays history day by day, applying the rules using only what was known on
each day. It is a simulation, not a promise.

Code: the day-by-day loop is `run_backtest` in [engine/backtest.py](engine/backtest.py).

## Buy-and-hold benchmark

The simplest alternative to any strategy: buy once, hold forever. A strategy that does
more work (and pays more trading costs) should beat it, at least on a risk-adjusted
basis, or why bother?

*Example:* buy AAA at $100 on day one; it is $150 at the end; buy-and-hold made 50%
(minus one trading cost).

Code: the benchmark block at the end of `run_backtest` in
[engine/backtest.py](engine/backtest.py).

## Moving average

The **average price over the last N days**, recalculated each day so it "moves". It smooths
out daily noise.

*Example (3-day simple moving average):* closes 10, 11, 12 → average 11. Next day closes
at 13 → the window is now 11, 12, 13 → average 12.

An **exponential** moving average gives recent days more weight, so it reacts faster.

Code: `simple_ma` and `exponential_ma` in [engine/signals.py](engine/signals.py).

## Moving-average crossover

A trend-following rule: **hold the asset while a short (fast) average is above a long
(slow) average; otherwise hold cash.** The idea: when recent prices are above the longer
trend, the trend is up.

*Example:* 50-day average = 105, 200-day average = 100 → fast above slow → hold. A month
later the 50-day falls to 98 → sell and hold cash.

A common variant is "price above its 200-day average", which is a crossover with a 1-day
fast average (`fast_window: 1`).

Code: `ma_crossover_targets` in [engine/signals.py](engine/signals.py).

## Momentum

"Winners keep winning (for a while)." Each period, **rank a few assets by their past
return and hold the best ones.** Many papers skip the most recent month because very
short-term moves tend to reverse.

*Example:* over the last 12 months A rose 10%, B fell 5%, C rose 20%. Hold the top 1 → C.
Hold the top 2 → C and A, half the money each. With an "absolute" filter, an asset is held
only if its own return is positive, so B could never be picked.

Code: `momentum_targets` in [engine/signals.py](engine/signals.py).

---

## The numbers in a report card

All of these are computed in [engine/metrics.py](engine/metrics.py).

### CAGR (compound annual growth rate)

The steady yearly return that would turn the starting amount into the final amount.

*Example:* $1 becomes $2 in 10 years. CAGR = 2^(1/10) − 1 ≈ **7.2% a year** (not 10%,
because growth compounds).

Code: `cagr`.

### Volatility

How much the value jumps around, as a yearly percentage. Higher = bumpier ride.
Calculated from the spread (standard deviation) of daily returns, scaled up by √252
(about 252 trading days in a year).

*Example:* a portfolio that goes +1%, −1%, +1%, −1% every day has daily spread of about 1%,
which is about 1% × √252 ≈ **16% a year**.

Code: `volatility`.

### Sharpe ratio

Return per unit of bumpiness, after subtracting what cash would have paid.
**(return − cash rate) ÷ volatility.** Higher is better. Long-run figures for broad stock
indexes are often quoted somewhere around 0.3–0.5; a very high number in a backtest is a
warning sign worth investigating.

*Example:* 8% return, 2% cash rate, 12% volatility → (8 − 2) ÷ 12 = **0.5**.

The report always states the cash rate used, because the answer depends on it.
paper-checker uses daily returns for this (see `sharpe`), so its result can differ
slightly from the simple yearly formula above.

Code: `sharpe`.

### Maximum drawdown (worst fall)

The biggest drop from a previous high to a later low. It answers "how bad did it get?",
which matters because people often abandon a strategy during a deep fall.

*Example:* $100 → $150 → $90 → $160. The worst fall is from $150 to $90:
90 ÷ 150 − 1 = **−40%**. Note that after a 40% fall you need a 67% gain just to get back.

Code: `max_drawdown` (it also reports the peak, bottom and recovery dates).

### Turnover

How much of the portfolio is traded, per year. More turnover = more costs.

*Example:* in a $100 portfolio, selling all of A ($100) and buying B ($100) is 200%
turnover. Doing that 3 times a year is 600% a year.

Code: counted where orders are filled in `run_backtest`
([engine/backtest.py](engine/backtest.py)); reported by `summarize`.

### Number of trades

How many individual buys and sells happened (one asset on one day = one trade).

### Trading costs

Every trade costs something: commission plus the gap between buying and selling prices
("slippage" / "spread"). Measured in **basis points** (bps): 1 bp = 0.01%.

*Example:* trading $10,000 at 10 bps costs $10. A strategy trading 600% a year at 10 bps
loses about 0.6% a year to costs.

Code: the `cost =` line in `run_backtest`.

### Short selling

Selling borrowed shares, hoping to buy them back cheaper. You profit when the price falls
and lose when it rises, without limit. You pay a fee to borrow the shares.

*Example:* short $1,000 of a stock; it falls 10%; you buy back for $900 and keep $100,
minus the borrow fee (say 1% a year = about $0.83 a month).

Code: negative weights in `run_backtest` ([engine/backtest.py](engine/backtest.py));
the borrow fee is `borrow_per_bar`.

### Leverage

Holding positions worth more than your money, using borrowed money. Gains and losses grow
in the same proportion. paper-checker caps total exposure at `max_gross_leverage`.

*Example:* $1,000 of capital at 2× leverage holds $2,000 of stock. A 10% fall loses $200,
or 20% of your money. A 50% fall wipes you out.

Code: `cap_gross` in [engine/strategies.py](engine/strategies.py).

### Long-short (market-neutral) portfolios

Buy one group (say the past winners) and short another (the past losers) for the same
amount. The market's ups and downs mostly cancel; what's left is the difference between
the groups. Papers report this "long minus short" return.

*Example:* winners rise 3% in a month, losers rise 1%: long $1 and short $1 earns 2%,
whatever the market did.

Code: `cross_sectional`, `pairs` and `portfolio_spread` in [engine/strategies.py](engine/strategies.py).

### t-statistic

How many "standard errors" the average return is above zero: average ÷ (spread ÷ √number
of periods). Around 2 or more is the usual bar for "probably not luck".

*Example:* a strategy averages 0.5% a month with a 3% monthly spread over 144 months:
t = 0.5 ÷ (3 ÷ 12) = 2.0.

Code: `t_stat` in [engine/metrics.py](engine/metrics.py).

### Adjusted prices

Companies pay dividends and sometimes split their shares. An **adjusted** price series
rewrites past prices so that returns include dividends and ignore splits.

*Example:* a stock at $100 splits 2-for-1 and now trades at $50. Unadjusted prices show
a 50% "crash" that never happened; adjusted prices show no change. And a fund paying 2% a
year in dividends looks about 2% a year worse than it really was if you use unadjusted
closes.

Code: the loader prefers an adjusted-close column and warns otherwise; see
`load_prices` in [engine/data.py](engine/data.py).

### Cash rate

Money not invested is assumed to earn interest, usually the short-term Treasury bill
rate. It matters for trend strategies, which sit in cash a lot, and for the Sharpe ratio,
which subtracts it. Rates were above 10% a year in the early 1980s and near 0% in the
2010s, so one fixed number can be badly wrong for long tests; you can supply a rate file
that changes over time.

*Example:* a strategy is in cash half the time. At 8% cash rates, that half earns 4% a
year for the whole portfolio; at 0% it earns nothing.

Code: `load_rates` in [engine/data.py](engine/data.py); the per-period rate is applied in
`run_backtest` ([engine/backtest.py](engine/backtest.py)).

---

## Biases: why backtests often look better than reality

### Look-ahead bias

Using information **you would not have had yet**. The classic mistake: using today's
closing price to decide to buy at today's closing price. In real life you only know the
close once the market has closed.

*Example:* the price closes up 3% today; a buggy backtest "buys" at this morning's price
because it already knows today went up. That shows impossible profits.

**How paper-checker prevents it:** signals on day *t* use prices up to day *t* only; the
trade is filled at the close of day *t+1*. A test scrambles all prices after a chosen day
and checks that no earlier trade changes.

Code: the three-step loop in `run_backtest` ([engine/backtest.py](engine/backtest.py)) and
the proof in [tests/test_lookahead.py](tests/test_lookahead.py).

### Survivorship bias

Testing only on things that **still exist today** quietly removes the failures.

*Example:* testing a stock strategy from 2000 on today's 500 largest companies. Companies
that went bankrupt or shrank since 2000 are missing, so the past looks rosier than it was.

**How paper-checker handles it:** it cannot fix this for you; it depends on your data.
It is safest with assets that existed over the whole period (broad index funds). The
report card lists it as a limit. Check how your data was built.

Code: data loading in [engine/data.py](engine/data.py) (it uses exactly what you supply).

### Overfitting (data snooping)

Trying many settings and keeping the best one. With enough tries, something always looks
great in the past **by luck**.

*Example:* test moving averages of 10, 20, 30 … 300 days, and report only the 170-day one
because it did best. If 160 and 180 days did badly, 170 was probably luck.

**How paper-checker fights it:**
- the rules are fixed and confirmed **before** any backtest, and locked with a hash
  (`_check_lock` in [engine/__main__.py](engine/__main__.py));
- the stress test tries nearby settings and other time periods
  ([engine/stress.py](engine/stress.py));
- it compares before and after the paper was published (after publication is the closest
  thing to a fresh test);
- the verdict uses fixed rules written in advance ([engine/verdict.py](engine/verdict.py)).

---

## Synthetic data

Prices made by a random number generator, used for tests and demos. Any pattern found in
it is luck by construction. Everything produced from it is labelled **SYNTHETIC**.

Code: [engine/synth.py](engine/synth.py).
