"""Stress tests: rerun the *same locked rules* under different conditions.

Nothing here changes the strategy file. Every variation, including skipped ones,
is written to the log with the reason.
"""
from __future__ import annotations

import datetime as dt
from typing import List, Optional

from .backtest import BacktestError, _parse, aligned_calendar, run_backtest
from .data import PriceData, RateSeries, detect_frequency
from .strategy import Strategy, runnable_errors

KEYS = ("cagr", "volatility", "sharpe", "max_drawdown", "number_of_trades", "turnover_per_year",
        "total_return")


def _short(m: dict) -> dict:
    return {k: m.get(k) for k in KEYS}


def _param_neighbours(strategy: Strategy) -> List[tuple]:
    out = []
    params = strategy.params()
    for key, v in params.items():
        if isinstance(v, bool):
            out.append((key, not v))
        elif isinstance(v, int):
            if v == 0 or (key == "fast_window" and v == 1):
                continue  # 0 has no neighbours; fast_window 1 means "the price", not a setting
            cands = sorted({max(0, int(round(v * f))) for f in (0.5, 0.75, 1.25, 1.5)} - {v})
            for c in cands:
                out.append((key, c))
        elif key == "ma_type":
            out.append((key, "exponential" if v == "simple" else "simple"))
    valid = []
    for key, c in out:
        doc = dict(strategy.doc)
        doc["parameters"] = {k: dict(p) for k, p in doc["parameters"].items()}
        doc["parameters"][key]["value"] = c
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
                "strategy": _short(s),
                "benchmark": _short(b),
                "beats_benchmark_sharpe": (s["sharpe"] is not None and b["sharpe"] is not None
                                           and s["sharpe"] > b["sharpe"]),
                "warnings": r["warnings"],
            })
        except BacktestError as e:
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

    # 2. nearby parameters
    for key, c, errs in _param_neighbours(strategy):
        vid = f"param_{key}_{c}"
        desc = f"{key} = {c} (base {strategy.param(key)})"
        if errs:
            skip(vid, "parameters", desc, "invalid combination: " + "; ".join(errs))
        else:
            run(vid, "parameters", desc, {key: c}, start=start, end=end, params_override={key: c})

    # 3. sub-periods (split the base window by trading days)
    dates, _ = aligned_calendar(data, sorted(set(strategy.universe) | {strategy.benchmark}))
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

    # 4. before / after publication
    pub_raw = strategy.doc["paper"].get("publication_date", "unspecified")
    if pub_raw in (None, "", "unspecified"):
        skip("publication_split", "publication", "Before vs after publication",
             "publication date unspecified in strategy.json")
    else:
        pub = _parse(pub_raw)
        all_dates = [d for d in dates]
        before = [d for d in all_dates if d < pub]
        after = [d for d in all_dates if d >= pub]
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
                "setting changes. Publication split uses all available data on each side.",
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "variations": variations,
        **({"warning": base_results["warning"]} if "warning" in base_results else {}),
    }
