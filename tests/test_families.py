"""Hand-computed checks for every strategy family, shorts, leverage and many-stock data.

All prices are made up for the tests (SYNTHETIC).
"""
import datetime as dt
import math
import unittest

from engine import strategies
from engine.backtest import run_backtest
from engine.data import PriceData
from engine.strategy import runnable_errors
from engine.synth import business_days
from engine.verdict import decide
from tests.helpers import make_doc, strategy_from

LS = {"borrow_fee_bps_annual": 0}


def daily(prices, start=dt.date(2020, 1, 6)):
    n = max(len(v) for v in prices.values())
    days = business_days(start, start + dt.timedelta(days=n * 2 + 10))[:n]
    closes = {s: {d: x for d, x in zip(days, xs) if x is not None} for s, xs in prices.items()}
    return PriceData(dates=days, closes=closes, synthetic=True)


def monthly(prices, caps=None):
    n = max(len(v) for v in prices.values())
    days = [dt.date(2020 + m // 12, m % 12 + 1, 28) for m in range(n)]
    closes = {s: {d: x for d, x in zip(days, xs) if x is not None} for s, xs in prices.items()}
    data = PriceData(dates=days, closes=closes, synthetic=True)
    if caps:
        data.caps = {s: {d: c for d, c in zip(days, cs)} for s, cs in caps.items()}
    return data


def equity(r):
    return [row[1] for row in r["equity_curve"]["rows"]]


class ShortsAndLeverage(unittest.TestCase):
    PRICES = {"X": [10, 11, 12, 11, 10, 12]}

    def doc(self, fee=0):
        return make_doc(params={"fast_window": 1, "slow_window": 2, "ma_type": "simple",
                                "position_mode": "long_short"},
                        constraints={"borrow_fee_bps_annual": fee})

    def test_long_then_short(self):
        # long from day 2 (12) to day 4 (10), then short at 10; price rises to 12: short loses 20%
        r = run_backtest(strategy_from(self.doc()), daily(self.PRICES))
        self.assertAlmostEqual(equity(r)[-1], (10 / 12) * 0.8, places=7)
        acts = [(t["action"], t["from_weight"], t["to_weight"]) for t in r["trades"]]
        self.assertEqual(acts, [("buy", 0, 1), ("sell", 1, -1)])
        self.assertEqual(r["equity_curve"]["rows"][-1][3], -1.5)   # net exposure after drift
        self.assertTrue(r["short_selling"])

    def test_borrow_fee(self):
        # 2520 bps a year = 0.1% per day on the short value, paid on day 5
        r = run_backtest(strategy_from(self.doc(fee=2520)), daily(self.PRICES))
        self.assertAlmostEqual(equity(r)[-1], (10 / 12) * (1 - 0.2 - 0.001), places=7)

    def test_leverage_cap_and_ruin(self):
        # tiny volatility -> huge desired weight, capped at 3x; then a 40% fall wipes it out
        px = [100 + 0.1 * i + (0.001 * i * i) for i in range(12)] + [60.0, 61.0]
        doc = make_doc("volatility_managed", params={"vol_window": 3, "vol_target_annual": 0.5,
                                                     "scaling": "volatility"},
                       constraints={"max_gross_leverage": 3})
        r = run_backtest(strategy_from(doc), daily({"X": px}))
        self.assertAlmostEqual(r["strategy"]["max_gross_exposure"], 3.0, places=6)
        self.assertEqual(equity(r)[-1], 0.0)
        self.assertIn("ruined_on", r)
        self.assertTrue(any("lost all its capital" in w for w in r["warnings"]))

    def test_constraints_required(self):
        doc = make_doc("volatility_managed", params={"vol_window": 3, "vol_target_annual": 0.5})
        self.assertTrue(any("max_gross_leverage" in e for e in runnable_errors(doc)))
        doc = make_doc("cross_sectional", universe="all_in_data", benchmark="equal_weight_universe",
                       params={"signal": "past_return", "lookback_days": 1, "direction": "long_high",
                               "select": "fraction", "select_value": 0.25, "holding_period": 1},
                       constraints={"max_gross_leverage": 2})
        self.assertTrue(any("borrow_fee" in e for e in runnable_errors(doc)))


class Breakout(unittest.TestCase):
    """window 2. day: close (prev-2 max/min) -> event
    2: 12 (11/10) up; 3: 11 none; 4: 9 (12/11) down; 5: 10 none; 6: 13 (10/9) up."""
    PRICES = {"X": [10, 11, 12, 11, 9, 10, 13]}

    def test_long_short(self):
        doc = make_doc("breakout", params={"window": 2, "position_mode": "long_short"}, constraints=LS)
        r = run_backtest(strategy_from(doc), daily(self.PRICES))
        # buy at 11 (day 3), 9/11 on day 4, 10/9 on day 5 then flip short at 10, +30% on day 6
        self.assertAlmostEqual(equity(r)[-1], (10 / 11) * 0.7, places=7)
        self.assertEqual([t["price"] for t in r["trades"]], [11, 10])

    def test_long_only(self):
        r = run_backtest(strategy_from(make_doc("breakout", params={"window": 2})), daily(self.PRICES))
        self.assertAlmostEqual(equity(r)[-1], 10 / 11, places=7)


class FixedHolding(unittest.TestCase):
    def test_hold_one_bar_after_crossing(self):
        # price crosses above its 2-day average on day 1 -> held for one bar (filled day 2 at 12,
        # sold day 3 at 13); staying above on days 2-3 is not a new crossing
        doc = make_doc(params={"fast_window": 1, "slow_window": 2, "ma_type": "simple",
                               "hold_period": 1})
        r = run_backtest(strategy_from(doc), daily({"X": [10, 11, 12, 13, 12, 11, 12]}))
        self.assertEqual([(t["action"], t["price"]) for t in r["trades"]], [("buy", 12), ("sell", 13)])
        self.assertAlmostEqual(equity(r)[-1], 13 / 12, places=7)

    def test_band(self):
        # with a 10% band, 12 vs average 11.5 is inside the band: no position
        doc = make_doc(params={"fast_window": 1, "slow_window": 2, "ma_type": "simple", "band": 0.1})
        r = run_backtest(strategy_from(doc), daily({"X": [10, 11, 12, 11, 10, 12]}))
        self.assertEqual(r["trades"], [])


def ctx_for(data, universe, params, rebalance="monthly", max_gross=2.0):
    from engine.signals import signal_days
    dates = data.dates
    raw = {s: [data.closes[s].get(d, float("nan")) for d in dates] for s in universe}
    ew = [float("nan")] + [0.0] * (len(dates) - 1)
    return strategies.Context(dates=dates, raw=raw, universe=universe, bench_ret=ew, params=params,
                              is_signal=signal_days(dates, rebalance), ppy=252, frequency="daily",
                              bars_per_month=21, max_gross=max_gross, caps=data.caps or None)


class TimeSeriesMomentumAndVolManaged(unittest.TestCase):
    def test_signs_and_vol_scaling(self):
        up = [100 * (1.01 ** i) * (1 + 0.003 * (-1) ** i) for i in range(40)]
        down = [100 * (0.99 ** i) * (1 + 0.01 * (-1) ** i) for i in range(40)]
        data = daily({"U": up, "D": down})
        p = {"lookback_days": 10, "skip_days": 0, "vol_target_annual": None, "vol_com": None,
             "position_mode": "long_short"}
        t = strategies.time_series_momentum(ctx_for(data, ["U", "D"], p))[-1]
        self.assertEqual(t, {"U": 0.5, "D": -0.5})
        p.update(vol_target_annual=0.4, vol_com=5)
        t = strategies.time_series_momentum(ctx_for(data, ["U", "D"], p, max_gross=100))[-1]
        vu = strategies._ewma_vol(strategies._returns(up), 5, 252)[-1]
        vd = strategies._ewma_vol(strategies._returns(down), 5, 252)[-1]
        self.assertAlmostEqual(t["U"], 0.4 / vu / 2)
        self.assertAlmostEqual(t["D"], -0.4 / vd / 2)
        p["position_mode"] = "long_only"
        t = strategies.time_series_momentum(ctx_for(data, ["U", "D"], p, max_gross=100))[-1]
        self.assertNotIn("D", t)

    def test_vol_managed_weights(self):
        # returns +1%, -1%, +1%: sample stdev 0.011547; annualised x sqrt(252)
        px = [100, 101, 99.99, 100.9899]
        sd = math.sqrt(sum((x - 1 / 300) ** 2 for x in (0.01, -0.01, 0.01)) / 2) * math.sqrt(252)
        data = daily({"X": px})
        for scaling, power in (("volatility", 1), ("variance", 2)):
            p = {"vol_window": 3, "vol_target_annual": sd / 2, "scaling": scaling}
            t = strategies.volatility_managed(ctx_for(data, ["X"], p, max_gross=10))[-1]
            self.assertAlmostEqual(t["X"], 0.5 ** power, places=3)


CS = {"signal": "past_return", "lookback_days": 1, "skip_days": 0, "direction": "long_high",
      "select": "fraction", "select_value": 0.25, "holding_period": 1, "position_mode": "long_short",
      "weighting": "equal", "overlap": False}


class CrossSectional(unittest.TestCase):
    def test_long_winner_short_loser(self):
        # month 1: A +20%, B +10%, C -10%, D -20% -> long A, short D, filled at month 2.
        # month 3: A +10%, D -10% -> book earns +10% - (-10%) = +20%
        data = monthly({"A": [10, 12, 12, 13.2], "B": [10, 11, 11, 11], "C": [10, 9, 9, 9],
                        "D": [10, 8, 8, 7.2]})
        doc = make_doc("cross_sectional", universe="all_in_data", benchmark="equal_weight_universe",
                       rebalance="monthly", params=dict(CS), window_unit="months",
                       constraints={"max_gross_leverage": 2, "borrow_fee_bps_annual": 0})
        r = run_backtest(strategy_from(doc), data)
        self.assertAlmostEqual(equity(r)[-1], 1.2, places=7)
        first = [(t["symbol"], t["to_weight"]) for t in r["trades"][:2]]
        self.assertEqual(first, [("A", 1.0), ("D", -1.0)])
        self.assertEqual(r["hurdle"], "zero")

    def test_overlapping_cohorts_average(self):
        data = monthly({s: [10 + k, 10 + k * (1 + m % 3), 10 + 2 * k, 10 + k * m % 7, 10, 11]
                        for k, s in enumerate("ABCDEF") for m in [k]})
        p = dict(CS, holding_period=2, overlap=True, select_value=1 / 6)
        ts = strategies.cross_sectional(ctx_for(data, list("ABCDEF"), p))
        signals = [t for t in ts if t is not None]
        self.assertEqual(signals[0], {})            # month 0: no history yet
        self.assertAlmostEqual(sum(abs(w) for w in signals[1].values()), 1.0)  # 1 of 2 cohorts live
        c = ctx_for(data, list("ABCDEF"), p)
        w1, w2 = strategies._form_cross_section(c, 1), strategies._form_cross_section(c, 2)
        avg = {s: (w1.get(s, 0) + w2.get(s, 0)) / 2 for s in set(w1) | set(w2)}
        avg = {s: x for s, x in avg.items() if abs(x) > 1e-15}
        self.assertEqual(set(signals[2]), set(avg))
        for s in avg:
            self.assertAlmostEqual(signals[2][s], avg[s])
        w3 = strategies._form_cross_section(c, 3)            # month 3: cohort 1 has expired
        avg3 = {s: (w2.get(s, 0) + w3.get(s, 0)) / 2 for s in set(w2) | set(w3)}
        for s, x in avg3.items():
            self.assertAlmostEqual(signals[3].get(s, 0.0), x)

    def test_value_weighting(self):
        data = monthly({"A": [10, 12, 12], "B": [10, 11, 11], "C": [10, 9, 9], "D": [10, 8, 8]},
                       caps={"A": [1, 3, 3], "B": [1, 1, 1], "C": [1, 1, 1], "D": [1, 1, 1]})
        p = dict(CS, select_value=0.5, position_mode="long_only", weighting="value")
        t = strategies.cross_sectional(ctx_for(data, list("ABCD"), p))[1]
        self.assertAlmostEqual(t["A"], 0.75)
        self.assertAlmostEqual(t["B"], 0.25)

    def test_delisted_stock_exits_at_last_price(self):
        data = monthly({"A": [10, 13, 15, None, None], "B": [10, 11, 12, 12.5, 13],
                        "C": [10, 9, 9.5, 9.6, 9.7], "D": [10, 8, 8.5, 8.4, 8.3]})
        doc = make_doc("cross_sectional", universe="all_in_data", benchmark="equal_weight_universe",
                       rebalance="monthly", params=dict(CS), window_unit="months",
                       constraints={"max_gross_leverage": 2, "borrow_fee_bps_annual": 0})
        r = run_backtest(strategy_from(doc), data)
        self.assertTrue(any("last known price" in w for w in r["warnings"]))

    def test_residual_volatility_signal(self):
        # S2 moves with the market (no residual), S1 has its own noise
        n = 30
        mkt = [0.01 * ((-1) ** i) for i in range(n)]
        s1 = [100.0]
        s2 = [100.0]
        for i in range(1, n):
            s1.append(s1[-1] * (1 + mkt[i] + 0.02 * ((i % 3) - 1)))
            s2.append(s2[-1] * (1 + 2 * mkt[i]))
        data = daily({"S1": s1, "S2": s2})
        p = dict(CS, signal="residual_volatility", lookback_days=20, select="count", select_value=1,
                 direction="long_low", position_mode="long_only")
        c = ctx_for(data, ["S1", "S2"], p, rebalance="daily")
        c.bench_ret = [float("nan")] + mkt[1:]
        self.assertLess(strategies._signal_value(c, "S2", n - 1), 1e-12)
        self.assertGreater(strategies._signal_value(c, "S1", n - 1), 0.001)


class Pairs(unittest.TestCase):
    """A and B move together in formation (bars 0-4); C does not. In trading, A jumps:
    the spread (A/A[4] - B/B[4]) exceeds 2 formation SDs on bar 5 -> short A, long B
    (filled bar 6); prices cross on bar 7 -> close (filled bar 8)."""

    def test_open_and_close(self):
        data = daily({"A": [10, 10.1, 10.2, 10.1, 10.0, 11.0, 10.5, 10.05, 10.0, 10.0],
                      "B": [20, 20.1, 20.5, 20.2, 20.0, 20.0, 20.0, 20.1, 20.0, 20.0],
                      "C": [10, 12, 9, 13, 8, 9, 10, 11, 12, 13]})
        doc = make_doc("pairs", universe=("A", "B", "C"), benchmark="A",
                       params={"formation_period": 5, "trading_period": 5, "n_pairs": 1,
                               "entry_threshold_sd": 2.0},
                       constraints={"max_gross_leverage": 2, "borrow_fee_bps_annual": 0})
        r = run_backtest(strategy_from(doc), data)
        fills = [(t["fill_date"], t["symbol"], t["to_weight"]) for t in r["trades"]]
        d = data.dates
        self.assertEqual(fills, [(d[6].isoformat(), "A", -1.0), (d[6].isoformat(), "B", 1.0),
                                 (d[8].isoformat(), "A", 0.0), (d[8].isoformat(), "B", 0.0)])
        # bar 7: short A (10.5 -> 10.05) and long B (20 -> 20.1)
        expected = 1 + (-1) * (10.05 / 10.5 - 1) + (20.1 / 20 - 1)
        self.assertAlmostEqual(equity(r)[7], expected, places=7)


class PortfolioSpread(unittest.TestCase):
    """Long one ready-made portfolio, short another, re-set to fixed weights each month."""
    SPREAD = {"long": ["HI"], "short": ["LO"]}
    CONS = {"max_gross_leverage": 2, "borrow_fee_bps_annual": 0}

    def test_long_short_rebalances_the_drift(self):
        # bar 1 fill: +1 HI, -1 LO. bar 2: HI +10%, LO -10% -> +20%.
        # the drift (HI 1.1/1.2, LO -0.9/1.2) is traded back to +1/-1 at the bar-2 close (bar-1 order),
        # so bar 3 (HI 0%, LO +10%) earns -1 * 10% = -10%
        data = monthly({"HI": [100, 100, 110, 110, 110], "LO": [100, 100, 90, 99, 99]})
        doc = make_doc("portfolio_spread", universe=["HI", "LO"], benchmark="HI", rebalance="monthly",
                       params=self.SPREAD, constraints=self.CONS)
        r = run_backtest(strategy_from(doc), data)
        self.assertAlmostEqual(equity(r)[2], 1.2, places=9)
        self.assertAlmostEqual(equity(r)[3], 1.2 * 0.9, places=9)
        self.assertEqual(r["hurdle"], "zero")
        # traded back even though the target did not change
        day2 = r["equity_curve"]["rows"][2][0]
        refill = [(t["symbol"], t["to_weight"]) for t in r["trades"] if t["fill_date"] == day2]
        self.assertEqual(sorted(refill), [("HI", 1.0), ("LO", -1.0)])

    def test_long_only_leg_uses_benchmark_hurdle(self):
        data = monthly({"HI": [100, 100, 110, 121], "LO": [100, 100, 90, 81]})
        doc = make_doc("portfolio_spread", universe=["HI", "LO"], benchmark="LO", rebalance="monthly",
                       params={"long": ["HI"]})
        r = run_backtest(strategy_from(doc), data)
        self.assertAlmostEqual(equity(r)[-1], 1.21, places=9)
        self.assertEqual(r["hurdle"], "benchmark")

    def test_validation(self):
        def errs(params, cons=None, universe=("HI", "LO")):
            return runnable_errors(make_doc("portfolio_spread", universe=universe, benchmark="HI",
                                            rebalance="monthly", params=params, constraints=cons))
        self.assertEqual(errs(self.SPREAD, self.CONS), [])
        self.assertTrue(any("must be in the universe" in e for e in errs({"long": ["ZZ"]})))
        self.assertTrue(any("both legs" in e for e in errs({"long": ["HI"], "short": ["HI"]}, self.CONS)))
        self.assertTrue(any("borrow_fee" in e for e in errs(self.SPREAD, {"max_gross_leverage": 2})))
        self.assertTrue(any("max_gross_leverage" in e for e in errs(self.SPREAD, {"borrow_fee_bps_annual": 0})))
        self.assertTrue(any("list of symbols" in e for e in errs({"long": "HI"})))


class Verdicts(unittest.TestCase):
    def test_zero_hurdle(self):
        base = {"hurdle": "zero", "strategy": {"sharpe": 0.6, "t_stat_mean_excess_return": 2.5},
                "benchmark_buy_and_hold": {"sharpe": 0.9}}
        st = {"variations": [{"status": "ran", "category": "costs", "beats_hurdle": True}] * 4}
        self.assertEqual(decide(base, st)["verdict"], "held up")   # judged against zero, not 0.9
        weak = dict(base, strategy={"sharpe": 0.6, "t_stat_mean_excess_return": 1.5})
        self.assertEqual(decide(weak, st)["verdict"], "did not hold up")
        retail = {"variations": [{"status": "ran", "category": "retail", "beats_hurdle": False}] * 9
                  + st["variations"]}
        self.assertEqual(decide(base, retail)["verdict"], "held up")   # retail not counted


if __name__ == "__main__":
    unittest.main()
