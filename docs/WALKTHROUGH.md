# paper-checker walkthrough: a real test, frame by frame

**Education only, not financial advice.**

These are real runs of the paper-checker plugin in the **Claude app** (claude.ai), recorded
on 3 December 2026. The paper is Brock, Lakonishok & LeBaron (1992), *Simple Technical
Trading Rules and the Stochastic Properties of Stock Returns*. The prices are real daily
Dow Jones Industrial Average closes (`^DJI`) from Yahoo Finance, 1992–2024. Frames are
screenshots of the chat area only.

- **Part 1: the whole test in one message** (`test-paper`), 39 seconds
- **Part 2: every command on its own**, plus the demo and the Yahoo download, 65 seconds
- **Part 3: the engine commands** the skills run behind the scenes, with real output
- **Part 4: how we checked the numbers**

## What is covered

| Command | What it does | Where you can see it |
|---|---|---|
| `test-paper` | All five steps in order | Part 1 |
| `extract-strategy` | Paper → rules with page numbers → your confirmation | Part 1 (A03–A06), Part 2 (B04–B10) |
| `check-feasibility` | Data, engine support, could a retail investor do it | Part 2 (B11–B15) |
| `run-backtest` | Runs the locked rules against buy-and-hold | Part 1 (A07–A08), Part 2 (B16–B17) |
| `stress-test` | Re-runs with higher costs, nearby settings, sub-periods | Part 1 (A09), Part 2 (B18) |
| `report-card` | Plain-English report with a verdict | Part 1 (A10–A11), Part 2 (B19–B20) |
| Demo | Synthetic example, no paper needed | Part 2 (B01–B02) |
| Yahoo download (`fetch-data`) | Optional price download | Part 2 (B12–B13), Part 3 |
| Engine commands (`validate`, `inspect-data`, `check-data`, `run`, `stress`, `tables`, `verdict`, `synth`, `fetch-data`) | What the skills call | Part 3 |

---

## Part 1: the whole test in one message

![Full run](demo/full-run.gif)

The rule tested is the paper's most popular one: **hold the Dow when it closes above its
200-day average, otherwise hold cash.**

### A01: the request
![A01](demo/frames/A01-request.jpg)

Attached: the paper (PDF), the Dow price file, and its download record (`.source.json`).
The message is one sentence: *"Test this trading paper with paper-checker."*

### A02: the skill loads and runs
![A02](demo/frames/A02-skill-runs.jpg)

Claude loads the paper-checker skills and starts running commands: reading the PDF and
inspecting the price file.

### A03: rules found, a version suggested
![A03](demo/frames/A03-rules.jpg)

**Outcome:** the paper tests 26 rules. Claude suggests the one the paper itself calls the
most popular (200-day moving average, no band, PDF p. 6) and says nothing will be
backtested until you confirm.

### A04: every rule with its page
![A04](demo/frames/A04-rules-table.jpg)

**Outcome:** four rules in plain English, each with its PDF page (6, 30, 9, 15). Before
anything runs, it flags three limits:
- the data (1992–2024) doesn't overlap the paper's 1897–1986;
- `^DJI` is a price index with no dividends;
- the engine measures a portfolio, not the paper's statistical tests.

### A05: choices the paper leaves open
![A05](demo/frames/A05-choices.jpg)

**Outcome:** the paper doesn't fix these, so each gets a suggestion and a reason:
- cash, not shorting, on sell days;
- 0.10% trading costs;
- 0% interest on cash;
- test period 1993–2024, with 1992 used to warm up the 200-day average;
- the Dow as both market and benchmark.

### A06: you confirm
![A06](demo/frames/A06-confirm.jpg)

Reply "confirm". From here the rules are **locked**: the engine stores a fingerprint of
the rules and refuses to continue if they change.

### A07: backtest and stress test running
![A07](demo/frames/A07-backtest-running.jpg)

### A08: the verdict
![A08](demo/frames/A08-verdict.jpg)

**Outcome: did not hold up.** On 1993–2024:

| | 200-day rule | Buy-and-hold |
|---|---|---|
| $1 grew to | $3.26 | $12.84 |
| Yearly growth | 3.8% | 8.3% |
| Yearly volatility | 11.2% | 17.6% |
| Sharpe ratio | 0.39 | 0.54 |
| Worst fall | −46.4% | −53.8% |
| Trades | 283 | 1 |

### A09: stress test and what it doesn't show
![A09](demo/frames/A09-stress-summary.jpg)

**Outcome:**
- none of the 16 stress runs beat buy-and-hold's Sharpe ratio;
- the rule did give smaller swings and a smaller worst fall;
- it says plainly that this doesn't show the paper was wrong about 1897–1986;
- it re-checked the main numbers with a separate script.

