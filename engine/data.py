"""Load daily, weekly or monthly closing prices from CSV files you supply.

Three layouts are recognised automatically (see DATA.md):

1. Long:   date,symbol,close            one row per symbol per day (many symbols per file)
2. Single: Date,Open,High,Low,Close,Adj Close,Volume (or just Date,Close)
           one file per asset; the symbol is the file name (SPY.csv -> SPY), or give
           it explicitly as SYMBOL=path
3. Wide:   Date,SPY,TLT,...              one price column per asset

Price column preference: adjusted close (adj close / adjusted close) over close
(close, close/last, price, last). Using an unadjusted close is reported as a warning.

Dates: YYYY-MM-DD (time part ignored), YYYYMMDD, D/M/Y or M/D/Y with / . or -,
"Jan 2, 2020", "02-Jan-2020", "2 Jan 2020". If a file's slash dates could be read
either way (no day above 12), loading stops unless `date_order` ("mdy" or "dmy") is given.

Numbers may carry $ signs, thousands separators, or a decimal comma (with ; separator).
Empty, "null", "nan", "-", "n/a" prices are skipped and counted.

A source column saying SYNTHETIC, or SYNTHETIC in the file name, labels all outputs.
This module never downloads anything.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import os
import re
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

REQUIRED_COLUMNS = ("date", "symbol", "close")  # the long layout, kept for reference

DATE_KEYS = ("date", "datetime", "time", "timestamp", "observationdate", "day")
SYMBOL_KEYS = ("symbol", "ticker", "asset", "name", "code")
ADJ_KEYS = ("adjclose", "adjustedclose", "adjclosingprice", "adjustedclosingprice", "adjprice")
CLOSE_KEYS = ("close", "closelast", "closingprice", "price", "last", "value")
OHLCV_KEYS = ("open", "high", "low", "volume", "change", "changepct", "vol", "dividends",
              "stocksplits", "openint", "openinterest")
MCAP_KEYS = ("marketcap", "mktcap", "marketcapitalization", "marketvalue", "mcap", "me")
OTHER_IGNORED = ("source", "currency", "unadjclose") + MCAP_KEYS
MISSING = {"", "null", "nan", "na", "n/a", "-", "--", "none", "#n/a"}
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


class DataError(ValueError):
    pass


@dataclass
class PriceData:
    dates: List[dt.date]                       # sorted union of all dates
    closes: Dict[str, Dict[dt.date, float]]    # symbol -> date -> close
    synthetic: bool = False
    files: List[dict] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    caps: Dict[str, Dict[dt.date, float]] = field(default_factory=dict)  # optional market caps

    def symbols(self) -> List[str]:
        return sorted(self.closes)

    def coverage(self, symbol: str) -> dict:
        if symbol not in self.closes:
            return {"symbol": symbol, "available": False}
        ds = sorted(self.closes[symbol])
        return {"symbol": symbol, "available": True, "first": ds[0].isoformat(),
                "last": ds[-1].isoformat(), "rows": len(ds), "frequency": detect_frequency(ds)}


# ---------------------------------------------------------------- helpers

def norm_key(text: str) -> str:
    """'Adj Close**' -> 'adjclose', 'Close/Last' -> 'closelast'."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def detect_frequency(dates: List[dt.date]) -> str:
    """daily / weekly / monthly from the median gap between dates."""
    if len(dates) < 3:
        return "daily"
    gaps = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
    med = statistics.median(gaps)
    if med <= 4:
        return "daily"
    if med <= 10:
        return "weekly"
    if med <= 45:
        return "monthly"
    raise DataError(f"prices are about {med:.0f} days apart; only daily, weekly or monthly "
                    "data is supported")


