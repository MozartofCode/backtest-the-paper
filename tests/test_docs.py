"""Every relative link and image in the user-facing docs points to a real file."""
import os
import re
import unittest

from tests.helpers import ROOT

DOCS = ["README.md", "DATA.md", "LEARN.md", "STRATEGIES.md", "STATUS.md", "docs/WALKTHROUGH.md"]


class DocLinks(unittest.TestCase):
    def test_relative_links_exist(self):
        for doc in DOCS:
            path = os.path.join(ROOT, doc)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            for target in re.findall(r"\]\(([^)\s]+)\)", text):
                if re.match(r"^(https?:|mailto:|#)", target):
                    continue
                target = target.split("#")[0].split(":")[0]
                with self.subTest(doc=doc, link=target):
                    self.assertTrue(os.path.exists(os.path.join(os.path.dirname(path), target)),
                                    f"{doc} links to missing {target}")

    def test_walkthrough_covers_every_command(self):
        with open(os.path.join(ROOT, "docs", "WALKTHROUGH.md"), encoding="utf-8") as f:
            text = f.read()
        for cmd in ("test-paper", "extract-strategy", "check-feasibility", "run-backtest",
                    "stress-test", "report-card", "fetch-data", "inspect-data", "validate",
                    "check-data", "verdict", "tables", "synth"):
            self.assertIn(cmd, text)


if __name__ == "__main__":
    unittest.main()
