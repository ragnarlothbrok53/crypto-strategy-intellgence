# Implementation Plan

## Phase 1: Exploratory Testing

- [x] 1. Write bug condition exploration test
  - **Property 1: Fault Condition** - F-String Dictionary Access Syntax Error
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: For deterministic bugs, scope the property to the concrete failing case(s) to ensure reproducibility
  - Test implementation details from Fault Condition in design (section: "Fault Condition")
  - The test assertions should match the Expected Behavior Properties from design
  - Test cases to cover:
    - Simple f-string with dictionary access: `f"{sentiment_data['sentiment_label']}"`
    - Nested dictionary access: `f"{response['data']['price']}"`
    - List comprehension in f-string: `f"{[item['value'] for item in items]}"`
    - Multiple dictionary accesses: `f"{data['a']} and {data['b']}"`
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS with SyntaxError (this is correct - it proves the bug exists)
  - Document counterexamples found to understand root cause (e.g., "SyntaxError: f-string: unmatched ']'")
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 1.3_

## Phase 2: Preservation Testing

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Non-F-String Code Behavior Unchanged
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for non-buggy inputs (where bug condition does NOT hold)
  - Write property-based tests capturing observed behavior patterns from Preservation Requirements (section: "Unchanged Behavior")
  - Property-based testing generates many test cases for stronger guarantees
  - Test cases to cover:
    - Simple function calls: `get_market_sentiment(symbol="BTC")`
    - Variable assignment: `result = get_market_sentiment(symbol="BTC")`
    - Non-f-string string formatting: `message = "Result: " + str(result)`
    - Multiple tool calls: chaining calls like `result1 = get_market_sentiment(...); result2 = get_technical_metrics(...)`
    - Error handling for non-syntax errors: verify error handling continues to work
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4_

## Phase 3: Implementation

- [x] 3. Fix for SLM Agent Code Generation with Malformed F-Strings

  - [x] 3.1 Add code validation layer to slm_agent/agent.py
    - Implement `validate_code_syntax()` function using Python's `ast.parse()` to validate generated code before execution
    - Call validation function before executing generated code in `execute_task()` method
    - Return clear error messages that help the LLM understand what went wrong
    - Ensure validation catches SyntaxError and other parsing issues early
    - _Bug_Condition: isBugCondition(input) where input CONTAINS f-string pattern AND f-string pattern CONTAINS dictionary access AND (input CONTAINS escaped quotes in dictionary access OR input CONTAINS unmatched brackets in f-string)_
    - _Expected_Behavior: Code validation catches syntax errors before execution, preventing infinite retry loops_
    - _Preservation: Simple function calls and non-f-string code continue to pass validation without errors_
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [x] 3.2 Improve system instructions in slm_agent/agent.py
    - Update CodeAgent system instructions to guide LLM away from f-string dictionary access patterns
    - Add explicit guidance: "Do NOT use f-strings with dictionary access like f\"{var['key']}\". Instead, extract values first: `value = var['key']; print(f\"Value: {value}\")`"
    - Provide examples of correct patterns for accessing tool responses
    - Emphasize using intermediate variables for complex expressions
    - Document that tool responses are JSON strings that must be parsed with `json.loads()`
    - _Bug_Condition: LLM generates code with f-string dictionary access due to unclear instructions_
    - _Expected_Behavior: LLM generates code using intermediate variables instead of f-string dictionary access_
    - _Preservation: Existing system instructions for other code patterns remain unchanged_
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 3.3 Enhance response documentation in slm_mcp/server.py
    - Add clearer docstrings to `get_market_sentiment()`, `get_technical_metrics()`, and `run_backtest()` functions
    - Document that responses are JSON strings
    - Provide example of how to parse and access fields using `json.loads()`
    - Show the exact dictionary structure returned by each tool
    - _Bug_Condition: LLM doesn't understand response format, leading to incorrect access patterns_
    - _Expected_Behavior: Clear documentation helps LLM understand how to properly access response fields_
    - _Preservation: Tool functionality and response content remain unchanged_
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 3.4 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - F-String Dictionary Access Executes Successfully
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1 on FIXED code
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - Verify all f-string dictionary access patterns now execute without SyntaxError
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 3.5 Verify preservation tests still pass
    - **Property 2: Preservation** - Non-F-String Code Behavior Unchanged
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2 on FIXED code
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)
    - Verify simple function calls, variable assignments, and non-f-string code work identically
    - _Requirements: 3.1, 3.2, 3.3, 3.4_

## Phase 4: Validation

- [x] 4. Checkpoint - Ensure all tests pass
  - Verify all exploration tests pass on fixed code
  - Verify all preservation tests pass on fixed code
  - Verify no regressions in existing functionality
  - Ensure all tests pass, ask the user if questions arise
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4_
