# Did it hold up? The 52-Week High and Momentum Investing

George & Hwang (2004), *Journal of Finance* 59(5), 2145–2176. Tested rule: none, because the data it needs is not available here.

**Paper's claim:** not checked. The paper could not be read, so its claim is not quoted or summarised here.

Education only, not financial advice.

## Verdict: could not test

Nothing was backtested. There are two separate blockers: the data, and the paper itself.

## What was tested

- Nothing. No rule was extracted, so there is no strategy file to run.

## Why it could not be tested

- **Data:** The paper ranks individual stocks by how close each is to its own 52-week high. No permitted data source publishes portfolios sorted that way, and individual stock prices including companies that later disappeared (delisted) are licensed data (CRSP or similar). Testing only on stocks that still exist today would leave out the
  failures and make any strategy look better than it was.
- **Paper:** The paper is published only in the *Journal of Finance*, behind a paywall, and no copy posted by the authors, a university repository or SSRN was found.

## What would make it testable

- Licensed stock-level data with delisted companies, usually through a university (CRSP or
  similar), saved as a CSV in the format `DATA.md` describes.
- A PDF of the paper, saved as `papers/06-george-hwang-2004.pdf`.
- The engine already has the right family for it (`cross_sectional` with `signal: nearness_to_high`), so no engine change is needed.

## Things to keep in mind

- **The paper was not read:** nothing here says whether its strategy works or not.
- **"Could not test" is not "did not hold up":** it only means the test was not run.

## How the verdict was decided

The engine's rule: with no backtest results, the verdict is "could not test".
