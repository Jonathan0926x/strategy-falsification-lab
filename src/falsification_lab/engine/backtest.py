"""Daily execution/accounting simulation with explicit event ordering."""

from __future__ import annotations

import math
from dataclasses import asdict

import pandas as pd

from falsification_lab.engine.models import BacktestResult, CostModel
from falsification_lab.strategies.monthly_sma import month_end_signals


def _empty_frame(columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(columns=columns)


def simulate(
    bars: pd.DataFrame,
    *,
    window_months: int | None = 12,
    initial_capital: float = 100_000.0,
    target_exposure: float = 0.95,
    costs: CostModel | None = None,
    delay_sessions: int = 0,
    benchmark: bool = False,
) -> BacktestResult:
    """Run one strategy or matched buy-and-hold path over validated daily bars.

    Each session applies prior orders at the open, applies effective splits and
    ex-date dividends to prior-close holdings, accrues zero cash return, marks at
    the raw close, then calculates a completed month-end signal for a future open.
    """
    if bars.empty:
        raise ValueError("Cannot simulate an empty market dataset")
    if initial_capital <= 0 or not 0 < target_exposure <= 1:
        raise ValueError("Initial capital and target exposure are invalid")
    if delay_sessions < 0:
        raise ValueError("delay_sessions cannot be negative")
    model = costs or CostModel()
    data = bars.reset_index(drop=True)
    signals = pd.DataFrame()
    signal_at: dict[pd.Timestamp, tuple[bool, float]] = {}
    if not benchmark:
        if window_months is None:
            raise ValueError("A strategy run needs a moving-average window")
        signals = month_end_signals(data, window_months)
        signal_at = {
            pd.Timestamp(row.month_end): (bool(row.is_long), float(row.moving_average))
            for row in signals.itertuples()
            if not pd.isna(row.is_long)
        }

    cash = float(initial_capital)
    shares = 0.0
    order_rows: list[dict] = []
    fill_rows: list[dict] = []
    action_rows: list[dict] = []
    pending: dict[int, list[int]] = {}
    daily_rows: list[dict] = []
    trade_rows: list[dict] = []
    active_trade: dict | None = None
    next_order_id = 1
    previous_signal: bool | None = None
    peak = float(initial_capital)
    turnover_notional = 0.0
    total_commission = total_spread = total_slippage = 0.0

    if benchmark:
        first_open = float(data.loc[0, "open"])
        quantity = math.floor(initial_capital * target_exposure / first_open)
        order_rows.append(
            {
                "order_id": next_order_id,
                "signal_date": "pre_sample",
                "scheduled_date": data.loc[0, "date"],
                "executed_date": None,
                "side": "buy",
                "submitted_qty": quantity,
                "filled_qty": 0,
                "status": "pending",
                "rejection_reason": "",
                "fill_price": None,
                "commission": 0.0,
                "spread_cost": 0.0,
                "slippage_cost": 0.0,
                "notional": 0.0,
            }
        )
        pending[0] = [0]
        next_order_id += 1

    for i, row in data.iterrows():
        date = pd.Timestamp(row["date"])
        old_shares = shares
        filled_quantities: list[float] = []

        # 1. Apply orders generated from earlier information at this session's open.
        for order_index in pending.pop(i, []):
            order = order_rows[order_index]
            raw_qty = float(order["submitted_qty"])
            ratio = float(row["split_coefficient"])
            # A pre-sample benchmark order is sized from today's already split-
            # adjusted raw open; it has no prior position to mechanically adjust.
            qty = raw_qty if order["signal_date"] == "pre_sample" else raw_qty * ratio
            open_price = float(row["open"])
            direction = 1.0 if qty > 0 else -1.0
            spread_cost = abs(qty) * open_price * model.half_spread_bps / 10_000.0
            slippage_cost = abs(qty) * open_price * model.slippage_bps / 10_000.0
            fill_price = open_price * (
                1.0 + direction * (model.half_spread_bps + model.slippage_bps) / 10_000.0
            )
            commission = model.commission_per_order
            notional = abs(qty * fill_price)
            new_cash = cash - qty * fill_price - commission
            reason = ""
            if qty < 0 and abs(qty) > old_shares * ratio + 1e-9:
                reason = "sell would create a short position"
            elif qty > 0 and new_cash < -1e-9:
                reason = "insufficient cash at next open after spread, slippage, and commission"

            order["executed_date"] = date
            order["fill_price"] = fill_price
            order["commission"] = commission
            order["spread_cost"] = spread_cost
            order["slippage_cost"] = slippage_cost
            order["notional"] = notional
            if reason:
                order["status"] = "rejected"
                order["rejection_reason"] = reason
                continue

            cash = new_cash
            order["status"] = "filled"
            order["filled_qty"] = qty
            filled_quantities.append(qty)
            turnover_notional += notional
            total_commission += commission
            total_spread += spread_cost
            total_slippage += slippage_cost
            fill_rows.append(
                {
                    "order_id": order["order_id"],
                    "date": date,
                    "side": order["side"],
                    "shares": qty,
                    "raw_open": open_price,
                    "fill_price": fill_price,
                    "notional": notional,
                    "commission": commission,
                    "spread_cost": spread_cost,
                    "slippage_cost": slippage_cost,
                }
            )

            if qty > 0 and old_shares == 0:
                active_trade = {
                    "entry_date": date,
                    "exit_date": None,
                    "entry_cost": qty * fill_price + commission,
                    "dividends": 0.0,
                    "shares": qty,
                    "status": "open",
                }
            elif qty < 0 and old_shares > 0 and active_trade is not None:
                active_trade["shares"] = max(0.0, active_trade["shares"] + qty)
                if active_trade["shares"] <= 1e-9:
                    pnl = (
                        abs(qty) * fill_price
                        - commission
                        - active_trade["entry_cost"]
                        + active_trade["dividends"]
                    )
                    trade_rows.append(
                        {
                            "entry_date": active_trade["entry_date"],
                            "exit_date": date,
                            "status": "closed",
                            "net_contribution": pnl,
                        }
                    )
                    active_trade = None

        # 2. Apply the split to prior-close holdings, then ex-date distribution.
        split_ratio = float(row["split_coefficient"])
        shares = old_shares * split_ratio + sum(filled_quantities)
        if split_ratio != 1.0:
            action_rows.append(
                {"date": date, "type": "split", "value": split_ratio, "shares_affected": old_shares}
            )
            if old_shares > 0 and active_trade is not None:
                active_trade["shares"] *= split_ratio
        dividend = float(row["dividend"])
        entitled_shares = old_shares * split_ratio
        if dividend:
            credit = entitled_shares * dividend
            cash += credit
            if active_trade is not None and entitled_shares > 0:
                active_trade["dividends"] += credit
            elif trade_rows and trade_rows[-1]["exit_date"] == date and entitled_shares > 0:
                trade_rows[-1]["net_contribution"] += credit
            action_rows.append(
                {
                    "date": date,
                    "type": "dividend",
                    "value": dividend,
                    "shares_affected": entitled_shares,
                    "cash_credit": credit,
                }
            )

        # 3. Cash return is explicitly zero in the frozen plan.
        # 4. Mark the portfolio at the raw close and save the daily ledger.
        close = float(row["close"])
        equity = cash + shares * close
        peak = max(peak, equity)
        drawdown = equity / peak - 1.0
        daily_rows.append(
            {
                "date": date,
                "close": close,
                "cash": cash,
                "shares": shares,
                "equity": equity,
                "drawdown": drawdown,
                "exposed": shares > 0,
            }
        )

        # 5-6. After a completed month-end close, submit a future-open order only
        # when the valid monthly signal changes.
        if not benchmark and date in signal_at:
            long_signal, _ = signal_at[date]
            if previous_signal is None or long_signal != previous_signal:
                target_shares = math.floor(target_exposure * equity / close) if long_signal else 0
                qty = target_shares - shares
                if qty:
                    order_id = next_order_id
                    next_order_id += 1
                    fill_index = i + 1 + delay_sessions
                    scheduled_date = (
                        data.loc[fill_index, "date"] if fill_index < len(data) else pd.NaT
                    )
                    order_rows.append(
                        {
                            "order_id": order_id,
                            "signal_date": date,
                            "scheduled_date": scheduled_date,
                            "executed_date": None,
                            "side": "buy" if qty > 0 else "sell",
                            "submitted_qty": qty,
                            "filled_qty": 0,
                            "status": "pending",
                            "rejection_reason": "",
                            "fill_price": None,
                            "commission": 0.0,
                            "spread_cost": 0.0,
                            "slippage_cost": 0.0,
                            "notional": 0.0,
                        }
                    )
                    if fill_index < len(data):
                        pending.setdefault(fill_index, []).append(len(order_rows) - 1)
                    order_rows[-1]["target_shares_at_signal"] = target_shares
                    order_rows[-1]["signal_equity"] = equity
                    order_rows[-1]["signal_close"] = close
                    order_rows[-1]["delay_sessions"] = delay_sessions
            previous_signal = long_signal

    if active_trade is not None:
        last_close = float(data.iloc[-1]["close"])
        contribution = (
            active_trade["shares"] * last_close
            - active_trade["entry_cost"]
            + active_trade["dividends"]
        )
        trade_rows.append(
            {
                "entry_date": active_trade["entry_date"],
                "exit_date": data.iloc[-1]["date"],
                "status": "open_marked",
                "net_contribution": contribution,
            }
        )
    for order in order_rows:
        if order["status"] == "pending":
            order["rejection_reason"] = "no eligible session remained in the supplied data"

    daily = pd.DataFrame(daily_rows)
    daily["return"] = daily["equity"].pct_change()
    if not daily.empty:
        daily.loc[0, "return"] = daily.loc[0, "equity"] / initial_capital - 1.0
    orders = pd.DataFrame(order_rows)
    fills = pd.DataFrame(fill_rows)
    actions = pd.DataFrame(action_rows)
    trades = pd.DataFrame(trade_rows)
    # Keep totals directly inspectable in the daily artifact for reconciliation.
    daily.attrs["initial_capital"] = initial_capital
    daily.attrs["total_commission"] = total_commission
    daily.attrs["total_spread_cost"] = total_spread
    daily.attrs["total_slippage_cost"] = total_slippage
    daily.attrs["turnover_notional"] = turnover_notional
    daily.attrs["cost_model"] = asdict(model)
    return BacktestResult(daily=daily, orders=orders, fills=fills, actions=actions, trades=trades)


def cash_baseline(bars: pd.DataFrame, *, initial_capital: float = 100_000.0) -> BacktestResult:
    """Return the aligned zero-yield cash path with no orders or market exposure."""
    daily = pd.DataFrame(
        {
            "date": pd.to_datetime(bars["date"]).to_numpy(),
            "close": pd.to_numeric(bars["close"]).to_numpy(dtype=float),
            "cash": float(initial_capital),
            "shares": 0.0,
            "equity": float(initial_capital),
            "drawdown": 0.0,
            "exposed": False,
            "return": 0.0,
        }
    )
    daily.attrs.update(
        {
            "initial_capital": float(initial_capital),
            "total_commission": 0.0,
            "total_spread_cost": 0.0,
            "total_slippage_cost": 0.0,
            "turnover_notional": 0.0,
            "cost_model": asdict(CostModel(0.0, 0.0, 0.0)),
        }
    )
    return BacktestResult(
        daily=daily,
        orders=_empty_frame(
            [
                "order_id",
                "signal_date",
                "scheduled_date",
                "executed_date",
                "side",
                "submitted_qty",
                "filled_qty",
                "status",
                "rejection_reason",
            ]
        ),
        fills=_empty_frame(
            [
                "order_id",
                "date",
                "side",
                "shares",
                "raw_open",
                "fill_price",
                "notional",
                "commission",
                "spread_cost",
                "slippage_cost",
            ]
        ),
        actions=_empty_frame(["date", "type", "value", "shares_affected"]),
        trades=_empty_frame(["entry_date", "exit_date", "status", "net_contribution"]),
    )
