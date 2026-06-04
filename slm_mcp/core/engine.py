"""Vectorized trading engine using Polars."""

import time
import numpy as np
import polars as pl
from typing import Optional, List

from .indicators import Indicators
from .types import BacktestConfig, BacktestResult, PositionSide, Trade


class TradingEngine:

    def __init__(self, config: Optional[BacktestConfig] = None):
        self.config = config or BacktestConfig()
        self.indicators = Indicators()

    def backtest(self, df: pl.DataFrame, strategy_signals: pl.DataFrame) -> BacktestResult:
        start_time = time.perf_counter()

        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"DataFrame must contain columns: {required_cols}")

        signal_cols = ["enter_long", "enter_short", "exit"]
        if not all(col in strategy_signals.columns for col in signal_cols):
            raise ValueError(f"Strategy signals must contain columns: {signal_cols}")

        data = df.join(strategy_signals, on="timestamp", how="inner")

        positions = self._calculate_positions_vectorized(data)
        trades = self._extract_trades(positions)
        equity_curve = self._calculate_equity_curve(data, trades)
        metrics = self._calculate_metrics(trades, equity_curve)

        execution_time = (time.perf_counter() - start_time) * 1000

        return BacktestResult(
            trades=trades,
            equity_curve=equity_curve,
            metrics=metrics,
            execution_time_ms=execution_time,
        )

    def _calculate_positions_vectorized(self, data: pl.DataFrame) -> pl.DataFrame:
        return data.with_columns([
            self._get_position_state().alias("position_state"),
            (pl.col("close") * (1 + self.config.slippage)).alias("long_entry_price"),
            (pl.col("close") * (1 - self.config.slippage)).alias("short_entry_price"),
            (pl.col("close") * (1 - self.config.slippage)).alias("long_exit_price"),
            (pl.col("close") * (1 + self.config.slippage)).alias("short_exit_price"),
            (self.config.initial_capital * self.config.position_size_pct / pl.col("close")).alias("position_size"),
        ]).with_columns([
            (pl.col("close") * pl.col("position_size") * self.config.fee_rate).alias("fees")
        ])

    def _get_position_state(self) -> pl.Expr:
        return (
            pl.when(pl.col("enter_long")).then(pl.lit(1))
            .when(pl.col("enter_short")).then(pl.lit(-1))
            .when(pl.col("exit")).then(pl.lit(0))
            .otherwise(pl.lit(0))
        )

    def _extract_trades(self, positions: pl.DataFrame) -> List[Trade]:
        trades = []
        # Use simple iteration for trade extraction
        # convert to lazy or numpy if list of trades is massive
        pos_df = positions.to_dicts()
        current_position = None

        for row in pos_df:
            if row["position_state"] != 0 and current_position is None:
                current_position = Trade(
                    entry_time=row["timestamp"],
                    exit_time=None,
                    side=PositionSide.LONG if row["position_state"] > 0 else PositionSide.SHORT,
                    entry_price=row["long_entry_price"] if row["position_state"] > 0 else row["short_entry_price"],
                    exit_price=None,
                    size=row["position_size"],
                    fees=row["fees"],
                )

            elif row["position_state"] == 0 and current_position is not None:
                current_position.exit_time = row["timestamp"]
                current_position.exit_price = (
                    row["long_exit_price"] if current_position.side == PositionSide.LONG else row["short_exit_price"]
                )
                current_position.fees += row["fees"]

                if current_position.side == PositionSide.LONG:
                    pnl = (current_position.exit_price - current_position.entry_price) * current_position.size
                else:
                    pnl = (current_position.entry_price - current_position.exit_price) * current_position.size

                pnl -= current_position.fees
                current_position.pnl = pnl
                current_position.pnl_pct = (pnl / (current_position.entry_price * current_position.size)) * 100

                trades.append(current_position)
                current_position = None

        return trades

    def _calculate_equity_curve(self, data: pl.DataFrame, trades: List[Trade]) -> pl.DataFrame:
        timestamps = data.select("timestamp").to_series().to_list()
        equity_values = []
        current_equity = self.config.initial_capital
        
        # Simplified for demonstration
        trade_pnls = {t.exit_time: t.pnl for t in trades if t.exit_time}
        
        for ts in timestamps:
            if ts in trade_pnls:
                current_equity += trade_pnls[ts]
            equity_values.append(current_equity)
        
        return pl.DataFrame({
            "timestamp": timestamps,
            "equity": equity_values
        })

    def _calculate_metrics(self, trades: List[Trade], equity_curve: pl.DataFrame) -> dict:
        if not trades:
            return {
                "total_trades": 0,
                "win_rate": 0.0,
                "total_pnl": 0.0,
                "total_return_pct": 0.0,
                "profit_factor": 0.0,
            }

        pnls = np.array([t.pnl for t in trades])
        total_trades = len(trades)
        winning_trades = np.sum(pnls > 0)
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

        total_pnl = np.sum(pnls)
        total_return_pct = (total_pnl / self.config.initial_capital) * 100

        gross_profit = np.sum(pnls[pnls > 0]) if np.any(pnls > 0) else 0
        gross_loss = abs(np.sum(pnls[pnls < 0])) if np.any(pnls < 0) else 1
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

        return {
            "total_trades": total_trades,
            "win_rate": round(win_rate, 2),
            "total_pnl": round(total_pnl, 2),
            "total_return_pct": round(total_return_pct, 2),
            "profit_factor": round(profit_factor, 2),
            "winning_trades": int(winning_trades),
            "losing_trades": int(total_trades - winning_trades),
        }
