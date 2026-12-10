import json
import logging
import os
import urllib.error
import urllib.request
from pathlib import Path
import ai_backend

DEFAULT_MODEL = 'gpt-5.6-terra'
DEFAULT_REALTIME = 'gpt-realtime-2.1-mini'
_config_path = None
_original_call = ai_backend._call


def _online_transport(payload):
    model = payload.get('model', '')
    payload['max_output_tokens'] = max(payload.get('max_output_tokens', 1200), 4000)
    if model.startswith(('gpt-5', 'gpt-6', 'o')):
        payload['reasoning'] = {'effort': 'low'}
    req = urllib.request.Request(ai_backend.BASE, data=json.dumps(payload).encode('utf-8'), headers={'Authorization': 'Bearer ' + os.environ['OPENAI_API_KEY'], 'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            detail = json.load(e).get('error', {}).get('message', '')[:160]
        except Exception:
            detail = ''
        raise ValueError(f'KI-Anfrage fehlgeschlagen (HTTP {e.code}). {detail}'.strip()) from None
    except (urllib.error.URLError, TimeoutError):
        raise ValueError('Keine Internetverbindung zur KI. Lokales Üben geht weiter.') from None


def _call(kind, content, schema, instructions, transport=None):
    if transport is None:
        if not ai_backend.enabled():
            raise ValueError('KI-Schnittstelle ist nicht aktiviert.')
        transport = _online_transport
    return _original_call(kind, content, schema, instructions, transport)


ai_backend._call = _call
from room_v14 import RoomV14 as RoomV11
room = None


def _apply(cfg):
    key = (cfg or {}).get('key', '')
    if key:
        os.environ['OPENAI_API_KEY'] = key
        os.environ['AIKI_ENABLE_API'] = '1'
        os.environ['AIKI_ENABLE_VOICE'] = '1'
        os.environ['AIKI_MODEL'] = cfg.get('model') or DEFAULT_MODEL
        os.environ['AIKI_REALTIME_MODEL'] = cfg.get('realtime') or DEFAULT_REALTIME
    else:
        os.environ['AIKI_ENABLE_API'] = '0'
        os.environ['AIKI_ENABLE_VOICE'] = '0'
        os.environ.pop('OPENAI_API_KEY', None)


def _load():
    try:
        return json.loads(_config_path.read_text(encoding='utf-8'))
    except (OSError, ValueError, AttributeError):
        return {}


def initialize(directory):
    global room, _config_path
    if room is None:
        Path(directory).mkdir(parents=True, exist_ok=True)
        _config_path = Path(directory) / 'aiki_online.json'
        _apply(_load())
        room = RoomV11(directory)
        room.restore_snapshot()


def configure(body):
    try:
        data = json.loads(body)
        key = str(data.get('key', '')).strip()
        if key and (not key.startswith('sk-') or len(key) > 300 or any(c.isspace() for c in key)):
            raise ValueError('Der Schlüssel muss mit „sk-“ beginnen.')
        cfg = _load()
        if data.get('remove'):
            cfg = {}
        else:
            if key:
                cfg['key'] = key
            for field in ('model', 'realtime'):
                value = str(data.get(field, '')).strip()
                if value:
                    if len(value) > 80 or any(c.isspace() for c in value):
                        raise ValueError('Modellname ungültig.')
                    cfg[field] = value
        tmp = _config_path.with_suffix('.tmp')
        tmp.write_text(json.dumps(cfg), encoding='utf-8')
        os.chmod(tmp, 0o600)
        os.replace(tmp, _config_path)
        _apply(cfg)
        return online_status()
    except ValueError as e:
        return json.dumps({'error': str(e)}, ensure_ascii=False)


def online_status():
    cfg = _load()
    key = cfg.get('key', '')
    return json.dumps({'online': bool(key), 'hint': ('sk-…' + key[-4:]) if key else '', 'model': cfg.get('model') or DEFAULT_MODEL, 'realtime': cfg.get('realtime') or DEFAULT_REALTIME}, ensure_ascii=False)


def teacher_token():
    return room.admin


def student_list():
    from curriculum import TOPICS
    with room.lock:
        students = [{'alias': s['alias'], 'token': s['token'], 'topic': TOPICS[s['topic']][0]} for s in room.students.values()]
        return json.dumps({'active': room.phase() == 'active', 'students': students}, ensure_ascii=False)


def request(body):
    try:
        if len(body.encode('utf-8')) >= 1100000:
            raise ValueError('Die Anfrage ist zu groß.')
        result = room.handle(json.loads(body, parse_constant=_bad_number))
        return json.dumps({'ok': True, 'data': result}, ensure_ascii=False, allow_nan=False)
    except (ValueError, PermissionError, TypeError, KeyError) as e:
        return json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False)
    except RecursionError:
        return json.dumps({'ok': False, 'error': 'Anfrage zu tief verschachtelt.'})
    except Exception:
        logging.exception('Fehler im lokalen Lernraum')
        return json.dumps({'ok': False, 'error': 'Lokaler Fehler. Bitte versuche es erneut.'})


def _bad_number(_):
    raise ValueError('Ungültige JSON-Zahl.')
