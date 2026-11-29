"""Markdown tables of results, so report.md never contains hand-typed numbers."""
from __future__ import annotations

from typing import Optional

from .verdict import decide


def pct(x, digits=1) -> str:
    return "n/a" if x is None else f"{x * 100:.{digits}f}%"


def num(x, digits=2) -> str:
    return "n/a" if x is None else f"{x:.{digits}f}"


def cash_line(results: dict) -> str:
    c = results.get("cash_rate") or {"type": "constant", "annual": results.get("cash_rate_annual_assumed")}
    if c["type"] == "file":
        name = c["path"].replace("\\", "/").split("/")[-1]
        return (f"time-varying, from `{name}` (column {c['column']}, {c['units']}); average "
                f"{pct(c['average_annual_in_window'], 2)} per year over the test window.")
    return f"{pct(c['annual'], 2)} per year (fixed)."


def window_line(results: dict) -> list:
    bars = results.get("windows_in_bars")
    unit = results.get("window_unit", "trading_days")
    if not bars or (unit == "trading_days" and results.get("data_frequency", "daily") == "daily"):
        return []
    params = results.get("parameters", {})
    parts = [f"{k} {params.get(k)} {unit.replace('_', ' ')} = {v} bars" for k, v in bars.items()]
    return ["**Windows:** " + "; ".join(parts) + "."]


def portfolio_lines(results: dict) -> list:
    out = []
    if results.get("short_selling"):
        out.append(f"**Short selling:** yes; borrow fee {num(results.get('borrow_fee_bps_annual'), 0)} bps "
                   "a year on the short value.")
    if results.get("max_gross_leverage", 1) != 1:
        out.append(f"**Leverage cap:** total exposure (longs + shorts) at most "
                   f"{num(results['max_gross_leverage'], 2)}x capital; borrowed money costs the cash rate.")
    if results.get("universe_size", 0) > 10:
        out.append(f"**Universe:** {results['universe_size']} symbols.")
    if results.get("hurdle") == "zero":
        out.append("**Hurdle:** market-neutral long-short strategy, so it is judged on whether its "
                   "return is reliably above zero (Sharpe > 0, t-stat >= 2), not against buy-and-hold.")
    return out


def source_lines(results: dict) -> list:
    tags = {tag for f in results.get("data_files", []) for tag in f.get("source_tags", [])}
    if "YAHOO_FINANCE" in tags:
        return ["**Data source:** Yahoo Finance, downloaded with yfinance (unofficial; personal use). "
                "History may be shorter than the paper's sample; no delisted stocks."]
    return []


def render(results: dict, stress: Optional[dict]) -> str:
    s, b = results["strategy"], results["benchmark_buy_and_hold"]
    out = []
    if results.get("data_label") == "SYNTHETIC":
        out += ["> **" + results.get("warning", "SYNTHETIC DATA") + "**", ""]
    out += [
        f"**Test window:** {results['actual_period']['start']} to {results['actual_period']['end']} "
        f"({num(s['years'], 1)} years). Requested: {results['requested_period']['start']} to "
        f"{results['requested_period']['end']}.",
        f"**Trading cost assumed:** {num(results['cost_bps_per_unit_traded'], 1)} bps (hundredths of a percent) "
        "per unit traded.",
        f"**Cash rate assumed (also used in Sharpe):** {cash_line(results)}",
        f"**Price data:** {results.get('data_frequency', 'daily')} closes "
        f"({results.get('periods_per_year', 252)} periods per year used for volatility and Sharpe).",
        *window_line(results),
        *portfolio_lines(results),
        *source_lines(results),
        f"**Execution:** {results['execution']}.",
        "",
        f"| Measure | Strategy | Buy-and-hold {results['benchmark']} |",
        "|---|---|---|",
        f"| Growth of $1 | ${num(s['final_value_of_1'])} | ${num(b['final_value_of_1'])} |",
        f"| CAGR (yearly growth) | {pct(s['cagr'])} | {pct(b['cagr'])} |",
        f"| Volatility (yearly) | {pct(s['volatility'])} | {pct(b['volatility'])} |",
        f"| Sharpe ratio | {num(s['sharpe'])} | {num(b['sharpe'])} |",
        f"| t-statistic of average excess return | {num(s.get('t_stat_mean_excess_return'))} | "
        f"{num(b.get('t_stat_mean_excess_return'))} |",
        f"| Worst fall (max drawdown) | {pct(s['max_drawdown'])} | {pct(b['max_drawdown'])} |",
        f"| Worst fall: peak to bottom | {s['peak_date']} to {s['trough_date']} | "
        f"{b['peak_date']} to {b['trough_date']} |",
        f"| Recovered to old peak on | {s['recovery_date'] or 'not recovered in window'} | "
        f"{b['recovery_date'] or 'not recovered in window'} |",
        f"| Turnover per year | {pct(s['turnover_per_year'], 0)} | {pct(b['turnover_per_year'], 0)} |",
        f"| Number of trades | {s['number_of_trades']} | {b['number_of_trades']} |",
        f"| Average net exposure (longs minus shorts) | {pct(s['average_exposure'], 0)} | 100% |",
        f"| Average gross exposure (longs plus shorts) | {pct(s.get('average_gross_exposure', s['average_exposure']), 0)} | 100% |",
        "",
    ]
    if results.get("warnings"):
        out += ["**Engine warnings:**", ""] + [f"- {w}" for w in results["warnings"]] + [""]

    if stress:
        out += [
            "| Variation | Status | Strategy CAGR | Strategy Sharpe | Benchmark Sharpe | "
            "Worst fall | Clears hurdle? |",
            "|---|---|---|---|---|---|---|",
        ]
        for v in stress["variations"]:
            if v["status"] == "ran":
                vs, vb = v["strategy"], v["benchmark"]
                out.append(f"| {v['description']} | ran | {pct(vs['cagr'])} | {num(vs['sharpe'])} | "
                           f"{num(vb['sharpe'])} | {pct(vs['max_drawdown'])} | "
                           f"{'yes' if v.get('beats_hurdle', v.get('beats_benchmark_sharpe')) else 'no'}"
                           f"{' (info only)' if v['category'] == 'retail' else ''} |")
            else:
                out.append(f"| {v['description']} | {v['status']}: {v.get('reason', '')} | | | | | |")
        out.append("")

    d = decide(results, stress)
    out += [
        f"**Verdict (computed by fixed rules): {d['verdict'].upper()}** — {d['reason']}.",
        "",
        f"_Rules:_ {d['rules']}",
    ]
    return "\n".join(out) + "\n"
