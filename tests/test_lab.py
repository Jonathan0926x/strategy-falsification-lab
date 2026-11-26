"""Synthetic fixtures validate engine mechanics; none are market evidence."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from falsification_lab.cli import main
from falsification_lab.data.manifest import file_sha256, latest_completed_session, validate_manifest
from falsification_lab.data.schema import DataValidationError, validate_bars
from falsification_lab.engine.backtest import cash_baseline, simulate
from falsification_lab.engine.models import BacktestResult, CostModel
from falsification_lab.metrics.performance import performance_metrics
from falsification_lab.reports.build_report import _actual_sections
from falsification_lab.strategies.monthly_sma import month_end_signals
from falsification_lab.validation.bootstrap import circular_block_bootstrap
from falsification_lab.validation.pbo import probability_of_backtest_overfitting
from falsification_lab.validation.stress import run_stress_suite


def synthetic_bars(months: int = 18) -> pd.DataFrame:
    dates = pd.date_range("2000-01-31", periods=months, freq="BME")
    close = 10.0 + np.arange(months, dtype=float) * 0.5
    return pd.DataFrame(
        {
            "date": dates,
            "open": close,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "adjusted_close": close,
            "volume": 1_000_000,
            "dividend": 0.0,
            "split_coefficient": 1.0,
        }
    )


def empty_result(daily: pd.DataFrame) -> BacktestResult:
    return BacktestResult(
        daily=daily,
        orders=pd.DataFrame(columns=["status"]),
        fills=pd.DataFrame(),
        actions=pd.DataFrame(),
        trades=pd.DataFrame(),
    )


class DataValidationTests(unittest.TestCase):
    def test_valid_schema_and_required_start(self):
        frame = synthetic_bars(1).assign(date=pd.Timestamp("2000-01-03"))
        valid = validate_bars(frame)
        self.assertEqual(len(valid), 1)
        self.assertEqual(valid.columns[0], "date")
        late = frame.assign(date=pd.Timestamp("2001-01-31"))
        with self.assertRaises(DataValidationError):
            validate_bars(late)

    def test_duplicate_dates_and_bad_ohlc_rejected(self):
        frame = synthetic_bars(2)
        duplicate = pd.concat([frame.iloc[[0]], frame.iloc[[0]]], ignore_index=True)
        with self.assertRaisesRegex(DataValidationError, "Duplicate"):
            validate_bars(duplicate)
        bad = frame.iloc[[0]].copy()
        bad.loc[bad.index[0], "high"] = 5.0
        with self.assertRaisesRegex(DataValidationError, "OHLC"):
            validate_bars(bad.assign(date=pd.Timestamp("2000-01-03")))

    def test_manifest_hash_and_license_attestation(self):
        frame = synthetic_bars(2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bars.csv"
            frame.to_csv(path, index=False)
            manifest = {
                "provider": "Example licensed source",
                "dataset": "daily bars",
                "source_url": "https://example.invalid/source",
                "retrieved_at": "2000-02-01T00:00:00Z",
                "terms_reference": "Reviewed account terms",
                "research_use_agreement_reference": "Written research agreement page 1",
                "adjustment_conventions": "raw OHLC and adjusted close",
                "corporate_action_conventions": "dividends and splits in explicit columns",
                "sha256": file_sha256(path),
                "redistribution_permitted": False,
                "local_analysis_permitted": True,
            }
            validate_manifest(manifest, path)
            manifest["sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                validate_manifest(manifest, path)

    def test_last_completed_session_accounts_for_thanksgiving(self):
        as_of = datetime(2026, 11, 26, 22, 0, tzinfo=UTC)
        self.assertEqual(latest_completed_session(as_of), "2026-11-25")

    def test_calendar_gap_rejected(self):
        from falsification_lab.data.coverage import validate_empirical_coverage

        class FixtureCalendar:
            @staticmethod
            def sessions_in_range(start, end):
                return pd.date_range("2000-01-03", "2000-01-04", tz="UTC")

            @staticmethod
            def session_close(session):
                return pd.Timestamp(session).replace(hour=22)

        bars = pd.DataFrame(
            {
                "date": pd.to_datetime(["2000-01-03"]),
                "close": [1.0],
            }
        )
        manifest = {
            "calendar": "XNYS",
            "actual_first_observation": "2000-01-03",
            "actual_last_observation": "2000-01-03",
            "row_count": 1,
            "missing_expected_sessions": ["2000-01-04"],
        }
        with self.assertRaises(DataValidationError):
            validate_empirical_coverage(
                bars,
                manifest,
                as_of=datetime(2000, 1, 4, 22, tzinfo=UTC),
                calendar=FixtureCalendar(),
            )


class StrategyAndEngineTests(unittest.TestCase):
    def test_signal_uses_twelve_month_ends_including_current(self):
        bars = synthetic_bars(15)
        signals = month_end_signals(bars, 12)
        expected_mean = bars.loc[:11, "adjusted_close"].mean()
        self.assertAlmostEqual(signals.loc[11, "moving_average"], expected_mean)
        self.assertTrue(bool(signals.loc[11, "is_long"]))
        self.assertTrue(pd.isna(signals.loc[10, "is_long"]))

    def test_future_observation_does_not_change_prior_signal(self):
        bars = synthetic_bars(15)
        changed = bars.copy()
        changed.loc[14, "adjusted_close"] = 1_000_000
        original_signal = month_end_signals(bars, 12).loc[11]
        changed_signal = month_end_signals(changed, 12).loc[11]
        self.assertEqual(original_signal["moving_average"], changed_signal["moving_average"])
        self.assertEqual(original_signal["is_long"], changed_signal["is_long"])

    def test_order_fills_at_next_open_with_costs_and_no_same_close_fill(self):
        bars = synthetic_bars(15)
        bars.loc[12, "open"] = 15.0
        bars.loc[12, "high"] = 16.0
        bars.loc[12, "low"] = 14.0
        bars.loc[12, "close"] = 15.5
        result = simulate(bars, initial_capital=10_000, costs=CostModel(1.0, 1.0, 1.0))
        order = result.orders.iloc[0]
        self.assertEqual(order["status"], "filled")
        self.assertEqual(order["signal_date"], bars.loc[11, "date"])
        self.assertEqual(order["executed_date"], bars.loc[12, "date"])
        self.assertAlmostEqual(order["fill_price"], 15.0 * 1.0002)
        self.assertEqual(order["commission"], 1.0)

    def test_unaffordable_buy_is_rejected_in_full(self):
        bars = synthetic_bars(15)
        bars.loc[12, "open"] = 1_000.0
        bars.loc[12, "high"] = 1_001.0
        bars.loc[12, "low"] = 999.0
        result = simulate(bars, initial_capital=10_000, costs=CostModel(1.0, 1.0, 1.0))
        self.assertEqual(result.orders.loc[0, "status"], "rejected")
        self.assertIn("insufficient cash", result.orders.loc[0, "rejection_reason"])
        self.assertEqual(result.daily.loc[12, "shares"], 0.0)

    def test_split_and_dividend_accounting_and_reconciliation(self):
        bars = pd.DataFrame(
            {
                "date": pd.to_datetime(["2000-01-03", "2000-01-04", "2000-01-05"]),
                "open": [100.0, 50.0, 51.0],
                "high": [101.0, 52.0, 52.0],
                "low": [99.0, 49.0, 50.0],
                "close": [100.0, 51.0, 51.5],
                "adjusted_close": [100.0, 51.0, 51.5],
                "volume": [1_000_000] * 3,
                "dividend": [0.0, 0.5, 0.0],
                "split_coefficient": [1.0, 2.0, 1.0],
            }
        )
        result = simulate(
            bars,
            window_months=None,
            initial_capital=10_000,
            target_exposure=0.95,
            costs=CostModel(0.0, 0.0, 0.0),
            benchmark=True,
        )
        self.assertEqual(result.daily.loc[1, "shares"], 190.0)
        self.assertEqual(result.daily.loc[1, "cash"], 595.0)
        self.assertAlmostEqual(result.daily.loc[1, "equity"], 595.0 + 190 * 51.0)
        calculated = result.daily["cash"] + result.daily["shares"] * result.daily["close"]
        np.testing.assert_allclose(result.daily["equity"], calculated)
        self.assertEqual(set(result.actions["type"]), {"split", "dividend"})

    def test_benchmark_first_open_split_does_not_double_adjust_initial_order(self):
        bars = synthetic_bars(2)
        bars.loc[0, ["open", "high", "low", "close", "adjusted_close"]] = [
            50.0,
            51.0,
            49.0,
            50.0,
            50.0,
        ]
        bars.loc[0, "split_coefficient"] = 2.0
        result = simulate(
            bars,
            window_months=None,
            initial_capital=10_000,
            target_exposure=0.95,
            costs=CostModel(0.0, 0.0, 0.0),
            benchmark=True,
        )
        self.assertEqual(result.orders.loc[0, "status"], "filled")
        self.assertEqual(result.orders.loc[0, "filled_qty"], 190.0)
        self.assertAlmostEqual(result.daily.loc[0, "cash"], 500.0)

    def test_rejected_order_at_end_remains_unfilled(self):
        bars = synthetic_bars(12)
        result = simulate(bars, initial_capital=10_000, costs=CostModel(0, 0, 0))
        self.assertEqual(result.orders.loc[0, "status"], "pending")
        self.assertIn("no eligible session", result.orders.loc[0, "rejection_reason"])

    def test_equity_reconciles_and_benchmark_cash_dates_align(self):
        bars = synthetic_bars(18)
        candidate = simulate(bars, initial_capital=10_000, costs=CostModel(0, 0, 0))
        benchmark = simulate(
            bars,
            window_months=None,
            initial_capital=10_000,
            benchmark=True,
            costs=CostModel(0, 0, 0),
        )
        cash = cash_baseline(bars, initial_capital=10_000)
        for result in (candidate, benchmark):
            np.testing.assert_allclose(
                result.daily["equity"],
                result.daily["cash"] + result.daily["shares"] * result.daily["close"],
            )
            self.assertGreaterEqual(result.daily["cash"].min(), -1e-9)
            self.assertGreaterEqual(result.daily["shares"].min(), 0)
        self.assertTrue(candidate.daily["date"].equals(benchmark.daily["date"]))
        self.assertTrue(candidate.daily["date"].equals(cash.daily["date"]))
        self.assertTrue((cash.daily["equity"] == 10_000).all())

    def test_repeated_runs_are_deterministic(self):
        bars = synthetic_bars(36)
        first = simulate(bars, initial_capital=20_000, costs=CostModel(1, 1, 1))
        second = simulate(bars, initial_capital=20_000, costs=CostModel(1, 1, 1))
        pd.testing.assert_frame_equal(first.daily, second.daily)
        pd.testing.assert_frame_equal(first.orders, second.orders)
        pd.testing.assert_frame_equal(first.fills, second.fills)


class MetricsAndStressTests(unittest.TestCase):
    def test_metrics_known_values(self):
        daily = pd.DataFrame(
            {
                "date": pd.to_datetime(["2000-01-03", "2000-01-04"]),
                "equity": [110.0, 99.0],
                "return": [0.1, -0.1],
                "exposed": [True, True],
            }
        )
        daily.attrs.update(
            initial_capital=100.0,
            total_commission=1.0,
            total_spread_cost=2.0,
            total_slippage_cost=3.0,
            turnover_notional=50.0,
        )
        stats = performance_metrics(empty_result(daily))
        self.assertAlmostEqual(stats["cumulative_return"], -0.01)
        self.assertAlmostEqual(stats["maximum_drawdown"], -0.10)
        self.assertEqual(stats["maximum_drawdown_duration_sessions"], 1)
        self.assertAlmostEqual(stats["modeled_cost_total"], 6.0)

    def test_block_bootstrap_repeats_with_fixed_seed(self):
        returns = pd.Series(np.linspace(-0.01, 0.02, 80))
        first = circular_block_bootstrap(returns, block_length=10, replications=50, seed=42)
        second = circular_block_bootstrap(returns, block_length=10, replications=50, seed=42)
        self.assertEqual(first, second)
        self.assertEqual(first["replications"], 50)

    def test_pbo_is_bounded_and_records_candidate_family(self):
        rng = np.random.default_rng(7)
        returns = pd.DataFrame(rng.normal(0.0002, 0.01, size=(100, 4)), columns=list("abcd"))
        result = probability_of_backtest_overfitting(returns, contiguous_blocks=10)
        self.assertGreaterEqual(result["pbo_estimate"], 0.0)
        self.assertLessEqual(result["pbo_estimate"], 1.0)
        self.assertEqual(len(result["candidate_names"]), 4)

    def test_frozen_stress_suite_runs_cost_delay_and_windows(self):
        bars = synthetic_bars(48)
        config = {
            "candidate": {"window_months": 12, "target_exposure": 0.95},
            "costs": {
                "commission_usd_per_order": 1.0,
                "half_spread_bps": 1.0,
                "adverse_slippage_bps": 1.0,
                "initial_capital": 10_000.0,
                "stress_multipliers": [1, 2, 3],
            },
            "chronology": {
                "initial_research": ["2000-01-01", "2011-12-31"],
                "validation": ["2012-01-01", "2017-12-31"],
                "final_evaluation": ["2018-01-01", "latest_completed_XNYS_session_at_run_time"],
            },
            "diagnostics": {
                "delayed_fill_sessions_after_next_open": 1,
                "nearby_windows_months": [10, 11, 12, 13, 14],
                "pbo": {"contiguous_blocks": 10},
            },
            "metrics": {
                "annualization_sessions": 252,
                "bootstrap": {"block_length_sessions": 4, "replications": 20, "seed": 7},
            },
        }
        results, artifacts = run_stress_suite(bars, config=config)
        self.assertEqual(
            [row["cost_multiplier"] for row in results["execution_cost_stress"]], [1, 2, 3]
        )
        self.assertEqual(
            [row["window_months"] for row in results["parameter_stability"]], [10, 11, 12, 13, 14]
        )
        self.assertEqual(results["uncertainty"]["replications"], 20)
        self.assertEqual(len(artifacts["cash"].daily), len(bars))
        self.assertEqual(len(results["chronological_period_returns"]), 3)
        self.assertEqual(len(results["predeclared_screen"]["checks"]), 5)
        self.assertFalse(results["predeclared_screen"]["passed"])
        two_x_cost = CostModel(2.0, 2.0, 2.0)
        candidate_2x = simulate(
            bars,
            window_months=12,
            initial_capital=10_000.0,
            target_exposure=0.95,
            costs=two_x_cost,
        )
        benchmark_2x = simulate(
            bars,
            window_months=None,
            initial_capital=10_000.0,
            target_exposure=0.95,
            costs=two_x_cost,
            benchmark=True,
        )
        expected_2x_excess = (
            candidate_2x.daily["equity"].iloc[-1] - benchmark_2x.daily["equity"].iloc[-1]
        ) / 10_000.0
        self.assertAlmostEqual(
            results["execution_cost_stress"][1]["excess_return_vs_benchmark"],
            expected_2x_excess,
        )
        report_record = {
            **results,
            "data_manifest": {
                "provider": "Synthetic unit fixture",
                "dataset": "not empirical",
                "source_url": "test fixture",
                "retrieved_at": "synthetic test",
                "actual_first_observation": "2000-01-31",
                "actual_last_observation": "2003-12-31",
                "row_count": len(bars),
                "sha256": "unit-test-only",
                "gap_to_latest_completed_session_days": 0,
                "missing_expected_sessions": [],
                "adjustment_conventions": "synthetic fixture",
                "corporate_action_conventions": "synthetic fixture",
                "terms_reference": "not applicable",
                "research_use_agreement_reference": None,
            },
            "run_metadata": {
                "software_version": "test",
                "run_timestamp_utc": "test",
                "config_sha256": "test",
                "data_sha256": "test",
            },
            "trial_registry": {
                "preregistered_candidates": [
                    {"id": f"window_{months}", "months": months, "role": "test"}
                    for months in range(10, 15)
                ]
            },
        }
        _, sections = _actual_sections(report_record, "Synthetic fixture report")
        self.assertIn("Predeclared screen", [caption for caption, _ in sections[7][2]])

    def test_unavailable_report_generates_docx_and_pdf_without_results(self):
        with tempfile.TemporaryDirectory() as directory:
            outdir = Path(directory) / "out"
            missing_data = Path(directory) / "missing.csv"
            missing_manifest = Path(directory) / "missing.json"
            status = main(
                [
                    "research",
                    "--config",
                    "configs/frozen_plan.yaml",
                    "--data",
                    str(missing_data),
                    "--manifest",
                    str(missing_manifest),
                    "--outdir",
                    str(outdir),
                ]
            )
            self.assertEqual(status, 0)
            record = json.loads((outdir / "empirical_status.json").read_text())
            self.assertEqual(record["latest_completed_session"], "2026-11-25")
            self.assertEqual(record["strategy_variants_run_on_market_data"], 0)
            self.assertTrue((outdir / "data_manifest.json").is_file())
            docx_path, pdf_path = outdir / "research_report.docx", outdir / "research_report.pdf"
            self.assertGreater(docx_path.stat().st_size, 0)
            self.assertGreater(pdf_path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
