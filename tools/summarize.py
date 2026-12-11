"""Summarize every tested paper from its result files. Every number comes from those files.

    python3 tools/summarize.py

Reads results/<paper>/strategy.json, results.json, stress.json and report.md (plus
results/<paper>-cost5bps/results.json for the preregistered low-cost run) and writes:
- results/summary.xlsx: one row per paper, and a sheet with every stress variation;
- docs/results/*.png: equity curve and drawdown per paper, and a bar chart of after-cost
  CAGR minus benchmark CAGR;
- the results section of README.md, between the results markers.

Fails loudly if a result file is missing or a report's verdict disagrees with the engine.
The xlsx needs `openpyxl` and the charts need `matplotlib`
(`pip install -r tools/requirements-summary.txt`); the engine itself needs neither.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.tables import num, pct  # noqa: E402
from engine.verdict import COUNTED, decide  # noqa: E402

START, END = "<!-- results:start -->", "<!-- results:end -->"
LOW_COST_SUFFIX = "-cost5bps"
NOTICE = "Education only, not financial advice."

# How each data source is credited (terms checked in data/SOURCES.md): short form for
# charts, long form for the README.
CITATIONS = {
    "KEN_FRENCH_DATA_LIBRARY": ("Kenneth R. French Data Library",
                                "[Kenneth R. French Data Library]"
                                "(https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), "
                                "returns built from CRSP data; cited as the library asks"),
    "YAHOO_FINANCE": ("Yahoo Finance",
                      "Yahoo Finance (downloaded with `yfinance`); the prices belong to their providers "
                      "and appear here only as charts, the data itself is not redistributed"),
    "FRED": ("FRED",
             "[FRED](https://fred.stlouisfed.org/), Federal Reserve Bank of St. Louis "
             "(3-month Treasury bill rate)"),
}


def _source_tags(row: dict) -> List[str]:
    """Source tags of every file a result used: price files, plus the cash-rate file
    (tagged by the folder it came from)."""
    r = row["results"] or {}
    tags = [t for f in r.get("data_files", []) for t in f.get("source_tags", [])]
    cash = (r.get("cash_rate") or {}).get("path", "") if isinstance(r.get("cash_rate"), dict) else ""
    if "/fred/" in "/" + cash:
        tags.append("FRED")
    elif "/french/" in "/" + cash:
        tags.append("KEN_FRENCH_DATA_LIBRARY")
    return list(dict.fromkeys(tags))


def chart_credit(rows: List[dict]) -> str:
    if any(r["synthetic"] for r in rows):
        return "SYNTHETIC data (random prices)"
    names = [CITATIONS[t][0] if t in CITATIONS else "user-supplied data"
             for r in rows for t in _source_tags(r)]
    return "Data: " + "; ".join(dict.fromkeys(names)) if names else ""


class SummaryError(Exception):
    pass


def _load(path: str):
    if not os.path.exists(path):
        raise SummaryError(f"missing result file: {os.path.relpath(path, ROOT)}")
    with open(path, encoding="utf-8") as f:
        return json.load(f) if path.endswith(".json") else f.read()


def _report_field(report: str, label: str, path: str) -> str:
    m = re.search(r"\*\*" + re.escape(label) + r":\*\*\s*(.+?)(?:\n\n|\Z)", report, re.S)
    if not m:
        raise SummaryError(f"{path}: no '**{label}:**' line")
    return " ".join(m.group(1).split())


def _tested(report: str, path: str) -> str:
    m = re.search(r"Tested rule:\s*(.+?)(?:\n\n|\Z)", report, re.S)
    if not m:
        raise SummaryError(f"{path}: no 'Tested rule:' line under the title")
    return " ".join(m.group(1).split()).rstrip(".")


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _verdict(report: str, path: str) -> str:
    m = re.search(r"^## Verdict:\s*(.+)$", report, re.M)
    if not m:
        raise SummaryError(f"{path}: no '## Verdict:' heading")
    return m.group(1).strip().lower()


def _caveats(report: str) -> List[str]:
    m = re.search(r"^## Things to keep in mind\n(.+?)(?=^## |\Z)", report, re.M | re.S)
    out = []
    for item in re.findall(r"^- (.+?)(?=^- |\Z)", m.group(1) if m else "", re.M | re.S):
        item = " ".join(item.replace("**", "").split())
        first = re.split(r"(?<=[a-z0-9)%])\. ", item)[0].rstrip(".,: ")
        out.append(first if len(first) <= 140 else first[:137].rsplit(" ", 1)[0] + "...")
    return out


PARTICLES = {"de", "van", "von", "der", "den", "le", "la", "di", "da", "du"}


def _surname(full: str) -> str:
    """Last name, keeping particles: 'Werner F. M. De Bondt' -> 'De Bondt'."""
    words = full.split()
    k = len(words) - 1
    while k > 0 and words[k - 1].lower() in PARTICLES:
        k -= 1
    return " ".join(words[k:])


def _citation(strategy: dict) -> str:
    paper = strategy["paper"]
    names = [_surname(a) for a in paper.get("authors", [])]
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " & " + names[-1] if names else paper["title"]
    year = str(paper.get("publication_date", ""))[:4]
    return f"{who} ({year})" if year.isdigit() else who


def paper_dirs(results_dir: str) -> List[str]:
    out = []
    for name in sorted(os.listdir(results_dir)):
        d = os.path.join(results_dir, name)
        if (os.path.isdir(d) and not name.startswith("demo-") and not name.endswith(LOW_COST_SUFFIX)
                and os.path.exists(os.path.join(d, "strategy.json"))):
            out.append(d)
    if not out:
        raise SummaryError(f"no paper folders with a strategy.json in {results_dir}")
    return out


def _order(row: dict):
    # backtested papers first, then the rest; each group by year
    year = str(row["strategy"]["paper"].get("publication_date", ""))[:4]
    return (row["results"] is None, year, row["name"])


def collect(results_dir: str) -> List[dict]:
    rows = []
    for d in paper_dirs(results_dir):
        name = os.path.basename(d)
        strategy = _load(os.path.join(d, "strategy.json"))
        report = _load(os.path.join(d, "report.md"))
        rp = os.path.relpath(os.path.join(d, "report.md"), ROOT)
        claim = _report_field(report, "Paper's claim", rp)
        row = {"name": name, "paper": _citation(strategy), "title": strategy["paper"]["title"],
               "claim": claim[:1].upper() + claim[1:], "tested": _cap(_tested(report, rp)),
               "caveats": _caveats(report), "report": os.path.relpath(os.path.join(d, "report.md"), ROOT),
               "strategy": strategy, "results": None, "stress": None, "low_cost": None}
        verdict = _verdict(report, rp)
        if verdict != "could not test":
            row["results"] = _load(os.path.join(d, "results.json"))
            row["stress"] = _load(os.path.join(d, "stress.json"))
            low = d + LOW_COST_SUFFIX
            if os.path.isdir(low):
                row["low_cost"] = _load(os.path.join(low, "results.json"))
        engine_verdict = decide(row["results"], row["stress"])["verdict"]
        if engine_verdict != verdict:
            raise SummaryError(f"{rp} says '{verdict}' but the engine computes '{engine_verdict}' "
                               "from the result files")
        row["verdict"] = verdict
        row["synthetic"] = bool(row["results"] and row["results"].get("data_label") == "SYNTHETIC")
        rows.append(row)
    return sorted(rows, key=_order)


# ---------- numbers per paper (all read from the files) ----------

def _cost_variations(stress: dict) -> List[dict]:
    return [v for v in stress["variations"] if v["category"] == "costs" and v["id"].startswith("cost_")
            and v["status"] == "ran"]


def metrics(row: dict) -> Dict[str, Optional[float]]:
    r = row["results"]
    if not r:
        return {}
    s, b = r["strategy"], r["benchmark_buy_and_hold"]
    m = {"cagr": s["cagr"], "bench_cagr": b["cagr"], "sharpe": s["sharpe"], "bench_sharpe": b["sharpe"],
         "max_drawdown": s["max_drawdown"], "bench_max_drawdown": b["max_drawdown"],
         "turnover": s["turnover_per_year"], "excess_cagr": s["cagr"] - b["cagr"],
         "cost_bps": r["cost_bps_per_unit_traded"],
         "low_cost_cagr": row["low_cost"]["strategy"]["cagr"] if row["low_cost"] else None,
         "low_cost_bps": row["low_cost"]["cost_bps_per_unit_traded"] if row["low_cost"] else None}
    costs = _cost_variations(row["stress"])
    if costs:
        top = max(costs, key=lambda v: v["changes"]["cost_bps"])
        m.update(top_cost_bps=top["changes"]["cost_bps"], top_cost_cagr=top["strategy"]["cagr"],
                 top_cost_sharpe=top["strategy"]["sharpe"], top_cost_bench_sharpe=top["benchmark"]["sharpe"])
    return m


def after_costs_text(row: dict) -> str:
    m = metrics(row)
    if not m:
        return "n/a"
    out = f"CAGR minus benchmark {pct(m['excess_cagr'])} ({num(m['cost_bps'], 0)} bps costs)"
    if m.get("low_cost_cagr") is not None:
        out += f"; low-cost run ({num(m['low_cost_bps'], 0)} bps): CAGR {pct(m['low_cost_cagr'])}"
    if "top_cost_bps" in m:
        out += (f"; at {num(m['top_cost_bps'], 0)} bps: Sharpe {num(m['top_cost_sharpe'])} "
                f"vs {num(m['top_cost_bench_sharpe'])}")
    return out


def after_publication_text(row: dict) -> str:
    if not row["stress"]:
        return "n/a"
    for v in row["stress"]["variations"]:
        if v["id"] in ("post_publication", "publication_split"):
            if v["status"] != "ran":
                return f"skipped: {v.get('reason', v['status'])}"
            return (f"Sharpe {num(v['strategy']['sharpe'])} vs {num(v['benchmark']['sharpe'])} "
                    f"({v['period']['start']} to {v['period']['end']}); "
                    f"{'clears' if v.get('beats_hurdle') else 'misses'} hurdle")
    return "not run"


def period_text(row: dict) -> str:
    r = row["results"]
    return f"{r['actual_period']['start']} to {r['actual_period']['end']}" if r else "n/a"


def data_text(row: dict) -> str:
    r = row["results"]
    if not r:
        return "n/a"
    tags = sorted({t for f in r.get("data_files", []) for t in f.get("source_tags", [])})
    return r.get("data_label", "") + (f" ({', '.join(tags)})" if tags else "")


# ---------- README section ----------

def _md(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def readme_section(rows: List[dict], charts_rel: str, xlsx_rel: str, index_path: Optional[str]) -> str:
    counts = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    tested_n = sum(1 for r in rows if r["results"])
    pending = len(_not_run(rows, index_path))
    tally = (f"{tested_n} backtested, {counts.get('could not test', 0)} could not be tested"
             + (f", {pending} not run yet" if pending else "") + ".")
    out = [START, "", "## Results: the ten-paper study", "", f"**So far:** {tally}", "",
           f"Generated by `tools/summarize.py` from the files in `results/`; no number here is typed by "
           f"hand. Settings were fixed in advance in [PREREGISTRATION.md](PREREGISTRATION.md). "
           f"Spreadsheet with every stress variation: [{os.path.basename(xlsx_rel)}]({xlsx_rel}).", ""]
    if any(r["synthetic"] for r in rows):
        out += ["> **Rows marked SYNTHETIC use random prices and say nothing about real markets.**", ""]
    # 1. short table everyone can read
    out += ["| Paper | Verdict | What was tested | Years | Yearly growth (buy-and-hold) | "
            "Sharpe ratio (buy-and-hold) | Worst fall (buy-and-hold) |",
            "|---|---|---|---|---|---|---|"]
    for r in rows:
        m = metrics(r)
        label = " **SYNTHETIC**" if r["synthetic"] else ""
        per = r["results"]["actual_period"] if r["results"] else None
        years = f"{per['start'][:4]}–{per['end'][:4]}" if per else "n/a"
        cells = [f"[{r['paper']}]({r['report']}){label}", f"**{r['verdict']}**", r["tested"], years]
        if m:
            cells += [f"{pct(m['cagr'])} ({pct(m['bench_cagr'])})", f"{num(m['sharpe'])} ({num(m['bench_sharpe'])})",
                      f"{pct(m['max_drawdown'])} ({pct(m['bench_max_drawdown'])})"]
        else:
            cells += ["n/a"] * 3
        out.append("| " + " | ".join(_md(c) for c in cells) + " |")
    out += ["", "Yearly growth is after trading costs. The Sharpe ratio is return per unit of risk "
            "above the cash rate; higher is better. Each paper's name links to its full report.", ""]

    # 2. every column, folded away
    out += ["<details>", "<summary>Full table: claim, turnover, costs, after publication, caveats</summary>", "",
            "| Paper | Claim | What was tested | Period | CAGR | Benchmark CAGR | Sharpe (benchmark) | "
            "Max drawdown | Turnover / year | After costs | After publication | Verdict | Caveats |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        m = metrics(r)
        label = " **SYNTHETIC**" if r["synthetic"] else ""
        cells = [f"[{r['paper']}]({r['report']}){label}", r["claim"], r["tested"], period_text(r)]
        if m:
            cells += [pct(m["cagr"]), pct(m["bench_cagr"]), f"{num(m['sharpe'])} ({num(m['bench_sharpe'])})",
                      pct(m["max_drawdown"]), pct(m["turnover"], 0)]
        else:
            cells += ["n/a"] * 5
        cells += [after_costs_text(r), after_publication_text(r), f"**{r['verdict']}**",
                  "; ".join(r["caveats"]) or "see report"]
        out.append("| " + " | ".join(_md(c) for c in cells) + " |")
    out += ["", "CAGR = yearly growth after costs. After costs: strategy CAGR minus benchmark CAGR at "
            "the base cost, then the preregistered low-cost run, then the Sharpe ratio at the highest "
            "stress cost.", "", "</details>", ""]
    tested = [r for r in rows if r["results"]]
    if tested:
        out += [f"![After-cost CAGR minus benchmark CAGR]({charts_rel}/after_cost_excess_cagr.png)", ""]
        for r in tested:
            tag = " (SYNTHETIC)" if r["synthetic"] else ""
            out += [f"**{r['paper']}{tag}**", "",
                    f"![{r['paper']} growth of $1]({charts_rel}/equity_{r['name']}.png) "
                    f"![{r['paper']} drawdown]({charts_rel}/drawdown_{r['name']}.png)", ""]
    out += ["### Limits of these results", ""]
    out += ["**What changed from each paper** (from each `strategy.json`):", ""]
    for r in rows:
        s = r["strategy"]
        assumed = _assumption_fields(s)
        out.append(f"- **{r['paper']}**: " + " ".join(f"{x}" for x in s.get("unsupported_features", []))
                   + (f" Choices not from the paper: {', '.join(assumed)}." if assumed else ""))
    out += ["", "**Could not be tested or not run yet:**", ""]
    lines = [f"- {r['paper']}: could not test (see [report]({r['report']}))."
             for r in rows if r["verdict"] == "could not test"]
    lines += [f"- {x}" for x in _not_run(rows, index_path)]
    out += (lines or ["- none"]) + [""]
    out += ["**Data sources and dates** (details and terms in [data/SOURCES.md](data/SOURCES.md)):", ""]
    for r in tested:
        files = ", ".join(_file_text(f) for f in r["results"].get("data_files", []))
        out.append(f"- **{r['paper']}**: {files}; test window {period_text(r)}.")
    used = list(dict.fromkeys(t for r in tested for t in _source_tags(r)))
    if used:
        out += ["", "**Data credits:**", ""]
        out += [f"- {CITATIONS[t][1]}." if t in CITATIONS else f"- {t}: user-supplied data." for t in used]
    out += ["", NOTICE, "", END]
    return "\n".join(out) + "\n"


def _assumption_fields(s: dict, prefix: str = "") -> List[str]:
    found = []
    for k, v in s.items():
        if k in ("paper", "confirmation", "rules", "unsupported_features"):
            continue
        if isinstance(v, dict) and v.get("source") == "assumption":
            found.append(prefix + k)
        elif isinstance(v, dict) and "source" not in v:
            found += _assumption_fields(v, prefix + k + ".")
    return found


def _file_text(f: dict) -> str:
    path = f["path"]
    tags = ", ".join(f.get("source_tags", [])) or "user-supplied"
    meta = path + ".source.json"
    when = ""
    full = path if os.path.isabs(path) else os.path.join(ROOT, path)
    if os.path.exists(full + ".source.json"):
        with open(full + ".source.json") as fh:
            when = ", downloaded " + json.load(fh).get("downloaded_at", "")[:10]
    return f"`{path}` ({tags}{when})"


def _not_run(rows: List[dict], index_path: Optional[str]) -> List[str]:
    if not index_path or not os.path.exists(index_path):
        return []
    done = [(r["strategy"]["paper"]["authors"][0].split()[-1] if r["strategy"]["paper"]["authors"] else "",
             str(r["strategy"]["paper"].get("publication_date", ""))[:4]) for r in rows]
    out = []
    with open(index_path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|[^|]*\|[^|]*\|\s*([^|]+?)\s*\|\s*$", line)
            if not m:
                continue
            cite = m.group(2)
            if any(name and name in cite and year in cite for name, year in done):
                continue
            mm = re.match(r"^(.*?\(\d{4}\))", cite)
            short = mm.group(1) if mm else cite  # authors and year
            status = re.sub(r"\*\*", "", m.group(3)).split(":")[0]
            out.append(f"Paper {m.group(1)}, {short}: not run yet ({status}).")
    return out


def update_readme(path: str, section: str) -> None:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if START in text and END in text:
        text = text[:text.index(START)] + section.rstrip("\n") + text[text.index(END) + len(END):]
    else:
        anchor = "## Use it in the Claude app"
        if anchor not in text:
            raise SummaryError(f"{path}: no results markers and no '{anchor}' heading to insert before")
        text = text.replace(anchor, section + "\n" + anchor, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ---------- spreadsheet ----------

def write_xlsx(rows: List[dict], path: str) -> None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError:
        raise SummaryError("openpyxl is needed for the spreadsheet: pip install -r tools/requirements-summary.txt")
    wb = Workbook()
    ws = wb.active
    ws.title = "Papers"
    head = ["Paper", "Data", "Claim", "What was tested", "Period", "CAGR", "Benchmark CAGR", "Sharpe",
            "Benchmark Sharpe", "Max drawdown", "Benchmark max drawdown", "Turnover per year",
            "Base cost (bps)", "CAGR minus benchmark (after base cost)", "Low-cost run cost (bps)",
            "Low-cost run CAGR", "Highest stress cost (bps)", "Sharpe at highest stress cost",
            "Result after publication", "Verdict", "Caveats", "Report"]
    ws.append(head)
    pct_cols = {"CAGR", "Benchmark CAGR", "Max drawdown", "Benchmark max drawdown", "Turnover per year",
                "CAGR minus benchmark (after base cost)", "Low-cost run CAGR"}
    for r in rows:
        m = metrics(r)
        ws.append([r["paper"] + (" (SYNTHETIC)" if r["synthetic"] else ""), data_text(r), r["claim"],
                   r["tested"], period_text(r), m.get("cagr"), m.get("bench_cagr"), m.get("sharpe"),
                   m.get("bench_sharpe"), m.get("max_drawdown"), m.get("bench_max_drawdown"),
                   m.get("turnover"), m.get("cost_bps"), m.get("excess_cagr"), m.get("low_cost_bps"),
                   m.get("low_cost_cagr"), m.get("top_cost_bps"), m.get("top_cost_sharpe"),
                   after_publication_text(r), r["verdict"], "; ".join(r["caveats"]), r["report"]])
    _format(ws, head, pct_cols, Font)

    vs = wb.create_sheet("Stress variations")
    head2 = ["Paper", "Data", "Variation id", "Category", "Description", "Status", "Reason", "Period",
             "Strategy CAGR", "Strategy Sharpe", "Benchmark Sharpe", "Strategy max drawdown",
             "Clears hurdle", "Counted in verdict"]
    vs.append(head2)
    for r in rows:
        for v in (r["stress"] or {}).get("variations", []):
            ran = v["status"] == "ran"
            per = v.get("period") or {}
            vs.append([r["paper"], data_text(r), v["id"], v["category"], v["description"], v["status"],
                       v.get("reason", ""), f"{per.get('start', '')} to {per.get('end', '')}" if per else "",
                       v["strategy"]["cagr"] if ran else None, v["strategy"]["sharpe"] if ran else None,
                       v["benchmark"]["sharpe"] if ran else None, v["strategy"]["max_drawdown"] if ran else None,
                       (bool(v.get("beats_hurdle", v.get("beats_benchmark_sharpe"))) if ran else None),
                       v["category"] in COUNTED])
    _format(vs, head2, {"Strategy CAGR", "Strategy max drawdown"}, Font)
    notes = wb.create_sheet("Notes")
    for line in ["Generated by tools/summarize.py from results/*/results.json, stress.json and report.md.",
                 "No number is typed by hand. Rows marked SYNTHETIC use random prices.",
                 "Settings fixed in advance: PREREGISTRATION.md. Data sources: data/SOURCES.md.", NOTICE]:
        notes.append([line])
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wb.save(path)


def _format(ws, head, pct_cols, Font):
    for c in ws[1]:
        c.font = Font(bold=True)
    for i, h in enumerate(head, 1):
        col = ws.cell(row=1, column=i).column_letter
        ws.column_dimensions[col].width = 14 if i > 4 else 30
        fmt = "0.0%" if h in pct_cols else ("0.00" if "Sharpe" in h else None)
        if fmt:
            for cell in ws[col][1:]:
                cell.number_format = fmt
    ws.freeze_panes = "B2"


# ---------- charts ----------

def write_charts(rows: List[dict], outdir: str) -> List[str]:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import datetime as dt
    except ImportError:
        raise SummaryError("matplotlib is needed for the charts: pip install -r tools/requirements-summary.txt")
    os.makedirs(outdir, exist_ok=True)
    written = []
    tested = [r for r in rows if r["results"]]
    for r in tested:
        curve = r["results"].get("equity_curve")
        if not curve:
            raise SummaryError(f"results/{r['name']}/results.json has no equity curve (run without --no-curve)")
        cols = curve["columns"]
        di, si, bi = cols.index("date"), cols.index("strategy"), cols.index("benchmark")
        dates = [dt.date.fromisoformat(x[di]) for x in curve["rows"]]
        strat = [x[si] for x in curve["rows"]]
        bench = [x[bi] for x in curve["rows"]]
        tag = " — SYNTHETIC DATA" if r["synthetic"] else ""
        bname = r["results"]["benchmark"]
        bname = "Equal-weight universe" if bname == "equal_weight_universe" else f"Buy-and-hold {bname}"

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(dates, strat, label="Strategy", color="#1f5fa8", lw=1.2)
        ax.plot(dates, bench, label=bname, color="#9a9a9a", lw=1.2)
        ax.set_yscale("log")
        ax.set_title(f"{r['paper']}: growth of $1, after costs{tag}", fontsize=10)
        ax.set_ylabel("Value of $1 (log scale)")
        ax.legend(frameon=False, fontsize=9)
        ax.grid(alpha=0.25)
        written.append(_save(fig, plt, os.path.join(outdir, f"equity_{r['name']}.png"), chart_credit([r])))

        fig, ax = plt.subplots(figsize=(8, 3))
        for series, label, color in ((strat, "Strategy", "#1f5fa8"), (bench, bname, "#9a9a9a")):
            peak, dd = 0.0, []
            for v in series:
                peak = max(peak, v)
                dd.append(v / peak - 1 if peak > 0 else 0.0)
            ax.plot(dates, [x * 100 for x in dd], label=label, color=color, lw=1)
        ax.set_title(f"{r['paper']}: fall from previous peak{tag}", fontsize=10)
        ax.set_ylabel("Drawdown (%)")
        ax.legend(frameon=False, fontsize=9, loc="lower left")
        ax.grid(alpha=0.25)
        written.append(_save(fig, plt, os.path.join(outdir, f"drawdown_{r['name']}.png"), chart_credit([r])))

    if tested:
        fig, ax = plt.subplots(figsize=(8, 0.6 * len(tested) + 1.5))
        labels = [r["paper"] + (" (SYNTHETIC)" if r["synthetic"] else "") for r in tested]
        vals = [metrics(r)["excess_cagr"] * 100 for r in tested]
        ax.barh(labels, vals, color=["#2e7d4f" if v >= 0 else "#b03a2e" for v in vals])
        for y, v in enumerate(vals):
            ax.text(v, y, f" {v:+.1f} pts ", va="center", ha="left" if v >= 0 else "right", fontsize=9)
        ax.axvline(0, color="black", lw=0.8)
        ax.invert_yaxis()
        ax.set_xlabel("Strategy CAGR minus benchmark CAGR, after costs (percentage points)")
        ax.set_title("After-cost yearly growth compared with the benchmark", fontsize=10)
        lo, hi = min(vals + [0]), max(vals + [0])
        pad = (hi - lo) * 0.25 or 1
        ax.set_xlim(lo - pad, hi + pad)
        written.append(_save(fig, plt, os.path.join(outdir, "after_cost_excess_cagr.png"), chart_credit(tested)))
    return written


def _save(fig, plt, path, credit=""):
    fig.text(0.99, 0.01, NOTICE, ha="right", va="bottom", fontsize=7, color="#666666")
    if credit:
        fig.text(0.01, 0.01, credit, ha="left", va="bottom", fontsize=7, color="#666666")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=120, metadata={"Software": None})
    plt.close(fig)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Summarize tested papers from their result files.")
    ap.add_argument("--results", default=os.path.join(ROOT, "results"))
    ap.add_argument("--xlsx", default=os.path.join(ROOT, "results", "summary.xlsx"))
    ap.add_argument("--charts", default=os.path.join(ROOT, "docs", "results"))
    ap.add_argument("--readme", default=os.path.join(ROOT, "README.md"))
    ap.add_argument("--index", default=os.path.join(ROOT, "papers", "INDEX.md"))
    a = ap.parse_args(argv)
    try:
        rows = collect(a.results)
        base = os.path.dirname(os.path.abspath(a.readme))
        section = readme_section(rows, os.path.relpath(a.charts, base).replace(os.sep, "/"),
                                 os.path.relpath(a.xlsx, base).replace(os.sep, "/"), a.index)
        write_xlsx(rows, a.xlsx)
        charts = write_charts(rows, a.charts)
        update_readme(a.readme, section)
    except SummaryError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(f"{len(rows)} paper(s): wrote {os.path.relpath(a.xlsx, ROOT)}, {len(charts)} chart(s) in "
          f"{os.path.relpath(a.charts, ROOT)}, and the results section of {os.path.relpath(a.readme, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
