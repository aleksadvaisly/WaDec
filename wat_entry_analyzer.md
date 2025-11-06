# WAT Entry Function Analyzer

## Cel
Automatyczne wykrywanie funkcji wejściowych w plikach WebAssembly Text (.wat) na podstawie analizy grafu wywołań i referencji.

## Koncepcja
Funkcja wejściowa to prawdopodobnie funkcja która:
1. **Prowadzi do największej liczby wywołań** (analiza wsteczna powiązań)
2. **Ma najszersze pokrycie unikatowych wywołań** (forward reachability)
3. **Ma wysoką centralność** w grafie wywołań

## Kluczowe Metryki

### 1. Analiza wsteczna (Backward Analysis)
- **In-degree**: ile funkcji wywołuje daną funkcję
- **Reverse reachability**: ile unikalnych funkcji może dotrzeć do tej funkcji
- Funkcje z niskim in-degree ale wysokim reverse reachability to kandydaci

### 2. Analiza w przód (Forward Analysis)
- **Out-degree**: ile funkcji wywołuje dana funkcja
- **Forward reachability**: ile unikalnych funkcji można osiągnąć z danej funkcji
- **Depth of call chain**: najdłuższa ścieżka wywołań

### 3. Analiza centralności
- **Betweenness centrality**: funkcje będące "mostami" w grafie
- **Closeness centrality**: funkcje "blisko" wszystkich innych
- **PageRank**: ważność w grafie wywołań

## Implementacja w Pythonie

### Struktura danych
```python
class CallGraph:
    def __init__(self):
        self.nodes = {}  # funkcje
        self.edges = []  # wywołania
        self.exports = []  # funkcje eksportowane
        self.imports = []  # funkcje importowane
```

### Algorytm
1. **Parsowanie WAT** - wyciągnięcie funkcji i wywołań
2. **Budowanie grafu** - NetworkX directed graph
3. **Analiza metryk** - obliczenie wszystkich wskaźników
4. **Ranking kandydatów** - złożona funkcja scoring
5. **Prezentacja wyników** - ranking z uzasadnieniem

### Parsowanie WAT
- Regex patterns dla:
  - `(func $name ...)` - definicje funkcji
  - `call $name` - wywołania funkcji
  - `(export "name" (func $name))` - eksporty
  - `(import ...)` - importy

### Biblioteki
- `networkx` - analiza grafów
- `re` - parsowanie WAT
- `collections` - struktury danych
- `argparse` - CLI interface

## Przykład użycia
```bash
python wat_entry_analyzer.py yoga.wat --top 5 --metrics all
```

## Wyniki
```
=== WAT Entry Function Analysis ===
File: yoga.wat
Functions: 248 total, 29 imported, 219 implemented

Top Entry Function Candidates:
1. Function J (score: 0.95)
   - Forward reachability: 156 functions (71%)
   - Reverse reachability: 12 functions
   - Betweenness centrality: 0.23
   - Exported: Yes
   
2. Function F (score: 0.87)
   - Forward reachability: 134 functions (61%)
   - Reverse reachability: 8 functions
   - Betweenness centrality: 0.19
   - Exported: Yes
```

## Zaawansowane funkcje
- **Clustering analysis** - identyfikacja grup funkcji
- **Critical path analysis** - najważniejsze ścieżki wywołań
- **Export correlation** - korelacja z funkcjami eksportowanymi
- **Call frequency** - częstość wywołań (jeśli dostępne)

## Validacja
- Porównanie z znanymi punktami wejścia
- Analiza funkcji eksportowanych vs wykrytych
- Testy na różnych typach WAT (biblioteki, aplikacje, gry)