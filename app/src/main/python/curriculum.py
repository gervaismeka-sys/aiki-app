from dataclasses import dataclass

@dataclass(frozen=True)
class Task:
    id: str
    kc: str
    prompt: str
    answer: str
    hint: str
    solution: str
    options: tuple = ()
TOPICS = {'fractions': ('Bruchrechnung', ['bruch_01', 'bruch_02', 'bruch_03', 'bruch_04', 'bruch_05', 'bruch_06']), 'linear': ('Lineare Gleichungen', ['lin_01', 'lin_02', 'lin_03']), 'quadratic': ('Quadratische Funktionen', ['quad_01', 'quad_02', 'quad_03']), 'analysis': ('Analysis – Einstieg', ['ana_01', 'ana_02', 'ana_03'])}
EXTRA = [('lin_01', 'Terme vereinfachen'), ('lin_02', 'Äquivalenzumformungen'), ('lin_03', 'Lineare Gleichungen lösen'), ('quad_01', 'Funktionswerte berechnen'), ('quad_02', 'Nullstellen aus Faktoren'), ('quad_03', 'Scheitelpunktform verstehen'), ('ana_01', 'Grenzwert einfacher Folgen'), ('ana_02', 'Potenzregel anwenden'), ('ana_03', 'Ableitung als Steigung verstehen')]
T = []

def add(k, p, a, h, s, opts=()):
    T.append(Task(f'{k}_{sum((t.kc == k for t in T)) + 1}', k, p, a, h, s, tuple(opts)))
