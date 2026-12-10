---
name: run-backtest
description: Run the Python backtest engine on a confirmed results/PAPER-NAME/strategy.json and the user's price CSVs, writing results/PAPER-NAME/results.json. Use after check-feasibility says the strategy is testable, or as step 3 of test-paper. All numbers come from the engine, never from the model.
argument-hint: [paper-name] [data.csv] [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* run *)
---
<!-- Generated from skill-src/run-backtest.md by tools/build_skills.py. Edit the source, then rebuild. -->

# run-backtest

**Input:** `$ARGUMENTS`: the paper name and the CSV file(s) used in check-feasibility.
**Writes:** `results/<paper-name>/results.json`. **Never modifies** `strategy.json`.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## Steps

1. If `feasibility.md` says `NOT TESTABLE`, stop and say so.
2. Run, with exactly the "Data options" from `feasibility.md`:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" run --strategy results/<paper-name>/strategy.json --data <csv> [--data <csv> ...] [--dates mdy|dmy] [--cash-rate-file <rates.csv> [--cash-rate-decimal]] --out results/<paper-name>/results.json
   ```

   Never pass `--allow-unconfirmed` for a real paper (demo and tests only). Pass
   `--start`/`--end` only if the user chose a different window before this run.
3. On `ERROR`, show the message word for word and stop. Don't edit the strategy to get
   around it.
4. The command prints a plain summary. Pass it on in one or two sentences, numbers
   copied exactly, plus any warning. Say SYNTHETIC first if the data is synthetic.
   **Don't open `results.json`**: it is large and holds every daily value; the summary
   and `tables` have everything you need.
5. Don't judge the result yet, and don't suggest other settings.

If `python3` is not found, use `python` or `py -3`.
