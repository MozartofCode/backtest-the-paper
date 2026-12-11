"""Stress tests: rerun the *same locked rules* under different conditions.

Nothing here changes the strategy file. Every variation, including skipped ones,
is written to the log with the reason. Variations in the "retail" category (long-only,
no leverage) are informational: they show what an ordinary investor could do, and are
not counted in the verdict.
"""
from __future__ import annotations

import copy
import datetime as dt
from typing import List, Optional

from .backtest import BacktestError, _parse, build_inputs, run_backtest
from .data import DataError, PriceData, RateSeries, detect_frequency
from .strategy import Strategy, runnable_errors
from .verdict import beats_hurdle

KEYS = ("cagr", "volatility", "sharpe", "t_stat_mean_excess_return", "max_drawdown",
        "number_of_trades", "turnover_per_year", "total_return", "average_gross_exposure")
# parameters that define *which* rule it is; varying them would test a different strategy
NOT_VARIED = ("signal", "direction", "select", "position_mode", "weighting", "overlap")


def _short(m: dict) -> dict:
    return {k: m.get(k) for k in KEYS}


def _param_neighbours(strategy: Strategy) -> List[tuple]:
    out = []
    params = strategy.params()
    explicit = strategy.doc["parameters"]
    for key, v in params.items():
        if key in NOT_VARIED or v is None:
            continue
        if isinstance(v, bool):
            out.append((key, not v))
        elif isinstance(v, int) and not (key == "select_value" and params.get("select") == "fraction"):
            if v == 0 or (key == "fast_window" and v == 1):
                continue  # 0 has no neighbours; fast_window 1 means "the price", not a setting
            cands = sorted({max(0, int(round(v * f))) for f in (0.5, 0.75, 1.25, 1.5)} - {v})
            out += [(key, c) for c in cands]
        elif isinstance(v, float):
            if v == 0:
                continue
            cands = sorted({round(v * f, 6) for f in (0.5, 0.75, 1.25, 1.5)} - {v})
            out += [(key, c) for c in cands]
        elif key == "ma_type":
            out.append((key, "exponential" if v == "simple" else "simple"))
        elif key == "scaling":
            out.append((key, "volatility" if v == "variance" else "variance"))
    valid = []
    for key, c in out:
        doc = copy.deepcopy(strategy.doc)
        node = explicit.get(key, {"source": "assumption", "note": "default"})
        doc["parameters"][key] = {**node, "value": c}
        errs = [e for e in runnable_errors(doc) if "confirm" not in e]
        valid.append((key, c, errs))
    return valid


