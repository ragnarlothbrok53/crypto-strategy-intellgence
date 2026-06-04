# SLM Agent Code Generation Bugfix Design

## Overview

The smolagents CodeAgent generates syntactically invalid Python code when the LLM attempts to access dictionary keys within f-strings. Specifically, the code parser escapes quotes incorrectly, transforming valid dictionary access patterns like `variable['key']` into malformed patterns like `variable['key'\]` within f-strings. This causes SyntaxError exceptions that prevent task completion and create infinite retry loops when the same malformed code is regenerated.

The fix strategy involves three complementary approaches:
1. **Code Validation Layer**: Add syntax validation before code execution to catch errors early
2. **Prompt Engineering**: Improve system instructions to guide the LLM away from problematic f-string patterns
3. **Response Formatting**: Simplify tool response handling to reduce the need for complex f-string dictionary access

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when the LLM generates code that accesses dictionary keys within f-strings (e.g., `f"{variable['key']}"`)
- **Property (P)**: The desired behavior when such code is generated - the code should parse and execute without SyntaxError
- **Preservation**: Existing functionality for simple function calls, variable access, and non-f-string code that must remain unchanged
- **CodeAgent**: The smolagents CodeAgent class in `slm_agent/agent.py` that generates and executes Python code
- **Tool Response**: JSON-formatted output from MCP tools like `get_market_sentiment()` that returns dictionaries
- **F-String Expression**: Python f-string syntax like `f"{expression}"` used for string interpolation
- **Quote Escaping**: The process of escaping quotes in strings, which is incorrectly applied to f-string dictionary access

## Bug Details

### Fault Condition

The bug manifests when the LLM generates code that accesses dictionary keys within f-string expressions. The CodeAgent's code parser either incorrectly escapes the quotes in dictionary access patterns or fails to properly handle the bracket matching in complex f-strings with nested structures. This results in malformed f-strings that cannot be parsed by Python's AST.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type GeneratedCode (string containing Python code)
  OUTPUT: boolean
  
  RETURN input CONTAINS f-string pattern
         AND f-string pattern CONTAINS dictionary access (e.g., ['key'])
         AND (
           input CONTAINS escaped quotes in dictionary access (e.g., ['key'\])
           OR input CONTAINS unmatched brackets in f-string
         )
