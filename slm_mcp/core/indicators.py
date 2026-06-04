"""Technical indicators using Polars expressions."""

import polars as pl


class Indicators:
    """Vectorized technical indicators."""

    @staticmethod
    def sma(col: str = "close", period: int = 20) -> pl.Expr:
        """Simple Moving Average."""
        return pl.col(col).rolling_mean(window_size=period)

    @staticmethod
    def ema(col: str = "close", period: int = 20) -> pl.Expr:
        """Exponential Moving Average."""
        return pl.col(col).ewm_mean(span=period)

    @staticmethod
    def rsi(col: str = "close", period: int = 14) -> pl.Expr:
        """Relative Strength Index."""
        delta = pl.col(col).diff()
        gain = delta.clip(lower_bound=0).rolling_mean(window_size=period)
        loss = (-delta.clip(upper_bound=0)).rolling_mean(window_size=period)
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    @staticmethod
    def macd(
        col: str = "close", fast: int = 12, slow: int = 26, signal: int = 9
    ) -> tuple[pl.Expr, pl.Expr, pl.Expr]:
        """MACD (Moving Average Convergence Divergence)."""
        ema_fast = pl.col(col).ewm_mean(span=fast)
        ema_slow = pl.col(col).ewm_mean(span=slow)
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm_mean(span=signal)
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram

    @staticmethod
    def bollinger_bands(
        col: str = "close", period: int = 20, std: float = 2
    ) -> tuple[pl.Expr, pl.Expr, pl.Expr]:
        """Bollinger Bands."""
        middle = pl.col(col).rolling_mean(window_size=period)
        rolling_std = pl.col(col).rolling_std(window_size=period)
        upper = middle + (rolling_std * std)
        lower = middle - (rolling_std * std)
        return upper, middle, lower

    @staticmethod
    def atr(period: int = 14) -> pl.Expr:
        """Average True Range."""
        high_low = pl.col("high") - pl.col("low")
        high_close = (pl.col("high") - pl.col("close").shift(1)).abs()
        low_close = (pl.col("low") - pl.col("close").shift(1)).abs()
        tr = pl.max_horizontal([high_low, high_close, low_close])
        return tr.rolling_mean(window_size=period)

    @staticmethod
    def stochastic(period: int = 14) -> tuple[pl.Expr, pl.Expr]:
        """Stochastic Oscillator."""
        lowest_low = pl.col("low").rolling_min(window_size=period)
        highest_high = pl.col("high").rolling_max(window_size=period)
        k = 100 * (pl.col("close") - lowest_low) / (highest_high - lowest_low)
        d = k.rolling_mean(window_size=3)
        return k, d

    @staticmethod
    def vwap() -> pl.Expr:
        """Volume Weighted Average Price."""
        typical_price = (pl.col("high") + pl.col("low") + pl.col("close")) / 3
        return (typical_price * pl.col("volume")).cumsum() / pl.col("volume").cumsum()
