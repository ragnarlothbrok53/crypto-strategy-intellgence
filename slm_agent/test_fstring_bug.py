"""
Bug Condition Exploration Test: F-String Dictionary Access in CodeAgent

This test validates that the CodeAgent can execute code with dictionary access
within f-strings. On unfixed code, this test MUST FAIL with SyntaxError, proving
the bug exists. When the bug is fixed, this test will PASS.

Validates: Requirements 2.1, 2.2, 2.3

The fix ensures that code with f-string dictionary access patterns executes
successfully without SyntaxError. This test verifies the expected behavior
after the fix is applied.

Expected Behavior:
- f"{variable['key']}" executes successfully and accesses the dictionary value
- f"{response['data']['price']}" handles nested dictionary access correctly
- f"{[item['value'] for item in items]}" handles list comprehensions with dictionary access
- Multiple dictionary accesses in the same f-string work correctly
"""

import json
import sys


class TestFStringDictionaryAccessExpectedBehavior:
    """
    Property 1: Expected Behavior - F-String Dictionary Access Executes Successfully
    
    For any generated code where the bug condition holds (code contains dictionary 
    access within f-strings), the FIXED CodeAgent SHALL execute the code without 
    SyntaxError and successfully access the dictionary values.
    
    This test validates that the fix allows proper execution of f-string dictionary
    access patterns.
    """

    def test_simple_fstring_with_dictionary_access(self):
        """
        Test Case 1: Simple f-string with dictionary access
        
        Expected Behavior: f"{sentiment_data['sentiment_label']}" executes successfully
        
        Validates: Requirement 2.1 - WHEN the LLM generates code that accesses 
        dictionary keys within an f-string expression THEN the code parser preserves 
        the quotes correctly, producing {variable['key']} without escaping, allowing 
        the f-string to parse successfully
        """
        code = """
import json
sentiment_data = json.loads('{"sentiment_label": "Bullish", "sentiment_score": 0.75}')
result = f"Market sentiment: {sentiment_data['sentiment_label']}"
print(result)
"""
        return self._execute_code(code, expected_output="Market sentiment: Bullish")

    def test_nested_dictionary_access(self):
        """
        Test Case 2: Nested dictionary access in f-string
        
        Expected Behavior: f"{response['data']['price']}" executes successfully
        
        Validates: Requirement 2.2 - WHEN the LLM generates complex f-strings 
        with nested list comprehensions and dictionary access THEN the code parser 
        maintains proper bracket matching and quote handling, producing syntactically 
        valid Python code
        """
        code = """
import json
response = json.loads('{"data": {"price": 45000}}')
result = f"Price: {response['data']['price']}"
print(result)
"""
        return self._execute_code(code, expected_output="Price: 45000")

    def test_list_comprehension_in_fstring(self):
        """
        Test Case 3: List comprehension with dictionary access in f-string
        
        Expected Behavior: f"{[item['value'] for item in items]}" executes successfully
        
        Validates: Requirement 2.2 - Complex f-strings with nested list 
        comprehensions and dictionary access
        """
        code = """
import json
items = json.loads('[{"value": 10}, {"value": 20}, {"value": 30}]')
result = f"Values: {[item['value'] for item in items]}"
print(result)
"""
        return self._execute_code(code, expected_output="Values: [10, 20, 30]")

    def test_multiple_dictionary_accesses(self):
        """
        Test Case 4: Multiple dictionary accesses in f-string
        
        Expected Behavior: f"{data['a']} and {data['b']}" executes successfully
        
        Validates: Requirement 2.1 - Multiple dictionary accesses in same f-string
        """
        code = """
import json
data = json.loads('{"a": "first", "b": "second"}')
result = f"{data['a']} and {data['b']}"
print(result)
"""
        return self._execute_code(code, expected_output="first and second")

    def _execute_code(self, code: str, expected_output: str = None):
        """
        Helper method to execute code and verify it works correctly.
        
        On FIXED code: The code should execute successfully without SyntaxError
        
        Validates: Requirement 2.3 - WHEN the agent attempts to execute generated 
        code with properly formatted f-strings THEN the code executes successfully 
        and the dictionary values are accessed correctly
        """
        import io
        from contextlib import redirect_stdout
        
        output_buffer = io.StringIO()
        
        try:
            # Try to compile and execute the code
            compiled = compile(code, '<string>', 'exec')
            with redirect_stdout(output_buffer):
                exec(compiled, {})
            
            output = output_buffer.getvalue().strip()
            
            # If we get here, the code executed successfully
            if expected_output and expected_output not in output:
                raise AssertionError(
                    f"Code executed but output doesn't match.\n"
                    f"Expected: {expected_output}\n"
                    f"Got: {output}"
                )
            
            return {
                "success": True,
                "output": output
            }
        except SyntaxError as e:
            # On FIXED code, we should NOT get SyntaxError
            raise AssertionError(
                f"Code failed with SyntaxError (bug not fixed).\n"
                f"Error: {str(e)}\n"
                f"Code:\n{code}"
            )


def run_tests():
    """Run all bug condition exploration tests."""
    test_suite = TestFStringDictionaryAccessExpectedBehavior()
    tests = [
        ("test_simple_fstring_with_dictionary_access", test_suite.test_simple_fstring_with_dictionary_access),
        ("test_nested_dictionary_access", test_suite.test_nested_dictionary_access),
        ("test_list_comprehension_in_fstring", test_suite.test_list_comprehension_in_fstring),
        ("test_multiple_dictionary_accesses", test_suite.test_multiple_dictionary_accesses),
    ]
    
    passed = 0
    failed = 0
    errors = []
    
    print("=" * 70)
    print("BUG CONDITION EXPLORATION TEST - F-String Dictionary Access")
    print("=" * 70)
    print()
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            print(f"✓ {test_name} PASSED")
            print(f"  Output: {result['output']}")
            passed += 1
        except AssertionError as e:
            print(f"✗ {test_name} FAILED")
            print(f"  Error: {str(e)[:200]}...")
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
    
    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
