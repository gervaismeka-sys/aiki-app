from curriculum import Task
from fractions import Fraction
import hashlib, random, math
SUPPORTED = ('lin_01', 'lin_02', 'lin_03', 'bruch_02', 'bruch_04', 'bruch_05', 'quad_01', 'quad_02', 'quad_03', 'ana_02', 'pct_01', 'pct_02', 'int_01', 'int_02', 'vec_01', 'vec_02', 'vec_03', 'seq_01', 'eco_02', 'geo_01', 'geo_02', 'geo_03', 'pow_01', 'pow_02', 'pow_03', 'pct_03', 'sys_01', 'sys_02', 'sto_01', 'sto_02', 'int_03', 'bruch_01', 'bruch_03', 'bruch_06', 'ana_01', 'ana_03', 'sys_03', 'sto_03', 'seq_02', 'seq_03', 'eco_01', 'eco_03')
LEVELS = ('easy', 'normal', 'hard')

def _plus(n):
    return '' if n == 0 else f' + {n}' if n > 0 else f' − {-n}'

def _shift(r):
    return 'x' if r == 0 else f'(x − {r})' if r > 0 else f'(x + {-r})'

def make(kc, seed, level='normal'):
    if kc not in SUPPORTED or level not in LEVELS:
        raise ValueError('Kein geprüfter Generator für diese Kompetenz.')
    rng = random.Random(str(seed))
    lim = {'easy': 5, 'normal': 9, 'hard': 15}[level]
    r = rng.randint(1, lim)
    a = rng.randint(2, lim + 1)
    b = rng.randint(1, lim)
    c = rng.randint(1, lim)
    if level == 'hard' and rng.randrange(2):
        r = -r
    ans = r
    visual = None
    options = ()
    if kc == 'lin_03':
        rhs = a * (r + b)
        assert Fraction(rhs, a) - b == r
        p = f'Löse {a}(x + {b}) = {rhs}. Gib x an.'
        h = 'Teile beide Seiten durch den Faktor vor der Klammer.'
        s = f'x + {b} = {r + b}; x = {r}. Probe: {a}·({r}+{b}) = {rhs}.'
        visual = {'kind': 'balance', 'x': r, 'b': b}
    elif kc == 'lin_02':
        rhs = r + b
        assert rhs - b == r
        p = f'Löse x + {b} = {rhs}. Gib x an.'
        h = 'Ziehe auf beiden Seiten dieselbe Zahl ab.'
        s = f'x = {rhs} − {b} = {r}.'
        visual = {'kind': 'balance', 'x': r, 'b': b}
    elif kc == 'lin_01':
        ans = abs(r) + a
        p = f'Fasse {a}x + {abs(r)}x zusammen. Gib nur den Koeffizienten von x an.'
        h = 'Addiere die Koeffizienten.'
        s = f'({a} + {abs(r)})x = {ans}x.'
    elif kc in ('bruch_02', 'bruch_05'):
        den = 2 * a + 2
        target = rng.randint(2, den - 1)
        n = rng.randint(1, target - 1)
        m = target - n
        ans = Fraction(target, den)
        if kc == 'bruch_05':
            n = 1
            m = 2 * rng.randint(1, a)
            target = n + m
            ans = Fraction(target, den)
        q1 = Fraction(n, den)
        q2 = Fraction(m, den)
        assert q1 + q2 == ans
        p = f'Berechne {n}/{den} + {m}/{den}.' if kc == 'bruch_02' else f'Berechne {q1} + {q2}.'
        h = 'Bringe die Brüche auf einen gemeinsamen Nenner.'
        s = f'{n}/{den} + {m}/{den} = {target}/{den} = {ans}.'
        visual = {'kind': 'fraction', 'n': n, 'm': m, 'den': den}
    elif kc == 'bruch_04':
        n = abs(r)
        den = n + a
        f = b + 1
        ans = n * f
        p = f'Erweitere {n}/{den} auf Nenner {den * f}. Gib den Zähler an.'
        h = 'Zähler und Nenner mit demselben Faktor multiplizieren.'
        s = f'{n}·{f} = {ans}; {den}·{f} = {den * f}.'
        assert Fraction(n, den) == Fraction(ans, den * f)
    elif kc == 'quad_01':
        x = b
        offset = r - x * x + a * x
        p = f'f(x) = x² − {a}x{_plus(offset)}. Berechne f({x}).'
        h = 'Setze den x-Wert in jeden Term ein.'
        s = f'({x})² − {a}·({x}){_plus(offset)} = {r}.'
        assert x * x - a * x + offset == r
    elif kc == 'quad_02':
        r = abs(r)
        ans = r
        p = f'f(x) = (x − {r})(x + {b}). Gib die positive Nullstelle an.'
        h = 'Ein Produkt ist null, wenn ein Faktor null ist.'
        s = f'x − {r} = 0 ⇒ x = {r}.'
        assert (ans - r) * (ans + b) == 0
    elif kc == 'quad_03':
        p = f'f(x) = {_shift(r)}²{_plus(b)}. Gib den x-Wert des Scheitelpunkts an.'
        h = 'Der quadratische Term wird bei null minimal.'
        s = f'x = {r}; Scheitel S=({r}|{b}).'
        visual = {'kind': 'parabola', 'h': r, 'k': b}
    elif kc == 'ana_02':
        n = rng.randint(2, 4)
        k = abs(r)
        ans = k * n * b ** (n - 1)
        p = f'f(x) = {k}·x^{n}. Berechne f′({b}).'
        h = 'Potenzregel: Exponent nach vorne, Exponent um eins verringern.'
        s = f'f′(x) = {k * n}·x^{n - 1}; f′({b}) = {ans}.'
    elif kc in ('pct_01', 'pct_02'):
        base = 100 * abs(r)
        pct = 5 * b
        amount = base * pct // 100
        assert Fraction(base * pct, 100) == amount
        if kc == 'pct_01':
            ans = amount
            p = f'Berechne {pct} % von {base} €.'
            h = 'Grundwert mal Prozentsatz durch 100.'
            s = f'{base}·{pct}/100 = {amount}.'
        else:
            ans = base
            p = f'{pct} % einer Zahl sind {amount}. Berechne den Grundwert.'
            h = 'Prozentwert durch Prozentsatz als Dezimalzahl teilen.'
            s = f'{amount}·100/{pct} = {base}.'
        visual = {'kind': 'percent', 'pct': pct}
    elif kc == 'int_01':
        n = rng.randint(2, 5)
        p = f'F(x)=c·x^{n}, F′(x)={n * r}·x^{n - 1}. Bestimme c.'
        h = 'Leite F ab und vergleiche die Koeffizienten.'
        s = f'c·{n} = {n * r}; c = {r}.'
        assert Fraction(n * r, n) == r
    elif kc == 'int_02':
        ans = r
        end = b
        p = f'Berechne das bestimmte Integral von 0 bis {end} über die konstante Funktion f(x)={Fraction(r, end)}.'
        h = 'Konstante mal Intervalllänge.'
        s = f'{Fraction(r, end)}·{end} = {r}.'
        assert Fraction(r, end) * end == r
    elif kc == 'vec_01':
        p = f'Addiere ({a}, {b}) + ({r - a}, {c}). Gib die erste Komponente an.'
        h = 'Addiere die passenden Komponenten.'
        s = f'{a}{_plus(r - a)} = {r}.'
    elif kc == 'vec_02':
        p = f'Berechne das Skalarprodukt von ({a}, {b}) und (1, {c}).'
        ans = a + b * c
        h = 'Multipliziere passende Komponenten und addiere.'
        s = f'{a}·1 + {b}·{c} = {ans}.'
    elif kc == 'vec_03':
        p = f'Berechne die Determinante der Matrix mit Zeilen (1, {a}) und ({b}, {r + a * b}).'
        h = 'Für eine 2×2-Matrix gilt ad−bc.'
        s = f'1·{r + a * b} − {a}·{b} = {r}.'
        assert r + a * b - a * b == r
    elif kc == 'seq_01':
        ans = r
        p = f'Arithmetische Folge: a₁={r - 4 * a}, Differenz {a}. Berechne a₅.'
        h = 'aₙ = a₁+(n−1)d.'
        s = f'{r - 4 * a} + 4·{a} = {r}.'
    elif kc == 'eco_02':
        ans = abs(r) * 10
        fixed = ans * a
        p = f'Fixkosten {fixed} €, Stückkosten {b} €, Verkaufspreis {a + b} €. Bei welcher Stückzahl ist der Gewinn null?'
        h = 'Setze Erlös minus Kosten gleich null.'
        s = f'{a}·x = {fixed}; x={ans}.'
        assert ans * (a + b) == fixed + b * ans
    elif kc == 'geo_01':
        u, v, w = rng.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
        scale = b
        ans = w * scale
        p = f'Rechtwinkliges Dreieck mit Katheten {u * scale} cm und {v * scale} cm. Hypotenuse in cm?'
        h = 'Nutze a²+b²=c².'
        s = f'√({u * scale}²+{v * scale}²) = {ans} cm.'
        assert (u * scale) ** 2 + (v * scale) ** 2 == ans ** 2
    elif kc == 'geo_02':
        g = 2 * a
        height = b
        ans = a * b
        p = f'Ein Dreieck hat Grundseite {g} cm und zugehörige Höhe {height} cm. Gib die Fläche in cm² an.'
        h = 'Die Dreiecksfläche ist halb so groß wie das passende Rechteck.'
        s = f'{g}·{height}/2={ans} cm².'
    elif kc == 'geo_03':
        u, v, w = rng.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
        ans = Fraction(u, w)
        p = f'In einem rechtwinkligen Dreieck sind Gegenkathete {u * b} und Hypotenuse {w * b}. Berechne sin(α).'
        h = 'Sinus = Gegenkathete / Hypotenuse.'
        s = f'{u * b}/{w * b}={ans}.'
    elif kc == 'pow_01':
        ans = a + b
        p = f'Vereinfache x^{a} · x^{b}. Gib den Exponenten an.'
        h = 'Gleiche Basis: Exponenten addieren.'
        s = f'x^({a}+{b})=x^{ans}.'
    elif kc == 'pow_02':
        ans = abs(r) + a
        p = f'Berechne √{ans * ans}.'
        h = 'Welche nichtnegative Zahl ergibt quadriert den Radikanden?'
        s = f'{ans}²={ans * ans}.'
    elif kc == 'pow_03':
        exponent = rng.randint(2, 4)
        ans = Fraction(1, a ** exponent)
        p = f'Berechne {a} hoch −{exponent}.'
        h = 'Negativer Exponent: bilde den Kehrwert.'
        s = f'{a} hoch −{exponent} = 1/{a}^{exponent} = {ans}.'
    elif kc == 'pct_03':
        base = 100 * abs(r)
        pct = 5 * b
        sign = rng.choice([-1, 1])
        ans = base * (100 + sign * pct) // 100
        p = f"Ein Preis von {base} € {('steigt' if sign > 0 else 'sinkt')} um {pct} %. Gib den neuen Preis in Euro an."
        h = 'Multipliziere mit dem passenden Änderungsfaktor.'
        s = f'{base}·{100 + sign * pct}/100={ans} €.'
    elif kc == 'sys_01':
        x, y = (r, b)
        ans = x
        p = f'Löse y = x{_plus(y - x)}, x + y = {x + y}. Gib x an.'
        h = 'Setze y in die zweite Gleichung ein.'
        s = f'2x{_plus(y - x)} = {x + y}; x={x}.'
        assert x + y == x + x + (y - x)
    elif kc == 'sys_02':
        x, y = (r, b)
        ans = x
        p = f'Löse {a}x + y = {a * x + y}, {a}x − y = {a * x - y}. Gib x an.'
        h = 'Addiere die Gleichungen, damit y wegfällt.'
        s = f'{2 * a}x={2 * a * x}; x={x}.'
    elif kc == 'sto_01':
        red, blue = (a, b)
        ans = Fraction(red, red + blue)
        p = f'Eine Urne enthält {red} rote und {blue} blaue Kugeln. Wie groß ist P(rot) bei gleichwahrscheinlichem Ziehen?'
        h = 'Günstige durch mögliche Ergebnisse.'
        s = f'{red}/{red + blue}={ans}.'
    elif kc == 'sto_02':
        ans = Fraction(1, a * (b + 1))
        p = f'Zwei unabhängige Ereignisse haben P(A)=1/{a} und P(B)=1/{b + 1}. Berechne P(A∩B).'
        h = 'Bei Unabhängigkeit die Wahrscheinlichkeiten multiplizieren.'
        s = f'1/{a}·1/{b + 1}={ans}.'
    elif kc == 'int_03':
        ans = -a * b
        p = f'Berechne das orientierte Integral von 0 bis {b} über f(x)=−{a}.'
        h = 'Flächen unter der x-Achse zählen negativ.'
        s = f'−{a}·{b}={ans}.'
    elif kc == 'bruch_01':
        n = abs(r)
        d = n + a
        e = d + b
        ans = Fraction(n, d)
        p = f'Welcher der Brüche {n}/{d} und {n}/{e} ist größer? Gib den größeren Bruch an.'
        h = 'Bei gleichem positiven Zähler sind die Stücke bei kleinerem Nenner größer.'
        s = f'{n}/{d} > {n}/{e}, denn {d} < {e}.'
        assert ans > Fraction(n, e)
    elif kc == 'bruch_03':
        d = a * b
        e = a * c + b
        ans = math.lcm(d, e)
        p = f'Was ist der kleinste gemeinsame Nenner von 1/{d} und 1/{e}?'
        h = 'Bestimme das kleinste gemeinsame Vielfache der beiden Nenner.'
        s = f'kgV({d}, {e})={ans}.'
    elif kc == 'bruch_06':
        d = a + b
        n = abs(r)
        target = Fraction(1, d) + Fraction(1, 2 * d)
        ans = 'Die Teilgrößen müssen gleich sein.'
        options = (ans, 'Die Nenner werden addiert.', 'Die Zähler müssen gleich sein.')
        p = f'Warum ist 1/{d} + 1/{2 * d} = {target} zulässig, nachdem beide Brüche auf Nenner {2 * d} gebracht wurden?'
        h = 'Was zählen die beiden Zähler nach dem Erweitern?'
        s = f'1/{d}=2/{2 * d}; beide Zähler zählen gleich große Teile. Ergebnis {target}.'
    elif kc == 'ana_01':
        p = f'Bestimme den Grenzwert von ({r}n + {a})/n für n → ∞.'
        h = 'Teile den Zähler termweise durch n.'
        s = f'{r}+{a}/n → {r}.'
    elif kc == 'ana_03':
        sign = 1 if r > 0 else -1
        ans = 'Die Tangente steigt.' if sign > 0 else 'Die Tangente fällt.'
        options = ('Die Tangente steigt.', 'Die Tangente fällt.', 'Die Tangente ist waagerecht.')
        p = f'Es gilt f′({b}) = {r}. Was bedeutet das für die Tangente an dieser Stelle?'
        h = 'Das Vorzeichen der Ableitung ist das Vorzeichen der Tangentensteigung.'
        s = f'Die Steigung ist {r}. {ans}'
    elif kc == 'sys_03':
        y = b
        ans = a * r - c * y
        p = f'Prüfe das Wertepaar x={r}, y={y}: Welchen Wert hat {a}x − {c}y?'
        h = 'Setze beide Werte ein, achte auf die Vorzeichen.'
        s = f'{a}·({r}) − {c}·{y} = {ans}.'
    elif kc == 'sto_03':
        n = a + b + 2
        k = 2 if level != 'hard' else 3
        ans = math.comb(n, k)
        p = f'Wie viele ungeordnete Auswahlen ohne Zurücklegen von {k} aus {n} verschiedenen Elementen gibt es?'
        h = 'Verwende den Binomialkoeffizienten: Reihenfolge spielt keine Rolle.'
        s = f'C({n},{k}) = {ans}.'
    elif kc == 'seq_02':
        q = Fraction(1, a)
        ans = Fraction(a, a - 1)
        p = f'Berechne die unendliche geometrische Reihe 1 + 1/{a} + 1/{a}² + … .'
        h = 'Für |q|<1 ist die Summe 1/(1−q).'
        s = f'1/(1−{q}) = {ans}.'
    elif kc == 'seq_03':
        n = 2 * a + 1
        m = 2 * n
        ans = str(m)
        options = (str(m), str(4 * n), str(4 * (n + 1)))
        p = 'Welche dieser Zahlen widerlegt die Aussage: Jede gerade Zahl ist durch 4 teilbar?'
        h = 'Suche eine gerade Zahl mit Rest 2 bei Division durch 4.'
        s = f'{m} ist gerade, aber {m} mod 4 = 2.'
        assert m % 4 == 2
    elif kc == 'eco_01':
        fixed = 100 * a
        ans = fixed + b * abs(r)
        p = f'Fixkosten {fixed} €, variable Kosten {b} €/Stück. Gesamtkosten bei {abs(r)} Stück in Euro?'
        h = 'Fixkosten plus variable Kosten je Stück mal Stückzahl.'
        s = f'{fixed}+{b}·{abs(r)}={ans} €.'
    elif kc == 'eco_03':
        base = 10000 * abs(r)
        pct = 5 * b
        ans = Fraction(base * (100 + pct) ** 2, 10000)
        p = f'{base} € werden zu {pct} % pro Jahr angelegt. Endkapital nach zwei Jahren bei Zinseszins in Euro?'
        h = 'Multipliziere das Anfangskapital zweimal mit dem jährlichen Wachstumsfaktor.'
        s = f'{base}·(1+{pct}/100)²={ans} €.'
        assert ans.denominator == 1
    if options:
        opts = list(options)
        rng.shuffle(opts)
        options = tuple(opts)
    ident = 'gen_' + kc + '_' + hashlib.sha256((p + '|' + str(ans)).encode()).hexdigest()[:20]
    return (Task(ident, kc, p, str(ans), h, s, options), visual)

