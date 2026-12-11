# Feasibility: moreira-muir-2017-market

**Overall:** FEASIBLE WITH LIMITS
The engine supports the rule, the user confirmed it, and the data is the paper's own
source covering its whole sample. Limits: a fixed volatility target replaces the paper's
full-sample constant, and leverage is capped at 1.5x.

## Data
- `FF_MKT`: total US market index built from Kenneth French daily `Mkt-RF` + `RF`
  (`data/french/derived/ff_mkt_daily.csv`, via `tools/french_to_prices.py`), daily,
  1926-07-01 to 2026-10-30, column `adj_close` (includes dividends).
- Problems reported by the engine: "FF_MKT data starts 1926-07-01, after paper start
  1926-01-01" and the same for the cash-rate file. The French data starts in July 1926.
- **Test window:** 1926-08-01 to 2015-12-31, chosen before any backtest; July 1926 warms up
  the 22-day variance. Data after 2015 is used only by the after-publication comparison.
- Cash rate: French `RF` column, converted to annual percent
  (`data/french/derived/ff_rf_daily.csv`).
- Data options: `--data data/french/derived/ff_mkt_daily.csv --cash-rate-file
  data/french/derived/ff_rf_daily.csv --start 1926-08-01 --end 2015-12-31`.

## Engine
- Confirmed by user: yes. `runnable_errors`: none.
- Not reproduced: regression alphas, the other factors, the full-sample constant c.

## Could an ordinary investor do this?
- Leverage: up to 1.5x, so a margin account and margin interest are needed; the stress
  test shows a no-leverage version.
- Trading: one adjustment a month, with an index fund.
