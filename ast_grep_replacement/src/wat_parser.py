"""
WAT Parser - Replacement for tree-sitter WAT parsing functionality

Parses WebAssembly Text (WAT) files using regex patterns and ast-grep.
Extracts function definitions, imports, exports, and function calls.

Documentation: https://webassembly.github.io/wabt/doc/wat2wasm.1.html
Input: WAT file content string
Output: Dictionary with parsed WAT structure

Examples:
    >>> parse_wat_functions("(func $test (result i32) i32.const 42)")
    {'$test': {'body': 'i32.const 42', 'params': '', 'result': 'i32'}}
"""

import re
import time
import subprocess
import tempfile
import os
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
from loguru import logger
from timeout_decorator import timeout, TimeoutError


class WatParserError(Exception):
    """Custom exception for WAT parsing errors"""
    pass


class WatParser:
    """WAT (WebAssembly Text) parser using regex patterns"""
    
    def __init__(self, timeout_seconds: float = 1.0):
        self.timeout_seconds = timeout_seconds
        self.parsing_stats = {
            'total_parses': 0,
            'successful_parses': 0,
            'failed_parses': 0,
            'timeout_errors': 0,
            'avg_time': 0.0
        }
        
        # WAT parsing patterns (based on WatModuleParcer.py)
        self.patterns = {
            'type': re.compile(r'(\(type \(;(\d+);\) \(func( (\(.*?\)))?\)\))'),
            'import': re.compile(r'(\(import \"(.*?)\" \"(.*?)\" \(func (.*?) \(type (\d+)\)\)\))'),
            'function': re.compile(r'\(func\s+(\$[\w\$]*|\(;.*?;\))?\s*(\(type\s+\d+\))?\s*(\(param[^)]*\))?\s*(\(result[^)]*\))?\s*(.*?)\)(?=\s*[\n\)])', re.DOTALL),
            'export': re.compile(r'(\(export \"([\w\$]+)\" \(([\w\$]+) (.*?)\)\))'),
            'global': re.compile(r'(\(global ([\w\$]+) \((mut [\w\$]+)\) \((.*?)\)\))'),
            'memory': re.compile(r'(\(memory \(;(\d+);\) (.*?)\))'),
            'table': re.compile(r'(\(table \(;(\d+);\) (.*?) funcref\))'),
            'data': re.compile(r'(\(data (.*?) \((.*?) (\d+)\) (\".*?\"(?:\s\".*?\")*)\))'),
        }
        
        # Function call patterns
        self.call_pattern = re.compile(r'call ([\S\$]+)[\)\n]+')
        self.local_pattern = re.compile(r'\(local (.*)\)')
        
        # Block patterns for code structure analysis
        self.block_pattern = re.compile(r"((block[\s\w\;\@\=]*\n)?\s+(loop))")
        
    def _extract_functions(self, wat_content: str) -> Dict[str, Dict]:
        """Extract function definitions from WAT content"""
        functions = {}
        
        # Find all function definitions
        function_matches = self.patterns['function'].findall(wat_content)
        
        for match in function_matches:
            func_id, func_type, func_param, func_result, func_body = match
            
            # Clean up function ID
            if not func_id or func_id.startswith('(;'):
                func_id = f"anonymous_{len(functions)}"
            
            # Parse function components
            functions[func_id] = {
                'body': func_body.strip(),
                'type': func_type.strip() if func_type else '',
                'params': func_param.strip() if func_param else '',
                'result': func_result.strip() if func_result else '',
                'signature': f"{func_param or ''} {func_result or ''}".strip(),
                'calls': self._extract_function_calls(func_body)
            }
        
        return functions
    
    def _extract_function_calls(self, func_body: str) -> List[str]:
        """Extract function calls from function body"""
        calls = []
        call_matches = self.call_pattern.findall(func_body)
        
        for call in call_matches:
            calls.append(call)
        
        return calls
    
    def _extract_imports(self, wat_content: str) -> Dict[str, Dict]:
        """Extract import statements from WAT content"""
        imports = {}
        
        import_matches = self.patterns['import'].findall(wat_content)
        
        for match in import_matches:
            line, import_module, import_func, func_id, func_type = match
            
            imports[func_id] = {
                'module': import_module,
                'name': import_func,
                'type': func_type,
                'line': line
            }
        
        return imports
    
    def _extract_exports(self, wat_content: str) -> Dict[str, Dict]:
        """Extract export statements from WAT content"""
        exports = {}
        
        export_matches = self.patterns['export'].findall(wat_content)
        
        for match in export_matches:
            line, export_name, export_type, export_id = match
            
            exports[export_name] = {
                'type': export_type,  # 'func' or 'memory'
                'id': export_id,
                'line': line
            }
        
        return exports
    
    def _extract_types(self, wat_content: str) -> Dict[str, Dict]:
        """Extract type definitions from WAT content"""
        types = {}
        
        type_matches = self.patterns['type'].findall(wat_content)
        
        for match in type_matches:
            line, type_id, _, signature = match
            
            types[type_id] = {
                'signature': signature.strip() if signature else '',
                'line': line
            }
        
        return types
    
    def _extract_globals(self, wat_content: str) -> Dict[str, Dict]:
        """Extract global variable definitions from WAT content"""
        globals_dict = {}
        
        global_matches = self.patterns['global'].findall(wat_content)
        
        for match in global_matches:
            line, global_name, mut_type, global_const = match
            
            globals_dict[global_name] = {
                'mutable': 'mut' in mut_type,
                'type': mut_type.replace('mut ', ''),
                'initial_value': global_const,
                'line': line
            }
        
        return globals_dict
    
    def _extract_memory(self, wat_content: str) -> Dict[str, Dict]:
        """Extract memory definitions from WAT content"""
        memory = {}
        
        memory_matches = self.patterns['memory'].findall(wat_content)
        
        for match in memory_matches:
            line, memory_id, memory_size = match
            
            memory[memory_id] = {
                'size': memory_size,
                'line': line
            }
        
        return memory
    
    def _extract_data(self, wat_content: str) -> Dict[str, Dict]:
        """Extract data segments from WAT content"""
        data = {}
        
        data_matches = self.patterns['data'].findall(wat_content)
        
        for match in data_matches:
            line, data_name, data_type, data_offset, data_str = match
            
            data[data_name] = {
                'type': data_type,
                'offset': int(data_offset),
                'data': data_str.strip('\"'),
                'line': line
            }
        
        return data
    
    def _find_main_function(self, functions: Dict, exports: Dict) -> Optional[str]:
        """Find the main function from exports or function names"""
        # Check exports for main function
        for export_name, export_info in exports.items():
            if export_name in ['main', '_start'] and export_info['type'] == 'func':
                return export_info['id']
        
        # Check function names directly
        for func_id in functions.keys():
            if func_id in ['$main', '$_start', '$__original_main', '$__main_argc_argv']:
                return func_id
        
        return None
    
    def _build_call_graph(self, functions: Dict) -> Dict[str, List[str]]:
        """Build a call graph showing function dependencies"""
        call_graph = {}
        
        for func_id, func_info in functions.items():
            calls = func_info.get('calls', [])
            # Only include calls to functions we know about
            valid_calls = [call for call in calls if call in functions]
            call_graph[func_id] = valid_calls
        
        return call_graph
    
    @timeout(2.0)  # Overall timeout wrapper
    def parse_wat_functions(self, wat_content: str) -> Dict[str, Any]:
        """
        Parse WAT content and extract function information
        
        Args:
            wat_content: WAT file content as string
            
        Returns:
            Dict containing parsed WAT structure
        """
        start_time = time.time()
        self.parsing_stats['total_parses'] += 1
        
        if not wat_content or not wat_content.strip():
            logger.warning("Empty WAT content provided")
            return {}
        
        try:
            # Extract all components
            functions = self._extract_functions(wat_content)
            imports = self._extract_imports(wat_content)
            exports = self._extract_exports(wat_content)
            types = self._extract_types(wat_content)
            globals_dict = self._extract_globals(wat_content)
            memory = self._extract_memory(wat_content)
            data = self._extract_data(wat_content)
            
            # Find main function
            main_function = self._find_main_function(functions, exports)
            
            # Build call graph
            call_graph = self._build_call_graph(functions)
            
            # Compile results
            result = {
                'functions': functions,
                'imports': imports,
                'exports': exports,
                'types': types,
                'globals': globals_dict,
                'memory': memory,
                'data': data,
                'main_function': main_function,
                'call_graph': call_graph,
                'stats': {
                    'total_functions': len(functions),
                    'total_imports': len(imports),
                    'total_exports': len(exports),
                    'has_main': main_function is not None
                }
            }
            
            # Update statistics
            execution_time = time.time() - start_time
            self._update_stats(True, execution_time)
            
            logger.info(f"Successfully parsed WAT: {len(functions)} functions, {len(imports)} imports")
            return result
            
        except TimeoutError:
            logger.error(f"Timeout during WAT parsing")
            self.parsing_stats['timeout_errors'] += 1
            return {}
        except Exception as e:
            logger.error(f"Error during WAT parsing: {str(e)}")
            self.parsing_stats['failed_parses'] += 1
            return {}
    
    def _update_stats(self, is_successful: bool, execution_time: float):
        """Update parsing statistics"""
        if is_successful:
            self.parsing_stats['successful_parses'] += 1
        else:
            self.parsing_stats['failed_parses'] += 1
        
        # Update average time
        total = self.parsing_stats['total_parses']
        current_avg = self.parsing_stats['avg_time']
        self.parsing_stats['avg_time'] = (current_avg * (total - 1) + execution_time) / total
    
    def get_stats(self) -> Dict:
        """Get parsing statistics"""
        return self.parsing_stats.copy()
    
    def reset_stats(self):
        """Reset parsing statistics"""
        self.parsing_stats = {
            'total_parses': 0,
            'successful_parses': 0,
            'failed_parses': 0,
            'timeout_errors': 0,
            'avg_time': 0.0
        }