def example_visual(kind, seed):
    rng = random.Random(str(seed))
    a = rng.randint(2, 6)
    b = rng.randint(2, 5)
    if kind == 'balance':
        return {'kind': kind, 'x': a, 'b': b}
    if kind == 'fraction':
        return {'kind': kind, 'n': a, 'm': b, 'den': a + b + 2}
    if kind == 'parabola':
        return {'kind': kind, 'h': rng.randint(-2, 2), 'k': rng.randint(-1, 2)}
    if kind == 'percent':
        return {'kind': kind, 'pct': 10 * b}
    if kind == 'tangent':
        return {'kind': kind, 'a': rng.choice([1, 2, -1, -2])}
    if kind == 'triangle':
        return {'kind': kind, 'a': 3, 'b': 4, 'c': 5}
    if kind == 'vector':
        return {'kind': kind, 'a': [2, 1], 'b': [1, 2]}
    if kind == 'integral':
        return {'kind': kind, 'end': rng.choice([2, 3, 4])}
    raise ValueError('Grafiktyp nicht unterstützt.')
VISUALS = {'linear': 'balance', 'fractions': 'fraction', 'quadratic': 'parabola', 'analysis': 'tangent', 'percent': 'percent', 'percentages': 'percent', 'geometry': 'triangle', 'vectors': 'vector', 'integrals': 'integral'}
TRANSFER = ('lin_03', 'quad_02', 'pct_01', 'pct_02', 'bruch_05', 'int_02', 'geo_01', 'sys_02')

