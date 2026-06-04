# MCP Server Reliability and Resilience Design

## Overview

The MCP server currently lacks production-grade resilience patterns, causing failures when external APIs are rate-limited, slow, or unavailable. This design implements a comprehensive resilience architecture using retry logic with exponential backoff, timeout handling, rate limiting, circuit breaker pattern, response caching, and graceful degradation. These patterns work together to ensure the server remains operational and responsive even when external services fail.

The fix approach is to create a resilience patterns module (`resilience_patterns.py`) containing reusable components (RetryConfig, RateLimiter, CircuitBreaker, ResponseCache) and a `@resilient_call` decorator that applies all patterns transparently. This decorator wraps all external API calls, ensuring consistent resilience behavior across the entire server.

## Glossary

- **Bug_Condition (C)**: External API calls fail without retry, timeout, rate limiting, or circuit breaker protection, causing cascading failures and inconsistent responses
- **Property (P)**: External API calls are resilient to transient failures through retry logic, timeout handling, rate limiting, circuit breaker protection, and graceful degradation
- **Preservation**: Existing response formats, business logic, and data accuracy remain unchanged when APIs respond successfully
- **RetryConfig**: Configuration dataclass specifying max_retries, base_delay, and which error types are retryable
- **RateLimiter**: Token bucket rate limiter that enforces API quotas and queues requests when limits are reached
- **CircuitBreaker**: State machine (CLOSED, OPEN, HALF_OPEN) that stops calling failing services and attempts recovery after cooldown
- **ResponseCache**: TTL-based cache that stores API responses and returns cached data when services are unavailable
- **@resilient_call**: Decorator that applies retry, timeout, rate limiting, circuit breaker, and caching patterns to any async function
- **Transient Error**: Temporary failure that may succeed on retry (ConnectionError, Timeout, 429 rate limit)
- **Permanent Error**: Failure that won't succeed on retry (404, 400, validation errors)
- **Graceful Degradation**: Returning cached data, partial results, or sensible defaults instead of complete failures

## Bug Details

### Fault Condition

The bug manifests when external API calls encounter transient failures (rate limiting, timeouts, temporary unavailability) or when services become unavailable. The server either fails immediately without retry, hangs indefinitely without timeout, or continues attempting calls to unavailable services without circuit breaker protection. Additionally, identical requests are made repeatedly without caching, and failures are not gracefully degraded.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type APICallContext
  OUTPUT: boolean
  
  RETURN (input.isExternalAPICall = true)
         AND (input.hasTransientFailure OR input.serviceUnavailable OR input.isRateLimited)
         AND (NOT hasRetryLogic(input) OR NOT hasTimeoutHandling(input) 
              OR NOT hasRateLimiting(input) OR NOT hasCircuitBreaker(input)
              OR NOT hasCaching(input) OR NOT hasGracefulDegradation(input))
