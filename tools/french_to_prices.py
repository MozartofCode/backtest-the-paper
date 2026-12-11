"""Turn a Kenneth French Data Library returns file into files the engine reads.

The library publishes returns in percent, not prices. This script only changes the format:
- a price index: growth of $1 from the first row, compounding the chosen columns'
  summed return (e.g. Mkt-RF + RF = the total market return);
- optionally, a cash-rate file: the RF column, converted from percent per period to
  percent per year by compounding ((1 + rf)^periods_per_year - 1), which the engine turns
  back into exactly the same per-period rate.

No values are invented: every output row comes from one input row.

    python3 tools/french_to_prices.py data/french/F-F_Research_Data_Factors_daily.csv \
        --columns Mkt-RF,RF --symbol FF_MKT --out data/french/derived/ff_mkt_daily.csv \
        --rf-out data/french/derived/ff_rf_daily.csv
"""
from __future__ import annotations

import argparse
import csv
import os
import sys


def read_first_table(path: str):
    """Rows of the first table: a header row starting with ',' then YYYYMMDD or YYYYMM rows."""
    header, rows = None, []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            cells = [c.strip() for c in row]
            if header is None:
                if len(cells) > 1 and cells[0] == "" and any(cells[1:]):
                    header = cells
                continue
            if not cells or not cells[0].isdigit():
                if rows:
                    break  # end of the first table (annual tables follow in monthly files)
                continue
            rows.append(cells)
    if header is None or not rows:
        raise SystemExit(f"no table found in {path}")
    return header, rows


def iso(d: str) -> str:
    if len(d) == 8:
        return f"{d[:4]}-{d[4:6]}-{d[6:]}"
    if len(d) == 6:  # monthly: date at month end
        import calendar
        y, m = int(d[:4]), int(d[4:])
        return f"{y:04d}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"
    raise SystemExit(f"unexpected date {d!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("--columns", required=True, help="comma-separated columns summed into the return")
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rf-out", help="also write the RF column as an annual cash-rate file")
    a = ap.parse_args(argv)

    header, rows = read_first_table(a.src)
    try:
        idx = [header.index(c) for c in a.columns.split(",")]
        rf_i = header.index("RF") if a.rf_out else None
    except ValueError as e:
        raise SystemExit(f"column not found: {e}; columns are {header[1:]}")
    ppy = 252 if len(rows[0][0]) == 8 else 12

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    level = 1.0
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "symbol", "adj_close", "source"])  # a total-return index: already includes dividends
        for r in rows:
            level *= 1.0 + sum(float(r[i]) for i in idx) / 100.0
            w.writerow([iso(r[0]), a.symbol, f"{level:.10g}", "KEN_FRENCH_DATA_LIBRARY"])
    if a.rf_out:
        with open(a.rf_out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "rf_annual_percent"])
            for r in rows:
                w.writerow([iso(r[0]), f"{((1 + float(r[rf_i]) / 100) ** ppy - 1) * 100:.8g}"])
    print(f"wrote {a.out} ({len(rows)} rows, {iso(rows[0][0])} to {iso(rows[-1][0])})"
          + (f" and {a.rf_out}" if a.rf_out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
