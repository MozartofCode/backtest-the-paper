# paper-checker

Test a trading-strategy paper with Claude: it extracts the rules, backtests them on price
data, stress-tests the result and tells you in plain English whether the strategy held up.

**Education only, not financial advice.** paper-checker never places trades or connects
to a broker, and it collects no data about you.

![paper-checker in the Claude app](docs/demo/full-run.gif)

*A real run in the Claude app: Brock, Lakonishok & LeBaron (1992), tested on Dow Jones
prices from 1993 to 2024. Verdict: did not hold up. The 200-day rule turned $1 into $3.26;
buy-and-hold turned it into $12.84. The [frame-by-frame walkthrough](docs/WALKTHROUGH.md)
shows every command and what it produced.*

## How it works

paper-checker is a Claude plugin with five steps, each also usable on its own:

| Step | Command | What happens | You get |
|---|---|---|---|
| 1 | `extract-strategy` | Claude reads the paper and lists every trading rule with its page number. It marks what the paper leaves out, and **waits for you to confirm**. | `strategy.json`, `extraction_notes.md` |
| 2 | `check-feasibility` | Checks that your price data covers the assets and dates, that the engine supports the strategy, and whether an ordinary investor would need short selling, leverage or constant trading. | `feasibility.md` |
| 3 | `run-backtest` | Runs the confirmed rules against buy-and-hold. | `results.json` |
| 4 | `stress-test` | Re-runs with higher costs, nearby settings, other time periods, and before vs after publication. | `stress.json` |
| 5 | `report-card` | A plain-English report with a verdict: *held up*, *mixed*, *did not hold up* or *could not test*. | `report.md` |

`test-paper` runs all five in order.

Three things keep it honest:
- **The rules are locked once you confirm them.** No later step can change them after
  seeing results.
- **Every number comes from the Python backtester**, not from the AI.
- **The verdict follows fixed rules** written before any paper was tested.

## Use it in the Claude app (no coding)

Works on claude.ai and in the Claude desktop app. There's nothing to install on your
computer: Claude runs paper-checker's Python engine for you.

**Install (once):**

