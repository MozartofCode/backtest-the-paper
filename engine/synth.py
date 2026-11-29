"""Generate SYNTHETIC daily prices for tests and demos (random walk, fixed seed).

Every row carries source=SYNTHETIC so every downstream output is labelled.
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import random
from typing import Dict, List, Sequence


def business_days(start: dt.date, end: dt.date) -> List[dt.date]:
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += dt.timedelta(days=1)
    return days


def generate(symbols: Sequence[str], start: dt.date, end: dt.date, seed: int = 42,
             annual_drift: float = 0.06, annual_vol: float = 0.18) -> Dict[str, List[tuple]]:
    rng = random.Random(seed)
    days = business_days(start, end)
    out: Dict[str, List[tuple]] = {}
    for k, sym in enumerate(symbols):
        # give each symbol a slightly different character
        mu = annual_drift + max(-0.05, min(0.05, 0.02 * (k - (len(symbols) - 1) / 2)))
        sigma = annual_vol * (0.7 + 0.3 * k / max(1, len(symbols) - 1))
        dmu, dsig = mu / 252 - 0.5 * (sigma ** 2) / 252, sigma / math.sqrt(252)
        px = 100.0
        rows = []
        for d in days:
            rows.append((d, round(max(px, 0.0001), 4)))
            px *= math.exp(dmu + dsig * rng.gauss(0.0, 1.0))
        out[sym] = rows
    return out


def write_csv(path: str, series: Dict[str, List[tuple]]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "symbol", "close", "source"])
        for sym, rows in series.items():
            for d, px in rows:
                w.writerow([d.isoformat(), sym, px, "SYNTHETIC"])
