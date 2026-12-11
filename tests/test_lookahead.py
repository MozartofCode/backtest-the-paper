"""Proof that future prices cannot change past trades. All data SYNTHETIC.

For many cut-off days k we scramble every price AFTER day k and rerun. Every
trade whose signal came on or before day k, and the equity curve up to day k,
must be identical.
"""
import datetime as dt
import random
import unittest

from engine.backtest import run_backtest
from engine.data import PriceData
from engine.synth import generate
from tests.helpers import make_doc, strategy_from

SYMS = ["AAA", "BBB", "CCC"]


def synthetic_data(seed=7):
    series = generate(SYMS, dt.date(2010, 1, 1), dt.date(2013, 12, 31), seed=seed)
    dates = [d for d, _ in series["AAA"]]
    closes = {s: {d: px for d, px in rows} for s, rows in series.items()}
    return PriceData(dates=dates, closes=closes, synthetic=True)


def scramble_after(data: PriceData, cutoff: dt.date, seed: int) -> PriceData:
    rng = random.Random(seed)
    closes = {}
    for s, series in data.closes.items():
        closes[s] = {d: (px * rng.uniform(0.5, 1.5) if d > cutoff else px) for d, px in series.items()}
    return PriceData(dates=data.dates, closes=closes, synthetic=True)


STRATEGIES = {
    "ma_daily_simple": make_doc(universe=SYMS, benchmark="AAA", start="2010-06-01", end="2013-12-31",
                                params={"fast_window": 10, "slow_window": 40, "ma_type": "simple"},
                                slippage=5),
    "ma_weekly_ema": make_doc(universe=SYMS, benchmark="AAA", start="2010-06-01", end="2013-12-31",
                              params={"fast_window": 5, "slow_window": 30, "ma_type": "exponential"},
                              rebalance="weekly", slippage=5),
    "momentum_monthly": make_doc("momentum", universe=SYMS, benchmark="AAA", start="2010-06-01",
                                 end="2013-12-31", rebalance="monthly", slippage=5,
                                 params={"lookback_days": 60, "skip_days": 5, "top_n": 2,
                                         "absolute_filter": True}),
}


def decision_key(t):
    # what was decided: which symbol, which target weight, on which day.
    # (Whether the fill is a top-up "buy" or a trim "sell" depends on how the
    # holding drifted on the fill day itself, which is legitimately later.)
    return (t["signal_date"], t["fill_date"], t["symbol"], t["to_weight"])


def full_key(t):
    return (t["signal_date"], t["fill_date"], t["symbol"], t["action"], t["from_weight"],
            t["to_weight"], t["price"])