### A10: the report file
![A10](demo/frames/A10-report-file.jpg)

`report.md` is delivered as a downloadable file.

### A11: the report card
![A11](demo/frames/A11-report-card.jpg)

**Outcome:** the report card opens with the verdict, "computed by fixed rules", and lists
what was tested with page references.

---

## Part 2: every command on its own

![Step by step](demo/step-by-step.gif)

This time a different rule from the same paper, chosen on purpose to exercise more of the
engine: the **trading range break**. Buy when the Dow closes 1% above its highest close of
the last 50 days, **short** it when it closes 1% below the lowest, and hold each position
for **10 days**. No price file is attached at first, to show the Yahoo download.

### B01–B02: the demo
![B01](demo/frames/B01-demo-request.jpg)
![B02](demo/frames/B02-demo-result.jpg)

*"Show me the paper-checker demo."* **Outcome:** it runs a made-up momentum strategy on
random prices. The verdict is "held up" ($2.63 vs $0.88), and Claude says clearly that the
prices are synthetic and the result means nothing about real markets.

### B03: the commands appear when you type `/`
![B03](demo/frames/B03-slash-menu.jpg)

Typing `/extract` shows **extract-strategy** with its description, labelled "Paper checker
plugin".

### B04–B05: extract-strategy
![B04](demo/frames/B04-extract-request.jpg)
![B05](demo/frames/B05-extract-working.jpg)

`/extract-strategy` with only the paper attached, asking for the trading range break with
a 1% band, a 10-day hold and shorting. It reads the whole paper first.

### B06–B07: the rules, with pages
![B06](demo/frames/B06-extract-rules.jpg)
![B07](demo/frames/B07-extract-rules-2.jpg)

**Outcome:**
- six rules (buy signal, sell signal, 10-day long hold, 10-day short hold, ignore signals
  during a hold, otherwise flat), each with its PDF page;
- it marks which parts are the user's choices: the paper's trading range section doesn't
  say to short, so shorting is "your choice";
- it lists where the test will differ from the paper: trade timing, what's measured, no
  bootstrap tests, shorting, and dividends a short seller would have to pay.

### B08: values you need to choose
![B08](demo/frames/B08-extract-choices.jpg)

**Outcome:** suggested trading costs (0.10%), **borrow fee for shorting** (0.5% a year,
"assuming zero would be optimistic") and cash interest (0%). It asks for price data, and
notes that Yahoo's Dow series only starts in 1992.

### B09: files you can download
![B09](demo/frames/B09-extract-files.jpg)

`strategy.json` (the locked rules) and `extraction_notes.md` are offered as downloads. It
offers the Yahoo download but **only with your OK**.

### B10: confirmed and locked
![B10](demo/frames/B10-confirmed-locked.jpg)

**Outcome:** rules confirmed and locked, and nothing backtested yet. It notes that the
whole test period comes after the paper's December 1992 publication, so this is an
out-of-sample test.

### B11: all six commands
![B11](demo/frames/B11-all-six-commands.jpg)

The `/` menu lists every paper-checker command: check-feasibility, extract-strategy,
report-card, run-backtest, stress-test, test-paper.

### B12–B13: check-feasibility and the Yahoo download
![B12](demo/frames/B12-feasibility-download-try.jpg)
![B13](demo/frames/B13-download-blocked-fallback.jpg)

`/check-feasibility` with permission to download from Yahoo. **Outcome:**
- it installed `yfinance`, but the Claude app's sandbox **blocked the connection to
  Yahoo** (error 403);
- it put the check **on hold** instead of guessing, and offered two ways forward;
- this is expected: the Claude app's code sandbox normally reaches package sites only
  (see [DATA.md](../DATA.md)). The download works on your own computer (Part 3).

### B14–B15: check-feasibility with a file
![B14](demo/frames/B14-feasibility-with-file.jpg)
![B15](demo/frames/B15-feasibility-result.jpg)

`/check-feasibility` again, this time with the Dow file attached. **Outcome: feasible with
limits.**
- 8,311 daily closes, 1992–2024, enough to warm up the 50-day window;
- limits: later period, no dividends, different method, assumed settings;
- real life: you'd need a margin account to short.

### B16–B17: run-backtest
![B16](demo/frames/B16-backtest-running.jpg)
![B17](demo/frames/B17-backtest-result.jpg)

`/run-backtest`. **Outcome:**
- $1 became **$0.54** (−1.9% a year, Sharpe −0.14, worst fall −47.8%), against $12.84
  for buy-and-hold;
- 260 trades;
- the engine's Yahoo warning is shown;
- it corrected its own feasibility note: a losing short can grow above 100% of capital
  while it's open (it reached about 141% in November 2008).

### B18: stress-test
![B18](demo/frames/B18-stress-result.jpg)

