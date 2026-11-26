"""Command-line entry points for the frozen primary and research runs."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from falsification_lab import __version__
from falsification_lab.data.coverage import validate_empirical_coverage
from falsification_lab.data.manifest import build_manifest, file_sha256, validate_manifest
from falsification_lab.data.schema import load_bars
from falsification_lab.engine.backtest import simulate
from falsification_lab.engine.models import CostModel
from falsification_lab.metrics.performance import excess_return, performance_metrics
from falsification_lab.reports.build_report import build_report, write_status
from falsification_lab.validation.stress import run_stress_suite


def _json_default(value):
    if hasattr(value, "isoformat"):
        return value.isoformat()
    raise TypeError(f"Cannot serialize {type(value).__name__}")


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, sort_keys=True, default=_json_default) + "\n",
        encoding="utf-8",
    )


def _read_config(path: Path) -> dict:
    import yaml

    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _validate_inputs(config: dict, data_path: Path, manifest_path: Path):
    bars = load_bars(data_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    validate_manifest(manifest, data_path)
    if manifest["provider"] != config["data"]["provider"]:
        raise ValueError("Dataset provider does not match the frozen research plan")
    if manifest["dataset"] != config["data"]["dataset"]:
        raise ValueError("Dataset name does not match the frozen research plan")
    validate_empirical_coverage(bars, manifest)
    return bars, manifest


def _run_metadata(config_path: Path, data_path: Path, manifest: dict) -> dict:
    return {
        "software_version": __version__,
        "run_timestamp_utc": datetime.now(UTC).isoformat(),
        "config_sha256": file_sha256(config_path),
        "data_sha256": file_sha256(data_path),
        "provider": manifest["provider"],
        "dataset": manifest["dataset"],
        "actual_first_observation": manifest["actual_first_observation"],
        "actual_last_observation": manifest["actual_last_observation"],
        "row_count": manifest["row_count"],
    }


def command_manifest(args) -> int:
    manifest = build_manifest(
        args.data,
        provider=args.provider,
        dataset=args.dataset,
        source_url=args.source_url,
        retrieved_at=args.retrieved_at,
        terms_reference=args.terms_reference,
        adjustment_conventions=args.adjustments,
        corporate_action_conventions=args.corporate_actions,
        calendar_name=args.calendar,
    )
    manifest["redistribution_permitted"] = args.redistribution_permitted == "yes"
    manifest["local_analysis_permitted"] = args.local_analysis_permitted == "yes"
    manifest["research_use_agreement_reference"] = args.research_use_agreement_reference
    manifest["license_verification"] = args.license_verification
    _write_json(args.output, manifest)
    print(f"Wrote provenance manifest: {args.output}")
    return 0


def command_run(args) -> int:
    config_path = Path(args.config)
    config = _read_config(config_path)
    data_path = Path(args.data or config["data"]["local_path"])
    manifest_path = Path(args.manifest or "data/private/provider_manifest.json")
    bars, manifest = _validate_inputs(config, data_path, manifest_path)
    candidate, costs = config["candidate"], config["costs"]
    model = CostModel(
        commission_per_order=float(costs["commission_usd_per_order"]),
        half_spread_bps=float(costs["half_spread_bps"]),
        slippage_bps=float(costs["adverse_slippage_bps"]),
    )
    primary = simulate(
        bars,
        window_months=int(candidate["window_months"]),
        initial_capital=float(costs["initial_capital"]),
        target_exposure=float(candidate["target_exposure"]),
        costs=model,
    )
    benchmark = simulate(
        bars,
        window_months=None,
        initial_capital=float(costs["initial_capital"]),
        target_exposure=float(candidate["target_exposure"]),
        costs=model,
        benchmark=True,
    )
    stats = performance_metrics(primary)
    stats["excess_return_vs_benchmark"] = excess_return(primary, benchmark)
    output = Path(args.outdir)
    output.mkdir(parents=True, exist_ok=True)
    for label, result in (("primary", primary), ("benchmark", benchmark)):
        result.daily.to_csv(output / f"{label}_daily_equity.csv", index=False)
        result.orders.to_csv(output / f"{label}_orders.csv", index=False)
        result.fills.to_csv(output / f"{label}_fills.csv", index=False)
        result.actions.to_csv(output / f"{label}_corporate_actions.csv", index=False)
        result.trades.to_csv(output / f"{label}_trades.csv", index=False)
    _write_json(output / "primary_metrics.json", stats)
    _write_json(output / "data_manifest.json", manifest)
    _write_json(output / "run_metadata.json", _run_metadata(config_path, data_path, manifest))
    print(f"Primary run complete; artifacts: {output}")
    return 0


def command_research(args) -> int:
    config_path = Path(args.config)
    data_path = Path(args.data or "data/private/spy_daily.csv")
    manifest_path = Path(args.manifest or "data/private/provider_manifest.json")
    output = Path(args.outdir)
    if not data_path.is_file() or not manifest_path.is_file():
        from falsification_lab.data.manifest import latest_completed_session

        status = {
            "empirical_analysis_completed": False,
            "status": "unavailable_data_gate_closed",
            "reason": (
                "No price file or provider manifest is available, and source account entitlement "
                "is unverified."
            ),
            "checked_at_utc": datetime.now(UTC).isoformat(),
            "data_path": str(data_path),
            "manifest_path": str(manifest_path),
            "requested_start": "2000-01-01",
            "latest_completed_session": latest_completed_session(),
            "provider": "Alpha Vantage",
            "dataset": "TIME_SERIES_DAILY_ADJUSTED",
            "config_sha256": file_sha256(config_path) if config_path.is_file() else None,
            "actual_first_observation": None,
            "actual_last_observation": None,
            "row_count": None,
            "sha256": None,
            "gap_to_latest_session": "not computable without an input dataset",
            "strategy_variants_run_on_market_data": 0,
        }
        data_manifest = {
            "provider": "Alpha Vantage",
            "dataset": "TIME_SERIES_DAILY_ADJUSTED",
            "source_url": "https://www.alphavantage.co/documentation/",
            "terms_url": "https://www.alphavantage.co/terms_of_service/",
            "retrieved_at": None,
            "actual_first_observation": None,
            "actual_last_observation": None,
            "latest_completed_session_at_check": status["latest_completed_session"],
            "row_count": None,
            "missing_expected_sessions": None,
            "rejected_observations": None,
            "sha256": None,
            "adjustment_conventions": (
                "Provider documentation describes raw OHLCV plus adjusted close; "
                "no response was acquired for validation."
            ),
            "corporate_action_conventions": (
                "Provider documentation describes historical dividend and split events; "
                "no response was acquired for validation."
            ),
            "terms_status": (
                "No dataset was acquired or redistributed; applicability of source terms "
                "to public reporting and redistribution rights were not verified."
            ),
            "local_analysis_permitted": False,
            "redistribution_permitted": None,
            "source_gap_to_latest_session": "not computable without an observation range",
        }
        write_status(status, output / "empirical_status.json")
        _write_json(output / "data_manifest.json", data_manifest)
        build_report(status, output)
        print("Empirical analysis unavailable; no strategy variants were run on market data.")
        print(f"Status and report artifacts: {output}")
        return 0

    config = _read_config(config_path)
    data_path = Path(args.data or config["data"]["local_path"])
    bars, manifest = _validate_inputs(config, data_path, manifest_path)
    results, artifacts = run_stress_suite(bars, config=config)
    metadata = _run_metadata(config_path, data_path, manifest)
    record = {
        **results,
        "empirical_analysis_completed": True,
        "data_manifest": manifest,
        "run_metadata": metadata,
        "trial_registry": config["trial_registry"],
    }
    output.mkdir(parents=True, exist_ok=True)
    _write_json(output / "analysis.json", record)
    _write_json(output / "run_metadata.json", metadata)
    _write_json(output / "data_manifest.json", manifest)
    for label, result in artifacts.items():
        result.daily.to_csv(output / f"{label}_daily_equity.csv", index=False)
        result.orders.to_csv(output / f"{label}_orders.csv", index=False)
        result.fills.to_csv(output / f"{label}_fills.csv", index=False)
        result.actions.to_csv(output / f"{label}_corporate_actions.csv", index=False)
        result.trades.to_csv(output / f"{label}_trades.csv", index=False)
    build_report(record, output)
    print(f"Research suite complete; artifacts: {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="falsification-lab")
    subparsers = parser.add_subparsers(dest="command", required=True)
    manifest = subparsers.add_parser(
        "manifest", help="validate a private CSV and create provenance metadata"
    )
    manifest.add_argument("--data", type=Path, required=True)
    manifest.add_argument(
        "--output", type=Path, default=Path("data/private/provider_manifest.json")
    )
    manifest.add_argument("--provider", required=True)
    manifest.add_argument("--dataset", required=True)
    manifest.add_argument("--source-url", required=True)
    manifest.add_argument("--retrieved-at", required=True)
    manifest.add_argument("--terms-reference", required=True)
    manifest.add_argument("--research-use-agreement-reference")
    manifest.add_argument("--adjustments", required=True)
    manifest.add_argument("--corporate-actions", required=True)
    manifest.add_argument("--calendar", default="XNYS")
    manifest.add_argument("--redistribution-permitted", choices=("yes", "no"), required=True)
    manifest.add_argument("--local-analysis-permitted", choices=("yes", "no"), required=True)
    manifest.add_argument("--license-verification", required=True)
    manifest.set_defaults(func=command_manifest)
    for name, function, help_text in (
        ("run", command_run, "run the frozen primary rule and matched benchmark"),
        ("research", command_research, "run all predeclared diagnostics and regenerate the paper"),
    ):
        command = subparsers.add_parser(name, help=help_text)
        command.add_argument("--config", type=Path, default=Path("configs/frozen_plan.yaml"))
        command.add_argument("--data", type=Path)
        command.add_argument("--manifest", type=Path)
        command.add_argument("--outdir", type=Path, default=Path("reports"))
        command.set_defaults(func=function)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
