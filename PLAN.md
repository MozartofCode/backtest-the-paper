> **Historical document:** the original build plan from 29 November 2026. The project has
> grown since (eight strategy families, short selling, the Claude-app plugin, the optional
> Yahoo download). See [README.md](README.md) and [STATUS.md](STATUS.md) for the current state.

# paper-checker — plan

Goal: a free, open-source set of Claude Code skills that reads a trading-strategy
paper, extracts its rules, backtests them with a small Python engine, stress-tests
the result and writes an honest plain-English report card. Education and research only.

Format checked against the official Claude Code skills docs
(code.claude.com/docs/en/skills, read 2026-11-29): project skills live in
`.claude/skills/<name>/SKILL.md`, YAML frontmatter on line 1, `name` and
`description` fields, optional `argument-hint`, `allowed-tools`,
`disable-model-invocation`, `$ARGUMENTS` substitution.

## Phase 1 — engine (`engine/`)
- Pure Python standard library (no pandas/numpy), Python 3.9+.
- One command: `python3 -m engine run --strategy S.json --data prices.csv --out results.json`.
- Strategies: moving-average crossover (per asset, equal-weight slots) and
  cross-sectional momentum (top-N of a small universe). Long-only, daily closes.
- Timing: signal at close of day t uses data up to t only; the trade fills at the
  close of the next bar (t+1).
- Costs in basis points per unit traded. Buy-and-hold benchmark.
- Metrics: CAGR, volatility, Sharpe (stated cash rate), max drawdown, turnover, trades.
- Synthetic data generator; anything synthetic is labelled SYNTHETIC in every output.
- Extra commands: `validate`, `check-data`, `stress`, `tables`, `synth`.
- Tests (`unittest`, stdlib): hand-computed examples, metric checks, a
  "future prices cannot change past trades" test, schema and locking checks.

## Phase 2 — skills (`.claude/skills/`)
extract-strategy → check-feasibility → run-backtest → stress-test → report-card,
plus test-paper that runs all five. Files live in `results/<paper-name>/`.
Rules are locked by a SHA-256 hash once the user confirms them; later steps refuse
to run if strategy.json changed after results exist.

## Phase 3 — docs
README.md, LICENSE (MIT, name blank), LEARN.md, evaluation/answer_key_template.json
plus a small scoring script.

## Finish
STATUS.md: what works, what is untested, assumptions, next steps. No plugin packaging.