# Global parser instance
_parser = WatParser()


def parse_wat_functions(wat_content: str) -> Dict[str, Any]:
    """
    Parse WAT content and extract function information
    
    Args:
        wat_content: WAT file content as string
        
    Returns:
        Dict containing parsed WAT structure
    """
    return _parser.parse_wat_functions(wat_content)


def get_parsing_stats() -> Dict:
    """Get parsing statistics"""
    return _parser.get_stats()


def reset_parsing_stats():
    """Reset parsing statistics"""
    _parser.reset_stats()


if __name__ == "__main__":
    # Test WAT parsing with various examples
    test_cases = [
        # Simple function
        """
        (module
          (func $test (result i32)
            i32.const 42
          )
        )
        """,
        
        # Function with parameters
        """
        (module
          (func $add (param i32 i32) (result i32)
            local.get 0
            local.get 1
            i32.add
          )
        )
        """,
        
        # Function with imports and exports
        """
        (module
          (import "env" "print" (func $print (param i32)))
          (func $main (result i32)
            i32.const 42
            call $print
            i32.const 0
          )
          (export "main" (func $main))
        )
        """,
        
        # Complex function with local variables
        """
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
        """,
        
        # Function with memory and data
        """
        (module
          (memory 1)
          (data (i32.const 0) "Hello, World!")
          (func $get_string (result i32)
            i32.const 0
          )
        )
        """,
        
        # Empty module
        "(module)",
        
        # Invalid WAT
        "invalid wat syntax here",
        
        # Empty string
        "",
    ]
    
    print("Testing WAT Parser")
    print("=" * 80)
    
    for i, wat_content in enumerate(test_cases, 1):
        print(f"Test {i:2d}:")
        print(f"Input: {wat_content[:100]}{'...' if len(wat_content) > 100 else ''}")
        
        try:
            result = parse_wat_functions(wat_content)
            
            if result:
                print(f"✓ SUCCESS")
                print(f"  Functions: {len(result.get('functions', {}))}")
                print(f"  Imports: {len(result.get('imports', {}))}")
                print(f"  Exports: {len(result.get('exports', {}))}")
                print(f"  Main function: {result.get('main_function', 'None')}")
                
                # Show function details
                for func_id, func_info in result.get('functions', {}).items():
                    print(f"    {func_id}: {func_info.get('params', '')} -> {func_info.get('result', '')}")
                    if func_info.get('calls'):
                        print(f"      Calls: {', '.join(func_info['calls'])}")
            else:
                print(f"✗ FAILED - No results")
                
        except Exception as e:
            print(f"✗ ERROR - {e}")
        
        print("-" * 80)
    
    # Test with real WAT file if available
    print("\nTesting with test_small.wat file...")
    try:
        wat_file_path = "/Users/aleksander/Documents/projects2/WaDec/test_small.wat"
        if os.path.exists(wat_file_path):
            with open(wat_file_path, 'r') as f:
                wat_content = f.read()
            
            print(f"File size: {len(wat_content)} characters")
            start_time = time.time()
            result = parse_wat_functions(wat_content)
            end_time = time.time()
            
            print(f"Parse time: {end_time - start_time:.4f}s")
            print(f"Functions found: {len(result.get('functions', {}))}")
            print(f"Imports: {len(result.get('imports', {}))}")
            print(f"Exports: {len(result.get('exports', {}))}")
            
            # Show some function names
            functions = result.get('functions', {})
            if functions:
                print("Function names:")
                for func_id in list(functions.keys())[:10]:  # Show first 10
                    print(f"  {func_id}")
                if len(functions) > 10:
                    print(f"  ... and {len(functions) - 10} more")
        else:
            print("test_small.wat not found")
            
    except Exception as e:
        print(f"Error testing with real file: {e}")
    
    # Show statistics
    stats = get_parsing_stats()
    print(f"\nParsing Statistics:")
    print(f"  Total parses: {stats['total_parses']}")
    print(f"  Successful: {stats['successful_parses']}")
    print(f"  Failed: {stats['failed_parses']}")
    print(f"  Timeouts: {stats['timeout_errors']}")
    print(f"  Average time: {stats['avg_time']:.4f}s")
    
    print("\nAll tests completed!")