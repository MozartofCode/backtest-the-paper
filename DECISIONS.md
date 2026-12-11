# Decisions made on your behalf

Each entry: what I chose, and why. Change any of them if you disagree.

## Tooling
1. **Standard-library Python only (no pandas/numpy).** Your machine has Python 3.9.6
   with no pandas, numpy or pytest installed. Zero dependencies means `git clone` and
   run, and every calculation is visible in plain Python. Cost: slower on huge data
   (fine for daily prices of a few assets).
2. **Tests use `unittest`** (built in). Run with `python3 -m unittest discover -s tests`.
   pytest also works if you install it.
3. **Python 3.9 compatible** (the version on your machine).

## Data
4. *(Superseded by #32: three layouts are now read as downloaded.)* **One "long" CSV format**: columns `date,symbol,close` (plus optional `source`).
   One file can hold many symbols; several files can be passed. Use
   dividend-and-split-adjusted closes if you have them; the engine cannot tell.
5. **SYNTHETIC detection**: if any row has `source` = `SYNTHETIC`, or a data file
   name contains `SYNTHETIC`, every output is labelled SYNTHETIC.

## Backtest mechanics
6. **Fill price = close of the next bar.** We only have closing prices, so a signal
   computed at the close of day t is filled at the close of day t+1. This is slightly
   pessimistic versus "next open", but never uses future information.
7. **Trades only happen when the target weights change.** Between changes,
   holdings drift with prices (no daily re-balancing back to equal weight). For a
   single asset this makes no difference. For momentum, if the same assets are
   picked again at a rebalance date, nothing is traded.
8. **MA crossover on several assets** = one equal-sized slot per asset (1/N of the
   portfolio). A slot is in the asset when its fast MA is above its slow MA,
   otherwise in cash. `fast_window: 1` means "price vs moving average".
9. **Momentum** = total return over `lookback_days` trading days, optionally
   skipping the most recent `skip_days`. Hold the `top_n` best, equal weight. With
   `absolute_filter: true`, an asset is held only if its lookback return is above 0
   (otherwise its slot sits in cash). Ties are broken alphabetically by symbol.
10. **Costs** = `commission_bps + slippage_bps`, charged on every unit traded
    (one-way). The benchmark pays the same cost once, when it buys on day one.
11. **Cash earns `cash_rate_annual`** (default 0.0 in the demo). The same rate is used
    as the risk-free rate in the Sharpe ratio, and the rate is printed in every output.
12. **Data before the backtest start may be used to warm up indicators** (that
    information was available at the time). The equity curve starts in cash on the
    first day of the test window.
13. **Calendar-day CAGR**: years = (last date − first date) / 365.25.
    Volatility and Sharpe use daily returns × √252, sample standard deviation.
14. **Turnover** = sum of |change in weight| over every buy and sell, reported in
    total and per year. Selling everything is 100%; switching everything from asset A
    to asset B is 200% (100% sold + 100% bought). Costs are charged on this same amount.
    **Number of trades** = number of (day, asset) pairs where the weight changed.
    Note: when one asset in a multi-asset portfolio changes, the others are reset to
    their target weight, which adds small "top-up"/"trim" trades.
20. **Missing days**: the engine only uses dates on which *every* symbol it needs
    (universe + benchmark) has a price. Gaps are skipped, not filled.
21. **Benchmark** buy-and-hold enters at the close of the first day of the test window.

## Safety against hindsight
15. **Locking**: `strategy.json` must have `confirmation.confirmed_by_user: true`
    before the engine runs (tests and demos use `--allow-unconfirmed`, and say so in
    the output). results.json stores the SHA-256 of strategy.json; `stress` and
    `tables` refuse to run if the file changed since. To change rules after seeing
    results you must start a new folder, and the report must disclose it.
16. *(Extended by #41: market-neutral strategies are judged against zero.)* **The verdict is computed by code** (`engine/verdict.py`) from fixed rules written
    before any paper was tested, so the model cannot talk a result up or down:
    - *could not test*: no backtest ran, or the strategy is unsupported.
    - *held up*: base-case Sharpe beats the benchmark, AND at least 75% of stress
      variations also beat their benchmark's Sharpe.
    - *did not hold up*: base-case Sharpe does not beat the benchmark, OR 25% or fewer
      of variations beat it.
    - *mixed*: everything else.
    "Beats" uses Sharpe ratio (risk-adjusted) rather than raw return because many
    papers claim lower risk, not higher return.
17. **Stress variations** (all logged): costs ×2 and ×5 (and +25 bps flat), each
    numeric parameter at roughly ±25% and ±50% (rounded to valid integers),
    first/second half and thirds of the period, and before/after the paper's
    publication date when the date is known and data covers both sides.

## Skills
18. **Page numbers** are PDF page numbers (page 1 = first page of the file). If the
    printed page number differs, extract-strategy records both, e.g. `"pdf 5 (printed 112)"`.
19. **Numbers in report.md** are pasted from `python3 -m engine tables` output, never
    typed by the model.
22. **Extraction snapshot**: extract-strategy saves `strategy.extracted.json` before you
    fill any gaps, so `evaluation/score_extraction.py` measures the AI's extraction, not
    your choices. When scoring `strategy.json` instead, values with source `assumption`
    count as "unspecified".
23. **Demo results are committed** (`results/demo-*`, SYNTHETIC) so you can see the output
    format without running anything. Delete them if you prefer a clean `results/`.
24. *(Still true; see also #31.)* **Skill tool permissions**: each skill pre-approves only the engine commands it needs
    (`allowed-tools`). File writes still ask for your permission as usual.

## Packaging (claude.ai first, then Claude Code plugin)
25. **One skill on claude.ai, six in Claude Code.** On claude.ai each skill is uploaded
    separately, and each would need its own copy of the engine, so the claude.ai build is
    a single `paper-checker` skill: SKILL.md runs the pipeline and reads `steps/*.md` for
    each step. Claude Code keeps the six separate skills.
26. **Single source, generated targets.** Skills are written once in `skill-src/` and
    rendered by `tools/build_skills.py` into `.claude/skills/` (this repo), `skills/`
    (plugin) and `dist/paper-checker.zip` (claude.ai). The zip is committed so non-coders
    can download it from GitHub; it is built byte-for-byte reproducibly and a test fails if
    it is stale.
27. **claude.ai frontmatter is only `name` and `description`**, with the description at
    most 200 characters: Anthropic's help article states 200, the developer docs 1,024; I
    used the stricter limit.
28. **`paper_checker.py` launcher** runs the engine by full path from any folder (plugin
    cache, claude.ai sandbox). `python3 -m engine` still works inside the repo.
29. **claude.ai sandbox paths are discovered at run time**, because they are not
    documented: the skill finds its own folder, the uploads and a downloadable output
    folder (it suggests `/mnt/user-data/uploads` and `/mnt/user-data/outputs` as likely
    places). Because file persistence between turns is not documented either, the skill
    shows the confirmed `strategy.json` in chat so it can be restored exactly.
30. **Plugin layout**: the repository root is the plugin (`.claude-plugin/plugin.json`,
    skills in `skills/`), and `.claude-plugin/marketplace.json` lists it with
    `"source": "./"`. Marketplace name `paper-checker-marketplace`; its `owner.name` is a
    placeholder you may want to change.
31. **Permissions**: `allowed-tools` patterns match the launcher (`python3
    *paper_checker.py* run *`). Whether Claude Code matches `*` inside a command like this
    is not confirmed in the docs; if it doesn't, you simply get the normal approval prompt.

## Data import
32. **Files are read as downloaded.** The loader recognises three layouts (one file per
    asset, one column per asset, one row per asset per day) by their column names. The
    asset name for a one-asset file comes from the file name, with common endings removed
    (`spy_us_d.csv` → `SPY`), or from `SYMBOL=file`.
33. **Adjusted close is preferred** over close; using an unadjusted column is reported as
    a warning in every result (not for SYNTHETIC files).
34. **Ambiguous dates stop the run.** If no day in the file is above 12, `03/04/2020` could
    be March or April; the engine refuses to guess and asks for `--dates mdy` or `dmy`.
35. **Weekly and monthly data**: frequency comes from the median gap between dates.
    Volatility and Sharpe use 52 or 12 periods per year. Weekly or monthly signal checks on
    coarser data simply happen every bar (a warning says so).
36. **Window units**: windows are stored in the paper's own unit (`window_unit`:
    trading_days, weeks or months) and converted to bars at 1 month = 21 trading days =
    52/12 weeks, 1 week = 5 trading days. Non-whole results are rounded and reported.
    `fast_window: 1` always means "the price itself".
37. **Cash-rate files**: percent per year by default (the usual format for published
    T-bill series); each period earns the rate known at the previous close; a rate above
    50% stops the run as a likely units mistake. A fixed rate and a file can't both be
    set.
38. **Stress tests must use the same inputs**: the engine compares the SHA-256 of every
    price file and of the cash-rate file with those recorded in results.json.

## Publishing
39. **No `version` in plugin.json.** Claude Code only updates an installed plugin when its
    version string changes; without one, installs follow your latest commit. Add a version
    later if you want tagged releases (and bump it every release).
40. **Plugin skill names are namespaced** (`/paper-checker:extract-strategy`), so the
    plugin build of test-paper refers to its steps by those names.

## Short selling, leverage and many stocks
41. **Hurdles, fixed before any paper is tested.** Strategies with market exposure must
    beat buy-and-hold's Sharpe ratio (as before). Market-neutral long-short books
    (cross-sectional long-short, pairs) are judged on whether their return is reliably
    above zero: base case Sharpe > 0 and t-statistic ≥ 2; a stress variation passes with
    Sharpe > 0. This matches how such papers state their claim.
42. **Weights are fractions of capital**, signed. Cash = 1 − net exposure earns the cash
    rate; negative cash (leverage) pays the same rate; short value pays
    `borrow_fee_bps_annual`. Real retail borrowing costs more; the stress test adds
    +100 bps borrow fee and shows a no-leverage variant.
43. **Leverage must be stated.** Strategies that can lever need
    `constraints.max_gross_leverage` (the paper's limit or a recorded assumption);
    strategies that short need `constraints.borrow_fee_bps_annual`. Defaults would hide
    an important choice. Market-neutral books default to 2× gross ($1 long + $1 short).
44. **Total loss stops the strategy** (equity at 0 stays at 0). No intermediate margin
    calls are modelled.
45. **Many-stock panels** use the benchmark's dates (or all dates for an equal-weight
    benchmark). A stock without a price on a decision date is not selected; one that stops
    trading while held is sold at its last price, and the report counts these exits.
46. **Overlapping portfolios** (Jegadeesh-Titman style): K = holding period ÷ rebalance
    spacing cohorts, each weighted 1/K; empty slots sit in cash at the start.
47. **Retail stress variations** (long-only version, no leverage) are logged and shown
    but not counted in the verdict, because they test a different strategy.
48. **Rule-defining parameters are not varied** in the stress test (signal, direction,
    selection method, long/short mode, weighting, overlap); numeric ones are.
49. **Results list at most 5,000 trades** (`trades_total` gives the full count), so
    many-stock results files stay small.

## Optional Yahoo Finance download
50. **Bring-your-own data stays the default.** `fetch-data` is opt-in: the user has to
    agree (the skills ask first, and the command needs `--accept-terms`), because yfinance
    is unofficial and Yahoo's terms allow personal use only.
51. **yfinance is optional**, imported only by `fetch-data`; the engine stays standard-library
    only. Prices are adjusted closes (`auto_adjust=True`), written as `adj_close` with
    `source = YAHOO_FINANCE`, plus a `.source.json` provenance file.
52. **Weekly/monthly bars are re-dated to the end of their period** (Yahoo dates them at the
    start), so a price is never dated before it was known.
53. **Every report names the data source** when it is Yahoo, and repeats the short-history
    and no-delisted-stocks caveats.
54. **Claude app install**: skills now live under Plugins. The README recommends adding the
    repository as a marketplace (updates follow the repo); the zip remains as a fallback via
    "Upload plugin". Incognito chats can't run code, so the skill can't load there.

## Live test (3 December 2026)
55. **Recorded in the Claude app, not as a screen video**: macOS blocks screen recording from
    the app session, so the GIFs are built from screenshots of the chat area only (no
    sidebar, no history). Frames are in `docs/demo/frames/`; walkthrough in
    `docs/WALKTHROUGH.md`.
56. **Leverage cap applies at trade time** (unchanged behaviour, now documented): positions
    drift between trades, so exposure can exceed the cap until the next trade. Modelling
    margin calls was left out to keep the engine simple and transparent.

## Leaner skills (9 December 2026)
57. **Skills never open `results.json` or `stress.json`** (a daily equity curve makes them
    hundreds of KB). `run` and `stress` print a short plain summary, `tables` starts with an
    "In short" sentence, and printed symbol lists stop at 30. Skill text was cut by about a
    third, extraction reads only the relevant part of STRATEGIES.md, and the report is
    shorter, written for someone who has never traded.

## Ready-made portfolios (10 December 2026)
58. **New type `portfolio_spread`** for papers that rank individual stocks when only
    portfolios already sorted on the same signal are available (French deciles). Each leg is
    $1 per $1 of capital, split equally; the target is re-set on every rebalance bar, so the
    drift is traded back (unlike other families, which trade only when the target changes).
    With a short leg it is market neutral: zero hurdle, borrow fee and leverage cap required.
    Covered by hand-computed tests and the scrambled-future look-ahead test.
59. **`tools/french_to_prices.py` can pick a table by title and write each column as its own
    symbol**, so a deciles file becomes ten price indexes. A missing value (-99.99) stops it
    rather than being filled in.


## Results in the README (10 December 2026)
60. **The README results section, `results/summary.xlsx` and `docs/results/*.png` are
    generated** by `tools/summarize.py` from each paper's result files; nothing is typed by
    hand. It fails if a file is missing or a report's verdict disagrees with the engine.
    The README shows a short table first (verdict, growth, Sharpe ratio, worst fall, each
    against buy-and-hold) and folds the full table away; every chart and the section's
    "Data credits" name the data sources.
