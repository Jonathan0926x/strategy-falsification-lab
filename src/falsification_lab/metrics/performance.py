"""Metrics derived from daily portfolio equity, with stated conventions."""

from __future__ import annotations

import math

import pandas as pd

from falsification_lab.engine.models import BacktestResult


def _returns_by_period(daily: pd.DataFrame, period: str, initial_capital: float) -> pd.Series:
    rows = daily.copy()
    rows["period"] = pd.to_datetime(rows["date"]).dt.to_period(period)
    ends = rows.groupby("period", sort=True)["equity"].last()
    starts = ends.shift(1)
    if not starts.empty:
        starts.iloc[0] = initial_capital
    return ends / starts - 1.0


def performance_metrics(result: BacktestResult, *, risk_free_rate: float = 0.0) -> dict:
    daily = result.daily
    if daily.empty:
        raise ValueError("Metrics require daily equity observations")
    initial = float(daily.attrs["initial_capital"])
    equity = daily["equity"].astype(float)
    returns = daily["return"].astype(float).fillna(0.0)
    ending = float(equity.iloc[-1])
    observations = len(daily)
    cumulative = ending / initial - 1.0
    annualized = (ending / initial) ** (252.0 / observations) - 1.0 if ending > 0 else -1.0
    annual_vol = float(returns.std(ddof=1) * math.sqrt(252.0)) if observations > 1 else 0.0
    daily_rf = (1.0 + risk_free_rate) ** (1.0 / 252.0) - 1.0
    excess = returns - daily_rf
    sharpe = (
        float(excess.mean() / excess.std(ddof=1) * math.sqrt(252.0))
        if observations > 1 and excess.std(ddof=1) > 0
        else 0.0
    )
    peak = pd.concat(
        [pd.Series([initial]), equity.reset_index(drop=True)], ignore_index=True
    ).cummax()
    drawdown = pd.Series([initial, *equity.tolist()]) / peak - 1.0
    max_drawdown = float(drawdown.min())
    duration = longest = 0
    for value in drawdown.iloc[1:]:
        duration = duration + 1 if value < -1e-12 else 0
        longest = max(longest, duration)
    monthly = _returns_by_period(daily, "M", initial)
    yearly = _returns_by_period(daily, "Y", initial)
    best_month = float(monthly.max()) if len(monthly) else 0.0
    best_year = float(yearly.max()) if len(yearly) else 0.0
    costs = (
        float(daily.attrs.get("total_commission", 0.0)),
        float(daily.attrs.get("total_spread_cost", 0.0)),
        float(daily.attrs.get("total_slippage_cost", 0.0)),
    )
    filled = (
        result.orders.loc[result.orders["status"] == "filled"]
        if not result.orders.empty
        else pd.DataFrame()
    )
    rejected = (
        result.orders.loc[result.orders["status"] == "rejected"]
        if not result.orders.empty
        else pd.DataFrame()
    )
    trade_contributions = (
        sorted(result.trades["net_contribution"].astype(float).tolist(), reverse=True)
        if not result.trades.empty
        else []
    )
    return {
        "starting_equity": initial,
        "ending_equity": ending,
        "cumulative_return": cumulative,
        "annualized_return": annualized,
        "annualized_volatility": annual_vol,
        "maximum_drawdown": max_drawdown,
        "maximum_drawdown_duration_sessions": int(longest),
        "sharpe_ratio": sharpe,
        "risk_free_rate_annual": risk_free_rate,
        "exposure_fraction": float(daily["exposed"].mean()),
        "turnover": float(daily.attrs.get("turnover_notional", 0.0) / max(equity.mean(), 1e-12)),
        "orders_submitted": int(len(result.orders)),
        "orders_filled": int(len(filled)),
        "orders_rejected": int(len(rejected)),
        "commission_total": costs[0],
        "estimated_spread_total": costs[1],
        "estimated_slippage_total": costs[2],
        "modeled_cost_total": sum(costs),
        "best_month_return": best_month,
        "best_year_return": best_year,
        "return_excluding_best_month": (ending / initial / (1.0 + best_month) - 1.0)
        if best_month > -1
        else None,
        "return_excluding_best_year": (ending / initial / (1.0 + best_year) - 1.0)
        if best_year > -1
        else None,
        "monthly_returns": {str(index): float(value) for index, value in monthly.items()},
        "annual_returns": {str(index): float(value) for index, value in yearly.items()},
        "top_trade_contributions": trade_contributions[:5],
        "return_excluding_strongest_trade_contribution": (
            (ending - trade_contributions[0]) / initial - 1.0 if trade_contributions else cumulative
        ),
        "return_excluding_top_three_trade_contributions": (
            (ending - sum(trade_contributions[:3])) / initial - 1.0
            if trade_contributions
            else cumulative
        ),
        "trade_contribution_sum": (
            float(result.trades["net_contribution"].sum()) if not result.trades.empty else 0.0
        ),
        "trade_count": int(len(result.trades)),
    }


def chronological_period_returns(
    strategy: BacktestResult,
    benchmark: BacktestResult,
    periods: dict[str, tuple[str, str]],
) -> dict[str, dict[str, float]]:
    """Return matched period growth for the registered chronological splits."""
    if not strategy.daily["date"].equals(benchmark.daily["date"]):
        raise ValueError("Strategy and benchmark daily valuations must use identical dates")
    output = {}
    for name, (start, end) in periods.items():
        start_date, end_date = pd.Timestamp(start), pd.Timestamp(end)
        mask = strategy.daily["date"].between(start_date, end_date)
        if not mask.any():
            output[name] = {
                "candidate_return": float("nan"),
                "benchmark_return": float("nan"),
                "excess_return": float("nan"),
            }
            continue
        first_position = int(mask.to_numpy().argmax())
        previous_index = first_position - 1
        candidate_start = (
            float(strategy.daily.iloc[previous_index]["equity"])
            if previous_index >= 0
            else float(strategy.daily.attrs["initial_capital"])
        )
        benchmark_start = (
            float(benchmark.daily.iloc[previous_index]["equity"])
            if previous_index >= 0
            else float(benchmark.daily.attrs["initial_capital"])
        )
        candidate_end = float(strategy.daily.loc[mask, "equity"].iloc[-1])
        benchmark_end = float(benchmark.daily.loc[mask, "equity"].iloc[-1])
        candidate_return = candidate_end / candidate_start - 1.0
        benchmark_return = benchmark_end / benchmark_start - 1.0
        output[name] = {
            "candidate_return": candidate_return,
            "benchmark_return": benchmark_return,
            "excess_return": candidate_return - benchmark_return,
        }
    return output


def excess_return(strategy: BacktestResult, benchmark: BacktestResult) -> float:
    if not strategy.daily["date"].equals(benchmark.daily["date"]):
        raise ValueError("Strategy and benchmark daily valuations must use identical dates")
    strategy_initial = float(strategy.daily.attrs["initial_capital"])
    benchmark_initial = float(benchmark.daily.attrs["initial_capital"])
    strategy_growth = float(strategy.daily["equity"].iloc[-1]) / strategy_initial
    benchmark_growth = float(benchmark.daily["equity"].iloc[-1]) / benchmark_initial
    return strategy_growth - benchmark_growth
