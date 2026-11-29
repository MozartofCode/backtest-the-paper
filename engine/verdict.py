"""Fixed, pre-registered verdict rules (see DECISIONS.md #16 and #41).

The verdict is decided by code so that nobody (human or model) can talk a
result up or down after seeing it.

Two kinds of hurdle:
- "benchmark": the strategy must beat buy-and-hold's Sharpe ratio. Used for every
  strategy that takes market exposure (timing, rotation, time-series momentum,
  volatility management, long-only stock selection).
- "zero": for market-neutral long-short books (cross-sectional long-short, pairs),
  which papers judge by whether the long-minus-short return is reliably positive.
  The base case must have a positive Sharpe ratio AND a t-statistic of at least 2;
  a stress variation passes with a positive Sharpe ratio.
"""
from __future__ import annotations

from typing import Optional

HELD_UP_SHARE = 0.75
FAILED_SHARE = 0.25
T_STAT_BAR = 2.0
COUNTED = ("costs", "parameters", "periods", "publication")

RULES_TEXT = (
    "held up: the base case clears its hurdle AND at least 75% of stress variations do; "
    "did not hold up: the base case misses its hurdle OR 25% or fewer of variations clear it; "
    "mixed: anything in between; could not test: no backtest could be run. Hurdle: beat "
    "buy-and-hold's Sharpe ratio, or for market-neutral long-short strategies, a positive "
    "Sharpe ratio (base case: also a t-statistic of at least 2). Retail variations "
    "(long-only, no leverage) are not counted."
)


def beats_hurdle(r: dict, base: bool = False) -> bool:
    s = r["strategy"].get("sharpe")
    if s is None:
        return False
    if r.get("hurdle") == "zero":
        if base:
            t = r["strategy"].get("t_stat_mean_excess_return")
            return s > 0 and t is not None and t >= T_STAT_BAR
        return s > 0
    b = r["benchmark_buy_and_hold"].get("sharpe")
    return b is not None and s > b


def decide(results: Optional[dict], stress: Optional[dict]) -> dict:
    if not results:
        return {"verdict": "could not test", "reason": "no backtest results", "rules": RULES_TEXT}
    hurdle = results.get("hurdle", "benchmark")
    base_ok = beats_hurdle(results, base=True)
    variations = [v for v in (stress or {}).get("variations", [])
                  if v.get("status") == "ran" and v.get("category") in COUNTED]
    n = len(variations)
    wins = sum(1 for v in variations if v.get("beats_hurdle", v.get("beats_benchmark_sharpe")))
    share = wins / n if n else None
    what = ("beat buy-and-hold's Sharpe ratio" if hurdle == "benchmark"
            else "earned a reliably positive long-short return (Sharpe > 0, t-stat >= 2)")
    if not base_ok:
        verdict = "did not hold up"
        reason = f"the base case did not {what.replace('earned', 'earn').replace('beat ', 'beat ')}"
    elif share is None:
        verdict = "mixed"
        reason = f"the base case {what}, but no stress variations were run"
    elif share >= HELD_UP_SHARE:
        verdict = "held up"
        reason = f"the base case {what}, and {wins} of {n} variations cleared the hurdle"
    elif share <= FAILED_SHARE:
        verdict = "did not hold up"
        reason = f"the base case {what}, but only {wins} of {n} variations cleared the hurdle"
    else:
        verdict = "mixed"
        reason = f"the base case {what}; {wins} of {n} variations cleared the hurdle"
    return {
        "verdict": verdict,
        "reason": reason,
        "hurdle": hurdle,
        "base_clears_hurdle": base_ok,
        "variations_run": n,
        "variations_clearing_hurdle": wins,
        "share_clearing": share,
        "rules": RULES_TEXT,
    }
