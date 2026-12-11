"""Schema, locking, labelling and stress tests. All data SYNTHETIC."""
import contextlib
import copy
import io
import json
import os
import tempfile
import unittest

from engine.__main__ import main
from engine.data import DataError, load_prices
from engine.jsonschema_lite import validate
from engine.strategy import (StrategyError, check_runnable, load_schema, runnable_errors,
                             schema_errors)
from tests.helpers import ROOT, make_doc, strategy_from, write_json

EXAMPLES = [os.path.join(ROOT, "examples", n, "strategy.json")
            for n in ("demo-ma-crossover", "demo-momentum")]


def quiet(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class Schema(unittest.TestCase):
    def test_examples_valid(self):
        for path in EXAMPLES:
            with open(path) as f:
                doc = json.load(f)
            self.assertEqual(schema_errors(doc), [], path)
            self.assertEqual(runnable_errors(doc), [], path)

    def test_paper_source_needs_page(self):
        doc = make_doc()
        doc["parameters"]["fast_window"] = {"value": 1, "source": "paper"}
        self.assertTrue(any("page" in e for e in schema_errors(doc)))

    def test_paper_silent_must_be_unspecified(self):
        doc = make_doc()
        doc["parameters"]["fast_window"] = {"value": 5, "source": "paper_silent"}
        self.assertTrue(schema_errors(doc))

    def test_unspecified_blocks_run(self):
        doc = make_doc()
        doc["parameters"]["slow_window"] = {"value": "unspecified", "source": "paper_silent"}
        errs = runnable_errors(doc)
        self.assertTrue(any("parameters.slow_window" in e for e in errs), errs)

    def test_unconfirmed_blocks_run(self):
        s = strategy_from(make_doc(confirmed=False))
        with self.assertRaises(StrategyError):
            check_runnable(s)
        check_runnable(s, allow_unconfirmed=True)

    def test_shorts_need_fee_and_unsupported_refused(self):
        doc = make_doc(params={"fast_window": 1, "slow_window": 2, "ma_type": "simple",
                               "position_mode": "long_short"})
        self.assertTrue(any("borrow_fee" in e for e in runnable_errors(doc)))
        doc["constraints"] = {"borrow_fee_bps_annual": {"value": 50, "source": "assumption", "note": "t"}}
        self.assertEqual(runnable_errors(doc), [])
        doc = make_doc()
        doc["strategy_type"] = {"value": "unsupported", "source": "paper", "page": "2"}
        self.assertTrue(any("not supported" in e for e in runnable_errors(doc)))

    def test_bad_parameters(self):
        doc = make_doc(params={"fast_window": 50, "slow_window": 20, "ma_type": "simple"})
        self.assertTrue(any("smaller" in e for e in runnable_errors(doc)))

    def test_lite_validator_basics(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"enum": [1, 2]}},
                  "additionalProperties": False}
        self.assertEqual(validate({"a": 1}, schema), [])
        self.assertTrue(validate({"a": 3}, schema))
        self.assertTrue(validate({"a": 1, "b": 0}, schema))
        self.assertTrue(validate({}, schema))
        self.assertIn("$defs", load_schema())


class DataLoading(unittest.TestCase):
    def test_missing_column_and_bad_price(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "a.csv")
            with open(p, "w") as f:
                f.write("when,close\n2020-01-01,1\n")   # no date column
            with self.assertRaises(DataError):
                load_prices([p])
            with open(p, "w") as f:
                f.write("date,symbol,close\n2020-01-01,X,-1\n")
            with self.assertRaises(DataError):
                load_prices([p])
            with open(p, "w") as f:
                f.write("date,symbol,close\n2020-01-01,X,1\n2020-01-02,X,2\n")
            self.assertFalse(load_prices([p]).synthetic)


