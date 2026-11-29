---
name: report-card
description: Write results/<paper-name>/report.md, a plain-English report card on whether a paper's strategy held up - what was tested, how it differs from the paper, results against the benchmark, worst fall, limits, and a verdict of "held up", "mixed", "did not hold up" or "could not test". Use after stress-test (or after check-feasibility says NOT TESTABLE), or as step 5 of test-paper.
argument-hint: <paper-name>
allowed-tools: Read Bash(python3 *paper_checker.py* tables *) Bash(python3 *paper_checker.py* verdict *)
---
<!-- Generated from skill-src/report-card.md by tools/build_skills.py. Edit the source, then rebuild. -->

# report-card

**Input:** `$ARGUMENTS`: the paper name.
**Reads (whichever exist):** `results/<paper-name>/strategy.json`, `extraction_notes.md`,
`feasibility.md`, `results.json`, `stress.json`
**Writes:** `results/<paper-name>/report.md`
**Never modifies** any other file.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## Hard rules

- **Numbers only from the engine.** Get them with:

  ```
  python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" tables --strategy results/<paper-name>/strategy.json --results results/<paper-name>/results.json --stress results/<paper-name>/stress.json
  ```

  Paste the output into the report unchanged. Any number in your prose must appear,
  character for character, in that output or in the JSON files. Do not compute,
  convert or round numbers yourself.
- **The verdict comes from the engine** (last lines of the tables output, or
  `python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" verdict --results ... --stress ...`). Do not override it. You may explain it
  and add context.
- If `results.json` does not exist (NOT TESTABLE), run `python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" verdict` (no arguments).
  The verdict is **could not test**; explain why from `feasibility.md`.
- **No buy or sell suggestions.** Do not say anyone should or should not use the
  strategy, or recommend any asset. Describe what the test found.
- If the data is SYNTHETIC, say so at the very top and in the verdict: the result says
  nothing about real markets.
- Include the line **"Education only, not financial advice."** near the top and at the end.

## Report structure (`report.md`)

```
# Report card: <paper title>

Education only, not financial advice.
[SYNTHETIC banner if applicable]

## Verdict: <held up | mixed | did not hold up | could not test>
<2-4 sentences in plain English: what the verdict means here, and the engine's reason.>

## What was tested
<The confirmed rules in plain English, each with its page reference from strategy.json.
Test window, assets/symbols, benchmark, costs, cash rate.>

## How this test differs from the paper
<Every value with source "assumption" (who chose it and why), every proxy symbol, any
period difference (requested vs actual), unsupported parts, and engine simplifications:
fills at the next day's close, closing prices only, no taxes, no dividends unless the
CSV prices are adjusted, holdings drift between trades. For short or leveraged
strategies: borrow fee and leverage cap used, borrowing at the cash rate. For many-stock
strategies: delisted stocks sold at their last price, and possible survivorship bias.>

## Results against buy-and-hold
<pasted main table, then 3-5 plain sentences explaining what each row shows here. If the
hurdle is "zero" (market-neutral long-short), explain that the question is whether the
long-minus-short return is reliably above zero, and what the t-statistic means.>

## Worst fall
<Explain the max drawdown row in words: how far it fell, from when to when, whether and
when it recovered, compared with the benchmark. Use only numbers and dates from the table.>

## Stress test
<pasted stress table, then plain-English summary per category. Explain the "retail"
rows (long-only, no leverage) separately: they show what an ordinary investor could do,
and they are not counted in the verdict.>

## Limits of this test
<Data source and quality, survivorship bias if the universe was chosen with hindsight,
look-ahead protections, short samples, one historical path, overfitting risk, anything
skipped.>

## How the verdict was decided
<Paste the engine's rules line.>

Education only, not financial advice.
```

Write for a beginner: short sentences, explain each term the first time (the
explanations in `${CLAUDE_PLUGIN_ROOT}/LEARN.md` can help). Be honest about uncertainty; "we could not
tell" is a valid finding.

If `python3` is not found (common on Windows), use `python` or `py -3` in its place.
