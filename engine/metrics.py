"""Performance metrics. See LEARN.md for plain-language explanations."""
from __future__ import annotations

import datetime as dt
import math
from typing import List, Sequence

TRADING_DAYS = 252


def daily_returns(equity: Sequence[float]) -> List[float]:
    # after a total loss the value stays at 0: count those periods as 0% return
    return [equity[i] / equity[i - 1] - 1.0 if equity[i - 1] > 0 else 0.0
            for i in range(1, len(equity))]


def years_between(first: dt.date, last: dt.date) -> float:
    return (last - first).days / 365.25


def cagr(equity: Sequence[float], first: dt.date, last: dt.date) -> float:
    """Compound annual growth rate: the steady yearly return that turns the
    starting value into the final value over the same number of years."""
    years = years_between(first, last)
    if years <= 0:
        return float("nan")
    return (equity[-1] / equity[0]) ** (1.0 / years) - 1.0


def _stdev(xs: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return float("nan")
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


PERIODS_PER_YEAR = {"daily": 252, "weekly": 52, "monthly": 12}


def volatility(returns: Sequence[float], periods_per_year: int = TRADING_DAYS) -> float:
    """Annualised standard deviation of returns (sample stdev x sqrt(periods per year):
    252 for daily data, 52 weekly, 12 monthly)."""
    return _stdev(returns) * math.sqrt(periods_per_year)


def daily_rate(annual_rate: float, periods_per_year: int = TRADING_DAYS) -> float:
    """Annual rate -> rate per period (per day for daily data)."""
    return (1.0 + annual_rate) ** (1.0 / periods_per_year) - 1.0


def sharpe(returns: Sequence[float], cash_rate_annual, periods_per_year: int = TRADING_DAYS) -> float:
    """(mean return - cash rate per period) / stdev of excess return, x sqrt(periods per year).
    cash_rate_annual is one annual rate, or a list with the annual rate for each period."""
    if isinstance(cash_rate_annual, (list, tuple)):
        rfs = [daily_rate(r, periods_per_year) for r in cash_rate_annual]
    else:
        rfs = [daily_rate(cash_rate_annual, periods_per_year)] * len(returns)
    excess = [r - rf for r, rf in zip(returns, rfs)]
    sd = _stdev(excess)
    if not sd or math.isnan(sd):
        return float("nan")
    return (sum(excess) / len(excess)) / sd * math.sqrt(periods_per_year)


def t_stat(returns: Sequence[float], cash_rate_annual, periods_per_year: int = TRADING_DAYS) -> float:
    """t-statistic of the mean excess return per period: mean / (stdev / sqrt(n)).
    Above about 2 is the usual bar for "unlikely to be luck" in papers."""
    if isinstance(cash_rate_annual, (list, tuple)):
        rfs = [daily_rate(r, periods_per_year) for r in cash_rate_annual]
    else:
        rfs = [daily_rate(cash_rate_annual, periods_per_year)] * len(returns)
    excess = [r - rf for r, rf in zip(returns, rfs)]
    sd = _stdev(excess)
    if not sd or math.isnan(sd):
        return float("nan")
    return (sum(excess) / len(excess)) / (sd / math.sqrt(len(excess)))


def max_drawdown(equity: Sequence[float], dates: Sequence[dt.date]) -> dict:
    """Largest fall from a previous peak, as a negative fraction (-0.25 = -25%)."""
    peak = equity[0]
    peak_i = 0
    worst = 0.0
    worst_peak_i = worst_trough_i = 0
    for i, v in enumerate(equity):
        if v > peak:
            peak, peak_i = v, i
        dd = v / peak - 1.0
        if dd < worst:
            worst, worst_peak_i, worst_trough_i = dd, peak_i, i
    recovery = None
    if worst < 0:
        for j in range(worst_trough_i, len(equity)):
            if equity[j] >= equity[worst_peak_i]:
                recovery = dates[j].isoformat()
                break
    return {
        "max_drawdown": worst,
        "peak_date": dates[worst_peak_i].isoformat(),
        "trough_date": dates[worst_trough_i].isoformat(),
        "recovery_date": recovery,
    }


def summarize(equity: Sequence[float], dates: Sequence[dt.date], cash_rate_annual,
              total_turnover: float, n_trades: int, avg_exposure: float,
              periods_per_year: int = TRADING_DAYS, avg_gross: float = None) -> dict:
    """cash_rate_annual: one annual rate, or a list (one annual rate per period).
    avg_exposure is the average net exposure (longs minus shorts); avg_gross the
    average of longs plus |shorts|."""
    rets = daily_returns(equity)
    years = years_between(dates[0], dates[-1])
    dd = max_drawdown(equity, dates)
    return {
        "start": dates[0].isoformat(),
        "end": dates[-1].isoformat(),
        "years": years,
        "periods": len(rets),
        "final_value_of_1": equity[-1] / equity[0],
        "total_return": equity[-1] / equity[0] - 1.0,
        "cagr": cagr(equity, dates[0], dates[-1]),
        "volatility": volatility(rets, periods_per_year),
        "sharpe": sharpe(rets, cash_rate_annual, periods_per_year),
        "t_stat_mean_excess_return": t_stat(rets, cash_rate_annual, periods_per_year),
        **dd,
        "turnover_total": total_turnover,
        "turnover_per_year": total_turnover / years if years > 0 else float("nan"),
        "number_of_trades": n_trades,
        "average_exposure": avg_exposure,
        "average_gross_exposure": avg_exposure if avg_gross is None else avg_gross,
    }
