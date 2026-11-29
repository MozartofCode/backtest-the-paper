---
name: run-backtest
description: Run the Python backtest engine on a confirmed results/<paper-name>/strategy.json and the user's price CSVs, writing results/<paper-name>/results.json. Use after check-feasibility says the strategy is testable, or as step 3 of test-paper. All numbers come from the engine, never from the model.
argument-hint: <paper-name> <data.csv> [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* run *)
---
<!-- Generated from skill-src/run-backtest.md by tools/build_skills.py. Edit the source, then rebuild. -->

# run-backtest

**Input:** `$ARGUMENTS`: the paper name and the CSV file(s) used in check-feasibility.
**Reads:** `results/<paper-name>/strategy.json`, `results/<paper-name>/feasibility.md`
**Writes:** `results/<paper-name>/results.json`
**Never modifies** `strategy.json`.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## Steps

1. Read `feasibility.md`. If it says `NOT TESTABLE`, stop and say so.
2. Run:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" run --strategy results/<paper-name>/strategy.json --data <csv> [--data <csv> ...] [--dates mdy|dmy] [--cash-rate-file <rates.csv> [--cash-rate-decimal]] --out results/<paper-name>/results.json
   ```

   - Use exactly the data options listed under "Data options" in `feasibility.md`.
   - Do not pass `--allow-unconfirmed` for a real paper. It exists only for the demo files
     in `${CLAUDE_PLUGIN_ROOT}/examples/` and the tests.
   - Do not pass `--start`/`--end` unless the user chose a different test window *before*
     this run, and record that choice in your summary.
3. If the engine prints `ERROR`, show the message to the user word for word and stop. Do
   not edit the strategy to get around it.
4. Summarise for the user in two or three sentences, copying numbers exactly from the
   engine's printed line or from `results.json` (`strategy` and
   `benchmark_buy_and_hold` blocks). Never compute, round differently, or estimate numbers
   yourself. If `data_label` is `SYNTHETIC`, say so first. Mention every entry in
   `warnings`.
5. Do not interpret the result as good or bad yet; that is report-card's job after the
   stress test. Do not suggest changing parameters to improve the result.

If `python3` is not found (common on Windows), use `python` or `py -3` in its place.
