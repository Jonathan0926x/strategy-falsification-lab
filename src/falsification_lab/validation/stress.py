"""Run the predeclared execution, parameter, period, and concentration checks."""

from __future__ import annotations

import pandas as pd

from falsification_lab.engine.backtest import cash_baseline, simulate
from falsification_lab.engine.models import CostModel
from falsification_lab.metrics.performance import (
    chronological_period_returns,
    excess_return,
    performance_metrics,
)
from falsification_lab.validation.bootstrap import circular_block_bootstrap
from falsification_lab.validation.pbo import probability_of_backtest_overfitting


def run_stress_suite(bars, *, config: dict) -> tuple[dict, dict]:
    cost_spec = config["costs"]
    base_cost = CostModel(
        commission_per_order=float(cost_spec["commission_usd_per_order"]),
        half_spread_bps=float(cost_spec["half_spread_bps"]),
        slippage_bps=float(cost_spec["adverse_slippage_bps"]),
    )
    candidate = config["candidate"]
    capital = float(cost_spec["initial_capital"])
    exposure = float(candidate["target_exposure"])
    window = int(candidate["window_months"])
    base = simulate(
        bars,
        window_months=window,
        initial_capital=capital,
        target_exposure=exposure,
        costs=base_cost,
    )
    benchmark = simulate(
        bars,
        window_months=None,
        initial_capital=capital,
        target_exposure=exposure,
        costs=base_cost,
        benchmark=True,
    )
    cash = cash_baseline(bars, initial_capital=capital)
    gross = simulate(
        bars,
        window_months=window,
        initial_capital=capital,
        target_exposure=exposure,
        costs=CostModel(0.0, 0.0, 0.0),
    )
    base_metrics = performance_metrics(base, risk_free_rate=0.0)
    benchmark_metrics = performance_metrics(benchmark, risk_free_rate=0.0)
    cash_metrics = performance_metrics(cash, risk_free_rate=0.0)
    gross_metrics = performance_metrics(gross, risk_free_rate=0.0)
    base_metrics["excess_return_vs_benchmark"] = excess_return(base, benchmark)
    result_paths = {window: base}
    cost_rows = []
    for multiplier in cost_spec["stress_multipliers"]:
        model = base_cost.scaled(float(multiplier))
        run = (
            base
            if int(multiplier) == 1
            else simulate(
                bars,
                window_months=window,
                initial_capital=capital,
                target_exposure=exposure,
                costs=model,
            )
        )
        matched_benchmark = (
            benchmark
            if int(multiplier) == 1
            else simulate(
                bars,
                window_months=None,
                initial_capital=capital,
                target_exposure=exposure,
                costs=model,
                benchmark=True,
            )
        )
        stats = performance_metrics(run)
        stats["excess_return_vs_benchmark"] = excess_return(run, matched_benchmark)
        cost_rows.append({"cost_multiplier": int(multiplier), **stats})
    delayed = simulate(
        bars,
        window_months=window,
        initial_capital=capital,
        target_exposure=exposure,
        costs=base_cost,
        delay_sessions=int(config["diagnostics"]["delayed_fill_sessions_after_next_open"]),
    )
    delayed_metrics = performance_metrics(delayed)
    delayed_metrics["excess_return_vs_benchmark"] = excess_return(delayed, benchmark)

    parameter_rows = []
    for test_window in config["diagnostics"]["nearby_windows_months"]:
        run = (
            base
            if int(test_window) == window
            else simulate(
                bars,
                window_months=int(test_window),
                initial_capital=capital,
                target_exposure=exposure,
                costs=base_cost,
            )
        )
        result_paths[int(test_window)] = run
        stats = performance_metrics(run)
        stats["window_months"] = int(test_window)
        stats["excess_return_vs_benchmark"] = excess_return(run, benchmark)
        parameter_rows.append(stats)

    pbo_inputs = {str(key): path.daily["return"] for key, path in result_paths.items()}
    pbo_frame = pd.DataFrame(pbo_inputs)
    pbo = probability_of_backtest_overfitting(
        pbo_frame,
        contiguous_blocks=int(config["diagnostics"]["pbo"]["contiguous_blocks"]),
    )
    uncertainty = circular_block_bootstrap(
        base.daily["return"],
        block_length=int(config["metrics"]["bootstrap"]["block_length_sessions"]),
        replications=int(config["metrics"]["bootstrap"]["replications"]),
        seed=int(config["metrics"]["bootstrap"]["seed"]),
        annualization=int(config["metrics"]["annualization_sessions"]),
    )
    period_specs = config["chronology"]
    period_map = {}
    for key in ("initial_research", "validation", "final_evaluation"):
        start, end = period_specs[key]
        period_map[key] = (
            start,
            str(bars["date"].iloc[-1].date()) if "latest_completed" in end else end,
        )
    periods = chronological_period_returns(base, benchmark, period_map)

    cost_2x = next(row for row in cost_rows if int(row["cost_multiplier"]) == 2)[
        "excess_return_vs_benchmark"
    ]
    final_period_excess = periods["final_evaluation"]["excess_return"]
    positive_window_count = sum(row["excess_return_vs_benchmark"] > 0 for row in parameter_rows)
    screen_checks = [
        {"criterion": "validated_data_and_accounting", "passed": True},
        {
            "criterion": "positive_full_sample_net_excess",
            "passed": base_metrics["excess_return_vs_benchmark"] > 0,
            "observed_excess_return": base_metrics["excess_return_vs_benchmark"],
        },
        {
            "criterion": "positive_2018_onward_net_excess",
            "passed": final_period_excess > 0,
            "observed_excess_return": final_period_excess,
        },
        {
            "criterion": "positive_2x_cost_net_excess",
            "passed": cost_2x > 0,
            "observed_excess_return": cost_2x,
        },
        {
            "criterion": "at_least_3_of_5_windows_positive_net_excess",
            "passed": positive_window_count >= 3,
            "positive_windows": positive_window_count,
            "required_windows": 3,
        },
    ]
    predeclared_screen = {
        "purpose": "consider_only_whether_a_new_future_preregistered_test_is_worthwhile",
        "passed": all(check["passed"] for check in screen_checks),
        "checks": screen_checks,
        "interpretation": (
            "A pass on exposed historical SPY data is not out-of-sample validation, "
            "proof against overfitting, or evidence of future performance."
        ),
    }

    output = {
        "primary_net": base_metrics,
        "primary_before_costs": gross_metrics,
        "benchmark_net": benchmark_metrics,
        "cash_zero_yield": cash_metrics,
        "net_excess_return_vs_benchmark": base_metrics["excess_return_vs_benchmark"],
        "execution_cost_stress": cost_rows,
        "delayed_fill": delayed_metrics,
        "parameter_stability": parameter_rows,
        "uncertainty": uncertainty,
        "pbo": pbo,
        "annual_returns": base_metrics["annual_returns"],
        "chronological_period_returns": periods,
        "predeclared_screen": predeclared_screen,
        "concentration": {
            "best_month_return": base_metrics["best_month_return"],
            "return_excluding_best_month": base_metrics["return_excluding_best_month"],
            "best_year_return": base_metrics["best_year_return"],
            "return_excluding_best_year": base_metrics["return_excluding_best_year"],
            "return_excluding_strongest_trade_contribution": base_metrics[
                "return_excluding_strongest_trade_contribution"
            ],
            "return_excluding_top_three_trade_contributions": base_metrics[
                "return_excluding_top_three_trade_contributions"
            ],
            "top_trade_contributions": base_metrics["top_trade_contributions"],
            "trade_contribution_sum": base_metrics["trade_contribution_sum"],
            "trade_count": base_metrics["trade_count"],
        },
    }
    artifacts = {
        "primary": base,
        "benchmark": benchmark,
        "cash": cash,
        "gross": gross,
        "delayed": delayed,
    }
    return output, artifacts
