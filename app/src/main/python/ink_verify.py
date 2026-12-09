import ast
import re
from fractions import Fraction as F
_REPL = {'−': '-', '–': '-', '·': '*', '×': '*', '÷': '/', ':': '/', ',': '.', ' ': '', '⋅': '*'}
_ARROW = re.compile('^(⇔|<=>|<==>|=>|⇒|->|→|\\\\iff)\\s*')
_SET = re.compile('^(?:L|IL|𝕃)\\s*=\\s*(.*)$')
_ALL = {'ℝ', 'R', 'IR', 'Q', 'ℚ', 'IQ', 'ℝ}', '{ℝ}'}
_EMPTY = {'{}', '∅', '{∅}', 'Ø', '{Ø}', '{ }'}

def _norm(text):
    for k, v in _REPL.items():
        text = text.replace(k, v)
    return text

def affine(text):
    text = _norm(text.strip())
    if not text or len(text) > 120 or (not re.fullmatch('[0-9x+*/().-]+', text)):
        raise ValueError('unsupported')
    text = re.sub('(?<=[0-9x)])(?=[x(])', '*', text)
    text = re.sub('(?<=[)])(?=[0-9])', '*', text)
    node = ast.parse(text, mode='eval')
    if sum((1 for _ in ast.walk(node))) > 65:
        raise ValueError('too complex')

    def walk(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return (F(0), F(ast.get_source_segment(text, n)))
        if isinstance(n, ast.Name) and n.id == 'x':
            return (F(1), F(0))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            a, b = walk(n.operand)
            return (-a, -b) if isinstance(n.op, ast.USub) else (a, b)
        if isinstance(n, ast.BinOp):
            a, b = walk(n.left)
            c, d = walk(n.right)
            if isinstance(n.op, ast.Add):
                return (a + c, b + d)
            if isinstance(n.op, ast.Sub):
                return (a - c, b - d)
            if isinstance(n.op, ast.Mult) and (not (a and c)):
                return (a * d + b * c, b * d)
            if isinstance(n.op, ast.Div) and (not c) and d:
                return (a / d, b / d)
        raise ValueError('unsupported')
    return walk(node.body)

def _solution(a, b):
    return ('one', -b / a) if a else ('all',) if not b else ('none',)

def sides(line):
    line = line.split('|', 1)[0].strip()
    left, right = line.split('=')
    return (affine(left), affine(right))

def check_operation(before, after, operation):
    op = _norm(operation.strip())
    if not op or op[0] not in '+-*/':
        return None
    try:
        term = affine(op[1:])
        a, b = sides(before)
        c, d = sides(after)
        if op[0] in '+-':
            sign = 1 if op[0] == '+' else -1
            transform = lambda v: (v[0] + sign * term[0], v[1] + sign * term[1])
        elif term[0] or not term[1]:
            return False if not term[0] else None
        else:
            factor = term[1] if op[0] == '*' else 1 / term[1]
            transform = lambda v: (v[0] * factor, v[1] * factor)
        expected = (transform(a), transform(b))
        return expected == (c, d) or expected == (d, c)
    except (ValueError, SyntaxError, ZeroDivisionError):
        return None

def equation(line):
    line = line.split('|', 1)[0].strip()
    if line.count('=') != 1:
        raise ValueError('not an equation')
    left, right = line.split('=')
    a, b = affine(left)
    c, d = affine(right)
    return _solution(a - c, b - d)

def _solved_form(line):
    line = line.split('|', 1)[0].strip()
    left, right = line.split('=')
    (a, b), (c, d) = (affine(left), affine(right))
    if (a, b) == (1, 0) and c == 0:
        return True
    if (c, d) == (1, 0) and a == 0:
        return True
    return a == 0 and c == 0

def solution_set(text):
    t = text.strip().replace(' ', '').rstrip('.')
    if t in _EMPTY:
        return ('none',)
    if t in _ALL:
        return ('all',)
    m = re.fullmatch('\\{([^{}]+)\\}', t)
    if not m:
        raise ValueError('unsupported set')
    inner = m.group(1)
    if inner.startswith('x=') or inner.startswith('x|'):
        raise ValueError('unsupported set')
    a, b = affine(inner)
    if a:
        raise ValueError('unsupported set')
    return ('one', b)

def _clean(line):
    line = _ARROW.sub('', line.strip())
    return line.strip()

def _diagnose(prev_text, prev, cur_text, cur):
    (l0, r0), (l1, r1) = (prev, cur)
    dl = (l0[0] - l1[0], l0[1] - l1[1])
    dr = (r0[0] - r1[0], r0[1] - r1[1])
    if '(' in prev_text.split('|')[0] and '(' not in cur_text.split('|')[0]:
        return ('klammer', 'Prüfe das Ausmultiplizieren: Wird wirklich jeder Summand in der Klammer mit dem Faktor multipliziert?')
    if dl == (-dr[0], -dr[1]) and dl != (0, 0):
        return ('vorzeichen', 'Schau auf das Vorzeichen: Hast du auf beiden Seiten wirklich dieselbe Rechnung durchgeführt?')
    if (dl == (0, 0)) != (dr == (0, 0)):
        return ('eine_seite', 'Hast du die Umformung auf beiden Seiten der Gleichung durchgeführt?')
    if l1 == (1, 0) and r1[0] == 0 and (l0[0] not in (0, 1)) and (r0[0] == 0) and r0[1] and r1[1]:
        if r1[1] == l0[0] / (r0[1] - l0[1]):
            return ('division', 'Prüfe die Division: Was steht im Zähler, was im Nenner?')
    for k in (l0[0], l0[1], r0[1]):
        if k and l1 == (l0[0] / k if l0[0] else 0, l0[1] / k) and (r1 != (r0[0] / k, r0[1] / k)):
            return ('eine_seite', 'Hast du die Umformung auf beiden Seiten der Gleichung durchgeführt?')
    return ('allgemein', 'Vergleiche diesen Rechenschritt mit der vorherigen Gleichung. Bleibt die Lösungsmenge gleich?')

def check_lines(prompt, transcription):
    candidates = re.findall('[0-9x() +*/.−·×÷:,\\-]+=[0-9x() +*/.−·×÷:,\\-]+', prompt)
    if len(candidates) != 1 or '?' in transcription or len(transcription) > 2400:
        return None
    try:
        original = equation(candidates[0].strip().lstrip(':').strip().rstrip('.'))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return None
    lines = [_clean(x) for x in transcription.splitlines()]
    combined = []
    for line in lines:
        if not line:
            continue
        if line.startswith('|'):
            if not combined or '|' in combined[-1]:
                return None
            combined[-1] += ' ' + line
        else:
            combined.append(line)
    lines = combined
    if not lines or len(lines) > 25:
        return None
    previous = original
    finished = False
    last = lines[-1]
    for i, line in enumerate(lines):
        m = _SET.match(line.split('|', 1)[0].strip())
        try:
            if m:
                current = solution_set(m.group(1))
                if i != len(lines) - 1:
                    return None
                finished = True
            else:
                current = equation(line)
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
            return None
        if i and (not m) and (current == previous) and ('|' in lines[i - 1]):
            operation = lines[i - 1].split('|', 1)[1]
            checked = check_operation(lines[i - 1], line, operation)
            if checked is False:
                return {'state': 'error', 'confidence': 'high', 'observed': lines[i - 1] + ' → ' + line, 'hint': 'Prüfe deine Umformungsanweisung. Wurde genau diese Operation auf beiden Seiten durchgeführt?', 'teacher_summary': 'Angegebene Umformung passt nicht zum nächsten Schritt.', 'verification': 'symbolic_transcription', 'error_kind': 'notation'}
            if checked is None:
                return None
        if current != previous:
            hint = 'Schau dir deine Lösungsmenge noch einmal an. Passt sie zur letzten Gleichung?' if m else 'Vergleiche diesen Rechenschritt mit der vorherigen Gleichung. Bleibt die Lösungsmenge gleich?'
            kind = 'loesungsmenge' if m else 'allgemein'
            if not m:
                before = lines[i - 1] if i else candidates[0]
                try:
                    kind, hint = _diagnose(before, sides(before), line, sides(line))
                except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
                    pass
            return {'state': 'error', 'confidence': 'high', 'observed': line, 'hint': hint, 'teacher_summary': 'Transkribierter Schritt verändert die Lösungsmenge: ' + line, 'error_kind': kind, 'verification': 'symbolic_transcription'}
        previous = current
    if not finished:
        try:
            finished = _solved_form(last)
        except (ValueError, SyntaxError, ZeroDivisionError):
            finished = False
    if not finished:
        return {'state': 'incomplete', 'confidence': 'high', 'observed': last, 'hint': '', 'teacher_summary': 'Bisherige Schritte sind äquivalent, die Lösung ist aber noch nicht zu Ende gerechnet.', 'verification': 'symbolic_transcription'}
    return {'state': 'correct', 'confidence': 'high', 'observed': last, 'hint': '', 'teacher_summary': 'Transkribierte lineare Gleichungen haben dieselbe Lösungsmenge. Schriftlesung bleibt zu prüfen.', 'verification': 'symbolic_transcription'}
