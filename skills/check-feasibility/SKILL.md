---
name: check-feasibility
description: Check whether a confirmed results/PAPER-NAME/strategy.json can be backtested and whether a retail investor could follow it; writes results/PAPER-NAME/feasibility.md. Use after extract-strategy and before run-backtest, or as step 2 of test-paper. Stops the pipeline if the data or engine cannot support the strategy.
argument-hint: [paper-name] [data.csv] [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* validate *) Bash(python3 *paper_checker.py* check-data *) Bash(python3 *paper_checker.py* inspect-data *)
---
<!-- Generated from skill-src/check-feasibility.md by tools/build_skills.py. Edit the source, then rebuild. -->

# check-feasibility

**Input:** `$ARGUMENTS`: the paper name and the price CSV(s) (CSV files the user points to).
**Writes:** `results/<paper-name>/feasibility.md`. **Never modifies** `strategy.json`.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## No price file?

Let the user pick:
1. They download prices and attach the file (any layout in `${CLAUDE_PLUGIN_ROOT}/DATA.md`).
2. Optional Yahoo Finance download. First say plainly: unofficial `yfinance` library,
   personal use only, history may start after the paper's sample (the Dow only from
   1992), no delisted stocks. Only with their OK:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" fetch-data --symbols <tickers> --start <YYYY-MM-DD> --end <YYYY-MM-DD> --out results/<paper-name>/prices.csv --accept-terms
   ```

   Add `--frequency monthly` for monthly papers. If yfinance is missing, `pip install
   yfinance` (with their OK). If the network is blocked (in the Claude app the sandbox may only reach package sites; the user can allow *.yahoo.com under Settings > Capabilities > Domain allowlist), say so and use
   choice 1.

## Steps

1. Run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" validate --strategy results/<paper-name>/strategy.json
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" check-data --strategy results/<paper-name>/strategy.json --data <csv> [--data <csv> ...] [--dates mdy|dmy] [--cash-rate-file <rates.csv> [--cash-rate-decimal]]
   ```

   If dates are ambiguous, ask whether they are month-first (US) or day-first and add
   `--dates mdy` or `--dates dmy`. Use `--cash-rate-file` only when `cash_rate_annual` is
   `"from_file"`.

2. Write a short `feasibility.md` using only facts from those outputs and
   `strategy.json` (no estimates):

   ```
   # Feasibility: <paper-name>
   **Overall:** FEASIBLE | FEASIBLE WITH LIMITS | NOT TESTABLE
   <one or two sentences why>

   ## Data
   - Symbols, dates covered vs the paper's period, daily/weekly/monthly, price column,
     adjusted or not, SYNTHETIC if so. Every item from `problems` and `warnings`.
   - Many-stock strategies: number of stocks, how many stop trading (none = likely
     survivorship bias), market caps if `weighting: value`.
   - Cash rate: fixed number or file.
   - Data options: the exact `--data`, `--dates`, `--cash-rate-file` arguments. Later
     steps must reuse them.

   ## Engine
   - Confirmed by user: yes/no (no = NOT TESTABLE). `runnable_errors` (none = supported).
     `unsupported_features`.

   ## Could an ordinary investor do this?
   - One plain line each, only where it applies: short selling, leverage, many stocks,
     large capital, frequent trading.
   ```

   `FEASIBLE WITH LIMITS` means it runs but differs from the paper (shorter data, proxy
   symbols, assumed costs); list each limit.

3. Tell the user the Overall line in one sentence. If `NOT TESTABLE`, stop here (the
   pipeline goes to report-card with "could not test"). Never change the strategy to
   make it testable.

If `python3` is not found, use `python` or `py -3`.
