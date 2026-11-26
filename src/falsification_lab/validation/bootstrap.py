"""Circular moving-block bootstrap for daily-return uncertainty."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def circular_block_bootstrap(
    returns: pd.Series,
    *,
    block_length: int = 20,
    replications: int = 5_000,
    seed: int = 20_261_126,
    annualization: int = 252,
) -> dict:
    values = returns.fillna(0.0).to_numpy(dtype=float)
    if len(values) < block_length or block_length < 1 or replications < 1:
        raise ValueError("Bootstrap needs at least one full block and positive settings")
    rng = np.random.default_rng(seed)
    n = len(values)
    blocks_needed = math.ceil(n / block_length)
    offsets = np.arange(block_length)
    annualized = np.empty(replications)
    for run in range(replications):
        starts = rng.integers(0, n, size=blocks_needed)
        indices = ((starts[:, None] + offsets[None, :]) % n).reshape(-1)[:n]
        sample = values[indices]
        growth = float(np.prod(1.0 + sample))
        annualized[run] = growth ** (annualization / n) - 1.0 if growth > 0 else -1.0
    return {
        "method": "circular_moving_block_bootstrap",
        "block_length_sessions": block_length,
        "replications": replications,
        "seed": seed,
        "annualized_return_ci_95": [
            float(np.quantile(annualized, 0.025)),
            float(np.quantile(annualized, 0.975)),
        ],
        "estimate_median_annualized_return": float(np.median(annualized)),
        "limitations": [
            "Intervals depend on block length, stationarity, and the observed sample.",
            "They do not correct strategy selection or establish future performance.",
        ],
    }