def parse_date(text: str, order: Optional[str] = None) -> dt.date:
    """Parse one date. order: None (only unambiguous forms), 'mdy' or 'dmy'."""
    s = text.strip().strip('"').strip()
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)            # ISO, time part ignored
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"^(\d{4})[/.](\d{1,2})[/.](\d{1,2})$", s)     # 2020/01/02
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if re.match(r"^\d{8}$", s):                                 # 20200102
        return dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})$", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000 if y < 50 else 1900
        if order is None:
            if a > 12:
                order = "dmy"
            elif b > 12:
                order = "mdy"
            else:
                raise DataError(f"ambiguous date {text!r}")
        mo, d = (a, b) if order == "mdy" else (b, a)
        return dt.date(y, mo, d)
    m = re.match(r"^([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})$", s)   # Jan 2, 2020
    if m and m.group(1).lower() in MONTHS:
        return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
    m = re.match(r"^(\d{1,2})[ \-]([A-Za-z]{3})[a-z]*[ \-](\d{2,4})$", s)  # 02-Jan-2020
    if m and m.group(2).lower() in MONTHS:
        y = int(m.group(3))
        if y < 100:
            y += 2000 if y < 50 else 1900
        return dt.date(y, MONTHS[m.group(2).lower()], int(m.group(1)))
    raise DataError(f"cannot read date {text!r}")


def detect_date_order(samples: List[str]) -> Optional[str]:
    """For slash/dot/dash D-M-Y style dates: 'mdy', 'dmy', or None if not that style.
    Raises if the file is ambiguous."""
    pat = re.compile(r"^\s*\"?(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})\"?\s*$")
    firsts, seconds, styled = [], [], False
    for s in samples:
        m = pat.match(s)
        if m:
            styled = True
            firsts.append(int(m.group(1)))
            seconds.append(int(m.group(2)))
    if not styled:
        return None
    if any(x > 12 for x in firsts) and any(x > 12 for x in seconds):
        raise DataError("dates mix day-first and month-first forms")
    if any(x > 12 for x in firsts):
        return "dmy"
    if any(x > 12 for x in seconds):
        return "mdy"
    return "ambiguous"


def parse_number(text: str, decimal_comma: bool) -> Optional[float]:
    s = (text or "").strip().strip('"').strip()
    if s.lower() in MISSING:
        return None
    s = re.sub(r"[$€£¥\s]", "", s)
    if decimal_comma:
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        raise DataError(f"{text!r} is not a number")


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def split_spec(spec: str) -> Tuple[Optional[str], str]:
    """'SPY=data/spy.csv' -> ('SPY', 'data/spy.csv'); 'data/spy.csv' -> (None, ...)."""
    if "=" in spec and not os.path.exists(spec):
        sym, path = spec.split("=", 1)
        if sym and re.match(r"^[A-Za-z0-9.^_\-]+$", sym):
            return sym, path
    return None, spec


def symbol_from_filename(path: str) -> str:
    stem = os.path.splitext(os.path.basename(path))[0]
    stem = re.sub(r"(?i)^synthetic[_\-]?", "", stem) or stem
    stem = re.sub(r"(?i)([_.\-](us|uk|de|d|daily|weekly|monthly|prices?|history|historical|data))+$",
                  "", stem) or stem
    return stem.upper()


# ---------------------------------------------------------------- reading one file

def _read_rows(path: str):
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise DataError(f"{path}: file is empty")
    head = lines[0]
    delim = max([",", ";", "\t"], key=head.count)
    if head.count(delim) == 0:
        raise DataError(f"{path}: could not find columns (expected a comma-separated file)")
    rows = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim))
    return rows[0], rows[1:], delim


