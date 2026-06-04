"""
Phase 1: Bug Condition Exploration Tests

These tests MUST FAIL on unfixed code to demonstrate the bugs exist.
They encode the expected behavior and will validate the fix when it passes.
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
    list_top_symbols,
    run_backtest,
    get_trending_news
)


class TestRateLimitingWithRetry:
    """
    **Property 1: Fault Condition** - Rate Limiting Without Retry
    
    **Validates: Requirements 1.1, 1.3**
    
    Test that get_technical_metrics retries with exponential backoff when rate limited.
    """
    
    @pytest.mark.asyncio
    async def test_rate_limit_retry_on_429_error(self):
        """
        Test that get_technical_metrics("BTC/USDT") retries with exponential backoff 
        (1s, 2s, 4s, 8s) up to 3 times when rate limited.
        
        Simulate Binance API returning 429 error on first 2 attempts, success on 3rd attempt.
        Assert that the function succeeds after retries instead of failing immediately.
        
        **EXPECTED OUTCOME on UNFIXED code**: Test FAILS (no retry logic)
        **EXPECTED OUTCOME on FIXED code**: Test PASSES (retry logic works)
        """
        call_count = 0
        
        async def mock_fetch_ticker(symbol):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                # Simulate rate limit error on first 2 attempts
                error = Exception("429 Too Many Requests")
                error.args = ("429 Too Many Requests",)
                raise error
            else:
                # Success on 3rd attempt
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
            
            # This should succeed after retries
            result = await get_technical_metrics("BTC/USDT")
            result_data = json.loads(result)
            
            # Should have succeeded after retries
            assert result_data['success'] == True, f"Expected success but got: {result_data}"
            assert result_data['last_price'] == 45000.0
            assert call_count == 3, f"Expected 3 calls (2 failures + 1 success), got {call_count}"


class TestTimeoutHandling:
    """
    **Property 1: Fault Condition** - Timeout Without Handling
    
    **Validates: Requirements 1.2, 1.3**
    
    Test that get_market_sentiment times out after 5 seconds per service.
    """
    
    @pytest.mark.asyncio
    async def test_timeout_after_5_seconds(self):
        """
        Test that get_market_sentiment("BTC") times out after 5 seconds per service 
        instead of hanging indefinitely.
        
        Simulate news feed service taking 15 seconds to respond.
        Assert that the function returns within 5 seconds with timeout handling.
        
        **EXPECTED OUTCOME on UNFIXED code**: Test FAILS (hangs or times out after 30+ seconds)
        **EXPECTED OUTCOME on FIXED code**: Test PASSES (times out after 5 seconds)
        """
        def slow_news_fetch(*args, **kwargs):
            # Simulate slow service taking 15 seconds
            import time
            time.sleep(15)
            return []
        
        start_time = datetime.now()
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = slow_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                # This should timeout after ~5 seconds, not hang for 15+ seconds
                result = await get_market_sentiment("BTC")
                
                elapsed = (datetime.now() - start_time).total_seconds()
                
                # Should complete within reasonable time (5-10 seconds with resilience)
                # On unfixed code, this will hang for 15+ seconds or timeout after 30+
                assert elapsed < 10, f"Function took {elapsed}s, should timeout after ~5s per service"


class TestCircuitBreakerProtection:
    """
    **Property 1: Fault Condition** - Cascading Failures Without Circuit Breaker
    
    **Validates: Requirements 1.6**
    
    Test that circuit breaker opens after 5 consecutive failures.
    """
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_opens_after_failures(self):
        """
        Test that after 5 consecutive failures, circuit breaker opens and stops 
        attempting calls for 60 seconds.
        
        Simulate Binance API failing 5 times consecutively.
        Assert that 6th call fails immediately (circuit breaker OPEN) instead of attempting.
        
        **EXPECTED OUTCOME on UNFIXED code**: Test FAILS (no circuit breaker)
        **EXPECTED OUTCOME on FIXED code**: Test PASSES (circuit breaker opens)
        """
        call_count = 0
        
        def mock_fetch_ticker_always_fails(symbol):
            nonlocal call_count
            call_count += 1
            raise Exception("Service Unavailable")
        
        with patch('slm_mcp.server.CCXTPool.get_exchange') as mock_exchange:
            mock_ex = MagicMock()
            mock_ex.fetch_ticker = mock_fetch_ticker_always_fails
            mock_exchange.return_value = mock_ex
            
            # Make 5 calls that fail
            for i in range(5):
                result = await get_technical_metrics("BTC/USDT")
                result_data = json.loads(result)
                assert result_data['success'] == False, f"Call {i+1} should fail"
            
            # 6th call should fail immediately due to circuit breaker
            # On unfixed code, this will attempt the call and fail
            # On fixed code, this will fail immediately without attempting
            result = await get_technical_metrics("BTC/USDT")
            result_data = json.loads(result)
            
            # Should have failed, but ideally with circuit breaker indication
            assert result_data['success'] == False
            # On fixed code, call_count should be 5 (circuit breaker prevents 6th attempt)
            # On unfixed code, call_count will be 6 (no circuit breaker)
            assert call_count <= 5, f"Circuit breaker should prevent 6th call, but got {call_count} calls"


class TestResponseCaching:
    """
    **Property 1: Fault Condition** - Redundant Calls Without Caching
    
    **Validates: Requirements 1.7**
    
    Test that identical API requests return cached result on second call.
    """
    
    @pytest.mark.asyncio
    async def test_identical_calls_use_cache(self):
        """
        Test that identical API requests made twice within 5 minutes return cached 
        result on second call.
        
        Call get_market_sentiment("BTC") twice with 1 minute between calls.
        Assert that second call returns cached result without making new API request.
        
        **EXPECTED OUTCOME on UNFIXED code**: Test FAILS (no caching)
        **EXPECTED OUTCOME on FIXED code**: Test PASSES (caching works)
        """
        call_count = 0
        
        def mock_news_fetch(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return [{"title": f"News {call_count}", "body": "Test news"}]
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                # First call
                result1 = await get_market_sentiment("BTC")
                result1_data = json.loads(result1)
                
                # Second call (should use cache)
                result2 = await get_market_sentiment("BTC")
                result2_data = json.loads(result2)
                
                # Results should be identical (from cache)
                assert result1_data == result2_data, "Second call should return cached result"
                
                # On unfixed code, call_count will be 2 (no caching)
                # On fixed code, call_count will be 1 (second call uses cache)
                assert call_count == 1, f"Expected 1 API call (cache hit on 2nd), got {call_count}"


class TestGracefulDegradation:
    """
    **Property 1: Fault Condition** - Graceful Degradation Without Cached Data
    
    **Validates: Requirements 1.8**
    
    Test that system returns CACHED DATA when services unavailable, not just default values.
    The key bug is the absence of caching - the system should remember previous successful
    responses and return them when services fail, rather than returning generic defaults.
    """
    
    @pytest.mark.asyncio
    async def test_graceful_degradation_returns_cached_data(self):
        """
        Test that when all news feeds are unavailable, system returns CACHED DATA 
        from previous successful call, not just generic default values.
        
        This is the key difference: the unfixed code returns default "Unknown" sentiment,
        but the fixed code should return the actual cached sentiment from the last successful call.
        
        Simulate:
        1. First call succeeds with "Bullish" sentiment
        2. Second call fails (all services unavailable)
        3. Assert second call returns cached "Bullish" sentiment, NOT default "Unknown"
        
        **EXPECTED OUTCOME on UNFIXED code**: Test FAILS (returns "Unknown", no caching)
        **EXPECTED OUTCOME on FIXED code**: Test PASSES (returns cached "Bullish" sentiment)
        
        Counterexample on unfixed code: Returns default "Unknown" instead of cached "Bullish" data
        """
        # First, make a successful call to populate cache
        def mock_news_fetch_success(*args, **kwargs):
            return [{"title": "Bitcoin rises sharply", "body": "BTC up 10% on positive news"}]
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch_success
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                # First call succeeds and should populate cache
                result1 = await get_market_sentiment("BTC")
                result1_data = json.loads(result1)
                assert result1_data['success'] == True
                assert result1_data['news_count'] > 0, "First call should have news"
                cached_sentiment = result1_data['sentiment_label']
                cached_score = result1_data['sentiment_score']
                
                # Verify we got actual sentiment (not "Unknown")
                assert cached_sentiment != "Unknown", "First call should return actual sentiment"
                assert cached_sentiment == "Bullish", f"Expected Bullish sentiment, got {cached_sentiment}"
        
        # Now simulate all services failing
        def mock_news_fetch_fails(*args, **kwargs):
            raise Exception("Service Unavailable")
        
        with patch('slm_mcp.server.DDGS') as mock_ddgs:
            mock_ddgs_instance = MagicMock()
            mock_ddgs_instance.news = mock_news_fetch_fails
            mock_ddgs.return_value = mock_ddgs_instance
            
            with patch('slm_mcp.server.feedparser.parse') as mock_feedparser:
                mock_feedparser.return_value = MagicMock(entries=[])
                
                # Second call should return CACHED DATA, not default "Unknown"
                result2 = await get_market_sentiment("BTC")
                result2_data = json.loads(result2)
                
                # KEY ASSERTION: Should return cached sentiment, not default "Unknown"
                # On unfixed code: returns {"sentiment_label": "Unknown", "news_count": 0}
                # On fixed code: returns cached {"sentiment_label": "Bullish", "news_count": 1, ...}
                
                assert result2_data['sentiment_label'] == cached_sentiment, \
                    f"Should return cached sentiment '{cached_sentiment}', but got '{result2_data['sentiment_label']}'. " \
                    f"Unfixed code returns default 'Unknown' instead of cached data."
                
                assert result2_data['sentiment_score'] == cached_score, \
                    f"Should return cached score {cached_score}, but got {result2_data['sentiment_score']}"
                
                assert result2_data['news_count'] > 0, \
                    f"Should return cached news_count > 0, but got {result2_data['news_count']}. " \
                    f"This indicates no caching - returning default empty results instead."
