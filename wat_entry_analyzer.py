#!/usr/bin/env python3
"""
WAT Entry Function Analyzer

Automatyczne wykrywanie funkcji wejściowych w plikach WebAssembly Text (.wat)
na podstawie analizy grafu wywołań i referencji.
"""

import re
import argparse
import networkx as nx
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, Set, Optional
from dataclasses import dataclass


@dataclass
class FunctionInfo:
    """Informacje o funkcji WAT"""
    func_id: int
    func_type: Optional[int] = None
    is_imported: bool = False
    is_exported: bool = False
    export_name: Optional[str] = None
    import_module: Optional[str] = None
    import_name: Optional[str] = None
    params: List[str] = None
    results: List[str] = None

    def __post_init__(self):
        if self.params is None:
            self.params = []
        if self.results is None:
            self.results = []


class CallGraph:
    """Reprezentacja grafu wywołań funkcji WAT"""
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self.functions: Dict[int, FunctionInfo] = {}
        self.types: Dict[int, Dict] = {}
        self.exports: Dict[str, int] = {}
        self.imports: Dict[int, Tuple[str, str]] = {}
        
        # Wzorce parsowania
        self.patterns = {
            'type_definition': re.compile(r'\(type\s+\(;(\d+);\)\s+\(func(\s+\(param\s+([^)]+)\))?(\s+\(result\s+([^)]+)\))?\)\)'),
            'import_func': re.compile(r'\(import\s+"([^"]+)"\s+"([^"]+)"\s+\(func\s+\(;(\d+);\)\s+\(type\s+(\d+)\)\)\)'),
            'func_definition': re.compile(r'\(func\s+\(;(\d+);\)\s+\(type\s+(\d+)\)'),
            'export_func': re.compile(r'\(export\s+"([^"]+)"\s+\(func\s+(\d+)\)\)'),
            'call_direct': re.compile(r'call\s+(\d+)'),
            'call_indirect': re.compile(r'call_indirect\s+\(type\s+(\d+)\)'),
        }
    
    def parse_wat_file(self, wat_path: str) -> None:
        """Parsuje plik WAT i buduje graf wywołań"""
        print(f"DEBUG: Parsowanie pliku: {wat_path}")
        
        print("DEBUG: Czytanie pliku...")
        with open(wat_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"DEBUG: Wczytano {len(content)} znaków")
        
        # Parsuj typy funkcji
        print("DEBUG: Parsowanie typów...")
        self._parse_types(content)
        print(f"DEBUG: Znaleziono {len(self.types)} typów")
        
        # Parsuj importy
        print("DEBUG: Parsowanie importów...")
        self._parse_imports(content)
        print(f"DEBUG: Znaleziono {len(self.imports)} importów")
        
        # Parsuj definicje funkcji
        print("DEBUG: Parsowanie funkcji...")
        self._parse_functions(content)
        print(f"DEBUG: Znaleziono {len(self.functions)} funkcji")
        
        # Parsuj eksporty
        print("DEBUG: Parsowanie eksportów...")
        self._parse_exports(content)
        print(f"DEBUG: Znaleziono {len(self.exports)} eksportów")
        
        # Parsuj wywołania funkcji
        print("DEBUG: Parsowanie wywołań...")
        self._parse_calls(content)
        print(f"DEBUG: Znaleziono {sum(len(calls) for calls in self.calls.values())} wywołań")
        
        # Zbuduj graf
        print("DEBUG: Budowanie grafu...")
        self._build_graph()
        
        print(f"REZULTAT: {len(self.functions)} funkcji, {len(self.exports)} eksportów")
        print(f"REZULTAT: Graf ma {self.graph.number_of_nodes()} węzłów i {self.graph.number_of_edges()} krawędzi")
    
    def _parse_types(self, content: str) -> None:
        """Parsuje definicje typów funkcji"""
        for match in self.patterns['type_definition'].finditer(content):
            type_id = int(match.group(1))
            params = match.group(3).split() if match.group(3) else []
            results = match.group(5).split() if match.group(5) else []
            
            self.types[type_id] = {
                'params': params,
                'results': results
            }
    
    def _parse_imports(self, content: str) -> None:
        """Parsuje importy funkcji"""
        for match in self.patterns['import_func'].finditer(content):
            module_name = match.group(1)
            func_name = match.group(2)
            func_id = int(match.group(3))
            type_id = int(match.group(4))
            
            func_info = FunctionInfo(
                func_id=func_id,
                func_type=type_id,
                is_imported=True,
                import_module=module_name,
                import_name=func_name
            )
            
            # Dodaj informacje o typie
            if type_id in self.types:
                func_info.params = self.types[type_id]['params']
                func_info.results = self.types[type_id]['results']
            
            self.functions[func_id] = func_info
            self.imports[func_id] = (module_name, func_name)
    
    def _parse_functions(self, content: str) -> None:
        """Parsuje definicje funkcji lokalnych"""
        for match in self.patterns['func_definition'].finditer(content):
            func_id = int(match.group(1))
            type_id = int(match.group(2))
            
            func_info = FunctionInfo(
                func_id=func_id,
                func_type=type_id,
                is_imported=False
            )
            
            # Dodaj informacje o typie
            if type_id in self.types:
                func_info.params = self.types[type_id]['params']
                func_info.results = self.types[type_id]['results']
            
            self.functions[func_id] = func_info
    
    def _parse_exports(self, content: str) -> None:
        """Parsuje eksporty funkcji"""
        for match in self.patterns['export_func'].finditer(content):
            export_name = match.group(1)
            func_id = int(match.group(2))
            
            self.exports[export_name] = func_id
            
            if func_id in self.functions:
                self.functions[func_id].is_exported = True
                self.functions[func_id].export_name = export_name
    
    def _parse_calls(self, content: str) -> None:
        """Parsuje wywołania funkcji"""
        self.calls = defaultdict(list)
        
        # Znajdź wszystkie funkcje i ich ciała
        func_bodies = self._extract_function_bodies(content)
        
        for func_id, body in func_bodies.items():
            # Bezpośrednie wywołania
            for match in self.patterns['call_direct'].finditer(body):
                called_func_id = int(match.group(1))
                self.calls[func_id].append(called_func_id)
            
            # Pośrednie wywołania (trudniejsze do przeanalizowania)
            for match in self.patterns['call_indirect'].finditer(body):
                # Dla call_indirect trudno określić dokładną funkcję
                # Dodajemy informację o typie
                type_id = int(match.group(1))
                # Można rozszerzyć analizę w przyszłości
    
    def _extract_function_bodies(self, content: str) -> Dict[int, str]:
        """Wyciąga ciała funkcji z zawartości WAT - uproszczona wersja"""
        func_bodies = {}
        
        # Uproszczona wersja - szukamy tylko wywołań w całym pliku
        # zamiast parsowania ciał funkcji
        print("DEBUG: Szukanie wywołań w całym pliku...")
        
        # Znajdź wszystkie call w pliku i przypisz je do funkcji
        lines = content.split('\n')
        current_func = None
        
        for line in lines:
            # Szukaj definicji funkcji
            func_match = re.search(r'\(func\s+\(;(\d+);\)', line)
            if func_match:
                current_func = int(func_match.group(1))
                func_bodies[current_func] = ""
                continue
            
            # Jeśli jesteśmy w funkcji, zbieraj wywołania
            if current_func is not None:
                if line.strip().startswith('call '):
                    func_bodies[current_func] += line + '\n'
                elif line.strip() == ')':
                    # Koniec funkcji
                    current_func = None
        
        return func_bodies
    
    def _build_graph(self) -> None:
        """Buduje graf NetworkX z zebranych danych"""
        # Dodaj wszystkie funkcje jako węzły
        for func_id, func_info in self.functions.items():
            self.graph.add_node(func_id, **func_info.__dict__)
        
        # Dodaj krawędzie dla wywołań
        for caller_id, called_ids in self.calls.items():
            for called_id in called_ids:
                if called_id in self.functions:
                    self.graph.add_edge(caller_id, called_id)
    
    def analyze_entry_candidates(self) -> List[Tuple[int, float, Dict]]:
        """Analizuje kandydatów na funkcje wejściowe"""
        candidates = []
        
        for func_id in self.functions:
            score, metrics = self._calculate_entry_score(func_id)
            candidates.append((func_id, score, metrics))
        
        # Sortuj według wyniku
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates
    
    def _calculate_entry_score(self, func_id: int) -> Tuple[float, Dict]:
        """Oblicza wynik funkcji jako kandydata na funkcję wejściową"""
        metrics = {}
        
        # 1. Analiza wsteczna - in_degree
        in_degree = self.graph.in_degree(func_id)
        metrics['in_degree'] = in_degree
        
        # 2. Analiza w przód - reachability
        reachable = len(nx.descendants(self.graph, func_id))
        metrics['forward_reachability'] = reachable
        
        # 3. Reverse reachability
        reverse_reachable = len(nx.ancestors(self.graph, func_id))
        metrics['reverse_reachability'] = reverse_reachable
        
        # 4. Centralność
        try:
            betweenness = nx.betweenness_centrality(self.graph)[func_id]
            closeness = nx.closeness_centrality(self.graph)[func_id]
        except:
            betweenness = 0.0
            closeness = 0.0
        
        metrics['betweenness_centrality'] = betweenness
        metrics['closeness_centrality'] = closeness
        
        # 5. Czy eksportowana
        is_exported = self.functions[func_id].is_exported
        metrics['is_exported'] = is_exported
        
        # 6. Czy importowana
        is_imported = self.functions[func_id].is_imported
        metrics['is_imported'] = is_imported
        
        # Oblicz wynik złożony
        score = 0.0
        
        # Wysokie forward reachability = dobry kandydat
        if len(self.functions) > 0:
            score += (reachable / len(self.functions)) * 0.4
        
        # Niskie in_degree = może być punktem wejścia
        if in_degree == 0:
            score += 0.3
        elif in_degree <= 2:
            score += 0.2
        
        # Eksportowane funkcje są lepszymi kandydatami
        if is_exported:
            score += 0.2
        
        # Importowane funkcje raczej nie są punktami wejścia
        if is_imported:
            score -= 0.3
        
        # Centralność
        score += betweenness * 0.1
        
        return score, metrics


