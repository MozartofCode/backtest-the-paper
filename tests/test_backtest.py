"""Hand-computed backtest examples. All data SYNTHETIC."""
import os
import tempfile
import unittest

from engine.backtest import run_backtest
from tests.helpers import load, make_doc, strategy_from, write_csv


class HandComputedMACrossover(unittest.TestCase):
    """Price vs 2-day simple moving average on one asset.

    day  close  SMA2   close>SMA2?  what happens
    0    10     -      no data      -
    1    11     10.5   yes          order: buy, filled at day 2 close (12)
    2    12     11.5   yes          bought at 12 (no new order)
    3    11     11.5   no           order: sell, filled at day 4 close (10)
    4    10     10.5   no           sold at 10
    5    12     11.0   yes          order would fill on day 6, which does not exist

    Equity (no costs): 1, 1, 1, 11/12, 10/12, 10/12.
    """

    PRICES = {"X": [10, 11, 12, 11, 10, 12]}

    def run_case(self, slippage=0):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "SYNTHETIC_x.csv")
            write_csv(path, self.PRICES)
            doc = make_doc(slippage=slippage)
            return run_backtest(strategy_from(doc), load(path))

    def test_positions_and_equity_no_costs(self):
        r = self.run_case()
        eq = [row[1] for row in r["equity_curve"]["rows"]]
        expected = [1, 1, 1, 11 / 12, 10 / 12, 10 / 12]
        for got, want in zip(eq, expected):
            self.assertAlmostEqual(got, want, places=7)
        trades = r["trades"]
        self.assertEqual(len(trades), 2)
        self.assertEqual((trades[0]["action"], trades[0]["price"]), ("buy", 12))
        self.assertEqual((trades[1]["action"], trades[1]["price"]), ("sell", 10))
        self.assertEqual(r["strategy"]["number_of_trades"], 2)
        self.assertAlmostEqual(r["strategy"]["turnover_total"], 2.0)
        exposure = [row[3] for row in r["equity_curve"]["rows"]]
        self.assertEqual(exposure, [0, 0, 1, 1, 0, 0])

    def test_costs_10bps(self):
        # each fill loses 0.1% of equity: 0.999 * (10/12) * 0.999
        r = self.run_case(slippage=10)
        self.assertAlmostEqual(r["strategy"]["final_value_of_1"], 0.999 * 10 / 12 * 0.999, places=9)

    def test_benchmark_buy_and_hold(self):
        r = self.run_case(slippage=10)
        self.assertAlmostEqual(r["benchmark_buy_and_hold"]["final_value_of_1"], 0.999 * 12 / 10, places=9)
        self.assertEqual(r["benchmark_buy_and_hold"]["number_of_trades"], 1)

    def test_labelled_synthetic(self):
        r = self.run_case()
        self.assertEqual(r["data_label"], "SYNTHETIC")
        self.assertIn("SYNTHETIC", r["warning"])


class HandComputedMomentum(unittest.TestCase):
    """Top-1 by 2-day return, daily checks.

    day  A   B   C    2-day returns (A, B, C)    pick  fill
    2    10  12  10   0, +20%, 0                 B     day 3 at B=12
    3    10  12  13   0, +9.1%, +30%             C     day 4: sell B at 12, buy C at 15
    4    10  12  15   0, 0, +50%                 C     (no change)
    5    10  12  16   -                          -     last day
    Equity: 1, 1, 1, 1, 1, 16/15.
    """

    PRICES = {"A": [10] * 6, "B": [10, 11, 12, 12, 12, 12], "C": [10, 10, 10, 13, 15, 16]}

    def test_switches(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "SYNTHETIC_m.csv")
            write_csv(path, self.PRICES)
            doc = make_doc("momentum", universe=("A", "B", "C"), benchmark="A")
            r = run_backtest(strategy_from(doc), load(path))
        t = [(x["action"], x["symbol"], x["price"]) for x in r["trades"]]
        self.assertEqual(t, [("buy", "B", 12), ("sell", "B", 12), ("buy", "C", 15)])
        self.assertAlmostEqual(r["strategy"]["final_value_of_1"], 16 / 15, places=9)
        self.assertAlmostEqual(r["strategy"]["turnover_total"], 3.0)

    def test_ties_alphabetical_and_absolute_filter(self):
        flat = {"A": [10] * 5, "B": [10] * 5}
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "SYNTHETIC_t.csv")
            write_csv(path, flat)
            doc = make_doc("momentum", universe=("B", "A"), benchmark="A")
            r = run_backtest(strategy_from(doc), load(path))
            self.assertEqual(r["trades"][0]["symbol"], "A")
            doc = make_doc("momentum", universe=("A", "B"), benchmark="A",
                           params={"lookback_days": 2, "skip_days": 0, "top_n": 1,
                                   "absolute_filter": True})
            r = run_backtest(strategy_from(doc), load(path))
            self.assertEqual(r["trades"], [])  # 0% return is not > 0, so stay in cash


class CashRate(unittest.TestCase):
    def test_cash_earns_rate(self):
        # strategy never invests (price falls), so it earns the cash rate every day
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "SYNTHETIC_c.csv")
            write_csv(path, {"X": [10, 9, 8, 7, 6]})
            r = run_backtest(strategy_from(make_doc(cash=0.05)), load(path))
        daily = 1.05 ** (1 / 252) - 1
        self.assertAlmostEqual(r["strategy"]["final_value_of_1"], (1 + daily) ** 4, places=12)


if __name__ == "__main__":
    unittest.main()