add('bruch_01', 'Welcher Bruch ist größer: 1/3 oder 1/5?', '1/3', 'Stell dir gleich große Pizzen mit unterschiedlich vielen Stücken vor.', 'Bei gleichem Zähler ist der Bruch mit kleinerem positivem Nenner größer.', ('1/3', '1/5', 'gleich groß'))
add('bruch_01', 'Welcher Bruch ist gleich groß wie 1/2?', '2/4', 'Zähler und Nenner müssen sich im gleichen Verhältnis ändern.', '2/4 = 1/2.', ('2/4', '1/4', '3/4'))
add('bruch_02', 'Berechne: 2/7 + 3/7', '5/7', 'Die Stückgröße bleibt gleich.', '(2+3)/7 = 5/7.')
add('bruch_02', 'Berechne: 1/8 + 5/8', '3/4', 'Addiere die Zähler, kürze danach.', '6/8 = 3/4.')
add('bruch_03', 'Was ist der kleinste gemeinsame Nenner von 1/6 und 1/4?', '12', 'Suche ein gemeinsames Vielfaches von 6 und 4.', '12 ist das kleinste gemeinsame Vielfache.')
add('bruch_03', 'Kleinster gemeinsamer Nenner von 1/9 und 1/6?', '18', 'Schreibe die ersten Vielfachen beider Zahlen auf.', '9,18 und 6,12,18: das erste gemeinsame ist 18.')
add('bruch_04', 'Erweitere 2/3 auf Nenner 12. Welcher Zähler entsteht?', '8', 'Mit welcher Zahl wird 3 zu 12?', '3·4=12, also 2·4=8.')
add('bruch_04', 'Erweitere 3/5 auf Nenner 20. Welcher Zähler entsteht?', '12', 'Multipliziere Zähler und Nenner mit derselben Zahl.', '3·4=12 und 5·4=20.')
add('bruch_05', 'Berechne: 1/3 + 1/6', '1/2', 'Bringe beide Brüche auf Nenner 6.', '2/6 + 1/6 = 3/6 = 1/2.')
add('bruch_05', 'Berechne: 3/4 + 1/6', '11/12', 'Gemeinsamer Nenner: 12.', '9/12 + 2/12 = 11/12.')
add('bruch_06', 'Warum braucht man beim Addieren verschiedener Brüche einen gemeinsamen Nenner?', 'Gleich große Teile werden addiert.', 'Denke an unterschiedliche Stückgrößen.', 'Ein gemeinsamer Nenner macht die Teilgrößen vergleichbar.', ('Gleich große Teile werden addiert.', 'Man addiert immer auch die Nenner.', 'Damit der Bruch größer wird.'))
add('bruch_06', 'Welche Begründung erklärt, warum 1/2 + 1/3 = 5/6?', '3/6 + 2/6 zählt gleich große Sechstel.', 'Erweitere beide Brüche auf Sechstel.', 'Die Zähler zählen dieselbe Teilgröße.', ('3/6 + 2/6 zählt gleich große Sechstel.', '1+1 und 2+3 ergibt 2/5.', 'Der größere Nenner gewinnt.'))
add('lin_01', 'Vereinfache 3x + 2x. Welcher Koeffizient steht vor x?', '5', 'Fasse gleichartige Terme zusammen.', '3x + 2x = 5x.')
add('lin_01', 'Vereinfache 7a − 4a. Welcher Koeffizient bleibt?', '3', 'Ziehe die Koeffizienten ab.', '7a − 4a = 3a.')
add('lin_02', 'Welche Operation löst x + 7 = 12 nach x auf?', 'Auf beiden Seiten 7 abziehen.', 'Eine Gleichung ist wie eine Waage.', 'Auf beiden Seiten dieselbe Zahl subtrahieren.', ('Auf beiden Seiten 7 abziehen.', 'Nur links 7 abziehen.', 'Beide Seiten mit 7 multiplizieren.'))
add('lin_02', 'Welche Operation löst 4x = 20 nach x auf?', 'Beide Seiten durch 4 teilen.', 'Was macht die Multiplikation rückgängig?', 'Die Division beider Seiten durch 4 ergibt x=5.', ('Beide Seiten durch 4 teilen.', 'Nur rechts durch 4 teilen.', 'Beide Seiten um 4 verringern.'))
add('lin_03', 'Löse 3x + 5 = 20. Gib x an.', '5', 'Erst 5 abziehen, dann durch 3 teilen.', '3x=15, x=5.')
add('lin_03', 'Löse 2(x − 3) = 14. Gib x an.', '10', 'Teile zunächst durch 2.', 'x−3=7, x=10.')
add('quad_01', 'f(x)=x²−4x+3. Berechne f(0).', '3', 'Setze 0 für jedes x ein.', '0²−4·0+3=3.')
add('quad_01', 'f(x)=x²−4x+3. Berechne f(2).', '-1', 'Setze 2 ein und beachte die Reihenfolge.', '4−8+3=−1.')
add('quad_02', 'f(x)=(x−2)(x+3). Gib die positive Nullstelle an.', '2', 'Ein Produkt wird null, wenn ein Faktor null ist.', 'x−2=0 ⇒ x=2.')
add('quad_02', 'f(x)=(x+4)(x−1). Gib die negative Nullstelle an.', '-4', 'Setze x+4 gleich null.', 'x+4=0 ⇒ x=−4.')
add('quad_03', 'f(x)=(x−3)²+2. Welchen x-Wert hat der Scheitel?', '3', 'Das Quadrat ist am kleinsten, wenn es null ist.', 'x−3=0, also x=3; S=(3|2).')
add('quad_03', 'f(x)=(x+1)²−5. Welchen y-Wert hat der Scheitel?', '-5', 'Der quadratische Term wird am Scheitel null.', 'S=(−1|−5).')
add('ana_01', 'Welchen Grenzwert hat 1/n für n → ∞?', '0', 'Der Nenner wächst unbegrenzt.', 'Zu jedem ε>0 liegt 1/n für ausreichend großes n unter ε.')
add('ana_01', 'Welchen Grenzwert hat (2n+1)/n für n → ∞?', '2', 'Teile beide Summanden des Zählers durch n.', '2+1/n → 2.')
add('ana_02', 'f(x)=x³. Berechne f′(2).', '12', 'f′(x)=3x².', '3·2²=12.')
add('ana_02', 'f(x)=4x². Berechne f′(3).', '24', 'Die Potenzregel ergibt 8x.', '8·3=24.')
add('ana_03', 'Was beschreibt f′(a) geometrisch?', 'Die Steigung der Tangente bei x=a.', 'Denke an die lokale Änderungsrate.', 'Die Ableitung ist die Tangentensteigung, sofern sie existiert.', ('Die Steigung der Tangente bei x=a.', 'Den Funktionswert f(a).', 'Die Fläche unter dem Graphen.'))
add('ana_03', 'f′(2)=0. Welche Aussage gilt sicher?', 'Die Tangente ist waagerecht.', 'Eine horizontale Tangente allein beweist kein Extremum.', 'Steigung 0 bedeutet waagerechte Tangente, nicht zwingend Extremum.', ('Die Tangente ist waagerecht.', 'f(2) ist immer null.', 'Es liegt zwingend ein Minimum vor.'))
TASKS = {t.id: t for t in T}
add('bruch_01', 'Welcher Bruch ist größer: 3/8 oder 3/5?', '3/5', 'Vergleiche bei gleichem Zähler die Stückgrößen.', 'Drei Fünftel sind mehr als drei Achtel.', ('3/8', '3/5', 'gleich groß'))
add('bruch_01', 'Welcher Bruch entspricht 4/6?', '2/3', 'Kürze Zähler und Nenner durch 2.', '4/6 = 2/3.', ('2/3', '3/2', '1/3'))
add('bruch_02', 'Berechne: 3/10 + 4/10', '7/10', 'Behalte den Nenner.', '(3+4)/10=7/10.')
add('bruch_02', 'Berechne: 2/9 + 4/9', '2/3', 'Addiere die Zähler und kürze.', '6/9=2/3.')
add('bruch_03', 'Kleinster gemeinsamer Nenner von 1/8 und 1/6?', '24', 'Suche das kleinste gemeinsame Vielfache.', 'kgV(8,6)=24.')
add('bruch_03', 'Kleinster gemeinsamer Nenner von 1/10 und 1/15?', '30', '30 ist durch 10 und 15 teilbar.', 'kgV(10,15)=30.')
add('bruch_04', 'Erweitere 4/7 auf Nenner 21. Welcher Zähler entsteht?', '12', 'Der Faktor ist 3.', '4·3=12.')
add('bruch_04', 'Erweitere 5/6 auf Nenner 24. Welcher Zähler entsteht?', '20', 'Der Faktor ist 4.', '5·4=20.')
add('bruch_05', 'Berechne: 2/5 + 1/4', '13/20', 'Erweitere auf Zwanzigstel.', '8/20+5/20=13/20.')
add('bruch_05', 'Berechne: 5/6 + 1/8', '23/24', 'Nutze Nenner 24.', '20/24+3/24=23/24.')
add('bruch_06', 'Welche Erklärung zu 1/4 + 1/2 = 3/4 ist korrekt?', 'Ein Halb entspricht zwei Vierteln.', 'Bringe beide Brüche auf Viertel.', '1/4 + 2/4 = 3/4.', ('Ein Halb entspricht zwei Vierteln.', 'Die Nenner werden addiert.', 'Ein Viertel entspricht zwei Halben.'))
add('bruch_06', 'Warum ist 2/3 + 1/3 nicht 3/6?', 'Der Nenner gibt die unveränderte Teilgröße an.', 'Wir zählen Drittel.', 'Drei Drittel ergeben ein Ganzes.', ('Der Nenner gibt die unveränderte Teilgröße an.', 'Die Zähler müssen multipliziert werden.', 'Brüche können nicht größer als 1/2 sein.'))
add('lin_01', 'Welcher Koeffizient entsteht aus 9x − 12x?', '-3', 'Berechne 9−12.', '9x−12x=−3x.')
add('lin_01', 'Vereinfache 2a + 5a − a. Welcher Koeffizient entsteht?', '6', 'Auch −a hat einen Koeffizienten: −1.', '2+5−1=6.')
add('lin_02', 'Wie löst man x − 9 = 2 nach x auf?', 'Beide Seiten um 9 erhöhen.', 'Nutze die Gegenoperation.', 'x−9+9=2+9.', ('Beide Seiten um 9 erhöhen.', 'Beide Seiten um 9 verringern.', 'Nur links 9 addieren.'))
add('lin_02', 'Wie löst man x/3 = 7 nach x auf?', 'Beide Seiten mit 3 multiplizieren.', 'Kehre die Division um.', '3·x/3=3·7.', ('Beide Seiten mit 3 multiplizieren.', 'Beide Seiten durch 3 teilen.', 'Nur links mit 3 multiplizieren.'))
add('lin_03', 'Löse 5x − 7 = 13. Gib x an.', '4', 'Addiere 7, dann teile durch 5.', '5x=20, x=4.')
add('lin_03', 'Löse 4(x+2)=3x+11. Gib x an.', '3', 'Multipliziere aus und fasse zusammen.', '4x+8=3x+11, x=3.')
add('quad_01', 'f(x)=2x²−3x+1. Berechne f(2).', '3', 'Berechne zuerst das Quadrat.', '8−6+1=3.')
add('quad_01', 'f(x)=x²+2x−3. Berechne f(−1).', '-4', 'Das Quadrat einer negativen Zahl ist positiv.', '1−2−3=−4.')
add('quad_02', 'f(x)=(x−5)(x+2). Gib die negative Nullstelle an.', '-2', 'Setze den zweiten Faktor null.', 'x+2=0 ⇒ x=−2.')
add('quad_02', 'f(x)=(x+1)(x−7). Gib die positive Nullstelle an.', '7', 'Setze x−7 gleich null.', 'x=7.')
add('quad_03', 'f(x)=2(x−4)²−1. Welchen y-Wert hat der Scheitel?', '-1', 'Am Scheitel ist das Quadrat null.', 'S=(4|−1).')
add('quad_03', 'f(x)=−(x+6)²+3. Welchen x-Wert hat der Scheitel?', '-6', 'Löse x+6=0.', 'S=(−6|3), ein Maximum.')
add('ana_01', 'Welchen Grenzwert hat 5/n für n → ∞?', '0', 'Der Zähler ist konstant, der Nenner wächst.', '5/n → 0.')
add('ana_01', 'Welchen Grenzwert hat (3n−4)/(2n) für n → ∞?', '3/2', 'Teile Zähler und Nenner durch n.', '(3−4/n)/2 → 3/2.')
add('ana_02', 'f(x)=2x³. Berechne f′(2).', '24', 'Die Ableitung lautet 6x².', '6·4=24.')
add('ana_02', 'f(x)=x⁴. Berechne f′(−1).', '-4', 'Die Ableitung lautet 4x³.', '4·(−1)³=−4.')
add('ana_03', 'f′(1)=−2. Was gilt an der Stelle 1?', 'Die Tangente hat negative Steigung.', 'Achte auf das Vorzeichen.', 'Die momentane Änderungsrate ist negativ.', ('Die Tangente hat negative Steigung.', 'Der Funktionswert ist −2.', 'Die Tangente ist waagerecht.'))
add('ana_03', 'Welche Größe beschreibt die Ableitung einer Wegfunktion nach der Zeit?', 'Die momentane Geschwindigkeit.', 'Die Änderungsrate des Wegs pro Zeit.', 'Die Ableitung des Orts nach der Zeit ist die Geschwindigkeit.', ('Die momentane Geschwindigkeit.', 'Die insgesamt zurückgelegte Strecke.', 'Die Beschleunigung.'))
TASKS = {t.id: t for t in T}
from fractions import Fraction
from math import gcd, comb
MORE = {'percent': ('Prozentrechnung und Zinsrechnung', [('pct_01', 'Prozentwert'), ('pct_02', 'Grundwert'), ('pct_03', 'Prozentuale Veränderung')]), 'powers': ('Potenzen und Wurzeln', [('pow_01', 'Potenzgesetze'), ('pow_02', 'Quadratwurzeln'), ('pow_03', 'Negative Exponenten')]), 'geometry': ('Geometrie und Trigonometrie', [('geo_01', 'Satz des Pythagoras'), ('geo_02', 'Flächenberechnung'), ('geo_03', 'Trigonometrische Verhältnisse')]), 'systems': ('Lineare Gleichungssysteme', [('sys_01', 'Einsetzungsverfahren'), ('sys_02', 'Additionsverfahren'), ('sys_03', 'Lösung überprüfen')]), 'probability': ('Stochastik', [('sto_01', 'Laplace-Wahrscheinlichkeit'), ('sto_02', 'Unabhängige Ereignisse'), ('sto_03', 'Binomialkoeffizienten')]), 'integrals': ('Integralrechnung', [('int_01', 'Stammfunktionen'), ('int_02', 'Bestimmte Integrale'), ('int_03', 'Orientierte Flächen')]), 'vectors': ('Vektoren und lineare Algebra', [('vec_01', 'Vektoraddition'), ('vec_02', 'Skalarprodukt'), ('vec_03', 'Determinanten 2×2')]), 'sequences': ('Folgen, Reihen und Beweise', [('seq_01', 'Arithmetische Folgen'), ('seq_02', 'Geometrische Reihen'), ('seq_03', 'Beweislogik')]), 'economics': ('Wirtschaftsmathematik', [('eco_01', 'Lineare Kostenfunktionen'), ('eco_02', 'Gewinnschwelle'), ('eco_03', 'Zinseszins')])}
for key, (name, skills) in MORE.items():
    TOPICS[key] = (name, [k for k, _ in skills])
    EXTRA.extend(skills)
