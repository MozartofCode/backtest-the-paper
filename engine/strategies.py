"""Target-weight generators for every strategy family (see STRATEGIES.md).

Each generator returns, for every bar i, the target weights decided at the close of
bar i using prices up to and including bar i only (or None for "no new decision").
Weights are fractions of capital: +0.5 = long 50%, -0.5 = short 50%.
The backtester fills them on the next bar.
"""
from __future__ import annotations

import math
import operator
from dataclasses import dataclass
from typing import Dict, List, Optional

from .signals import exponential_ma, momentum_targets, signal_days, simple_ma

NAN = float("nan")


def isnan(x) -> bool:
    return x != x


@dataclass
class Context:
    dates: list
    raw: Dict[str, list]        # prices, NaN where the symbol has no price that bar
    universe: List[str]
    bench_ret: List[float]      # benchmark return per bar (NaN at bar 0)
    params: dict                # windows already converted to bars
    is_signal: List[bool]
    ppy: int                    # bars per year
    frequency: str
    bars_per_month: float
    max_gross: float
    caps: Optional[Dict[str, dict]] = None   # symbol -> date -> market cap


def cap_gross(target: Dict[str, float], cap: float) -> Dict[str, float]:
    gross = sum(abs(w) for w in target.values())
    if gross > cap > 0:
        k = cap / gross
        return {s: w * k for s, w in target.items()}
    return target


def _returns(c: list) -> list:
    out = [NAN]
    for i in range(1, len(c)):
        a, b = c[i - 1], c[i]
        out.append(NAN if isnan(a) or isnan(b) else b / a - 1.0)
    return out


def _stdev(xs: list) -> float:
    n = len(xs)
    if n < 2:
        return NAN
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def _apply_hold(events: List[int], hold: Optional[int], persist: bool) -> List[int]:
    """Turn daily states/events into positions.

    hold None, persist False: position = today's state.
    hold None, persist True:  position changes only on a new event, then stays.
    hold H:                   an event opens a position for H bars; other events are
                              ignored while it is open; afterwards flat."""
    pos, cur, left = [], 0, 0
    for e in events:
        if hold is None:
            if persist:
                if e != 0:
                    cur = e
            else:
                cur = e
        else:
            if left > 0:
                left -= 1
                if left == 0:
                    cur = 0
            if left == 0 and e != 0:
                cur, left = e, hold
        pos.append(cur)
    return pos


# ------------------------------------------------------------- trend rules

def ma_crossover(ctx: Context) -> list:
    p = ctx.params
    ma = simple_ma if p["ma_type"] == "simple" else exponential_ma
    band, hold, ls = p["band"], p["hold_period"], p["position_mode"] == "long_short"
    n = len(ctx.dates)
    slot = 1.0 / len(ctx.universe)
    targets = [dict() for _ in range(n)]
    for s in ctx.universe:
        c = ctx.raw[s]
        f, sl = ma(c, p["fast_window"]), ma(c, p["slow_window"])
        state = []
        for i in range(n):
            if f[i] is None or sl[i] is None:
                state.append(0)
            elif f[i] > sl[i] * (1 + band):
                state.append(1)
            elif f[i] < sl[i] * (1 - band):
                state.append(-1 if ls else 0)
            else:
                state.append(0)
        if hold is None:
            pos = state
        else:   # fixed-length rule: act only on the day the signal starts
            events = [st if st != 0 and (i == 0 or state[i - 1] != st) else 0
                      for i, st in enumerate(state)]
            pos = _apply_hold(events, hold, persist=False)
        for i, x in enumerate(pos):
            if x:
                targets[i][s] = x * slot
    return targets


def breakout(ctx: Context) -> list:
    """Trading-range breakout: buy when the close rises above the highest close of the
    previous `window` bars (by more than `band`); sell when it falls below the lowest."""
    p = ctx.params
    w, band, hold, ls = p["window"], p["band"], p["hold_period"], p["position_mode"] == "long_short"
    n = len(ctx.dates)
    slot = 1.0 / len(ctx.universe)
    targets = [dict() for _ in range(n)]
    for s in ctx.universe:
        c = ctx.raw[s]
        events = []
        for i in range(n):
            if i < w:
                events.append(0)
                continue
            past = c[i - w:i]
            if c[i] > max(past) * (1 + band):
                events.append(1)
            elif c[i] < min(past) * (1 - band):
                events.append(-1 if ls else -2)   # -2: exit to cash (long-only)
            else:
                events.append(0)
        if hold is None:
            pos = _persist(events)
        else:
            pos = _apply_hold([1 if e == 1 else (-1 if e == -1 else 0) for e in events], hold, False)
        for i, x in enumerate(pos):
            if x:
                targets[i][s] = x * slot
    return targets


