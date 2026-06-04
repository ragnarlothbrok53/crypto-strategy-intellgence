"""
Resilience patterns module for MCP server.

Provides retry logic, rate limiting, circuit breaker, caching, and graceful degradation
for external API calls to ensure production-grade reliability.
"""

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional, Tuple
import hashlib
import json


@dataclass
class RetryConfig:
    """Configuration for retry logic with exponential backoff."""
    
    max_retries: int = 3
    base_delay: float = 1.0  # 1 second
    max_delay: float = 60.0  # Maximum delay cap
    retryable_errors: tuple = field(default_factory=lambda: (
        ConnectionError,
        TimeoutError,
        asyncio.TimeoutError,
    ))
    permanent_errors: tuple = field(default_factory=lambda: (
        ValueError,
        KeyError,
    ))
    
    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay for given attempt.
        
        Args:
            attempt: Retry attempt number (1-indexed)
            
        Returns:
            Delay in seconds, capped at max_delay
            
        Examples:
            Attempt 1: 1s
            Attempt 2: 2s
            Attempt 3: 4s
            Attempt 4: 8s
        """
        delay = self.base_delay * (2 ** (attempt - 1))
        return min(delay, self.max_delay)



class RateLimiter:
    """Token bucket rate limiter for API quota enforcement."""
    
    def __init__(self, rate: float, capacity: float):
        """
        Initialize rate limiter with token bucket algorithm.
        
        Args:
            rate: Requests per second (e.g., 20 for Binance, 10 for news feeds)
            capacity: Maximum tokens (burst capacity)
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_refill = time.time()
        self._lock = asyncio.Lock()
    
    async def acquire(self, tokens: int = 1) -> None:
        """
        Acquire tokens from bucket, waiting if necessary.
        
        Args:
            tokens: Number of tokens to acquire (default: 1)
        """
        async with self._lock:
            while True:
                # Refill tokens based on elapsed time
                now = time.time()
                elapsed = now - self.last_refill
                self.tokens = min(self.capacity, self.tokens + (self.rate * elapsed))
                self.last_refill = now
                
                # Check if sufficient tokens available
                if self.tokens >= tokens:
                    self.tokens -= tokens
                    return
                
                # Calculate wait time for sufficient tokens
                tokens_needed = tokens - self.tokens
                wait_time = tokens_needed / self.rate
                await asyncio.sleep(wait_time)
    
    def get_available_tokens(self) -> float:
        """
        Get current available tokens without acquiring.
        
        Returns:
            Current available tokens
        """
        now = time.time()
        elapsed = now - self.last_refill
        return min(self.capacity, self.tokens + (self.rate * elapsed))



class CircuitBreakerState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, stop calling service
    HALF_OPEN = "half_open"  # Testing recovery


class CircuitBreakerOpen(Exception):
    """Exception raised when circuit breaker is open."""
    pass


