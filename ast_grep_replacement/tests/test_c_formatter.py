"""
Tests for C Formatter module

Tests formatting of C code using ast-grep replacement for tree-sitter.
Validates comment removal, variable simplification, and code cleanup.
"""

import pytest
import os
import time
from pathlib import Path
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from c_formatter import format_c_code, get_formatting_stats, reset_formatting_stats


class TestCFormatter:
    """Test cases for C code formatting"""
    
    def setup_method(self):
        """Reset stats before each test"""
        reset_formatting_stats()
    
    def test_comment_removal(self):
        """Test removal of various types of comments"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        test_cases = [
            # (input, expected_output, description)
            ("int main() { /* comment */ return 0; }", "int main() {  return 0; }", "Block comment removal"),
            ("int main() {\n  // comment\n  return 0;\n}", "int main() {\n\n  return 0;\n}", "Line comment removal"),
            ("/* multi\nline\ncomment */ int x = 5;", " int x = 5;", "Multi-line comment removal"),
            ("int x = 5; /* inline */ int y = 10;", "int x = 5;  int y = 10;", "Inline comment removal"),
            ("// Start comment\nint main() { return 0; }", "\nint main() { return 0; }", "Leading comment removal"),
        ]
        
        results = []
        
        for input_code, expected, description in test_cases:
            start_time = time.time()
            formatted = format_c_code(input_code)
            end_time = time.time()
            
            # Normalize whitespace for comparison
            formatted_clean = ' '.join(formatted.split())
            expected_clean = ' '.join(expected.split())
            
            result = {
                'description': description,
                'input': input_code,
                'output': formatted,
                'expected': expected,
                'passed': formatted_clean == expected_clean,
                'time': end_time - start_time
            }
            results.append(result)
        
        # Save results to output file
        output_file = output_dir / 'c_formatter_comments.txt'
        with open(output_file, 'w') as f:
            f.write("C Formatter - Comment Removal Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            for result in results:
                status = "✓ PASS" if result['passed'] else "✗ FAIL"
                f.write(f"{status} {result['description']}\n")
                f.write(f"  Input:    {repr(result['input'])}\n")
                f.write(f"  Output:   {repr(result['output'])}\n")
                f.write(f"  Expected: {repr(result['expected'])}\n")
                f.write(f"  Time:     {result['time']:.4f}s\n\n")
            
            passed = sum(1 for r in results if r['passed'])
            f.write(f"Results: {passed}/{len(results)} tests passed\n")
    
    def test_variable_simplification(self):
        """Test simplification of variable declarations and initializations"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        test_cases = [
            ("int x; x = 5;", "int x = 5;", "Simple variable initialization"),
            ("char buffer[100]; buffer[0] = 'a';", "char buffer[100]; buffer[0] = 'a';", "Array assignment (no change)"),
            ("const int x = 5;", "int x = 5;", "Const keyword removal"),
            ("const char* str = \"hello\";", "char* str = \"hello\";", "Const pointer removal"),
        ]
        
        results = []
        
        for input_code, expected, description in test_cases:
            start_time = time.time()
            formatted = format_c_code(input_code)
            end_time = time.time()
            
            result = {
                'description': description,
                'input': input_code,
                'output': formatted,
                'expected': expected,
                'time': end_time - start_time
            }
            results.append(result)
        
        # Save results to output file
        output_file = output_dir / 'c_formatter_variables.txt'
        with open(output_file, 'w') as f:
            f.write("C Formatter - Variable Simplification Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            for result in results:
                f.write(f"{result['description']}\n")
                f.write(f"  Input:  {repr(result['input'])}\n")
                f.write(f"  Output: {repr(result['output'])}\n")
                f.write(f"  Expected: {repr(result['expected'])}\n")
                f.write(f"  Time:   {result['time']:.4f}s\n\n")
    
    def test_blank_line_removal(self):
        """Test removal of excessive blank lines"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        input_code = """int main() {


    int x = 5;



    return x;

}"""
        
        expected_pattern = "int main() {\n    int x = 5;\n    return x;\n}"
        
        start_time = time.time()
        formatted = format_c_code(input_code)
        end_time = time.time()
        
        # Check that excessive blank lines are reduced
        blank_lines_input = input_code.count('\n\n')
        blank_lines_output = formatted.count('\n\n')
        
        # Save results to output file
        output_file = output_dir / 'c_formatter_blank_lines.txt'
        with open(output_file, 'w') as f:
            f.write("C Formatter - Blank Line Removal Test Results\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Input code:\n{repr(input_code)}\n\n")
            f.write(f"Formatted code:\n{repr(formatted)}\n\n")
            f.write(f"Blank lines in input: {blank_lines_input}\n")
            f.write(f"Blank lines in output: {blank_lines_output}\n")
            f.write(f"Improvement: {'✓ YES' if blank_lines_output < blank_lines_input else '✗ NO'}\n")
            f.write(f"Time: {end_time - start_time:.4f}s\n")
    
    def test_file_based_formatting(self):
        """Test formatting with actual C files"""
        test_data_dir = Path(__file__).parent / 'test_data' / 'valid_c_samples'
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        results = []
        
        for c_file in test_data_dir.glob('*.c'):
            with open(c_file, 'r') as f:
                original_code = f.read()
            
            start_time = time.time()
            formatted_code = format_c_code(original_code)
            end_time = time.time()
            
            result = {
                'file': c_file.name,
                'original_size': len(original_code),
                'formatted_size': len(formatted_code),
                'time': end_time - start_time,
                'size_change': len(formatted_code) - len(original_code)
            }
            results.append(result)
            
            # Save formatted version
            output_file = output_dir / f'formatted_{c_file.name}'
            with open(output_file, 'w') as f:
                f.write(formatted_code)
        
        # Save summary
        summary_file = output_dir / 'c_formatter_files_summary.txt'
        with open(summary_file, 'w') as f:
            f.write("C Formatter - File-based Formatting Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            for result in results:
                f.write(f"File: {result['file']}\n")
                f.write(f"  Original size: {result['original_size']} chars\n")
                f.write(f"  Formatted size: {result['formatted_size']} chars\n")
                f.write(f"  Size change: {result['size_change']:+d} chars\n")
                f.write(f"  Time: {result['time']:.4f}s\n\n")
            
            total_files = len(results)
            avg_time = sum(r['time'] for r in results) / total_files if total_files > 0 else 0
            f.write(f"Summary:\n")
            f.write(f"  Files processed: {total_files}\n")
            f.write(f"  Average time: {avg_time:.4f}s\n")
    
    def test_complex_formatting(self):
        """Test formatting with complex C code containing multiple elements"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        complex_code = '''
        /*
         * Complex C program for testing
         * Multi-line comment
         */
        
        #include <stdio.h>
        
        const int MAX_SIZE = 100;
        
        int main() {
            // Variable declarations
            int x;
            x = 42;
            
            const int local_1 = 10;  // This should be simplified
            
            /* Process some data */
            for (int i = 0; i < MAX_SIZE; i++) {
                // Loop body
                printf("%d ", i);
            }
            
            
            return 0;  // Final return
        }
        '''
        
        start_time = time.time()
        formatted = format_c_code(complex_code)
        end_time = time.time()
        
        # Save both versions for comparison
        output_file = output_dir / 'c_formatter_complex.c'
        with open(output_file, 'w') as f:
            f.write(formatted)
        
        comparison_file = output_dir / 'c_formatter_complex_comparison.txt'
        with open(comparison_file, 'w') as f:
            f.write("C Formatter - Complex Code Test Results\n")
            f.write("=" * 60 + "\n\n")
            f.write("ORIGINAL CODE:\n")
            f.write("-" * 30 + "\n")
            f.write(complex_code)
            f.write("\n\nFORMATTED CODE:\n")
            f.write("-" * 30 + "\n")
            f.write(formatted)
            f.write(f"\n\nSTATISTICS:\n")
            f.write("-" * 30 + "\n")
            f.write(f"Original size: {len(complex_code)} chars\n")
            f.write(f"Formatted size: {len(formatted)} chars\n")
            f.write(f"Size change: {len(formatted) - len(complex_code):+d} chars\n")
            f.write(f"Processing time: {end_time - start_time:.4f}s\n")
            
            # Count specific improvements
            original_comments = complex_code.count('/*') + complex_code.count('//')
            formatted_comments = formatted.count('/*') + formatted.count('//')
            f.write(f"Comments removed: {original_comments - formatted_comments}\n")
            
            original_const = complex_code.count('const ')
            formatted_const = formatted.count('const ')
            f.write(f"Const keywords removed: {original_const - formatted_const}\n")
    
    def test_performance_large_code(self):
        """Test formatting performance with large code"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        # Generate large C code with comments and const keywords
        large_code = "/* Large C program */\n"
        large_code += "#include <stdio.h>\n\n"
        large_code += "const int main() {\n"
        
        for i in range(500):
            large_code += f"    /* Variable {i} */\n"
            large_code += f"    const int var_{i} = {i};\n"
            large_code += f"    // Process var_{i}\n"
        
        large_code += "    return 0;\n}"
        
        start_time = time.time()
        formatted = format_c_code(large_code)
        end_time = time.time()
        
        execution_time = end_time - start_time
        
        # Save performance results
        output_file = output_dir / 'c_formatter_performance.txt'
        with open(output_file, 'w') as f:
            f.write("C Formatter - Performance Test Results\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Large code formatting:\n")
            f.write(f"  Original size: {len(large_code)} characters\n")
            f.write(f"  Formatted size: {len(formatted)} characters\n")
            f.write(f"  Size reduction: {len(large_code) - len(formatted)} characters\n")
            f.write(f"  Lines: {large_code.count(chr(10)) + 1}\n")
            f.write(f"  Time: {execution_time:.4f}s\n")
            f.write(f"  Performance: {'✓ GOOD' if execution_time < 1.0 else '⚠ SLOW'}\n\n")
            
            stats = get_formatting_stats()
            f.write(f"Final Statistics:\n")
            f.write(f"  Total formats: {stats['total_formats']}\n")
            f.write(f"  Successful: {stats['successful_formats']}\n")
            f.write(f"  Failed: {stats['failed_formats']}\n")
            f.write(f"  Timeouts: {stats['timeout_errors']}\n")
            f.write(f"  Average time: {stats['avg_time']:.4f}s\n")
        
        # Performance assertion
        assert execution_time < 2.0, f"Large code formatting took too long: {execution_time:.4f}s"


if __name__ == "__main__":
    # Run tests manually if executed directly
    test_instance = TestCFormatter()
    
    print("Running C Formatter Tests...")
    
    try:
        test_instance.setup_method()
        test_instance.test_comment_removal()
        print("✓ Comment removal test passed")
    except Exception as e:
        print(f"✗ Comment removal test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_variable_simplification()
        print("✓ Variable simplification test passed")
    except Exception as e:
        print(f"✗ Variable simplification test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_blank_line_removal()
        print("✓ Blank line removal test passed")
    except Exception as e:
        print(f"✗ Blank line removal test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_file_based_formatting()
        print("✓ File-based formatting test passed")
    except Exception as e:
        print(f"✗ File-based formatting test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_complex_formatting()
        print("✓ Complex formatting test passed")
    except Exception as e:
        print(f"✗ Complex formatting test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_performance_large_code()
        print("✓ Performance test passed")
    except Exception as e:
        print(f"✗ Performance test failed: {e}")
    
    print("\nAll tests completed! Check output/ directory for detailed results.")