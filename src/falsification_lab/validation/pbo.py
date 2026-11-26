"""Combinatorially symmetric cross-validation (PBO) for a small declared family."""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd


def probability_of_backtest_overfitting(
    returns: pd.DataFrame, *, contiguous_blocks: int = 10
) -> dict:
    """Estimate selection rank reversals; lower-ranked OOS winners count as overfit.

    Columns are candidate return series and rows are aligned sessions. Each split
    selects the in-sample best Sharpe candidate, then ranks it in the complementary
    out-of-sample blocks. The statistic is descriptive and only covers these columns.
    """
    data = returns.dropna(how="any").to_numpy(dtype=float)
    names = list(returns.columns)
    if len(names) < 2 or contiguous_blocks < 2 or contiguous_blocks % 2:
        raise ValueError("PBO needs multiple candidates and an even number of blocks")
    if len(data) < contiguous_blocks * 2:
        raise ValueError("PBO sample is too short for the requested contiguous blocks")
    blocks = [part for part in np.array_split(np.arange(len(data)), contiguous_blocks) if len(part)]
    selected_ranks: list[float] = []
    for in_sample_blocks in combinations(range(contiguous_blocks), contiguous_blocks // 2):
        in_set = set(in_sample_blocks)
        is_rows = np.concatenate([blocks[i] for i in range(contiguous_blocks) if i in in_set])
        oos_rows = np.concatenate([blocks[i] for i in range(contiguous_blocks) if i not in in_set])
        is_values = data[is_rows, :]
        oos_values = data[oos_rows, :]
        is_std = is_values.std(axis=0, ddof=1)
        is_sharpe = np.divide(
            is_values.mean(axis=0), is_std, out=np.zeros_like(is_std), where=is_std > 0
        )
        winner = int(np.argmax(is_sharpe))
        oos_std = oos_values.std(axis=0, ddof=1)
        oos_sharpe = np.divide(
            oos_values.mean(axis=0), oos_std, out=np.zeros_like(oos_std), where=oos_std > 0
        )
        # Average ranks handle exact ties. Rank 1 means best out of sample.
        order = pd.Series(-oos_sharpe).rank(method="average").to_numpy()
        selected_ranks.append(float(order[winner] / (len(names) + 1)))
    return {
        "method": "combinatorially_symmetric_cross_validation",
        "candidate_names": names,
        "contiguous_blocks": contiguous_blocks,
        "split_count": len(selected_ranks),
        "pbo_estimate": float(np.mean(np.asarray(selected_ranks) > 0.5)),
        "mean_selected_oos_rank_fraction": float(np.mean(selected_ranks)),
        "limitations": [
            "Only the supplied candidate family is represented.",
            "Prior Project #1 trials and other unrecorded research are not included.",
            "This estimate is not a pass/fail certificate and depends on the partition scheme.",
        ],
    }
