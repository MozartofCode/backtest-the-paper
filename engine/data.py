"""Load daily closing prices from CSV files you supply.

CSV format ("long" format, one row per symbol per day):

    date,symbol,close[,source]
    2020-01-02,SPY,324.87
    2020-01-02,TLT,136.10

* date   - YYYY-MM-DD, a trading day.
* symbol - ticker or any label; must match the names used in strategy.json.
* close  - closing price, ideally adjusted for splits and dividends. Must be > 0.
* source - optional. If any row says SYNTHETIC, all outputs are labelled SYNTHETIC.

Any other columns are ignored. Rows may be in any order. Several files may be given.
This module never downloads anything.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import os
from dataclasses import dataclass, field
from typing import Dict, List

REQUIRED_COLUMNS = ("date", "symbol", "close")


class DataError(ValueError):
    pass


@dataclass
class PriceData:
    dates: List[dt.date]                       # sorted union of all dates
    closes: Dict[str, Dict[dt.date, float]]    # symbol -> date -> close
    synthetic: bool = False
    files: List[dict] = field(default_factory=list)

    def symbols(self) -> List[str]:
        return sorted(self.closes)

    def coverage(self, symbol: str) -> dict:
        if symbol not in self.closes:
            return {"symbol": symbol, "available": False}
        ds = sorted(self.closes[symbol])
        return {"symbol": symbol, "available": True, "first": ds[0].isoformat(),
                "last": ds[-1].isoformat(), "rows": len(ds)}


def parse_date(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(text.strip())
    except ValueError:
        raise DataError(f"bad date {text!r}: use YYYY-MM-DD")


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_prices(paths: List[str]) -> PriceData:
    closes: Dict[str, Dict[dt.date, float]] = {}
    synthetic = False
    files = []
    for path in paths:
        if "SYNTHETIC" in os.path.basename(path).upper():
            synthetic = True
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            cols = [c.strip().lower() for c in (reader.fieldnames or [])]
            missing = [c for c in REQUIRED_COLUMNS if c not in cols]
            if missing:
                raise DataError(f"{path}: missing column(s) {missing}; need {list(REQUIRED_COLUMNS)}")
            reader.fieldnames = cols
            n = 0
            for lineno, row in enumerate(reader, start=2):
                d = parse_date(row["date"])
                sym = row["symbol"].strip()
                try:
                    px = float(row["close"])
                except (TypeError, ValueError):
                    raise DataError(f"{path}:{lineno}: close {row['close']!r} is not a number")
                if not px > 0:
                    raise DataError(f"{path}:{lineno}: close must be > 0, got {px}")
                if (row.get("source") or "").strip().upper() == "SYNTHETIC":
                    synthetic = True
                series = closes.setdefault(sym, {})
                if d in series and series[d] != px:
                    raise DataError(f"{path}:{lineno}: duplicate {sym} {d} with different close")
                series[d] = px
                n += 1
        files.append({"path": path, "sha256": _sha256(path), "rows": n})
    if not closes:
        raise DataError("no price rows found")
    dates = sorted({d for s in closes.values() for d in s})
    return PriceData(dates=dates, closes=closes, synthetic=synthetic, files=files)
