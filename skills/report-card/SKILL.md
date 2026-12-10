---
name: report-card
description: Write results/PAPER-NAME/report.md, a plain-English report card on whether a paper's strategy held up - what was tested, how it differs from the paper, results against the benchmark, worst fall, limits, and a verdict of "held up", "mixed", "did not hold up" or "could not test". Use after stress-test (or after check-feasibility says NOT TESTABLE), or as step 5 of test-paper.
argument-hint: [paper-name]
allowed-tools: Read Bash(python3 *paper_checker.py* tables *) Bash(python3 *paper_checker.py* verdict *)
---
<!-- Generated from skill-src/report-card.md by tools/build_skills.py. Edit the source, then rebuild. -->

# report-card

**Input:** `$ARGUMENTS`: the paper name.
**Reads:** `strategy.json`, `feasibility.md` and the `tables` output. Don't open
`results.json` or `stress.json`; they are large and `tables` has every number needed.
**Writes:** `results/<paper-name>/report.md`. **Never modifies** any other file.

If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path "*paper*" 2>/dev/null | head -1` and use that file's folder in its place.

## Hard rules

- **Numbers only from the engine:**

  ```
  python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" tables --strategy results/<paper-name>/strategy.json --results results/<paper-name>/results.json --stress results/<paper-name>/stress.json
  ```

  Paste its tables unchanged. Every number in your own sentences must appear exactly in
  that output. No computing, converting or rounding.
- **The verdict is the engine's** (end of the `tables` output). Explain it; never change
  it. No `results.json` (NOT TESTABLE)? Run `python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py" verdict`; the verdict is **could not
  test**, explained from `feasibility.md`.
- **No buy or sell suggestions.** Describe what the test found, nothing more.
- SYNTHETIC data: say so at the very top and in the verdict.

## `report.md`

Write for someone who has never traded: short sentences, everyday words, each term
explained in a few words the first time (`${CLAUDE_PLUGIN_ROOT}/LEARN.md` has wording, if needed). The
whole report should take about two minutes to read.

```
# Did it hold up? <paper title>

Education only, not financial advice.
[SYNTHETIC banner if applicable]

## Verdict: <held up | mixed | did not hold up | could not test>
<The engine's "In short" sentence.> <One or two sentences: what the verdict means here.>

## What was tested
<3-6 bullets: the rules in plain words with page numbers, the period, the assets, the
benchmark, costs.>

## Results
<Main table, then 2-3 sentences: who ended with more money, which was bumpier, how bad
the worst fall was and whether it recovered. If the hurdle is "zero", say in one
sentence that the question is whether the long-minus-short return was reliably above
zero.>

## Stress test
<Stress table, then 2-3 sentences: which kinds of change it survived and which broke it.
One sentence on the "retail" rows if present (what an ordinary investor could do; not
counted).>

## Things to keep in mind
<4-7 short bullets, most important first: every choice that came from the user rather
than the paper, proxy symbols, a shorter period than the paper's, data limits (no
dividends, missing failed companies), and that the engine trades at the next day's close
with no taxes. Short or leveraged strategies: the borrow fee and leverage cap used.>

## How the verdict was decided
<The engine's rules line, pasted.>

Education only, not financial advice.
```

Say "we could not tell" when that's the honest answer. Then tell the user the verdict
and the "In short" sentence, and where the report is.

If `python3` is not found, use `python` or `py -3`.
