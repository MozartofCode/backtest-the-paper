# Did it hold up? Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency

Jegadeesh & Titman (1993), *Journal of Finance* 48(1), 65–91. Tested rule: none, because the paper itself was not available.

**Paper's claim:** not checked. The paper could not be read, so its claim is not quoted or summarised here.

Education only, not financial advice.

## Verdict: could not test

Nothing was backtested. paper-checker only tests rules it has read in the paper, with a page
number for each, and this paper could not be read.

## What was tested

- Nothing. No rule was extracted, so there is no strategy file to run.

## Why it could not be tested

- The paper is published only in the *Journal of Finance*, behind a paywall (JSTOR and Wiley).
- No legal free copy was found: no author page, university repository or SSRN posting
  (searched 10 December 2026). Copies uploaded by third parties were not used.
- Guessing the rules from other people's summaries would mean testing those summaries, not
  the paper, so it was not done.

## What would make it testable

- A PDF of the paper, for example through a university or public library's JSTOR access,
  saved as `papers/05-jegadeesh-titman-1993.pdf`.
- The data is already prepared: French Data Library decile portfolios sorted on
  past 12-month return (skipping the last month) (`data/french/derived/mom_12_2_vw_monthly.csv`). A test on them would be labelled
  **approximation, not a replication**, because the paper ranks individual stocks and the
  portfolios are built by the data library's rules, not the paper's.

## Things to keep in mind

- **The paper was not read:** nothing here says whether its strategy works or not.
- **"Could not test" is not "did not hold up":** it only means the test was not run.

## How the verdict was decided

The engine's rule: with no backtest results, the verdict is "could not test".