def main():
    parser = argparse.ArgumentParser(description='Analizator funkcji wejściowych w plikach WAT')
    parser.add_argument('wat_file', help='Ścieżka do pliku WAT')
    parser.add_argument('--top', type=int, default=10, help='Liczba najlepszych kandydatów do wyświetlenia')
    parser.add_argument('--exported-only', action='store_true', help='Pokaż tylko funkcje eksportowane')
    parser.add_argument('--detailed', action='store_true', help='Pokaż szczegółowe metryki')
    
    args = parser.parse_args()
    
    # Stwórz i przeanalizuj graf
    call_graph = CallGraph()
    call_graph.parse_wat_file(args.wat_file)
    
    # Znajdź kandydatów
    candidates = call_graph.analyze_entry_candidates()
    
    # Filtruj eksportowane jeśli wybrano
    if args.exported_only:
        candidates = [(fid, score, metrics) for fid, score, metrics in candidates 
                     if call_graph.functions[fid].is_exported]
    
    # Wyświetl wyniki
    print("\n" + "="*80)
    print("WAT ENTRY FUNCTION ANALYSIS")
    print("="*80)
    print(f"Plik: {args.wat_file}")
    print(f"Funkcje: {len(call_graph.functions)} (importowane: {len(call_graph.imports)}, eksportowane: {len(call_graph.exports)})")
    print(f"Eksporty: {', '.join(call_graph.exports.keys())}")
    print("\nTop kandydaci na funkcje wejściowe:")
    print("-" * 80)
    
    for i, (func_id, score, metrics) in enumerate(candidates[:args.top]):
        func_info = call_graph.functions[func_id]
        
        print(f"\n{i+1}. Funkcja {func_id} (wynik: {score:.3f})")
        
        if func_info.is_exported:
            print(f"   └─ Eksportowana jako: '{func_info.export_name}'")
        
        if func_info.is_imported:
            print(f"   └─ Importowana z: {func_info.import_module}.{func_info.import_name}")
        
        print(f"   └─ Typ: {func_info.func_type}")
        
        if func_info.params:
            print(f"   └─ Parametry: {' '.join(func_info.params)}")
        
        if func_info.results:
            print(f"   └─ Zwraca: {' '.join(func_info.results)}")
        
        if args.detailed:
            print(f"   └─ Osiągalność w przód: {metrics['forward_reachability']} funkcji")
            print(f"   └─ Osiągalność wsteczna: {metrics['reverse_reachability']} funkcji")
            print(f"   └─ Liczba wywołań: {metrics['in_degree']}")
            print(f"   └─ Centralność pośrednia: {metrics['betweenness_centrality']:.3f}")
            print(f"   └─ Centralność bliskości: {metrics['closeness_centrality']:.3f}")
    
    print("\n" + "="*80)
    print("REKOMENDACJE:")
    
    # Znajdź najlepszego kandydata
    if candidates:
        best_candidate = candidates[0]
        best_func_id = best_candidate[0]
        best_func_info = call_graph.functions[best_func_id]
        
        print(f"✓ Najlepszy kandydat: Funkcja {best_func_id}")
        
        if best_func_info.is_exported:
            print(f"✓ Użyj: --invoke {best_func_info.export_name}")
        else:
            print(f"✓ Użyj: --invoke {best_func_id}")
        
        # Alternatywne kandydaci
        exported_candidates = [c for c in candidates[:5] if call_graph.functions[c[0]].is_exported]
        if len(exported_candidates) > 1:
            print("\n✓ Alternatywne opcje:")
            for func_id, score, _ in exported_candidates[1:4]:
                func_info = call_graph.functions[func_id]
                print(f"  - {func_info.export_name} (wynik: {score:.3f})")


if __name__ == '__main__':
    main()