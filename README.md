# paper-checker

**Education only, not financial advice.**

paper-checker is a free, open-source Claude skill (for the Claude app and for Claude Code)
plus a small Python backtester. You give it a trading-strategy paper and your own price
data. It:

1. **extracts** the paper's trading rules into `strategy.json`, with a page reference
   for every rule and `unspecified` wherever the paper is silent, then asks you to confirm;
2. **checks feasibility**: is the data there, can the engine do it, would a normal
   investor need shorting, leverage, lots of money or constant trading?
3. **backtests** the rules (all numbers come from code, never from the AI);
4. **stress-tests** them: higher costs, nearby settings, other time periods, before vs
   after the paper was published;
5. writes a **plain-English report card** with a verdict: *held up*, *mixed*,
   *did not hold up* or *could not test*.

It never trades, never connects to a broker, never downloads data and collects nothing.

New to trading? Read [LEARN.md](LEARN.md) first.

## Use it in the Claude app (no coding)

1. Turn on code execution: in Claude, open **Settings > Capabilities** and switch on
   "Code execution and file creation" (it may be called "Create and edit files").
2. Download [`dist/paper-checker.zip`](dist/paper-checker.zip) from this repository
   (on GitHub: open the file, then click "Download raw file"). Don't unzip it.
3. In Claude, go to **Customize > Skills**, click **+**, then **Create skill > Upload a
   skill**, and choose the zip. Make sure the skill is switched on.
4. Start a new chat, attach the paper (PDF) and your price file (CSV, see
   [DATA.md](DATA.md)), and write something like:
   *"Test this trading paper with paper-checker."*
5. Claude shows you the rules it found, with page numbers, and asks you to fill in
   anything the paper left out. Nothing is backtested until you say the rules are right.
6. At the end you get `report.md` to download, plus the data files behind it.

Want to see it first? Ask: *"Show me the paper-checker demo."* It runs on random
(SYNTHETIC) prices and a demo strategy.

Which plans include skills, and whether Free plans can upload custom skills, has been
described differently on Anthropic's pages; check Anthropic's help centre for the
current answer. paper-checker itself costs nothing and needs no extra packages or
internet access.

## Use it in Claude Code (plugin)

In Claude Code, add this repository as a plugin marketplace and install the plugin:

```
/plugin marketplace add MozartofCode/backtest-the-paper
```

```
/plugin install paper-checker@paper-checker-marketplace
```

Then, in any folder with your paper and data:

```
/paper-checker:test-paper papers/my-paper.pdf data/my-prices.csv
```

Each step is also its own skill: `extract-strategy`, `check-feasibility`,
`run-backtest`, `stress-test`, `report-card`. Outputs go to `results/<paper-name>/` in
your current folder. You need Python 3.9 or newer on your computer (on Windows, install
it from python.org). No Python packages are needed.

## For developers

Clone the repository and run the tests (Python 3.9+, standard library only):

```bash
python3 -m unittest discover -s tests -t .
```

Opening this folder in Claude Code also loads the skills from `.claude/skills/`, so you
can run `/test-paper` here directly.

**Skills are generated.** Edit the sources in `skill-src/`, then rebuild all three
targets (in-repo skills, plugin skills, claude.ai zip):

```bash
python3 tools/build_skills.py
```

The tests fail if the generated files are out of date. If you have the `claude` CLI,
also run `claude plugin validate .` before publishing.

### One example run (synthetic data, no paper needed)

This uses a made-up demo strategy and random-walk prices. The output is labelled
SYNTHETIC because it says nothing about real markets.

```bash
python3 -m engine synth --out data/SYNTHETIC_demo.csv --symbols AAA,BBB,CCC,DDD --start 2004-01-01 --end 2020-12-31
```

```bash
python3 -m engine run --strategy examples/demo-ma-crossover/strategy.json --data data/SYNTHETIC_demo.csv --out results/demo-ma-crossover/results.json --allow-unconfirmed
```

