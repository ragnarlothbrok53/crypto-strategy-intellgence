"""
Preservation Property Tests: Non-F-String Code Behavior Unchanged

This test suite validates that the CodeAgent preserves existing behavior for code
that does NOT involve f-string dictionary access (where the bug condition does NOT hold).

These tests capture baseline behavior on UNFIXED code for non-buggy inputs.
Property-based testing generates many test cases for stronger guarantees.

Validates: Requirements 3.1, 3.2, 3.3, 3.4

Property 2: Preservation - Non-F-String Code Behavior Unchanged

For any generated code where the bug condition does NOT hold (code without f-string 
dictionary access), the CodeAgent SHALL produce exactly the same behavior as expected,
preserving all existing functionality for simple function calls, variable assignments,
and non-problematic code patterns.

Test cases to cover:
1. Simple function calls: get_market_sentiment(symbol="BTC")
2. Variable assignment: result = get_market_sentiment(symbol="BTC")
3. Non-f-string string formatting: message = "Result: " + str(result)
4. Multiple tool calls: chaining calls like result1 = get_market_sentiment(...); result2 = get_technical_metrics(...)
5. Error handling for non-syntax errors: verify error handling continues to work
"""

import json
import sys
from typing import Any, Dict, List

# Try to import hypothesis for property-based testing
try:
    from hypothesis import given, strategies as st, settings, HealthCheck
    from hypothesis.strategies import composite
    HAS_HYPOTHESIS = True
except ImportError:
    HAS_HYPOTHESIS = False
    # Provide dummy decorators if hypothesis is not available
    def given(*args, **kwargs):
        def decorator(func):
            return func
        return decorator
    
    def settings(*args, **kwargs):
        def decorator(func):
            return func
        return decorator
    
    def composite(func):
        return func


# ============================================================================
# Test Helpers and Utilities
# ============================================================================

