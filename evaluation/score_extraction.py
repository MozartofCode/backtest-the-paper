"""Score extract-strategy against a hand-written answer key.

    python3 evaluation/score_extraction.py --key evaluation/answer_keys/<paper>.json \
        --strategy results/<paper>/strategy.extracted.json [--out score.json]

Use strategy.extracted.json (the raw extraction, saved before the user filled any gaps).
If you score strategy.json instead, values the user chose (source "assumption") are
treated as "unspecified", because the extractor did not take them from the paper.

Reports, per field: whether the value matches, whether the page matches, and whether
the extractor guessed a value the paper does not state (the worst kind of error).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Optional

UNSPEC = "unspecified"


def get_path(doc: dict, path: str) -> Optional[dict]:
    node: Any = doc
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    if path == "paper.publication_date":
        return {"value": node, "source": "paper" if node != UNSPEC else "paper_silent",
                "page": doc.get("paper", {}).get("publication_date_page")}
    return node if isinstance(node, dict) else {"value": node, "source": "paper"}


def norm(v: Any) -> Any:
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip().lower()
        try:
            return float(s)
        except ValueError:
            return s
    if isinstance(v, list):
        return sorted(str(norm(x)) for x in v)
    return v


def first_number(page: Any) -> Optional[str]:
    if page is None:
        return None
    m = re.findall(r"\d+", str(page))
    return m[0] if m else None


def score(key: dict, extracted: dict) -> dict:
    rows = []
    for path, exp in key["fields"].items():
        if exp.get("value") is None:
            continue  # not filled in by the key author
        node = get_path(extracted, path)
        if node is None:
            got_value, got_page, source = None, None, "missing"
        else:
            source = node.get("source", "paper")
            got_value = UNSPEC if source in ("assumption", "paper_silent") else node.get("value")
            got_page = node.get("page") if source == "paper" else None
        exp_unspec = norm(exp["value"]) == UNSPEC
        value_match = norm(got_value) == norm(exp["value"])
        if exp_unspec:
            page_match = got_page is None
        else:
            page_match = first_number(got_page) is not None and \
                first_number(got_page) == first_number(exp.get("page"))
        rows.append({
            "field": path,
            "expected_value": exp["value"],
            "extracted_value": got_value,
            "expected_page": exp.get("page"),
            "extracted_page": got_page,
            "value_match": value_match,
            "page_match": page_match,
            "guessed_when_paper_silent": exp_unspec and norm(got_value) != UNSPEC and source != "missing",
            "missed_stated_value": (not exp_unspec) and norm(got_value) == UNSPEC,
        })
    n = len(rows)
    return {
        "paper_name": key.get("paper_name"),
        "fields_scored": n,
        "value_accuracy": sum(r["value_match"] for r in rows) / n if n else None,
        "page_accuracy": sum(r["page_match"] for r in rows) / n if n else None,
        "guesses_when_paper_silent": sum(r["guessed_when_paper_silent"] for r in rows),
        "missed_stated_values": sum(r["missed_stated_value"] for r in rows),
        "rules_in_key": len([r for r in key.get("rules", []) if not str(r.get("plain_english", "")).startswith("FILL ME")]),
        "rules_extracted": len(extracted.get("rules", [])),
        "note": "Rule wording is not scored automatically; compare the rules lists by hand.",
        "fields": rows,
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--key", required=True)
    p.add_argument("--strategy", required=True)
    p.add_argument("--out")
    a = p.parse_args(argv)
    with open(a.key) as f:
        key = json.load(f)
    with open(a.strategy) as f:
        extracted = json.load(f)
    result = score(key, extracted)
    text = json.dumps(result, indent=2)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
