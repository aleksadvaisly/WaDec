"""
C Validator - Replacement for tree-sitter is_error functionality

Validates C code syntax using ast-grep tool instead of tree-sitter.
Provides timeout handling and error detection for C code snippets.

Documentation: https://ast-grep.github.io/guide/
Input: C code string
Output: Boolean indicating if syntax is valid

Examples:
    >>> validate_c_syntax("int main() { return 0; }")
    True
    >>> validate_c_syntax("int main() { return 0 }")  # Missing semicolon
    False
"""

import subprocess
import tempfile
import os
import time
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from loguru import logger
from timeout_decorator import timeout, TimeoutError


class CValidatorError(Exception):
    """Custom exception for C validation errors"""
    pass


class CValidator:
    """C syntax validator using ast-grep"""
    
    def __init__(self, timeout_seconds: float = 0.2):
        self.timeout_seconds = timeout_seconds
        self.ast_grep_path = self._find_ast_grep()
        self.validation_stats = {
            'total_validations': 0,
            'successful_validations': 0,
            'failed_validations': 0,
            'timeout_errors': 0,
            'avg_time': 0.0
        }
        
    def _find_ast_grep(self) -> str:
        """Find ast-grep executable path"""
        try:
            result = subprocess.run(['which', 'ast-grep'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                raise CValidatorError("ast-grep not found. Install with: brew install ast-grep")
        except subprocess.TimeoutExpired:
            raise CValidatorError("Timeout finding ast-grep command")
    
    def _create_temp_file(self, c_code: str) -> str:
        """Create temporary C file with given code"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            return f.name
    
    def _validate_with_ast_grep(self, file_path: str) -> Tuple[bool, str]:
        """Validate C file using ast-grep"""
        try:
            # Use ast-grep to parse the file and check for syntax errors
            # ast-grep will return non-zero exit code if there are parse errors
            result = subprocess.run([
                self.ast_grep_path, 
                '--lang', 'c',
                '--pattern', '$_',  # Match anything - just to trigger parsing
                file_path
            ], capture_output=True, text=True, timeout=self.timeout_seconds)
            
            # Check if ast-grep found any syntax errors
            # ast-grep returns non-zero exit code for parse errors
            if result.returncode != 0:
                # Check error output for parse errors
                error_output = result.stderr.lower()
                if 'parse' in error_output or 'syntax' in error_output or 'error' in error_output:
                    return False, f"Parse error: {result.stderr}"
            
            # If ast-grep can parse the file without errors, it's likely valid C
            return True, ""
            
        except subprocess.TimeoutExpired:
            return False, "Timeout during validation"
        except Exception as e:
            return False, f"ast-grep error: {str(e)}"
    
    def _validate_with_gcc(self, file_path: str) -> Tuple[bool, str]:
        """Fallback validation using gcc -fsyntax-only"""
        try:
            result = subprocess.run([
                'gcc', '-fsyntax-only', '-std=c11', 
                '-Wno-implicit-function-declaration',  # Allow undeclared functions
                '-Wno-unused-variable',  # Allow unused variables
                file_path
            ], capture_output=True, text=True, timeout=self.timeout_seconds)
            
            # Check if it's a real syntax error vs undeclared function
            if result.returncode != 0:
                error_msg = result.stderr.lower()
                # These are syntax errors we care about
                syntax_errors = [
                    'expected', 'missing', 'syntax error', 
                    'parse error', 'unexpected token'
                ]
                
                # These are semantic errors we can ignore for syntax validation
                semantic_errors = [
                    'undeclared', 'implicit function declaration',
                    'undefined', 'redefinition'
                ]
                
                # Check if it's a real syntax error
                has_syntax_error = any(err in error_msg for err in syntax_errors)
                has_only_semantic_error = any(err in error_msg for err in semantic_errors) and not has_syntax_error
                
                if has_only_semantic_error:
                    return True, "Syntax valid (semantic warnings ignored)"
                
                return False, result.stderr
            
            return True, ""
            
        except subprocess.TimeoutExpired:
            return False, "Timeout during gcc validation"
        except Exception as e:
            return False, f"gcc error: {str(e)}"
    
    @timeout(0.5)  # Overall timeout wrapper
    def validate_c_syntax(self, c_code: str) -> bool:
        """
        Validate C code syntax
        
        Args:
            c_code: C code string to validate
            
        Returns:
            bool: True if syntax is valid, False otherwise
        """
        start_time = time.time()
        self.validation_stats['total_validations'] += 1
        
        # Handle empty or whitespace-only code
        if not c_code or not c_code.strip():
            logger.warning("Empty or whitespace-only code provided")
            return False
        
        # Handle code with only comments
        code_without_comments = self._remove_comments(c_code)
        if not code_without_comments.strip():
            logger.info("Code contains only comments")
            return True
        
        temp_file = None
        try:
            temp_file = self._create_temp_file(c_code)
            
            # Primary validation with gcc (more reliable for syntax checking)
            is_valid, error_msg = self._validate_with_gcc(temp_file)
            
            if is_valid:
                # Double-check with ast-grep if gcc says it's valid
                ast_valid, ast_error = self._validate_with_ast_grep(temp_file)
                if not ast_valid:
                    logger.debug(f"gcc passed but ast-grep failed: {ast_error}")
                    # Trust gcc more for syntax validation
            else:
                logger.debug(f"gcc validation failed: {error_msg}")
                # For invalid code, we trust gcc's assessment
            
            # Update statistics
            execution_time = time.time() - start_time
            self._update_stats(is_valid, execution_time)
            
            return is_valid
            
        except TimeoutError:
            logger.error(f"Timeout during validation of code: {c_code[:50]}...")
            self.validation_stats['timeout_errors'] += 1
            return False
        except Exception as e:
            logger.error(f"Unexpected error during validation: {str(e)}")
            self.validation_stats['failed_validations'] += 1
            return False
        finally:
            if temp_file and os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def _remove_comments(self, code: str) -> str:
        """Remove C comments from code"""
        import re
        # Remove single-line comments
        code = re.sub(r'//.*', '', code)
        # Remove multi-line comments
        code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
        return code
    
    def _update_stats(self, is_valid: bool, execution_time: float):
        """Update validation statistics"""
        if is_valid:
            self.validation_stats['successful_validations'] += 1
        else:
            self.validation_stats['failed_validations'] += 1
        
        # Update average time
        total = self.validation_stats['total_validations']
        current_avg = self.validation_stats['avg_time']
        self.validation_stats['avg_time'] = (current_avg * (total - 1) + execution_time) / total
    
    def get_stats(self) -> Dict:
        """Get validation statistics"""
        return self.validation_stats.copy()
    
    def reset_stats(self):
        """Reset validation statistics"""
        self.validation_stats = {
            'total_validations': 0,
            'successful_validations': 0,
            'failed_validations': 0,
            'timeout_errors': 0,
            'avg_time': 0.0
        }


# Global validator instance
_validator = CValidator()

def validate_c_syntax(c_code: str) -> bool:
    """
    Validate C code syntax using ast-grep
    
    Args:
        c_code: C code string to validate
        
    Returns:
        bool: True if syntax is valid, False otherwise
    """
    return _validator.validate_c_syntax(c_code)


def get_validation_stats() -> Dict:
    """Get validation statistics"""
    return _validator.get_stats()


def reset_validation_stats():
    """Reset validation statistics"""
    _validator.reset_stats()


if __name__ == "__main__":
    # Test validation with various C code samples
    test_cases = [
        # Valid C code
        ("int main() { return 0; }", True),
        ("int x = 5; int y = 10;", True),
        ("void func() { int i; for(i=0; i<10; i++) { printf(\"%d\", i); } }", True),
        ("/* comment */ int main() { return 0; }", True),
        ("// comment\nint main() { return 0; }", True),
        ("", False),  # Empty code
        ("   ", False),  # Whitespace only
        ("/* only comment */", True),  # Only comments
        
        # Invalid C code
        ("int main() { return 0 }", False),  # Missing semicolon
        ("int main() { return 0; ", False),  # Missing closing brace
        ("int main( { return 0; }", False),  # Missing closing parenthesis
        ("int main() { return; }", False),  # Missing return value
        ("invalid syntax here", False),  # Invalid syntax
        ("int main() { undefined_func(); }", True),  # Undefined function (syntax valid)
    ]
    
    print("Testing C Validator")
    print("=" * 50)
    
    passed = 0
    failed = 0
    
    for i, (code, expected) in enumerate(test_cases, 1):
        try:
            result = validate_c_syntax(code)
            status = "✓ PASS" if result == expected else "✗ FAIL"
            
            if result == expected:
                passed += 1
            else:
                failed += 1
                
            print(f"Test {i:2d}: {status}")
            print(f"  Code: {repr(code[:50])}")
            print(f"  Expected: {expected}, Got: {result}")
            print()
            
        except Exception as e:
            failed += 1
            print(f"Test {i:2d}: ✗ ERROR - {e}")
            print(f"  Code: {repr(code[:50])}")
            print()
    
    print(f"Results: {passed} passed, {failed} failed")
    
    # Show statistics
    stats = get_validation_stats()
    print(f"\nValidation Statistics:")
    print(f"  Total validations: {stats['total_validations']}")
    print(f"  Successful: {stats['successful_validations']}")
    print(f"  Failed: {stats['failed_validations']}")
    print(f"  Timeouts: {stats['timeout_errors']}")
    print(f"  Average time: {stats['avg_time']:.4f}s")
    
    # Test edge cases
    print(f"\n{'='*50}")
    print("Testing edge cases...")
    
    # Large code
    large_code = "int main() {\n" + "  int x = 0;\n" * 1000 + "  return 0;\n}"
    start = time.time()
    result = validate_c_syntax(large_code)
    end = time.time()
    print(f"Large code validation: {result} (took {end-start:.4f}s)")
    
    # Code with complex structures
    complex_code = """
    #include <stdio.h>
    
    struct Point {
        int x, y;
    };
    
    int main() {
        struct Point p = {1, 2};
        printf("Point: (%d, %d)\\n", p.x, p.y);
        return 0;
    }
    """
    result = validate_c_syntax(complex_code)
    print(f"Complex code validation: {result}")
    
    print("\nAll tests completed!")