`/stress-test`. **Outcome:**
- 26 runs, and **0 of the 24 counted variations** beat buy-and-hold: higher trading and
  borrowing costs, nearby settings (range length, band, hold), sub-periods;
- a long-only version was also run, as a "retail" check, and not counted.

### B19–B20: report-card
![B19](demo/frames/B19-report-result.jpg)
![B20](demo/frames/B20-report-file.jpg)

`/report-card`. **Outcome: did not hold up.** It also explains what this doesn't show: the
paper's 1897–1986 results weren't tested. `report.md` has the verdict computed by fixed
rules and every rule with its page.

---

## Part 3: the engine commands behind the skills

The skills run these commands themselves; you never have to. Here they are on the same
data, run on a Mac with `python3 paper_checker.py <command>`. The output is real, with
long lines shortened.

**`fetch-data`**: optional Yahoo download (needs `pip install yfinance`). It works on your
own computer.
```
NOTE: Downloading from Yahoo Finance with yfinance (unofficial, not endorsed by Yahoo). ...
Index symbols such as ^DJI are price indexes: they include no dividends.
^DJI: 8311 rows, 1992-01-02 to 2024-12-31
wrote dji.csv (+ dji.csv.source.json)
```

**`inspect-data`**: how the file was read.
```
{'layout': 'long', 'symbols': ['^DJI'], 'price_column': 'adj_close', 'adjusted': True, 'frequency': 'daily', 'rows': 8311}
```

**`validate`**: does `strategy.json` follow the format and is it runnable?
```
{'schema_valid': True, 'runnable': True, 'unspecified_values': [], 'confirmed_by_user': True}
```

**`check-data`**: does the data cover what the strategy needs?
```
needed: [{'symbol': '^DJI', 'available': True, 'first': '1992-01-02', 'last': '2024-12-31', 'rows': 8311, 'frequency': 'daily'}]
problems: []
```

**`run`**: the backtest (writes `results.json`). Recorded with an earlier version; `run` and `stress` now print a short plain-English summary instead ("$1 became ... worst fall ..."), and the report uses a shorter layout.
```
[USER-SUPPLIED] wrote trb_r.json: strategy CAGR -0.0191, Sharpe -0.1411; benchmark CAGR 0.0831, Sharpe 0.5420
```

**`stress`**: the stress variations (writes `stress.json`).
```
[USER-SUPPLIED] wrote trb_s.json: 25 variations logged, 24 ran
```

**`verdict`**: the fixed-rule verdict.
```
did not hold up - the base case did not beat buy-and-hold's Sharpe ratio
```

**`tables`**: the numbers pasted into `report.md`.
```
**Short selling:** yes; borrow fee 50 bps a year on the short value.
**Data source:** Yahoo Finance, downloaded with yfinance (unofficial; personal use). ...
| Growth of $1 | $0.54 | $12.84 |
| Sharpe ratio | -0.14 | 0.54 |
| t-statistic of average excess return | -0.80 | 3.06 |
| Worst fall (max drawdown) | -47.8% | -53.8% |
```

**`synth`**: random prices for the demo.
```
wrote SYNTHETIC prices to SYNTHETIC_demo.csv
```

(The Claude app logged 26 stress runs and this local run 25, because the Claude app's
strategy also had the paper's publication date set, which adds a before/after split.)

## Part 4: how we checked the numbers

Both strategies were re-run independently on a Mac with the same rules and the same data
file. Every reported number matched:

| | Part 1 (200-day rule) | Part 2 (range break, short) |
|---|---|---|
| Claude app | $3.26, Sharpe 0.39, worst fall −46.4%, 283 trades | $0.54, Sharpe −0.14, worst fall −47.8%, 260 trades |
| Local rerun | $3.26, Sharpe 0.39, worst fall −46.4%, 283 trades | $0.54, Sharpe −0.14, worst fall −47.8%, 260 trades |
| Buy-and-hold (both) | $12.84, Sharpe 0.54, worst fall −53.8% | $12.84, Sharpe 0.54, worst fall −53.8% |

So the Claude app really ran the paper-checker engine; the model did not make up results.

## Things the runs taught us (now in the docs)

- **Incognito chats can't run code**, so the skills don't load there. Use a normal chat.
- **The Yahoo download is blocked in the Claude app's sandbox** unless you allow
  `*.yahoo.com`. Attach a file you downloaded yourself instead.
- **Yahoo index symbols** (`^DJI`) have no dividends, which flatters timing rules against
  buy-and-hold. Reports now say so.
- **Short positions drift**: between trades, a losing short can grow beyond the leverage
  cap (here to 141% of capital). The engine doesn't rebalance or simulate margin calls
  until the next trade; see [STRATEGIES.md](../STRATEGIES.md).

Education only, not financial advice.
