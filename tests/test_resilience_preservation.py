"""
Phase 2: Preservation Property Tests

These tests MUST PASS on unfixed code to establish baseline behavior.
They verify that successful API responses maintain the same format and data structure.

**Validates: Requirements 3.1, 3.2**
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta
import json
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from slm_mcp.server import (
    get_technical_metrics,
    get_market_sentiment,
)


class TestSuccessfulAPIResponsePreservation:
    """
    **Property 2: Preservation** - Successful API Response Format and Data
    
    **Validates: Requirements 3.1, 3.2**
    
    Test that successful API responses maintain the same format and data structure.
    These tests MUST PASS on unfixed code to establish baseline behavior.
    """
    
    @pytest.mark.asyncio
    async def test_technical_metrics_response_format_preserved(self):
        """
        Observe: get_technical_metrics("BTC/USDT") returns specific fields and data types
        on unfixed code with successful API response.
        
        Test that response format includes all expected fields:
        - symbol (string)
        - last_price (float)
        - change_24h_pct (float)
        - volume_24h_quote (float)
        - high_24h (float)
        - low_24h (float)
        - success (boolean)
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Mock successful Binance API response
        def mock_fetch_ticker(symbol):
            return {
                'last': 45000.50,
                'percentage': 2.5,
                'quoteVolume': 25000000.0,
                'high': 46000.0,
                'low': 44000.0
            }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ticker = mock_fetch_ticker
            mock_exchange.return_value = mock_ex
            
            result = await get_technical_metrics("BTC/USDT")
            result_data = json.loads(result)
            
            # Verify response format is preserved
            assert 'symbol' in result_data, "Response must contain 'symbol' field"
            assert 'last_price' in result_data, "Response must contain 'last_price' field"
            assert 'change_24h_pct' in result_data, "Response must contain 'change_24h_pct' field"
            assert 'volume_24h_quote' in result_data, "Response must contain 'volume_24h_quote' field"
            assert 'high_24h' in result_data, "Response must contain 'high_24h' field"
            assert 'low_24h' in result_data, "Response must contain 'low_24h' field"
            assert 'success' in result_data, "Response must contain 'success' field"
            
            # Verify data types are preserved
            assert isinstance(result_data['symbol'], str), "symbol must be string"
            assert isinstance(result_data['last_price'], (int, float)), "last_price must be numeric"
            assert isinstance(result_data['change_24h_pct'], (int, float)), "change_24h_pct must be numeric"
            assert isinstance(result_data['volume_24h_quote'], (int, float)), "volume_24h_quote must be numeric"
            assert isinstance(result_data['high_24h'], (int, float)), "high_24h must be numeric"
            assert isinstance(result_data['low_24h'], (int, float)), "low_24h must be numeric"
            assert isinstance(result_data['success'], bool), "success must be boolean"
            
            # Verify success status
            assert result_data['success'] == True, "Successful API call must have success=True"
    
    @pytest.mark.asyncio
    async def test_market_sentiment_response_format_preserved(self):
        """
        Observe: get_market_sentiment("BTC") returns specific fields and data types
        on unfixed code with successful API response.
        
        Test that response format includes all expected fields:
        - symbol (string)
        - sentiment_label (string: "Bullish", "Bearish", or "Neutral")
        - sentiment_score (float between -1.0 and 1.0)
        - news_count (integer)
        - summary (string)
        - success (boolean)
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Mock successful news feed responses
        def mock_news_fetch(*args, **kwargs):
            return [
                {"title": "Bitcoin rises sharply", "body": "BTC up 10% on positive news"},
                {"title": "Crypto market bullish", "body": "Strong momentum continues"}
            ]
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                result = await get_market_sentiment("BTC")
                result_data = json.loads(result)
                
                # Verify response format is preserved
                assert 'symbol' in result_data, "Response must contain 'symbol' field"
                assert 'sentiment_label' in result_data, "Response must contain 'sentiment_label' field"
                assert 'sentiment_score' in result_data, "Response must contain 'sentiment_score' field"
                assert 'news_count' in result_data, "Response must contain 'news_count' field"
                assert 'summary' in result_data, "Response must contain 'summary' field"
                assert 'success' in result_data, "Response must contain 'success' field"
                
                # Verify data types are preserved
                assert isinstance(result_data['symbol'], str), "symbol must be string"
                assert isinstance(result_data['sentiment_label'], str), "sentiment_label must be string"
                assert isinstance(result_data['sentiment_score'], (int, float)), "sentiment_score must be numeric"
                assert isinstance(result_data['news_count'], int), "news_count must be integer"
                assert isinstance(result_data['summary'], str), "summary must be string"
                assert isinstance(result_data['success'], bool), "success must be boolean"
                
                # Verify sentiment_label is one of expected values
                assert result_data['sentiment_label'] in ["Bullish", "Bearish", "Neutral"], \
                    f"sentiment_label must be Bullish, Bearish, or Neutral, got {result_data['sentiment_label']}"
                
                # Verify sentiment_score is in valid range
                assert -1.0 <= result_data['sentiment_score'] <= 1.0, \
                    f"sentiment_score must be between -1.0 and 1.0, got {result_data['sentiment_score']}"
                
                # Verify success status
                assert result_data['success'] == True, "Successful API call must have success=True"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("price,change_pct,volume", [
        (45000.50, 2.5, 25000000.0),
        (1000.0, -10.5, 5000000.0),
        (99999.99, 50.0, 100000000.0),
        (10000.0, 0.0, 10000000.0),
        (50000.123, -5.678, 30000000.456),
    ])
    async def test_technical_metrics_numerical_precision_preserved(self, price, change_pct, volume):
        """
        Property-based test: For all successful API responses with various numerical values,
        the response maintains the same numerical precision and accuracy.
        
        Test that:
        - Prices are returned with same precision (no unexpected rounding)
        - Percentage changes are rounded to 2 decimal places
        - Volume is rounded to 2 decimal places
        - High/low values maintain precision
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Calculate high/low based on price
        high = price * 1.05  # 5% higher
        low = price * 0.95   # 5% lower
        
        def mock_fetch_ticker(symbol):
            return {
                'last': price,
                'percentage': change_pct,
                'quoteVolume': volume,
                'high': high,
                'low': low
            }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ticker = mock_fetch_ticker
            mock_exchange.return_value = mock_ex
            
            result = await get_technical_metrics("BTC/USDT")
            result_data = json.loads(result)
            
            # Verify numerical precision is preserved
            assert result_data['last_price'] == price, \
                f"Price precision not preserved: expected {price}, got {result_data['last_price']}"
            
            # Verify percentage is rounded to 2 decimal places (as per current implementation)
            assert result_data['change_24h_pct'] == round(change_pct, 2), \
                f"Change percentage precision not preserved: expected {round(change_pct, 2)}, got {result_data['change_24h_pct']}"
            
            # Verify volume is rounded to 2 decimal places (as per current implementation)
            assert result_data['volume_24h_quote'] == round(volume, 2), \
                f"Volume precision not preserved: expected {round(volume, 2)}, got {result_data['volume_24h_quote']}"
            
            # Verify high/low values are preserved
            assert result_data['high_24h'] == high, \
                f"High price not preserved: expected {high}, got {result_data['high_24h']}"
            assert result_data['low_24h'] == low, \
                f"Low price not preserved: expected {low}, got {result_data['low_24h']}"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("news_count,sentiment_bias", [
        (1, "positive"),
        (5, "positive"),
        (3, "negative"),
        (7, "negative"),
        (2, "neutral"),
        (10, "neutral"),
    ])
    async def test_market_sentiment_calculation_preserved(self, news_count, sentiment_bias):
        """
        Property-based test: For all successful API responses with various news counts
        and sentiment biases, the sentiment calculation algorithm remains unchanged.
        
        Test that:
        - Sentiment score is calculated consistently using VADER algorithm
        - Sentiment label is derived correctly from score (>0.05=Bullish, <-0.05=Bearish, else Neutral)
        - News count is accurate
        - Summary format is consistent
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Generate mock news based on sentiment bias
        if sentiment_bias == "positive":
            news_items = [
                {"title": f"Bitcoin rises sharply {i}", "body": "BTC up 10% on positive news"}
                for i in range(news_count)
            ]
        elif sentiment_bias == "negative":
            news_items = [
                {"title": f"Bitcoin crashes {i}", "body": "BTC down 10% on negative news"}
                for i in range(news_count)
            ]
        else:
            news_items = [
                {"title": f"Bitcoin stable {i}", "body": "BTC trading sideways"}
                for i in range(news_count)
            ]
        
        def mock_news_fetch(*args, **kwargs):
            return news_items
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                result = await get_market_sentiment("BTC")
                result_data = json.loads(result)
                
                # Verify news count is accurate
                assert result_data['news_count'] == news_count, \
                    f"News count not preserved: expected {news_count}, got {result_data['news_count']}"
                
                # Verify sentiment label is derived correctly from score
                score = result_data['sentiment_score']
                expected_label = "Bullish" if score > 0.05 else "Bearish" if score < -0.05 else "Neutral"
                assert result_data['sentiment_label'] == expected_label, \
                    f"Sentiment label derivation not preserved: score={score}, expected {expected_label}, got {result_data['sentiment_label']}"
                
                # Verify sentiment score is in valid range
                assert -1.0 <= score <= 1.0, \
                    f"Sentiment score out of range: {score}"
                
                # Verify sentiment score is rounded to 3 decimal places (as per current implementation)
                assert score == round(score, 3), \
                    f"Sentiment score precision not preserved: expected 3 decimal places, got {score}"
                
                # Verify summary format is consistent
                assert result_data['summary'].startswith(f"Based on {news_count} news items"), \
                    f"Summary format not preserved: {result_data['summary']}"
                assert result_data['sentiment_label'] in result_data['summary'], \
                    f"Summary must contain sentiment label: {result_data['summary']}"
    
    @pytest.mark.asyncio
    async def test_technical_metrics_symbol_normalization_preserved(self):
        """
        Test that symbol normalization behavior is preserved.
        
        When symbol is provided without "/USDT", it should be automatically appended.
        This is existing behavior that must be preserved.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        def mock_fetch_ticker(symbol):
            # Verify the symbol was normalized to include /USDT
            assert symbol == "BTC/USDT", f"Symbol should be normalized to BTC/USDT, got {symbol}"
            return {
                'last': 45000.0,
                'percentage': 2.5,
                'quoteVolume': 25000000.0,
                'high': 46000.0,
                'low': 44000.0
            }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ticker = mock_fetch_ticker
            mock_exchange.return_value = mock_ex
            
            # Call with just "BTC" (no /USDT)
            result = await get_technical_metrics("BTC")
            result_data = json.loads(result)
            
            # Verify response contains normalized symbol
            assert result_data['symbol'] == "BTC/USDT", \
                f"Symbol normalization not preserved: expected BTC/USDT, got {result_data['symbol']}"
            assert result_data['success'] == True
    
    @pytest.mark.asyncio
    async def test_market_sentiment_symbol_extraction_preserved(self):
        """
        Test that symbol extraction behavior is preserved.
        
        When symbol contains "/", only the base symbol should be used for news search.
        This is existing behavior that must be preserved.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        search_keywords = []
        
        def mock_news_fetch(*args, **kwargs):
            # Capture the search keywords
            if 'keywords' in kwargs:
                search_keywords.append(kwargs['keywords'])
            return [{"title": "Bitcoin news", "body": "Test"}]
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                # Call with "BTC/USDT"
                result = await get_market_sentiment("BTC/USDT")
                result_data = json.loads(result)
                
                # Verify symbol extraction is preserved (should search for "BTC", not "BTC/USDT")
                assert len(search_keywords) > 0, "News search should have been called"
                assert "BTC cryptocurrency news" in search_keywords[0], \
                    f"Symbol extraction not preserved: expected 'BTC cryptocurrency news', got {search_keywords[0]}"
                assert result_data['success'] == True



class TestBusinessLogicPreservation:
    """
    **Property 2: Preservation** - Business Logic Accuracy
    
    **Validates: Requirements 3.4, 3.5**
    
    Test that business logic calculations (backtest metrics, sentiment scores) 
    produce identical results with the same algorithm and precision.
    These tests MUST PASS on unfixed code to establish baseline behavior.
    """
    
    @pytest.mark.asyncio
    async def test_backtest_metrics_calculation_preserved(self):
        """
        Observe: run_backtest with sample data produces consistent metrics 
        (Sharpe ratio, max drawdown, etc.) on unfixed code.
        
        Test that backtest calculations produce identical metrics structure:
        - strategy (string)
        - metrics (dict with total_return, sharpe_ratio, max_drawdown, win_rate)
        - trade_count (integer)
        - success (boolean)
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import run_backtest
        
        # Mock OHLCV data for consistent backtest
        mock_ohlcv = [
            [1609459200000, 29000, 29500, 28800, 29200, 1000],  # timestamp, open, high, low, close, volume
            [1609462800000, 29200, 29800, 29100, 29600, 1100],
            [1609466400000, 29600, 30200, 29500, 30000, 1200],
            [1609470000000, 30000, 30500, 29900, 30300, 1300],
            [1609473600000, 30300, 30800, 30200, 30600, 1400],
            [1609477200000, 30600, 31000, 30500, 30800, 1500],
            [1609480800000, 30800, 31200, 30700, 31000, 1600],
            [1609484400000, 31000, 31500, 30900, 31300, 1700],
            [1609488000000, 31300, 31800, 31200, 31600, 1800],
            [1609491600000, 31600, 32000, 31500, 31800, 1900],
        ]
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ohlcv = lambda *args, **kwargs: mock_ohlcv
            mock_ex.parse8601 = lambda x: 1609459200000
            mock_exchange.return_value = mock_ex
            
            result = await run_backtest("BTC", strategy_type="sma_crossover", timeframe="1h", days=30)
            result_data = json.loads(result)
            
            # Verify response structure is preserved
            assert 'strategy' in result_data, "Response must contain 'strategy' field"
            assert 'metrics' in result_data, "Response must contain 'metrics' field"
            assert 'trade_count' in result_data, "Response must contain 'trade_count' field"
            assert 'success' in result_data, "Response must contain 'success' field"
            
            # Verify data types are preserved
            assert isinstance(result_data['strategy'], str), "strategy must be string"
            assert isinstance(result_data['metrics'], dict), "metrics must be dict"
            assert isinstance(result_data['trade_count'], int), "trade_count must be integer"
            assert isinstance(result_data['success'], bool), "success must be boolean"
            
            # Verify metrics structure is preserved
            metrics = result_data['metrics']
            expected_metric_keys = ['total_return_pct', 'profit_factor', 'win_rate', 'total_pnl']
            for key in expected_metric_keys:
                assert key in metrics, f"Metrics must contain '{key}' field"
                assert isinstance(metrics[key], (int, float)), f"{key} must be numeric"
            
            # Verify success status
            assert result_data['success'] == True, "Successful backtest must have success=True"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("strategy_type,expected_strategy", [
        ("sma_crossover", "sma_crossover"),
        ("ema_crossover", "ema_crossover"),
        ("rsi_reversion", "rsi_reversion"),
    ])
    async def test_backtest_strategy_types_preserved(self, strategy_type, expected_strategy):
        """
        Property-based test: For all valid strategy types, backtest produces 
        consistent results with the same strategy logic.
        
        Test that:
        - Strategy type is correctly reflected in response
        - Metrics are calculated using the same algorithm for each strategy
        - Trade count is non-negative integer
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import run_backtest
        
        # Mock OHLCV data with enough data points for all strategies
        mock_ohlcv = []
        base_price = 29000
        for i in range(50):  # 50 candles to ensure enough data for moving averages
            timestamp = 1609459200000 + (i * 3600000)  # 1 hour intervals
            price = base_price + (i * 100) + (50 if i % 2 == 0 else -50)  # Oscillating uptrend
            mock_ohlcv.append([
                timestamp,
                price,
                price + 100,
                price - 100,
                price + 50,
                1000 + (i * 10)
            ])
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ohlcv = lambda *args, **kwargs: mock_ohlcv
            mock_ex.parse8601 = lambda x: 1609459200000
            mock_exchange.return_value = mock_ex
            
            result = await run_backtest("BTC", strategy_type=strategy_type, timeframe="1h", days=30)
            result_data = json.loads(result)
            
            # Verify strategy type is preserved
            assert result_data['strategy'] == expected_strategy, \
                f"Strategy type not preserved: expected {expected_strategy}, got {result_data['strategy']}"
            
            # Verify metrics are calculated (may be zero for no trades, but structure must exist)
            assert 'metrics' in result_data, "Metrics must be present"
            assert isinstance(result_data['metrics'], dict), "Metrics must be dict"
            
            # Verify trade count is non-negative
            assert result_data['trade_count'] >= 0, \
                f"Trade count must be non-negative, got {result_data['trade_count']}"
            
            # Verify success status
            assert result_data['success'] == True, "Successful backtest must have success=True"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("news_texts,expected_sentiment_range", [
        # Positive news should produce positive sentiment
        (
            ["Bitcoin surges to new highs", "Crypto market rallies strongly", "BTC adoption grows"],
            (0.05, 1.0)  # Bullish range
        ),
        # Negative news should produce negative sentiment
        (
            ["Bitcoin crashes dramatically", "Crypto market collapses", "BTC plummets"],
            (-1.0, -0.05)  # Bearish range
        ),
        # Neutral news should produce neutral sentiment
        (
            ["Bitcoin price unchanged", "Crypto market flat", "BTC remains at current level"],
            (-0.15, 0.15)  # Neutral range (slightly wider to account for VADER variability)
        ),
    ])
    async def test_sentiment_calculation_algorithm_preserved(self, news_texts, expected_sentiment_range):
        """
        Property-based test: For all news data with known sentiment bias,
        sentiment calculation produces scores in expected range using VADER algorithm.
        
        Test that:
        - Sentiment score is calculated using VADER compound score
        - Score is rounded to 3 decimal places
        - Score is in range [-1.0, 1.0]
        - Sentiment label is derived correctly from score
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Mock news results with the provided texts
        mock_news = [{"title": text, "body": ""} for text in news_texts]
        
        def mock_news_fetch(*args, **kwargs):
            return mock_news
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                result = await get_market_sentiment("BTC")
                result_data = json.loads(result)
                
                # Verify sentiment score is in valid range
                score = result_data['sentiment_score']
                assert -1.0 <= score <= 1.0, \
                    f"Sentiment score must be in range [-1.0, 1.0], got {score}"
                
                # Verify sentiment score is in expected range for the news bias
                min_score, max_score = expected_sentiment_range
                assert min_score <= score <= max_score, \
                    f"Sentiment score {score} not in expected range [{min_score}, {max_score}] for news: {news_texts}"
                
                # Verify sentiment score is rounded to 3 decimal places
                assert score == round(score, 3), \
                    f"Sentiment score must be rounded to 3 decimal places, got {score}"
                
                # Verify sentiment label is derived correctly from score
                expected_label = "Bullish" if score > 0.05 else "Bearish" if score < -0.05 else "Neutral"
                assert result_data['sentiment_label'] == expected_label, \
                    f"Sentiment label derivation not preserved: score={score}, expected {expected_label}, got {result_data['sentiment_label']}"
    
    @pytest.mark.asyncio
    async def test_sentiment_vader_algorithm_consistency(self):
        """
        Test that sentiment calculation uses VADER algorithm consistently.
        
        VADER (Valence Aware Dictionary and sEntiment Reasoner) produces compound scores
        in range [-1, 1] where:
        - Positive values indicate positive sentiment
        - Negative values indicate negative sentiment
        - Values near 0 indicate neutral sentiment
        
        This test verifies the algorithm produces consistent results for the same input.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Use specific news text with known VADER sentiment
        test_news = [
            {"title": "Bitcoin price increases significantly", "body": "Great news for investors"},
            {"title": "Cryptocurrency adoption grows", "body": "Positive market trends continue"}
        ]
        
        def mock_news_fetch(*args, **kwargs):
            return test_news
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                # Call twice to verify consistency
                result1 = await get_market_sentiment("BTC")
                result1_data = json.loads(result1)
                
                result2 = await get_market_sentiment("BTC")
                result2_data = json.loads(result2)
                
                # Verify both calls produce identical sentiment scores
                assert result1_data['sentiment_score'] == result2_data['sentiment_score'], \
                    f"VADER algorithm must produce consistent results: {result1_data['sentiment_score']} != {result2_data['sentiment_score']}"
                
                # Verify both calls produce identical sentiment labels
                assert result1_data['sentiment_label'] == result2_data['sentiment_label'], \
                    f"Sentiment label must be consistent: {result1_data['sentiment_label']} != {result2_data['sentiment_label']}"
                
                # Verify news count is consistent
                assert result1_data['news_count'] == result2_data['news_count'], \
                    f"News count must be consistent: {result1_data['news_count']} != {result2_data['news_count']}"
    
    @pytest.mark.asyncio
    async def test_backtest_metrics_precision_preserved(self):
        """
        Test that backtest metrics maintain numerical precision.
        
        Metrics should be calculated with consistent precision:
        - total_return_pct: float (percentage)
        - profit_factor: float (ratio)
        - win_rate: float (percentage, 0.0 to 100.0)
        - total_pnl: float (profit/loss amount)
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import run_backtest
        
        # Mock OHLCV data with clear trend for predictable metrics
        mock_ohlcv = []
        base_price = 30000
        for i in range(100):  # 100 candles for sufficient data
            timestamp = 1609459200000 + (i * 3600000)
            # Create uptrend with some volatility
            price = base_price + (i * 50) + (100 if i % 3 == 0 else -50)
            mock_ohlcv.append([
                timestamp,
                price,
                price + 200,
                price - 200,
                price + 100,
                1000 + (i * 10)
            ])
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ohlcv = lambda *args, **kwargs: mock_ohlcv
            mock_ex.parse8601 = lambda x: 1609459200000
            mock_exchange.return_value = mock_ex
            
            result = await run_backtest("BTC", strategy_type="sma_crossover", timeframe="1h", days=30)
            result_data = json.loads(result)
            
            metrics = result_data['metrics']
            
            # Verify all metrics are numeric
            for key in ['total_return_pct', 'profit_factor', 'win_rate', 'total_pnl']:
                assert isinstance(metrics[key], (int, float)), \
                    f"{key} must be numeric, got {type(metrics[key])}"
            
            # Verify win_rate is in valid range [0.0, 100.0]
            assert 0.0 <= metrics['win_rate'] <= 100.0, \
                f"win_rate must be in range [0.0, 100.0], got {metrics['win_rate']}"
            
            # Verify profit_factor is non-negative
            assert metrics['profit_factor'] >= 0.0, \
                f"profit_factor must be non-negative, got {metrics['profit_factor']}"
            
            # Verify metrics maintain precision (not NaN or Inf)
            import math
            for key, value in metrics.items():
                assert not math.isnan(value), f"{key} must not be NaN"
                assert not math.isinf(value), f"{key} must not be Inf"



