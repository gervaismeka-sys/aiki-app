import threading, copy, json, os, tempfile, hashlib, logging, re
from pathlib import Path
SNAPSHOT = 'laufender_termin_v12.snapshot'
LOG = logging.getLogger(__name__)
from contextvars import ContextVar
from room_v10 import RoomV10
from image_validation import validate_png
_read_scope = ContextVar('aiki_read_scope', default=None)
_teacher_view = ContextVar('aiki_teacher_view', default=False)
EXTERNAL = frozenset(('ai_hint', 'teacher_ai', 'ink_analyze', 'ink_final', 'voice_connect'))
LIMITS = {'ai_hint': 40, 'teacher_ai': 40, 'ink_final': 30}

class RoomV11(RoomV10):
    require_paper_consent = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.external_slots = threading.BoundedSemaphore(6)
        self.external_inflight = set()
        self._snapshot_digest = None
        self._calls_digest = None

    def _profile(self, s):
        scope = _read_scope.get()
        if scope is None:
            return super()._profile(s)
        sid = s['id']
        if sid not in scope['profiles']:
            scope['profiles'][sid] = super()._profile(s)
        return scope['profiles'][sid]

    def _task(self, s, p):
        scope = _read_scope.get()
        if scope is None:
            return super()._task(s, p)
        key = (s['id'], s['topic'], s['mode'])
        if key not in scope['tasks']:
            scope['tasks'][key] = super()._task(s, p)
        return scope['tasks'][key]

    def _overview(self):
        token = _teacher_view.set(True)
        try:
            out = super()._overview()
            for student in out['students']:
                profile = self._profile(self.students[student['id']])
                last = next((x for x in reversed(profile.session_history) if x.get('kind') == 'ink_error'), None)
                student['last_ink_error_kind'] = last.get('error_kind') if last else None
            return out
        finally:
            _teacher_view.reset(token)

    def _review_view(self, items):
        if _teacher_view.get():
            return [{k: v for k, v in item.items() if k != 'ink'} for item in items]
        return super()._review_view(items)

    @property
    def snapshot_path(self):
        return Path(self.directory) / SNAPSHOT

    def drop_snapshot(self):
        with self.lock:
            self.snapshot_path.unlink(missing_ok=True)
            self._snapshot_digest = None

    @property
    def calls_path(self):
        return Path(self.directory) / 'offene_sprachverbindungen_v13.json'

    def _save_call_journal(self):
        ids = sorted({c['id'] for c in self.voice_calls.values()} | set(self.pending_hangups))
        ids = [cid for cid in ids if isinstance(cid, str) and re.fullmatch('rtc_[A-Za-z0-9_-]{1,160}', cid)]
        data = json.dumps(ids, separators=(',', ':')).encode()
        digest = hashlib.sha256(data).digest()
        if digest == self._calls_digest:
            return
        self.calls_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.calls_path.parent, prefix='.calls-')
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.calls_path)
            if os.name == 'posix':
                fd = os.open(self.calls_path.parent, os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        self._calls_digest = digest

    def _restore_call_journal(self):
        try:
            if not self.calls_path.exists():
                return
            if self.calls_path.stat().st_size > 1000000:
                raise ValueError('journal size')
            ids = json.loads(self.calls_path.read_bytes())
            if not isinstance(ids, list) or any((not isinstance(cid, str) or not re.fullmatch('rtc_[A-Za-z0-9_-]{1,160}', cid) for cid in ids)):
                raise ValueError('journal format')
            for cid in ids:
                self.pending_hangups[cid] = self.clock()
        except (ValueError, TypeError, OSError):
            LOG.warning('Sprachverbindungsjournal ungültig; manuelle Anbieterprüfung erforderlich.')

    def _connect(self, d):
        try:
            return super()._connect(d)
        finally:
            with self.lock:
                self._save_call_journal()

    def sweep_voice(self, force=False):
        super().sweep_voice(force)
        with self.lock:
            self._save_call_journal()

    def save_snapshot(self):
        with self.lock:
            self._save_call_journal()
            if self.phase() == 'closed':
                self.drop_snapshot()
                return False
            students = copy.deepcopy(self.students)
            for student in students.values():
                student['voice_pending'] = False
                student['last_seen'] = 0
                b = student.get('paper')
                if b:
                    b.update(voice_open=False, analyzing=False, call=None, voice_continued=False)
            data = json.dumps(dict(format=2, students=students, end=self.end, review_end=self.review_end, start=self.start, active=self.active, generation=self.generation, voice_call_ids=sorted({c['id'] for c in self.voice_calls.values()} | set(self.pending_hangups))), ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(',', ':')).encode()
            if len(data) > 150000000:
                raise ValueError('Lerntermin-Sicherung zu groß. Bitte Termin kontrolliert beenden und Daten sichern.')
            digest = hashlib.sha256(data).digest()
            if digest == self._snapshot_digest:
                return False
            self.snapshot_path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.snapshot_path.parent, prefix='.snapshot-')
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.snapshot_path)
                if os.name == 'posix':
                    fd = os.open(self.snapshot_path.parent, os.O_RDONLY)
                    try:
                        os.fsync(fd)
                    finally:
                        os.close(fd)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            self._snapshot_digest = digest
            return True

    def restore_snapshot(self):
        with self.lock:
            self._restore_call_journal()
            if not self.snapshot_path.exists():
                return False
            try:
                if self.snapshot_path.stat().st_size > 150000000:
                    raise ValueError('snapshot size')
                state = json.loads(self.snapshot_path.read_bytes())
                students = state['students']
                gen = state['generation']
                for cid in state.get('voice_call_ids', []):
                    if isinstance(cid, str) and re.fullmatch('rtc_[A-Za-z0-9_-]{1,160}', cid):
                        self.pending_hangups[cid] = self.clock()
                if state['format'] != 2 or not isinstance(students, dict) or len(students) > 12 or (type(gen) != int) or (not state['active']) or (not state['start'] <= state['end'] <= state['review_end']) or (self.clock() >= state['review_end']):
                    raise ValueError('snapshot invalid or expired')
                from engine import valid_id
                for sid, student in students.items():
                    if valid_id(sid) != student['id'] or not isinstance(student['token'], str) or (not (Path(self.directory) / f'{sid}.json').is_file()):
                        raise ValueError('profile invalid')
                    required = {'id', 'token', 'alias', 'topic', 'mode', 'goal', 'status', 'count', 'correct', 'messages', 'feedback', 'request', 'last_seen', 'interests', 'notes', 'review', 'last_work', 'suggestion', 'version'}
                    if not required <= student.keys():
                        raise ValueError('incomplete student')
                    student['voice_pending'] = False
                    student['last_seen'] = 0
                    b = student.get('paper')
                    if b:
                        if not isinstance(b['key'], list) or len(b['key']) != 3:
                            raise ValueError('paper invalid')
                        b['key'] = tuple(b['key'])
                        b.update(voice_open=False, analyzing=False, call=None, voice_continued=False)
                    student.pop('external_consent_generation', None)
                    if b:
                        b['consent'] = False
                self.students = students
                self.end = state['end']
                self.review_end = state['review_end']
                self.start = state['start']
                self.active = True
                self.generation = gen
                self.voice_calls.clear()
                self._snapshot_digest = None
                return True
            except (ValueError, TypeError, KeyError, OSError, AttributeError):
                LOG.warning('Lerntermin-Schnappschuss ungültig oder abgelaufen.')
                self.drop_snapshot()
                return False

    def handle(self, d):
        result = self._handle_guarded(d)
        if d.get('action') not in ('overview', 'state', 'topics', 'saved_profiles', 'profile_export', 'review_ink', 'rtc_config', 'voice_context'):
            self.save_snapshot()
        return result

    def _handle_guarded(self, d):
        if not isinstance(d, dict) or not isinstance(d.get('action'), str):
            raise ValueError('Ungültige Anfrage.')
        action = d['action']
        if action in ('overview', 'state'):
            with self.lock:
                token = _read_scope.set({'profiles': {}, 'tasks': {}})
                try:
                    return super().handle(d)
                finally:
                    _read_scope.reset(token)
        if action == 'review_ink':
            with self.lock:
                self._teacher(d)
                if self.phase() == 'closed':
                    raise ValueError('Nachbereitung abgeschlossen.')
                s = self.students.get(d.get('id'))
                idx = d.get('index')
                if not s or type(idx) is not int or (not 0 <= idx < len(s['review'])):
                    raise ValueError('Rechenblatt nicht gefunden.')
                item = s['review'][idx]
                return {'task': item['task'], 'image': item.get('ink', ''), 'index': idx}
        if action in ('ink_save', 'ink_annotate'):
            with self.lock:
                self._active()
                if action == 'ink_save':
                    s = self._student(d)
                else:
                    self._teacher(d)
                    s = self.students.get(d.get('id'))
                    if not s:
                        raise ValueError('Schüler nicht gefunden.')
                b = self._paper(s)
                field, rev = ('image', 'rev') if action == 'ink_save' else ('annotation', 'annotation_rev')
                if d.get('key') == ':'.join(map(str, b['key'])) and type(d.get('base_rev')) is int and (d['base_rev'] == b[rev] - 1) and (d.get('image') == b[field]) and (action == 'ink_save' or b['takeover']):
                    return self._public(s) if action == 'ink_save' else self._overview()
                if type(d.get('base_rev')) is not int or d['base_rev'] < 0:
                    raise ValueError('Ungültiger Blattstand.')
                validate_png(d.get('image'))
                return super().handle(d)
        if action == 'ink_consent':
            with self.lock:
                s = self._student(d)
                self._active()
                if type(d.get('consent')) is not bool:
                    raise ValueError('Einwilligung bitte ausdrücklich auswählen.')
                s['consent_revision'] = s.get('consent_revision', 0) + 1
                return super().handle(d)
        if action not in EXTERNAL:
            return super().handle(d)
        with self.lock:
            self._active()
            if action == 'teacher_ai':
                self._teacher(d)
                s = self.students.get(d.get('id'))
                if not s:
                    raise ValueError('Schüler nicht gefunden.')
            else:
                s = self._student(d)
            b = self._paper(s)
            if not b['consent']:
                raise ValueError('Externe KI zuerst im Schülerbereich freigeben.')
            if s['mode'] != 'practice' or (self._plan(s) or {}).get('review_active'):
                raise ValueError('Externe KI ist in der selbstständigen Lernkontrolle deaktiviert.')
            if action in ('ai_hint', 'ink_final') and (b['takeover'] or s['request']):
                raise ValueError('Persönliche Betreuung aktiv. Bitte Lehrer fragen.')
            if s.get('external_budget_generation') != self.generation:
                s.update(external_budget_generation=self.generation, external_budget={})
            budget = s['external_budget']
            limit = LIMITS.get(action)
            if limit is not None and budget.get(action, 0) >= limit:
                raise ValueError('KI-Limit für diesen Termin erreicht. Lokale Übungen und Lehrerhilfe bleiben verfügbar.')
            sid = s['id']
            if sid in self.external_inflight:
                raise ValueError('Eine KI-Anfrage läuft bereits. Du kannst weiterrechnen.')
            if not self.external_slots.acquire(blocking=False):
                raise ValueError('KI momentan ausgelastet. Du kannst weiterrechnen.')
            self.external_inflight.add(sid)
            if limit is not None:
                budget[action] = budget.get(action, 0) + 1
        try:
            return super().handle(d)
        finally:
            with self.lock:
                self.external_inflight.discard(sid)
                self.external_slots.release()
