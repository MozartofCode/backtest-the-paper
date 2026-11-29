---
name: check-feasibility
description: Check whether a confirmed results/<paper-name>/strategy.json can be backtested and whether a retail investor could follow it; writes results/<paper-name>/feasibility.md. Use after extract-strategy and before run-backtest, or as step 2 of test-paper. Stops the pipeline if the data or engine cannot support the strategy.
argument-hint: <paper-name> <data.csv> [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* validate *) Bash(python3 *paper_checker.py* check-data *)
---
<!-- Generated from skill-src/check-feasibility.md by tools/build_skills.py. Edit the source, then rebuild. -->

# check-feasibility

**Input:** `$ARGUMENTS`: the paper name (folder under `results/`) and one or more price
CSV files the user supplied (CSV files the user points to). Never download or scrape data. If the user has
not given a data file, ask for one and explain the format in `${CLAUDE_PLUGIN_ROOT}/DATA.md` in plain
words.

**Reads:** `results/<paper-name>/strategy.json`
**Writes:** `results/<paper-name>/feasibility.md`
**Never modifies** `strategy.json`.

## Steps

1. Run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" validate --strategy results/<paper-name>/strategy.json
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" check-data --strategy results/<paper-name>/strategy.json --data <csv> [--data <csv> ...]
   ```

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
   - **Is the data available?** For each needed symbol: available or not, first and last
     date, and whether it covers the paper's period. Copy the `problems` list. Say if the
     data is SYNTHETIC.
   - **Could a retail investor do this?** One line each, from `requirements` and the rules:
     - Shorting needed? (engine is long-only)
     - Leverage needed? (engine allows none)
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
