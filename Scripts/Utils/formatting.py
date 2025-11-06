import re, os, sys
from timeout_decorator import timeout, TimeoutError
# Wyłączamy tree-sitter tymczasowo dla macOS
# from tree_sitter import Language, Parser, Node
# C_LANGUAGE = Language(f'{os.getcwd()}/Metrics/Codebleu/so/my-languages.so', 'c')
# parser = Parser()
# parser.set_language(C_LANGUAGE)
commentlines_pat = re.compile(r'/\*.*?\*/', flags=re.DOTALL)
commentline_pat = re.compile(r'\s*//.*')
blankline_pat = re.compile(r'\n\s*\n')
init_pat = re.compile(r'\b(\w+)\s+([\w_]+);\s+\2\s*=\s*(.+?);')
local_pat = re.compile(r'\b(local\_\d+)\b')
const_pat = re.compile(r'\bconst\s+')
@timeout(0.2)
def convert_initialization(code):
    # Wyłączamy funkcję tree-sitter tymczasowo
    return code
def formated_c(code):
    code = commentline_pat.sub('\n',code)
    code = commentlines_pat.sub('\n',code)
    code = blankline_pat.sub('\n\n',code)
    code = const_pat.sub('',code)
    code = convert_initialization(code)
    code = blankline_pat.sub('\n\n',code)
    return code.strip()