def _persist(events: List[int]) -> List[int]:
    out, cur = [], 0
    for e in events:
        if e == 1:
            cur = 1
        elif e == -1:
            cur = -1
        elif e == -2:
            cur = 0
        out.append(cur)
    return out


# ------------------------------------------------------------- rotation momentum

def rotation_momentum(ctx: Context) -> list:
    p = ctx.params
    return momentum_targets(ctx.raw, ctx.universe, p["lookback_days"], p["skip_days"],
                            p["top_n"], p["absolute_filter"])


# ------------------------------------------------------------- time-series momentum

def _ewma_vol(r: list, com: int, ppy: int) -> list:
    """Annualised EWMA volatility with centre of mass `com` bars (delta = com/(1+com)),
    started from the mean squared return of the first `com` returns."""
    delta = com / (1.0 + com)
    out = [NAN] * len(r)
    sq, var = [], None
    for i in range(1, len(r)):
        x = r[i]
        if isnan(x):
            continue
        if var is None:
            sq.append(x * x)
            if len(sq) >= com:
                var = sum(sq) / len(sq)
        else:
            var = delta * var + (1 - delta) * x * x
        if var is not None:
            out[i] = math.sqrt(var * ppy)
    return out


def time_series_momentum(ctx: Context) -> list:
    """Each asset: long if its own return over the lookback is positive, short if negative
    (cash instead of short when long_only). Optional volatility scaling:
    weight = (vol_target / asset's EWMA volatility) / N."""
    p = ctx.params
    L, skip, vt, ls = p["lookback_days"], p["skip_days"], p["vol_target_annual"], p["position_mode"] == "long_short"
    n, N = len(ctx.dates), len(ctx.universe)
    targets = [dict() for _ in range(n)]
    for s in ctx.universe:
        c = ctx.raw[s]
        vol = _ewma_vol(_returns(c), p["vol_com"], ctx.ppy) if vt is not None else None
        for i in range(n):
            a, b = i - skip, i - skip - L
            if b < 0 or isnan(c[a]) or isnan(c[b]):
                continue
            ret = c[a] / c[b] - 1.0
            sign = 1 if ret > 0 else (-1 if ret < 0 and ls else 0)
            if not sign:
                continue
            scale = 1.0
            if vt is not None:
                if isnan(vol[i]) or vol[i] <= 0:
                    continue
                scale = vt / vol[i]
            targets[i][s] = sign * scale / N
    return [cap_gross(t, ctx.max_gross) for t in targets]


# ------------------------------------------------------------- volatility-managed

def volatility_managed(ctx: Context) -> list:
    """Hold each asset with weight (target / recent vol) [scaling=volatility] or
    (target / recent vol)^2 [scaling=variance], divided by N, capped by max_gross.
    Recent vol = sample stdev of the last vol_window bar returns, annualised."""
    p = ctx.params
    W, vt, power = p["vol_window"], p["vol_target_annual"], 2 if p["scaling"] == "variance" else 1
    n, N = len(ctx.dates), len(ctx.universe)
    targets = [dict() for _ in range(n)]
    for s in ctx.universe:
        r = _returns(ctx.raw[s])
        for i in range(W, n):
            window = [x for x in r[i - W + 1:i + 1] if not isnan(x)]
            if len(window) < max(2, int(0.8 * W)):
                continue
            sd = _stdev(window) * math.sqrt(ctx.ppy)
            if not sd > 0:
                continue
            targets[i][s] = (vt / sd) ** power / N
    return [cap_gross(t, ctx.max_gross) for t in targets]


# ------------------------------------------------------------- cross-sectional

