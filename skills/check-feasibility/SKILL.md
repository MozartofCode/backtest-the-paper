---
name: check-feasibility
description: Check whether a confirmed results/<paper-name>/strategy.json can be backtested and whether a retail investor could follow it; writes results/<paper-name>/feasibility.md. Use after extract-strategy and before run-backtest, or as step 2 of test-paper. Stops the pipeline if the data or engine cannot support the strategy.
argument-hint: <paper-name> <data.csv> [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* validate *) Bash(python3 *paper_checker.py* check-data *) Bash(python3 *paper_checker.py* inspect-data *)
---
<!-- Generated from skill-src/check-feasibility.md by tools/build_skills.py. Edit the source, then rebuild. -->

# check-feasibility

**Input:** `$ARGUMENTS`: the paper name (folder under `results/`) and one or more price
CSV files the user supplied (CSV files the user points to). Never download data without the user's
explicit OK.

**No price file?** Offer two choices and let the user pick:
1. They download prices themselves and attach or point to the file (see `${CLAUDE_PLUGIN_ROOT}/DATA.md`).
2. Optional automatic download from Yahoo Finance. First tell the user, in plain words:
   it uses the unofficial `yfinance` library, it is for personal use only (no sharing the
   files), Yahoo's history may start long after the paper's sample (for example the Dow
   only from 1992), and Yahoo has no delisted stocks. Only with their OK run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" fetch-data --symbols <tickers> --start <YYYY-MM-DD> --end <YYYY-MM-DD> --out results/<paper-name>/prices.csv --accept-terms
   ```

   Add `--frequency monthly` for monthly papers. If it says yfinance is missing, install
   it with `pip install yfinance` (with the user's OK). If the download fails because the
   network is blocked (in the Claude app the sandbox may only reach package sites; the user can allow *.yahoo.com under Settings > Capabilities > Domain allowlist), tell the user and fall back to choice 1.


**Reads:** `results/<paper-name>/strategy.json`
**Writes:** `results/<paper-name>/feasibility.md`
**Never modifies** `strategy.json`.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## Steps

1. Run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" validate --strategy results/<paper-name>/strategy.json
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" check-data --strategy results/<paper-name>/strategy.json --data <csv> [--data <csv> ...] [--dates mdy|dmy] [--cash-rate-file <rates.csv> [--cash-rate-decimal]]
   ```

   Files can be in any layout described in `${CLAUDE_PLUGIN_ROOT}/DATA.md` (one file per ticker as
   downloaded, a long file, or one column per asset). If the engine says dates are
   ambiguous, ask the user whether their dates are month-first (US) or day-first and
   add `--dates mdy` or `--dates dmy`. Use `--cash-rate-file` only if
   `cash_rate_annual` is `"from_file"`.

2. Write `feasibility.md` with these sections, using only facts from the two command
   outputs and from `strategy.json` (quote paths and values; do not estimate numbers):

   - **Overall:** exactly one of
     - `FEASIBLE`: engine supports it, data covers it, user confirmed it.
     - `FEASIBLE WITH LIMITS`: runnable, but something differs from the paper
       (shorter data period, proxy symbols, assumed costs, ...). List every limit.
     - `NOT TESTABLE`: say exactly why.
   - **Confirmed by user?** (`confirmed_by_user`). If false: NOT TESTABLE until confirmed.
   - **Does the engine support it?** Copy `runnable_errors` (empty = yes). Mention
     `unsupported_features`.
   - **Many-stock strategies** (`cross_sectional`, `pairs`, or universe `all_in_data`):
     the number of stocks, how many start or stop trading during the data
     (`universe_summary`), and a warning if none stop. A list of today's stocks misses
     companies that failed (survivorship bias). For `weighting: value`, whether market
     caps are present.
   - **Is the data available?** For each needed symbol: available or not, first and last
     date, frequency (daily/weekly/monthly), and whether it covers the paper's period.
     For each file: which price column was used and whether it is adjusted. Copy the
     `problems` and `warnings` lists. Say if the data is SYNTHETIC.
   - **Cash rate:** fixed number, or the rate file and its dates.
   - **Data options:** the exact `--data`, `--dates` and `--cash-rate-file` arguments
     used. Later steps must pass exactly the same ones (the engine checks).
   - **Could a retail investor do this?** One line each, from `requirements` and the rules.
     The engine can simulate all of these; this section is about real life:
     - Shorting needed? (needs a margin account, shares available to borrow, and a fee)
     - Leverage needed? (borrowing money: margin interest, and losses can exceed
       the original stake)
     - Many stocks? (hundreds of positions; lots of small trades)
     - Large capital needed? (what the paper says; `unspecified` if silent; note that
       more assets means more positions to buy)
     - Frequent trading? (signal frequency from `rebalance`; daily checks can mean many
       trades and costs; the real count comes from run-backtest, not from here)
   - **What happens next.**

3. **Stop rule:** if the result is `NOT TESTABLE`, tell the user clearly and do not run
   run-backtest. (The pipeline then goes straight to report-card with "could not test".)
   Do not "fix" the strategy to make it testable; only the user can change rules, and only
   before any results exist.

Write in plain English for someone new to trading. Explain any term the first time.

If `python3` is not found (common on Windows), use `python` or `py -3` in its place.
