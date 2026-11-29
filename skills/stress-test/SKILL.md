---
name: stress-test
description: Re-run the locked strategy under higher costs, nearby parameter values, sub-periods, and before/after the paper's publication date, logging every variation to results/<paper-name>/stress.json. Use after run-backtest, or as step 4 of test-paper.
argument-hint: <paper-name> <data.csv> [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* stress *)
---
<!-- Generated from skill-src/stress-test.md by tools/build_skills.py. Edit the source, then rebuild. -->

# stress-test

A single backtest can be luck. This step asks: does the result survive small, fair changes?

**Input:** `$ARGUMENTS`: the paper name and the same CSV file(s) used by run-backtest.
**Reads:** `results/<paper-name>/strategy.json`, `results/<paper-name>/results.json`
**Writes:** `results/<paper-name>/stress.json`
**Never modifies** `strategy.json`.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## Steps

1. Run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" stress --strategy results/<paper-name>/strategy.json --data <csv> [--data <csv> ...] [--dates mdy|dmy] [--cash-rate-file <rates.csv> [--cash-rate-decimal]] --results results/<paper-name>/results.json --out results/<paper-name>/stress.json
   ```

   Use the same data options as run-backtest (they are recorded under `data_options` and
   `data_files` in `results.json`). The engine refuses to run if `strategy.json`, the
   price files or the cash-rate file changed since `results.json` was made. If that
   happens, tell the user; do not work around it.

2. The engine runs a fixed, pre-decided set of variations (see `${CLAUDE_PLUGIN_ROOT}/DECISIONS.md`
   #17) and logs every one, including skipped ones with the reason:
   - **costs:** ×2, ×5, +10 bps and +25 bps
   - **parameters:** each numeric parameter at about ±25% and ±50%; true/false flipped;
     simple ↔ exponential moving average
   - **periods:** halves and thirds of the test window
   - **publication:** data before vs after the paper's publication date (skipped if the
     date is unspecified or there is too little data on one side)

   Do not add, remove or cherry-pick variations, and do not rerun with different settings
   to get a nicer picture. The full log is the result.

3. Tell the user, in plain English, how many variations ran and how many beat the
   benchmark's Sharpe ratio (count from `stress.json`; `beats_benchmark_sharpe`). Copy any
   numbers exactly from `stress.json`. Say if the data is SYNTHETIC. Explain briefly why
   each category matters:
   - costs: real trading costs are often higher than papers assume
   - parameters: if 200 days works but 150 and 250 do not, the result is fragile
   - periods: a strategy that only worked in one stretch of time may not work again
   - publication: once a strategy is published, others may trade it away

If `python3` is not found (common on Windows), use `python` or `py -3` in its place.
