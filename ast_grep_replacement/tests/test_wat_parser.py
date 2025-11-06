"""
Tests for WAT Parser module

Tests parsing of WebAssembly Text (WAT) files using regex patterns.
Validates function extraction, import/export parsing, and call graph construction.
"""

import pytest
import os
import time
from pathlib import Path
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from wat_parser import parse_wat_functions, get_parsing_stats, reset_parsing_stats


class TestWatParser:
    """Test cases for WAT parsing"""
    
    def setup_method(self):
        """Reset stats before each test"""
        reset_parsing_stats()
    
    def test_simple_wat_samples(self):
        """Test parsing with simple WAT samples"""
        test_data_dir = Path(__file__).parent / 'test_data' / 'wat_samples'
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        results = []
        
        for wat_file in test_data_dir.glob('*.wat'):
            with open(wat_file, 'r') as f:
                wat_content = f.read()
            
            start_time = time.time()
            parsed_result = parse_wat_functions(wat_content)
            end_time = time.time()
            
            result = {
                'file': wat_file.name,
                'success': len(parsed_result) > 0,
                'functions': len(parsed_result.get('functions', {})),
                'imports': len(parsed_result.get('imports', {})),
                'exports': len(parsed_result.get('exports', {})),
                'main_function': parsed_result.get('main_function'),
                'time': end_time - start_time,
                'content_size': len(wat_content)
            }
            results.append(result)
        
        # Save results to output file
        output_file = output_dir / 'wat_parser_simple_samples.txt'
        with open(output_file, 'w') as f:
            f.write("WAT Parser - Simple Samples Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            for result in results:
                status = "✓ SUCCESS" if result['success'] else "✗ FAILED"
                f.write(f"{status} {result['file']}\n")
                f.write(f"  Functions: {result['functions']}\n")
                f.write(f"  Imports: {result['imports']}\n")
                f.write(f"  Exports: {result['exports']}\n")
                f.write(f"  Main function: {result['main_function']}\n")
                f.write(f"  Content size: {result['content_size']} chars\n")
                f.write(f"  Time: {result['time']:.4f}s\n\n")
            
            successful = sum(1 for r in results if r['success'])
            f.write(f"Results: {successful}/{len(results)} files parsed successfully\n")
    
    def test_function_extraction(self):
        """Test extraction of function definitions"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        test_cases = [
            # (wat_content, expected_function_count, description)
            ("""
            (module
              (func $add (param i32 i32) (result i32)
                local.get 0
                local.get 1
                i32.add
              )
            )
            """, 1, "Simple function with parameters"),
            
            ("""
            (module
              (func $factorial (param i32) (result i32)
                (local i32)
                local.get 0
                i32.const 1
                i32.le_s
                if (result i32)
                  i32.const 1
                else
                  local.get 0
                  local.get 0
                  i32.const 1
                  i32.sub
                  call $factorial
                  i32.mul
                end
              )
            )
            """, 1, "Recursive function"),
            
            ("""
            (module
              (func $func1 (result i32) i32.const 1)
              (func $func2 (result i32) i32.const 2)
              (func $func3 (result i32) 
                call $func1
                call $func2
                i32.add
              )
            )
            """, 3, "Multiple functions with calls"),
            
            ("(module)", 0, "Empty module"),
        ]
        
        results = []
        
        for wat_content, expected_count, description in test_cases:
            start_time = time.time()
            parsed_result = parse_wat_functions(wat_content)
            end_time = time.time()
            
            functions = parsed_result.get('functions', {})
            actual_count = len(functions)
            
            result = {
                'description': description,
                'expected_count': expected_count,
                'actual_count': actual_count,
                'passed': actual_count == expected_count,
                'functions': list(functions.keys()) if functions else [],
                'time': end_time - start_time
            }
            results.append(result)
            
            assert actual_count == expected_count, f"Function extraction failed for '{description}': expected {expected_count}, got {actual_count}"
        
        # Save results to output file
        output_file = output_dir / 'wat_parser_functions.txt'
        with open(output_file, 'w') as f:
            f.write("WAT Parser - Function Extraction Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            for result in results:
                status = "✓ PASS" if result['passed'] else "✗ FAIL"
                f.write(f"{status} {result['description']}\n")
                f.write(f"  Expected: {result['expected_count']} functions\n")
                f.write(f"  Found: {result['actual_count']} functions\n")
                f.write(f"  Function names: {result['functions']}\n")
                f.write(f"  Time: {result['time']:.4f}s\n\n")
            
            passed = sum(1 for r in results if r['passed'])
            f.write(f"Results: {passed}/{len(results)} tests passed\n")
    
    def test_import_export_parsing(self):
        """Test parsing of import and export statements"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        wat_content = """
        (module
          (import "env" "console_log" (func $log (type 0)))
          (import "env" "memory" (memory 1))
          
          (func $main (result i32)
            i32.const 42
            call $log
            i32.const 0
          )
          
          (export "main" (func $main))
          (export "memory" (memory 0))
        )
        """
        
        start_time = time.time()
        parsed_result = parse_wat_functions(wat_content)
        end_time = time.time()
        
        imports = parsed_result.get('imports', {})
        exports = parsed_result.get('exports', {})
        functions = parsed_result.get('functions', {})
        
        # Save detailed results
        output_file = output_dir / 'wat_parser_imports_exports.txt'
        with open(output_file, 'w') as f:
            f.write("WAT Parser - Import/Export Parsing Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"Parsing time: {end_time - start_time:.4f}s\n\n")
            
            f.write(f"IMPORTS ({len(imports)}):\n")
            f.write("-" * 20 + "\n")
            for import_id, import_info in imports.items():
                f.write(f"  {import_id}:\n")
                f.write(f"    Module: {import_info.get('module', 'N/A')}\n")
                f.write(f"    Name: {import_info.get('name', 'N/A')}\n")
                f.write(f"    Type: {import_info.get('type', 'N/A')}\n\n")
            
            f.write(f"EXPORTS ({len(exports)}):\n")
            f.write("-" * 20 + "\n")
            for export_name, export_info in exports.items():
                f.write(f"  {export_name}:\n")
                f.write(f"    Type: {export_info.get('type', 'N/A')}\n")
                f.write(f"    ID: {export_info.get('id', 'N/A')}\n\n")
            
            f.write(f"FUNCTIONS ({len(functions)}):\n")
            f.write("-" * 20 + "\n")
            for func_id, func_info in functions.items():
                f.write(f"  {func_id}:\n")
                f.write(f"    Params: {func_info.get('params', 'N/A')}\n")
                f.write(f"    Result: {func_info.get('result', 'N/A')}\n")
                f.write(f"    Calls: {func_info.get('calls', [])}\n\n")
        
        # Assertions
        assert len(imports) >= 1, "Should find at least one import"
        assert len(exports) >= 1, "Should find at least one export"
        assert len(functions) >= 1, "Should find at least one function"
    
    def test_call_graph_construction(self):
        """Test construction of function call graph"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        wat_content = """
        (module
          (func $helper (result i32)
            i32.const 42
          )
          
          (func $processor (result i32)
            call $helper
            i32.const 1
            i32.add
          )
          
          (func $main (result i32)
            call $processor
            call $helper
          )
        )
        """
        
        start_time = time.time()
        parsed_result = parse_wat_functions(wat_content)
        end_time = time.time()
        
        functions = parsed_result.get('functions', {})
        call_graph = parsed_result.get('call_graph', {})
        
        # Save call graph analysis
        output_file = output_dir / 'wat_parser_call_graph.txt'
        with open(output_file, 'w') as f:
            f.write("WAT Parser - Call Graph Construction Test Results\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"Parsing time: {end_time - start_time:.4f}s\n\n")
            
            f.write(f"CALL GRAPH:\n")
            f.write("-" * 20 + "\n")
            for func_id, calls in call_graph.items():
                f.write(f"  {func_id} calls: {calls if calls else 'none'}\n")
            
            f.write(f"\nFUNCTION DETAILS:\n")
            f.write("-" * 20 + "\n")
            for func_id, func_info in functions.items():
                f.write(f"  {func_id}:\n")
                f.write(f"    Direct calls: {func_info.get('calls', [])}\n")
                f.write(f"    Body preview: {func_info.get('body', '')[:50]}...\n\n")
        
        # Verify call graph structure
        assert '$main' in call_graph, "Should find main function in call graph"
        assert '$processor' in call_graph['$main'], "Main should call processor"
        assert '$helper' in call_graph['$processor'], "Processor should call helper"
    
    def test_real_wat_file(self):
        """Test parsing with the real test_small.wat file"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        # Try to load the real WAT file from the WaDec project
        wat_file_path = Path(__file__).parent.parent.parent.parent / 'test_small.wat'
        
        if wat_file_path.exists():
            with open(wat_file_path, 'r') as f:
                wat_content = f.read()
            
            start_time = time.time()
            parsed_result = parse_wat_functions(wat_content)
            end_time = time.time()
            
            functions = parsed_result.get('functions', {})
            imports = parsed_result.get('imports', {})
            exports = parsed_result.get('exports', {})
            stats = parsed_result.get('stats', {})
            
            # Save detailed analysis
            output_file = output_dir / 'wat_parser_real_file.txt'
            with open(output_file, 'w') as f:
                f.write("WAT Parser - Real File (test_small.wat) Test Results\n")
                f.write("=" * 60 + "\n\n")
                
                f.write(f"File: {wat_file_path.name}\n")
                f.write(f"Size: {len(wat_content)} characters\n")
                f.write(f"Parsing time: {end_time - start_time:.4f}s\n\n")
                
                f.write(f"STATISTICS:\n")
                f.write("-" * 20 + "\n")
                f.write(f"  Functions: {len(functions)}\n")
                f.write(f"  Imports: {len(imports)}\n")
                f.write(f"  Exports: {len(exports)}\n")
                f.write(f"  Main function: {parsed_result.get('main_function', 'Not found')}\n")
                f.write(f"  Has main: {stats.get('has_main', False)}\n\n")
                
                # Show first 10 functions
                f.write(f"FUNCTION NAMES (first 10):\n")
                f.write("-" * 20 + "\n")
                for i, func_id in enumerate(list(functions.keys())[:10]):
                    func_info = functions[func_id]
                    f.write(f"  {i+1:2d}. {func_id}\n")
                    f.write(f"      Type: {func_info.get('type', 'N/A')}\n")
                    f.write(f"      Params: {func_info.get('params', 'none')}\n")
                    f.write(f"      Result: {func_info.get('result', 'none')}\n")
                    f.write(f"      Calls: {len(func_info.get('calls', []))} functions\n")
                
                if len(functions) > 10:
                    f.write(f"  ... and {len(functions) - 10} more functions\n")
                
                # Show imports
                if imports:
                    f.write(f"\nIMPORTS:\n")
                    f.write("-" * 20 + "\n")
                    for import_id, import_info in list(imports.items())[:5]:
                        f.write(f"  {import_id}: {import_info.get('module', '')}.{import_info.get('name', '')}\n")
                    if len(imports) > 5:
                        f.write(f"  ... and {len(imports) - 5} more imports\n")
                
                # Show exports
                if exports:
                    f.write(f"\nEXPORTS:\n")
                    f.write("-" * 20 + "\n")
                    for export_name, export_info in exports.items():
                        f.write(f"  {export_name}: {export_info.get('type', '')} {export_info.get('id', '')}\n")
            
            assert len(functions) > 0, "Should parse at least one function from real WAT file"
            print(f"✓ Successfully parsed real WAT file: {len(functions)} functions found")
        else:
            # Create a note that the file wasn't found
            output_file = output_dir / 'wat_parser_real_file.txt'
            with open(output_file, 'w') as f:
                f.write("WAT Parser - Real File Test Results\n")
                f.write("=" * 60 + "\n\n")
                f.write(f"Real WAT file not found at: {wat_file_path}\n")
                f.write("This test was skipped.\n")
            
            print("⚠ Real WAT file not found, test skipped")
    
    def test_performance_large_wat(self):
        """Test parsing performance with generated large WAT content"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        # Generate large WAT content
        large_wat = "(module\n"
        
        # Add many functions
        for i in range(100):
            large_wat += f"""
  (func $func_{i} (param i32) (result i32)
    local.get 0
    i32.const {i}
    i32.add
    {"call $func_" + str((i-1) % 100) if i > 0 else ""}
  )
"""
        
        large_wat += "\n  (export \"main\" (func $func_0))\n"
        large_wat += ")"
        
        start_time = time.time()
        parsed_result = parse_wat_functions(large_wat)
        end_time = time.time()
        
        execution_time = end_time - start_time
        
        # Save performance results
        output_file = output_dir / 'wat_parser_performance.txt'
        with open(output_file, 'w') as f:
            f.write("WAT Parser - Performance Test Results\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Large WAT parsing:\n")
            f.write(f"  Content size: {len(large_wat)} characters\n")
            f.write(f"  Lines: {large_wat.count(chr(10)) + 1}\n")
            f.write(f"  Functions found: {len(parsed_result.get('functions', {}))}\n")
            f.write(f"  Imports found: {len(parsed_result.get('imports', {}))}\n")
            f.write(f"  Exports found: {len(parsed_result.get('exports', {}))}\n")
            f.write(f"  Time: {execution_time:.4f}s\n")
            f.write(f"  Performance: {'✓ GOOD' if execution_time < 1.0 else '⚠ SLOW'}\n\n")
            
            stats = get_parsing_stats()
            f.write(f"Final Statistics:\n")
            f.write(f"  Total parses: {stats['total_parses']}\n")
            f.write(f"  Successful: {stats['successful_parses']}\n")
            f.write(f"  Failed: {stats['failed_parses']}\n")
            f.write(f"  Timeouts: {stats['timeout_errors']}\n")
            f.write(f"  Average time: {stats['avg_time']:.4f}s\n")
        
        # Performance assertion
        assert execution_time < 3.0, f"Large WAT parsing took too long: {execution_time:.4f}s"
        assert len(parsed_result.get('functions', {})) == 100, "Should parse all 100 functions"


if __name__ == "__main__":
    # Run tests manually if executed directly
    test_instance = TestWatParser()
    
    print("Running WAT Parser Tests...")
    
    try:
        test_instance.setup_method()
        test_instance.test_simple_wat_samples()
        print("✓ Simple WAT samples test passed")
    except Exception as e:
        print(f"✗ Simple WAT samples test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_function_extraction()
        print("✓ Function extraction test passed")
    except Exception as e:
        print(f"✗ Function extraction test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_import_export_parsing()
        print("✓ Import/export parsing test passed")
    except Exception as e:
        print(f"✗ Import/export parsing test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_call_graph_construction()
        print("✓ Call graph construction test passed")
    except Exception as e:
        print(f"✗ Call graph construction test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_real_wat_file()
        print("✓ Real WAT file test completed")
    except Exception as e:
        print(f"✗ Real WAT file test failed: {e}")
    
    try:
        test_instance.setup_method()
        test_instance.test_performance_large_wat()
        print("✓ Performance test passed")
    except Exception as e:
        print(f"✗ Performance test failed: {e}")
    
    print("\nAll tests completed! Check output/ directory for detailed results.")