import re
from fractions import Fraction
UNITS = '€|eur|euro|ct|cent|%|prozent|°|grad|mm²|cm²|dm²|m²|km²|mm³|cm³|dm³|m³|mm|cm|dm|km|m|kg|g|ml|l|s|min|h'
ALIASES = {'eur': '€', 'euro': '€', 'cent': 'ct', 'prozent': '%', 'grad': '°', **{word: unit for unit, words in {'m': ['meter', 'metern'], 'cm': ['zentimeter', 'zentimetern'], 'mm': ['millimeter', 'millimetern'], 'dm': ['dezimeter', 'dezimetern'], 'km': ['kilometer', 'kilometern'], 'kg': ['kilogramm'], 'g': ['gramm'], 'l': ['liter', 'litern'], 'ml': ['milliliter', 'millilitern'], 's': ['sekunde', 'sekunden'], 'min': ['minute', 'minuten'], 'h': ['stunde', 'stunden'], 'm²': ['quadratmeter', 'quadratmetern'], 'cm²': ['quadratzentimeter', 'quadratzentimetern'], 'm³': ['kubikmeter', 'kubikmetern']}.items() for word in words}}
UNITS = '|'.join(sorted(set(UNITS.split('|')) | set(ALIASES), key=len, reverse=True))

def parse(text):
    s = text.strip().replace('−', '-').replace('–', '-').replace(' ', ' ').replace('\xa0', ' ')
    if len(s) > 80:
        raise ValueError('format')
    var = None
    unit = None
    m = re.fullmatch('(?:L|IL)\\s*=\\s*\\{\\s*(.*?)\\s*\\}', s)
    if m:
        var = 'L'
        s = m[1]
    else:
        m = re.match('^([a-zA-Z])\\s*=\\s*', s)
        if m:
            var = m[1]
            s = s[m.end():]
    m = re.search('(' + UNITS + ')\\s*$', s, re.I)
    if m:
        unit = ALIASES.get(m[1].lower(), m[1].lower())
        s = s[:m.start()].strip()
    mixed = re.fullmatch('([+-]?)(\\d+)\\s+(\\d+)\\s*/\\s*(\\d+)', s)
    if mixed:
        if int(mixed[3]) >= int(mixed[4]):
            raise ValueError('format')
        return ((-1 if mixed[1] == '-' else 1) * (int(mixed[2]) + Fraction(int(mixed[3]), int(mixed[4]))), var, unit, None)
    if re.fullmatch('[+-]?\\d{1,3}(?:\\.\\d{3})+,\\d+', s):
        s = s.replace('.', '')
    s = s.replace(',', '.')
    s = re.sub('\\s*/\\s*', '/', s)
    if not re.fullmatch('[+-]?\\d+(?:\\.\\d+|/[+-]?\\d+)?', s):
        raise ValueError('format')
    value = Fraction(*map(int, s.split('/'))) if '/' in s else Fraction(s)
    return (value, var, unit, len(s.split('.')[1]) if '.' in s else None)

def numeric(s):
    return parse(s)[0]

def answer_matches(response, expected, *, prompt='', kc=''):
    val, var, unit, places = parse(response)
    exact, ev, eu, _ = parse(expected)
    if not eu:
        m = re.search('\\bin\\s+(' + UNITS + ')(?=\\W|$)', prompt, re.I)
        if m:
            eu = ALIASES.get(m[1].lower(), m[1].lower())
        elif '€' in prompt and (kc in ('pct_01', 'pct_03', 'eco_01', 'eco_03', 'sys_02') or re.search('\\b(?:Preis|Kosten|kostet|Kapital)\\b', prompt, re.I)) and (not re.search('\\b(?:Stückzahl|Wie viele Fahrten|Wie viele Mitglieder|Prozentsatz|prozentual|Wie viel Prozent)\\b', prompt, re.I)):
            eu = '€'
        elif re.search('\\b(?:Prozentsatz|Wie viel Prozent)\\b', prompt, re.I):
            eu = '%'
    if not ev:
        m = re.search('\\b(?:Gib|nach|Bestimme)\\s+([a-zA-Z])\\b(?![-–])', prompt)
        if m:
            ev = m[1]
        elif kc in ('lin_03', 'quad_02', 'sys_01', 'sys_02'):
            ev = 'x'
        elif kc == 'quad_03':
            m = re.search('([xy])-Wert', prompt)
            if m:
                ev = m[1]
    if unit and unit != eu:
        return False
    if var and (not (var == ev or (var == 'L' and ev and (not eu)))):
        return False
    required = re.search('(\\d+)\\s+Nachkommastellen', prompt, re.I)
    if required:
        digits = int(required[1])
        if digits > 12 or (places if places is not None else 0) != digits:
            return False
        scale = 10 ** digits
        scaled = abs(exact) * scale
        rounded = (scaled.numerator * 2 + scaled.denominator) // (2 * scaled.denominator)
        return val == Fraction(rounded if exact >= 0 else -rounded, scale)
    if re.search('\\bals Bruch\\b', prompt, re.I) and places is not None:
        return False
    if val == exact:
        return True
    d = exact.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    required = re.search('(\\d+)\\s+Nachkommastellen', prompt, re.I)
    if required and places != int(required[1]):
        return False
    return bool(places and d != 1 and (abs(val - exact) <= Fraction(1, 2 * 10 ** places)) and (not re.search('\\b(exakt|als Bruch)\\b', prompt, re.I)))