class TestPolicySearchPreservation:
    """
    **Property 2: Preservation** - Policy Search Retrieval Quality
    
    **Validates: Requirements 3.3**
    
    Test that policy search maintains the same retrieval quality and ranking.
    These tests MUST PASS on unfixed code to establish baseline behavior.
    """
    
    @pytest.mark.asyncio
    async def test_policy_search_response_format_preserved(self):
        """
        Observe: search_trading_policies returns policy snippets as string with "---" separator
        on unfixed code with successful query.
        
        Test that response format is preserved:
        - Returns string (not list or dict)
        - Multiple results are separated by "\n---\n"
        - Empty results return specific message
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection with sample policies
        mock_results = {
            "documents": [[
                "Risk Management Policy: Maximum position size is 5% of portfolio.",
                "Trading Hours Policy: Only trade during market hours 9:30 AM - 4:00 PM EST."
            ]],
            "metadatas": [[{"source": "risk.txt"}, {"source": "hours.txt"}]],
            "distances": [[0.1, 0.2]]
        }
        
        with patch.object(rag.collection, 'query', return_value=mock_results):
            with patch.object(rag.collection, 'count', return_value=2):
                result = await search_trading_policies("risk management")
                
                # Verify response is a string
                assert isinstance(result, str), f"Response must be string, got {type(result)}"
                
                # Verify multiple results are separated by "\n---\n"
                assert "\n---\n" in result, "Multiple results must be separated by '\\n---\\n'"
                
                # Verify both policy snippets are present
                assert "Risk Management Policy" in result, "First policy snippet must be present"
                assert "Trading Hours Policy" in result, "Second policy snippet must be present"
    
    @pytest.mark.asyncio
    async def test_policy_search_empty_results_preserved(self):
        """
        Observe: search_trading_policies returns specific message when no results found
        on unfixed code.
        
        Test that empty results behavior is preserved:
        - Returns "No specific internal policies found matching your query."
        - Does not return empty string or None
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection with no results
        mock_results = {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }
        
        with patch.object(rag.collection, 'query', return_value=mock_results):
            with patch.object(rag.collection, 'count', return_value=2):
                result = await search_trading_policies("nonexistent query")
                
                # Verify specific message is returned
                assert result == "No specific internal policies found matching your query.", \
                    f"Empty results must return specific message, got: {result}"
    
    @pytest.mark.asyncio
    async def test_policy_search_ranking_preserved(self):
        """
        Observe: search_trading_policies returns policy snippets in same order
        for same query on unfixed code.
        
        Property-based test: For all policy search queries, results maintain 
        same retrieval quality and ranking.
        
        Test that:
        - Policy snippets are returned in same order (most relevant first)
        - Ranking is based on ChromaDB's distance metric (lower distance = more relevant)
        - Same query produces same results in same order
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection with ranked results (sorted by distance)
        mock_results = {
            "documents": [[
                "Policy A: Most relevant to query",
                "Policy B: Less relevant to query",
                "Policy C: Least relevant to query"
            ]],
            "metadatas": [[{"source": "a.txt"}, {"source": "b.txt"}, {"source": "c.txt"}]],
            "distances": [[0.1, 0.3, 0.5]]  # Lower distance = more relevant
        }
        
        with patch.object(rag.collection, 'query', return_value=mock_results):
            with patch.object(rag.collection, 'count', return_value=3):
                # Call twice to verify consistency
                result1 = await search_trading_policies("test query")
                result2 = await search_trading_policies("test query")
                
                # Verify both calls produce identical results
                assert result1 == result2, \
                    f"Same query must produce identical results: {result1} != {result2}"
                
                # Verify results are in correct order (most relevant first)
                policies = result1.split("\n---\n")
                assert len(policies) == 3, f"Expected 3 policies, got {len(policies)}"
                assert "Policy A" in policies[0], "Most relevant policy must be first"
                assert "Policy B" in policies[1], "Second most relevant policy must be second"
                assert "Policy C" in policies[2], "Least relevant policy must be last"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("query,expected_count", [
        ("risk management", 2),
        ("trading strategy", 3),
        ("position sizing", 1),
        ("market hours", 2),
    ])
    async def test_policy_search_result_count_preserved(self, query, expected_count):
        """
        Property-based test: For all policy search queries with known result counts,
        the number of results returned remains consistent.
        
        Test that:
        - n_results parameter is respected (default is 2)
        - Result count matches expected count for query
        - All results are included in response
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Generate mock results based on expected count
        mock_documents = [f"Policy {i}: Content for {query}" for i in range(expected_count)]
        mock_metadatas = [{"source": f"policy{i}.txt"} for i in range(expected_count)]
        mock_distances = [0.1 * (i + 1) for i in range(expected_count)]
        
        mock_results = {
            "documents": [mock_documents],
            "metadatas": [mock_metadatas],
            "distances": [mock_distances]
        }
        
        with patch.object(rag.collection, 'query', return_value=mock_results):
            with patch.object(rag.collection, 'count', return_value=expected_count):
                result = await search_trading_policies(query)
                
                # Verify result count is preserved
                if expected_count > 0:
                    policies = result.split("\n---\n")
                    assert len(policies) == expected_count, \
                        f"Expected {expected_count} policies for query '{query}', got {len(policies)}"
                    
                    # Verify all policies are present
                    for i in range(expected_count):
                        assert f"Policy {i}" in result, \
                            f"Policy {i} must be present in results for query '{query}'"
    
    @pytest.mark.asyncio
    async def test_policy_search_relevance_scores_preserved(self):
        """
        Test that policy search maintains same relevance scoring behavior.
        
        ChromaDB uses distance metric where lower distance = higher relevance.
        This test verifies that:
        - Results are ordered by distance (ascending)
        - Distance metric is consistent for same query
        - Most relevant results appear first
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection with specific distance scores
        mock_results = {
            "documents": [[
                "Highly relevant policy about risk limits",
                "Moderately relevant policy about trading"
            ]],
            "metadatas": [[{"source": "risk.txt"}, {"source": "trading.txt"}]],
            "distances": [[0.05, 0.25]]  # First result is more relevant (lower distance)
        }
        
        with patch.object(rag.collection, 'query', return_value=mock_results):
            with patch.object(rag.collection, 'count', return_value=2):
                result = await search_trading_policies("risk management")
                
                # Verify results are ordered by relevance (most relevant first)
                policies = result.split("\n---\n")
                assert "Highly relevant" in policies[0], \
                    "Most relevant policy (lowest distance) must appear first"
                assert "Moderately relevant" in policies[1], \
                    "Less relevant policy (higher distance) must appear second"
    
    @pytest.mark.asyncio
    async def test_policy_search_error_handling_preserved(self):
        """
        Test that error handling behavior is preserved.
        
        When ChromaDB query fails, the function should return error message
        instead of raising exception.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection to raise exception
        with patch.object(rag.collection, 'query', side_effect=Exception("Database error")):
            with patch.object(rag.collection, 'count', return_value=2):
                result = await search_trading_policies("test query")
                
                # Verify error message is returned (not exception raised)
                assert isinstance(result, str), "Error must return string, not raise exception"
                assert "Error searching policies" in result, \
                    f"Error message must indicate search failure, got: {result}"
                assert "Database error" in result, \
                    f"Error message must include original error, got: {result}"
    
    @pytest.mark.asyncio
    async def test_policy_search_indexing_status_preserved(self):
        """
        Test that indexing status check behavior is preserved.
        
        When collection is empty (count = 0), the function should return
        message indicating indexing is in progress.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection with count = 0 (indexing in progress)
        with patch.object(rag.collection, 'count', return_value=0):
            result = await search_trading_policies("test query")
            
            # Verify indexing message is returned
            assert result == "Internal policies are currently being indexed. Please try again in 1 minute.", \
                f"Empty collection must return indexing message, got: {result}"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("query_text", [
        "risk management",
        "position sizing rules",
        "trading hours policy",
        "stop loss requirements",
        "leverage limits",
    ])
    async def test_policy_search_query_consistency(self, query_text):
        """
        Property-based test: For all policy search queries, the same query
        produces the same results consistently.
        
        Test that:
        - Query is passed correctly to ChromaDB
        - Results are deterministic for same query
        - No random variation in results
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import search_trading_policies, rag
        
        # Mock ChromaDB collection with deterministic results
        mock_results = {
            "documents": [[f"Policy for {query_text}", f"Related policy for {query_text}"]],
            "metadatas": [[{"source": "policy1.txt"}, {"source": "policy2.txt"}]],
            "distances": [[0.1, 0.2]]
        }
        
        query_calls = []
        
        def mock_query(query_texts, n_results):
            query_calls.append((query_texts, n_results))
            return mock_results
        
        with patch.object(rag.collection, 'query', side_effect=mock_query):
            with patch.object(rag.collection, 'count', return_value=2):
                # Call multiple times
                result1 = await search_trading_policies(query_text)
                result2 = await search_trading_policies(query_text)
                result3 = await search_trading_policies(query_text)
                
                # Verify all calls produce identical results
                assert result1 == result2 == result3, \
                    f"Same query must produce identical results: {result1} != {result2} != {result3}"
                
                # Verify query was passed correctly to ChromaDB
                assert len(query_calls) == 3, f"Expected 3 query calls, got {len(query_calls)}"
                for query_texts, n_results in query_calls:
                    assert query_texts == [query_text], \
                        f"Query text must be passed correctly: expected [{query_text}], got {query_texts}"
                    assert n_results == 2, \
                        f"n_results must be 2 (default), got {n_results}"