```bash
python3 -m engine stress --strategy examples/demo-ma-crossover/strategy.json --data data/SYNTHETIC_demo.csv --results results/demo-ma-crossover/results.json --out results/demo-ma-crossover/stress.json
```

```bash
python3 -m engine tables --strategy examples/demo-ma-crossover/strategy.json --results results/demo-ma-crossover/results.json --stress results/demo-ma-crossover/stress.json
```

Part of the output (copied from the engine):

```
| Measure | Strategy | Buy-and-hold AAA |
|---|---|---|
| Growth of $1 | $1.04 | $0.90 |
| CAGR (yearly growth) | 0.2% | -0.7% |
| Volatility (yearly) | 8.9% | 12.6% |
| Sharpe ratio | 0.07 | 0.01 |
| Worst fall (max drawdown) | -30.3% | -44.9% |
```

`--allow-unconfirmed` is only for demos: a real strategy must be confirmed by you first.

### Testing a real paper in this repository

1. Put the paper (PDF) in `papers/` and your price CSV in `data/`. Both folders are
   git-ignored so you never commit someone else's paper or data.
2. In Claude Code, in this folder, type:

   ```
   /test-paper papers/my-paper.pdf data/my-prices.csv
   ```

3. Claude shows you the extracted rules with page numbers and asks you to fill in anything
   the paper left out. Nothing is backtested until you confirm.
4. Everything is written to `results/<paper-name>/`: `strategy.json`,
   `extraction_notes.md`, `feasibility.md`, `results.json`, `stress.json`, `report.md`.

Each step is also its own skill: `/extract-strategy`, `/check-feasibility`,
`/run-backtest`, `/stress-test`, `/report-card`.

## Data requirements

You supply the data: CSV files with columns `date,symbol,close` (one row per asset per
day, ideally split- and dividend-adjusted closes). Full details, an example and a checker
command are in [DATA.md](DATA.md).

## What the engine supports (and does not)

Supported: moving-average crossover (or price vs. moving average) on one or a few assets;
momentum rotation among a small set of assets; long-only; daily, weekly or monthly closing prices (files as downloaded, see DATA.md); daily,
weekly or monthly signal checks; trading costs; fixed or time-varying cash rate.

Not supported: shorting, leverage, options/futures, intraday data, stock-picking from
fundamentals, large stock universes, volatility targeting, taxes. Papers that need these
get the verdict *could not test*.

## Limits

- A backtest is one path through history. Passing it does not mean a strategy will work.
- Fills happen at the **next bar's close** (next day for daily data, next month for monthly), using closing prices only.
- Holdings drift between trades; no taxes; dividends only if your prices include them.
- Results are only as good as your data. Survivorship bias (testing only assets that still
  exist today) can make results look better than they were; see [LEARN.md](LEARN.md).
- The AI extracts the rules; mistakes are possible. Every rule has a page number so you
  can check it. `evaluation/` lets you measure extraction accuracy against your own
  hand-written answer keys.
- Choices made on your behalf are listed in [DECISIONS.md](DECISIONS.md).

## Project layout

```
skill-src/                       skill sources (edit these)
tools/build_skills.py            renders skill-src/ into the three targets below
.claude/skills/<name>/SKILL.md   generated: skills when this repo is open in Claude Code
skills/<name>/SKILL.md           generated: Claude Code plugin skills
.claude-plugin/                  plugin manifest + marketplace file
dist/paper-checker.zip           generated: upload this to the Claude app
paper_checker.py                 runs the engine from any folder
engine/                          Python backtester (standard library only)
schema/strategy.json             JSON Schema for a strategy
examples/                        demo strategies (not from any paper)
tests/                           unit tests (synthetic data only)
evaluation/                      answer-key template + scorer for extraction accuracy
results/<paper-name>/            outputs (demo outputs are SYNTHETIC)
papers/, data/                   your files (git-ignored)
```

## Disclaimer

This project is for education and research only. It is not financial advice, not an offer
or recommendation to buy or sell anything, and not a trading system. Past performance,
real or simulated, does not predict future results. Backtests can be wrong. Use at your own
risk.

## Licence

MIT; see [LICENSE](LICENSE).
