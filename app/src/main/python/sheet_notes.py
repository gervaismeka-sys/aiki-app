import re
from fractions import Fraction
KINDS = ('kreis', 'unterstreichen', 'haken', 'text', 'pfeil')
MAX_NOTES = 12
MAX_TEXT = 90
_CTRL = re.compile('[\\x00-\\x1f\\x7f​-‏‪-‮⁦-⁩]')

def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError('Ungültige Position.')
    v = float(v)
    if not 0.0 <= v <= 1.0:
        raise ValueError('Position außerhalb des Blatts.')
    return round(v, 4)

def clean_text(text):
    if text is None:
        return ''
    if not isinstance(text, str):
        raise ValueError('Ungültiger Notiztext.')
    text = _CTRL.sub('', text).strip()
    if len(text) > MAX_TEXT:
        raise ValueError('Notiz zu lang (höchstens 90 Zeichen).')
    return text

def clean_lines(lines):
    out = []
    if not isinstance(lines, list):
        return out
    for item in lines[:30]:
        try:
            text = item['text']
            left, top, right, bottom = (_num(item[k]) for k in ('left', 'top', 'right', 'bottom'))
        except (KeyError, TypeError, ValueError):
            continue
        if not isinstance(text, str) or not text.strip() or right <= left or (bottom <= top):
            continue
        out.append({'text': _CTRL.sub('', text)[:200], 'left': left, 'top': top, 'right': right, 'bottom': bottom})
    return out

def reveals_answer(text, task):
    if not text or task is None:
        return False
    try:
        from engine import numeric
        answer = numeric(task.answer)
    except (ValueError, ZeroDivisionError, AttributeError, TypeError):
        return False
    norm = text.replace('−', '-').replace(',', '.')
    for m in re.finditer('=\\s*\\{?\\s*(-?\\d+(?:\\.\\d+)?(?:/\\d+)?)', norm):
        try:
            if Fraction(m.group(1)) == answer:
                return True
        except (ValueError, ZeroDivisionError):
            continue
    return False

def make_note(kind, left, top, right, bottom, text='', source='check', now=0.0, task=None):
    if kind not in KINDS:
        raise ValueError('Unbekannte Notizart.')
    if source not in ('check', 'voice'):
        raise ValueError('Unbekannte Notizquelle.')
    left, top, right, bottom = (_num(v) for v in (left, top, right, bottom))
    if right < left or bottom < top:
        raise ValueError('Ungültiger Bereich.')
    text = clean_text(text)
    if kind == 'text' and (not text):
        raise ValueError('Textnotiz ohne Text.')
    if reveals_answer(text, task):
        raise ValueError('Die Notiz würde das Ergebnis verraten. Gib einen Denkanstoß.')
    return {'kind': kind, 'left': left, 'top': top, 'right': right, 'bottom': bottom, 'text': text, 'source': source, 'at': now}

def _squash(s):
    return re.sub('\\s+', '', (s or '').replace('−', '-').replace('–', '-')).lower()

def find_line(lines, observed):
    obs = _squash(observed)
    if not obs:
        return -1
    for i, ln in enumerate(lines):
        if _squash(ln['text']) == obs:
            return i
    base = obs.split('|')[0]
    if base:
        for i, ln in enumerate(lines):
            if _squash(ln['text']).split('|')[0] == base:
                return i
    note = obs[obs.index('|'):] if '|' in obs else ''
    if note and len(note) > 1:
        for i, ln in enumerate(lines):
            if note in _squash(ln['text']):
                return i
    return -1

def _beside(ln, text, source, now, task):
    h = max(0.03, min(0.08, ln['bottom'] - ln['top']))
    if ln['right'] <= 0.58:
        return make_note('text', min(0.99, ln['right'] + 0.04), ln['top'], 0.99, min(1.0, ln['top'] + h), text, source, now, task)
    top = min(0.95, ln['bottom'] + 0.01)
    return make_note('text', max(0.0, ln['left']), top, 0.99, min(1.0, top + h), text, source, now, task)

def notes_from_check(result, lines, now=0.0, task=None):
    if not result or not lines or result.get('verification') != 'symbolic_transcription':
        return []
    state = result.get('state')
    notes = []
    try:
        if state == 'error':
            i = find_line(lines, result.get('observed', ''))
            if i < 0:
                return []
            ln = lines[i]
            pad = 0.012
            notes.append(make_note('kreis', max(0.0, ln['left'] - pad), max(0.0, ln['top'] - pad), min(1.0, ln['right'] + pad), min(1.0, ln['bottom'] + pad), '', 'check', now, task))
            if result.get('hint'):
                hint = result['hint']
                if len(hint) > MAX_TEXT:
                    hint = hint[:MAX_TEXT - 1].rsplit(' ', 1)[0] + '…'
                notes.append(_beside(ln, hint, 'check', now, task))
        elif state == 'correct':
            ln = lines[-1]
            x = min(0.95, ln['right'] + 0.03)
            notes.append(make_note('haken', x, ln['top'], min(1.0, x + 0.05), ln['bottom'], '', 'check', now, task))
    except ValueError:
        return []
    return notes

def note_from_voice(args, lines, now=0.0, task=None):
    if not isinstance(args, dict):
        raise ValueError('Ungültiger Werkzeugaufruf.')
    kind = args.get('art')
    line = args.get('zeile', 0)
    text = clean_text(args.get('text', ''))
    if kind not in KINDS:
        raise ValueError('Unbekannte Notizart.')
    if isinstance(line, bool) or not isinstance(line, int) or line < 0 or (line > len(lines)):
        raise ValueError('Diese Zeile gibt es auf dem Blatt nicht.')
    if line == 0:
        if kind != 'text':
            raise ValueError('Ohne Zeile ist nur eine Textnotiz möglich.')
        top = min(0.92, max((ln['bottom'] for ln in lines), default=0.05) + 0.04)
        return make_note('text', 0.06, top, 0.94, min(1.0, top + 0.06), text, 'voice', now, task)
    ln = lines[line - 1]
    if kind == 'text':
        return _beside(ln, text, 'voice', now, task)
    if kind == 'haken':
        x = min(0.95, ln['right'] + 0.03)
        return make_note('haken', x, ln['top'], min(1.0, x + 0.05), ln['bottom'], text, 'voice', now, task)
    if kind == 'pfeil':
        x = min(0.97, ln['right'] + 0.02)
        mid = (ln['top'] + ln['bottom']) / 2
        return make_note('pfeil', x, mid, min(1.0, x + 0.12), min(1.0, mid + 0.04), text, 'voice', now, task)
    pad = 0.012
    return make_note(kind, max(0.0, ln['left'] - pad), max(0.0, ln['top'] - pad), min(1.0, ln['right'] + pad), min(1.0, ln['bottom'] + pad), text, 'voice', now, task)

def merge(existing, new, keep_sources=('voice',)):
    kept = [n for n in existing if n.get('source') in keep_sources]
    out = kept + list(new)
    return out[-MAX_NOTES:]