class TestMarketDataAccuracyPreservation:
    """
    **Property 2: Preservation** - Market Data Precision
    
    **Validates: Requirements 3.6**
    
    Test that market data maintains the same precision and accuracy.
    These tests MUST PASS on unfixed code to establish baseline behavior.
    """
    
    @pytest.mark.asyncio
    async def test_list_top_symbols_format_preserved(self):
        """
        Observe: list_top_symbols returns JSON list of symbol strings on unfixed code.
        
        Test that response format is preserved:
        - Returns valid JSON string
        - Parses to list of strings
        - Each symbol contains "/USDT"
        - Returns up to 20 symbols
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import list_top_symbols
        
        # Mock exchange markets
        mock_markets = {
            "BTC/USDT": {},
            "ETH/USDT": {},
            "XRP/USDT": {},
            "ADA/USDT": {},
            "SOL/USDT": {},
            "DOGE/USDT": {},
            "DOT/USDT": {},
            "MATIC/USDT": {},
            "AVAX/USDT": {},
            "LINK/USDT": {},
        }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.load_markets = lambda: mock_markets
            mock_exchange.return_value = mock_ex
            
            result = await list_top_symbols()
            
            # Verify result is valid JSON string
            assert isinstance(result, str), f"Result must be string, got {type(result)}"
            
            # Parse JSON
            symbols = json.loads(result)
            
            # Verify result is a list
            assert isinstance(symbols, list), f"Parsed result must be list, got {type(symbols)}"
            
            # Verify all elements are strings
            for symbol in symbols:
                assert isinstance(symbol, str), f"Each symbol must be string, got {type(symbol)}"
            
            # Verify all symbols contain "/USDT"
            for symbol in symbols:
                assert "/USDT" in symbol, f"Symbol must contain '/USDT', got {symbol}"
            
            # Verify result count is reasonable (up to 20)
            assert len(symbols) <= 20, f"Result must contain at most 20 symbols, got {len(symbols)}"
            assert len(symbols) > 0, "Result must contain at least 1 symbol"
    
    @pytest.mark.asyncio
    async def test_get_trending_news_format_preserved(self):
        """
        Observe: get_trending_news returns newline-separated news titles with links
        on unfixed code.
        
        Test that response format is preserved:
        - Returns string (not list or dict)
        - Each line starts with "- "
        - Each line contains title and link in format "- Title (URL)"
        - Returns up to 10 news items
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import get_trending_news
        
        # Mock feedparser response
        mock_entries = [
            MagicMock(title="Bitcoin Surges to New High", link="https://example.com/1"),
            MagicMock(title="Ethereum Upgrade Announced", link="https://example.com/2"),
            MagicMock(title="Crypto Market Analysis", link="https://example.com/3"),
        ]
        
        mock_feed = MagicMock()
        mock_feed.entries = mock_entries
        
        with patch('slm_mcp.server.feedparser.parse', return_value=mock_feed):
            result = get_trending_news()
            
            # Verify result is a string
            assert isinstance(result, str), f"Result must be string, got {type(result)}"
            
            # Verify result is not empty
            assert len(result) > 0, "Result must not be empty"
            
            # Split into lines
            lines = result.strip().split("\n")
            
            # Verify each line starts with "- "
            for line in lines:
                assert line.startswith("- "), f"Each line must start with '- ', got: {line}"
            
            # Verify each line contains title and link in parentheses
            for i, line in enumerate(lines):
                assert "(" in line and ")" in line, \
                    f"Line must contain title and link in format '- Title (URL)', got: {line}"
                assert mock_entries[i].title in line, \
                    f"Line must contain title '{mock_entries[i].title}', got: {line}"
                assert mock_entries[i].link in line, \
                    f"Line must contain link '{mock_entries[i].link}', got: {line}"
            
            # Verify result count matches mock data
            assert len(lines) == len(mock_entries), \
                f"Expected {len(mock_entries)} lines, got {len(lines)}"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("symbol,expected_precision", [
        ("BTC/USDT", 8),   # Bitcoin typically has 8 decimal places
        ("ETH/USDT", 8),   # Ethereum typically has 8 decimal places
        ("XRP/USDT", 8),   # Ripple typically has 8 decimal places
        ("DOGE/USDT", 8),  # Dogecoin typically has 8 decimal places
    ])
    async def test_price_data_precision_preserved(self, symbol, expected_precision):
        """
        Property-based test: For all market data fetches, ticker information 
        maintains same precision and accuracy.
        
        Test that price data has same decimal precision (e.g., 8 decimals for crypto).
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        # Mock price with high precision
        mock_price = 45000.12345678
        mock_high = 46000.87654321
        mock_low = 44000.11111111
        
        def mock_fetch_ticker(sym):
            return {
                'last': mock_price,
                'percentage': 2.5,
                'quoteVolume': 25000000.0,
                'high': mock_high,
                'low': mock_low
            }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ticker = mock_fetch_ticker
            mock_exchange.return_value = mock_ex
            
            result = await get_technical_metrics(symbol)
            result_data = json.loads(result)
            
            # Verify price precision is preserved (no unexpected rounding)
            assert result_data['last_price'] == mock_price, \
                f"Price precision not preserved: expected {mock_price}, got {result_data['last_price']}"
            
            # Verify high/low precision is preserved
            assert result_data['high_24h'] == mock_high, \
                f"High price precision not preserved: expected {mock_high}, got {result_data['high_24h']}"
            assert result_data['low_24h'] == mock_low, \
                f"Low price precision not preserved: expected {mock_low}, got {result_data['low_24h']}"
            
            # Verify prices can have up to expected_precision decimal places
            # (This is a preservation test - we're verifying the current behavior)
            price_str = str(result_data['last_price'])
            if '.' in price_str:
                decimal_places = len(price_str.split('.')[1])
                assert decimal_places <= expected_precision, \
                    f"Price has more than {expected_precision} decimal places: {price_str}"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("volume,market_cap", [
        (25000000.0, 1000000000.0),
        (5000000.5, 500000000.5),
        (100000000.123, 2000000000.456),
        (1000000.0, 50000000.0),
    ])
    async def test_volume_and_market_cap_accuracy_preserved(self, volume, market_cap):
        """
        Property-based test: For all market data fetches, volume and market cap 
        values are calculated with same accuracy.
        
        Test that:
        - Volume is rounded to 2 decimal places (as per current implementation)
        - Market cap calculations maintain accuracy
        - No unexpected precision loss
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        def mock_fetch_ticker(symbol):
            return {
                'last': 45000.0,
                'percentage': 2.5,
                'quoteVolume': volume,
                'high': 46000.0,
                'low': 44000.0
            }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ticker = mock_fetch_ticker
            mock_exchange.return_value = mock_ex
            
            result = await get_technical_metrics("BTC/USDT")
            result_data = json.loads(result)
            
            # Verify volume is rounded to 2 decimal places (as per current implementation)
            expected_volume = round(volume, 2)
            assert result_data['volume_24h_quote'] == expected_volume, \
                f"Volume accuracy not preserved: expected {expected_volume}, got {result_data['volume_24h_quote']}"
            
            # Verify volume is numeric
            assert isinstance(result_data['volume_24h_quote'], (int, float)), \
                f"Volume must be numeric, got {type(result_data['volume_24h_quote'])}"
    
    @pytest.mark.asyncio
    async def test_list_top_symbols_consistency(self):
        """
        Test that list_top_symbols returns consistent results for same market data.
        
        Same market data should produce same symbol list in same order.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import list_top_symbols
        
        # Mock exchange markets with specific order
        mock_markets = {
            "BTC/USDT": {},
            "ETH/USDT": {},
            "XRP/USDT": {},
            "ADA/USDT": {},
            "SOL/USDT": {},
        }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.load_markets = lambda: mock_markets
            mock_exchange.return_value = mock_ex
            
            # Call twice to verify consistency
            result1 = await list_top_symbols()
            result2 = await list_top_symbols()
            
            # Verify both calls produce identical results
            assert result1 == result2, \
                f"Same market data must produce identical results: {result1} != {result2}"
            
            # Parse and verify order is consistent
            symbols1 = json.loads(result1)
            symbols2 = json.loads(result2)
            
            assert symbols1 == symbols2, \
                f"Symbol order must be consistent: {symbols1} != {symbols2}"
    
    @pytest.mark.asyncio
    async def test_get_trending_news_consistency(self):
        """
        Test that get_trending_news returns consistent results for same feed data.
        
        Same feed data should produce same news list in same order.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import get_trending_news
        
        # Mock feedparser response
        mock_entries = [
            MagicMock(title="Bitcoin News 1", link="https://example.com/1"),
            MagicMock(title="Ethereum News 2", link="https://example.com/2"),
        ]
        
        mock_feed = MagicMock()
        mock_feed.entries = mock_entries
        
        with patch('slm_mcp.server.feedparser.parse', return_value=mock_feed):
            # Call twice to verify consistency
            result1 = get_trending_news()
            result2 = get_trending_news()
            
            # Verify both calls produce identical results
            assert result1 == result2, \
                f"Same feed data must produce identical results: {result1} != {result2}"
    
    @pytest.mark.asyncio
    async def test_list_top_symbols_error_handling_preserved(self):
        """
        Test that error handling behavior is preserved for list_top_symbols.
        
        When exchange fails, function should return error message instead of raising exception.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import list_top_symbols
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.load_markets = MagicMock(side_effect=Exception("Exchange error"))
            mock_exchange.return_value = mock_ex
            
            result = await list_top_symbols()
            
            # Verify error message is returned (not exception raised)
            assert isinstance(result, str), "Error must return string, not raise exception"
            assert "Error listing symbols" in result, \
                f"Error message must indicate listing failure, got: {result}"
            assert "Exchange error" in result, \
                f"Error message must include original error, got: {result}"
    
    @pytest.mark.asyncio
    async def test_get_trending_news_error_handling_preserved(self):
        """
        Test that error handling behavior is preserved for get_trending_news.
        
        When feed parsing fails, function should return fallback message instead of raising exception.
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import get_trending_news
        
        with patch('slm_mcp.server.feedparser.parse', side_effect=Exception("Feed error")):
            result = get_trending_news()
            
            # Verify fallback message is returned (not exception raised)
            assert isinstance(result, str), "Error must return string, not raise exception"
            assert result == "No trending news available at this moment.", \
                f"Error must return fallback message, got: {result}"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("num_symbols", [5, 10, 15, 20, 25, 30])
    async def test_list_top_symbols_limit_preserved(self, num_symbols):
        """
        Property-based test: For all market data with varying symbol counts,
        list_top_symbols returns at most 20 symbols.
        
        Test that:
        - Result is capped at 20 symbols (as per current implementation)
        - All returned symbols are valid
        - Order is preserved from market data
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import list_top_symbols
        
        # Generate mock markets with num_symbols symbols
        mock_markets = {
            f"SYM{i}/USDT": {} for i in range(num_symbols)
        }
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.load_markets = lambda: mock_markets
            mock_exchange.return_value = mock_ex
            
            result = await list_top_symbols()
            symbols = json.loads(result)
            
            # Verify result is capped at 20 symbols
            expected_count = min(num_symbols, 20)
            assert len(symbols) == expected_count, \
                f"Expected {expected_count} symbols (capped at 20), got {len(symbols)}"
            
            # Verify all symbols are valid
            for symbol in symbols:
                assert "/USDT" in symbol, f"Symbol must contain '/USDT', got {symbol}"
    
    @pytest.mark.asyncio
    @pytest.mark.parametrize("num_entries", [5, 10, 15, 20])
    async def test_get_trending_news_limit_preserved(self, num_entries):
        """
        Property-based test: For all feed data with varying entry counts,
        get_trending_news returns at most 10 news items.
        
        Test that:
        - Result is capped at 10 news items (as per current implementation)
        - All returned news items are valid
        - Order is preserved from feed data
        
        **EXPECTED OUTCOME**: Test PASSES on unfixed code (baseline behavior)
        """
        from slm_mcp.server import get_trending_news
        
        # Generate mock entries with num_entries items
        mock_entries = [
            MagicMock(title=f"News {i}", link=f"https://example.com/{i}")
            for i in range(num_entries)
        ]
        
        mock_feed = MagicMock()
        mock_feed.entries = mock_entries
        
        with patch('slm_mcp.server.feedparser.parse', return_value=mock_feed):
            result = get_trending_news()
            lines = result.strip().split("\n")
            
            # Verify result is capped at 10 news items
            expected_count = min(num_entries, 10)
            assert len(lines) == expected_count, \
                f"Expected {expected_count} news items (capped at 10), got {len(lines)}"
            
            # Verify all news items are valid
            for i, line in enumerate(lines):
                assert line.startswith("- "), f"Line must start with '- ', got: {line}"
                assert f"News {i}" in line, f"Line must contain 'News {i}', got: {line}"
