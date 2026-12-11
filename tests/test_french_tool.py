"""tools/french_to_prices.py only changes the format of French Data Library returns."""
import csv
import os
import sys
import tempfile
import unittest

from tests.helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "tools"))
import french_to_prices  # noqa: E402

SAMPLE = """This file was created by a test (made-up numbers).

,Mkt-RF,SMB,HML,RF
19260701,    1.00,   -0.23,   -0.28,    0.01
19260702,   -0.50,   -0.34,   -0.03,    0.01

Copyright notice line
"""


class FrenchTool(unittest.TestCase):
    def test_index_and_rate(self):
        with tempfile.TemporaryDirectory() as t:
            src = os.path.join(t, "ff.csv")
            with open(src, "w") as f:
                f.write(SAMPLE)
            out, rf = os.path.join(t, "p.csv"), os.path.join(t, "rf.csv")
            self.assertEqual(french_to_prices.main([src, "--columns", "Mkt-RF,RF", "--symbol", "M",
                                                    "--out", out, "--rf-out", rf]), 0)
            rows = list(csv.DictReader(open(out)))
            self.assertEqual([r["date"] for r in rows], ["1926-07-01", "1926-07-02"])
            self.assertAlmostEqual(float(rows[0]["adj_close"]), 1.0101)
            self.assertAlmostEqual(float(rows[1]["adj_close"]), 1.0101 * (1 - 0.0049))
            rate = float(next(csv.DictReader(open(rf)))["rf_annual_percent"]) / 100
            self.assertAlmostEqual((1 + rate) ** (1 / 252) - 1, 0.0001)  # engine recovers the daily rate


    def test_named_table_each_column_and_missing_values(self):
        sample = ("Made-up numbers.\n\n  Value Weight Returns -- Monthly\n,Lo PRIOR,Hi PRIOR\n"
                  "192701,   1.00,   2.00\n192702,  -1.00,   3.00\n\n"
                  "  Equal Weighted Returns -- Monthly\n,Lo PRIOR,Hi PRIOR\n"
                  "192701,  50.00,  50.00\n192702, -99.99,  50.00\n")
        with tempfile.TemporaryDirectory() as t:
            src, out = os.path.join(t, "d.csv"), os.path.join(t, "p.csv")
            with open(src, "w") as f:
                f.write(sample)
            self.assertEqual(french_to_prices.main([src, "--table", "Value Weight Returns", "--each",
                                                    "Lo PRIOR,Hi PRIOR", "--symbol", "MOM_", "--out", out]), 0)
            rows = [(r["date"], r["symbol"], float(r["adj_close"])) for r in csv.DictReader(open(out))]
            self.assertEqual([r[:2] for r in rows], [("1927-01-31", "MOM_Lo_PRIOR"), ("1927-02-28", "MOM_Lo_PRIOR"),
                                                     ("1927-01-31", "MOM_Hi_PRIOR"), ("1927-02-28", "MOM_Hi_PRIOR")])
            self.assertAlmostEqual(rows[1][2], 1.01 * 0.99)
            self.assertAlmostEqual(rows[3][2], 1.02 * 1.03)
            with self.assertRaisesRegex(SystemExit, "missing value"):
                french_to_prices.main([src, "--table", "Equal Weighted", "--each", "Lo PRIOR",
                                       "--symbol", "X_", "--out", out])


if __name__ == "__main__":
    unittest.main()