class FutureCannotChangePast(unittest.TestCase):
    def test_scrambled_future(self):
        data = synthetic_data()
        window = [d for d in data.dates if d >= dt.date(2010, 6, 1)]
        fixed = [window[i] for i in (5, 50, 200, 400, 700)]
        for name, doc in STRATEGIES.items():
            base = run_backtest(strategy_from(doc), data)
            self.assertGreater(len(base["trades"]), 3, f"{name}: test needs some trades")
            # also cut exactly on signal days: a leak of even one day is then visible
            signal_days = sorted({dt.date.fromisoformat(t["signal_date"]) for t in base["trades"]})
            step = max(1, len(signal_days) // 8)
            cutoffs = fixed + signal_days[::step]
            for k, cutoff in enumerate(cutoffs):
                with self.subTest(strategy=name, cutoff=cutoff):
                    other = run_backtest(strategy_from(doc), scramble_after(data, cutoff, seed=k))
                    c = cutoff.isoformat()
                    decided_a = [decision_key(t) for t in base["trades"] if t["signal_date"] <= c]
                    decided_b = [decision_key(t) for t in other["trades"] if t["signal_date"] <= c]
                    self.assertEqual(decided_a, decided_b)
                    filled_a = [full_key(t) for t in base["trades"] if t["fill_date"] <= c]
                    filled_b = [full_key(t) for t in other["trades"] if t["fill_date"] <= c]
                    self.assertEqual(filled_a, filled_b)
                    curve_a = [r for r in base["equity_curve"]["rows"] if r[0] <= c]
                    curve_b = [r for r in other["equity_curve"]["rows"] if r[0] <= c]
                    self.assertEqual(curve_a, curve_b)
                    # sanity: the scramble really did change the future
                    self.assertNotEqual(base["equity_curve"]["rows"][-1],
                                        other["equity_curve"]["rows"][-1])

    def test_fills_happen_on_the_next_bar(self):
        data = synthetic_data()
        dates = [d.isoformat() for d in data.dates]
        for name, doc in STRATEGIES.items():
            r = run_backtest(strategy_from(doc), data)
            for t in r["trades"]:
                with self.subTest(strategy=name, trade=t["signal_date"]):
                    self.assertEqual(dates.index(t["fill_date"]), dates.index(t["signal_date"]) + 1)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------
# Every strategy family, on a many-stock panel where stocks list late and delist early.

PANEL_SYMS = [f"S{k:02d}" for k in range(12)]


def panel_data(seed=11):
    series = generate(PANEL_SYMS + ["MKT"], dt.date(2010, 1, 1), dt.date(2013, 12, 31), seed=seed)
    dates = [d for d, _ in series["MKT"]]
    closes = {}
    for k, (s, rows) in enumerate(series.items()):
        lo, hi = (0, len(rows))
        if s == "S03":
            lo = 300            # lists late
        if s == "S07":
            hi = 600            # delists
        closes[s] = {d: px for d, px in rows[lo:hi]}
    return PriceData(dates=dates, closes=closes, synthetic=True)


def _doc(stype, params, universe="all_in_data", benchmark="MKT", rebalance="monthly", cons=None):
    return make_doc(stype, universe=universe, benchmark=benchmark, start="2010-09-01",
                    end="2013-12-31", rebalance=rebalance, params=params, slippage=5,
                    constraints=cons or {"max_gross_leverage": 2, "borrow_fee_bps_annual": 50})


FAMILIES = {
    "ma_band_long_short": _doc("ma_crossover", {"fast_window": 5, "slow_window": 30, "ma_type": "simple",
                                                 "band": 0.01, "position_mode": "long_short"},
                               universe=["S01", "S02"], rebalance="daily"),
    "ma_fixed_hold": _doc("ma_crossover", {"fast_window": 5, "slow_window": 30, "ma_type": "simple",
                                            "hold_period": 10}, universe=["S01"], rebalance="daily"),
    "breakout": _doc("breakout", {"window": 20, "position_mode": "long_short"},
                     universe=["S01", "S02"], rebalance="daily"),
    "tsmom": _doc("time_series_momentum", {"lookback_days": 120, "vol_target_annual": 0.4, "vol_com": 30},
                  universe=["S01", "S02", "S04"]),
    "vol_managed": _doc("volatility_managed", {"vol_window": 21, "vol_target_annual": 0.15},
                        universe=["S01"]),
    "cs_momentum_overlap": _doc("cross_sectional", {"signal": "past_return", "lookback_days": 120,
                                                    "skip_days": 5, "direction": "long_high",
                                                    "select": "fraction", "select_value": 0.25,
                                                    "holding_period": 63, "overlap": True}),
    "cs_52week_high": _doc("cross_sectional", {"signal": "nearness_to_high", "lookback_days": 250,
                                               "direction": "long_high", "select": "fraction",
                                               "select_value": 0.3, "holding_period": 126,
                                               "overlap": True}),
    "cs_reversal_count": _doc("cross_sectional", {"signal": "past_return", "lookback_days": 21,
                                                  "direction": "long_low", "select": "count",
                                                  "select_value": 2, "holding_period": 21}),
    "cs_residual_vol": _doc("cross_sectional", {"signal": "residual_volatility", "lookback_days": 21,
                                                "direction": "long_low", "select": "fraction",
                                                "select_value": 0.2, "holding_period": 21},
                            benchmark="equal_weight_universe"),
    "portfolio_spread": _doc("portfolio_spread", {"long": ["S01", "S04"], "short": ["S02"]},
                             universe=["S01", "S02", "S04"]),
    "pairs_overlap": _doc("pairs", {"formation_period": 120, "trading_period": 60, "n_pairs": 3,
                                    "entry_threshold_sd": 1.0, "overlap": True}),
}


class EveryFamilyIsFreeOfLookAhead(unittest.TestCase):
    def test_scrambled_future(self):
        data = panel_data()
        window = [d for d in data.dates if d >= dt.date(2010, 9, 1)]
        for name, doc in FAMILIES.items():
            base = run_backtest(strategy_from(doc), data)
            self.assertGreater(len(base["trades"]), 2, f"{name}: test needs some trades")
            signal_days = sorted({dt.date.fromisoformat(t["signal_date"]) for t in base["trades"]})
            cutoffs = [window[i] for i in (40, 300, 600)] + signal_days[::max(1, len(signal_days) // 4)]
            for k, cutoff in enumerate(cutoffs):
                with self.subTest(family=name, cutoff=cutoff):
                    other = run_backtest(strategy_from(doc), scramble_after(data, cutoff, seed=k))
                    c = cutoff.isoformat()
                    self.assertEqual([decision_key(t) for t in base["trades"] if t["signal_date"] <= c],
                                     [decision_key(t) for t in other["trades"] if t["signal_date"] <= c])
                    self.assertEqual([full_key(t) for t in base["trades"] if t["fill_date"] <= c],
                                     [full_key(t) for t in other["trades"] if t["fill_date"] <= c])
                    self.assertEqual([r for r in base["equity_curve"]["rows"] if r[0] <= c],
                                     [r for r in other["equity_curve"]["rows"] if r[0] <= c])