def make_transfer(kc, seed):
    rng = random.Random(str(seed))
    r = rng.randint(2, 9)
    a = rng.randint(2, 5)
    b = rng.randint(2, 8)
    ans = r
    if kc == 'lin_03':
        total = a * r + b
        p = f'Ein Eintritt kostet einmalig {b} € Grundgebühr und {a} € je Fahrt. Du zahlst {total} €. Wie viele Fahrten hast du bezahlt?'
        h = 'Stelle zuerst eine Gleichung für die Gesamtkosten auf.'
        s = f'{a}x+{b}={total}; x={r}.'
    elif kc == 'quad_02':
        p = f'Ein Rechteck hat Seiten x und x+{b}. Seine Fläche beträgt {r * (r + b)}. Bestimme die positive Seitenlänge x.'
        h = 'Bringe die Flächengleichung in die Nullstellenform.'
        s = f'x²+{b}x−{r * (r + b)}=(x−{r})(x+{r + b})=0. Nur x={r} ist positiv.'
    elif kc == 'pct_01':
        total = 100 * r
        pct = 5 * b
        ans = total * pct // 100
        p = f'Ein Verein mit {total} Mitgliedern hat eine Wahlbeteiligung von {pct} %. Wie viele Mitglieder haben gewählt?'
        h = 'Erkenne Grundwert und Prozentsatz im Text.'
        s = f'{total}·{pct}/100={ans}.'
    elif kc == 'pct_02':
        total = 100 * r
        pct = 5 * b
        part = total * pct // 100
        ans = total
        p = f'Bei einer Wahl entsprechen {part} abgegebenen Stimmen einer Beteiligung von {pct} %. Wie viele Personen durften wählen?'
        h = 'Gesucht ist das Ganze, nicht der Anteil.'
        s = f'{part}·100/{pct}={total}.'
    elif kc == 'bruch_05':
        ans = Fraction(1, 3) + Fraction(1, 2 * b + 1)
        p = f'Du fährst zunächst 1/3 einer Strecke, danach noch 1/{2 * b + 1} der gesamten Strecke. Welchen Anteil der gesamten Strecke bist du gefahren?'
        h = 'Beide Angaben beziehen sich auf dieselbe Gesamtstrecke.'
        s = f'1/3+1/{2 * b + 1}={ans}.'
    elif kc == 'int_02':
        ans = a * b * b
        p = f'Die Geschwindigkeit eines Körpers beträgt v(t)={2 * a}t m/s. Welche Strecke in Metern legt er von t=0 bis t={b} Sekunden zurück?'
        h = 'Die Strecke ist das Integral der nichtnegativen Geschwindigkeit.'
        s = f'[{a}t²] von 0 bis {b} = {ans} m.'
    elif kc == 'geo_01':
        ans = 5 * r
        p = f'Ein Leiterfuß steht {3 * r} m von einer senkrechten Wand entfernt. Die Leiter berührt die Wand in {4 * r} m Höhe. Wie lang ist die Leiter in Metern?'
        h = 'Skizziere das rechtwinklige Dreieck.'
        s = f'√({3 * r}²+{4 * r}²)={ans} m.'
    elif kc == 'sys_02':
        x, y = (r, b)
        ans = x
        p = f'Für {a} gleiche Hefte und einen Stift zahlt man {a * x + y} €. Für {a + 1} Hefte und einen Stift {(a + 1) * x + y} €. Wie viel kostet ein Heft?'
        h = 'Subtrahiere die beiden Gleichungen, um den Stiftpreis zu eliminieren.'
        s = f'({a + 1}x+y)−({a}x+y)={x}; x={x}.'
    else:
        raise ValueError('Kein geprüftes Transferformat.')
    ident = 'transfer_' + kc + '_' + hashlib.sha256((p + '|' + str(ans)).encode()).hexdigest()[:20]
    return Task(ident, kc, p, str(ans), h, s)
