import json
import logging
import os
import secrets
import threading
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import urllib.error
import urllib.request
from pathlib import Path
import ai_backend

DEFAULT_MODEL = 'gpt-6.1-terra'
DEFAULT_REALTIME = 'gpt-realtime-2.1'
_OLD_DEFAULTS = {'gpt-5.6-terra', 'gpt-realtime-2.1-mini'}
_config_path = None
_remote_path = None
LAN_PORT = 8765
_lan = {'port': 0, 'code': ''}
_fails = {}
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
os.environ.setdefault('AIKI_STUN_URL', 'stun:stun.l.google.com:19302')
from room_v19 import RoomV19 as RoomV11
room = None


def _apply(cfg):
    key = (cfg or {}).get('key', '')
    if key:
        os.environ['OPENAI_API_KEY'] = key
        os.environ['AIKI_ENABLE_API'] = '1'
        os.environ['AIKI_ENABLE_VOICE'] = '1'
        model, realtime = cfg.get('model'), cfg.get('realtime')
        os.environ['AIKI_MODEL'] = DEFAULT_MODEL if not model or model in _OLD_DEFAULTS else model
        os.environ['AIKI_REALTIME_MODEL'] = DEFAULT_REALTIME if not realtime or realtime in _OLD_DEFAULTS else realtime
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
        global _remote_path
        _remote_path = Path(directory) / 'aiki_remote.json'
        _apply(_load())
        room = RoomV11(directory)
        room.restore_snapshot()
        _start_lan(directory)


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
    model, realtime = cfg.get('model'), cfg.get('realtime')
    return json.dumps({'online': bool(key), 'hint': ('sk-…' + key[-4:]) if key else '', 'model': DEFAULT_MODEL if not model or model in _OLD_DEFAULTS else model, 'realtime': DEFAULT_REALTIME if not realtime or realtime in _OLD_DEFAULTS else realtime}, ensure_ascii=False)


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
        data = json.loads(body, parse_constant=_bad_number)
        if isinstance(data, dict) and data.pop('_remote', None):
            return _forward(json.dumps(data, ensure_ascii=False))
        result = room.handle(data)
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


# ---------- Mehrere Geräte im selben WLAN ----------
# Das Lehrer-Gerät ist der Lernraum. Schüler-Geräte schicken ihre Anfragen dorthin.

def _write_json(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data), encoding='utf-8')
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def _start_lan(directory):
    code_file = Path(directory) / 'aiki_lan.json'
    try:
        code = json.loads(code_file.read_text(encoding='utf-8'))['code']
    except (OSError, ValueError, KeyError, TypeError):
        code = ''
    if not (isinstance(code, str) and len(code) == 4 and code.isdigit()):
        code = '%04d' % secrets.randbelow(10000)
        try:
            _write_json(code_file, {'code': code})
        except OSError:
            pass
    _lan['code'] = code
    for port in range(LAN_PORT, LAN_PORT + 5):
        try:
            srv = ThreadingHTTPServer(('0.0.0.0', port), _LanHandler)
        except OSError:
            continue
        srv.daemon_threads = True
        _lan['port'] = port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return


def lan_info():
    return json.dumps({'port': _lan['port'], 'code': _lan['code']})


def _hello():
    info = json.loads(student_list())
    info['online'] = ai_backend.enabled()
    return info


