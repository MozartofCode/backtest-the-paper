"""Metric formulas checked against numbers worked out by hand."""
import datetime as dt
import math
import unittest

from engine import metrics


class Metrics(unittest.TestCase):
    def test_max_drawdown(self):
        # peak 1.2 then 0.9: (0.9 / 1.2) - 1 = -25%; back above 1.2 on day 4
        eq = [1.0, 1.2, 0.9, 1.0, 1.3]
        dates = [dt.date(2020, 1, d) for d in range(1, 6)]
        dd = metrics.max_drawdown(eq, dates)
        self.assertAlmostEqual(dd["max_drawdown"], -0.25)
        self.assertEqual(dd["peak_date"], "2020-01-02")
        self.assertEqual(dd["trough_date"], "2020-01-03")
        self.assertEqual(dd["recovery_date"], "2020-01-05")

    def test_cagr_doubling_in_two_years(self):
        # 1 -> 1.21 over 2 years of 365.25 days is 10% a year
        first = dt.date(2000, 1, 1)
        last = first + dt.timedelta(days=730.5)  # timedelta truncates to 730 days
        years = (last - first).days / 365.25
        self.assertAlmostEqual(metrics.cagr([1.0, 1.21], first, last), 1.21 ** (1 / years) - 1)
        self.assertAlmostEqual(metrics.cagr([1.0, 1.21], first, last), 0.1, places=3)

    def test_volatility(self):
        # returns +1%, -1%, +1%, -1%: mean 0, sample stdev sqrt(4 * 0.0001 / 3)
        r = [0.01, -0.01, 0.01, -0.01]
        self.assertAlmostEqual(metrics.volatility(r), math.sqrt(0.0004 / 3) * math.sqrt(252))

    def test_sharpe(self):
        # returns 2%, 0%: mean 1%, stdev 1.4142%; Sharpe = 0.7071 * sqrt(252) = 11.225
        self.assertAlmostEqual(metrics.sharpe([0.02, 0.0], 0.0), (0.01 / math.sqrt(0.0002)) * math.sqrt(252))
        self.assertAlmostEqual(metrics.sharpe([0.02, 0.0], 0.0), 11.2250, places=3)
        # a cash rate lowers it: excess returns subtract the daily cash rate
        rf = 1.05 ** (1 / 252) - 1
        self.assertAlmostEqual(metrics.sharpe([0.02, 0.0], 0.05),
                               ((0.01 - rf) / math.sqrt(0.0002)) * math.sqrt(252))

    def test_flat_returns_have_no_sharpe(self):
        self.assertTrue(math.isnan(metrics.sharpe([0.0, 0.0, 0.0], 0.0)))


if __name__ == "__main__":
    unittest.main()
