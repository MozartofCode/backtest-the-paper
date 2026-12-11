# Extraction notes: Moreira & Muir (2017)

- **File:** `papers/04-moreira-muir-2017.pdf`, the published version from the author's site
  (34 pages, text layer). Read on 10 December 2026. PDF page = printed page.
- **Instructions inside the paper:** none found.
- Quotes were checked against the PDF text by script.

## Findings by page

| Page | Finding |
|---|---|
| 1 | Scale monthly returns by the inverse of the previous month's realized variance. Factors: market, value, momentum, profitability, ROE, investment, BAB, currency carry |
| 2 | Market: alpha 4.9%, "an overall 25% increase in the buy-and-hold Sharpe ratio" |
| 5 | Data: daily and monthly factors from Kenneth French's website |
| 6 | Equation (1): managed return = c / variance × excess return. c chosen so the managed portfolio has buy-and-hold's standard deviation; footnote 6: c doesn't affect the Sharpe ratio. Equation (2): realized variance from 22 daily returns |
| 8 | Managed market "would have been easily available to the average investor in real time"; $1 in 1926 grows to about $20,000 vs about $4,000 for buy-and-hold |
| 9 | Table I: sample 1926 to 2015 for Mkt |
| 13 | Volatility varied less in 1956–1986, with lower alphas then |
| 15 | Table IV: costs of 1, 10, 14 bps; break-even 56 bps for the baseline; capped versions at 1x and 1.5x |
| 15–16 | Table V: baseline weight percentiles P50 0.93, P75 1.59, P90 2.64, P99 6.39 |

## Version chosen to suggest

The volatility-managed **market** portfolio, inverse realized variance, monthly. The paper
singles it out as the one an ordinary investor could follow (pdf 8). Other factors and
the realized-volatility and expected-variance versions are not tested.

## Data

Kenneth French daily `Mkt-RF` + `RF` → total market index `FF_MKT` (1926-07-01 to
2026-10-30), and `RF` → annual cash-rate file, both by `tools/french_to_prices.py`
(format change only). This is the same data source the paper used.

## Gaps for the user

Universe and benchmark symbol, the volatility target (replaces the full-sample c), the
leverage cap, costs, cash rate.
