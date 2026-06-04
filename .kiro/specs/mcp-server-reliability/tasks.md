# MCP Server Reliability and Resilience - Implementation Tasks

## Phase 1: Exploratory Testing (Demonstrate Bug on Unfixed Code)

- [x] 1. Write bug condition exploration test - Rate Limiting Failures
  - **Property 1: Fault Condition** - Rate Limiting Without Retry
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing case: Binance API returning 429 rate limit error
  - Test that get_technical_metrics("BTC/USDT") retries with exponential backoff (1s, 2s, 4s, 8s) up to 3 times when rate limited
  - Simulate Binance API returning 429 error on first 2 attempts, success on 3rd attempt
  - Assert that the function succeeds after retries instead of failing immediately
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists: no retry logic)
  - Document counterexample: "get_technical_metrics fails immediately with 429 error instead of retrying"
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.3_

- [x] 2. Write bug condition exploration test - Timeout Handling
  - **Property 1: Fault Condition** - Timeout Without Handling
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing case: news feed service taking 10+ seconds
  - Test that get_market_sentiment("BTC") times out after 5 seconds per service instead of hanging indefinitely
  - Simulate news feed service taking 15 seconds to respond
  - Assert that the function returns within 5 seconds with timeout handling instead of hanging
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists: no timeout handling)
  - Document counterexample: "get_market_sentiment hangs indefinitely or times out after 30+ seconds instead of 5 seconds"
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.2, 1.3_

- [x] 3. Write bug condition exploration test - Cascading Failures Without Circuit Breaker
  - **Property 1: Fault Condition** - Cascading Failures Without Circuit Breaker
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing case: 5+ consecutive API failures
  - Test that after 5 consecutive failures, circuit breaker opens and stops attempting calls for 60 seconds
  - Simulate Binance API failing 5 times consecutively
  - Assert that 6th call fails immediately (circuit breaker OPEN) instead of attempting the call
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists: no circuit breaker)
  - Document counterexample: "Multiple simultaneous calls all fail instead of circuit breaker opening"
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.6_

- [x] 4. Write bug condition exploration test - Redundant Calls Without Caching
  - **Property 1: Fault Condition** - Redundant Calls Without Caching
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing case: identical API requests within 5 minutes
  - Test that identical API requests made twice within 5 minutes return cached result on second call
  - Call get_market_sentiment("BTC") twice with 1 minute between calls
  - Assert that second call returns cached result without making new API request
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists: no caching)
  - Document counterexample: "Two identical calls make two separate API requests instead of using cache"
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.7_

- [x] 5. Write bug condition exploration test - Graceful Degradation
  - **Property 1: Fault Condition** - Graceful Degradation Without Fallback
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to concrete failing case: all news feeds unavailable
  - Test that when all news feeds are unavailable, system returns cached data or default values instead of empty results
  - Simulate all news feed services returning errors
  - Assert that get_market_sentiment returns cached sentiment data or default values with reason="service_unavailable"
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists: no graceful degradation)
  - Document counterexample: "Empty results returned instead of cached data or defaults"
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.8_

## Phase 2: Preservation Testing (Verify Baseline Behavior on Unfixed Code)

- [x] 6. Write preservation property tests - Successful API Responses
  - **Property 2: Preservation** - Successful API Response Format and Data
  - **IMPORTANT**: Follow observation-first methodology
  - Observe: get_technical_metrics("BTC/USDT") returns {"price": 45000, "rsi": 65, "macd": {...}} on unfixed code with successful API response
  - Observe: get_market_sentiment("BTC") returns {"sentiment": 0.75, "sources": 5, "data": [...]} on unfixed code with successful API response
  - Write property-based test: for all successful API responses, result contains same fields and data types as observed
  - Test that response format includes all expected fields: price, rsi, macd, sentiment, sources, etc.
  - Test that numerical values have same precision and accuracy as before
  - Verify test passes on UNFIXED code
  - _Requirements: 3.1, 3.2_

