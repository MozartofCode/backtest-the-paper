"""OPTIONAL: download daily/weekly/monthly prices from Yahoo Finance with yfinance.

This is the only part of paper-checker that touches the internet, and it runs only when
asked. It needs the third-party `yfinance` package (pip install yfinance); the rest of
the engine stays standard-library only.

Read before using:
- yfinance is unofficial. It is not made or endorsed by Yahoo, and it can stop working
  when Yahoo changes its site.
- Yahoo's terms allow personal use; they don't allow redistribution. Keep downloaded
  files to yourself (data/ is git-ignored).
- History can be short (some indexes start decades after a paper's sample begins), and
  Yahoo has no delisted stocks, so many-stock papers will suffer survivorship bias.

The output is the engine's long layout (date,symbol,adj_close,source) with
source = YAHOO_FINANCE and split/dividend-adjusted closes, plus a small
<file>.source.json describing what was downloaded and when.

Yahoo labels weekly bars with the Monday and monthly bars with the 1st of the month,
although each holds the week's / month's last close. Those dates are moved to the
Friday / last day of the month, so a price is never dated before it was known.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
from typing import Dict, List

SOURCE_TAG = "YAHOO_FINANCE"
NOTICE = (
    "Downloading from Yahoo Finance with yfinance (unofficial, not endorsed by Yahoo). "
    "For personal research only; don't share the downloaded files. History may be shorter "
    "than the paper's sample, and Yahoo has no delisted stocks (survivorship bias). Index "
    "symbols such as ^DJI are price indexes: they include no dividends."
)
INTERVALS = {"daily": "1d", "weekly": "1wk", "monthly": "1mo"}


class FetchError(RuntimeError):
    pass


def _import_yfinance():
    try:
        import yfinance  # noqa: F401
    except ImportError:
        raise FetchError(
            "fetch-data needs the optional 'yfinance' package, which is not installed. "
            "Install it with:  pip install yfinance   (or download prices yourself; see DATA.md)")
    return yfinance


def period_end(d: dt.date, frequency: str) -> dt.date:
    """Date a weekly/monthly bar by the end of its period (see module notes)."""
    if frequency == "monthly":
        nxt = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        return nxt - dt.timedelta(days=1)
    if frequency == "weekly":
        return d + dt.timedelta(days=4 - d.weekday()) if d.weekday() <= 4 else d
    return d


def fetch(symbols: List[str], start: str, end: str, frequency: str = "daily") -> Dict[str, list]:
    """Return {symbol: [(date, adjusted close), ...]} for each symbol that has data."""
    yf = _import_yfinance()
    if frequency not in INTERVALS:
        raise FetchError(f"frequency must be one of {list(INTERVALS)}")
    end_excl = (dt.date.fromisoformat(end) + dt.timedelta(days=1)).isoformat()
    out: Dict[str, list] = {}
    for sym in symbols:
        try:
            df = yf.Ticker(sym).history(start=start, end=end_excl, interval=INTERVALS[frequency],
                                        auto_adjust=True, actions=False)
        except Exception as e:   # network errors, Yahoo changes, rate limits
            raise FetchError(f"{sym}: download failed ({type(e).__name__}: {e})")
        rows = []
        if df is not None and len(df) and "Close" in df:
            for ts, px in zip(df.index, df["Close"]):
                if px is None or px != px or px <= 0:
                    continue
                d = ts.date() if hasattr(ts, "date") else dt.date.fromisoformat(str(ts)[:10])
                rows.append((period_end(d, frequency), float(px)))
        out[sym] = sorted(rows)
    return out


def write(path: str, series: Dict[str, list], meta: dict) -> dict:
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "symbol", "adj_close", "source"])
        for sym in sorted(series):
            for day, px in series[sym]:
                w.writerow([day.isoformat(), sym, f"{px:.6f}", SOURCE_TAG])
    summary = {
        "source": "Yahoo Finance via yfinance (unofficial)",
        "notice": NOTICE,
        "downloaded_at": dt.datetime.now().isoformat(timespec="seconds"),
        **meta,
        "adjusted_for_splits_and_dividends": True,
        "dates": "weekly bars dated Friday, monthly bars dated the last day of the month",
        "symbols": {
            sym: ({"rows": len(rows), "first": rows[0][0].isoformat(), "last": rows[-1][0].isoformat(),
                   **({"note": "price index: no dividends included"} if sym.startswith("^") else {})}
                  if rows else {"rows": 0, "note": "no data returned (check the ticker)"})
            for sym, rows in series.items()
        },
    }
    with open(path + ".source.json", "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    return summary