def _signal_value(ctx: Context, s: str, i: int) -> Optional[float]:
    p = ctx.params
    x = ctx.raw[s]
    L, end = p["lookback_days"], i - p["skip_days"]
    sig = p["signal"]
    if sig == "past_return":
        b = end - L
        if b < 0 or isnan(x[end]) or isnan(x[b]):
            return None
        return x[end] / x[b] - 1.0
    start = end - L + 1
    if start < 1:
        return None
    if sig == "nearness_to_high":
        win = [v for v in x[start:end + 1] if not isnan(v)]
        if isnan(x[end]) or len(win) < 0.8 * L:
            return None
        return x[end] / max(win)
    pairs = []
    for j in range(start, end + 1):
        if not isnan(x[j]) and not isnan(x[j - 1]):
            rb = ctx.bench_ret[j]
            if sig == "volatility" or not isnan(rb):
                pairs.append((x[j] / x[j - 1] - 1.0, rb))
    if len(pairs) < max(3, 0.8 * L):
        return None
    rs = [a for a, _ in pairs]
    if sig == "volatility":
        return _stdev(rs)
    bs = [b for _, b in pairs]   # residual volatility vs the benchmark (market model)
    mb, mr = sum(bs) / len(bs), sum(rs) / len(rs)
    vb = sum((b - mb) ** 2 for b in bs)
    beta = sum((b - mb) * (r - mr) for b, r in zip(bs, rs)) / vb if vb > 0 else 0.0
    alpha = mr - beta * mb
    return _stdev([r - alpha - beta * b for r, b in zip(rs, bs)])


def _form_cross_section(ctx: Context, i: int) -> Optional[Dict[str, float]]:
    p = ctx.params
    vals = []
    for s in ctx.universe:
        if isnan(ctx.raw[s][i]):
            continue
        v = _signal_value(ctx, s, i)
        if v is not None:
            vals.append((v, s))
    N = len(vals)
    k = int(math.floor(p["select_value"] * N)) if p["select"] == "fraction" else int(p["select_value"])
    ls = p["position_mode"] == "long_short"
    if k < 1 or N < (2 * k if ls else k):
        return None
    ranked = [s for _, s in sorted(vals, key=lambda t: (t[0], t[1]))]  # low to high; ties by name
    low, high = ranked[:k], ranked[-k:][::-1]   # never overlap, because N >= 2k
    long_g, short_g = (high, low) if p["direction"] == "long_high" else (low, high)

    def leg(group):
        if p["weighting"] == "value":
            d = ctx.dates[i]
            caps = {s: (ctx.caps or {}).get(s, {}).get(d) for s in group}
            caps = {s: c for s, c in caps.items() if c is not None and c > 0}
            total = sum(caps.values())
            return {s: c / total for s, c in caps.items()} if total > 0 else {}
        return {s: 1.0 / len(group) for s in group}

    w = dict(leg(long_g))
    if ls:
        for s, x in leg(short_g).items():
            w[s] = w.get(s, 0.0) - x
    return w


def cross_sectional(ctx: Context) -> list:
    """Rank all stocks with a price on each rebalance bar; long the top group and short
    the bottom group (or the reverse for direction long_low). Each new portfolio
    ('cohort') is held for holding_period; with overlap, a new cohort starts every
    rebalance and the book is the average of the active cohorts (Jegadeesh-Titman)."""
    p = ctx.params
    H = p["holding_period"]
    K = max(1, int(round(H / max(1e-9, _bars_per_rebalance(ctx))))) if p["overlap"] else 1
    cohorts: List[tuple] = []
    targets: List[Optional[dict]] = [None] * len(ctx.dates)
    for i, sig in enumerate(ctx.is_signal):
        if not sig:
            continue
        cohorts = [c for c in cohorts if i - c[0] < H]
        if p["overlap"] or not cohorts:
            w = _form_cross_section(ctx, i)
            if w is not None:
                cohorts.append((i, w))
        combined: Dict[str, float] = {}
        for _, w in cohorts:
            for s, x in w.items():
                combined[s] = combined.get(s, 0.0) + x / K
        combined = {s: x for s, x in combined.items() if not isnan(ctx.raw[s][i]) and abs(x) > 1e-15}
        targets[i] = cap_gross(combined, ctx.max_gross)
    return targets


def _bars_per_rebalance(ctx: Context) -> float:
    """Average spacing of signal bars."""
    idx = [i for i, s in enumerate(ctx.is_signal) if s]
    if len(idx) < 2:
        return 1.0
    return (idx[-1] - idx[0]) / (len(idx) - 1)


# ------------------------------------------------------------- pairs