- [x] 7. Write preservation property tests - Business Logic Calculations
  - **Property 2: Preservation** - Business Logic Accuracy
  - **IMPORTANT**: Follow observation-first methodology
  - Observe: run_backtest with sample data produces consistent metrics (Sharpe ratio, max drawdown, etc.) on unfixed code
  - Observe: sentiment calculation produces same scores for same news data on unfixed code
  - Write property-based test: for all valid inputs, calculated metrics match observed values within precision tolerance
  - Test that backtest calculations produce identical Sharpe ratio, max drawdown, and return values
  - Test that sentiment scores are calculated with same algorithm and precision
  - Verify test passes on UNFIXED code
  - _Requirements: 3.4, 3.5_

- [x] 8. Write preservation property tests - Policy Search Quality
  - **Property 2: Preservation** - Policy Search Retrieval Quality
  - **IMPORTANT**: Follow observation-first methodology
  - Observe: policy_search returns same policy snippets with same ranking for same query on unfixed code
  - Write property-based test: for all policy search queries, results maintain same retrieval quality and ranking
  - Test that policy snippets are returned in same order and with same relevance scores
  - Test that search quality metrics (precision, recall) remain unchanged
  - Verify test passes on UNFIXED code
  - _Requirements: 3.3_

- [x] 9. Write preservation property tests - Market Data Accuracy
  - **Property 2: Preservation** - Market Data Precision
  - **IMPORTANT**: Follow observation-first methodology
  - Observe: get_trending_news and list_top_symbols return same data structure and precision on unfixed code
  - Write property-based test: for all market data fetches, ticker information maintains same precision and accuracy
  - Test that price data has same decimal precision (e.g., 8 decimals for crypto)
  - Test that volume and market cap values are calculated with same accuracy
  - Verify test passes on UNFIXED code
  - _Requirements: 3.6_

## Phase 3: Implementation