for i in range(1, 7):
    a = 10 * i
    b = 20 + 10 * i
    n = 2 + i
    add('pct_01', f'Berechne {b} % von {a} €.', str(Fraction(a * b, 100)), 'Prozentsatz durch 100 teilen, dann mit Grundwert multiplizieren.', f'{a} · {b}/100 = {Fraction(a * b, 100)} €.')
    add('pct_02', f'{b} % einer Zahl sind {a}. Wie groß ist die Zahl?', str(Fraction(100 * a, b)), 'Teile den Prozentwert durch den Prozentsatz als Dezimalzahl.', f'G = {a} / ({b}/100) = {Fraction(100 * a, b)}.')
    add('pct_03', f'Ein Preis von {a} € steigt um {b} %. Neuer Preis?', str(Fraction(a * (100 + b), 100)), 'Multipliziere mit 1 + p/100.', f'{a} · (1 + {b}/100) = {Fraction(a * (100 + b), 100)} €.')
    add('pow_01', f'Vereinfache x^{n} · x^{i}. Welcher Exponent entsteht?', str(n + i), 'Bei gleicher Basis werden die Exponenten addiert.', f'x^{n} · x^{i} = x^{n + i}.')
    add('pow_02', f'Berechne √{(n + 2) ** 2}.', str(n + 2), 'Gesucht ist die nichtnegative Zahl, deren Quadrat unter der Wurzel steht.', f'{n + 2}² = {(n + 2) ** 2}.')
    add('pow_03', f'Berechne {n} hoch −2.', str(Fraction(1, n * n)), 'Ein negativer Exponent bedeutet Kehrwert.', f'{n}⁻² = 1/{n}² = 1/{n * n}.')
    add('geo_01', f'Ein rechtwinkliges Dreieck hat Katheten {3 * i} cm und {4 * i} cm. Hypotenuse in cm?', str(5 * i), 'a²+b²=c².', f'c=√({3 * i}²+{4 * i}²)={5 * i} cm.')
    add('geo_02', f'Dreieck: Grundseite {a} cm, zugehörige Höhe {n} cm. Fläche in cm²?', str(Fraction(a * n, 2)), 'A = g·h/2.', f'A={a}·{n}/2={Fraction(a * n, 2)} cm².')
    add('geo_03', f'In einem rechtwinkligen Dreieck ist die Gegenkathete {3 * i}, die Hypotenuse {5 * i}. Berechne sin(α).', '3/5', 'Sinus = Gegenkathete/Hypotenuse.', f'sin(α)={3 * i}/{5 * i}=3/5.')
    x = i + 2
    y = 2 * i + 1
    add('sys_01', f'Löse: y = x + {y - x}; x + y = {x + y}. Gib x an.', str(x), 'Setze den Ausdruck für y in die zweite Gleichung ein.', f'2x + ({y - x}) = {x + y}; x={x}.')
    add('sys_02', f'Löse: 2x + y = {2 * x + y}; 2x − y = {2 * x - y}. Gib x an.', str(x), 'Addiere beide Gleichungen.', f'4x={4 * x}; x={x}.')
    add('sys_03', f'x={x}, y={y}. Berechne 3x−2y, um eine Gleichung zu überprüfen.', str(3 * x - 2 * y), 'Setze beide Werte ein.', f'3·{x}−2·{y}={3 * x - 2 * y}.')
    add('sto_01', f'Eine Urne enthält {i} rote und {n} blaue Kugeln. P(rot) bei gleichwahrscheinlichem Ziehen?', str(Fraction(i, i + n)), 'Günstige durch mögliche Ergebnisse.', f'P={i}/{i + n}={Fraction(i, i + n)}.')
    add('sto_02', f'Zwei unabhängige Ereignisse haben P(A)=1/{n} und P(B)=1/{i + 1}. P(A∩B)?', str(Fraction(1, n * (i + 1))), 'Bei Unabhängigkeit multiplizieren.', f'P=1/{n} · 1/{i + 1} = {Fraction(1, n * (i + 1))}.')
    add('sto_03', f'Wie viele ungeordnete Auswahlen von 2 Elementen aus {n + 2} gibt es?', str(comb(n + 2, 2)), 'Nutze n·(n−1)/2.', f'({n + 2}·{n + 1})/2={comb(n + 2, 2)}.')
    add('int_01', f'F(x)=c·x^{n}, F′(x)={n * i}·x^{n - 1}. Bestimme c.', str(i), 'Leite F ab und vergleiche die Koeffizienten.', f'F′(x)=c·{n}·x^{n - 1}; c={i}.')
    add('int_02', f'Berechne das Integral von 0 bis {n} über f(x)=2x.', str(n * n), 'Eine Stammfunktion ist x².', f'[{n}²−0²]={n * n}.')
    add('int_03', f'Berechne das orientierte Integral von 0 bis {n} über f(x)=−{i}.', str(-i * n), 'Unter der x-Achse ist das Integral negativ.', f'−{i}·{n}={-i * n}.')
    add('vec_01', f'Addiere ({i}, {n}) + ({n}, −{i}). Gib die erste Komponente an.', str(i + n), 'Addiere komponentenweise.', f'Erste Komponente: {i}+{n}={i + n}.')
    add('vec_02', f'Skalarprodukt von ({i}, {n}) und (2, −1)?', str(2 * i - n), 'Multipliziere passende Komponenten und addiere.', f'2·{i}−{n}={2 * i - n}.')
    add('vec_03', f'Determinante der Matrix mit Zeilen ({i}, 2) und (3, {n})?', str(i * n - 6), 'Für 2×2 gilt ad−bc.', f'{i}·{n}−2·3={i * n - 6}.')
    add('seq_01', f'Arithmetische Folge: a₁={i}, Differenz {n}. Berechne a₅.', str(i + 4 * n), 'a_k=a₁+(k−1)d.', f'a₅={i}+4·{n}={i + 4 * n}.')
    add('seq_02', f'Berechne 1 + 1/{n} + 1/{n}² + … bis unendlich.', str(Fraction(n, n - 1)), 'Geometrische Reihe: 1/(1−q) für |q|<1.', f'1/(1−1/{n})={Fraction(n, n - 1)}.')
    add('eco_01', f'Fixkosten {a} €, variable Kosten {n} €/Stück. Gesamtkosten bei {i + 5} Stück?', str(a + n * (i + 5)), 'K(x)=K_fix+k_v·x.', f'{a}+{n}·{i + 5}={a + n * (i + 5)} €.')
    add('eco_02', f'Fixkosten {a} €, Stückkosten {n} €, Verkaufspreis {n + i} €. Bei welcher Stückzahl ist Gewinn null?', str(Fraction(a, i)), 'Gewinn = Erlös − Kosten. Setze G(x)=0.', f'{i}·x−{a}=0; x={Fraction(a, i)}.')
    add('eco_03', f'{100 * i} € werden zu 10 % pro Jahr angelegt. Endkapital nach 2 Jahren in €?', str(121 * i), 'K₂=K₀·1,1².', f'{100 * i}·1,21={121 * i} €.')
