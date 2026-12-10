---
name: stress-test
description: Re-run the locked strategy under higher costs, nearby parameter values, sub-periods, and before/after the paper's publication date, logging every variation to {{RESULTS}}/PAPER-NAME/stress.json. Use after run-backtest, or as step 4 of test-paper.
argument-hint: [paper-name] [data.csv] [more.csv ...]
allowed-tools: Read Bash(python3 *paper_checker.py* stress *)
---

# stress-test

One backtest can be luck. This checks whether the result survives small, fair changes.

**Input:** {{INPUT}}: the paper name and the same CSV file(s) as run-backtest.
**Writes:** `{{RESULTS}}/<paper-name>/stress.json`. **Never modifies** `strategy.json`.

{{LOCATE}}
## Steps

1. Run, with the same data options as run-backtest:

   ```
   {{PC}} stress --strategy {{RESULTS}}/<paper-name>/strategy.json --data <csv> [--data <csv> ...] [--dates mdy|dmy] [--cash-rate-file <rates.csv> [--cash-rate-decimal]] --results {{RESULTS}}/<paper-name>/results.json --out {{RESULTS}}/<paper-name>/stress.json
   ```

   The engine refuses if the strategy, price files or cash-rate file changed since
   run-backtest. If so, tell the user; don't work around it.

2. The engine runs a fixed set of variations and logs all of them, skipped ones too:
   higher costs, each setting about ±25% and ±50%, halves and thirds of the period,
   before vs after publication, and "retail" versions (long-only, no leverage) that are
   shown but not counted. Never add, drop or rerun variations to get a nicer picture.

3. The command prints how many ran and how many cleared the hurdle. Pass that on in one
   or two sentences, numbers copied exactly. **Don't open `stress.json`**; report-card
   gets the full table from `tables`.

If `python3` is not found, use `python` or `py -3`.
