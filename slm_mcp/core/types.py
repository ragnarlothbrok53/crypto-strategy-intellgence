"""Trading types and data structures."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
import polars as pl


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"


class PositionSide(Enum):
    LONG = "long"
    SHORT = "short"


@dataclass
class Trade:
    entry_time: datetime
    exit_time: Optional[datetime]
    side: PositionSide
    entry_price: float
    exit_price: Optional[float]
    size: float
    pnl: float = 0.0
    pnl_pct: float = 0.0
    fees: float = 0.0


@dataclass
class BacktestConfig:
    initial_capital: float = 10000
    fee_rate: float = 0.001
    slippage: float = 0.0005
    position_size_pct: float = 0.95


@dataclass
class BacktestResult:
    trades: list[Trade]
    equity_curve: pl.DataFrame
    metrics: dict
    execution_time_ms: float
