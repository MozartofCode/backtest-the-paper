"""fetch-data with a stand-in for yfinance (no network in tests)."""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile
import types
import unittest

from engine.__main__ import main
from engine.data import load_prices


class FakeFrame:
    """Just enough of a pandas DataFrame: .index, ["Close"], len(), "Close" in."""
    def __init__(self, rows):
        self.index = [r[0] for r in rows]
        self._close = [r[1] for r in rows]

    def __len__(self):
        return len(self.index)

    def __contains__(self, key):
        return key == "Close"

    def __getitem__(self, key):
        return self._close


class FakeTs:
    def __init__(self, d):
        self._d = d

    def date(self):
        return self._d


def fake_yfinance(data):
    mod = types.ModuleType("yfinance")
    calls = []

    class Ticker:
        def __init__(self, sym):
            self.sym = sym

        def history(self, **kw):
            calls.append((self.sym, kw))
            return FakeFrame([(FakeTs(d), px) for d, px in data.get(self.sym, [])])

    mod.Ticker = Ticker
    mod.calls = calls
    return mod


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class FetchData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d0 = dt.date(2020, 1, 2)
        self.fake = fake_yfinance({"^DJI": [(d0, 100.0), (d0 + dt.timedelta(days=1), float("nan")),
                                            (d0 + dt.timedelta(days=4), 101.5)]})
        sys.modules["yfinance"] = self.fake

    def tearDown(self):
        sys.modules.pop("yfinance", None)
        self.tmp.cleanup()

    def test_writes_long_csv_with_source_and_provenance(self):
        out = os.path.join(self.tmp.name, "dji.csv")
        code, stdout, err = run(["fetch-data", "--symbols", "^DJI,NOPE", "--start", "2020-01-01",
                                 "--end", "2020-01-31", "--out", out, "--accept-terms"])
        self.assertEqual(code, 0, err)
        self.assertIn("unofficial", err)
        self.assertIn("NOPE: no data returned", stdout)
        sym, kw = self.fake.calls[0]
        self.assertEqual((sym, kw["auto_adjust"], kw["interval"], kw["end"]), ("^DJI", True, "1d", "2020-02-01"))
        data = load_prices([out])
        self.assertEqual(data.closes["^DJI"], {dt.date(2020, 1, 2): 100.0, dt.date(2020, 1, 6): 101.5})
        self.assertFalse(data.synthetic)
        self.assertTrue(any("Yahoo Finance" in w for w in data.warnings))
        self.assertTrue(data.files[0]["adjusted"])                     # read as adjusted close
        self.assertTrue(any("no dividends" in w for w in data.warnings))  # ^DJI is a price index
        self.assertIn("no dividends", meta_note := json.load(open(out + ".source.json"))["symbols"]["^DJI"]["note"])
        self.assertFalse(any("may not be adjusted" in w for w in data.warnings))
        with open(out + ".source.json") as f:
            meta = json.load(f)
        self.assertEqual(meta["symbols"]["^DJI"]["rows"], 2)
        self.assertTrue(meta["adjusted_for_splits_and_dividends"])

    def test_period_end_dates(self):
        from engine.fetch import period_end
        self.assertEqual(period_end(dt.date(2000, 2, 1), "monthly"), dt.date(2000, 2, 29))
        self.assertEqual(period_end(dt.date(2000, 12, 1), "monthly"), dt.date(2000, 12, 31))
        self.assertEqual(period_end(dt.date(2024, 1, 1), "weekly"), dt.date(2024, 1, 5))  # Mon -> Fri
        self.assertEqual(period_end(dt.date(2024, 1, 2), "daily"), dt.date(2024, 1, 2))

    def test_needs_explicit_terms_flag(self):
        code, _, err = run(["fetch-data", "--symbols", "^DJI", "--start", "2020-01-01",
                            "--end", "2020-01-31", "--out", os.path.join(self.tmp.name, "x.csv")])
        self.assertEqual(code, 1)
        self.assertIn("--accept-terms", err)

    def test_missing_package_message(self):
        sys.modules["yfinance"] = None   # makes "import yfinance" raise ImportError
        code, _, err = run(["fetch-data", "--symbols", "^DJI", "--start", "2020-01-01", "--end",
                            "2020-01-31", "--out", os.path.join(self.tmp.name, "x.csv"), "--accept-terms"])
        self.assertEqual(code, 1)
        self.assertIn("pip install yfinance", err)

    def test_all_empty_is_an_error(self):
        code, _, err = run(["fetch-data", "--symbols", "NOPE", "--start", "2020-01-01", "--end",
                            "2020-01-31", "--out", os.path.join(self.tmp.name, "x.csv"), "--accept-terms"])
        self.assertEqual(code, 1)
        self.assertIn("no prices", err)


if __name__ == "__main__":
    unittest.main()