END FUNCTION
```

### Examples

**Example 1: Rate Limiting Without Retry**
- Input: get_technical_metrics("BTC/USDT") when Binance API is rate limited
- Current Behavior: Returns "Error fetching metrics for BTC/USDT: binance GET..." immediately
- Expected Behavior: Retries with exponential backoff (1s, 2s, 4s, 8s) up to 3 times, then returns error if all retries fail

**Example 2: Timeout Without Handling**
- Input: get_market_sentiment("BTC") when news feed is slow
- Current Behavior: Hangs indefinitely or times out after system default (often 30+ seconds)
- Expected Behavior: Times out after 5 seconds per service, continues with available data

**Example 3: Cascading Failures Without Circuit Breaker**
- Input: Multiple simultaneous API calls when service is down
- Current Behavior: All calls fail immediately, wasting resources and causing cascading failures
- Expected Behavior: Circuit breaker opens after 5 consecutive failures, stops attempting calls for 60 seconds

**Example 4: Redundant Calls Without Caching**
- Input: get_market_sentiment("BTC") called twice within 1 minute
- Current Behavior: Makes two separate API calls to news feeds
- Expected Behavior: Returns cached result from first call for second call

**Example 5: Complete Failure Without Graceful Degradation**
- Input: get_market_sentiment("BTC") when all news feeds are unavailable
- Current Behavior: Returns empty results or error
- Expected Behavior: Returns cached sentiment data or default values instead of complete failure

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Response format and data structure remain identical when APIs respond successfully
- Business logic for calculating metrics, sentiment, and backtest results remains unchanged
- Policy search retrieval quality and ranking remain unchanged
- Ticker information precision and accuracy remain unchanged
- Sentiment calculation algorithm remains unchanged

**Scope:**
All inputs that do NOT involve transient API failures, rate limiting, timeouts, or service unavailability should be completely unaffected by this fix. This includes:
- Successful API responses with valid data
- Policy search operations
- Backtest calculations with sufficient data
- Market data fetches that complete successfully
- Sentiment analysis on available news

## Hypothesized Root Cause

Based on the bug description, the most likely issues are:

1. **Missing Retry Logic**: External API calls fail immediately without attempting recovery
   - No exponential backoff implementation
   - No distinction between transient and permanent errors
   - No retry configuration or limits

2. **Missing Timeout Handling**: API calls hang indefinitely or use system defaults
   - No explicit timeout configuration per service
   - No timeout exception handling
   - No graceful handling when timeout occurs

3. **Missing Rate Limiting**: Multiple simultaneous calls trigger API throttling
   - No token bucket rate limiter
   - No request queuing mechanism
   - No rate limit tracking per service

4. **Missing Circuit Breaker**: Continued attempts to failing services waste resources
   - No failure tracking per service
   - No state machine (CLOSED, OPEN, HALF_OPEN)
   - No cooldown period before recovery attempts

5. **Missing Response Caching**: Identical requests make redundant API calls
   - No cache storage mechanism
   - No TTL (time-to-live) support
   - No cache key generation from function and arguments

6. **Missing Graceful Degradation**: Complete failures instead of partial results
   - No fallback to cached data
   - No partial result handling
   - No sensible defaults for unavailable services

## Correctness Properties

Property 1: Fault Condition - Resilient External API Calls

_For any_ external API call that encounters a transient failure (rate limiting, timeout, temporary unavailability), the fixed system SHALL automatically retry with exponential backoff (1s, 2s, 4s, 8s) up to 3 times, enforce rate limiting to respect API quotas, activate circuit breaker protection after 5 consecutive failures, timeout after 5 seconds per service, and gracefully degrade by returning cached data or default values instead of complete failures.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8**

Property 2: Preservation - Successful API Responses and Business Logic

_For any_ external API call that receives a successful response or any operation that does NOT involve transient API failures, the fixed system SHALL produce exactly the same result as the original system, preserving response format, data structure, business logic, and calculation accuracy.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**

## Fix Implementation

### Changes Required

**File**: `slm_mcp/resilience_patterns.py` (NEW)

**Components**:

1. **RetryConfig Dataclass**
   - `max_retries: int = 3` - Maximum number of retry attempts
   - `base_delay: float = 1.0` - Base delay in seconds (1 second)
   - `max_delay: float = 60.0` - Maximum delay cap to prevent excessive waits
   - `retryable_errors: tuple = (ConnectionError, TimeoutError, asyncio.TimeoutError)` - Error types to retry on
   - `permanent_errors: tuple = (ValueError, KeyError, HTTPError with 4xx status)` - Error types to NOT retry on
   - Method: `calculate_delay(attempt: int) -> float` - Returns delay = base_delay * (2 ^ attempt), capped at max_delay

2. **RateLimiter Class**
   - Token bucket implementation for rate limiting
   - `__init__(rate: float, capacity: float)` - rate in requests/second, capacity in tokens
   - `async acquire(tokens: int = 1) -> None` - Acquires tokens, waits if necessary
   - `get_available_tokens() -> float` - Returns current available tokens
   - Binance API: 1200 req/min = 20 req/sec
   - News feeds: 10 req/sec (reasonable limit)
   - Implementation: Track last refill time, calculate available tokens based on elapsed time

3. **CircuitBreaker Class**
   - State machine with CLOSED, OPEN, HALF_OPEN states
   - `__init__(failure_threshold: int = 5, recovery_timeout: float = 60.0)` - 5 failures to open, 60s recovery
   - `async call(func, *args, **kwargs)` - Executes function with circuit breaker protection
   - `record_success()` - Resets failure count, transitions to CLOSED
   - `record_failure()` - Increments failure count, transitions to OPEN if threshold reached
   - `attempt_recovery()` - Transitions from OPEN to HALF_OPEN after timeout
   - State transitions:
     - CLOSED → OPEN: After 5 consecutive failures
     - OPEN → HALF_OPEN: After 60 seconds
     - HALF_OPEN → CLOSED: After successful call
     - HALF_OPEN → OPEN: After failed call

4. **ResponseCache Class**
   - TTL-based cache with automatic expiration
   - `__init__()` - Initialize empty cache
   - `async get(key: str) -> Optional[Any]` - Returns cached value if not expired, None otherwise
   - `async set(key: str, value: Any, ttl: float)` - Stores value with TTL in seconds
   - `generate_key(func_name: str, args: tuple, kwargs: dict) -> str` - Hash-based key generation
   - Cache TTLs:
     - Market sentiment: 5 minutes (300 seconds)
     - Technical metrics: 1 minute (60 seconds)
     - Backtest results: 10 minutes (600 seconds)
   - Implementation: Store (value, expiration_time) tuples, check expiration on retrieval

5. **@resilient_call Decorator**
   - Applies all resilience patterns transparently
   - Parameters:
     - `retry_config: RetryConfig = None` - Retry configuration (default: 3 retries, 1s base delay)
     - `rate_limiter: RateLimiter = None` - Rate limiter instance
     - `circuit_breaker: CircuitBreaker = None` - Circuit breaker instance
     - `cache_ttl: float = None` - Cache TTL in seconds (None = no caching)
     - `fallback_value: Any = None` - Value to return if all resilience patterns fail
   - Execution order:
     1. Check cache (if cache_ttl specified)
     2. Acquire rate limit tokens
     3. Check circuit breaker state
     4. Execute function with retry logic and timeout
     5. Cache result (if cache_ttl specified)
     6. Return result or fallback_value on complete failure

**File**: `slm_mcp/server.py` (MODIFIED)

**Changes**:

1. **Import resilience patterns**
   - Import RetryConfig, RateLimiter, CircuitBreaker, ResponseCache, resilient_call

2. **Initialize resilience components at module level**
   - Create RetryConfig instance with max_retries=3, base_delay=1.0
   - Create RateLimiter instances for Binance (20 req/sec) and news feeds (10 req/sec)
   - Create CircuitBreaker instances per service (Binance, news feeds, etc.)
   - Create ResponseCache instance

3. **Wrap external API calls with @resilient_call decorator**
   - `get_technical_metrics()`: Apply retry, rate limiting, circuit breaker, caching (1 min TTL), timeout (5s)
   - `get_market_sentiment()`: Apply retry, rate limiting, circuit breaker, caching (5 min TTL), timeout (5s per service)
   - `run_backtest()`: Apply retry, rate limiting, circuit breaker, caching (10 min TTL), timeout (30s for backtest)
   - `list_top_symbols()`: Apply retry, rate limiting, circuit breaker, timeout (5s)
   - `get_trending_news()`: Apply retry, rate limiting, circuit breaker, caching (5 min TTL), timeout (5s per service)

4. **Add health check endpoint**
   - New function: `async def health_check() -> str`
   - Returns JSON with:
     - `status: "healthy" | "degraded" | "unhealthy"`
     - `services: {service_name: {state, failure_count, last_failure_time}}`
     - `cache_stats: {hit_rate, size, memory_usage}`
   - Accessible via MCP tool or HTTP endpoint

5. **Add graceful degradation logic**
   - When circuit breaker is OPEN or timeout occurs, attempt to return cached data
   - If no cached data, return sensible defaults:
     - Market sentiment: `{"sentiment": "unknown", "sources": 0, "reason": "service_unavailable"}`
     - Technical metrics: `{"price": null, "rsi": null, "macd": null, "reason": "service_unavailable"}`
     - Backtest results: `{"metrics": {}, "reason": "service_unavailable"}`
   - Log graceful degradation events for monitoring

### Implementation Details

**Retry Logic with Exponential Backoff:**
```
delay = base_delay * (2 ^ attempt)
Attempt 1: 1 second
Attempt 2: 2 seconds
Attempt 3: 4 seconds
Attempt 4: 8 seconds (if max_retries > 3)
```

**Rate Limiting Token Bucket:**
```
tokens_available = min(capacity, last_tokens + (rate * time_elapsed))
if tokens_available >= tokens_needed:
  tokens_available -= tokens_needed
  proceed with call