class EndToEnd(unittest.TestCase):
    """CLI run -> stress -> tables on SYNTHETIC data, plus the rule lock."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.data = os.path.join(t, "SYNTHETIC_prices.csv")
        code, _, _ = quiet(["synth", "--out", self.data, "--symbols", "AAA,BBB,CCC",
                            "--start", "2008-01-01", "--end", "2016-12-31", "--seed", "3"])
        self.assertEqual(code, 0)
        doc = make_doc(universe=("AAA",), benchmark="AAA", start="2009-01-01", end="2016-12-31",
                       params={"fast_window": 20, "slow_window": 100, "ma_type": "simple"},
                       slippage=5, publication_date="2013-06")
        doc["paper"]["notes"] = "TEST FIXTURE: publication date made up for testing the split"
        self.strategy = os.path.join(t, "strategy.json")
        write_json(self.strategy, doc)
        self.results = os.path.join(t, "out", "results.json")
        self.stress = os.path.join(t, "out", "stress.json")

    def tearDown(self):
        self.tmp.cleanup()

    def run_pipeline(self):
        code, out, err = quiet(["run", "--strategy", self.strategy, "--data", self.data,
                                "--out", self.results])
        self.assertEqual(code, 0, err)
        self.run_out = out
        code, out, err = quiet(["stress", "--strategy", self.strategy, "--data", self.data,
                                "--results", self.results, "--out", self.stress])
        self.assertEqual(code, 0, err)
        self.stress_out = out

    def test_printed_summaries_are_short_and_plain(self):
        """Skills never open results.json/stress.json, so the printed lines must carry the gist."""
        self.run_pipeline()
        self.assertIn("$1 became $", self.run_out)
        self.assertIn("worst fall", self.run_out)
        self.assertNotRegex(self.run_out, r"\d\.\d{5,}")  # no raw floats
        self.assertLess(len(self.run_out), 600)
        self.assertRegex(self.stress_out, r"\d+ of \d+ counted variations cleared the hurdle")
        code, out, _ = quiet(["tables", "--strategy", self.strategy, "--results", self.results,
                              "--stress", self.stress])
        self.assertIn("**In short:** Over ", out)

    def test_pipeline_labels_and_logs(self):
        self.run_pipeline()
        with open(self.results) as f:
            res = json.load(f)
        with open(self.stress) as f:
            st = json.load(f)
        self.assertEqual(res["data_label"], "SYNTHETIC")
        self.assertEqual(st["data_label"], "SYNTHETIC")
        self.assertIn("warning", st)
        cats = {v["category"] for v in st["variations"]}
        self.assertEqual(cats, {"base", "costs", "parameters", "periods", "publication"})
        ids = {v["id"]: v for v in st["variations"]}
        self.assertEqual(ids["pre_publication"]["status"], "ran")
        # data before the test window (2008) only warms up indicators; the split starts
        # at the window start, not at the first price
        self.assertGreaterEqual(ids["pre_publication"]["changes"]["start"], "2009-01-01")
        self.assertEqual(ids["post_publication"]["status"], "ran")
        # the base variation reproduces results.json exactly
        self.assertEqual(ids["base"]["strategy"]["cagr"], res["strategy"]["cagr"])
        code, out, _ = quiet(["tables", "--strategy", self.strategy, "--results", self.results,
                              "--stress", self.stress])
        self.assertEqual(code, 0)
        self.assertIn("SYNTHETIC", out)
        self.assertIn("Verdict (computed by fixed rules)", out)

    def test_changed_rules_are_refused(self):
        self.run_pipeline()
        with open(self.strategy) as f:
            doc = json.load(f)
        doc["parameters"]["slow_window"]["value"] = 150
        write_json(self.strategy, doc)
        code, _, err = quiet(["stress", "--strategy", self.strategy, "--data", self.data,
                              "--results", self.results, "--out", self.stress])
        self.assertEqual(code, 1)
        self.assertIn("changed", err)
        code, _, err = quiet(["tables", "--strategy", self.strategy, "--results", self.results])
        self.assertEqual(code, 1)

    def test_unconfirmed_cli_refused(self):
        with open(self.strategy) as f:
            doc = json.load(f)
        doc["confirmation"]["confirmed_by_user"] = False
        write_json(self.strategy, doc)
        code, _, err = quiet(["run", "--strategy", self.strategy, "--data", self.data,
                              "--out", self.results])
        self.assertEqual(code, 1)
        self.assertIn("confirm", err)

    def test_synth_requires_label_in_name(self):
        code, _, _ = quiet(["synth", "--out", os.path.join(self.tmp.name, "prices.csv"),
                            "--symbols", "A", "--start", "2020-01-01", "--end", "2020-02-01"])
        self.assertEqual(code, 1)


class Verdict(unittest.TestCase):
    def test_rules(self):
        from engine.verdict import decide
        res = {"strategy": {"sharpe": 0.8}, "benchmark_buy_and_hold": {"sharpe": 0.5}}
        mk = lambda wins, n: {"variations": [
            {"status": "ran", "category": "costs", "beats_benchmark_sharpe": i < wins} for i in range(n)]}
        self.assertEqual(decide(None, None)["verdict"], "could not test")
        self.assertEqual(decide(res, mk(8, 10))["verdict"], "held up")
        self.assertEqual(decide(res, mk(5, 10))["verdict"], "mixed")
        self.assertEqual(decide(res, mk(2, 10))["verdict"], "did not hold up")
        worse = copy.deepcopy(res)
        worse["strategy"]["sharpe"] = 0.1
        self.assertEqual(decide(worse, mk(10, 10))["verdict"], "did not hold up")


if __name__ == "__main__":
    unittest.main()
