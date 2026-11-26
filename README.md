# Strategy Falsification Lab

This project freezes one SPY monthly trend hypothesis and tests whether its historical results survive realistic execution assumptions and diagnostics intended to expose data problems and selection. A backtest cannot prove that a rule is free of overfitting or will work in the future.

## Current empirical status

No market data were acquired for this publication. The data source, account entitlement, coverage, methodology, and applicable use terms have not been verified, so no empirical strategy variants were run and no performance claims are reported. The DOCX and PDF document this limitation. Synthetic prices appear only in labeled unit tests.

The frozen data source is Alpha Vantage `TIME_SERIES_DAILY_ADJUSTED`, which documents raw daily OHLCV, adjusted close, and dividend/split events. Its daily adjusted endpoint and full-history option are premium features. The published terms grant personal, non-commercial use and identify commercial-use cases that include purposes beyond investment analysis/research/testing, organizational use, and some commercial sharing. They do not establish redistribution rights for this project's public report. No account entitlement or local dataset was available, so no data were acquired or redistributed and no empirical analysis was run. Verify account access, source coverage, and applicable terms before a future run. See [data policy](docs/data_policy.md).

## Frozen candidate

At each completed month end, compare the total-return-adjusted close with the simple average of the latest 12 month-end adjusted closes, including that month. Hold SPY if the close is strictly above the average; otherwise hold cash. Compute the signal after the close and fill at the next eligible session's open. Target 95% exposure using whole shares sized from close-time equity and raw close. Change exposure only when the monthly signal changes. Do not short, use leverage, fill at the signal close, or rebalance daily. Cash earns zero.

Base costs are $1 per order, 1 bp half-spread proxy, and 1 bp adverse slippage. The benchmark is matched 95% SPY buy-and-hold with the same starting capital, dates, zero-yield cash, corporate-action convention, and transaction costs on the initial purchase. The full frozen research plan is [here](configs/frozen_plan.yaml).

## Install and reproduce

Use Python 3.11 or newer. Install the project and development/report dependencies:

```bash
python -m pip install -e '.[dev,reports]'
```

Place the permitted, locally usable data file at `data/private/spy_daily.csv`. It must contain `date,open,high,low,close,adjusted_close,volume,dividend,split_coefficient`. Do not commit it or credentials. Create a provenance record after checking provider terms and methodology:

```bash
falsification-lab manifest \
  --data data/private/spy_daily.csv \
  --provider 'Alpha Vantage' \
  --dataset TIME_SERIES_DAILY_ADJUSTED \
  --source-url https://www.alphavantage.co/documentation/ \
  --retrieved-at 'YYYY-MM-DDTHH:MM:SSZ' \
  --terms-reference 'Provider terms URL reviewed' \
  --adjustments 'Describe raw OHLC and adjusted-close definitions' \
  --corporate-actions 'Describe dividend and split fields' \
  --local-analysis-permitted yes \
  --redistribution-permitted no \
  --license-verification 'Provider terms and local-analysis and redistribution rights reviewed'
```

If applicable, add `--research-use-agreement-reference` to record a written provider agreement. The manifest command computes dates, row count, calendar gaps, and SHA-256. It cannot certify the legal accuracy of the operator's attestation. Empirical commands reject a source that does not match the frozen provider, local-analysis permission, complete XNYS session coverage, or the data hash.

Run only the primary rule and matched benchmark:

```bash
falsification-lab run --config configs/frozen_plan.yaml
```

Run the registered stress tests and regenerate the paper:

```bash
falsification-lab research --config configs/frozen_plan.yaml
```

With the current data gate closed, the `research` command records an explicit unavailable status and regenerates a report without empirical numbers. Once licensed inputs and their manifest are present, the same command runs the full suite and writes daily equity plus order, fill, corporate-action, and trade ledgers. Use `--data`, `--manifest`, and `--outdir` to override defaults.

## Tests and code quality

```bash
pytest
ruff check .
ruff format --check .
```

CI runs the test suite, lint, and format checks on pushes and pull requests. The tests use deterministic synthetic fixtures only to check accounting, timing, metrics, reproducibility, and diagnostics; they are never treated as empirical results.

## Research controls

The trial registry records the five frozen windows (10 through 14 months) and the user-disclosed Project #1 exposure to historical SPY and a 200-day trend rule. Exact prior dates and the full prior trial count are unknown. The 2018-onward period is exposed and is not a pristine holdout. PBO is limited to the five configurations in this repository and cannot account for unknown prior trials. See [research protocol](docs/research_protocol.md) and [trial registry](docs/trial_registry.md).

## Report

The publication paper is available as an editable Word document and a matching PDF under `reports/`. It reports that empirical performance and falsification results are unavailable; the software and fixture tests do not fill this evidence gap.
