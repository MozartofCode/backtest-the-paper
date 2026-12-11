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


if __name__ == "__main__":
    unittest.main()
