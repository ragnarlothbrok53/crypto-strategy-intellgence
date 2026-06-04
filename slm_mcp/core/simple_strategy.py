"""Simplified strategy system for AI-driven trading."""

import re
from dataclasses import dataclass, field
from typing import Any, Optional, Dict

import polars as pl

from .indicators import Indicators


@dataclass
class SimpleStrategy:
    """Simplified strategy definition using string expressions for conditions."""

    name: str
    description: str = ""
    indicators: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    long_entry: str = ""
    short_entry: str = ""
    exit_long: str = ""
    exit_short: str = ""
    stop_loss_pct: Optional[float] = None
    take_profit_pct: Optional[float] = None
    position_size_pct: float = 0.95


class SimpleStrategyBuilder:
    """Converts simple strategy definitions into trading signals."""

    def __init__(self):
        self.indicators_engine = Indicators()

    def build_signals(self, df: pl.DataFrame, strategy: SimpleStrategy) -> pl.DataFrame:
        result_df = df.clone()
        result_df = self._add_indicators(result_df, strategy.indicators)
        
        warmup_period = self._calculate_warmup_period(strategy.indicators)
        warmup_mask = pl.arange(0, pl.count()).alias("row_num") >= warmup_period

        long_entry = self._evaluate_condition(result_df, strategy.long_entry) & warmup_mask
        short_entry = self._evaluate_condition(result_df, strategy.short_entry) & warmup_mask
        exit_long = self._evaluate_condition(result_df, strategy.exit_long) & warmup_mask
        exit_short = self._evaluate_condition(result_df, strategy.exit_short) & warmup_mask

        return result_df.with_columns([
            long_entry.alias("enter_long"),
            short_entry.alias("enter_short"),
            (exit_long | exit_short).alias("exit")
        ])

    def _calculate_warmup_period(self, indicators: dict) -> int:
        max_period = 1
        for name, config in indicators.items():
            indicator_type = config.get("type")
            if indicator_type in ["sma", "ema", "rsi"]:
                period = config.get("period", 14)
                max_period = max(max_period, period + 5)
        return max_period

    def _add_indicators(
        self, df: pl.DataFrame, indicators: Dict[str, Dict[str, Any]]
    ) -> pl.DataFrame:
        result_df = df.clone()
        for name, config in indicators.items():
            indicator_type = config.get("type")
            if indicator_type == "sma":
                expr = self.indicators_engine.sma(config.get("price", "close"), config.get("period", 20))
                result_df = result_df.with_columns(expr.alias(name))
            elif indicator_type == "ema":
                expr = self.indicators_engine.ema(config.get("price", "close"), config.get("period", 20))
                result_df = result_df.with_columns(expr.alias(name))
            elif indicator_type == "rsi":
                expr = self.indicators_engine.rsi(config.get("price", "close"), config.get("period", 14))
                result_df = result_df.with_columns(expr.alias(name))
        return result_df

    def _evaluate_condition(self, df: pl.DataFrame, condition: str) -> pl.Expr:
        if not condition.strip():
            return pl.lit(False)

        try:
            return self._parse_condition(condition)
        except Exception:
            return pl.lit(False)

    def _parse_condition(self, condition: str) -> pl.Expr:
        condition = condition.strip()
        # Very simplified parsing for MCP
        
        if "crosses_above" in condition:
            left, right = condition.split("crosses_above")
            left_expr = self._get_operand(left)
            right_expr = self._get_operand(right)
            return (left_expr.shift(1) <= right_expr.shift(1)) & (left_expr > right_expr)

        if "crosses_below" in condition:
            left, right = condition.split("crosses_below")
            left_expr = self._get_operand(left)
            right_expr = self._get_operand(right)
            return (left_expr.shift(1) >= right_expr.shift(1)) & (left_expr < right_expr)
        
        if " > " in condition:
            left, right = condition.split(" > ")
            return self._get_operand(left) > self._get_operand(right)
            
        if " < " in condition:
            left, right = condition.split(" < ")
            return self._get_operand(left) < self._get_operand(right)
            
        return pl.lit(False)

    def _get_operand(self, operand: str) -> pl.Expr:
        operand = operand.strip()
        try:
            return pl.lit(float(operand))
        except ValueError:
            return pl.col(operand)