class _LanHandler(BaseHTTPRequestHandler):
    server_version = 'AIKI'
    sys_version = ''

    def setup(self):
        self.request.settimeout(100)
        super().setup()

    def log_message(self, *args):
        pass

    def _send(self, data, status=200):
        b = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def _code_ok(self):
        ip = self.client_address[0]
        now = time.monotonic()
        tries = [t for t in _fails.get(ip, []) if now - t < 600]
        _fails[ip] = tries
        if len(tries) >= 15:
            return False
        if secrets.compare_digest(self.headers.get('X-AIKI-Code', ''), _lan['code']):
            return True
        tries.append(now)
        return False

    def do_GET(self):
        if self.path != '/hello':
            return self._send({'error': 'Nicht gefunden'}, 404)
        if not self._code_ok():
            return self._send({'error': 'Falscher Code.'}, 403)
        self._send(_hello())

    def do_POST(self):
        if self.path != '/api':
            return self._send({'error': 'Nicht gefunden'}, 404)
        if not self._code_ok():
            return self._send({'ok': False, 'error': 'Falscher Code.'}, 403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            n = -1
        if n < 0 or n >= 1100000:
            return self._send({'ok': False, 'error': 'Die Anfrage ist zu groß.'}, 413)
        body = self.rfile.read(n).decode('utf-8', 'replace')
        try:
            data = json.loads(body, parse_constant=_bad_number)
            if isinstance(data, dict):
                data.pop('_remote', None)
            body = json.dumps(data, ensure_ascii=False)
        except ValueError:
            pass
        self._send(request(body).encode('utf-8'))


def _remote():
    try:
        r = json.loads(_remote_path.read_text(encoding='utf-8'))
        return r if r.get('host') and r.get('code') else None
    except (OSError, ValueError, AttributeError):
        return None


def _http(method, path, body=None, timeout=10, target=None):
    r = target or _remote()
    if not r:
        raise ValueError('Noch nicht mit dem Lehrer-Gerät verbunden.')
    host = r['host'] if ':' in r['host'] else r['host'] + ':' + str(LAN_PORT)
    req = urllib.request.Request('http://' + host + path, data=body.encode('utf-8') if body is not None else None, headers={'X-AIKI-Code': r['code'], 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        if e.code == 403:
            raise ValueError('Der Code stimmt nicht.') from None
        raise ValueError(f'Lehrer-Gerät meldet Fehler {e.code}.') from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError('Lehrer-Gerät nicht erreichbar. Ist die App dort offen und seid ihr im selben WLAN?') from None


def _forward(body):
    try:
        slow = any(k in body for k in ('"voice_connect"', '"ink_analyze"', '"ink_final"', '"ai_hint"', '"teacher_ai"', '"hint_step"', '"explain_ai"'))
        return _http('POST', '/api', body, timeout=95 if slow else 20)
    except ValueError as e:
        return json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False)


def connect(body):
    try:
        data = json.loads(body)
        if data.get('remove'):
            try:
                _remote_path.unlink()
            except OSError:
                pass
            return json.dumps({'connected': False})
        host = str(data.get('host', '')).strip().replace(' ', '')
        code = str(data.get('code', '')).strip()
        if not host or len(host) > 60 or any(c not in '0123456789.:abcdefABCDEF' for c in host):
            raise ValueError('Bitte die Adresse vom Lehrer-Gerät eintippen, z. B. 192.168.178.23.')
        if not (len(code) == 4 and code.isdigit()):
            raise ValueError('Der Code hat 4 Ziffern.')
        target = {'host': host, 'code': code}
        info = json.loads(_http('GET', '/hello', target=target, timeout=6))
        _write_json(_remote_path, target)
        info['connected'] = True
        info['host'] = host
        return json.dumps(info, ensure_ascii=False)
    except ValueError as e:
        return json.dumps({'connected': False, 'error': str(e)}, ensure_ascii=False)


def remote_hello():
    r = _remote()
    if not r:
        return json.dumps({'connected': False})
    try:
        info = json.loads(_http('GET', '/hello', timeout=5))
        info['connected'] = True
        info['host'] = r['host']
        return json.dumps(info, ensure_ascii=False)
    except ValueError as e:
        return json.dumps({'connected': False, 'saved': True, 'host': r['host'], 'error': str(e)}, ensure_ascii=False)


# ---------- Verbindung zu OpenAI testen (Lehrer-Knopf) ----------
REALTIME_CHOICES = ('gpt-realtime-2.1', 'gpt-realtime-2', 'gpt-realtime-1.5', 'gpt-realtime')
TEXT_CHOICES = ('gpt-6.1-terra', 'gpt-6.1-sol', 'gpt-5.4', 'gpt-4.1')


def _openai(method, path, payload=None, timeout=25):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request('https://api.openai.com/v1' + path, data=data, headers={'Authorization': 'Bearer ' + os.environ.get('OPENAI_API_KEY', ''), 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, ''
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read(4000).decode('utf-8', 'replace')).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        return e.code, msg[:200]
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, 'Kein Internet.'


def _save_models(text=None, realtime=None):
    cfg = _load()
    if text:
        cfg['model'] = text
    if realtime:
        cfg['realtime'] = realtime
    _write_json(_config_path, cfg)
    _apply(cfg)


def test_online():
    lines = []
    cfg = _load()
    if not cfg.get('key'):
        return json.dumps({'ok': False, 'lines': ['Kein Schlüssel gespeichert.']}, ensure_ascii=False)
    code, msg = _openai('GET', '/models', timeout=15)
    if code == 0:
        return json.dumps({'ok': False, 'lines': ['Kein Internet auf diesem Handy.']}, ensure_ascii=False)
    if code == 401:
        return json.dumps({'ok': False, 'lines': ['Der Schlüssel ist falsch oder gelöscht. Neuen Schlüssel bei OpenAI erstellen.']}, ensure_ascii=False)
    if code != 200:
        return json.dumps({'ok': False, 'lines': [f'OpenAI antwortet mit Fehler {code}: {msg}']}, ensure_ascii=False)
    lines.append('✓ Schlüssel stimmt.')
    from types import SimpleNamespace
    import ink_voice
    task = SimpleNamespace(prompt='Löse 2x = 6.', solution='x = 3', kc='', id='test', answer='3')
    voice_ok = ''
    last = ''
    for model in (os.environ.get('AIKI_REALTIME_MODEL', DEFAULT_REALTIME),) + REALTIME_CHOICES:
        os.environ['AIKI_REALTIME_MODEL'] = model
        session = ink_voice.session_config(task, '')
        code, msg = _openai('POST', '/realtime/client_secrets', {'session': session})
        if code == 200:
            voice_ok = model
            break
        last = f'{code}: {msg}'
        if code in (401, 429):
            break
    if voice_ok:
        _save_models(realtime=voice_ok)
        lines.append('✓ AIKI-Stimme geht (' + voice_ok + ').')
    else:
        if '429' in last[:3]:
            lines.append('✗ Stimme: Kein Guthaben bei OpenAI. Unter platform.openai.com → Billing Guthaben aufladen.')
        else:
            lines.append('✗ Stimme geht nicht. OpenAI sagt: ' + last)
    text_ok = ''
    for model in (os.environ.get('AIKI_MODEL', DEFAULT_MODEL),) + TEXT_CHOICES:
        code, msg = _openai('POST', '/responses', {'model': model, 'input': 'Antworte nur mit ok.', 'max_output_tokens': 64})
        if code == 200:
            text_ok = model
            break
        last = f'{code}: {msg}'
        if code in (401, 429):
            break
    if text_ok:
        _save_models(text=text_ok)
        lines.append('✓ Blatt prüfen geht (' + text_ok + ').')
    else:
        lines.append('✗ Blatt prüfen geht nicht. OpenAI sagt: ' + last)
    return json.dumps({'ok': bool(voice_ok and text_ok), 'lines': lines}, ensure_ascii=False)