- [x] 10. Create resilience_patterns.py module with core components

  - [x] 10.1 Create RetryConfig dataclass
    - Define max_retries: int = 3
    - Define base_delay: float = 1.0 (1 second)
    - Define max_delay: float = 60.0 (cap for exponential backoff)
    - Define retryable_errors: tuple = (ConnectionError, TimeoutError, asyncio.TimeoutError)
    - Define permanent_errors: tuple = (ValueError, KeyError)
    - Implement calculate_delay(attempt: int) -> float method
      - Returns delay = base_delay * (2 ^ attempt), capped at max_delay
      - Attempt 1: 1s, Attempt 2: 2s, Attempt 3: 4s, Attempt 4: 8s
    - _Bug_Condition: isBugCondition(input) where input.hasTransientFailure AND NOT hasRetryLogic_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.1, 2.3_

  - [x] 10.2 Create RateLimiter class with token bucket implementation
    - Implement __init__(rate: float, capacity: float) constructor
      - rate: requests per second (e.g., 20 for Binance, 10 for news feeds)
      - capacity: maximum tokens (e.g., 20 for burst capacity)
    - Implement async acquire(tokens: int = 1) -> None method
      - Acquires tokens from bucket, waits if necessary
      - Calculates available tokens based on elapsed time since last refill
      - Blocks until sufficient tokens available
    - Implement get_available_tokens() -> float method
      - Returns current available tokens without acquiring
    - Implement token bucket algorithm:
      - tokens_available = min(capacity, last_tokens + (rate * time_elapsed))
      - if tokens_available >= tokens_needed: proceed, else wait
    - _Bug_Condition: isBugCondition(input) where input.isRateLimited AND NOT hasRateLimiting_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.4_

  - [x] 10.3 Create CircuitBreaker class with state machine
    - Implement __init__(failure_threshold: int = 5, recovery_timeout: float = 60.0) constructor
      - failure_threshold: 5 consecutive failures to open circuit
      - recovery_timeout: 60 seconds before attempting recovery
    - Implement async call(func, *args, **kwargs) method
      - Executes function with circuit breaker protection
      - Raises CircuitBreakerOpen if state is OPEN
      - Records success/failure and updates state
    - Implement record_success() method
      - Resets failure_count to 0
      - Transitions to CLOSED state
    - Implement record_failure() method
      - Increments failure_count
      - Transitions to OPEN if failure_count >= threshold
    - Implement attempt_recovery() method
      - Transitions from OPEN to HALF_OPEN after recovery_timeout
    - Implement state machine transitions:
      - CLOSED → OPEN: After 5 consecutive failures
      - OPEN → HALF_OPEN: After 60 seconds
      - HALF_OPEN → CLOSED: After successful call
      - HALF_OPEN → OPEN: After failed call
    - _Bug_Condition: isBugCondition(input) where input.serviceUnavailable AND NOT hasCircuitBreaker_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.6_

  - [x] 10.4 Create ResponseCache class with TTL support
    - Implement __init__() constructor
      - Initialize empty cache dictionary
    - Implement async get(key: str) -> Optional[Any] method
      - Returns cached value if not expired
      - Returns None if expired or not found
      - Checks expiration_time against current time
    - Implement async set(key: str, value: Any, ttl: float) method
      - Stores value with TTL in seconds
      - Calculates expiration_time = current_time + ttl
      - Stores (value, expiration_time) tuple
    - Implement generate_key(func_name: str, args: tuple, kwargs: dict) -> str method
      - Hash-based key generation from function name and arguments
      - Example: hash("get_technical_metrics" + "('BTC/USDT', '1h')" + "")
    - _Bug_Condition: isBugCondition(input) where input.isRedundantCall AND NOT hasCaching_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.7_

  - [x] 10.5 Create @resilient_call decorator
    - Implement decorator with parameters:
      - retry_config: RetryConfig = None (default: 3 retries, 1s base delay)
      - rate_limiter: RateLimiter = None (optional rate limiting)
      - circuit_breaker: CircuitBreaker = None (optional circuit breaker)
      - cache_ttl: float = None (optional caching, None = no cache)
      - fallback_value: Any = None (value to return on complete failure)
    - Implement execution order:
      1. Check cache (if cache_ttl specified)
      2. Acquire rate limit tokens (if rate_limiter specified)
      3. Check circuit breaker state (if circuit_breaker specified)
      4. Execute function with retry logic and timeout
      5. Cache result (if cache_ttl specified)
      6. Return result or fallback_value on complete failure
    - Implement retry logic with exponential backoff:
      - Retry on retryable_errors (ConnectionError, TimeoutError, etc.)
      - Do NOT retry on permanent_errors (ValueError, KeyError, etc.)
      - Calculate delay using RetryConfig.calculate_delay()
      - Attempt up to max_retries times
    - Implement timeout handling:
      - Wrap function call with asyncio.wait_for(timeout=5) for API calls
      - Catch asyncio.TimeoutError and treat as retryable error
    - Implement graceful degradation:
      - On complete failure, return fallback_value if provided
      - Log graceful degradation event for monitoring
    - _Bug_Condition: isBugCondition(input) where input.isExternalAPICall AND NOT hasRetryLogic_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.6, 2.7, 2.8_

