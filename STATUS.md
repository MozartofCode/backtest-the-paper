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
- **82 tests pass**, also from a fresh clone, with no data or papers present:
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

## Tested in the Claude app (so far)

- Installing from GitHub works: Plugins > Add marketplace > `MozartofCode/backtest-the-paper`
  > Paper Checker > Add.
- In an **incognito** chat the skills can't load ("This skill cannot run in this
  conversation"), because incognito has no code execution. The Claude in that chat said
  so honestly and did not invent results.
- A full run in a **normal** chat has not been done yet; it was stopped by usage limits.

## Not verified (I can't from here; you'll see these on your first run)

- **The claude.ai upload and a real chat run.** The paths for uploads and downloads in
  Claude's sandbox aren't documented, so the skill finds them when it runs. It also isn't
  documented whether the sandbox keeps files between turns; the skill shows the confirmed
  rules in chat so they can be restored.
- **The plugin install** (`/plugin marketplace add` → `/plugin install`). The layout
  follows the docs (repo root as plugin, `"source": "./"`), but `claude plugin validate`
  could not be run on this machine.
- **The skills on a real paper and on real downloaded price files.** That's your test
  plan.

## Before you publish

1. Put your name in [LICENSE](LICENSE) (replace `[YOUR NAME HERE]`), and optionally
   `owner.name` in `.claude-plugin/marketplace.json`.
2. Run `python3 tools/build_skills.py`, because LICENSE is bundled into the zip. Then run
   the tests.
3. Push to GitHub. That's your step; nothing has been pushed.
4. Try both installs once, using the README steps exactly as a stranger would. If you have
   the `claude` CLI, run `claude plugin validate .`.

Education only, not financial advice.