class CircuitBreaker:
    """Circuit breaker pattern for failing service protection."""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        """
        Initialize circuit breaker with state machine.
        
        Args:
            failure_threshold: Number of consecutive failures to open circuit (default: 5)
            recovery_timeout: Seconds before attempting recovery (default: 60)
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.state = CircuitBreakerState.CLOSED
        self.last_failure_time: Optional[float] = None
        self._lock = asyncio.Lock()
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with circuit breaker protection.
        
        Args:
            func: Async function to execute
            *args: Positional arguments for function
            **kwargs: Keyword arguments for function
            
        Returns:
            Function result
            
        Raises:
            CircuitBreakerOpen: If circuit breaker is open
        """
        async with self._lock:
            # Check if we should attempt recovery
            if self.state == CircuitBreakerState.OPEN:
                self._attempt_recovery()
            
            # Raise exception if still open
            if self.state == CircuitBreakerState.OPEN:
                raise CircuitBreakerOpen(
                    f"Circuit breaker is open. Last failure: {self.last_failure_time}"
                )
        
        # Execute function
        try:
            result = await func(*args, **kwargs)
            await self._record_success()
            return result
        except Exception as e:
            await self._record_failure()
            raise e
    
    async def _record_success(self) -> None:
        """Record successful call and reset failure count."""
        async with self._lock:
            self.failure_count = 0
            if self.state == CircuitBreakerState.HALF_OPEN:
                self.state = CircuitBreakerState.CLOSED
    
    async def _record_failure(self) -> None:
        """Record failed call and update state."""
        async with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            # Transition to OPEN if threshold reached
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitBreakerState.OPEN
            
            # Transition back to OPEN from HALF_OPEN on failure
            if self.state == CircuitBreakerState.HALF_OPEN:
                self.state = CircuitBreakerState.OPEN
    
    def _attempt_recovery(self) -> None:
        """Attempt recovery by transitioning to HALF_OPEN state."""
        if self.last_failure_time is None:
            return
        
        elapsed = time.time() - self.last_failure_time
        if elapsed >= self.recovery_timeout:
            self.state = CircuitBreakerState.HALF_OPEN
            self.failure_count = 0
    
    def record_success(self) -> None:
        """Synchronous wrapper for recording success."""
        self.failure_count = 0
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.state = CircuitBreakerState.CLOSED
    
    def record_failure(self) -> None:
        """Synchronous wrapper for recording failure."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN
        
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.state = CircuitBreakerState.OPEN
    
    def attempt_recovery(self) -> None:
        """Synchronous wrapper for attempting recovery."""
        self._attempt_recovery()



class ResponseCache:
    """TTL-based cache with automatic expiration."""
    
    def __init__(self):
        """Initialize empty cache."""
        self._cache: dict[str, Tuple[Any, float]] = {}
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get cached value if not expired.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value if not expired, None otherwise
        """
        async with self._lock:
            if key not in self._cache:
                return None
            
            value, expiration_time = self._cache[key]
            
            # Check if expired
            if time.time() > expiration_time:
                del self._cache[key]
                return None
            
            return value
    
    async def set(self, key: str, value: Any, ttl: float) -> None:
        """
        Store value with TTL.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds
        """
        async with self._lock:
            expiration_time = time.time() + ttl
            self._cache[key] = (value, expiration_time)
    
    def generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """
        Generate hash-based cache key from function and arguments.
        
        Args:
            func_name: Function name
            args: Positional arguments
            kwargs: Keyword arguments
            
        Returns:
            Hash-based cache key
            
        Example:
            generate_key("get_technical_metrics", ("BTC/USDT", "1h"), {})
            -> "abc123def456..."
        """
        # Create deterministic string representation
        key_parts = [func_name, str(args), str(sorted(kwargs.items()))]
        key_string = "|".join(key_parts)
        
        # Generate hash
        return hashlib.sha256(key_string.encode()).hexdigest()
    
    def get_stats(self) -> dict:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache size and memory usage
        """
        return {
            "size": len(self._cache),
            "memory_usage": sum(
                len(str(v)) + len(str(t)) 
                for v, t in self._cache.values()
            )
        }



def resilient_call(
    retry_config: Optional[RetryConfig] = None,
    rate_limiter: Optional[RateLimiter] = None,
    circuit_breaker: Optional[CircuitBreaker] = None,
    cache_ttl: Optional[float] = None,
    timeout: float = 5.0,
    fallback_value: Any = None,
    cache: Optional[ResponseCache] = None,
):
    """
    Decorator that applies resilience patterns to async functions.
    
    Execution order:
    1. Check cache (if cache_ttl specified)
    2. Acquire rate limit tokens (if rate_limiter specified)
    3. Check circuit breaker state (if circuit_breaker specified)
    4. Execute function with retry logic and timeout
    5. Cache result (if cache_ttl specified)
    6. Return result or fallback_value on complete failure
    
    Args:
        retry_config: Retry configuration (default: 3 retries, 1s base delay)
        rate_limiter: Rate limiter instance (optional)
        circuit_breaker: Circuit breaker instance (optional)
        cache_ttl: Cache TTL in seconds (None = no caching)
        timeout: Timeout in seconds for function execution (default: 5s)
        fallback_value: Value to return on complete failure (default: None)
        cache: ResponseCache instance (required if cache_ttl specified)
    
    Returns:
        Decorated async function
    
    Example:
        @resilient_call(
            retry_config=RetryConfig(max_retries=3),
            rate_limiter=binance_limiter,
            circuit_breaker=binance_breaker,
            cache_ttl=60,
            timeout=5.0,
            fallback_value={"error": "service_unavailable"}
        )
        async def get_data():
            return await api_call()
    """
    import logging
    logger = logging.getLogger("resilience_patterns")
    
    # Use default retry config if not provided
    if retry_config is None:
        retry_config = RetryConfig()
    
    def decorator(func: Callable):
        async def wrapper(*args, **kwargs):
            # Step 1: Check cache
            if cache_ttl is not None and cache is not None:
                cache_key = cache.generate_key(func.__name__, args, kwargs)
                cached_result = await cache.get(cache_key)
                if cached_result is not None:
                    return cached_result
            
            # Step 2: Acquire rate limit tokens
            if rate_limiter is not None:
                await rate_limiter.acquire()
            
            # Step 3: Check circuit breaker state
            if circuit_breaker is not None:
                try:
                    # Attempt recovery if needed
                    if circuit_breaker.state == CircuitBreakerState.OPEN:
                        circuit_breaker.attempt_recovery()
                    
                    # Raise if still open
                    if circuit_breaker.state == CircuitBreakerState.OPEN:
                        raise CircuitBreakerOpen("Circuit breaker is open")
                except CircuitBreakerOpen:
                    # Return cached value or fallback
                    if cache_ttl is not None and cache is not None:
                        cached_result = await cache.get(cache_key)
                        if cached_result is not None:
                            logger.warning(
                                f"Graceful degradation: {func.__name__} - Circuit breaker OPEN, "
                                f"returning cached data (timestamp: {time.time()})"
                            )
                            return cached_result
                    logger.warning(
                        f"Graceful degradation: {func.__name__} - Circuit breaker OPEN, "
                        f"returning fallback value (timestamp: {time.time()})"
                    )
                    return fallback_value
            
            # Step 4: Execute function with retry logic and timeout
            last_exception = None
            for attempt in range(1, retry_config.max_retries + 1):
                try:
                    # Execute with timeout
                    result = await asyncio.wait_for(
                        func(*args, **kwargs),
                        timeout=timeout
                    )
                    
                    # Record success in circuit breaker
                    if circuit_breaker is not None:
                        circuit_breaker.record_success()
                    
                    # Step 5: Cache result
                    if cache_ttl is not None and cache is not None:
                        await cache.set(cache_key, result, cache_ttl)
                    
                    return result
                    
                except retry_config.permanent_errors as e:
                    # Don't retry permanent errors
                    if circuit_breaker is not None:
                        circuit_breaker.record_failure()
                    raise e
                    
                except (retry_config.retryable_errors + (asyncio.TimeoutError,)) as e:
                    last_exception = e
                    
                    # Record failure in circuit breaker
                    if circuit_breaker is not None:
                        circuit_breaker.record_failure()
                    
                    # Don't sleep after last attempt
                    if attempt < retry_config.max_retries:
                        delay = retry_config.calculate_delay(attempt)
                        await asyncio.sleep(delay)
                    
                except Exception as e:
                    # Unknown error - don't retry
                    if circuit_breaker is not None:
                        circuit_breaker.record_failure()
                    raise e
            
            # Step 6: All retries exhausted - return fallback or cached value
            if cache_ttl is not None and cache is not None:
                cached_result = await cache.get(cache_key)
                if cached_result is not None:
                    logger.warning(
                        f"Graceful degradation: {func.__name__} - All retries exhausted, "
                        f"returning cached data (timestamp: {time.time()}, reason: {type(last_exception).__name__})"
                    )
                    return cached_result
            
            # Return fallback value or raise last exception
            if fallback_value is not None:
                logger.warning(
                    f"Graceful degradation: {func.__name__} - All retries exhausted, "
                    f"returning fallback value (timestamp: {time.time()}, reason: {type(last_exception).__name__})"
                )
                return fallback_value
            
            if last_exception is not None:
                raise last_exception
            
            return fallback_value
        
        return wrapper
    return decorator
