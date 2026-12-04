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

## See it in action

![paper-checker in the Claude app](docs/demo/full-run.gif)

A real test in the Claude app: Brock, Lakonishok & LeBaron (1992) on real Dow Jones
prices from 1993 to 2024. Verdict: **did not hold up** ($1 → $3.26 for the 200-day rule
vs $12.84 for buy-and-hold). Every number was re-checked independently.

**[Frame-by-frame walkthrough](docs/WALKTHROUGH.md)** covers every command on its own
(extract-strategy, check-feasibility, run-backtest, stress-test, report-card, test-paper),
the demo, the Yahoo download and the engine commands behind them, with the outcome of
each step. The second recording is [here](docs/demo/step-by-step.gif).

## Quick start (no coding, no Claude Code)

In Claude (web or desktop app):

1. Open **[claude.ai/plugins](https://claude.ai/plugins)** (the Plugins page).
2. Click **Add > Add marketplace > Add from a repository**, type
   `MozartofCode/backtest-the-paper`, click **Sync**.
3. Open **Paper Checker**, click **Add**, then **Continue**.

Then start a **normal** chat (not incognito, which can't run code), attach a paper (PDF)
and your price file (CSV), and say *"Test this trading paper with paper-checker."* Or type
`/` to pick one step at a time: `/extract-strategy`, `/check-feasibility`,
`/run-backtest`, `/stress-test`, `/report-card`. No
price file? Ask it to download prices from Yahoo Finance (see [DATA.md](DATA.md)).

"Code execution and file creation" must be on (Settings > Capabilities). It's on by
default for most accounts.

## Which papers can it test?

Any paper can go in. Every paper gets its rules extracted (with page numbers) and a report
card. The backtester reproduces seven families of rules, including short selling,
leverage (capped at the paper's limit or one you choose) and strategies that trade
hundreds of stocks:

| Family | Typical rule |
|---|---|
| Moving-average timing | "Hold the index when its price is above its 10-month average, otherwise cash"; with bands, fixed holding periods, or shorting on sell signals |
| Breakouts | "Buy when the price rises above its highest close of the last 50 days" |
| Rotation momentum | "Each month, hold the 2 of these 5 funds with the best 12-month return" |
| Time-series momentum | "Each asset long if its 12-month return is positive, short if negative, sized to equal volatility" |
| Volatility-managed | "Invest less when last month's volatility was high, more when it was low" |
| Cross-sectional (many stocks) | "Buy the top 10% of stocks by past 6-month return, short the bottom 10%, hold 6 months"; also 52-week-high nearness, volatility, reversal |
| Pairs trading | "Find pairs that moved together for a year, bet on gaps closing over the next 6 months" |

Details and every parameter: [STRATEGIES.md](STRATEGIES.md).

Still *could not test*: options, futures-specific features (roll yields, contract
details), intraday data, accounting-data rules (value, profitability, accruals),
machine-learning or regression forecasts used as the trading rule. These papers still get
their rules extracted and a report explaining why.

**Your data decides the quality.** Many-stock papers need prices for every stock,
including ones that later failed; free sources often lack these, which makes results too
rosy. See [DATA.md](DATA.md).

## The five steps (skills)

| # | Step | What it does | You get |
|---|---|---|---|
| 1 | **extract-strategy** | Reads the paper, lists every rule with its page number, marks what the paper leaves out, and **asks you to confirm** before anything runs | `strategy.json`, `extraction_notes.md` |
| 2 | **check-feasibility** | Checks your price data covers the assets and dates, that the engine supports the strategy, and whether an ordinary investor would need shorting, leverage, lots of money or constant trading | `feasibility.md` |
| 3 | **run-backtest** | Runs the confirmed rules on your prices against buy-and-hold | `results.json` |
| 4 | **stress-test** | Re-runs with higher costs, nearby settings, other time periods, before/after publication | `stress.json` |
| 5 | **report-card** | Writes a plain-English report with a verdict: *held up*, *mixed*, *did not hold up* or *could not test* | `report.md` |

Once you confirm the rules in step 1 they are locked: no later step can change them after
seeing results.

## Use it in the Claude app (no coding)

Works on claude.ai (web), Claude Desktop and Claude Mobile. Anthropic's help centre lists
skills and code execution as available on all plans, Free included.

**Install (once):** either

- **From GitHub (recommended):** Plugins > **Add > Add marketplace > Add from a
  repository**, type `MozartofCode/backtest-the-paper`, **Sync**, then open **Paper
  Checker** > **Add** > **Continue**. Updates come from the repository.
- **From the zip:** **[download paper-checker.zip](https://github.com/MozartofCode/backtest-the-paper/raw/main/dist/paper-checker.zip)**, then Plugins > **Add >
  Upload plugin**, and choose the zip. It is a single skill named `paper-checker` that
  contains all five steps.

Make sure **Settings > Capabilities > Code execution and file creation** is on. Use a
normal chat: incognito chats can't run code, so the skill can't load there.

**Use it, all steps in one go:** start a new chat, attach the paper (PDF) and your price
file(s) (CSV, as downloaded, see [DATA.md](DATA.md)), and write:

> Test this trading paper with paper-checker.

Claude shows you the rules it found, with page numbers, and waits for you to correct or
confirm them. Then it runs the remaining steps and gives you `report.md` (and the files
behind it) to download.

**Use it one step at a time:** ask for the step you want, in the same chat:

| To run | Say something like |
|---|---|
| Step 1 only | "Use paper-checker to extract the rules from this paper. Don't backtest yet." |
| Step 2 | "Check whether this strategy can be tested with my price file." |
| Step 3 | "Run the backtest." |
| Step 4 | "Run the stress test." |
| Step 5 | "Write the report card." |
| A demo | "Show me the paper-checker demo." (random SYNTHETIC prices, demo strategy) |

Limits in the Claude app: files up to 30 MB each (Anthropic's limit). Excel files need to
be saved as CSV first. paper-checker needs no extra packages and no internet access.

## Use it in Claude Code (plugin)

You need Claude Code and Python 3.9 or newer (macOS and Linux usually have it; on Windows,
install it from python.org). No Python packages are needed.

**Install (once), inside Claude Code:**

```
/plugin marketplace add MozartofCode/backtest-the-paper
```

```
/plugin install paper-checker@paper-checker-marketplace
```

**Use it**, in any folder that has your paper and price files:

| To run | Type |
|---|---|
| All five steps | `/paper-checker:test-paper papers/my-paper.pdf data/my-prices.csv` |
| Step 1 | `/paper-checker:extract-strategy papers/my-paper.pdf my-paper` |
| Step 2 | `/paper-checker:check-feasibility my-paper data/my-prices.csv` |
| Step 3 | `/paper-checker:run-backtest my-paper data/my-prices.csv` |
| Step 4 | `/paper-checker:stress-test my-paper data/my-prices.csv` |
| Step 5 | `/paper-checker:report-card my-paper` |

`my-paper` is a short name you choose; outputs go to `results/my-paper/` in your current
folder. To get updates later, run `/plugin` and update the marketplace (or turn on
auto-update there).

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

Upload the price files you downloaded, as they are (one file per ticker, or one file with
many). Or let paper-checker download them from **Yahoo Finance** (optional, personal use,
needs the free `yfinance` library). Yahoo's history can be short and has no delisted
stocks, and the report says so. Details: [DATA.md](DATA.md).

## What the engine supports (and does not)

Supported: the seven families in [STRATEGIES.md](STRATEGIES.md); long-only and long-short;
leverage up to a cap; borrow fees for shorts; hundreds of stocks that enter and leave the
data; daily, weekly or monthly closing prices (files as downloaded, see DATA.md); trading
costs; fixed or time-varying cash rate.

Not supported: options, futures-specific features, intraday data, accounting-data rules,
forecasting models as trading rules, taxes. Papers that need these get the verdict
*could not test*.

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
STRATEGIES.md                    the strategy families and their parameters
docs/WALKTHROUGH.md              a real run, frame by frame (GIFs in docs/demo/)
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
