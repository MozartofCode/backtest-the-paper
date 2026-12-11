# Did it hold up? Pairs Trading: Performance of a Relative-Value Arbitrage Rule

Gatev, Goetzmann & Rouwenhorst (2006), *Review of Financial Studies* 19(3), 797–827. Tested rule: none, because the data it needs is not available here.

**Paper's claim:** not checked. The paper could not be read, so its claim is not quoted or summarised here.

Education only, not financial advice.

## Verdict: could not test

Nothing was backtested. There are two separate blockers: the data, and the paper itself.

## What was tested

- Nothing. No rule was extracted, so there is no strategy file to run.

## Why it could not be tested

- **Data:** The rule pairs up individual stocks whose prices moved together and trades when they drift apart, so it needs daily prices for thousands of individual stocks, including companies that later disappeared (delisted). That is licensed data (CRSP or similar); ready-made portfolios can't stand in for it. Testing only on stocks that still exist today would leave out the
  failures and make any strategy look better than it was.
- **Paper:** The journal version is behind a paywall. A free earlier version exists (NBER working paper w7032, 1999), but on 10 December 2026 the NBER site was down for maintenance.

## What would make it testable

- Licensed stock-level data with delisted companies, usually through a university (CRSP or
  similar), saved as a CSV in the format `DATA.md` describes.
- A PDF of the paper, saved as `papers/10-gatev-goetzmann-rouwenhorst-2006.pdf`.
- The engine already has the right family for it (`pairs`), so no engine change is needed.

## Things to keep in mind

- **The paper was not read:** nothing here says whether its strategy works or not.
- **"Could not test" is not "did not hold up":** it only means the test was not run.

## How the verdict was decided

The engine's rule: with no backtest results, the verdict is "could not test".
