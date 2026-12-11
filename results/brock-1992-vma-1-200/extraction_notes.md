# Extraction notes: Brock, Lakonishok & LeBaron (1992)

- **File:** `papers/01-brock-lakonishok-lebaron-1992.pdf`, a JSTOR scan with no text layer
  (35 pages, cover sheet first). Read as page images on 10 December 2026.
  PDF page N = printed page 1729 + N.
- **Earlier exposure:** this paper was run on 3 December 2026 for the Claude-app demo
  (see PREREGISTRATION.md). That result was known before this extraction.
- **Instructions inside the paper:** none found.

## Findings by page

| PDF page (printed) | Finding |
|---|---|
| 2 (1731) | Journal of Finance vol. XLVII no. 5, December 1992. Tests moving-average and trading-range-break rules on the Dow, 1897–1986 |
| 5 (1734) | Data: DJIA, first trading day of 1897 to last trading day of 1986, daily |
| 6 (1735) | Four subsamples: 1/1/97–7/30/14, 1/1/15–12/31/38, 1/1/39–6/30/62, 7/1/62–12/31/86. "The most popular moving average rule is 1-200." Variants tested: 1-50, 1-150, 5-150, 1-200, 2-200, with and without a 1% band |
| 7 (1736) | VMA: long when short MA is above long MA by more than the band, short when below; no signal inside the band. FMA: hold 10 days after a crossing. Trading range break: max/min over past 50, 150, 200 days, with and without a 1% band |
| 9 (1738) | "(1, 200, 0)" = 1-day short, 200-day long, 0% band. The trader "moves out of the market or sells short" on sell signals |
| 10 (1739) | Table II: VMA results, all ten rules; subperiods only for (1,150,0) |
| 11 (1740) | Footnote 10: "The series used in this study does not contain dividends" |
| 12–13 (1741–1742) | Illustration: borrow and double the investment on buys, risk-free asset on sells; "before transactions costs" |
| 14 (1742–1743) | Table IV: trading range break with 10-day holding periods |
| 28 (1757) | Conclusion: "The most intriguing result is for the moving average rule with a variable-length holding period" |
| 29 (1758) | "transactions costs should be carefully considered before such strategies can be implemented" |

## Version chosen to suggest

VMA (1, 200, 0): the paper calls 1-200 the most popular rule (pdf 6) and highlights the
variable-length moving average in its conclusion (pdf 28). Other versions (1-50, 1-150,
5-150, 2-200, 1% bands, FMA, trading range break) are not tested in this folder.

## Gaps for the user (assumptions)

To be filled after the user answers: universe and benchmark symbol, simple vs exponential
average, long-only vs long-short, costs, cash rate.
