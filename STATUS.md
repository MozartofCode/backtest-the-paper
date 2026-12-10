# Status (2026-11-29)

## Complete and tested

- **All five steps exist and connect:** extract rules (page refs, "unspecified",
  confirmation) → feasibility → backtest → stress test → plain-English report card with a
  verdict. Also available as one command (`test-paper`).
- **Engine** (standard-library Python 3.9+, no dependencies):
  - Strategies: seven families (see [STRATEGIES.md](STRATEGIES.md)). Moving-average timing
    can use bands, fixed holding periods or shorting. Also: breakouts, rotation
    momentum, time-series momentum with volatility targeting, volatility-managed
    exposure, cross-sectional rankings across many stocks (past return, nearness to the
    52-week high, volatility, residual volatility, with overlapping portfolios and
    equal or value weights), and pairs trading.
  - Short selling, leverage up to a stated cap, borrow fees, and stocks that list and
    delist during the test.
  - Data: daily, weekly or monthly prices, in files as downloaded. A cash rate that
    changes over time can come from a rate file.
  - Safety: the rules lock once confirmed, and every number and the verdict come from
    code. No look-ahead, proven by tests that scramble future prices and future rates.
- **Optional price download** from Yahoo Finance (`fetch-data`, needs `yfinance`, asks
  first). Verified against the real service in a scratch environment: `^DJI` from 1992,
  `SPY` from 1993, a bad ticker reported cleanly.
- **Packaging:**
  - claude.ai: `dist/paper-checker.zip`, one skill with all five steps.
  - Claude Code plugin: `.claude-plugin/` plus `skills/`.
  - In-repo skills: `.claude/skills/`.
  - All three are generated from `skill-src/`.
- **README** explains which papers can be tested, the five steps, and how to install and
  use them in the Claude app and in Claude Code. It covers running all steps at once or
  one at a time.
- **86 tests pass**, also from a fresh clone, with no data or papers present:
  `python3 -m unittest discover -s tests -t .`
- No personal information in the repository or the zip. Data, papers and secrets are
  git-ignored.

## Known limits (documented in the README)

- Not backtested: options, futures-specific features, intraday data, accounting-data
  rules, and forecasting models used as the trading rule. Those papers get their rules
  extracted and a *could not test* report with the reason.
- Approximations, flagged in every report where they apply:
  - stocks that stop trading are sold at their last price;
  - borrowing costs the cash rate;
  - residual volatility uses one market factor;
  - volatility-managed scaling uses a fixed target instead of a constant chosen with
    hindsight;
  - when a paper tests many versions of a rule, only the one you pick is tested.
- Many-stock papers are only as good as your data. Without stocks that later failed,
  results look better than they were.

## Tested in the Claude app (3 December 2026)

See [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md).
- **Install:** Plugins > Add marketplace > `MozartofCode/backtest-the-paper` > Paper
  Checker > Add. "Check for updates" pulls new commits.
- **Every command works in a normal chat:** test-paper end to end, then the demo and each
  step on its own (extract-strategy, check-feasibility, run-backtest, stress-test,
  report-card), all from the `/` menu.
- **Numbers verified:** both live runs were re-run locally, and every figure matched.
- **Known behaviour:**
  - incognito can't run code;
  - the Yahoo download is blocked inside the Claude app's sandbox (error 403); the skill
    holds and asks for a file;
  - index data has no dividends (now flagged).
- **Fixed during the test:** angle brackets in skill descriptions (the Claude app rejected
  them); a missing dividend warning for index symbols.

## Not verified

- **The Claude Code plugin install** (`/plugin marketplace add` → `/plugin install`). It
  uses the same repository and skills that installed and ran in the Claude app, but the
  Claude Code side hasn't been run, and `claude plugin validate` isn't available on this
  machine.
- **The zip route in the Claude app** (Plugins > Add > Upload plugin). The marketplace
  route above is the one that was tested.
- **Papers other than Brock et al.**, and the many-stock families on real stock data. The
  engine is tested on synthetic panels, but real many-stock data hasn't been run through
  the Claude app.

## Done

- Name in LICENSE and plugin files (Bertan Berker).
- Published on GitHub: `MozartofCode/backtest-the-paper`.
- Demo GIFs and the frame-by-frame walkthrough in `docs/`.

Education only, not financial advice.
