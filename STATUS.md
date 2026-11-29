# Status (2026-11-29)

## What works (tested)

- **Engine** (`python3 -m engine ...`), standard-library Python 3.9+, no dependencies:
  `validate`, `check-data`, `run`, `stress`, `tables`, `verdict`, `synth`.
- **Strategies:** moving-average crossover (simple/exponential, one or several assets)
  and momentum rotation (lookback, skip, top N, optional absolute filter); daily, weekly
  or monthly signal checks; long-only.
- **No look-ahead:** signal at close t, fill at close t+1. `tests/test_lookahead.py`
  scrambles all prices after a cut-off day and checks that no earlier decision or equity
  value changes. I checked that this test catches bugs by planting one-day leaks in both
  strategy types: both made it fail. (The first version missed the momentum leak, so I
  made it stronger.)
- **Hand-computed tests:** MA crossover positions, equity, costs, benchmark; momentum
  switches, ties, absolute filter; cash rate; CAGR, volatility, Sharpe, max drawdown.
- **Safety:** a strategy is refused if it has `unspecified` values, has not been
  confirmed by the user, or needs shorting or leverage. A SHA-256 lock stops `stress` and
  `tables` if `strategy.json` changed after the backtest. The verdict comes from fixed
  rules in code.
- **SYNTHETIC labelling** in results.json, stress.json and the tables.
- **Skill files**: frontmatter, names, outputs and engine commands are checked by
  `tests/test_skills.py`.
- **Extraction scorer** (`evaluation/score_extraction.py`), tested on a made-up key.
- 34 tests: `python3 -m unittest discover -s tests -t .` → all pass.

## What is untested

- **The skills have not been run end to end on a real paper.** They are instructions
  for Claude. Nobody has yet checked how well extraction, page references, the
  confirmation step or the report wording work. This is the biggest unknown.
- **No real market data has been used.** Only synthetic random-walk prices.
- Real CSV quirks (different date formats, thousands separators, missing days for one
  symbol) are only partly handled. The loader rejects bad dates and prices.
- Whether `/test-paper` reliably calls the other five skills through the Skill tool,
  rather than following their files by hand.
- Very long data sets (performance is fine for a few assets over decades; not measured
  beyond that).

## What I assumed

Everything is in [DECISIONS.md](DECISIONS.md). The ones most worth reviewing:
- fills at the **next day's close** (#6);
- trades **only when target weights change**, so holdings drift between trades (#7);
- the **verdict thresholds**, 75% and 25% of stress variations beating the benchmark's
  Sharpe ratio (#16);
- the **stress set**: costs ×2/×5/+10/+25 bps, parameters ±25%/±50%, halves and thirds,
  and the publication split (#17);
- turnover counts buys and sells, so a full switch = 200% (#14).

## Exact next steps for you

1. Fill in your name in [LICENSE](LICENSE) (replace `[YOUR NAME HERE]`).
2. Run the tests:
   `python3 -m unittest discover -s tests -t .`
3. Try the demo from the README ("One example run") and read the tables next to
   [LEARN.md](LEARN.md).
4. Read [DECISIONS.md](DECISIONS.md) and change anything you disagree with (tell Claude;
   the tests will need updating too).
5. Pick a first paper that fits the engine: a simple trend rule (price vs. moving
   average) or momentum rotation among a few index funds. Put the PDF in `papers/`.
6. Get daily adjusted closing prices for the assets from a source whose licence allows
   your use, and save them as `data/<name>.csv` with columns `date,symbol,close`.
   Include at least a year of history before the paper's start date.
7. **Before running the skills**, write the answer key yourself: copy
   `evaluation/answer_key_template.json` to `evaluation/answer_keys/<paper-name>.json` and
   fill it in from the paper.
8. In Claude Code in this folder, run `/test-paper papers/<file>.pdf data/<name>.csv`.
   Check every page reference it shows you before you confirm.
9. Score the extraction:
   `python3 evaluation/score_extraction.py --key evaluation/answer_keys/<paper-name>.json --strategy results/<paper-name>/strategy.extracted.json`
10. Read `results/<paper-name>/report.md`. Note what was wrong or unclear, and improve the
    skill files based on that before trying a second paper.
11. Later, when it works on two or three papers: plugin packaging (not done yet, as asked).

Nothing has been pushed or published. All commits are local on `main`.

Education only, not financial advice.