def load_file(spec: str, date_order: Optional[str] = None):
    """Returns (prices, info, synthetic, caps)."""
    explicit_symbol, path = split_spec(spec)
    header, body, delim = _read_rows(path)
    keys = [norm_key(h) for h in header]

    def find(cands):
        for c in cands:
            if c in keys:
                return keys.index(c)
        return None

    di = find(DATE_KEYS)
    if di is None:
        raise DataError(f"{path}: no date column found (looked for: Date). Columns: {header}")
    si = find(SYMBOL_KEYS)
    ai = find(ADJ_KEYS)
    ci = find(CLOSE_KEYS)
    pi = ai if ai is not None else ci
    synthetic = "SYNTHETIC" in os.path.basename(path).upper()
    src_i = find(("source",))
    mi = find(MCAP_KEYS)
    sources = set()
    caps_out: Dict[str, Dict[dt.date, float]] = {}

    if si is not None and pi is not None:
        layout = "long"
    elif pi is not None:
        layout = "single"
    else:
        layout = "wide"
    price_cols: Dict[int, str] = {}
    if layout == "wide":
        for i, k in enumerate(keys):
            if i == di or k in OHLCV_KEYS or k in OTHER_IGNORED or not header[i].strip():
                continue
            price_cols[i] = header[i].strip()
        if not price_cols:
            raise DataError(f"{path}: no price column found (looked for Adj Close, Close, Price, "
                            f"or one column per symbol). Columns: {header}")
        if explicit_symbol:
            raise DataError(f"{path}: SYMBOL=path only works for one-asset files")

    samples = [r[di] for r in body if len(r) > di][:5000]
    order = date_order
    if order is None:
        detected = detect_date_order(samples)
        if detected == "ambiguous":
            raise DataError(
                f"{path}: dates like {samples[0]!r} could be month/day or day/month. "
                "Say which: --dates mdy (US, month first) or --dates dmy (day first).")
        order = detected

    nums = [r[pi] for r in body[:200] if pi is not None and len(r) > pi]
    decimal_comma = delim == ";" and any(x.rfind(",") > x.rfind(".") for x in nums)

    out: Dict[str, Dict[dt.date, float]] = {}
    skipped = 0
    n = 0
    for lineno, row in enumerate(body, start=2):
        if len(row) <= di or not row[di].strip():
            skipped += 1
            continue
        try:
            d = parse_date(row[di], order)
        except DataError as e:
            raise DataError(f"{path}:{lineno}: {e}")
        except ValueError:
            raise DataError(f"{path}:{lineno}: impossible date {row[di]!r}")
        if src_i is not None and len(row) > src_i:
            tag = row[src_i].strip().upper()
            if tag == "SYNTHETIC":
                synthetic = True
            elif tag:
                sources.add(tag)
        if layout == "wide":
            cells = [(price_cols[i], row[i] if len(row) > i else "") for i in price_cols]
        else:
            if layout == "long":
                sym = row[si].strip()
            else:
                sym = explicit_symbol or symbol_from_filename(path)
            cells = [(sym, row[pi] if len(row) > pi else "")]
        for sym, cell in cells:
            try:
                px = parse_number(cell, decimal_comma)
            except DataError as e:
                raise DataError(f"{path}:{lineno}: {e}")
            if px is None:
                skipped += 1
                continue
            if not px > 0:
                raise DataError(f"{path}:{lineno}: price must be above 0, got {px}")
            if mi is not None and layout != "wide" and len(row) > mi:
                try:
                    cap = parse_number(row[mi], decimal_comma)
                except DataError:
                    cap = None
                if cap is not None and cap > 0:
                    caps_out.setdefault(sym, {})[d] = cap
            series = out.setdefault(sym, {})
            if d in series and series[d] != px:
                raise DataError(f"{path}:{lineno}: two different prices for {sym} on {d}")
            series[d] = px
            n += 1
    if not out:
        raise DataError(f"{path}: no usable price rows")

    price_column = header[pi].strip() if pi is not None else "one column per symbol"
    info = {
        "path": path,
        "sha256": _sha256(path),
        "layout": layout,
        "symbols": sorted(out),
        "price_column": price_column,
        "adjusted": True if ai is not None else (False if pi is not None else None),
        "date_order": order or "iso/unambiguous",
        "rows": n,
        "skipped_empty_values": skipped,
        "frequency": detect_frequency(sorted({d for s in out.values() for d in s})),
        "market_cap_column": header[mi].strip() if mi is not None and caps_out else None,
        "source_tags": sorted(sources),
    }
    return out, info, synthetic, caps_out


