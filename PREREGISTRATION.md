# Preregistration: testing ten trading-strategy papers

**Written 10 December 2026, before any of these papers was extracted or backtested with
this plan.** Education only, not financial advice.

This file fixes the test settings in advance, so results can't steer them. It is not
edited after results exist. Any change goes in **Amendments** at the bottom, with its
date, the reason, and whether results had been seen.

The one earlier exposure: Brock, Lakonishok & LeBaron (1992) was run on 3 December 2026
for the Claude-app demo (Dow Jones prices 1992–2024, 0.10% cost, 0% cash rate). Those
runs are a demo, not part of this study. Paper 1 is re-run from scratch under the
settings below, and its report will mention that the earlier demo result was known.

## 1. What is tested per paper

- **One version per paper:** the one the paper itself highlights, chosen and confirmed by
  the user at the extraction step, before any price data is loaded. Other versions are
  listed in `extraction_notes.md` and not tested.
- **Rules come only from the paper**, each with a page number. Gaps are filled by the
  user at extraction, labelled as assumptions.
- **Every deviation from the paper is labelled** in the report: different assets (for
  example funds or indexes instead of futures), long-only instead of long-short,
  different dates, portfolio data instead of stock-by-stock data.
- **Portfolio-data substitutes** (for example Kenneth French Data Library portfolios
  instead of individual stocks) are labelled **"approximation, not a replication"**.
- **No usable data means no backtest:** check-feasibility says NOT TESTABLE and the
  verdict is *could not test*. Missing data is never filled with made-up or synthetic
  prices.

## 2. Transaction costs

Costs are charged on every unit traded, one way: buying 100% of capital costs 1 × the
rate; switching fully from one asset to another costs 2 ×.

| Run | Cost per unit traded | Counts toward the verdict? |
|---|---|---|
| **Base case** | **0.10% (10 bps)** | yes |
| Low-cost run | 0.05% (5 bps) | no; reported next to the base case |
| Engine stress (fixed in `engine/stress.py`) | 0.20%, 0.35%, 0.50% (2 ×, base + 0.10%, 5 × and base + 0.25%, duplicates dropped) | yes |

- If the paper states a cost **higher** than 0.10%, the base case uses the paper's cost.
- The low-cost run uses the same locked rules in its own folder,
  `results/<paper-name>-cost5bps/`, declared here in advance. It is the only extra run per
  paper.
- **Short selling:** borrow fee 0.50% a year (50 bps) on the short value, unless the paper
  states one. Stress adds 2 × and + 1.00%.
- **Leverage:** capped at the paper's stated limit. If it states none: 1× for long-only
  strategies and 2× gross (100% long + 100% short) for long-short ones. Borrowed money
  costs the cash rate.

## 3. Cash rate (used for interest on cash and in the Sharpe ratio)

- **Primary:** the 3-month US Treasury bill rate as a rate file (`cash_rate_annual:
  "from_file"`): daily series for daily tests, monthly series for monthly tests. The
  source (planned: FRED, or the risk-free column of the Kenneth French Data Library) is
  checked for terms in STEP 3 and recorded in `data/SOURCES.md`.
- **If no permitted rate file can be obtained:** a fixed 0% a year, stated in every
  report. The Sharpe ratio is then mean return ÷ volatility.
- The same rate applies to the strategy and the benchmark.

## 4. Benchmarks

| # | Paper | Benchmark (buy-and-hold unless noted) | Hurdle |
|---|---|---|---|
| 1 | Brock, Lakonishok & LeBaron (1992) | The same index the rule trades (Dow Jones Industrial Average or the closest available proxy) | beat benchmark Sharpe |
| 2 | Faber (2007) | Equal weight of the same asset classes (`equal_weight_universe`) | beat benchmark Sharpe |
| 3 | Moskowitz, Ooi & Pedersen (2012) | Equal weight of the same assets, long only (`equal_weight_universe`) | beat benchmark Sharpe |
| 4 | Moreira & Muir (2017) | The same portfolio without volatility scaling | beat benchmark Sharpe |
| 5 | Jegadeesh & Titman (1993) | Equal weight of the stock universe; long-short version judged against zero | zero (long-short) |
| 6 | George & Hwang (2004) | As 5 | zero (long-short) |
| 7 | Jegadeesh (1990) | As 5 | zero (long-short) |
| 8 | De Bondt & Thaler (1985) | As 5 | zero (long-short) |
| 9 | Ang, Hodrick, Xing & Zhang (2006) | As 5 | zero (long-short) |
| 10 | Gatev, Goetzmann & Rouwenhorst (2006) | Not compared with buy-and-hold | zero (pairs) |

Papers 5–9: if only a long-only version can be tested, the hurdle becomes beating the
benchmark's Sharpe, and the report says so. The engine sets the hurdle from the strategy
type (`engine/backtest.py`: "zero" for pairs and long-short cross-sectional, otherwise
"benchmark").

## 5. Time periods

| Period | Definition |
|---|---|
| **Full sample** | The paper's own sample period where the data covers it; otherwise the longest window the data covers, with the gap stated |
| **Before publication** | Data up to the paper's publication date (taken from the paper file) |
| **After publication** | Data after that date |
| Sub-periods | Halves and thirds of the full sample (engine stress) |

- Before/after publication are the engine's `pre_publication` and `post_publication`
  stress variations. They are skipped, with the reason logged, if the date is unknown or
  one side has less than 60 daily, 26 weekly or 24 monthly bars.
- "Result after publication" in the summary is the `post_publication` row.
- Data before the sample start may warm up indicators; trading starts on the first day of
  the sample.

## 6. Verdict rules

Computed by `engine/verdict.py`, unchanged since before any paper in this study was run:

- **Hurdle:** the strategy's Sharpe ratio beats the benchmark's Sharpe ratio. For
  market-neutral long-short strategies (long-short cross-sectional, pairs): Sharpe ratio
  above 0, and in the base case also a t-statistic of at least 2.
- **Counted stress variations:** costs, nearby parameters (about ±25% and ±50% of each
  number), halves and thirds, before and after publication. "Retail" variations
  (long-only or no-leverage versions) are shown but not counted.
- **held up:** the base case clears its hurdle AND at least 75% of counted variations
  clear theirs.
- **did not hold up:** the base case misses its hurdle, OR 25% or fewer of counted
  variations clear theirs.
- **mixed:** anything in between, or the base case clears but no variations could run.
- **could not test:** no backtest could be run (unsupported rule, no usable data, or an
  engine error).

The low-cost run (0.05%) and any "approximation" label do not change the verdict rules;
the label is shown next to the verdict.

## 7. What will not be done

- No changing a locked strategy after seeing results. A changed rule needs a new folder,
  and the report says it came after seeing results.
- No extra runs beyond those listed here, and no dropping of logged variations.
- No real-money trading, broker connections, or publishing results anywhere.

## Amendments

### 1. Publication split starts at the test window (10 December 2026, after seeing paper 1's results)

**What changed:** the before/after-publication variations now start no earlier than the
test window's start date. Data before the window is only for warming up indicators. The
after-publication side may still run past the window's end.

**Why:** in paper 1 the test window starts in 1993, and 1992 was there only to warm up
the 200-day average. The engine ran a "before publication" variation on 1992 alone. With
no warm-up the strategy sat in cash all year, so that row was meaningless, and it was
counted (as a failure) in the verdict. This is a bug fix in `engine/stress.py`, with a
test in `tests/test_strategy_and_cli.py`.

**Effect on paper 1:** that row is now skipped (no data before publication inside the
window). The verdict is unchanged, *did not hold up*, because the base case already
missed its hurdle.
