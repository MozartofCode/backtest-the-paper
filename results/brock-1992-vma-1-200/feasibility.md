# Feasibility: brock-1992-vma-1-200

**Overall:** FEASIBLE WITH LIMITS
The engine supports the rule and the user confirmed it, but the data covers 1992–2025,
not the paper's 1897–1986, so this is a test on later data, not a replication.

## Data
- `^DJI` from Yahoo Finance (`data/yahoo/DJI_daily.csv`), daily, 1992-01-02 to
  2025-12-31, column `adj_close`. It is a price index with no dividends, like the paper's
  series (pdf 11), but this flatters timing rules against buy-and-hold.
- Problems reported by the engine: "^DJI data starts 1992-01-02, after paper start
  1897-01-01"; "cash-rate file starts 1954-01-04, after the paper start 1897-01-01".
- **Test window:** 1993-01-01 to 2025-12-31, chosen before any backtest. 1992 is used
  only to warm up the 200-day average, so the strategy can trade from day one. The whole
  window is after publication (December 1992), so the before-publication comparison
  can't run.
- Cash rate: file `data/fred/DTB3.csv` (3-month T-bill, FRED), 1954-01-04 to 2026-12-09.
- Data options: `--data data/yahoo/DJI_daily.csv --cash-rate-file data/fred/DTB3.csv
  --start 1993-01-01 --end 2025-12-31`. Later steps must reuse them.

## Engine
- Confirmed by user: yes. `runnable_errors`: none.
- Not reproduced: the paper's statistical tests (t-tests, bootstrap against random walk,
  AR(1), GARCH-M, EGARCH). Only a tradable version of the rule is tested.

## Could an ordinary investor do this?
- Long-only, no leverage: yes, with an index fund and a daily check of the close.
- Trading: switches whenever the Dow crosses its 200-day average, which can happen often
  in sideways markets; the real count comes from the backtest.