END FUNCTION
```

### Examples

**Example 1: Simple Dictionary Access in F-String (Current Bug)**
- Input: LLM generates code to format market sentiment
- Generated Code: `print(f"Market sentiment: {btc_sentiment['sentiment_label']}")`
- Actual Output: `SyntaxError: f-string: unmatched ']'` (quotes escaped incorrectly)
- Expected Output: Code executes successfully, prints "Market sentiment: Bullish"

**Example 2: Complex F-String with List Comprehension (Current Bug)**
- Input: LLM generates code to format multiple metrics
- Generated Code: `print(f"Metrics: {[m['value'] for m in metrics_list]}")`
- Actual Output: `SyntaxError: f-string: unmatched ']'` (bracket matching fails)
- Expected Output: Code executes successfully, prints formatted metrics

**Example 3: Nested Dictionary Access (Current Bug)**
- Input: LLM generates code to access nested response data
- Generated Code: `print(f"Price: {response['data']['price']}")`
- Actual Output: `SyntaxError: f-string: unmatched ']'` (multiple levels of escaping)
- Expected Output: Code executes successfully, prints the price value

**Example 4: Simple Function Call (Preservation - Should Work)**
- Input: LLM generates simple tool call
- Generated Code: `result = get_market_sentiment(symbol="BTC")`
- Actual Output: Code executes successfully, returns JSON response
- Expected Output: Same as actual (no regression)

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Simple function calls without f-strings must continue to work (e.g., `get_market_sentiment(symbol="BTC")`)
- Variable assignment and basic string formatting must remain unchanged
- Tool response access via direct variable reference must continue to work (e.g., `result = get_market_sentiment(...)`)
- Code execution flow and step progression must remain unchanged
- Error handling and retry logic must continue to function for non-syntax errors

**Scope:**
All inputs that do NOT involve dictionary access within f-strings should be completely unaffected by this fix. This includes:
- Simple function calls with keyword arguments
- Variable assignments and basic operations
- String formatting without f-strings or with simple variable interpolation
- Tool response processing that doesn't use f-string dictionary access
- All existing agent workflows and task completion flows

## Hypothesized Root Cause

Based on the bug description and code analysis, the most likely issues are:

1. **Quote Escaping in Code Parser**: The CodeAgent's internal code parser may be escaping quotes when processing f-string expressions, treating dictionary access quotes as string delimiters that need escaping. This could occur in the code generation or parsing layer of smolagents.

2. **Bracket Matching Logic**: The parser may have flawed bracket matching logic that doesn't properly handle nested brackets within f-string expressions, causing it to misidentify where the f-string ends.

3. **LLM Generation Pattern**: The LLM may be generating code that uses f-strings with dictionary access because the system instructions don't explicitly discourage this pattern or provide alternatives.

4. **Response Format Complexity**: Tool responses are returned as JSON strings that the LLM must parse and access, creating the need for dictionary access patterns that trigger the bug.

5. **Lack of Code Validation**: There is no validation layer that catches syntax errors before execution, allowing malformed code to be executed and creating infinite retry loops.

## Correctness Properties

Property 1: Fault Condition - F-String Dictionary Access Executes Successfully

_For any_ generated code where the bug condition holds (code contains dictionary access within f-strings), the fixed CodeAgent SHALL execute the code without SyntaxError and successfully access the dictionary values, allowing the f-string to interpolate correctly.

**Validates: Requirements 2.1, 2.2, 2.3**

Property 2: Preservation - Non-F-String Code Behavior Unchanged

_For any_ generated code where the bug condition does NOT hold (code without f-string dictionary access), the fixed CodeAgent SHALL produce exactly the same behavior as the original CodeAgent, preserving all existing functionality for simple function calls, variable assignments, and non-problematic code patterns.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct, the fix involves three complementary changes:

**File 1**: `slm_agent/agent.py`

**Function**: `execute_task()` and CodeAgent instantiation

**Specific Changes**:

1. **Add Code Validation Layer**: Implement a syntax validation function that checks generated code before execution
   - Create a `validate_code_syntax()` function that uses Python's `ast.parse()` to validate code
   - Call this function before executing generated code
   - Return clear error messages that help the LLM understand what went wrong

2. **Improve System Instructions**: Update the system instructions to guide the LLM away from f-string dictionary access
   - Add explicit guidance: "Do NOT use f-strings with dictionary access like f\"{var['key']}\". Instead, extract values first: `value = var['key']; print(f\"Value: {value}\")`"
   - Provide examples of correct patterns for accessing tool responses
   - Emphasize using intermediate variables for complex expressions

3. **Simplify Response Handling**: Modify how tool responses are made available to the LLM
   - Consider wrapping tool responses in objects with simpler attribute access patterns
   - Document that tool responses are JSON strings that must be parsed with `json.loads()`
   - Provide helper patterns in system instructions for common response access patterns

**File 2**: `slm_mcp/server.py`

**Functions**: `get_market_sentiment()`, `get_technical_metrics()`, `run_backtest()`

**Specific Changes**:

1. **Enhance Response Documentation**: Add clearer docstrings that explain response format
   - Document that responses are JSON strings
   - Provide example of how to parse and access fields
   - Show the exact dictionary structure returned

2. **Consider Response Wrapper**: Optionally wrap responses in a more accessible format
   - Instead of returning raw JSON, could return a structured object with clear field names
   - This reduces the need for dictionary access patterns

### Implementation Priority

1. **High Priority**: Add code validation layer (catches errors early, prevents infinite loops)
2. **High Priority**: Improve system instructions (guides LLM away from problematic patterns)
3. **Medium Priority**: Enhance response documentation (helps LLM understand response format)
4. **Low Priority**: Response wrapper (nice-to-have, may not be necessary if other fixes work)

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Fault Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that simulate the LLM generating code with f-string dictionary access. Run these tests on the UNFIXED code to observe failures and understand the root cause. Specifically, test the CodeAgent's ability to execute code that accesses dictionary keys within f-strings.

**Test Cases**:
1. **Simple F-String Dictionary Access Test**: Simulate LLM generating `print(f"Sentiment: {sentiment_data['sentiment_label']}")` (will fail on unfixed code)
2. **Nested Dictionary Access Test**: Simulate LLM generating `print(f"Price: {response['data']['price']}")` (will fail on unfixed code)
3. **List Comprehension in F-String Test**: Simulate LLM generating `print(f"Values: {[item['value'] for item in items]}")` (will fail on unfixed code)
4. **Multiple Dictionary Accesses Test**: Simulate LLM generating `print(f"{data['a']} and {data['b']}")` (will fail on unfixed code)

**Expected Counterexamples**:
- SyntaxError: f-string: unmatched ']' when executing code with dictionary access in f-strings
- Possible causes: quote escaping in parser, bracket matching logic, LLM generation pattern

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed CodeAgent produces the expected behavior.

**Pseudocode:**
```
FOR ALL generated_code WHERE isBugCondition(generated_code) DO
  result := execute_fixed_code(generated_code)
  ASSERT result.status == "success"
  ASSERT result.output CONTAINS expected_value
  ASSERT result.error == null
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed CodeAgent produces the same result as the original CodeAgent.

**Pseudocode:**
```
FOR ALL generated_code WHERE NOT isBugCondition(generated_code) DO
  result_original := execute_original_code(generated_code)
  result_fixed := execute_fixed_code(generated_code)
  ASSERT result_original.output == result_fixed.output
  ASSERT result_original.status == result_fixed.status
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for simple function calls and non-f-string code, then write property-based tests capturing that behavior. Generate random code patterns that don't involve f-string dictionary access and verify they work identically before and after the fix.

**Test Cases**:
1. **Simple Function Call Preservation**: Verify `get_market_sentiment(symbol="BTC")` works identically before and after fix
2. **Variable Assignment Preservation**: Verify `result = get_market_sentiment(symbol="BTC")` works identically
3. **Non-F-String String Formatting Preservation**: Verify `message = "Result: " + str(result)` works identically
4. **Multiple Tool Calls Preservation**: Verify chaining multiple tool calls works identically
5. **Error Handling Preservation**: Verify error handling for non-syntax errors works identically

### Unit Tests

- Test code validation function with valid and invalid Python code
- Test that valid f-string dictionary access code passes validation
- Test that invalid code is caught and reported with clear error messages
- Test that simple function calls continue to work without validation errors
- Test that system instructions are properly set and used by the agent

### Property-Based Tests

- Generate random valid Python code patterns and verify they execute successfully
- Generate random f-string patterns with dictionary access and verify they execute successfully
- Generate random tool call patterns and verify they work identically before and after fix
- Test that code validation doesn't reject valid code patterns
- Test that error messages from validation are clear and actionable

### Integration Tests

- Test full agent workflow with task that requires f-string dictionary access
- Test agent successfully calls `get_market_sentiment()` and accesses response fields
- Test agent successfully chains multiple tool calls with response field access
- Test agent completes task with proper final_answer output
- Test that agent doesn't enter infinite retry loop on syntax errors
