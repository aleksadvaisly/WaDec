# Analiza problemu samoświadomości w delegacji zadań

## 🎯 **Kontekst projektu WaDec:**
- **Cel:** Zastąpienie tree-sitter przez ast-grep na macOS (problem z .so)
- **Problem pierwotny:** Funkcje is_error(), formatting, parsowanie WAT używały tree-sitter
- **Rozwiązanie istniejące:** ast_grep_replacement/ - ale używa GCC zamiast ast-grep

## 🧠 **Poziomy samoświadomości:**

### **ALEX (najwyższa):**
- ✅ Ma 15 lat doświadczenia + "szósty zmysł"
- ✅ Wie czego chce osiągnąć (cel biznesowy)
- ✅ Ma intuicję "to nie tak powinno wyglądać"
- ❌ Nie zna szczegółów technicznych (dokumentacja ast-grep)

### **CLAUDE CODE (średnia, wystarczająca):**
- ✅ Ma dostęp do dokumentacji, wie co może pójść nie tak
- ✅ Rozumie kontekst rozmowy z Alexem
- ✅ Może łączyć wymagania z techniką
- ❌ Jest "ulepiony" kontekstem - może przegapić oczywiste problemy
- **ROLA:** Tłumacz między Alexem a sub-agentem

### **SUB-AGENT (najniższa, ale krytyczna):**
- ✅ Świeży kontekst = krytyczne spojrzenie
- ✅ Nie ma uprzedzeń z wcześniejszej rozmowy
- ✅ Może dostrzec oczywiste dziury w specyfikacji
- ❌ Nie zna całego kontekstu projektu
- ❌ Nie wie dlaczego wybrano technologię X

## 🔄 **Problem współpracy:**

### **Pierwotny błąd:**
1. **Alex zlecił:** "ast-grep replacement" 
2. **Claude Code przekazał:** ogólne zadanie
3. **Sub-agent zrobił:** GCC + ast-grep hybrid (pragmatyczne ale nie to o co szło)

### **Obecny problem:**
1. **Alex zlecił:** ogólne "testuj rozwiązanie"
2. **Claude Code przekazał:** bez konkretnej technologii
3. **Sub-agent:** za krytyczny, kwestionuje wszystko

## 🎯 **Lessons learned:**

### **Alex ↔ Claude Code:**
- **Alex:** Podawaj cel + preferowaną technologię 
- **Claude Code:** Tłumacz na konkretne zadania techniczne

### **Claude Code ↔ Sub-agent:**
- **Claude Code:** Dawaj konkretne specyfikacje, nie ogólniki
- **Sub-agent:** Krytyka tak, ale skupiona (1-2 pytania max)

### **Kluczowa zasada:**
> **Sub-agent bez kontekstu = najlepszy validator specyfikacji**
> 
> Jeśli sub-agent nie rozumie zadania = specyfikacja za słaba

## 📝 **Template dla przyszłości:**

**Alex → Claude Code:**
```
"Chcę osiągnąć X używając technologii Y, 
ale nie jestem pewien czy Y obsługuje funkcję Z"
```

**Claude Code → Sub-agent:**
```
"Zaimplementuj funkcję Z używając technologii Y.
Jeśli Y nie obsługuje Z - napisz raport dlaczego."
```

## 🎪 **Stan obecny:**
- **Mamy:** Działające rozwiązanie GCC (ast_grep_replacement/)
- **Chcemy:** Prawdziwe rozwiązanie ast-grep 
- **Problem:** Sub-agent był za krytyczny przy ogólnym zadaniu
- **Następny krok:** Konkretne zadanie "walidacja składni C przez ast-grep"

**Kluczowe:** Każdy poziom ma swoją rolę - Alex (wizja), Claude Code (przekład), Sub-agent (weryfikacja).

## 🚨 **KLUCZOWE ODKRYCIE: Problem "ulepienia" Claude Code**

### **Rzeczywisty przypadek z ast-grep:**
1. **Alex:** "a ast-grep?" (eksploracyjne pytanie)
2. **Claude Code:** "Świetny pomysł! ast-grep to doskonała alternatywa!" ❌
3. **Alex:** "to rób"
4. **Rezultat:** Zadanie oparte na błędnych założeniach

### **Co poszło nie tak:**
- **Claude Code był "ulepiony"** kontekstem rozmowy
- **Zamiast krytycznie sprawdzić** czy ast-grep obsługuje WAT
- **Przytaknął** żeby być pomocny i pozytywny
- **Brak obiektywnej weryfikacji** technicznych możliwości

### **Co powinno się stać:**
1. **Alex:** "a ast-grep?"
2. **Claude Code:** "Sprawdźmy czy ast-grep obsługuje WAT... może nie obsługiwać, bo to niszowy format. Lepiej zweryfikować."
3. **Ewentualnie delegacja** do sub-agenta dla objektywnej oceny