- [x] 11. Modify server.py to use resilience patterns on external API calls

  - [x] 11.1 Import resilience patterns module
    - Import RetryConfig, RateLimiter, CircuitBreaker, ResponseCache, resilient_call from resilience_patterns
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.6, 2.7, 2.8_

  - [x] 11.2 Initialize resilience components at module level
    - Create RetryConfig instance: retry_config = RetryConfig(max_retries=3, base_delay=1.0)
    - Create RateLimiter for Binance: binance_limiter = RateLimiter(rate=20, capacity=20)
    - Create RateLimiter for news feeds: news_limiter = RateLimiter(rate=10, capacity=10)
    - Create CircuitBreaker for Binance: binance_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)
    - Create CircuitBreaker for news feeds: news_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)
    - Create ResponseCache instance: response_cache = ResponseCache()
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.6, 2.7, 2.8_

  - [x] 11.3 Wrap get_technical_metrics with @resilient_call decorator
    - Apply @resilient_call decorator with:
      - retry_config=retry_config
      - rate_limiter=binance_limiter
      - circuit_breaker=binance_breaker
      - cache_ttl=60 (1 minute cache)
      - fallback_value={"price": None, "rsi": None, "macd": None, "reason": "service_unavailable"}
    - Ensure timeout is 5 seconds for API call
    - Verify function still returns same response format on success
    - _Bug_Condition: isBugCondition(input) where input.isExternalAPICall AND NOT hasRetryLogic_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Preservation: Preservation Requirements from design_
    - _Requirements: 2.1, 2.3, 2.4, 2.6, 2.7, 3.1, 3.2_

  - [x] 11.4 Wrap get_market_sentiment with @resilient_call decorator
    - Apply @resilient_call decorator with:
      - retry_config=retry_config
      - rate_limiter=news_limiter
      - circuit_breaker=news_breaker
      - cache_ttl=300 (5 minute cache)
      - fallback_value={"sentiment": "unknown", "sources": 0, "reason": "service_unavailable"}
    - Ensure timeout is 5 seconds per service
    - Implement graceful degradation: return cached sentiment or default if all services fail
    - Verify function still returns same response format on success
    - _Bug_Condition: isBugCondition(input) where input.isExternalAPICall AND NOT hasTimeoutHandling_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Preservation: Preservation Requirements from design_
    - _Requirements: 2.2, 2.3, 2.4, 2.8, 3.1, 3.2_

  - [x] 11.5 Wrap run_backtest with @resilient_call decorator
    - Apply @resilient_call decorator with:
      - retry_config=retry_config
      - rate_limiter=binance_limiter
      - circuit_breaker=binance_breaker
      - cache_ttl=600 (10 minute cache)
      - fallback_value={"metrics": {}, "reason": "service_unavailable"}
    - Ensure timeout is 30 seconds for backtest (longer than API calls)
    - Verify function still returns same metrics on success
    - _Bug_Condition: isBugCondition(input) where input.isExternalAPICall AND NOT hasRetryLogic_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Preservation: Preservation Requirements from design_
    - _Requirements: 2.3, 2.5, 2.6, 3.4_

  - [x] 11.6 Wrap list_top_symbols with @resilient_call decorator
    - Apply @resilient_call decorator with:
      - retry_config=retry_config
      - rate_limiter=binance_limiter
      - circuit_breaker=binance_breaker
      - cache_ttl=None (no caching for symbol list)
      - fallback_value=[]
    - Ensure timeout is 5 seconds for API call
    - _Bug_Condition: isBugCondition(input) where input.isExternalAPICall AND NOT hasRetryLogic_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.3, 2.4_

  - [x] 11.7 Wrap get_trending_news with @resilient_call decorator
    - Apply @resilient_call decorator with:
      - retry_config=retry_config
      - rate_limiter=news_limiter
      - circuit_breaker=news_breaker
      - cache_ttl=300 (5 minute cache)
      - fallback_value=[]
    - Ensure timeout is 5 seconds per service
    - _Bug_Condition: isBugCondition(input) where input.isExternalAPICall AND NOT hasRetryLogic_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.3, 2.4, 2.7_

  - [x] 11.8 Add health check endpoint
    - Create async function: health_check() -> str
    - Returns JSON with:
      - status: "healthy" | "degraded" | "unhealthy"
      - services: {service_name: {state, failure_count, last_failure_time}}
      - cache_stats: {hit_rate, size, memory_usage}
    - Determine status based on circuit breaker states:
      - "healthy": all circuit breakers CLOSED
      - "degraded": some circuit breakers OPEN or HALF_OPEN
      - "unhealthy": all circuit breakers OPEN
    - Make endpoint accessible via MCP tool or HTTP endpoint
    - _Requirements: 2.6_

  - [x] 11.9 Add graceful degradation logic
    - When circuit breaker is OPEN or timeout occurs, attempt to return cached data
    - If no cached data, return sensible defaults:
      - Market sentiment: {"sentiment": "unknown", "sources": 0, "reason": "service_unavailable"}
      - Technical metrics: {"price": None, "rsi": None, "macd": None, "reason": "service_unavailable"}
      - Backtest results: {"metrics": {}, "reason": "service_unavailable"}
    - Log graceful degradation events for monitoring (include service name, reason, timestamp)
    - _Bug_Condition: isBugCondition(input) where input.serviceUnavailable AND NOT hasGracefulDegradation_
    - _Expected_Behavior: expectedBehavior(result) from design_
    - _Requirements: 2.8_

## Phase 4: Validation

