# paper-checker

**Education only, not financial advice.**

paper-checker is a free, open-source set of [Claude Code](https://code.claude.com) skills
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

## Setup

You need Python 3.9 or newer and Claude Code. No Python packages are required.

```bash
git clone <this repo> paper-checker
```

```bash
cd paper-checker
```

```bash
python3 -m unittest discover -s tests -t .
```

The skills live in `.claude/skills/`, so Claude Code picks them up automatically when you
open this folder.

## One example run (synthetic data, no paper needed)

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

## Testing a real paper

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

You supply the data. One or more CSV files, "long" format, one row per symbol per day:

```
date,symbol,close
2020-01-02,SPY,324.87
2020-01-02,TLT,136.10
2020-01-03,SPY,322.41
```

| Column | Meaning |
|---|---|
| `date` | Trading day, `YYYY-MM-DD` |
| `symbol` | Any label. Must match the symbols in `strategy.json` |
| `close` | Daily closing price, > 0. Use prices **adjusted for splits and dividends** if you can; otherwise returns are wrong around splits and dividends are missed |
| `source` | Optional. `SYNTHETIC` marks generated data |

- Rows can be in any order; extra columns are ignored.
- The engine only uses days on which every needed symbol has a price.
- Include some history *before* the test start so moving averages / lookbacks can warm up.
- Check the licence of wherever you get data from. This project does not scrape any site.

Check your file against a strategy with
`python3 -m engine check-data --strategy <strategy.json> --data <file.csv>`.

## What the engine supports (and does not)

Supported: moving-average crossover (or price vs. moving average) on one or a few assets;
momentum rotation among a small set of assets; long-only; daily closing prices; daily,
weekly or monthly signal checks; trading costs; cash rate.

Not supported: shorting, leverage, options/futures, intraday data, stock-picking from
fundamentals, large stock universes, volatility targeting, taxes. Papers that need these
get the verdict *could not test*.

## Limits

- A backtest is one path through history. Passing it does not mean a strategy will work.
- Fills happen at the **next day's close**, using closing prices only.
- Holdings drift between trades; no taxes; dividends only if your prices include them.
- Results are only as good as your data. Survivorship bias (testing only assets that still
  exist today) can make results look better than they were; see [LEARN.md](LEARN.md).
- The AI extracts the rules; mistakes are possible. Every rule has a page number so you
  can check it. `evaluation/` lets you measure extraction accuracy against your own
  hand-written answer keys.
- Choices made on your behalf are listed in [DECISIONS.md](DECISIONS.md).

## Project layout

```
.claude/skills/<name>/SKILL.md   the six skills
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
