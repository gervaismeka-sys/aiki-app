import json
import logging
import os
from pathlib import Path
from room_v14 import RoomV14 as RoomV11
room = None

def initialize(directory):
    global room
    if room is None:
        os.environ['AIKI_ENABLE_API'] = '0'
        os.environ['AIKI_ENABLE_VOICE'] = '0'
        os.environ.pop('OPENAI_API_KEY', None)
        Path(directory).mkdir(parents=True, exist_ok=True)
        room = RoomV11(directory)
        room.restore_snapshot()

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