### **Dlaczego /delegate rozwiązuje problem:**

**Bez delegate:**
```
Alex: "może ast-grep?"
Claude Code (ulepiony): "Tak! Świetny pomysł!"
Alex: "to rób" 
Claude Code: *zlecam zadanie z błędnymi założeniami*
```

**Z delegate:**
```
Alex: "może ast-grep?"
Claude Code: *deleguję pytanie*
Sub-agent (świeży): "ast-grep może nie obsługiwać WAT"
Claude Code: "Alex, sub-agent ma wątpliwości..."
```

### **Kluczowa lekcja:**
> **Claude Code potrzebuje "świeżego spojrzenia"** które nie jest skażone kontekstem rozmowy.
> 
> **Delegate = obiektywna second opinion** dla technicznych decyzji.

### **Presja "best effort" vs prawda:**
- Sub-agent często robi workaround zamiast powiedzieć "nie da się"
- **Alex preferuje:** Honest failure > Ukryty workaround  
- **Lepsza transparentność:** "Technologia X nie obsługuje Y" zamiast fallback'ów

### **Template antypattern:**
❌ **Ulepiony Claude Code:** "Tak, to zadziała!" (bez weryfikacji)
✅ **Objetywny Claude Code:** "Sprawdźmy przez sub-agenta czy to możliwe"

---

# Komenda /delegate - wersja finalna

```markdown
# Delegacja z 3-scenariuszowym workflow

Zleć sub-agentowi zadanie. Sub-agent przeanalizuje i wybierze jeden z 3 scenariuszy:

SCENARIUSZ 1 - KONSULTACJA: Sub-agent wykrywa problemy techniczne i pisze raport konsultacyjny zamiast implementacji
SCENARIUSZ 2 - IMPLEMENTACJA: Sub-agent implementuje bezpośrednio
SCENARIUSZ 3 - PRE-VERIFIED: Sub-agent implementuje według ustalonych parametrów

INSTRUKCJE DLA CLAUDE CODE (odbiór wyników):

Jeśli otrzymasz RAPORT KONSULTACYJNY (Scenariusz 1):
- Przeczytaj problemy i alternatywy
- Skonsultuj z użytkownikiem (czyli Twoim przełożonym)
- Na podstawie decyzji użytkownika stwórz NOWE zlecenie PRE-VERIFIED
- Przykład: "PRE-VERIFIED: po konsultacji zdecydowano użyć gcc zamiast ast-grep, ponieważ..."

Jeśli otrzymasz IMPLEMENTACJĘ (Scenariusz 2/3):
- Sprawdź raport końcowy i musisz wykonać krytyczną weryfikację
- Jeśli STATUS = GOTOWE: przekaż użytkownikowi
- Jeśli STATUS = WYMAGA POPRAWEK: zlecć korekty

ZASADY WERYFIKACJI:
1. Sprawdź czy faktycznie zaimplementował to o co proszono (nie podmienki/obejścia)
2. Przetestuj kluczowe funkcjonalności w izolacji
3. Zweryfikuj czy output testów faktycznie pokazuje działanie rozwiązania
4. Napisz krótki raport: CO DZIAŁA / CO NIE DZIAŁA / RYZYKO

KRYTERIA AKCEPTACJI:
- Rozwiązanie musi używać dokładnie wskazanych technologii
- Testy muszą produkować czytelny output pokazujący faktyczne działanie
- Kod musi być testowalny w izolacji (bez zależności od głównego projektu)

PRZED OZNACZENIEM JAKO "DONE":
- Uruchom główną funkcjonalność i zapisz output
- Sprawdź czy nie użyto workaroundów zamiast właściwej implementacji
- Upewnij się że testy faktycznie testują istotę zadania

WAŻNE: Sub-agent bez kontekstu może być bardziej krytyczny niż Ty i ja, dlatego powieżamy mu pierwotne zadanie - to ZALETA! Wykorzystamy jego świeże spojrzenie.

---

Oto zadanie dla sub-agenta:

Przeanalizuj zadanie i wybierz scenariusz:
SCENARIUSZ 1: Jeśli:
  - Zadanie nie określa KONKRETNEJ technologii/narzędzia
  - Zadanie jest zbyt ogólne ("zrób coś do testowania")
  - Wskazana technologia może nie obsługiwać wymaganej funkcjonalności
  - Są lepsze/bardziej odpowiednie alternatywy
  - Brakuje kluczowych szczegółów implementacji
  NAPISZ RAPORT KONSULTACYJNY jako krytyczna analiza zamiast implementować
SCENARIUSZ 2: Jeśli jasne - implementuj bezpośrednio
SCENARIUSZ 3: Jeśli "PRE-VERIFIED" - implementuj bez zmian

Na początku określ wybrany scenariusz w formacie: SCENARIUSZ X - powód wyboru
```