for p, a, h, s, opts in [('Welche Aussage widerlegt „Alle geraden Zahlen sind durch 4 teilbar“?', '6 ist gerade, aber nicht durch 4 teilbar.', 'Ein Gegenbeispiel genügt.', '6 widerlegt die Allaussage.', ('6 ist gerade, aber nicht durch 4 teilbar.', '8 ist durch 4 teilbar.', '2+2=4.')), ('Was ist bei einem Induktionsbeweis zusätzlich zum Induktionsschritt erforderlich?', 'Induktionsanfang', 'Die erste Aussage muss bewiesen sein.', 'Induktionsanfang und Induktionsschritt ergeben den Beweis.', ('Induktionsanfang', 'Ein Zahlenbeispiel am Ende', 'Die Umkehrung')), ('Welche Aussage ist die Kontraposition von A ⇒ B?', 'Nicht B ⇒ Nicht A', 'Verneine beide Aussagen und kehre die Reihenfolge um.', 'A ⇒ B ist äquivalent zu ¬B ⇒ ¬A.', ('Nicht B ⇒ Nicht A', 'B ⇒ A', 'Nicht A ⇒ Nicht B')), ('Wie beginnt ein Widerspruchsbeweis für eine Aussage A?', 'Man nimmt Nicht A an.', 'Die Negation wird zum Widerspruch geführt.', 'Man zeigt, dass ¬A unmöglich ist.', ('Man nimmt Nicht A an.', 'Man nimmt A als bewiesen an.', 'Man prüft nur ein Beispiel.')), ('Was ist nötig, um eine Existenzbehauptung zu beweisen?', 'Ein passendes Beispiel oder ein Existenzargument.', 'Existenz bedeutet mindestens ein Objekt.', 'Ein korrektes Beispiel genügt für Existenz.', ('Ein passendes Beispiel oder ein Existenzargument.', 'Alle Objekte aufzählen', 'Ein Gegenbeispiel')), ('Welche Aussage folgt aus x²=4 über reelle x?', 'x=2 oder x=−2', 'Beide Vorzeichen prüfen.', '(x−2)(x+2)=0.', ('x=2 oder x=−2', 'Nur x=2', 'Alle x'))]:
    add('seq_03', p, a, h, s, opts)
TASKS = {t.id: t for t in T}
PREREQUISITES = {'bruch_02': ['bruch_01'], 'bruch_03': ['bruch_01'], 'bruch_04': ['bruch_01'], 'bruch_05': ['bruch_03', 'bruch_04'], 'bruch_06': ['bruch_05'], 'lin_02': ['lin_01'], 'lin_03': ['lin_02'], 'quad_02': ['lin_03'], 'quad_03': ['quad_01'], 'pct_02': ['pct_01'], 'pct_03': ['pct_01'], 'pow_03': ['pow_01'], 'geo_03': ['bruch_01'], 'sys_01': ['lin_03'], 'sys_02': ['lin_03'], 'sys_03': ['lin_01'], 'sto_02': ['sto_01'], 'int_01': ['ana_02'], 'int_02': ['int_01'], 'int_03': ['int_02'], 'vec_02': ['vec_01'], 'vec_03': ['lin_01'], 'seq_02': ['pow_03'], 'eco_02': ['lin_03', 'eco_01'], 'eco_03': ['pct_03', 'pow_01']}
