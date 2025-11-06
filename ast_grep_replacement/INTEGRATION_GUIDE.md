# AST-Grep Replacement Integration Guide

## Cel projektu

Projekt `ast_grep_replacement` został stworzony aby zastąpić problematyczną bibliotekę tree-sitter w projekcie WaDec na macOS. Biblioteka tree-sitter wymaga pliku `my-languages.so` (ELF 64-bit LSB shared object, x86-64), który nie jest kompatybilny z architekturą macOS.

## Problem z tree-sitter

1. **Niekompatybilność pliku .so**: Plik `my-languages.so` jest kompilowany dla Linux x86-64 i nie działa na macOS
2. **Brak natywnej kompilacji**: Brak dostępu do kodu źródłowego lub instrukcji kompilacji dla macOS
3. **Zależność systemowa**: tree-sitter wymaga specyficznych bibliotek systemowych

## Rozwiązanie: AST-Grep Replacement

### Komponenty rozwiązania

1. **C Validator** (`c_validator.py`) - Zamiennik dla funkcji `is_error`
2. **C Formatter** (`c_formatter.py`) - Zamiennik dla `formatting.py`  
3. **WAT Parser** (`wat_parser.py`) - Parser dla plików WebAssembly Text

### Wymagania systemowe

- macOS (testowane na Darwin 23.5.0)
- Python 3.8+
- ast-grep (instalacja: `brew install ast-grep`)
- gcc (dostępne przez Xcode Command Line Tools)

## Instalacja

### 1. Instalacja ast-grep

```bash
brew install ast-grep
```

### 2. Instalacja pakietów Python

```bash
cd ast_grep_replacement
pip install -r requirements.txt
```

### 3. Weryfikacja instalacji

```bash
# Sprawdź ast-grep
which ast-grep
ast-grep --version

# Sprawdź gcc
which gcc
gcc --version
```

## Integracja z WaDec

### Pliki do zastąpienia

1. **Scripts/Metrics/Codebleu/formatting.py**
   - Zastąp importem: `from ast_grep_replacement.src.c_formatter import format_c_code as formated_c`

2. **Scripts/Utils/WatModuleParcer.py**
   - Zastąp części wykorzystujące tree-sitter przez `wat_parser.py`

3. **Funkcja is_error** (tam gdzie występuje)
   - Zastąp przez: `from ast_grep_replacement.src.c_validator import validate_c_syntax`

### Przykład integracji

#### Przed (tree-sitter):
```python
from tree_sitter import Language, Parser
from formatting import formated_c

C_LANGUAGE = Language('./so/my-languages.so', 'c')
parser = Parser()
parser.set_language(C_LANGUAGE)

def is_error(code):
    tree = parser.parse(bytes(code, "utf8"))
    return tree.root_node.has_error
```

#### Po (ast-grep):
```python
from ast_grep_replacement.src.c_validator import validate_c_syntax
from ast_grep_replacement.src.c_formatter import format_c_code

def is_error(code):
    return not validate_c_syntax(code)

def formated_c(code):
    return format_c_code(code)
```

## Wydajność

### Wyniki benchmarku

- **C Validation**: 0.027s/operację (SLOW - przez użycie gcc)
- **C Formatting**: 0.007s/operację (MODERATE)
- **WAT Parsing**: 0.0001s/operację (FAST)

### Duże pliki

- Plik C (138KB): walidacja 0.054s, formatowanie 0.033s
- Plik WAT (113KB, 1000 funkcji): parsowanie 0.003s

### Porównanie z tree-sitter

**Zalety ast-grep:**
- ✅ Działa natywnie na macOS
- ✅ Nie wymaga kompilacji bibliotek
- ✅ Łatwa instalacja przez Homebrew
- ✅ Bardzo szybkie parsowanie WAT
- ✅ Regularnie aktualizowane

**Wady:**
- ⚠️ Wolniejsza walidacja C (przez gcc)
- ⚠️ Wymaga dostępu do gcc
- ⚠️ Nie ma wszystkich funkcji tree-sitter

## Testowanie

### Uruchomienie testów

```bash
# Wszystkie testy
python -m tests.test_c_validator
python -m tests.test_c_formatter  
python -m tests.test_wat_parser

# Benchmark wydajności
python performance_comparison.py
```

### Wyniki testów

- **C Validator**: 
  - Valid samples: ✅ PASS (4/4)
  - Invalid samples: ✅ PASS (3/3) 
  - Edge cases: ✅ PASS
  - Performance: ✅ PASS

- **C Formatter**:
  - Comment removal: ✅ PASS
  - Variable simplification: ✅ PASS
  - File formatting: ✅ PASS
  - Performance: ✅ PASS

- **WAT Parser**:
  - Simple samples: ✅ PASS (3/3)
  - Function extraction: ✅ PASS
  - Import/export parsing: ✅ PASS
  - Call graph construction: ✅ PASS
  - Performance: ✅ PASS

## Konfiguracja produkcyjna

### 1. Optymalizacja wydajności

```python
# Zwiększ timeout dla dużych plików
from ast_grep_replacement.src.c_validator import CValidator

validator = CValidator(timeout_seconds=1.0)  # Domyślnie 0.2s
```

### 2. Logging

```python
from loguru import logger

# Wyłącz debug logi w produkcji
logger.remove()
logger.add(sys.stderr, level="WARNING")
```

### 3. Obsługa błędów

```python
try:
    result = validate_c_syntax(code)
except Exception as e:
    logger.error(f"Validation error: {e}")
    # Fallback behavior
    result = False
```

## Rozwiązywanie problemów

### 1. ast-grep nie jest zainstalowany

```bash
# macOS
brew install ast-grep

# Linux
curl -sSL https://github.com/ast-grep/ast-grep/releases/latest/download/sg-x86_64-unknown-linux-gnu.tar.gz | tar -xz
```

### 2. gcc nie jest dostępny

```bash
# macOS
xcode-select --install

# Sprawdź
which gcc
```

### 3. Wolna walidacja C

Problem: gcc może być wolny dla dużych plików.

Rozwiązanie:
- Zwiększ timeout
- Użyj cache dla często sprawdzanych fragmentów
- Rozważ pre-walidację tylko małych fragmentów

### 4. Problemy z WAT parsing

Problem: Nie wszystkie funkcje są wykrywane.

Rozwiązanie:
- Sprawdź czy WAT ma poprawną składnię
- Dostosuj regex patterns w `wat_parser.py`
- Użyj debug mode dla szczegółów

## Backup plan

Jeśli ast-grep rozwiązanie nie działa:

1. **Docker**: Uruchom tree-sitter w kontenerze Linux
2. **VM**: Użyj Linux VM dla tree-sitter części
3. **Kompilacja**: Spróbuj skompilować tree-sitter natywnie na macOS
4. **Alternatywy**: Rozważ inne parsery (antlr4, ply)

## Wsparcie

W przypadku problemów:

1. Sprawdź logi w `tests/output/`
2. Uruchom testy diagnostyczne
3. Sprawdź compatibility z nowymi wersjami ast-grep
4. Skontaktuj się z zespołem rozwoju

## Changelog

- **v1.0.0** (2025-07-04): Pierwsza wersja zastępująca tree-sitter
  - C Validator z gcc backend
  - C Formatter z regex patterns
  - WAT Parser z regex patterns
  - Kompletne testy jednostkowe
  - Benchmark wydajności