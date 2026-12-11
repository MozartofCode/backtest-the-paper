# Data sources for the ten-paper study

Price files stay in `data/` and are never committed; only this file is. Each source's
terms were checked on 10 December 2026, before any download. "Downloaded" stays *pending*
until a file is actually fetched. Missing data is never replaced with made-up data.

## Sources

| Source | What | Terms (as checked) | Fits | Downloaded |
|---|---|---|---|---|
| [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) | US market and risk-free returns (daily from 1926, monthly); decile portfolios sorted on past returns (12-2, 1-0, 60-13 months) and residual variance | Freely published with a copyright notice (Fama and French); no formal terms of use found; citation requested; built from CRSP data. Personal research use only, no redistribution | 4, 5, 7, 8, 9; risk-free rate | 2026-12-10: six zips in `data/french/` (files dated 2026-12-08 inside) |
| [FRED](https://fred.stlouisfed.org/legal/terms/), series DTB3 (daily) and TB3MS (monthly), 3-month Treasury bill | Cash rate | US government data (Board of Governors H.15). FRED terms: cite FRED, keep any copyright notice (none shown for these series), no scraping or bulk downloading. One CSV per series through the normal download link | cash rate for all papers | 2026-12-10: `data/fred/DTB3.csv` (from 1954-01-04), `data/fred/TB3MS.csv` |
| Yahoo Finance via `yfinance` (the engine's `fetch-data`) | Daily index and ETF prices | Unofficial library; Yahoo's terms allow personal use and forbid redistribution. Index series (`^`) carry no dividends. Dow (`^DJI`) only from 1992; most ETFs from 1993–2006 | 1 (out of sample), 2 and 3 (ETF proxies) | 2026-12-10 (yfinance 1.2.0): `data/yahoo/DJI_daily.csv` (^DJI 1992-01-02 to 2025-12-31); `data/yahoo/faber_etfs_monthly.csv` (SPY from 1993, EFA 2001, IEF 2002, VNQ 2004, GSG 2006, all to 2025-12) |
| [AQR data library](https://www.aqr.com/Insights/Datasets) | TSMOM factor returns (1985–2009, and updated) | Citation requested; terms are in a tab in each spreadsheet (not yet read). These are the strategy's **returns**, not asset prices, so they can't be used to backtest the rules | reference only | not planned |
| FRED series DJIA | Dow Jones daily | © S&P Dow Jones Indices; reproduction needs written permission; about 10 years of history only | — | not used |

## What each paper can use

| # | Paper's data | Best permitted data | Label |
|---|---|---|---|
| 1 | Dow Jones daily, 1897–1986 | `^DJI` from Yahoo, 1992–2024 (only after publication). A long Dow history needs a file from you (e.g. MeasuringWorth or Stooq; check their terms) | different dates |
| 2 | Five asset classes, monthly, from 1973 | ETF proxies (S&P 500, developed ex-US stocks, Treasuries, REITs, commodities): common history only from about 2006, almost all after publication. US stocks alone from 1926 via the French library | funds instead of indexes; different dates |
| 3 | 58 futures contracts (AQR's copy of the data runs 1985–2009) | ETF proxies for a few equity, bond, commodity and currency markets, from about 2006 | funds instead of futures; far fewer assets; different dates |
| 4 | Daily factor returns from the French library | French daily market and risk-free returns, 1926 onward (the same source the paper used, for the market factor) | close to a replication for the market factor only |
| 5 | Individual NYSE/AMEX stocks (CRSP) | French decile portfolios on prior 12-2 month return | **approximation, not a replication** |
| 6 | Individual stocks (CRSP), ranked by nearness to the 52-week high | No permitted portfolio data sorted on the 52-week high | **NOT TESTABLE** without stock-level data |
| 7 | Individual stocks (CRSP), monthly reversal (1934–87 per a summary) | French decile portfolios on prior 1-month return | **approximation, not a replication** |
| 8 | Individual NYSE stocks (CRSP), 3–5 year winners and losers | French decile portfolios on prior 60-13 month return | **approximation, not a replication** |
| 9 | Individual stocks (CRSP), idiosyncratic volatility | French portfolios on residual variance (the residuals are from a different model) | **approximation, not a replication** |
| 10 | Individual stocks (CRSP), daily, 1962–2002 | No permitted stock-level history with delisted firms | **NOT TESTABLE** without stock-level data |

Periods in the left column come from search summaries, not the papers; each is checked
against the paper's own text at extraction.

Stock-level data with delisted companies (CRSP or similar) is licensed, usually through
a university. If you have such access, papers 5–10 can be tested on it instead.

## Engine note

Papers 5, 7, 8 and 9 on portfolio data are not "rank individual stocks" strategies any
more. They become "long the top portfolio, short the bottom one": engine type
`portfolio_spread` (DECISIONS.md #58). French files give returns, which
`tools/french_to_prices.py` turns into price indexes (cumulative growth of $1); that is a
change of format, not new data.

## Derived files (format change only, made 2026-12-10)

All value-weighted, monthly, from the files in `data/french/`; not committed.

| File | From | Symbols | Period |
|---|---|---|---|
| `data/french/derived/mom_12_2_vw_monthly.csv` | 10_Portfolios_Prior_12_2 | `MOM_Lo_PRIOR` … `MOM_Hi_PRIOR` | 1927-01 to 2026-10 |
| `data/french/derived/rev_1_0_vw_monthly.csv` | 10_Portfolios_Prior_1_0 | `REV_Lo_PRIOR` … `REV_Hi_PRIOR` | 1926-02 to 2026-10 |
| `data/french/derived/ltr_60_13_vw_monthly.csv` | 10_Portfolios_Prior_60_13 | `LTR_Lo_PRIOR` … `LTR_Hi_PRIOR` | 1931-01 to 2026-10 |
| `data/french/derived/resvar_vw_monthly.csv` | Portfolios_Formed_on_RESVAR (deciles) | `RESVAR_Lo_10` … `RESVAR_Hi_10` | 1963-07 to 2026-10 |
| `data/french/derived/ff_mkt_monthly.csv`, `ff_rf_monthly.csv` | F-F_Research_Data_Factors (monthly) | `FF_MKT`; cash rate | 1926-07 to 2026-10 |
| `data/french/derived/ff_mkt_daily.csv`, `ff_rf_daily.csv` | F-F_Research_Data_Factors_daily | `FF_MKT`; cash rate | 1926-07-01 to 2026-10-30 |

Only the value-weighted tables were converted so far. The same files also hold
equal-weighted tables, which some papers used. PREREGISTRATION.md does not fix which one to
use: that is chosen and confirmed at each paper's extraction, before any backtest.
