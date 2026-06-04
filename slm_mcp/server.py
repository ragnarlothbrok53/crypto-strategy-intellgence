import asyncio
import logging
import os
import json
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from mcp.server.fastmcp import FastMCP
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import ccxt
import polars as pl
import feedparser
from duckduckgo_search import DDGS
import chromadb

# Import core trading engine
from slm_mcp.core.engine import TradingEngine
from slm_mcp.core.simple_strategy import SimpleStrategy, SimpleStrategyBuilder
from slm_mcp.core.types import BacktestConfig

# Import resilience patterns
from slm_mcp.resilience_patterns import (
    RetryConfig,
    RateLimiter,
    CircuitBreaker,
    ResponseCache,
    resilient_call,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("slm-mcp")

# Initialize resilience components
retry_config = RetryConfig(max_retries=3, base_delay=1.0)
binance_limiter = RateLimiter(rate=20, capacity=20)  # 20 req/sec for Binance
news_limiter = RateLimiter(rate=10, capacity=10)  # 10 req/sec for news feeds
binance_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)
news_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)
response_cache = ResponseCache()

# Initialize FastMCP server
mcp = FastMCP("Crypto-Market-Intelligence")

# Initialize Sentiment Analyzer
analyzer = SentimentIntensityAnalyzer()

# --- RAG Components for Trading Policies ---
class PolicyRAG:
    """Retrieval Augmented Generation for internal trading policies."""
    def __init__(self, path="./data/chroma"):
        os.makedirs(path, exist_ok=True)
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection(name="trading_policies")
        
    def index_policies(self, directory="./data/policies"):
        """Index all policy .txt files into ChromaDB."""
        if not os.path.exists(directory):
            logger.warning(f"Policy directory {directory} not found. Skipping indexing.")
            return
            
        for file in os.listdir(directory):
            if file.endswith(".txt"):
                path = os.path.join(directory, file)
                with open(path, "r") as f:
                    content = f.read()
                    self.collection.upsert(
                        documents=[content],
                        metadatas=[{"source": file}],
                        ids=[file]
                    )
        logger.info(f"Successfully indexed policies from {directory}")

    def query(self, text: str, n_results: int = 2) -> List[str]:
        """Query the collection for relevant policy snippets."""
        results = self.collection.query(
            query_texts=[text],
            n_results=n_results
        )
        return results["documents"][0] if results["documents"] else []

# Initialize RAG (will index in background or on first use)
rag = PolicyRAG()

@mcp.tool()
async def search_trading_policies(query: str) -> str:
    """
    Search internal trading policies, risk management rules, and strategy validation guidelines.
    Use this to ensure your designed strategies comply with required standards.
    """
    logger.info(f"Searching policies for: {query}")
    try:
        # Check if indexing is complete
        count = await asyncio.to_thread(lambda: rag.collection.count())
        if count == 0:
            return "Internal policies are currently being indexed. Please try again in 1 minute."
            
        results = await asyncio.to_thread(rag.query, query)
        if not results:
            return "No specific internal policies found matching your query."
        return "\n---\n".join(results)
    except Exception as e:
        return f"Error searching policies: {str(e)}"

