"""Predeclared month-end moving-average trend signal."""

from __future__ import annotations

import numpy as np
import pandas as pd


def month_end_signals(bars: pd.DataFrame, window_months: int = 12) -> pd.DataFrame:
    """Calculate signals from month-end adjusted closes, using current month inclusive."""
    if window_months < 1:
        raise ValueError("window_months must be positive")
    source = bars.set_index("date")["adjusted_close"].astype(float)
    month_end = source.groupby(source.index.to_period("M"), sort=True).tail(1)
    mean = month_end.rolling(window_months, min_periods=window_months).mean()
    valid = mean.notna()
    is_long = pd.Series(month_end.to_numpy() > mean.to_numpy(), index=month_end.index)
    signal = is_long.where(valid).astype("boolean")
    long_values = is_long.to_numpy(dtype=bool)
    previous_values = np.r_[False, long_values[:-1]]
    changed = valid & (long_values != previous_values)
    return pd.DataFrame(
        {
            "month_end": month_end.index,
            "adjusted_close": month_end.to_numpy(),
            "moving_average": mean.to_numpy(),
            "is_long": signal.to_numpy(),
            "signal_changed": changed.to_numpy(),
        }
    ).reset_index(drop=True)
