"""Immutable execution parameters and result containers."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class CostModel:
    commission_per_order: float = 1.0
    half_spread_bps: float = 1.0
    slippage_bps: float = 1.0

    def scaled(self, multiplier: float) -> CostModel:
        return CostModel(
            commission_per_order=self.commission_per_order * multiplier,
            half_spread_bps=self.half_spread_bps * multiplier,
            slippage_bps=self.slippage_bps * multiplier,
        )


@dataclass
class BacktestResult:
    daily: pd.DataFrame
    orders: pd.DataFrame
    fills: pd.DataFrame
    actions: pd.DataFrame
    trades: pd.DataFrame