def run_stress(strategy: Strategy, data: PriceData, base_results: dict,
               cash_rates: Optional[RateSeries] = None) -> dict:
    variations = []

    def run(vid, category, description, changes, **kw):
        rec = {"id": vid, "category": category, "description": description, "changes": changes}
        try:
            r = run_backtest(strategy, data, include_curve=False, cash_rates=cash_rates, **kw)
            s, b = r["strategy"], r["benchmark_buy_and_hold"]
            rec.update({
                "status": "ran",
                "period": r["actual_period"],
                "hurdle": r["hurdle"],
                "strategy": _short(s),
                "benchmark": _short(b),
                "beats_hurdle": beats_hurdle(r),
                "warnings": r["warnings"],
            })
        except (BacktestError, DataError) as e:
            rec.update({"status": "error", "reason": str(e)})
        variations.append(rec)

    def skip(vid, category, description, reason):
        variations.append({"id": vid, "category": category, "description": description,
                           "status": "skipped", "reason": reason})

    start = base_results["actual_period"]["start"]
    end = base_results["actual_period"]["end"]

    run("base", "base", "Same settings as run-backtest", {}, start=start, end=end)

    # 1. costs
    b = strategy.cost_bps
    levels = sorted({round(b * 2, 4), round(b * 5, 4), round(b + 10, 4), round(b + 25, 4)} - {round(b, 4)})
    for lvl in levels:
        run(f"cost_{lvl:g}bps", "costs", f"Trading cost {lvl:g} bps per unit traded (base {b:g})",
            {"cost_bps": lvl}, start=start, end=end, cost_bps=lvl)
    if strategy.shorts:
        fee = strategy.borrow_fee_bps
        for lvl in sorted({round(fee * 2, 4), round(fee + 100, 4)} - {round(fee, 4)}):
            run(f"borrow_{lvl:g}bps", "costs", f"Short borrow fee {lvl:g} bps a year (base {fee:g})",
                {"borrow_fee_bps_annual": lvl}, start=start, end=end, borrow_fee_bps=lvl)

    # 2. nearby parameters
    for key, c, errs in _param_neighbours(strategy):
        vid = f"param_{key}_{c}"
        desc = f"{key} = {c} (base {strategy.param(key)})"
        if errs:
            skip(vid, "parameters", desc, "invalid combination: " + "; ".join(errs))
        else:
            run(vid, "parameters", desc, {key: c}, start=start, end=end, params_override={key: c})

    # 3. what an ordinary investor could do (not counted in the verdict)
    if strategy.shorts and strategy.type != "pairs":
        run("retail_long_only", "retail", "Long-only version (no short selling)",
            {"position_mode": "long_only", "max_gross_leverage": 1.0}, start=start, end=end,
            params_override={"position_mode": "long_only"},
            constraints_override={"max_gross_leverage": 1.0})
    if strategy.max_gross > 1.0:
        run("retail_no_leverage", "retail",
            f"No leverage: total exposure capped at 100% (base cap {strategy.max_gross:g}x)",
            {"max_gross_leverage": 1.0}, start=start, end=end,
            constraints_override={"max_gross_leverage": 1.0})

    # 4. sub-periods (split the base window by bars)
    dates = build_inputs(strategy, data)[0]
    window = [d for d in dates if _parse(start) <= d <= _parse(end)]
    n = len(window)
    freq = detect_frequency(dates)
    min_bars = {"daily": 60, "weekly": 26, "monthly": 24}[freq]
    for parts, label in ((2, "half"), (3, "third")):
        if n < parts * min_bars:
            skip(f"period_{label}s", "periods", f"Split into {parts} parts",
                 f"only {n} {freq} bars; need at least {parts * min_bars}")
            continue
        for k in range(parts):
            a, z = window[k * n // parts], window[(k + 1) * n // parts - 1]
            run(f"period_{label}_{k + 1}", "periods", f"{label} {k + 1} of {parts}: {a} to {z}",
                {"start": a.isoformat(), "end": z.isoformat()}, start=a, end=z)

    # 5. before / after publication
    pub_raw = strategy.doc["paper"].get("publication_date", "unspecified")
    if pub_raw in (None, "", "unspecified"):
        skip("publication_split", "publication", "Before vs after publication",
             "publication date unspecified in strategy.json")
    else:
        pub = _parse(pub_raw)
        # Never start before the base window: data before it only warms up indicators
        # (a split starting earlier would have no warm-up and sit in cash). The after-side
        # may run past the window's end, to use data published later.
        first = _parse(start)
        before = [d for d in dates if first <= d < pub]
        after = [d for d in dates if d >= max(pub, first)]
        if len(before) < min_bars:
            skip("pre_publication", "publication", f"Before publication ({pub})",
                 f"only {len(before)} {freq} bars of data before {pub}")
        else:
            run("pre_publication", "publication", f"Data before publication: {before[0]} to {before[-1]}",
                {"start": before[0].isoformat(), "end": before[-1].isoformat()},
                start=before[0], end=before[-1])
        if len(after) < min_bars:
            skip("post_publication", "publication", f"After publication ({pub})",
                 f"only {len(after)} {freq} bars of data after {pub}")
        else:
            run("post_publication", "publication", f"Data after publication: {after[0]} to {after[-1]}",
                {"start": after[0].isoformat(), "end": after[-1].isoformat()},
                start=after[0], end=after[-1])

    return {
        "data_label": base_results["data_label"],
        "strategy_name": strategy.name,
        "strategy_sha256": strategy.sha256,
        "note": "All variations use the locked rules in strategy.json; only the listed "
                "setting changes. Publication split uses all available data on each side. "
                "Retail variations are shown for information and not counted in the verdict.",
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "variations": variations,
        **({"warning": base_results["warning"]} if "warning" in base_results else {}),
    }
