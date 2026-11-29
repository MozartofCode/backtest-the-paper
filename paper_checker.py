#!/usr/bin/env python3
"""Run the paper-checker engine from any folder.

    python3 /path/to/paper_checker.py run --strategy S.json --data prices.csv --out results.json

Same commands as `python3 -m engine ...` (see engine/__main__.py). Skills call this file
by its full path so they work inside a Claude Code plugin cache or a claude.ai sandbox.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
