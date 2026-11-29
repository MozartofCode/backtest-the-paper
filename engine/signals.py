"""Turn prices into target portfolio weights.

Every function here receives the price history *up to and including* day i and
nothing later. The backtester fills the resulting orders on the next bar.
"""
from __future__ import annotations

import datetime as dt
from typing import Dict, List, Optional, Sequence


def signal_days(dates: Sequence[dt.date], rebalance: str) -> List[bool]:
    """True on days when the strategy checks its signal.

    daily   - every trading day
    weekly  - last trading day of each calendar week (Mon-Sun)
    monthly - last trading day of each calendar month
    "Last trading day" is known from the exchange calendar in advance; we read it
    from the next date in the file. The final date in the file is never a weekly or
    monthly signal day (an order there could never be filled anyway).
    """
    n = len(dates)
    if rebalance == "daily":
        return [True] * n
    out = []
    for i, d in enumerate(dates):
        if i == n - 1:
            out.append(False)
            continue
        nxt = dates[i + 1]
        if rebalance == "weekly":
            out.append(d.isocalendar()[:2] != nxt.isocalendar()[:2])
        elif rebalance == "monthly":
            out.append((d.year, d.month) != (nxt.year, nxt.month))
        else:
            raise ValueError(f"unknown rebalance {rebalance!r}")
    return out


def simple_ma(closes: Sequence[float], window: int) -> List[Optional[float]]:
    """Simple moving average; None until `window` prices exist."""
    out: List[Optional[float]] = [None] * len(closes)
    running = 0.0
    for i, c in enumerate(closes):
        running += c
        if i >= window:
            running -= closes[i - window]
        if i >= window - 1:
            out[i] = running / window
    return out


def exponential_ma(closes: Sequence[float], window: int) -> List[Optional[float]]:
    """EMA with alpha = 2/(window+1), started from the simple average of the first
    `window` prices; None before that."""
    out: List[Optional[float]] = [None] * len(closes)
    if len(closes) < window:
        return out
    alpha = 2.0 / (window + 1)
    ema = sum(closes[:window]) / window
    out[window - 1] = ema
    for i in range(window, len(closes)):
        ema = alpha * closes[i] + (1 - alpha) * ema
        out[i] = ema
    return out


def ma_crossover_targets(closes: Dict[str, List[float]], universe: List[str],
                         fast: int, slow: int, ma_type: str) -> List[Optional[Dict[str, float]]]:
    """Target weights for each day. Each symbol has a 1/N slot; the slot is in the
    symbol when fast MA > slow MA on that day's close, otherwise in cash.
    A moving average on day i only uses closes 0..i, so this is free of look-ahead."""
    ma = simple_ma if ma_type == "simple" else exponential_ma
    n_days = len(next(iter(closes.values())))
    slot = 1.0 / len(universe)
    fast_ma = {s: ma(closes[s], fast) for s in universe}
    slow_ma = {s: ma(closes[s], slow) for s in universe}
    targets: List[Optional[Dict[str, float]]] = []
    for i in range(n_days):
        t: Dict[str, float] = {}
        for s in universe:
            f, sl = fast_ma[s][i], slow_ma[s][i]
            if f is not None and sl is not None and f > sl:
                t[s] = slot
        targets.append(t)
    return targets


def momentum_targets(closes: Dict[str, List[float]], universe: List[str], lookback: int,
                     skip: int, top_n: int, absolute_filter: bool) -> List[Optional[Dict[str, float]]]:
    """Target weights for each day: hold the top_n symbols by return from day
    i-skip-lookback to day i-skip, equal weight 1/top_n each. With absolute_filter,
    only symbols whose return is > 0 are held (the rest of the slots stay in cash).
    Ties are broken alphabetically. Uses closes 0..i only."""
    n_days = len(next(iter(closes.values())))
    slot = 1.0 / top_n
    targets: List[Optional[Dict[str, float]]] = []
    for i in range(n_days):
        end = i - skip
        start = end - lookback
        if start < 0:
            targets.append({})
            continue
        rets = [(closes[s][end] / closes[s][start] - 1.0, s) for s in universe]
        rets.sort(key=lambda x: (-x[0], x[1]))
        chosen = rets[:top_n]
        if absolute_filter:
            chosen = [x for x in chosen if x[0] > 0]
        targets.append({s: slot for _, s in chosen})
    return targets