1. Open [claude.ai/plugins](https://claude.ai/plugins).
2. Click **Add → Add marketplace → Add from a repository**, enter
   `MozartofCode/backtest-the-paper`, and click **Sync**.
3. Open **Paper Checker**, click **Add**, then **Continue**.

Check that **Settings → Capabilities → Code execution and file creation** is on. It is on
by default for most accounts.

**Use it:** start a **normal** chat (incognito chats can't run code), attach the paper
(PDF) and your price file (CSV), and send:

> Test this trading paper with paper-checker.

Claude shows the rules with page numbers and waits for you. Reply "confirm", or say what
to change. It then runs the backtest and stress test and gives you `report.md` to
download.

To run one step at a time, type `/` and pick the step: `/extract-strategy`,
`/check-feasibility`, `/run-backtest`, `/stress-test` or `/report-card`. To see an example
without a paper, ask: *"Show me the paper-checker demo."*

**Alternative install:** [download paper-checker.zip](https://github.com/MozartofCode/backtest-the-paper/raw/main/dist/paper-checker.zip),
then go to Plugins → **Add → Upload plugin**. The marketplace route above can be updated
later with **Add → Manage marketplaces → Check for updates**; the zip has to be uploaded again.

Files can be up to 30 MB each. Save Excel files as CSV first.

## Use it in Claude Code

Requires Claude Code and Python 3.9 or newer on your computer (on Windows, install Python
from python.org). No Python packages are needed, and you never run Python yourself: the
skills do.

```
/plugin marketplace add MozartofCode/backtest-the-paper
```

```
/plugin install paper-checker@paper-checker-marketplace
```

Then, in a folder with your paper and price files:

```
/paper-checker:test-paper papers/my-paper.pdf data/my-prices.csv
```

Or run the steps one by one: `/paper-checker:extract-strategy`, `check-feasibility`,
`run-backtest`, `stress-test`, `report-card`. Outputs go to `results/<paper-name>/`.

## Which papers can it test?

Any paper can go in: every paper gets its rules extracted and a report card. These seven
families of rules can be backtested, including short selling, leverage (capped at the
paper's limit or one you choose) and strategies that trade hundreds of stocks:

| Family | Typical rule |
|---|---|
| Moving-average timing | Hold the index when it is above its 10-month average, otherwise cash. Optional bands, fixed holding periods, or shorting on sell signals |
| Breakouts | Buy when the price rises above its highest close of the last 50 days |
| Rotation momentum | Each month, hold the 2 of these 5 funds with the best 12-month return |
| Time-series momentum | Each asset long if its 12-month return is positive, short if negative, sized to equal volatility |
| Volatility-managed | Invest less when recent volatility was high, more when it was low |
| Cross-sectional | Buy the top 10% of stocks by past return, short the bottom 10%; also 52-week-high, volatility and reversal rankings |
| Pairs trading | Find stocks that moved together, bet on gaps between them closing |

Parameters and assumptions for each family: [STRATEGIES.md](STRATEGIES.md).

**Not testable:** options, futures-specific features, intraday data, rules based on
accounting data, and forecasting models used as the trading rule. Those papers still get
their rules extracted, and a report explaining why they couldn't be tested.

## Price data

You supply the prices. Upload files as you downloaded them: one file per ticker, or one
file with many. Daily, weekly and monthly data all work, and a Treasury-bill rate file can
be added for interest on cash.

There is also an optional download from Yahoo Finance. It works when paper-checker runs on
your own computer; inside the Claude app the sandbox usually blocks it. It uses the
unofficial `yfinance` library and is for personal use only.

Your data decides the quality of the test. Yahoo's history can be short (the Dow starts in
1992), index data has no dividends, and free sources usually lack stocks that went bust,
which flatters many-stock strategies. Reports flag the limits they can detect.

Details: [DATA.md](DATA.md).

## Limits

- A backtest is one path through history. Passing it doesn't mean a strategy will work in
  the future.
- Trades fill at the next bar's close, using closing prices only. There are no taxes.
- When a paper tests many versions of a rule, you choose which one to test.
- The AI can misread a paper. Every rule carries a page number so you can check it, and
  [`evaluation/`](evaluation/) lets you score its extraction against your own answer key.
- Every modelling choice is listed in [DECISIONS.md](DECISIONS.md).

New to trading? [LEARN.md](LEARN.md) explains each idea and metric in plain language.

## For developers

The engine is standard-library Python 3.9+. Run the tests:

```bash
python3 -m unittest discover -s tests -t .
```

Try the engine on random (SYNTHETIC) prices, no paper needed:

```bash
python3 paper_checker.py synth --out data/SYNTHETIC_demo.csv --symbols AAA,BBB,CCC,DDD --start 2004-01-01 --end 2020-12-31
```

```bash
python3 paper_checker.py run --strategy examples/demo-momentum/strategy.json --data data/SYNTHETIC_demo.csv --out results/demo-momentum/results.json --allow-unconfirmed
```

```bash
python3 paper_checker.py tables --results results/demo-momentum/results.json
```

(`--allow-unconfirmed` is for demos only; a real strategy must be confirmed first.)

The skills are generated from `skill-src/`. After editing them, rebuild the in-repo
skills, the plugin skills and the zip with:

```bash
python3 tools/build_skills.py
```

The tests fail if generated files are out of date. Opening this folder in Claude Code
loads the skills from `.claude/skills/`; put papers in `papers/` and data in `data/`
(both git-ignored).

```
engine/            backtester (standard library only); paper_checker.py runs it
skill-src/         skill sources → tools/build_skills.py → .claude/skills/, skills/, dist/
.claude-plugin/    plugin manifest and marketplace file
schema/            JSON Schema for strategy.json
docs/              walkthrough, demo GIFs and frames
examples/          demo strategies (not from any paper); results/ holds their SYNTHETIC outputs
evaluation/        answer-key template and scorer for extraction accuracy
tests/             unit tests (synthetic data only)
```

## Legal

- **Not financial advice.** For education and research only. It is not an offer or a
  recommendation to buy or sell anything, and not a trading system. Past performance,
  real or simulated, does not predict future results. Backtests can be wrong. Use at your
  own risk.
- **No papers or market data are included.** You supply them and are responsible for
  having the right to use them. Papers are cited in the walkthrough for commentary only.
- **Data terms are yours to follow.** The optional Yahoo Finance download uses the
  unofficial `yfinance` library; Yahoo's terms allow personal use and don't allow
  redistribution.
- **Not affiliated with** Anthropic, Yahoo, S&P Dow Jones Indices, or the authors of any
  paper mentioned. Claude is a trademark of Anthropic; Dow Jones Industrial Average is a
  trademark of S&P Dow Jones Indices. Other names belong to their owners.

## License

[MIT](LICENSE) © 2026 Bertan Berker
