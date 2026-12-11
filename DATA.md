# Price data for paper-checker

You supply the prices (or use the optional Yahoo download below). In most cases you can use
files **exactly as you downloaded them**: no editing needed.

## What files work

Any CSV file (a spreadsheet saved as "CSV") in one of these three shapes. All numbers below
are made up, only to show the layout.

**1. One file per asset** (the usual "download historical data" file). The file name
becomes the asset name: `SPY.csv` → `SPY`. Endings like `_us_d`, `-historical-data` or
`_prices` are removed.

```
Date,Open,High,Low,Close,Adj Close,Volume
2020-01-02,100.00,101.00,99.50,100.50,98.70,1000000
2020-01-03,100.50,100.90,99.80,100.10,98.31,950000
```

If the file name isn't a good asset name (e.g. `download (3).csv`), Claude can name it for
you: `--data SPY=download (3).csv`.

**2. One file, one column per asset**

```
Date,AAA,BBB
2020-01-02,100.00,50.00
2020-01-03,101.25,49.80
```

**3. One file, one row per asset per day**

```
date,symbol,close
2020-01-02,AAA,100.00
2020-01-02,BBB,50.00
```

## Many-stock papers

Papers that rank hundreds of stocks need one price series per stock. Any of the shapes
above works: one file per stock, one big long file, or one wide file. Set the universe to
`all_in_data` and every symbol except the benchmark is used.

- **Include stocks that later stopped trading** (bankrupt, taken over, delisted). If you
  only include stocks that exist today, failures are missing and results look better
  than they were (survivorship bias). paper-checker warns when no stock in your data
  stops trading.
- A stock that stops trading is sold at its last price. Real delisting losses are often
  bigger.
- **Value weighting** needs market caps: add a `market_cap` column to the long layout
  (`date,symbol,close,market_cap`).
- Monthly data is usually enough for monthly-rebalanced papers and is much faster.
  Residual-volatility and pairs papers need daily data.
- Speed (pure Python, typical laptop): 500 stocks × 40 years of monthly data ≈ 1 second
  per backtest; pairs on 200 stocks × 10 years of daily data ≈ 15 seconds. The stress
  test runs about 20 backtests.

## Which price is used

- If there is an **adjusted close** column ("Adj Close", "Adjusted Close"), it is used.
  Adjusted prices include dividends and splits, which is what you want.
- Otherwise "Close", "Close/Last", "Price" or "Last" is used, and the report warns that
  the prices may not include dividends. Over many years that can understate returns by a
  lot, and a stock split looks like a crash.

## Dates, numbers, gaps

- Dates such as `2020-01-02`, `20200102`, `Jan 2, 2020`, `02-Jan-2020`, `01/13/2020` or
  `13/01/2020` are understood.
- If dates could be read two ways (`03/04/2020`: March 4 or April 3?), paper-checker
  stops and asks. Answer "month first" (US style) or "day first".
- `$` signs, thousands separators (`1,234.50`) and European decimal commas (`1.234,50`
  in a `;`-separated file) are fine.
- Empty cells or `null` are skipped.
- The engine only uses days on which every asset it needs has a price.

## Daily, weekly or monthly

Daily, weekly and monthly prices all work; the frequency is detected automatically.
Many classic papers use **monthly** data, and a "10-month moving average" then means
10 monthly prices. If you use daily data instead, months are converted at 21 trading days
per month, and the report says so. Quarterly or yearly data is not supported.

## How much history

Include at least a year *before* the period you want to test (more for long lookbacks),
so that moving averages and lookback windows have data to start from.

## Cash rate file (optional)

Many papers assume your money earns the Treasury-bill rate while out of the market. You
can either use one fixed rate (e.g. 2% a year), or upload a file of rates over time, such
as a 3-month Treasury bill series:

```
observation_date,TB3MS
1990-01-01,7.64
1990-02-01,7.74
```

- One date column and one rate column.
- Rates in **percent per year** (5 = 5%) unless you say they are decimals (0.05).
- Monthly or daily rates both work. Each day uses the latest rate known on the previous
  day.
- To use a file, the strategy must say `"cash_rate_annual": "from_file"`. Choose this
  when confirming the rules, before any backtest.

## Where to get data

You can download prices yourself from any site whose terms allow it, or let paper-checker
fetch them from Yahoo Finance.

**Optional: automatic download from Yahoo Finance.** Ask Claude to "download the prices
from Yahoo Finance", or run it yourself:

```
pip install yfinance
python3 paper_checker.py fetch-data --symbols ^DJI,SPY --start 1990-01-01 --end 2024-12-31 --out data/prices.csv --accept-terms
```

- It uses `yfinance`, an unofficial library that isn't made or endorsed by Yahoo. It can
  break when Yahoo changes its site.
- **Personal use only.** Yahoo's terms don't allow sharing the downloaded data, so keep
  the files to yourself (`data/` is git-ignored).
- Stock and fund prices are adjusted for splits and dividends. **Index symbols** (those
  starting with `^`, such as `^DJI`) are price indexes with **no dividends**, which makes
  timing rules look better against buy-and-hold; reports say so.
- Prices are otherwise adjusted for splits. Weekly and monthly bars are dated at the
  end of their period. A `prices.csv.source.json` file records what was downloaded and
  when, and every report says the data came from Yahoo.
- **Check the history length.** For example, Yahoo's Dow Jones index (`^DJI`) starts in
  1992, long after many classic papers' samples began. The report shows the period
  actually tested.
- **No delisted stocks.** Yahoo only has stocks that still trade, so many-stock papers
  will look better than they really were (survivorship bias).
- In the Claude app, the code sandbox usually only reaches package sites. To allow the
  download, add `*.yahoo.com` under **Settings > Capabilities > Domain allowlist**, or
  just upload a file you downloaded yourself.

**Kenneth R. French Data Library (free, long US history).** The library publishes
*returns* in percent, from 1926, for the US market and for portfolios sorted on past
returns, size, value and more. It has no individual stocks. `tools/french_to_prices.py`
turns a returns file into a price index (growth of $1) the engine reads. That is a change
of format only: every output row comes from one input row, and a missing value stops the
script rather than being filled in.

- One series, e.g. the total market return (market minus risk-free, plus risk-free), with
  the risk-free rate written as a cash-rate file:
  `python3 tools/french_to_prices.py F-F_Research_Data_Factors_daily.csv --columns Mkt-RF,RF --symbol FF_MKT --out ff_mkt_daily.csv --rf-out ff_rf_daily.csv`
- Every portfolio of a sorted file as its own symbol, picking the table by its title:
  `python3 tools/french_to_prices.py 10_Portfolios_Prior_12_2.csv --table "Value Weight Returns -- Monthly" --each "Lo PRIOR,Hi PRIOR" --symbol MOM_ --out mom_deciles.csv`

The library asks to be cited, and its data is built from CRSP: keep it for personal
research and don't redistribute the files. A paper that ranks individual stocks, tested on
these portfolios with `portfolio_spread`, is an **approximation, not a replication**.

## Checking your files

Claude does this for you. By hand:

```
python3 paper_checker.py inspect-data --data SPY.csv --data TLT.csv
```

It shows how each file was read: shape, asset names, price column, date range, frequency
and any warnings.
