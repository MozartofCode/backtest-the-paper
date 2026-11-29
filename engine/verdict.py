"""Fixed, pre-registered verdict rules (see DECISIONS.md #16).

The verdict is decided by code so that nobody (human or model) can talk a
result up or down after seeing it.
"""
from __future__ import annotations

from typing import Optional

HELD_UP_SHARE = 0.75
FAILED_SHARE = 0.25

RULES_TEXT = (
    "held up: base-case Sharpe beats the buy-and-hold benchmark AND at least 75% of "
    "stress variations beat their benchmark; did not hold up: base case does not beat "
    "the benchmark OR 25% or fewer of variations do; mixed: anything in between; could "
    "not test: no backtest could be run."
)


def _beats(s: Optional[float], b: Optional[float]) -> bool:
    return s is not None and b is not None and s > b


def decide(results: Optional[dict], stress: Optional[dict]) -> dict:
    if not results:
        return {"verdict": "could not test", "reason": "no backtest results", "rules": RULES_TEXT}
    base_beats = _beats(results["strategy"].get("sharpe"),
                        results["benchmark_buy_and_hold"].get("sharpe"))
    variations = [v for v in (stress or {}).get("variations", [])
                  if v.get("status") == "ran" and v.get("category") != "base"]
    n = len(variations)
    wins = sum(1 for v in variations if v.get("beats_benchmark_sharpe"))
    share = wins / n if n else None
    if not base_beats:
        verdict = "did not hold up"
        reason = "base case Sharpe ratio did not beat buy-and-hold"
    elif share is None:
        verdict = "mixed"
        reason = "base case beat buy-and-hold but no stress variations were run"
    elif share >= HELD_UP_SHARE:
        verdict = "held up"
        reason = f"base case beat buy-and-hold and {wins} of {n} variations did too"
    elif share <= FAILED_SHARE:
        verdict = "did not hold up"
        reason = f"base case beat buy-and-hold but only {wins} of {n} variations did"
    else:
        verdict = "mixed"
        reason = f"base case beat buy-and-hold; {wins} of {n} variations did"
    return {
        "verdict": verdict,
        "reason": reason,
        "base_beats_benchmark_sharpe": base_beats,
        "variations_run": n,
        "variations_beating_benchmark": wins,
        "share_beating": share,
        "rules": RULES_TEXT,
    }