class CCXTPool:
    """Simple pool for CCXT exchanges."""
    _exchanges = {}

    @classmethod
    def get_exchange(cls, exchange_id="binance"):
        if exchange_id not in cls._exchanges:
            exchange_class = getattr(ccxt, exchange_id)
            cls._exchanges[exchange_id] = exchange_class({
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
        return cls._exchanges[exchange_id]

def _normalize_response(data: Dict[str, Any], error_msg: str = None) -> str:
    """
    Normalize tool responses to always return valid JSON.
    
    Args:
        data: Dictionary to convert to JSON
        error_msg: Optional error message to include
        
    Returns:
        JSON string with consistent structure
    """
    if error_msg:
        data["error"] = error_msg
        data["success"] = False
    else:
        data["success"] = True
    return json.dumps(data, indent=2)


@mcp.tool()
@resilient_call(
    retry_config=retry_config,
    rate_limiter=news_limiter,
    circuit_breaker=news_breaker,
    cache_ttl=300,  # 5 minute cache
    timeout=5.0,
    fallback_value='{"symbol": null, "sentiment_label": "unknown", "sentiment_score": 0.0, "news_count": 0, "summary": "Service unavailable", "reason": "service_unavailable", "success": false}',
    cache=response_cache,
)
async def get_market_sentiment(symbol: str) -> str:
    """
    Get comprehensive market sentiment for a crypto symbol by analyzing news.
    
    Args:
        symbol: The crypto symbol (e.g., 'BTC/USDT')
    
    Returns:
        A JSON string containing market sentiment analysis. The response is a JSON object
        that MUST be parsed with json.loads() before accessing fields.
        
        Example response structure:
        {
            "symbol": "BTC/USDT",
            "sentiment_label": "Bullish",
            "sentiment_score": 0.75,
            "news_count": 5,
            "summary": "Based on 5 news items, the market for BTC/USDT currently appears Bullish.",
            "success": true
        }
        
        To access fields, parse the response first:
        import json
        response = get_market_sentiment(symbol="BTC")
        data = json.loads(response)
        sentiment = data['sentiment_label']
        print(f"Sentiment: {sentiment}")
    """
    logger.info(f"Analyzing sentiment for {symbol}")
    symbol_base = symbol.split('/')[0]
    
    ddgs = DDGS()
    try:
        results = await asyncio.to_thread(
            lambda: list(ddgs.news(keywords=f"{symbol_base} cryptocurrency news", max_results=5))
        )
    except Exception as e:
        logger.error(f"DDGS News failed: {e}")
        results = []

    coindesk_rss = "https://www.coindesk.com/arc/outboundfeeds/rss"
    try:
        feed = await asyncio.to_thread(lambda: feedparser.parse(coindesk_rss))
        coindesk_entries = [e for e in feed.entries if symbol_base.lower() in e.title.lower() or symbol_base.lower() in e.description.lower()]
    except Exception as e:
        logger.error(f"CoinDesk fetch failed: {e}")
        coindesk_entries = []

    all_text = []
    for r in results:
        all_text.append(f"{r.get('title', '')} {r.get('body', '')}")
    for e in coindesk_entries:
        all_text.append(f"{e.get('title', '')} {e.get('description', '')}")

    if not all_text:
        # Return normalized JSON even for no data case
        return _normalize_response({
            "symbol": symbol,
            "sentiment_label": "Unknown",
            "sentiment_score": 0.0,
            "news_count": 0,
            "summary": f"No recent news found for {symbol} to determine sentiment."
        })

    scores = [analyzer.polarity_scores(text)['compound'] for text in all_text]
    avg_score = sum(scores) / len(scores)
    sentiment = "Bullish" if avg_score > 0.05 else "Bearish" if avg_score < -0.05 else "Neutral"
    
    summary = {
        "symbol": symbol,
        "sentiment_label": sentiment,
        "sentiment_score": round(avg_score, 3),
        "news_count": len(all_text),
        "summary": f"Based on {len(all_text)} news items, the market for {symbol} currently appears {sentiment}."
    }
    return _normalize_response(summary)

@mcp.tool()
@resilient_call(
    retry_config=retry_config,
    rate_limiter=binance_limiter,
    circuit_breaker=binance_breaker,
    cache_ttl=60,  # 1 minute cache
    timeout=5.0,
    fallback_value='{"symbol": null, "last_price": null, "change_24h_pct": null, "volume_24h_quote": null, "high_24h": null, "low_24h": null, "reason": "service_unavailable", "success": false}',
    cache=response_cache,
)
async def get_technical_metrics(symbol: str, timeframe: str = "1h") -> str:
    """
    Get key technical metrics (price, volume, change) for a symbol using CCXT.
    
    Args:
        symbol: Trading pair (e.g., 'BTC/USDT' or 'BTC')
        timeframe: Candle timeframe (e.g., '1h', '4h', '1d')
    
    Returns:
        A JSON string containing technical metrics. The response is a JSON object
        that MUST be parsed with json.loads() before accessing fields.
        
        Example response structure:
        {
            "symbol": "BTC/USDT",
            "last_price": 45000.50,
            "change_24h_pct": 2.5,
            "volume_24h_quote": 25000000.0,
            "high_24h": 46000.0,
            "low_24h": 44000.0,
            "success": true
        }
        
        To access fields, parse the response first:
        import json
        response = get_technical_metrics(symbol="BTC", timeframe="1h")
        data = json.loads(response)
        price = data['last_price']
        change = data['change_24h_pct']
        print(f"Price: {price}, Change: {change}%")
    """
    if '/' not in symbol:
        symbol = f"{symbol}/USDT"
        
    exchange = CCXTPool.get_exchange()
    try:
        ticker = await asyncio.to_thread(lambda: exchange.fetch_ticker(symbol))
        metrics = {
            "symbol": symbol,
            "last_price": ticker['last'],
            "change_24h_pct": round(ticker['percentage'], 2),
            "volume_24h_quote": round(ticker['quoteVolume'], 2),
            "high_24h": ticker['high'],
            "low_24h": ticker['low']
        }
        return _normalize_response(metrics)
    except Exception as e:
        logger.error(f"Error fetching metrics for {symbol}: {e}")
        return _normalize_response({
            "symbol": symbol,
            "last_price": None,
            "change_24h_pct": None,
            "volume_24h_quote": None,
            "high_24h": None,
            "low_24h": None
        }, error_msg=str(e))

@mcp.tool()
@resilient_call(
    retry_config=retry_config,
    rate_limiter=binance_limiter,
    circuit_breaker=binance_breaker,
    cache_ttl=None,  # No caching for symbol list
    timeout=5.0,
    fallback_value='[]',
    cache=response_cache,
)
async def list_top_symbols() -> str:
    """List popular trading pairs available on default exchange. Returns a JSON list of symbol strings like ['BTC/USDT', 'ETH/USDT', ...]. Use json.loads() to parse before indexing."""
    exchange = CCXTPool.get_exchange()
    try:
        markets = await asyncio.to_thread(lambda: exchange.load_markets())
        popular = [s for s in markets.keys() if "/USDT" in s][:20]
        return json.dumps(popular)  # Return plain list, not nested dict
    except Exception as e:
        return f"Error listing symbols: {str(e)}"

@mcp.tool()
@resilient_call(
    retry_config=retry_config,
    rate_limiter=binance_limiter,
    circuit_breaker=binance_breaker,
    cache_ttl=600,  # 10 minute cache
    timeout=30.0,  # Longer timeout for backtest
    fallback_value='{"strategy": null, "metrics": {}, "trade_count": 0, "reason": "service_unavailable", "success": false}',
    cache=response_cache,
)
async def run_backtest(
    symbol: str, 
    strategy_type: str = "sma_crossover",
    timeframe: str = "1h",
    days: int = 30
) -> str:
    """
    Run a vectorized backtest by selecting a pre-built strategy template.
    
    Args:
        symbol: Pair to backtest (e.g., 'BTC')
        strategy_type: Choose from 'sma_crossover', 'ema_crossover', or 'rsi_reversion'
        timeframe: Candle timeframe (e.g., '1h', '4h', '1d')
        days: Historical data range in days (up to 365)
    
    Returns:
        A JSON string containing backtest results. The response is a JSON object
        that MUST be parsed with json.loads() before accessing fields.
        
        Example response structure:
        {
            "strategy": "sma_crossover",
            "metrics": {
                "total_return": 0.15,
                "sharpe_ratio": 1.2,
                "max_drawdown": -0.08,
                "win_rate": 0.65
            },
            "trade_count": 42,
            "success": true
        }
        
        To access fields, parse the response first:
        import json
        response = run_backtest(symbol="BTC", strategy_type="sma_crossover", timeframe="1h", days=90)
        data = json.loads(response)
        total_return = data['metrics']['total_return']
        trade_count = data['trade_count']
        print(f"Return: {total_return}, Trades: {trade_count}")
    """
    if '/' not in symbol:
        symbol = f"{symbol}/USDT"
        
    exchange = CCXTPool.get_exchange()
    try:
        # Increased cap to 365 days to ensure moving averages actually have enough data to cross over
        since = exchange.parse8601((datetime.now() - timedelta(days=min(days, 365))).isoformat())
        # Fetch up to 5000 candles to cover 1h resolution over long periods
        ohlcv = await asyncio.to_thread(lambda: exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since, limit=5000))
        # Create DataFrame and let Polars infer types, then cast as needed
        df = pl.DataFrame(ohlcv, schema=["timestamp", "open", "high", "low", "close", "volume"])
        # Ensure timestamp is Int64 for epoch conversion
        df = df.with_columns(pl.col("timestamp").cast(pl.Int64))
        df = df.with_columns(pl.from_epoch("timestamp", time_unit="ms"))

        # Map SLM choices to exact engine logic
        if strategy_type == "rsi_reversion":
            # RSI mean-reversion: buy oversold, sell overbought
            indicators = {
                "rsi": {"type": "rsi", "period": 14, "price": "close"}
            }
            long_entry = "rsi < 30"
            short_entry = "rsi > 70"
            exit_condition = "rsi > 50"
        elif strategy_type == "ema_crossover":
            # Fast/Slow EMA crossover — best for trending crypto markets
            indicators = {
                "ema_9":  {"type": "ema", "period": 9,  "price": "close"},
                "ema_21": {"type": "ema", "period": 21, "price": "close"},
            }
            long_entry  = "ema_9 crosses_above ema_21"
            short_entry = "ema_9 crosses_below ema_21"
            exit_condition = "ema_9 crosses_below ema_21"
        else:
            # sma_crossover: classic 9/21 SMA crossover (more responsive than 20-period)
            indicators = {
                "sma_9":  {"type": "sma", "period": 9,  "price": "close"},
                "sma_21": {"type": "sma", "period": 21, "price": "close"},
            }
            long_entry  = "sma_9 crosses_above sma_21"
            short_entry = "sma_9 crosses_below sma_21"
            exit_condition = "sma_9 crosses_below sma_21"

        strategy = SimpleStrategy(
            name=strategy_type,
            indicators=indicators,
            long_entry=long_entry,
            short_entry=short_entry,
            exit_long=exit_condition,
            exit_short=exit_condition
        )
        builder = SimpleStrategyBuilder()
        signals = builder.build_signals(df, strategy)
        engine = TradingEngine(BacktestConfig(initial_capital=10000))
        result = engine.backtest(df, signals)
        
        return _normalize_response({
            "strategy": strategy_type,
            "metrics": result.metrics,
            "trade_count": len(result.trades)
        })
    except Exception as e:
        logger.error(f"Backtest failed for {symbol}: {e}")
        return _normalize_response({
            "strategy": strategy_type,
            "metrics": {},
            "trade_count": 0
        }, error_msg=str(e))

@mcp.resource("market://news/trending")
@resilient_call(
    retry_config=retry_config,
    rate_limiter=news_limiter,
    circuit_breaker=news_breaker,
    cache_ttl=300,  # 5 minute cache
    timeout=5.0,
    fallback_value="No trending news available at this moment.",
    cache=response_cache,
)
async def get_trending_news() -> str:
    """Provides a list of trending crypto news titles from CoinDesk."""
    coindesk_rss = "https://www.coindesk.com/arc/outboundfeeds/rss"
    feed = await asyncio.to_thread(lambda: feedparser.parse(coindesk_rss))
    return "\n".join([f"- {e.title} ({e.link})" for e in feed.entries[:10]])

@mcp.tool()
async def health_check() -> str:
    """
    Check the health status of the MCP server and its external service dependencies.
    
    Returns:
        A JSON string containing health status information including:
        - status: "healthy", "degraded", or "unhealthy"
        - services: Circuit breaker states for each service
        - cache_stats: Cache hit rate, size, and memory usage
        
        Example response:
        {
            "status": "healthy",
            "services": {
                "binance": {"state": "closed", "failure_count": 0, "last_failure_time": null},
                "news_feeds": {"state": "closed", "failure_count": 0, "last_failure_time": null}
            },
            "cache_stats": {"size": 5, "memory_usage": 1024}
        }
    """
    # Collect service states
    services = {
        "binance": {
            "state": binance_breaker.state.value,
            "failure_count": binance_breaker.failure_count,
            "last_failure_time": binance_breaker.last_failure_time,
        },
        "news_feeds": {
            "state": news_breaker.state.value,
            "failure_count": news_breaker.failure_count,
            "last_failure_time": news_breaker.last_failure_time,
        },
    }
    
    # Determine overall status
    open_count = sum(1 for s in services.values() if s["state"] == "open")
    half_open_count = sum(1 for s in services.values() if s["state"] == "half_open")
    
    if open_count == len(services):
        status = "unhealthy"
    elif open_count > 0 or half_open_count > 0:
        status = "degraded"
    else:
        status = "healthy"
    
    # Get cache statistics
    cache_stats = response_cache.get_stats()
    
    health_data = {
        "status": status,
        "services": services,
        "cache_stats": cache_stats,
    }
    
    return json.dumps(health_data, indent=2)

if __name__ == "__main__":
    import uvicorn
    import threading
    
    # Run indexing in a side-thread to avoid blocking startup (eliminates 502 Bad Gateway)
    def background_index():
        try:
            rag.index_policies(directory="./data/policies")
        except Exception as e:
            logger.error(f"Background indexing failed: {e}")
            
    threading.Thread(target=background_index, daemon=True).start()
    
    logger.info("Starting SLM MCP Server with RAG Intelligence (SSE transport)...")
    uvicorn.run(mcp.sse_app(), host='0.0.0.0', port=8000)
