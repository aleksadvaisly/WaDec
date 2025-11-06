"""
Tests for C Validator module

Tests validation of C code syntax using ast-grep replacement for tree-sitter.
Validates both positive and negative test cases with performance monitoring.
"""

import pytest
import os
import time
from pathlib import Path
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from c_validator import validate_c_syntax, get_validation_stats, reset_validation_stats


class TestCValidator:
    """Test cases for C syntax validation"""
    
    def setup_method(self):
        """Reset stats before each test"""
        reset_validation_stats()
    
    def test_valid_c_samples(self):
        """Test validation with valid C code samples"""
        test_data_dir = Path(__file__).parent / 'test_data' / 'valid_c_samples'
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        results = []
        
        for c_file in test_data_dir.glob('*.c'):
            with open(c_file, 'r') as f:
                code = f.read()
            
            start_time = time.time()
            is_valid = validate_c_syntax(code)
            end_time = time.time()
            
            result = {
                'file': c_file.name,
                'valid': is_valid,
                'time': end_time - start_time,
                'expected': True
            }
            results.append(result)
            
            # All valid samples should pass
            assert is_valid, f"Valid C code {c_file.name} was marked as invalid"
        
        # Save results to output file
        output_file = output_dir / 'c_validator_valid_samples.txt'
        with open(output_file, 'w') as f:
            f.write("C Validator - Valid Samples Test Results\n")
            f.write("=" * 50 + "\n\n")
            
            for result in results:
                status = "✓ PASS" if result['valid'] == result['expected'] else "✗ FAIL"
                f.write(f"{status} {result['file']}\n")
                f.write(f"  Expected: {result['expected']}, Got: {result['valid']}\n")
                f.write(f"  Time: {result['time']:.4f}s\n\n")
            
            stats = get_validation_stats()
            f.write(f"Statistics:\n")
            f.write(f"  Total validations: {stats['total_validations']}\n")
            f.write(f"  Successful: {stats['successful_validations']}\n")
            f.write(f"  Failed: {stats['failed_validations']}\n")
            f.write(f"  Timeouts: {stats['timeout_errors']}\n")
            f.write(f"  Average time: {stats['avg_time']:.4f}s\n")
    
    def test_invalid_c_samples(self):
        """Test validation with invalid C code samples"""
        test_data_dir = Path(__file__).parent / 'test_data' / 'invalid_c_samples'
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        results = []
        
        for c_file in test_data_dir.glob('*.c'):
            with open(c_file, 'r') as f:
                code = f.read()
            
            start_time = time.time()
            is_valid = validate_c_syntax(code)
            end_time = time.time()
            
            result = {
                'file': c_file.name,
                'valid': is_valid,
                'time': end_time - start_time,
                'expected': False
            }
            results.append(result)
            
            # All invalid samples should fail
            assert not is_valid, f"Invalid C code {c_file.name} was marked as valid"
        
        # Save results to output file
        output_file = output_dir / 'c_validator_invalid_samples.txt'
        with open(output_file, 'w') as f:
            f.write("C Validator - Invalid Samples Test Results\n")
            f.write("=" * 50 + "\n\n")
            
            for result in results:
                status = "✓ PASS" if result['valid'] == result['expected'] else "✗ FAIL"
                f.write(f"{status} {result['file']}\n")
                f.write(f"  Expected: {result['expected']}, Got: {result['valid']}\n")
                f.write(f"  Time: {result['time']:.4f}s\n\n")
            
            stats = get_validation_stats()
            f.write(f"Statistics:\n")
            f.write(f"  Total validations: {stats['total_validations']}\n")
            f.write(f"  Successful: {stats['successful_validations']}\n")
            f.write(f"  Failed: {stats['failed_validations']}\n")
            f.write(f"  Timeouts: {stats['timeout_errors']}\n")
            f.write(f"  Average time: {stats['avg_time']:.4f}s\n")
    
    def test_edge_cases(self):
        """Test validation with edge cases"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        edge_cases = [
            ("", False, "Empty code"),
            ("   ", False, "Whitespace only"),
            ("/* comment */", True, "Only comments"),
            ("// comment", True, "Single line comment only"),
            ("int main() { return 0; }", True, "Simple valid function"),
            ("int main() { return 0 }", False, "Missing semicolon"),
            ("int main() { undefined_func(); return 0; }", True, "Undefined function (syntax valid)"),
            ("int x = 5; int y = 10;", True, "Variable declarations only"),
            ("#include <stdio.h>\nint main() { return 0; }", True, "With include"),
        ]
        
        results = []
        
        for code, expected, description in edge_cases:
            start_time = time.time()
            is_valid = validate_c_syntax(code)
            end_time = time.time()
            
            result = {
                'description': description,
                'code': code,
                'valid': is_valid,
                'expected': expected,
                'time': end_time - start_time,
                'passed': is_valid == expected
            }
            results.append(result)
            
            assert is_valid == expected, f"Edge case '{description}' failed: expected {expected}, got {is_valid}"
        
        # Save results to output file
        output_file = output_dir / 'c_validator_edge_cases.txt'
        with open(output_file, 'w') as f:
            f.write("C Validator - Edge Cases Test Results\n")
            f.write("=" * 50 + "\n\n")
            
            for result in results:
                status = "✓ PASS" if result['passed'] else "✗ FAIL"
                f.write(f"{status} {result['description']}\n")
                f.write(f"  Code: {repr(result['code'])}\n")
                f.write(f"  Expected: {result['expected']}, Got: {result['valid']}\n")
                f.write(f"  Time: {result['time']:.4f}s\n\n")
            
            passed = sum(1 for r in results if r['passed'])
            f.write(f"Results: {passed}/{len(results)} tests passed\n")
    
    def test_performance_large_code(self):
        """Test performance with large C code"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        # Generate large valid C code
        large_code = "#include <stdio.h>\n\n"
        large_code += "int main() {\n"
        for i in range(1000):
            large_code += f"    int var_{i} = {i};\n"
        large_code += "    return 0;\n}"
        
        start_time = time.time()
        is_valid = validate_c_syntax(large_code)
        end_time = time.time()
        
        execution_time = end_time - start_time
        
        # Save performance results
        output_file = output_dir / 'c_validator_performance.txt'
        with open(output_file, 'w') as f:
            f.write("C Validator - Performance Test Results\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Large code validation:\n")
            f.write(f"  Code size: {len(large_code)} characters\n")
            f.write(f"  Lines: {large_code.count(chr(10)) + 1}\n")
            f.write(f"  Valid: {is_valid}\n")
            f.write(f"  Time: {execution_time:.4f}s\n")
            f.write(f"  Performance: {'✓ GOOD' if execution_time < 1.0 else '⚠ SLOW'}\n\n")
            
            stats = get_validation_stats()
            f.write(f"Final Statistics:\n")
            f.write(f"  Total validations: {stats['total_validations']}\n")
            f.write(f"  Successful: {stats['successful_validations']}\n")
            f.write(f"  Failed: {stats['failed_validations']}\n")
            f.write(f"  Timeouts: {stats['timeout_errors']}\n")
            f.write(f"  Average time: {stats['avg_time']:.4f}s\n")
        
        # Should validate within reasonable time
        assert execution_time < 2.0, f"Large code validation took too long: {execution_time:.4f}s"
        assert is_valid, "Large valid code was marked as invalid"


if __name__ == "__main__":
    # Run tests manually if executed directly
    test_instance = TestCValidator()
    
    print("Running C Validator Tests...")
    
    try:
        test_instance.setup_method()
        test_instance.test_valid_c_samples()
        print("✓ Valid samples test passed")
    except Exception as e:
        print(f"✗ Valid samples test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_invalid_c_samples()
        print("✓ Invalid samples test passed")
    except Exception as e:
        print(f"✗ Invalid samples test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_edge_cases()
        print("✓ Edge cases test passed")
    except Exception as e:
        print(f"✗ Edge cases test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_performance_large_code()
        print("✓ Performance test passed")
    except Exception as e:
        print(f"✗ Performance test failed: {e}")
    
    print("\nAll tests completed! Check output/ directory for detailed results.")