def load_prices(paths: List[str], date_order: Optional[str] = None) -> PriceData:
    closes: Dict[str, Dict[dt.date, float]] = {}
    synthetic = False
    files, warnings = [], []
    caps: Dict[str, Dict[dt.date, float]] = {}
    for spec in paths:
        series, info, syn, file_caps = load_file(spec, date_order)
        for sym, c in file_caps.items():
            caps.setdefault(sym, {}).update(c)
        synthetic = synthetic or syn
        for sym, s in series.items():
            if sym in closes:
                clash = [d for d in s if d in closes[sym] and closes[sym][d] != s[d]]
                if clash:
                    raise DataError(f"{info['path']}: {sym} on {clash[0]} differs from an earlier file")
                closes[sym].update(s)
            else:
                closes[sym] = dict(s)
        if "YAHOO_FINANCE" in info.get("source_tags", []):
            warnings.append(f"{info['path']}: downloaded from Yahoo Finance with yfinance (unofficial; "
                            "personal use only). Yahoo history can be shorter than a paper's sample, "
                            "and Yahoo has no delisted stocks (survivorship bias)"
                            + ("; index symbols (" + ", ".join(s for s in info["symbols"] if s.startswith("^"))
                               + ") are price indexes with no dividends, which flatters timing rules "
                               "against buy-and-hold" if any(s.startswith("^") for s in info["symbols"]) else ""))
        if syn:
            pass  # generated data: adjustment does not apply
        elif info["adjusted"] is False:
            warnings.append(f"{info['path']}: used the '{info['price_column']}' column, which may not "
                            "be adjusted for dividends and splits; returns can be understated or "
                            "jump at splits")
        elif info["adjusted"] is None:
            warnings.append(f"{info['path']}: one column per symbol; cannot tell whether prices are "
                            "adjusted for dividends and splits")
        files.append(info)
    if not closes:
        raise DataError("no price rows found")
    dates = sorted({d for s in closes.values() for d in s})
    return PriceData(dates=dates, closes=closes, synthetic=synthetic, files=files, warnings=warnings,
                     caps=caps)


# ---------------------------------------------------------------- cash rates

@dataclass
class RateSeries:
    """Annual cash rates (decimal, 0.05 = 5%) by date; looked up 'as of' a date."""
    dates: List[dt.date]
    rates: List[float]
    info: dict

    def as_of(self, d: dt.date) -> float:
        import bisect
        i = bisect.bisect_right(self.dates, d) - 1
        if i < 0:
            raise DataError(f"cash-rate file starts {self.dates[0]}, after {d}")
        return self.rates[i]


def load_rates(path: str, decimal: bool = False, date_order: Optional[str] = None) -> RateSeries:
    """CSV with a date column and one rate column, e.g. a FRED download
    (observation_date,TB3MS). Values are percent per year unless decimal=True."""
    header, body, delim = _read_rows(path)
    keys = [norm_key(h) for h in header]
    di = next((keys.index(k) for k in DATE_KEYS if k in keys), None)
    if di is None:
        raise DataError(f"{path}: no date column found. Columns: {header}")
    vcols = [i for i in range(len(keys)) if i != di]
    if len(vcols) != 1:
        raise DataError(f"{path}: expected exactly one rate column besides the date; found {header}")
    vi = vcols[0]
    order = date_order or detect_date_order([r[di] for r in body if len(r) > di])
    if order == "ambiguous":
        raise DataError(f"{path}: ambiguous dates; say --dates mdy or --dates dmy")
    pts = {}
    for lineno, row in enumerate(body, start=2):
        if len(row) <= max(di, vi):
            continue
        v = parse_number(row[vi], delim == ";" and "," in row[vi] and "." not in row[vi])
        if v is None:
            continue
        pts[parse_date(row[di], order)] = v if decimal else v / 100.0
    if not pts:
        raise DataError(f"{path}: no rates found")
    ds = sorted(pts)
    rs = [pts[d] for d in ds]
    if any(abs(r) > 0.5 for r in rs):
        raise DataError(f"{path}: a rate above 50% per year; if the file is already in decimals "
                        "(0.05 = 5%) use --cash-rate-decimal")
    info = {"path": path, "sha256": _sha256(path), "column": header[vi].strip(),
            "units": "decimal" if decimal else "percent", "first": ds[0].isoformat(),
            "last": ds[-1].isoformat(), "points": len(ds)}
    return RateSeries(dates=ds, rates=rs, info=info)
