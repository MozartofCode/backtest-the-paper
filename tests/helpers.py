"""Shared helpers for tests. All price data here is SYNTHETIC."""
from __future__ import annotations

import copy
import csv
import datetime as dt
import json
import os

from engine.data import load_prices
from engine.strategy import Strategy
from engine.synth import business_days

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def p(v):
    return {"value": v, "source": "assumption", "note": "test fixture"}


def make_doc(stype="ma_crossover", universe=("X",), benchmark="X", params=None,
             rebalance="daily", start="2020-01-01", end="2030-12-31", commission=0, slippage=0,
             cash=0.0, publication_date="unspecified", confirmed=True, constraints=None,
             window_unit=None) -> dict:
    if params is None:
        params = ({"fast_window": 1, "slow_window": 2, "ma_type": "simple"} if stype == "ma_crossover"
                  else {"lookback_days": 2, "skip_days": 0, "top_n": 1, "absolute_filter": False})
    doc = {
        "schema_version": "1.0",
        "name": "test-fixture",
        "paper": {"title": "TEST FIXTURE", "authors": [], "publication_date": publication_date,
                  "source_file": "none"},
        "strategy_type": p(stype),
        "universe": p(universe if isinstance(universe, str) else list(universe)),
        "benchmark": p(benchmark),
        "parameters": {k: p(v) for k, v in params.items()},
        "rebalance": p(rebalance),
        "period": {"start": p(start), "end": p(end)},
        "costs": {"commission_bps": p(commission), "slippage_bps": p(slippage)},
        "cash_rate_annual": p(cash),
        "requirements": {"shorting": p(False), "leverage": p(1),
                         "min_capital": {"value": "unspecified", "source": "paper_silent"},
                         "trading_frequency": p("daily")},
        "rules": [{"id": "R1", "plain_english": "test", "page": "n/a"}],
        "unsupported_features": [],
        "confirmation": {"confirmed_by_user": confirmed, "confirmed_at": None},
    }
    if constraints:
        doc["constraints"] = {k: p(v) for k, v in constraints.items()}
    if window_unit:
        doc["window_unit"] = p(window_unit)
    return doc


def strategy_from(doc) -> Strategy:
    return Strategy(doc=copy.deepcopy(doc), path=None, sha256="test")


def write_csv(path, prices: dict, start=dt.date(2020, 1, 6)):
    """prices: {symbol: [close, close, ...]} on consecutive business days."""
    n = max(len(v) for v in prices.values())
    days = business_days(start, start + dt.timedelta(days=n * 2 + 10))[:n]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "symbol", "close", "source"])
        for sym, closes in prices.items():
            for d, c in zip(days, closes):
                w.writerow([d.isoformat(), sym, c, "SYNTHETIC"])
    return days


def load(path):
    return load_prices([path])


def write_json(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
