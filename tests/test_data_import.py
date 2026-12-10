"""Reading common CSV layouts, weekly/monthly data, window units and cash-rate files.

All prices and rates here are made up for the tests (SYNTHETIC).
"""
import contextlib
import datetime as dt
import io
import json
import math
import os
import random
import tempfile
import unittest

from engine import metrics
from engine.__main__ import main
from engine.backtest import BacktestError, run_backtest, to_bars
from engine.data import (DataError, PriceData, RateSeries, detect_frequency, load_prices,
                         load_rates, parse_date, symbol_from_filename)
from tests.helpers import make_doc, strategy_from, write_json


def write(tmp, name, text):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def quiet(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class Layouts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_one_file_per_ticker_prefers_adjusted_close(self):
        p = write(self.t, "SPY.csv",
                  "Date,Open,High,Low,Close,Adj Close,Volume\n"
                  "2020-01-02,10,11,9,10.5,10.0,100\n"
                  "2020-01-03,null,null,null,null,null,null\n"
                  "2020-01-06,10,11,9,11.5,11.0,100\n")
        d = load_prices([p])
        self.assertEqual(d.symbols(), ["SPY"])
        self.assertEqual(d.closes["SPY"][dt.date(2020, 1, 6)], 11.0)
        info = d.files[0]
        self.assertEqual((info["layout"], info["adjusted"], info["skipped_empty_values"]),
                         ("single", True, 1))
        self.assertEqual(d.warnings, [])

    def test_dollar_signs_and_us_dates_warn_unadjusted(self):
        p = write(self.t, "qqq_us_d.csv",
                  "Date,Close/Last,Volume,Open,High,Low\n"
                  '01/13/2020,"$1,234.50",1,1,1,1\n'
                  "01/14/2020,$1240.00,1,1,1,1\n")
        d = load_prices([p])
        self.assertEqual(d.symbols(), ["QQQ"])
        self.assertEqual(d.closes["QQQ"][dt.date(2020, 1, 13)], 1234.5)
        self.assertEqual(d.files[0]["date_order"], "mdy")
        self.assertTrue(any("may not be adjusted" in w for w in d.warnings))

    def test_ambiguous_dates_need_an_answer(self):
        p = write(self.t, "x.csv", "Date,Close\n03/04/2020,1\n05/06/2020,2\n")
        with self.assertRaises(DataError) as e:
            load_prices([p])
        self.assertIn("--dates", str(e.exception))
        d = load_prices([p], date_order="dmy")
        self.assertIn(dt.date(2020, 4, 3), d.closes["X"])

    def test_wide_layout(self):
        p = write(self.t, "prices.csv", "Date,AAA,BBB\n2020-01-02,1,2\n2020-01-03,1.1,\n")
        d = load_prices([p])
        self.assertEqual(d.symbols(), ["AAA", "BBB"])
        self.assertEqual(len(d.closes["BBB"]), 1)
        self.assertEqual(d.files[0]["layout"], "wide")

    def test_semicolon_decimal_comma_day_first(self):
        p = write(self.t, "dax.csv", "Date;Close\n13.01.2020;1.234,50\n14.01.2020;1.240,25\n")
        d = load_prices([p])
        self.assertEqual(d.closes["DAX"][dt.date(2020, 1, 13)], 1234.5)

    def test_bom_and_explicit_symbol(self):
        p = write(self.t, "download (3).csv", "﻿Date,Close\n2020-01-02,5\n2020-01-03,6\n")
        d = load_prices([f"XYZ={p}"])
        self.assertEqual(d.symbols(), ["XYZ"])

    def test_market_cap_column(self):
        p = write(self.t, "l.csv", "date,symbol,close,market_cap\n2020-01-02,A,1,500\n2020-01-03,A,2,\n")
        d = load_prices([p])
        self.assertEqual(d.caps["A"], {dt.date(2020, 1, 2): 500.0})
        self.assertEqual(d.files[0]["market_cap_column"], "market_cap")

    def test_long_layout_still_works(self):
        p = write(self.t, "l.csv", "date,symbol,close\n2020-01-02,A,1\n2020-01-02,B,2\n")
        self.assertEqual(load_prices([p]).symbols(), ["A", "B"])

    def test_errors(self):
        with self.assertRaises(DataError):
            load_prices([write(self.t, "a.csv", "when,close\n2020-01-01,1\n")])
        with self.assertRaises(DataError):
            load_prices([write(self.t, "b.csv", "date,close\n2020-01-01,-1\n")])
        with self.assertRaises(DataError):
            load_prices([write(self.t, "c.csv", "date,close\n2020-02-30,1\n")])

    def test_date_forms_and_names(self):
        self.assertEqual(parse_date("Jan 2, 2020"), dt.date(2020, 1, 2))
        self.assertEqual(parse_date("02-Jan-2020"), dt.date(2020, 1, 2))
        self.assertEqual(parse_date("20200102"), dt.date(2020, 1, 2))
        self.assertEqual(parse_date("2020-01-02 00:00:00-05:00"), dt.date(2020, 1, 2))
        self.assertEqual(symbol_from_filename("data/spy_us_d.csv"), "SPY")
        self.assertEqual(symbol_from_filename("TLT-historical-data.csv"), "TLT")


class Frequency(unittest.TestCase):
    def test_detect(self):
        d0 = dt.date(2020, 1, 1)
        self.assertEqual(detect_frequency([d0 + dt.timedelta(days=i) for i in range(10)]), "daily")
        self.assertEqual(detect_frequency([d0 + dt.timedelta(weeks=i) for i in range(10)]), "weekly")
        self.assertEqual(detect_frequency([dt.date(2020, m, 28) for m in range(1, 13)]), "monthly")
        with self.assertRaises(DataError):
            detect_frequency([dt.date(2000 + y, 1, 1) for y in range(10)])

    def test_to_bars(self):
        self.assertEqual(to_bars(10, "months", "daily"), (210, True))
        self.assertEqual(to_bars(210, "trading_days", "monthly"), (10, True))
        self.assertEqual(to_bars(200, "trading_days", "monthly"), (10, False))
        self.assertEqual(to_bars(12, "months", "weekly"), (52, True))
        self.assertEqual(to_bars(5, "weeks", "daily"), (25, True))


def monthly_data(prices):
    dates = [dt.date(2020 + (m // 12), m % 12 + 1, 28) for m in range(len(prices))]
    return PriceData(dates=dates, closes={"X": dict(zip(dates, prices))}, synthetic=True)


class MonthlyBacktest(unittest.TestCase):
    """The hand-computed MA example from test_backtest.py, on month-end prices."""

    def test_same_trades_annualised_by_12(self):
        doc = make_doc(params={"fast_window": 1, "slow_window": 2, "ma_type": "simple"})
        doc["window_unit"] = {"value": "months", "source": "assumption", "note": "test"}
        r = run_backtest(strategy_from(doc), monthly_data([10, 11, 12, 11, 10, 12]))
        eq = [row[1] for row in r["equity_curve"]["rows"]]
        for got, want in zip(eq, [1, 1, 1, 11 / 12, 10 / 12, 10 / 12]):
            self.assertAlmostEqual(got, want, places=7)
        self.assertEqual((r["data_frequency"], r["periods_per_year"]), ("monthly", 12))
        rets = metrics.daily_returns(eq)
        self.assertAlmostEqual(r["strategy"]["volatility"], metrics._stdev(rets) * math.sqrt(12))

    def test_rounding_is_reported(self):
        doc = make_doc(params={"fast_window": 1, "slow_window": 50, "ma_type": "simple"})
        r = run_backtest(strategy_from(doc), monthly_data([10 + i % 7 for i in range(40)]))
        self.assertEqual(r["windows_in_bars"]["slow_window"], 2)
        self.assertTrue(any("rounded" in w for w in r["warnings"]))

    def test_months_on_daily_data_equal_21_days(self):
        from tests.test_lookahead import synthetic_data
        data = synthetic_data()
        a = make_doc(universe=("AAA",), benchmark="AAA", start="2010-06-01", end="2013-12-31",
                     params={"fast_window": 42, "slow_window": 210, "ma_type": "simple"})
        b = make_doc(universe=("AAA",), benchmark="AAA", start="2010-06-01", end="2013-12-31",
                     params={"fast_window": 2, "slow_window": 10, "ma_type": "simple"})
        b["window_unit"] = {"value": "months", "source": "assumption", "note": "test"}
        ra, rb = run_backtest(strategy_from(a), data), run_backtest(strategy_from(b), data)
        self.assertEqual(ra["trades"], rb["trades"])
        self.assertGreater(len(ra["trades"]), 0)


class CashRates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = self.tmp.name
        days = [dt.date(2020, 1, 6) + dt.timedelta(days=i) for i in range(12) if
                (dt.date(2020, 1, 6) + dt.timedelta(days=i)).weekday() < 5]
        # falling prices: the price-vs-MA strategy never invests, so it earns only cash
        self.data = PriceData(dates=days, closes={"X": {d: 100 - i for i, d in enumerate(days)}},
                              synthetic=True)
        self.days = days

    def tearDown(self):
        self.tmp.cleanup()

    def doc(self, cash):
        return make_doc(cash=cash)

    def test_constant_file_matches_constant_rate(self):
        path = write(self.t, "r.csv", "observation_date,TB3MS\n2019-12-01,5.0\n")
        rates = load_rates(path)
        a = run_backtest(strategy_from(self.doc(0.05)), self.data)
        b = run_backtest(strategy_from(self.doc("from_file")), self.data, cash_rates=rates)
        self.assertAlmostEqual(a["strategy"]["final_value_of_1"], b["strategy"]["final_value_of_1"], 12)
        self.assertAlmostEqual(a["strategy"]["sharpe"] or 0, b["strategy"]["sharpe"] or 0, 9)
        self.assertEqual(b["cash_rate"]["type"], "file")

    def test_time_varying_rate_known_at_previous_close(self):
        # 12% until 2020-01-09, then 24%. Day i earns the rate known at close i-1.
        path = write(self.t, "r.csv", "DATE,RATE\n2020-01-01,12\n2020-01-09,24\n")
        r = run_backtest(strategy_from(self.doc("from_file")), self.data, cash_rates=load_rates(path))
        expected = 1.0
        for prev in self.days[:-1]:
            annual = 0.24 if prev >= dt.date(2020, 1, 9) else 0.12
            expected *= 1 + metrics.daily_rate(annual)
        self.assertAlmostEqual(r["strategy"]["final_value_of_1"], expected, 12)

    def test_decimal_flag_and_bad_inputs(self):
        dec = load_rates(write(self.t, "d.csv", "date,rate\n2019-01-01,0.05\n"), decimal=True)
        self.assertAlmostEqual(dec.rates[0], 0.05)
        with self.assertRaises(DataError):   # 500% looks like a units mistake
            load_rates(write(self.t, "e.csv", "date,rate\n2019-01-01,500\n"))
        late = load_rates(write(self.t, "f.csv", "date,rate\n2020-01-08,5\n"))
        with self.assertRaises(DataError):   # file starts after the test window
            run_backtest(strategy_from(self.doc("from_file")), self.data, cash_rates=late)
        with self.assertRaises(BacktestError):
            run_backtest(strategy_from(self.doc("from_file")), self.data)
        with self.assertRaises(BacktestError):
            run_backtest(strategy_from(self.doc(0.02)), self.data, cash_rates=dec)

    def test_future_rates_cannot_change_the_past(self):
        from tests.test_lookahead import synthetic_data
        data = synthetic_data()
        doc = make_doc(universe=("AAA",), benchmark="AAA", start="2010-06-01", end="2013-12-31",
                       params={"fast_window": 10, "slow_window": 40, "ma_type": "simple"},
                       cash="from_file")
        base_dates = [dt.date(2009, 12, 1) + dt.timedelta(days=30 * k) for k in range(60)]
        rng = random.Random(1)
        base = RateSeries(base_dates, [rng.uniform(0, 0.08) for _ in base_dates], {})
        cutoff = dt.date(2012, 3, 1)
        changed = RateSeries(base_dates, [r if d <= cutoff else r + 0.05
                                          for d, r in zip(base_dates, base.rates)], {})
        a = run_backtest(strategy_from(doc), data, cash_rates=base)
        b = run_backtest(strategy_from(doc), data, cash_rates=changed)
        c = cutoff.isoformat()
        self.assertEqual([x for x in a["equity_curve"]["rows"] if x[0] <= c],
                         [x for x in b["equity_curve"]["rows"] if x[0] <= c])
        self.assertNotEqual(a["equity_curve"]["rows"][-1], b["equity_curve"]["rows"][-1])


class CommandLine(unittest.TestCase):
    def test_inspect_and_same_inputs_check(self):
        with tempfile.TemporaryDirectory() as t:
            data = os.path.join(t, "SYNTHETIC_p.csv")
            quiet(["synth", "--out", data, "--symbols", "AAA", "--start", "2009-01-01",
                   "--end", "2012-12-31"])
            code, out, _ = quiet(["inspect-data", "--data", data])
            self.assertEqual(code, 0)
            rep = json.loads(out)
            self.assertEqual(rep["files"][0]["layout"], "long")
            self.assertEqual(rep["symbols"][0]["frequency"], "daily")

            strat = os.path.join(t, "s.json")
            write_json(strat, make_doc(universe=("AAA",), benchmark="AAA", start="2010-01-01",
                                       end="2012-12-31",
                                       params={"fast_window": 10, "slow_window": 50,
                                               "ma_type": "simple"}))
            res = os.path.join(t, "results.json")
            self.assertEqual(quiet(["run", "--strategy", strat, "--data", data, "--out", res])[0], 0)
            with open(data, "a") as f:
                f.write("2013-01-02,AAA,99.0,SYNTHETIC\n")   # the data changed after the run
            code, _, err = quiet(["stress", "--strategy", strat, "--data", data, "--results", res,
                                  "--out", os.path.join(t, "stress.json")])
            self.assertEqual(code, 1)
            self.assertIn("differ", err)

    def test_long_symbol_lists_are_cut(self):
        """A 500-stock file must not flood the chat: printed lists stop at 30."""
        with tempfile.TemporaryDirectory() as t:
            syms = ",".join(f"S{i:03d}" for i in range(45))
            data = os.path.join(t, "SYNTHETIC_many.csv")
            quiet(["synth", "--out", data, "--symbols", syms, "--start", "2019-01-01",
                   "--end", "2019-03-31"])
            code, out, _ = quiet(["inspect-data", "--data", data])
            rep = json.loads(out)
            self.assertEqual(rep["symbol_count"], 45)
            self.assertEqual(len(rep["symbols"]), 30)
            self.assertEqual(rep["symbols_not_shown"], 15)
            self.assertEqual(rep["files"][0]["symbols"][-1], "... and 15 more")


if __name__ == "__main__":
    unittest.main()
