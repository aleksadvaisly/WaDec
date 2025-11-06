"""
AST New Solution - Replacement for tree-sitter using ast-grep
==============================================================

Kompletne rozwiązanie zastępujące tree-sitter w projekcie WaDec.
Używa ast-grep jako głównej technologii do walidacji składni C, formatowania kodu oraz parsowania WAT.

Moduły:
- c_validator: Walidacja składni C (zamiennik is_error)
- c_formatter: Formatowanie kodu C (zamiennik formatting.py)
- wat_parser: Parser plików WAT (podstawowe funkcje)

Dokumentacja: https://ast-grep.github.io/
"""

from .c_validator import validate_c_syntax
from .c_formatter import format_c_code
from .wat_parser import parse_wat_file

__version__ = "1.0.0"
__all__ = ["validate_c_syntax", "format_c_code", "parse_wat_file"]