- [ ] 12. Verify bug condition exploration tests now pass on fixed code

  - [ ] 12.1 Re-run rate limiting exploration test
    - **Property 1: Expected Behavior** - Rate Limiting With Retry
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run rate limiting exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed: retry logic works)
    - Verify that get_technical_metrics retries with exponential backoff and succeeds
    - _Requirements: 2.1, 2.3_

  - [ ] 12.2 Re-run timeout exploration test
    - **Property 1: Expected Behavior** - Timeout With Handling
    - **IMPORTANT**: Re-run the SAME test from task 2 - do NOT write a new test
    - The test from task 2 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run timeout exploration test from step 2
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed: timeout handling works)
    - Verify that get_market_sentiment times out after 5 seconds instead of hanging
    - _Requirements: 2.2, 2.3_

  - [ ] 12.3 Re-run cascading failures exploration test
    - **Property 1: Expected Behavior** - Circuit Breaker Protection
    - **IMPORTANT**: Re-run the SAME test from task 3 - do NOT write a new test
    - The test from task 3 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run cascading failures exploration test from step 3
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed: circuit breaker works)
    - Verify that circuit breaker opens after 5 failures and stops attempting calls
    - _Requirements: 2.6_

  - [ ] 12.4 Re-run redundant calls exploration test
    - **Property 1: Expected Behavior** - Caching Redundant Calls
    - **IMPORTANT**: Re-run the SAME test from task 4 - do NOT write a new test
    - The test from task 4 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run redundant calls exploration test from step 4
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed: caching works)
    - Verify that identical calls return cached result instead of making new API request
    - _Requirements: 2.7_

  - [ ] 12.5 Re-run graceful degradation exploration test
    - **Property 1: Expected Behavior** - Graceful Degradation With Fallback
    - **IMPORTANT**: Re-run the SAME test from task 5 - do NOT write a new test
    - The test from task 5 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run graceful degradation exploration test from step 5
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed: graceful degradation works)
    - Verify that system returns cached data or default values instead of empty results
    - _Requirements: 2.8_

- [ ] 13. Verify preservation tests still pass on fixed code

  - [ ] 13.1 Re-run successful API response preservation test
    - **Property 2: Preservation** - Successful API Response Format and Data
    - **IMPORTANT**: Re-run the SAME tests from task 6 - do NOT write new tests
    - Run successful API response preservation test from step 6
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Verify that response format and data remain identical for successful API calls
    - _Requirements: 3.1, 3.2_

  - [ ] 13.2 Re-run business logic preservation test
    - **Property 2: Preservation** - Business Logic Accuracy
    - **IMPORTANT**: Re-run the SAME tests from task 7 - do NOT write new tests
    - Run business logic preservation test from step 7
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Verify that calculations produce identical results for valid inputs
    - _Requirements: 3.4, 3.5_

  - [ ] 13.3 Re-run policy search preservation test
    - **Property 2: Preservation** - Policy Search Retrieval Quality
    - **IMPORTANT**: Re-run the SAME tests from task 8 - do NOT write new tests
    - Run policy search preservation test from step 8
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Verify that policy search quality and ranking remain unchanged
    - _Requirements: 3.3_

  - [ ] 13.4 Re-run market data preservation test
    - **Property 2: Preservation** - Market Data Precision
    - **IMPORTANT**: Re-run the SAME tests from task 9 - do NOT write new tests
    - Run market data preservation test from step 9
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Verify that market data precision and accuracy remain unchanged
    - _Requirements: 3.6_

- [ ] 14. Checkpoint - Ensure all tests pass and resilience patterns work correctly
  - Verify all exploration tests pass (tasks 12.1-12.5)
  - Verify all preservation tests pass (tasks 13.1-13.4)
  - Verify health check endpoint returns correct status
  - Verify circuit breaker state transitions work correctly (CLOSED → OPEN → HALF_OPEN → CLOSED)
  - Verify rate limiter queues requests correctly under load
  - Verify response cache returns cached results and respects TTL
  - Verify graceful degradation returns fallback values when services unavailable
  - Verify retry logic with exponential backoff works correctly
  - Verify timeout handling prevents hanging indefinitely
  - Confirm all tests pass, ask the user if questions arise
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_
