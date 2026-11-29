# Status (2026-11-29)

## What works (tested)

- **Engine**, standard-library Python 3.9+, no dependencies. Commands: `validate`,
  `check-data`, `run`, `stress`, `tables`, `verdict`, `synth`. Run it with
  `python3 paper_checker.py <command>` from any folder, or `python3 -m engine <command>`
  inside the repo.
- **Strategies:** moving-average crossover (simple or exponential, on one or several
  assets) and momentum rotation (lookback, skip, top N, optional absolute filter).
  Signals are checked daily, weekly or monthly. Long-only.
- **No look-ahead:** the signal comes at the close of day t and the trade fills at the
  close of day t+1. `tests/test_lookahead.py` scrambles all prices after a cut-off day and
  checks that no earlier decision or equity value changes. To prove the test works, I
  planted a one-day leak in each strategy type, and both made it fail.
- **Safety checks:**
  - The engine refuses a strategy that has `unspecified` values, has not been confirmed
    by the user, or needs shorting or leverage.
  - The engine saves a fingerprint (SHA-256 hash) of `strategy.json`. Later steps refuse
    to run if the file changed after the backtest.
  - The verdict comes from fixed rules in code.
  - Synthetic data is labelled SYNTHETIC everywhere.
- **Three ways to use the skills, all from one source** (`skill-src/` →
  `tools/build_skills.py`):
  - **claude.ai:** `dist/paper-checker.zip`. One skill, frontmatter limited to `name` and
    a description of 200 characters or fewer, with the engine bundled inside. A test
    unzips it into a separate folder and runs the demo from there.
  - **Claude Code plugin:** `.claude-plugin/plugin.json` and `marketplace.json`, with
    skills in `skills/` that call `${CLAUDE_PLUGIN_ROOT}/paper_checker.py`.
  - **This repo:** `.claude/skills/`.
- **Data import for non-coders** (see [DATA.md](DATA.md)):
  - Price files are read as downloaded, in three shapes: one file per asset, one column
    per asset, or one row per asset per day.
  - Adjusted close is preferred, and using an unadjusted close is reported as a warning.
  - `$` signs, thousands separators, decimal commas and several date styles are
    handled. Dates that could be month-first or day-first stop the run and ask.
  - Weekly and monthly data work. Window lengths can be given in the paper's unit
    (`window_unit`: trading_days, weeks or months), and any rounding is reported.
  - A cash rate that changes over time can come from a rate file (e.g. T-bill rates).
  - `inspect-data` shows how files were read. `stress` refuses if any input file changed
    since the backtest.
- **Extraction scorer** (`evaluation/score_extraction.py`).
- **58 tests:** `python3 -m unittest discover -s tests -t .` → all pass.

## What is untested

- **The claude.ai upload itself.** Nobody has yet:
  - uploaded the zip to claude.ai;
  - confirmed where the sandbox puts uploads and downloadable outputs (the skill looks
    them up when it runs);
  - confirmed whether files survive between chat turns (the skill can restore
    `strategy.json` from chat if they don't).
- **The plugin install.** `claude plugin validate .` and
  `/plugin marketplace add` → `/plugin install` have not been run. The `claude` CLI is
  not on this machine, and `"source": "./"` in marketplace.json comes from the docs
  without a confirmed example.
- **Whether `allowed-tools` patterns** like `python3 *paper_checker.py* run *` match. If
  they don't, Claude Code simply asks for approval as usual.
- **The skills on a real paper**: extraction quality, page references, the confirmation
  step, the report wording.
- **Real market data and real downloads.** Only synthetic prices have been used. The
  layouts are the common ones (Date/Open/High/Low/Close/Adj Close/Volume, Close/Last
  with `$` signs, one column per asset, semicolon files with decimal commas), but the
  loader has not been tried on files from actual websites. Excel `.xlsx` files are not
  read; they must be saved as CSV first.
- **Windows.** The skills tell Claude to use `python` or `py -3` if `python3` is missing.

## What I assumed

Everything is in [DECISIONS.md](DECISIONS.md). The ones most worth reviewing:
- #6: fills happen at the next day's close.
- #7: trades happen only when target weights change.
- #16: verdict thresholds of 75% and 25%.
- #17: the stress set.
- #25–31: packaging, including one skill on claude.ai versus six in Claude Code, and a
  placeholder marketplace owner name.
- #32–38: data import, especially 1 month = 21 trading days, and refusing ambiguous
  dates.

## Exact next steps for you

1. Fill in your name in [LICENSE](LICENSE) and, if you like,
   `owner.name` in `.claude-plugin/marketplace.json`. Then run
   `python3 tools/build_skills.py`, because LICENSE is bundled into the zip.
2. **Try the claude.ai version:**
   1. Turn on code execution.
   2. Upload `dist/paper-checker.zip` under Customize > Skills.
   3. In a new chat, ask *"Show me the paper-checker demo."*
   4. Report back anything that fails, especially file locations. That is the part I
      could not check.
3. **Try the plugin**, if you use Claude Code:
   1. Push to GitHub. That is your step; I haven't pushed anything.
   2. Run `/plugin marketplace add MozartofCode/backtest-the-paper`, then
      `/plugin install paper-checker@paper-checker-marketplace`.
   3. If you have the CLI, run `claude plugin validate .` first.
4. Write your answer key for your first paper **before** running it: copy
   `evaluation/answer_key_template.json` to `evaluation/answer_keys/<paper-name>.json`.
5. Run your first paper. Score the extraction with `evaluation/score_extraction.py`
   against `strategy.extracted.json`.

## Still to build (from the roadmap)

1. ~~Data import for non-coders~~ (done).
2. **Article-quality output.** Show the paper's claimed numbers next to ours (quoted with
   pages), add charts, handle papers with many variants (you choose the main one before
   any results), and add a summary across papers.
3. **Wider engine coverage.** A factor-check mode using free published factor returns,
   then long-short, leverage and volatility targeting, flagged as not retail-friendly.

Nothing has been pushed or published. All commits are local on `main`.

Education only, not financial advice.
