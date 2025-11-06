"""
AST-Grep Replacement Package for WaDec Project

A replacement for tree-sitter functionality using ast-grep tool.
Provides C syntax validation, formatting, and WAT parsing capabilities.

Author: Alex
Date: 2025-07-04
"""

from .c_validator import validate_c_syntax
from .c_formatter import format_c_code
from .wat_parser import parse_wat_functions

__version__ = "1.0.0"
__all__ = ["validate_c_syntax", "format_c_code", "parse_wat_functions"]