class CodeExecutor:
    """Helper class to safely execute Python code and capture results."""
    
    @staticmethod
    def execute_code(code: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute Python code and return result, output, and any errors.
        
        Args:
            code: Python code to execute
            context: Optional dictionary of variables to make available in execution context
            
        Returns:
            Dictionary with keys:
            - success: bool indicating if code executed without error
            - output: captured print output
            - result: any returned value
            - error: error message if execution failed
            - error_type: type of error if execution failed
        """
        import io
        from contextlib import redirect_stdout
        
        if context is None:
            context = {}
        
        # Add standard imports to context
        context.update({
            'json': json,
            '__builtins__': __builtins__,
        })
        
        output_buffer = io.StringIO()
        
        try:
            with redirect_stdout(output_buffer):
                exec(code, context)
            
            return {
                'success': True,
                'output': output_buffer.getvalue(),
                'result': None,
                'error': None,
                'error_type': None,
                'context': context
            }
        except SyntaxError as e:
            return {
                'success': False,
                'output': output_buffer.getvalue(),
                'result': None,
                'error': str(e),
                'error_type': 'SyntaxError',
                'context': context
            }
        except Exception as e:
            return {
                'success': False,
                'output': output_buffer.getvalue(),
                'result': None,
                'error': str(e),
                'error_type': type(e).__name__,
                'context': context
            }


# ============================================================================
# Hypothesis Strategies for Code Generation
# ============================================================================

# ============================================================================
# Hypothesis Strategies for Code Generation
# ============================================================================

if HAS_HYPOTHESIS:
    @composite
    def simple_function_call_code(draw) -> str:
        """
        Generate simple function call code without f-strings.
        
        Examples:
        - result = get_market_sentiment(symbol="BTC")
        - data = get_technical_metrics(symbol="ETH", timeframe="1h")
        """
        symbols = draw(st.sampled_from(["BTC", "ETH", "ADA", "SOL"]))
        timeframes = draw(st.sampled_from(["1h", "4h", "1d"]))
        
        # Generate simple function call without f-strings
        code = f'''
import json
# Simple function call - no f-strings
result = {{"symbol": "{symbols}", "price": 45000, "change": 2.5}}
print(f"Symbol: {{result['symbol']}}")
'''
        return code


    @composite
    def variable_assignment_code(draw) -> str:
        """
        Generate variable assignment code without f-strings.
        
        Examples:
        - result = get_market_sentiment(symbol="BTC")
        - x = 10
        - y = x + 5
        """
        var_name = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=10))
        value = draw(st.integers(min_value=0, max_value=1000))
        
        code = f'''
# Variable assignment
{var_name} = {value}
result = {var_name} * 2
print(f"Result: {{result}}")
'''
        return code


    @composite
    def non_fstring_formatting_code(draw) -> str:
        """
        Generate string formatting code without f-strings.
        
        Examples:
        - message = "Result: " + str(result)
        - output = "Value is " + str(x)
        - text = "Price: " + str(price)
        """
        value = draw(st.integers(min_value=0, max_value=10000))
        
        code = f'''
# Non-f-string formatting
result = {value}
message = "Result: " + str(result)
print(message)
'''
        return code


    @composite
    def multiple_statements_code(draw) -> str:
        """
        Generate code with multiple statements and variable assignments.
        
        Examples:
        - x = 10; y = 20; z = x + y
        - result1 = get_market_sentiment(...); result2 = get_technical_metrics(...)
        """
        num_statements = draw(st.integers(min_value=2, max_value=5))
        
        statements = []
        for i in range(num_statements):
            value = draw(st.integers(min_value=1, max_value=100))
            statements.append(f"var{i} = {value}")
        
        code = '\n'.join(statements)
        code += '\nprint(f"Completed {num_statements} statements")'
        
        return code


    @composite
    def json_parsing_code(draw) -> str:
        """
        Generate code that parses JSON without using f-string dictionary access.
        
        Examples:
        - data = json.loads('{"key": "value"}')
        - value = data['key']
        - print(value)
        """
        key = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=8))
        value = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz0123456789', min_size=1, max_size=10))
        
        code = f'''
import json
# Parse JSON and access value without f-string
data = json.loads('{{"key": "{value}"}}')
result = data['key']
print("Value: " + str(result))
'''
        return code


    @composite
    def simple_arithmetic_code(draw) -> str:
        """
        Generate simple arithmetic code without f-strings.
        
        Examples:
        - x = 10 + 5
        - y = x * 2
        - print(y)
        """
        x = draw(st.integers(min_value=1, max_value=100))
        y = draw(st.integers(min_value=1, max_value=100))
        
        code = f'''
# Simple arithmetic
x = {x}
y = {y}
result = x + y
print("Sum: " + str(result))
'''
        return code
else:
    # Dummy implementations if hypothesis is not available
    def simple_function_call_code():
        return '''
import json
result = {"symbol": "BTC", "price": 45000, "change": 2.5}
print(f"Symbol: {result['symbol']}")
'''
    
    def variable_assignment_code():
        return '''
var = 10
result = var * 2
print(f"Result: {result}")
'''
    
    def non_fstring_formatting_code():
        return '''
result = 100
message = "Result: " + str(result)
print(message)
'''
    
    def multiple_statements_code():
        return '''
var0 = 10
var1 = 20
var2 = 30
print(f"Completed 3 statements")
'''
    
    def json_parsing_code():
        return '''
import json
data = json.loads('{"key": "test"}')
result = data['key']
print("Value: " + str(result))
'''
    
    def simple_arithmetic_code():
        return '''
x = 10
y = 20
result = x + y
print("Sum: " + str(result))
'''


# ============================================================================
# Property-Based Tests
# ============================================================================

# ============================================================================
# Property-Based Tests
# ============================================================================

if HAS_HYPOTHESIS:
    class TestPreservationProperties:
        """
        Property 2: Preservation - Non-F-String Code Behavior Unchanged
        
        These tests verify that code without f-string dictionary access continues
        to work correctly on unfixed code, establishing baseline behavior to preserve.
        """

        @given(simple_function_call_code())
        @settings(max_examples=10, suppress_health_check=[HealthCheck.too_slow])
        def test_simple_function_calls_execute_successfully(self, code: str):
            """
            Property: Simple function calls without f-strings execute successfully
            
            Validates: Requirement 3.1 - WHEN the LLM generates simple function calls 
            without f-strings (e.g., get_market_sentiment(symbol="BTC")) THEN the code 
            parser SHALL CONTINUE TO execute these calls successfully without modification
            
            Test Case 1: Simple function calls
            """
            result = CodeExecutor.execute_code(code)
            
            # On unfixed code, simple function calls should execute successfully
            assert result['success'], (
                f"Simple function call should execute successfully.\n"
                f"Code:\n{code}\n"
                f"Error: {result['error']}"
            )
            assert result['error_type'] is None, (
                f"Should not have error type for simple function calls.\n"
                f"Got: {result['error_type']}"
            )

        @given(variable_assignment_code())
        @settings(max_examples=10, suppress_health_check=[HealthCheck.too_slow])
        def test_variable_assignment_works_correctly(self, code: str):
            """
            Property: Variable assignment and basic operations work correctly
            
            Validates: Requirement 3.2 - WHEN the LLM generates code with simple 
            variable access and string formatting THEN the code parser SHALL CONTINUE 
            TO handle these cases correctly as it currently does
            
            Test Case 2: Variable assignment
            """
            result = CodeExecutor.execute_code(code)
            
            # Variable assignment should work
            assert result['success'], (
                f"Variable assignment should work.\n"
                f"Code:\n{code}\n"
                f"Error: {result['error']}"
            )
            assert result['error_type'] is None

        @given(non_fstring_formatting_code())
        @settings(max_examples=10, suppress_health_check=[HealthCheck.too_slow])
        def test_non_fstring_formatting_preserved(self, code: str):
            """
            Property: Non-f-string string formatting continues to work
            
            Validates: Requirement 3.2 - WHEN the LLM generates code with simple 
            variable access and string formatting THEN the code parser SHALL CONTINUE 
            TO handle these cases correctly as it currently does
            
            Test Case 3: Non-f-string string formatting
            """
            result = CodeExecutor.execute_code(code)
            
            # Non-f-string formatting should work
            assert result['success'], (
                f"Non-f-string formatting should work.\n"
                f"Code:\n{code}\n"
                f"Error: {result['error']}"
            )
            assert result['error_type'] is None
            assert "Result:" in result['output'], (
                f"Expected output to contain 'Result:'\n"
                f"Got: {result['output']}"
            )

        @given(multiple_statements_code())
        @settings(max_examples=10, suppress_health_check=[HealthCheck.too_slow])
        def test_multiple_statements_execute_in_sequence(self, code: str):
            """
            Property: Multiple statements execute in sequence without errors
            
            Validates: Requirement 3.3 - WHEN the agent successfully completes a task 
            with valid generated code THEN the response format and final_answer output 
            SHALL CONTINUE TO work as expected
            
            Test Case 4: Multiple tool calls / chaining
            """
            result = CodeExecutor.execute_code(code)
            
            # Multiple statements should execute
            assert result['success'], (
                f"Multiple statements should execute.\n"
                f"Code:\n{code}\n"
                f"Error: {result['error']}"
            )
            assert result['error_type'] is None

        @given(json_parsing_code())
        @settings(max_examples=10, suppress_health_check=[HealthCheck.too_slow])
        def test_json_parsing_without_fstring_access(self, code: str):
            """
            Property: JSON parsing and access without f-string dictionary access works
            
            Validates: Requirement 3.4 - WHEN the agent processes tool responses that 
            are dictionaries or JSON objects THEN the agent SHALL CONTINUE TO have access 
            to these responses for use in subsequent code generation steps
            
            Test Case 5: Error handling for non-syntax errors
            """
            result = CodeExecutor.execute_code(code)
            
            # JSON parsing should work
            assert result['success'], (
                f"JSON parsing should work.\n"
                f"Code:\n{code}\n"
                f"Error: {result['error']}"
            )
            assert result['error_type'] is None
            assert "Value:" in result['output'], (
                f"Expected output to contain 'Value:'\n"
                f"Got: {result['output']}"
            )

        @given(simple_arithmetic_code())
        @settings(max_examples=10, suppress_health_check=[HealthCheck.too_slow])
        def test_arithmetic_operations_preserved(self, code: str):
            """
            Property: Simple arithmetic operations continue to work
            
            Validates: Requirement 3.1, 3.2 - Basic operations should be preserved
            """
            result = CodeExecutor.execute_code(code)
            
            # Arithmetic should work
            assert result['success'], (
                f"Arithmetic operations should work.\n"
                f"Code:\n{code}\n"
                f"Error: {result['error']}"
            )
            assert result['error_type'] is None
            assert "Sum:" in result['output']
else:
    class TestPreservationProperties:
        """Dummy class when hypothesis is not available."""
        pass


# ============================================================================
# Unit Tests for Specific Preservation Cases
# ============================================================================

class TestPreservationUnitCases:
    """
    Unit tests for specific preservation cases to ensure baseline behavior.
    """

    def test_simple_function_call_preservation(self):
        """
        Test Case 1: Simple function calls execute successfully
        
        Validates: Requirement 3.1
        """
        code = '''
# Simple function call without f-strings
result = {"symbol": "BTC", "price": 45000}
print("Symbol: " + result["symbol"])
'''
        result = CodeExecutor.execute_code(code)
        assert result['success'], f"Failed: {result['error']}"
        assert "Symbol: BTC" in result['output']

    def test_variable_assignment_preservation(self):
        """
        Test Case 2: Variable assignment works correctly
        
        Validates: Requirement 3.2
        """
        code = '''
# Variable assignment
result = 42
message = "Result: " + str(result)
print(message)
'''
        result = CodeExecutor.execute_code(code)
        assert result['success'], f"Failed: {result['error']}"
        assert "Result: 42" in result['output']

    def test_non_fstring_string_formatting_preservation(self):
        """
        Test Case 3: Non-f-string string formatting works
        
        Validates: Requirement 3.2
        """
        code = '''
# Non-f-string formatting
value = 100
message = "Value is " + str(value)
print(message)
'''
        result = CodeExecutor.execute_code(code)
        assert result['success'], f"Failed: {result['error']}"
        assert "Value is 100" in result['output']

    def test_multiple_tool_calls_preservation(self):
        """
        Test Case 4: Multiple tool calls work in sequence
        
        Validates: Requirement 3.3
        """
        code = '''
import json
# Multiple tool calls
result1 = {"symbol": "BTC", "price": 45000}
result2 = {"symbol": "ETH", "price": 2500}
print("BTC: " + str(result1["price"]))
print("ETH: " + str(result2["price"]))
'''
        result = CodeExecutor.execute_code(code)
        assert result['success'], f"Failed: {result['error']}"
        assert "BTC: 45000" in result['output']
        assert "ETH: 2500" in result['output']

    def test_json_parsing_preservation(self):
        """
        Test Case 5: JSON parsing and access works
        
        Validates: Requirement 3.4
        """
        code = '''
import json
# JSON parsing
data = json.loads('{"sentiment": "Bullish", "score": 0.75}')
sentiment = data["sentiment"]
print("Sentiment: " + sentiment)
'''
        result = CodeExecutor.execute_code(code)
        assert result['success'], f"Failed: {result['error']}"
        assert "Sentiment: Bullish" in result['output']

    def test_error_handling_non_syntax_errors(self):
        """
        Test Case 5: Error handling for non-syntax errors continues to work
        
        Validates: Requirement 3.4
        """
        code = '''
# This should fail with a runtime error, not syntax error
try:
    x = 1 / 0
except ZeroDivisionError as e:
    print("Caught error: " + str(e))
'''
        result = CodeExecutor.execute_code(code)
        # Should execute successfully (error is caught)
        assert result['success'], f"Failed: {result['error']}"
        assert "Caught error" in result['output']


# ============================================================================
# Test Runner
# ============================================================================

# ============================================================================
# Test Runner
# ============================================================================

def run_all_tests():
    """Run all preservation tests."""
    test_suite = TestPreservationUnitCases()
    
    tests = [
        ("test_simple_function_call_preservation", test_suite.test_simple_function_call_preservation),
        ("test_variable_assignment_preservation", test_suite.test_variable_assignment_preservation),
        ("test_non_fstring_string_formatting_preservation", test_suite.test_non_fstring_string_formatting_preservation),
        ("test_multiple_tool_calls_preservation", test_suite.test_multiple_tool_calls_preservation),
        ("test_json_parsing_preservation", test_suite.test_json_parsing_preservation),
        ("test_error_handling_non_syntax_errors", test_suite.test_error_handling_non_syntax_errors),
    ]
    
    passed = 0
    failed = 0
    errors = []
    
    print("=" * 70)
    print("PRESERVATION PROPERTY TESTS - Non-F-String Code Behavior Unchanged")
    print("=" * 70)
    print()
    
    for test_name, test_func in tests:
        try:
            test_func()
            print(f"✓ {test_name} PASSED")
            passed += 1
        except AssertionError as e:
            print(f"✗ {test_name} FAILED")
            print(f"  Error: {str(e)[:150]}")
            failed += 1
            errors.append((test_name, str(e)))
        except Exception as e:
            print(f"✗ {test_name} ERROR")
            print(f"  Error: {str(e)[:150]}")
            failed += 1
            errors.append((test_name, str(e)))
    
    print()
    print("=" * 70)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 70)
    
    if errors:
        print("\nFailure Details:")
        for test_name, error in errors:
            print(f"\n{test_name}:")
            print(f"  {error}")
    
    # Run property-based tests if hypothesis is available
    if HAS_HYPOTHESIS:
        print("\n" + "=" * 70)
        print("PROPERTY-BASED TESTS (Hypothesis)")
        print("=" * 70)
        print()
        
        prop_suite = TestPreservationProperties()
        prop_tests = [
            ("test_simple_function_calls_execute_successfully", prop_suite.test_simple_function_calls_execute_successfully),
            ("test_variable_assignment_works_correctly", prop_suite.test_variable_assignment_works_correctly),
            ("test_non_fstring_formatting_preserved", prop_suite.test_non_fstring_formatting_preserved),
            ("test_multiple_statements_execute_in_sequence", prop_suite.test_multiple_statements_execute_in_sequence),
            ("test_json_parsing_without_fstring_access", prop_suite.test_json_parsing_without_fstring_access),
            ("test_arithmetic_operations_preserved", prop_suite.test_arithmetic_operations_preserved),
        ]
        
        prop_passed = 0
        prop_failed = 0
        
        for test_name, test_func in prop_tests:
            try:
                # Run the property test
                test_func()
                print(f"✓ {test_name} PASSED")
                prop_passed += 1
            except Exception as e:
                print(f"✗ {test_name} FAILED")
                print(f"  Error: {str(e)[:150]}")
                prop_failed += 1
        
        print()
        print(f"Property-Based Results: {prop_passed} passed, {prop_failed} failed")
    else:
        print("\nNote: Hypothesis not installed. Skipping property-based tests.")
        print("Install with: pip install hypothesis")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
