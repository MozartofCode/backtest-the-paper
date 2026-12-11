"""Command line for the paper-checker engine.

    python3 -m engine validate     --strategy S.json
    python3 -m engine inspect-data --data prices.csv [--data SPY=spy.csv ...]
    python3 -m engine check-data   --strategy S.json --data prices.csv [--data more.csv]
    python3 -m engine run        --strategy S.json --data prices.csv --out results.json
    python3 -m engine stress     --strategy S.json --data prices.csv --results results.json --out stress.json
    python3 -m engine tables     --strategy S.json --results results.json [--stress stress.json]
    python3 -m engine verdict    --results results.json [--stress stress.json]
    python3 -m engine synth      --out data/SYNTHETIC_prices.csv --symbols AAA,BBB --start 2005-01-01 --end 2020-12-31
    python3 -m engine fetch-data --symbols ^DJI,SPY --start 1990-01-01 --end 2020-12-31 --out data/yahoo.csv --accept-terms
                                 (OPTIONAL, needs `pip install yfinance`; see engine/fetch.py)

Data options (inspect-data, check-data, run, stress):
    --data FILE or --data SYMBOL=FILE   repeat for several files (see DATA.md)
    --dates mdy|dmy                     only needed if dates like 03/04/2020 are ambiguous
    --cash-rate-file FILE               date + annual rate in percent (e.g. a FRED T-bill
                                        download); needs cash_rate_annual = "from_file"
    --cash-rate-decimal                 the cash-rate file is in decimals (0.05 = 5%)

Exit code 0 = success, 1 = the request could not be completed (reason printed).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

from . import __version__
from .backtest import BacktestError, _parse, _parse_end, run_backtest
from .data import DataError, load_prices, load_rates
from .strategy import (StrategyError, check_runnable, file_sha256, find_unspecified,
                       load_strategy, runnable_errors, schema_errors)
from .stress import run_stress
from .synth import generate, write_csv
from .tables import render, run_summary, stress_summary
from .verdict import decide


def _write_json(path: str, obj: dict) -> None:
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def _read_json(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def _check_lock(strategy_path: str, results: dict) -> None:
    now = file_sha256(strategy_path)
    if results.get("strategy_sha256") != now:
        raise StrategyError(
            "strategy.json has changed since run-backtest produced results.json "
            f"(was {results.get('strategy_sha256', '?')[:12]}, now {now[:12]}). Rules may not be "
            "changed after seeing results. Restore the original file, or start a new "
            "results folder and disclose the change in the report.")


def _load_inputs(a):
    data = load_prices(a.data, date_order=a.dates)
    rates = (load_rates(a.cash_rate_file, decimal=a.cash_rate_decimal, date_order=a.dates)
             if a.cash_rate_file else None)
    return data, rates


LIST_LIMIT = 30  # longer symbol lists are cut in printed output, to keep it short


def _short(xs: list) -> list:
    xs = list(xs)
    return xs if len(xs) <= LIST_LIMIT else xs[:LIST_LIMIT] + [f"... and {len(xs) - LIST_LIMIT} more"]


def _brief_files(files: list) -> list:
    return [{k: (_short(v) if k == "symbols" else v) for k, v in f.items() if k != "sha256"}
            for f in files]


def _print_report(report: dict) -> None:
    print(json.dumps(report, indent=1))


def cmd_inspect_data(a) -> int:
    data, rates = _load_inputs(a)
    syms = data.symbols()
    report = {
        "data_label": "SYNTHETIC" if data.synthetic else "USER-SUPPLIED",
        "files": _brief_files(data.files),
        "symbol_count": len(syms),
        "symbols": [data.coverage(s) for s in syms[:LIST_LIMIT]],
        "warnings": data.warnings,
        "cash_rate_file": rates.info if rates else None,
    }
    if len(syms) > LIST_LIMIT:
        report["symbols_not_shown"] = len(syms) - LIST_LIMIT
    _print_report(report)
    return 0


def _check_same_inputs(results: dict, data, rates) -> None:
    """Stress tests must use exactly the data the backtest used."""
    before = sorted(f["sha256"] for f in results.get("data_files", []))
    now = sorted(f["sha256"] for f in data.files)
    if before != now:
        raise DataError("the price files differ from the ones run-backtest used; pass exactly "
                        "the same --data files (see data_files in results.json)")
    old_cash = results.get("cash_rate", {}).get("sha256")
    new_cash = rates.info["sha256"] if rates else None
    if old_cash != new_cash:
        raise DataError("the cash-rate file differs from the one run-backtest used; pass the "
                        "same --cash-rate-file (or none)")


def cmd_validate(a) -> int:
    s = load_strategy(a.strategy)
    report = {
        "file": a.strategy,
        "sha256": s.sha256,
        "schema_errors": schema_errors(s.doc),
        "unspecified_values": find_unspecified(s.doc) if isinstance(s.doc, dict) else [],
        "runnable_errors": runnable_errors(s.doc),
        "confirmed_by_user": bool(s.doc.get("confirmation", {}).get("confirmed_by_user")),
    }
    report["schema_valid"] = not report["schema_errors"]
    report["runnable"] = not report["runnable_errors"]
    print(json.dumps(report, indent=2))
    return 0 if report["schema_valid"] else 1


def cmd_check_data(a) -> int:
    s = load_strategy(a.strategy)
    data, rates = _load_inputs(a)
    syms = []
    uni = s.doc.get("universe", {}).get("value")
    bench = s.doc.get("benchmark", {}).get("value")
    if isinstance(uni, list):
        syms += uni
    elif uni == "all_in_data":
        syms += [x for x in data.symbols() if x != bench]
    if isinstance(bench, str) and bench not in ("unspecified", "equal_weight_universe"):
        syms.append(bench)
    start, end = s.doc["period"]["start"]["value"], s.doc["period"]["end"]["value"]
    report = {
        "data_label": "SYNTHETIC" if data.synthetic else "USER-SUPPLIED",
        "files": _brief_files(data.files),
        "warnings": data.warnings,
        "cash_rate_file": rates.info if rates else None,
        "symbols_in_data": _short(data.symbols()),
        "needed": [data.coverage(x) for x in list(dict.fromkeys(syms))[:LIST_LIMIT]],
        "needed_count": len(set(syms)),
        "paper_period": {"start": start, "end": end},
    }
    problems = [f"no data for {x}" for x in dict.fromkeys(syms) if x not in data.closes]
    if uni == "all_in_data":
        covs = [data.coverage(x) for x in syms if x in data.closes]
        last = max(c["last"] for c in covs) if covs else None
        first = min(c["first"] for c in covs) if covs else None
        report["universe_summary"] = {
            "symbols": len(covs),
            "start_after_first_date": sum(1 for c in covs if c["first"] > first) if covs else 0,
            "stop_before_last_date": sum(1 for c in covs if c["last"] < last) if covs else 0,
            "with_market_cap": sum(1 for x in syms if x in data.caps),
        }
        if covs and report["universe_summary"]["stop_before_last_date"] == 0 and len(covs) >= 20:
            problems.append("no stock stops trading before the end of the data: if the list is "
                            "today's stocks, results will have survivorship bias")
    if start != "unspecified" and end != "unspecified":
        ps, pe = _parse(start), _parse_end(end)
        for c in ([data.coverage(x) for x in dict.fromkeys(syms) if x in data.closes] if uni != "all_in_data"
                  else [data.coverage(bench)] if bench in data.closes else []):
            if c["available"]:
                if dt.date.fromisoformat(c["first"]) > ps:
                    problems.append(f"{c['symbol']} data starts {c['first']}, after paper start {ps}")
                if dt.date.fromisoformat(c["last"]) < pe:
                    problems.append(f"{c['symbol']} data ends {c['last']}, before paper end {pe}")
    cash = s.doc.get("cash_rate_annual", {}).get("value")
    if cash == "from_file" and not rates:
        problems.append('cash_rate_annual is "from_file" but no --cash-rate-file was given')
    if cash != "from_file" and rates:
        problems.append('a cash-rate file was given but cash_rate_annual is a fixed number; '
                        'set it to "from_file" (before any backtest) to use the file')
    if rates and start != "unspecified" and dt.date.fromisoformat(rates.info["first"]) > _parse(start):
        problems.append(f"cash-rate file starts {rates.info['first']}, after the paper start {start}")
    report["problems"] = problems
    _print_report(report)
    return 0


def cmd_run(a) -> int:
    s = load_strategy(a.strategy)
    check_runnable(s, allow_unconfirmed=a.allow_unconfirmed)
    data, rates = _load_inputs(a)
    res = run_backtest(s, data, start=a.start, end=a.end, include_curve=not a.no_curve,
                       cash_rates=rates)
    res = {
        "engine_version": __version__,
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "strategy_file": a.strategy,
        "strategy_sha256": s.sha256,
        "confirmed_by_user": s.confirmed,
        "data_files": data.files,
        "data_options": {"dates": a.dates, "cash_rate_file": a.cash_rate_file,
                         "cash_rate_decimal": a.cash_rate_decimal},
        **res,
    }
    if not s.confirmed:
        res["warnings"].insert(0, "run with --allow-unconfirmed: rules were NOT confirmed by a user")
    _write_json(a.out, res)
    print(f"[{res['data_label']}] wrote {a.out}")
    print(run_summary(res))
    return 0


def cmd_stress(a) -> int:
    s = load_strategy(a.strategy)
    results = _read_json(a.results)
    _check_lock(a.strategy, results)
    check_runnable(s, allow_unconfirmed=not results.get("confirmed_by_user", False))
    data, rates = _load_inputs(a)
    _check_same_inputs(results, data, rates)
    out = run_stress(s, data, results, cash_rates=rates)
    _write_json(a.out, out)
    print(f"[{out['data_label']}] wrote {a.out}")
    print(stress_summary(out))
    return 0


def cmd_tables(a) -> int:
    results = _read_json(a.results)
    if a.strategy:
        _check_lock(a.strategy, results)
    stress = _read_json(a.stress) if a.stress else None
    if stress and stress.get("strategy_sha256") != results.get("strategy_sha256"):
        raise StrategyError("stress.json was produced from a different strategy.json than results.json")
    sys.stdout.write(render(results, stress))
    return 0


def cmd_verdict(a) -> int:
    results = _read_json(a.results) if a.results and os.path.exists(a.results) else None
    stress = _read_json(a.stress) if a.stress and os.path.exists(a.stress) else None
    print(json.dumps(decide(results, stress), indent=2))
    return 0


def cmd_synth(a) -> int:
    if "SYNTHETIC" not in os.path.basename(a.out).upper():
        raise DataError("synthetic data file names must contain 'SYNTHETIC'")
    series = generate([x.strip() for x in a.symbols.split(",") if x.strip()],
                      dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end), seed=a.seed)
    d = os.path.dirname(a.out)
    if d:
        os.makedirs(d, exist_ok=True)
    write_csv(a.out, series)
    print(f"wrote SYNTHETIC prices to {a.out}")
    return 0


def cmd_fetch_data(a) -> int:
    from .fetch import NOTICE, FetchError, fetch, write
    print("NOTE: " + NOTICE, file=sys.stderr)
    if not a.accept_terms:
        print("ERROR: add --accept-terms to confirm personal, non-redistributed use of Yahoo "
              "Finance data (or download prices yourself; see DATA.md)", file=sys.stderr)
        return 1
    syms = [x.strip() for x in a.symbols.split(",") if x.strip()]
    if not syms:
        print("ERROR: give at least one symbol, e.g. --symbols ^DJI", file=sys.stderr)
        return 1
    if "SYNTHETIC" in os.path.basename(a.out).upper():
        print("ERROR: real downloaded data must not be named SYNTHETIC", file=sys.stderr)
        return 1
    try:
        series = fetch(syms, a.start, a.end, a.frequency)
    except FetchError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if not any(series.values()):
        print("ERROR: Yahoo returned no prices for any symbol; check the tickers and dates",
              file=sys.stderr)
        return 1
    summary = write(a.out, {s: r for s, r in series.items() if r},
                    {"requested": {"symbols": syms, "start": a.start, "end": a.end,
                                   "frequency": a.frequency}})
    for sym, info in summary["symbols"].items():
        print(f"{sym}: {info.get('rows', 0)} rows" +
              (f", {info['first']} to {info['last']}" if info.get("rows") else f" ({info.get('note')})"))
    missing = [s for s, r in series.items() if not r]
    for s in missing:
        print(f"{s}: no data returned (check the ticker)")
    print(f"wrote {a.out} (+ {os.path.basename(a.out)}.source.json)")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python3 -m engine", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="check a strategy.json against the schema")
    v.add_argument("--strategy", required=True)
    v.set_defaults(fn=cmd_validate)

    def data_args(parser):
        parser.add_argument("--data", required=True, action="append",
                            help="CSV file, or SYMBOL=file; repeat for several")
        parser.add_argument("--dates", choices=("mdy", "dmy"),
                            help="date order for ambiguous dates like 03/04/2020")
        parser.add_argument("--cash-rate-file", help="CSV of date + annual cash rate")
        parser.add_argument("--cash-rate-decimal", action="store_true",
                            help="cash-rate file uses decimals (0.05) instead of percent (5)")

    i = sub.add_parser("inspect-data", help="show how the price files were read")
    data_args(i)
    i.set_defaults(fn=cmd_inspect_data)

    c = sub.add_parser("check-data", help="report which needed symbols/dates the CSV covers")
    c.add_argument("--strategy", required=True)
    data_args(c)
    c.set_defaults(fn=cmd_check_data)

    r = sub.add_parser("run", help="run the backtest and write results.json")
    r.add_argument("--strategy", required=True)
    data_args(r)
    r.add_argument("--out", required=True)
    r.add_argument("--start", help="override start date YYYY-MM-DD")
    r.add_argument("--end", help="override end date YYYY-MM-DD")
    r.add_argument("--allow-unconfirmed", action="store_true",
                   help="tests/demos only: run even if the user has not confirmed the rules")
    r.add_argument("--no-curve", action="store_true", help="omit the daily equity curve")
    r.set_defaults(fn=cmd_run)

    s = sub.add_parser("stress", help="rerun under varied costs, parameters and periods")
    s.add_argument("--strategy", required=True)
    data_args(s)
    s.add_argument("--results", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_stress)

    t = sub.add_parser("tables", help="print markdown tables for report.md")
    t.add_argument("--results", required=True)
    t.add_argument("--stress")
    t.add_argument("--strategy", help="if given, refuse when the strategy changed since the run")
    t.set_defaults(fn=cmd_tables)

    vd = sub.add_parser("verdict", help="print the rule-based verdict as JSON")
    vd.add_argument("--results")
    vd.add_argument("--stress")
    vd.set_defaults(fn=cmd_verdict)

    g = sub.add_parser("synth", help="write SYNTHETIC random-walk prices for demos/tests")
    g.add_argument("--out", required=True)
    g.add_argument("--symbols", required=True, help="comma-separated, e.g. AAA,BBB,CCC")
    g.add_argument("--start", required=True)
    g.add_argument("--end", required=True)
    g.add_argument("--seed", type=int, default=42)
    g.set_defaults(fn=cmd_synth)

    fd = sub.add_parser("fetch-data", help="OPTIONAL: download prices from Yahoo Finance (needs yfinance)")
    fd.add_argument("--symbols", required=True, help="comma-separated Yahoo tickers, e.g. ^DJI,SPY")
    fd.add_argument("--start", required=True)
    fd.add_argument("--end", required=True)
    fd.add_argument("--out", required=True)
    fd.add_argument("--frequency", choices=("daily", "weekly", "monthly"), default="daily")
    fd.add_argument("--accept-terms", action="store_true",
                    help="confirm personal, non-redistributed use of Yahoo Finance data")
    fd.set_defaults(fn=cmd_fetch_data)

    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except (StrategyError, DataError, BacktestError, FileNotFoundError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