def _form_pairs(ctx: Context, i: int) -> list:
    p = ctx.params
    F = p["formation_period"]
    start = i - F + 1
    names, series = [], []
    for s in ctx.universe:
        win = ctx.raw[s][start:i + 1]
        if any(isnan(v) for v in win):
            continue
        base = win[0]
        names.append(s)
        series.append([v / base for v in win])
    norms = [sum(v * v for v in a) for a in series]
    cands = []
    mul = operator.mul
    for x in range(len(names)):
        ax = series[x]
        for y in range(x + 1, len(names)):
            ssd = norms[x] + norms[y] - 2.0 * sum(map(mul, ax, series[y]))
            cands.append((ssd, names[x], names[y], x, y))
    cands.sort(key=lambda t: (t[0], t[1], t[2]))
    out = []
    for ssd, a, b, x, y in cands:
        sd = _stdev([u - v for u, v in zip(series[x], series[y])])
        if sd > 0:
            out.append({"a": a, "b": b, "sd": sd, "state": 0, "dead": False,
                        "base_a": ctx.raw[a][i], "base_b": ctx.raw[b][i]})
        if len(out) >= p["n_pairs"]:
            break
    return out


def pairs(ctx: Context) -> list:
    """Gatev-Goetzmann-Rouwenhorst distance method. Formation: pick the n_pairs with the
    smallest sum of squared differences of normalised prices. Trading: open when the
    normalised spread exceeds entry_threshold_sd formation standard deviations (short the
    higher, long the lower); close when the prices cross; close everything at the end of
    the trading period. Decisions use prices up to the current bar only."""
    p = ctx.params
    F, T, k, npairs = p["formation_period"], p["trading_period"], p["entry_threshold_sd"], p["n_pairs"]
    n = len(ctx.dates)
    if p["overlap"]:
        starts = set(i for i, m in enumerate(signal_days(ctx.dates, "monthly")) if m)
        K = max(1, int(round(T / max(1e-9, ctx.bars_per_month))))
    else:
        starts = set(range(F - 1, n, T))
        K = 1
    cohorts: List[dict] = []
    targets = []
    for i in range(n):
        for co in cohorts:
            if not co["start"] < i <= co["start"] + T:
                continue
            for pr in co["pairs"]:
                if pr["dead"]:
                    continue
                pa, pb = ctx.raw[pr["a"]][i], ctx.raw[pr["b"]][i]
                if isnan(pa) or isnan(pb) or i == co["start"] + T:
                    pr["state"], pr["dead"] = 0, True
                    continue
                spread = pa / pr["base_a"] - pb / pr["base_b"]
                if pr["state"] == 0:
                    if spread > k * pr["sd"]:
                        pr["state"] = -1          # a is rich: short a, long b
                    elif spread < -k * pr["sd"]:
                        pr["state"] = 1           # a is cheap: long a, short b
                elif (pr["state"] == -1 and spread <= 0) or (pr["state"] == 1 and spread >= 0):
                    pr["state"] = 0               # prices crossed: close
        cohorts = [co for co in cohorts if i < co["start"] + T]
        if i in starts and i >= F - 1 and (p["overlap"] or not cohorts):
            cohorts.append({"start": i, "pairs": _form_pairs(ctx, i)})
        t: Dict[str, float] = {}
        w = 1.0 / (npairs * K)
        for co in cohorts:
            for pr in co["pairs"]:
                if pr["state"]:
                    t[pr["a"]] = t.get(pr["a"], 0.0) + pr["state"] * w
                    t[pr["b"]] = t.get(pr["b"], 0.0) - pr["state"] * w
        targets.append(cap_gross({s: x for s, x in t.items() if abs(x) > 1e-15}, ctx.max_gross))
    return targets


# ------------------------------------------------------------- fixed portfolio spread

def portfolio_spread(ctx: Context) -> list:
    """Fixed weights in ready-made portfolios (e.g. top decile long, bottom decile short):
    each leg is $1 per $1 of capital, split equally. Re-set to these weights on every
    rebalance bar (the backtester trades the drift back). Skips a bar if any leg symbol has
    no price on it."""
    long, short = ctx.params["long"], ctx.params.get("short") or []
    target = {s: 1.0 / len(long) for s in long}
    target.update({s: -1.0 / len(short) for s in short})
    out = []
    for i in range(len(ctx.dates)):
        ok = ctx.is_signal[i] and all(not isnan(ctx.raw[s][i]) for s in target)
        out.append(dict(target) if ok else None)
    return out


GENERATORS = {
    "ma_crossover": ma_crossover,
    "breakout": breakout,
    "momentum": rotation_momentum,
    "time_series_momentum": time_series_momentum,
    "volatility_managed": volatility_managed,
    "cross_sectional": cross_sectional,
    "pairs": pairs,
    "portfolio_spread": portfolio_spread,
}
