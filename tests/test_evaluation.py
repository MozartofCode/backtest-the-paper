"""Tests for the extraction scorer, using a made-up key and extraction (no real paper)."""
import importlib.util
import json
import os
import unittest

from tests.helpers import ROOT, make_doc

spec = importlib.util.spec_from_file_location(
    "score_extraction", os.path.join(ROOT, "evaluation", "score_extraction.py"))
scorer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorer)


class Scorer(unittest.TestCase):
    def test_template_is_unfilled_json(self):
        with open(os.path.join(ROOT, "evaluation", "answer_key_template.json")) as f:
            key = json.load(f)
        self.assertTrue(all(v["value"] is None for v in key["fields"].values()))
        self.assertEqual(scorer.score(key, make_doc())["fields_scored"], 0)

    def test_scoring(self):
        doc = make_doc(params={"fast_window": 1, "slow_window": 200, "ma_type": "simple"})
        doc["parameters"]["slow_window"] = {"value": 200, "source": "paper", "page": "pdf 4 (printed 12)"}
        doc["parameters"]["fast_window"] = {"value": 1, "source": "paper", "page": "5"}
        doc["rebalance"] = {"value": "daily", "source": "paper", "page": "4"}   # a guess
        doc["costs"]["commission_bps"] = {"value": "unspecified", "source": "paper_silent"}
        key = {"paper_name": "fake", "fields": {
            "parameters.slow_window": {"value": 200, "page": 4},
            "parameters.fast_window": {"value": 1, "page": 4},           # wrong page
            "rebalance": {"value": "unspecified", "page": None},         # paper silent
            "costs.commission_bps": {"value": 10, "page": 7},            # extractor missed it
        }, "rules": []}
        r = scorer.score(key, doc)
        rows = {x["field"]: x for x in r["fields"]}
        self.assertTrue(rows["parameters.slow_window"]["value_match"])
        self.assertTrue(rows["parameters.slow_window"]["page_match"])
        self.assertFalse(rows["parameters.fast_window"]["page_match"])
        self.assertTrue(rows["rebalance"]["guessed_when_paper_silent"])
        self.assertTrue(rows["costs.commission_bps"]["missed_stated_value"])
        self.assertEqual(r["guesses_when_paper_silent"], 1)
        self.assertEqual(r["missed_stated_values"], 1)
        self.assertAlmostEqual(r["value_accuracy"], 2 / 4)

    def test_assumption_counts_as_unspecified(self):
        doc = make_doc()  # every value has source "assumption"
        key = {"fields": {"rebalance": {"value": "unspecified", "page": None}}}
        r = scorer.score(key, doc)
        self.assertEqual(r["value_accuracy"], 1.0)
        self.assertEqual(r["guesses_when_paper_silent"], 0)


if __name__ == "__main__":
    unittest.main()
