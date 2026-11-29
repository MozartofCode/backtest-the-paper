# Price data for paper-checker

You supply the prices. paper-checker never downloads anything.

## The format

A CSV file (a spreadsheet saved as "CSV"), one row per asset per day, with these columns:

```
date,symbol,close
2020-01-02,AAA,100.00
2020-01-02,BBB,50.00
2020-01-03,AAA,101.25
2020-01-03,BBB,49.80
```

(The numbers above are made up, only to show the layout.)

| Column | Meaning |
|---|---|
| `date` | Trading day, written `YYYY-MM-DD` (e.g. `2020-01-02`) |
| `symbol` | A name for the asset, e.g. a ticker. It must match the symbols in `strategy.json` |
| `close` | That day's closing price, above 0. Use prices **adjusted for splits and dividends** ("adjusted close") if you can; otherwise returns are wrong around splits and dividends are missed |
| `source` | Optional. `SYNTHETIC` marks generated test data |

- Several assets can go in one file, or you can upload several files.
- Rows can be in any order; extra columns are ignored.
- The engine only uses days on which every asset it needs has a price.
- Include at least a year of history *before* the period you want to test, so that moving
  averages and lookback windows have data to start from.
- Check the terms of wherever you get data from. Many sites allow personal downloads but
  not redistribution, so don't share the files.

## Checking a file

```
python3 paper_checker.py check-data --strategy <strategy.json> --data <file.csv>
```

It lists each asset's first and last date and any problems, such as an asset missing or
the data not covering the paper's period.
