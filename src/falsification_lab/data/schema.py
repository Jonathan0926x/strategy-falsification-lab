"""Strict schema checks for raw OHLC and adjusted-close market data."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = (
    "date",
    "open",
    "high",
    "low",
    "close",
    "adjusted_close",
    "volume",
    "dividend",
    "split_coefficient",
)
PRICE_COLUMNS = ("open", "high", "low", "close", "adjusted_close")


class DataValidationError(ValueError):
    """Raised when source data cannot support a valid simulation."""


def validate_bars(frame: pd.DataFrame, *, start_date: str = "2000-01-01") -> pd.DataFrame:
    """Validate and return a normalized copy; never silently drop bad rows."""
    data = frame.copy()
    data.columns = [str(column).strip().lower().replace(" ", "_") for column in data.columns]
    missing = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing:
        raise DataValidationError(f"Missing required columns: {', '.join(missing)}")
    data = data.loc[:, REQUIRED_COLUMNS]
    data["date"] = pd.to_datetime(data["date"], errors="coerce").dt.tz_localize(None)
    if data["date"].isna().any():
        raise DataValidationError("Date column contains invalid or missing values")
    if data["date"].duplicated().any():
        duplicates = data.loc[data["date"].duplicated(keep=False), "date"].dt.strftime("%Y-%m-%d")
        raise DataValidationError(f"Duplicate session dates: {', '.join(duplicates.tolist())}")
    if not data["date"].is_monotonic_increasing:
        raise DataValidationError("Rows must be in strictly increasing date order")
    if data.empty:
        raise DataValidationError("No market observations were supplied")
    earliest = pd.Timestamp(start_date)
    if data["date"].iloc[0] > earliest + pd.Timedelta(days=7):
        raise DataValidationError(f"Coverage begins after required start date {start_date}")
    for column in (*PRICE_COLUMNS, "volume", "dividend", "split_coefficient"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
        if not np.isfinite(data[column].to_numpy(dtype=float)).all():
            raise DataValidationError(f"{column} contains missing or non-finite values")
    if (data[list(PRICE_COLUMNS)] <= 0).any().any():
        raise DataValidationError("All raw and adjusted prices must be positive")
    if (data[["volume", "dividend"]] < 0).any().any():
        raise DataValidationError("Volume and dividend values cannot be negative")
    if (data["split_coefficient"] <= 0).any():
        raise DataValidationError("Split coefficients must be positive; use 1 for no split")
    invalid_ohlc = (data["high"] < data[["open", "close", "low"]].max(axis=1)) | (
        data["low"] > data[["open", "close", "high"]].min(axis=1)
    )
    if invalid_ohlc.any():
        raise DataValidationError("OHLC range is internally inconsistent")
    return data.reset_index(drop=True)


def load_bars(path: str | Path) -> pd.DataFrame:
    """Load a CSV without discarding rows and apply the strict schema checks."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Market data file not found: {source}")
    return validate_bars(pd.read_csv(source))