else:
  wait until tokens_available >= tokens_needed
```

**Circuit Breaker State Machine:**
```
CLOSED (normal operation)
  ├─ on_success: stay CLOSED, reset failure_count
  └─ on_failure: increment failure_count
     └─ if failure_count >= threshold: transition to OPEN

OPEN (stop calling service)
  ├─ on_call: raise CircuitBreakerOpen exception
  └─ after recovery_timeout: transition to HALF_OPEN

HALF_OPEN (test recovery)
  ├─ on_success: transition to CLOSED, reset failure_count
  └─ on_failure: transition to OPEN, increment failure_count
```

**Response Cache Key Generation:**
```
key = hash(function_name + str(args) + str(sorted(kwargs.items())))
Example: hash("get_technical_metrics" + "('BTC/USDT', '1h')" + "")
```

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code (missing resilience patterns), then verify the fix works correctly and preserves existing behavior.

### Exploratory Fault Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that simulate transient API failures (rate limiting, timeouts, temporary unavailability) and assert that the unfixed code fails immediately without retry, timeout handling, rate limiting, or circuit breaker protection. Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **Rate Limiting Test**: Simulate Binance API returning 429 rate limit error (will fail on unfixed code - no retry)
2. **Timeout Test**: Simulate news feed service taking 10+ seconds to respond (will hang or timeout on unfixed code - no timeout handling)
3. **Cascading Failures Test**: Simulate service unavailable after 5 consecutive failures (will continue attempting calls on unfixed code - no circuit breaker)
4. **Redundant Calls Test**: Simulate identical API requests made twice within 1 minute (will make two separate calls on unfixed code - no caching)
5. **Graceful Degradation Test**: Simulate all news feeds unavailable (will return empty results on unfixed code - no graceful degradation)

**Expected Counterexamples**:
- Rate limiting: get_technical_metrics fails immediately with 429 error instead of retrying
- Timeout: get_market_sentiment hangs indefinitely or times out after 30+ seconds instead of 5 seconds
- Cascading failures: Multiple simultaneous calls all fail instead of circuit breaker opening
- Redundant calls: Two identical calls make two separate API requests instead of using cache
- Graceful degradation: Empty results returned instead of cached data or defaults

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := resilient_call_fixed(input)
  ASSERT hasRetryLogic(result) AND hasTimeoutHandling(result) 
          AND hasRateLimiting(result) AND hasCircuitBreaker(result)
          AND hasCaching(result) AND hasGracefulDegradation(result)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT original_function(input) = fixed_function(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for successful API responses and non-failure scenarios, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Successful Response Preservation**: Verify successful API responses return identical data structure and values
2. **Business Logic Preservation**: Verify calculations (metrics, sentiment, backtest) produce identical results
3. **Response Format Preservation**: Verify JSON response format and field names remain unchanged
4. **Data Accuracy Preservation**: Verify numerical precision and accuracy remain unchanged
5. **Policy Search Preservation**: Verify policy retrieval quality and ranking remain unchanged

### Unit Tests

- Test RetryConfig delay calculation with various attempt numbers
- Test RateLimiter token acquisition and queuing behavior
- Test CircuitBreaker state transitions (CLOSED → OPEN → HALF_OPEN → CLOSED)
- Test ResponseCache TTL expiration and key generation
- Test @resilient_call decorator with various error scenarios
- Test graceful degradation fallback values

### Property-Based Tests

- Generate random API failure scenarios and verify retry logic works correctly
- Generate random rate limit scenarios and verify rate limiter queues requests
- Generate random service availability patterns and verify circuit breaker opens/closes correctly
- Generate random cache scenarios and verify cached results are returned
- Generate random successful API responses and verify preservation of response format and data

### Integration Tests

- Test full flow with Binance API rate limiting and retry
- Test full flow with news feed timeout and graceful degradation
- Test full flow with cascading failures and circuit breaker opening
- Test full flow with cache hits and misses
- Test health check endpoint with various service states
- Test switching between CLOSED, OPEN, and HALF_OPEN states with real API calls

