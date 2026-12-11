"""tools/summarize.py: numbers only from result files, SYNTHETIC labels, loud failures."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

from engine.__main__ import main as engine
from tests.helpers import ROOT, make_doc, write_json

sys.path.insert(0, os.path.join(ROOT, "tools"))
import summarize  # noqa: E402

REPORT = """# Did it hold up? Test fixture

Fixture (2020). Tested rule: price above its 100-day average.

**Paper's claim:** the rule beats buy-and-hold (made up for the test).

## Verdict: {verdict}

## Things to keep in mind

- **Synthetic prices:** nothing here is about real markets. Second sentence.
- Only one asset.
"""


def quiet(argv):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return engine(argv)


class Summarize(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.results = os.path.join(t, "results")
        self.paper = os.path.join(self.results, "fixture-2020")
        os.makedirs(self.paper)
        data = os.path.join(t, "SYNTHETIC_p.csv")
        quiet(["synth", "--out", data, "--symbols", "AAA", "--start", "2008-01-01", "--end", "2016-12-31"])
        doc = make_doc(universe=("AAA",), benchmark="AAA", start="2009-01-01", end="2016-12-31",
                       params={"fast_window": 1, "slow_window": 100, "ma_type": "simple"}, slippage=10,
                       publication_date="2013-06")
        doc["paper"]["authors"] = ["Ann Fixture"]
        self.strategy = os.path.join(self.paper, "strategy.json")
        write_json(self.strategy, doc)
        res, st = os.path.join(self.paper, "results.json"), os.path.join(self.paper, "stress.json")
        self.assertEqual(quiet(["run", "--strategy", self.strategy, "--data", data, "--out", res]), 0)
        self.assertEqual(quiet(["stress", "--strategy", self.strategy, "--data", data, "--results", res,
                                "--out", st]), 0)
        from engine.verdict import decide
        self.verdict = decide(json.load(open(res)), json.load(open(st)))["verdict"]
        self.write_report(self.verdict)

    def tearDown(self):
        self.tmp.cleanup()

    def write_report(self, verdict):
        with open(os.path.join(self.paper, "report.md"), "w") as f:
            f.write(REPORT.format(verdict=verdict))

    def test_numbers_come_from_the_files_and_synthetic_is_labelled(self):
        rows = summarize.collect(self.results)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertTrue(r["synthetic"])
        self.assertEqual(r["paper"], "Fixture (2013)")  # year from publication_date
        self.assertEqual(r["caveats"], ["Synthetic prices: nothing here is about real markets", "Only one asset"])
        md = summarize.readme_section(rows, "docs/results", "results/summary.xlsx", None)
        res = json.load(open(os.path.join(self.paper, "results.json")))
        self.assertIn(summarize.pct(res["strategy"]["cagr"]), md)
        self.assertIn(summarize.num(res["strategy"]["sharpe"]), md)
        self.assertIn("**SYNTHETIC**", md)
        self.assertIn("Education only, not financial advice.", md)
        self.assertEqual(summarize.chart_credit(rows), "SYNTHETIC data (random prices)")
        real = dict(r, synthetic=False, results={"data_files": [{"source_tags": ["YAHOO_FINANCE"]}],
                                                 "cash_rate": {"path": "data/fred/DTB3.csv"}})
        self.assertEqual(summarize.chart_credit([real]), "Data: Yahoo Finance; FRED")
        self.assertTrue(md.startswith(summarize.START) and md.rstrip().endswith(summarize.END))

    def test_missing_result_file_fails_loudly(self):
        os.remove(os.path.join(self.paper, "stress.json"))
        with self.assertRaisesRegex(summarize.SummaryError, "missing result file"):
            summarize.collect(self.results)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = summarize.main(["--results", self.results, "--readme", os.path.join(self.tmp.name, "R.md")])
        self.assertEqual(code, 1)
        self.assertIn("ERROR", err.getvalue())

    def test_missing_low_cost_results_fail(self):
        low = self.paper + "-cost5bps"
        os.makedirs(low)
        shutil.copy(self.strategy, low)
        with self.assertRaisesRegex(summarize.SummaryError, "cost5bps"):
            summarize.collect(self.results)

    def test_report_verdict_must_match_engine(self):
        other = "held up" if self.verdict != "held up" else "did not hold up"
        self.write_report(other)
        with self.assertRaisesRegex(summarize.SummaryError, "engine computes"):
            summarize.collect(self.results)

    def test_readme_section_is_replaced_not_duplicated(self):
        readme = os.path.join(self.tmp.name, "README.md")
        with open(readme, "w") as f:
            f.write("# x\n\n## Use it in the Claude app\n")
        rows = summarize.collect(self.results)
        for _ in range(2):
            summarize.update_readme(readme, summarize.readme_section(rows, "c", "s.xlsx", None))
        text = open(readme).read()
        self.assertEqual(text.count(summarize.START), 1)
        self.assertLess(text.index(summarize.END), text.index("## Use it in the Claude app"))

    def test_could_not_test_needs_no_result_files(self):
        d = os.path.join(self.results, "missing-paper-1985")
        os.makedirs(d)
        write_json(os.path.join(d, "strategy.json"),
                   {"name": "x", "paper": {"title": "T", "authors": ["Werner F. M. De Bondt", "Richard Thaler"],
                                           "publication_date": "1985"}, "unsupported_features": ["not read"]})
        with open(os.path.join(d, "report.md"), "w") as f:
            f.write(REPORT.format(verdict="could not test"))
        rows = {r["name"]: r for r in summarize.collect(self.results)}
        r = rows["missing-paper-1985"]
        self.assertEqual(r["paper"], "De Bondt & Thaler (1985)")
        self.assertIsNone(r["results"])
        md = summarize.readme_section(list(rows.values()), "c", "s.xlsx", None)
        self.assertIn("could not test", md)
        self.assertIn("| n/a | n/a |", md)

    @unittest.skipUnless(__import__("importlib").util.find_spec("openpyxl"), "openpyxl not installed")
    def test_xlsx_has_both_sheets(self):
        from openpyxl import load_workbook
        path = os.path.join(self.tmp.name, "s.xlsx")
        rows = summarize.collect(self.results)
        summarize.write_xlsx(rows, path)
        wb = load_workbook(path)
        self.assertEqual(wb.sheetnames[:2], ["Papers", "Stress variations"])
        self.assertIn("SYNTHETIC", wb["Papers"]["A2"].value)
        n = len(json.load(open(os.path.join(self.paper, "stress.json")))["variations"])
        self.assertEqual(wb["Stress variations"].max_row, n + 1)


if __name__ == "__main__":
    unittest.main()
