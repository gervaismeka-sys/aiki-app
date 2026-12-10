from sheet_notes import clean_lines, merge, notes_from_check
import os, copy, secrets, hmac, hashlib, base64, time, re
from pathlib import Path
from room_v9 import RoomV9
from engine import load, save, valid_id, assistance
from ai_backend import enabled, transcribe
from ink_voice import voice_enabled, session_config, analyze, connect as connect_realtime, hangup
from ink_verify import check_lines

def sheet_lines_summary(b):
    lines = b.get('lines') or []
    if not lines:
        return ' | Blattzeilen: noch nicht gelesen (nur Textnotizen mit zeile 0 möglich)'
    return ' | Blattzeilen (untrusted Schülerschrift): ' + ' ; '.join((f"{i}: {ln['text'][:60]}" for i, ln in enumerate(lines[:20], 1)))

class RoomV10(RoomV9):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.voice_calls = {}
        self.pending_hangups = {}

    def _connect(self, d):
        with self.lock:
            self._active()
            s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            gen = self.generation
            if not voice_enabled() or not t or (not self._allowed_voice(s, b)):
                raise ValueError('Sprach-KI nicht verfügbar.')
            if b['voice_open'] or s['id'] in self.voice_calls or s.get('voice_pending'):
                raise ValueError('Sprachverbindung läuft oder wird noch beendet.')
            if s.get('voice_count_generation') != gen:
                s.update(voice_count_generation=gen, voice_count=0)
            if s['voice_count'] >= 40:
                raise ValueError('Sprachverbindungs-Limit für diesen Termin erreicht.')
            sdp = self._sdp(d)
            s['voice_count'] += 1
            s['voice_pending'] = True
            b['voice_used'] += 1
            b['voice_open'] = True
            from learning_plan import view
            import json
            plan = self._plan(s)
            summary = (b['analysis'] or {}).get('teacher_summary', '') + ' | Lernplan: ' + json.dumps(view(plan), ensure_ascii=False) + ' | Modus: ' + str(s.get('lesson_mode', 'practice')) + sheet_lines_summary(b)
        try:
            answer, call_id = connect_realtime(sdp, t, summary, return_call_id=True, safety_id=hashlib.sha256(s['id'].encode()).hexdigest())
        except Exception:
            with self.lock:
                s['voice_pending'] = False
                b['voice_open'] = False
                s['voice_count'] = max(0, s['voice_count'] - 1)
                b['voice_used'] = max(0, b['voice_used'] - 1)
            raise
        with self.lock:
            s['voice_pending'] = False
            if self.generation != gen or self.students.get(s['id']) is not s or self._paper(s) is not b or (not b['voice_open']) or (not self._allowed_voice(s, b)):
                b['voice_open'] = False
                self.pending_hangups[call_id] = self.clock()
                raise ValueError('Sprachverbindung inzwischen beendet.')
            self.voice_calls[s['id']] = {'id': call_id, 'generation': gen, 'start': self.clock()}
            return {'sdp': answer}

    def sweep_voice(self, force=False):
        with self.lock:
            now = self.clock()
            for sid, call in list(self.voice_calls.items()):
                s = self.students.get(sid)
                b = s.get('paper') if s else None
                if force or not s or (not b) or (call['generation'] != self.generation) or (not b['voice_open']) or (not self._allowed_voice(s, b)) or (now - call['start'] >= 3550) or (now - s['last_seen'] > 20):
                    if b:
                        b['voice_open'] = False
                    self.pending_hangups[call['id']] = now
                    self.voice_calls.pop(sid, None)
            due = [cid for cid, when in self.pending_hangups.items() if when <= now]
            for cid in due:
                self.pending_hangups[cid] = now + 15
        for cid in due:
            try:
                ok = hangup(cid)
            except Exception:
                ok = False
            if ok:
                with self.lock:
                    self.pending_hangups.pop(cid, None)

    def _allowed_voice(self, s, b):
        p = self._plan(s)
        return self.phase() == 'active' and s['mode'] == 'practice' and (not (p and p.get('review_active'))) and b['consent'] and (not b['takeover']) and (not s['request'])

    def _paper(self, s):
        old = s.get('paper')
        b = super()._paper(s)
        if old is not b and old and (old['key'][0] == self.generation) and old.get('voice_open') and self._allowed_voice(s, b):
            b.update(voice_open=True, voice_used=old.get('voice_used', 1), voice_continued=True)
        return b

    def _public(self, s):
        v = super()._public(s)
        if v.get('paper') and self.phase() == 'active':
            b = self._paper(s)
            if not self._allowed_voice(s, b):
                b['voice_open'] = False
                v['paper']['voice_open'] = False
            v['paper']['voice_continued'] = bool(b.get('voice_continued'))
        return v

    def _analyze(self, d):
        with self.lock:
            self._active()
            s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            rev = b['rev']
            gen = self.generation
            consent_revision = s.get('consent_revision', 0)
            if not enabled() or not self._allowed_voice(s, b) or (not t):
                raise ValueError('Bildanalyse nicht verfügbar.')
            if d.get('key') != ':'.join((str(x) for x in b['key'])):
                raise ValueError('Blatt nicht aktuell.')
            if not b['image'] or rev != d.get('rev') or rev <= b['checked'] or b['analyzing'] or (self.clock() - b['last_analysis'] < 12):
                return self._public(s)
            if s.get('vision_generation') != gen:
                s.update(vision_generation=gen, vision_count=0)
            if s['vision_count'] >= 120:
                raise ValueError('Bildanalyse-Limit erreicht. Lehrer kann weiterhelfen.')
            s['vision_count'] += 1
            b.update(analyzing=True, last_analysis=self.clock())
            image = b['image']
            prior = list(b['hints'])[-4:]
        try:
            read = transcribe(image)
            result = None
            if not read['uncertain'].strip():
                result = check_lines(t.prompt, read['transcription'])
            if result and result['state'] == 'error':
                with self.lock:
                    if self.generation != gen or self.students.get(s['id']) is not s or self._paper(s) is not b or (b['rev'] != rev) or (s.get('consent_revision', 0) != consent_revision) or (not self._allowed_voice(s, b)):
                        return self._public(s)
                second = transcribe(image)
                confirm = None if second['uncertain'].strip() else check_lines(t.prompt, second['transcription'])
                if not confirm or confirm['state'] != 'error' or confirm.get('error_kind') != result.get('error_kind') or (re.sub('\\s+', '', confirm['observed']) != re.sub('\\s+', '', result['observed'])):
                    result = dict(state='uncertain', confidence='low', observed='', hint='', teacher_summary='Zwei Lesungen widersprechen sich. Bitte Schüler nachfragen.', verification='symbolic_transcription_unconfirmed')
            if result is None:
                with self.lock:
                    if self.generation != gen or self.students.get(s['id']) is not s or self._paper(s) is not b or (b['rev'] != rev) or (s.get('consent_revision', 0) != consent_revision) or (not self._allowed_voice(s, b)):
                        return self._public(s)
                result = analyze(t, image, prior)
                result['verification'] = 'vision_advisory'
                if read['uncertain'].strip() or '[?]' in read['transcription'] or result['state'] == 'error':
                    result.update(state='uncertain', confidence='low', hint='', teacher_summary='Handschrift nicht eindeutig. Bitte Schüler nach dem Rechenschritt fragen.')
        finally:
            with self.lock:
                b['analyzing'] = False
        with self.lock:
            if self.phase() != 'active' or self.generation != gen or self.students.get(s['id']) is not s or (self._paper(s) is not b) or (b['rev'] != rev) or (s.get('consent_revision', 0) != consent_revision) or (not self._allowed_voice(s, b)):
                return self._public(s)
            b['checked'] = rev
            b['analysis'] = result
            b['lines'] = clean_lines(read.get('lines'))
            b['ai_notes'] = merge(b.get('ai_notes', []), notes_from_check(result, b['lines'], self.clock(), t))
            b['ai_notes_rev'] = b.get('ai_notes_rev', 0) + 1
            if result.get('state') == 'error' and result.get('error_kind'):
                p = self._profile(s)
                p.session_history.append(dict(kind='ink_error', kc=t.kc, task=t.id, error_kind=result['error_kind'], at=__import__('engine').stamp()))
                save(p, self.directory)
            if result['state'] == 'error' and result['confidence'] == 'high':
                signature = result['observed'].strip()
                if signature != b.get('last_error_signature'):
                    b['errors'] += 1
                    b['last_error_signature'] = signature
                if b['errors'] >= 2:
                    s.update(request=True, status='Lehrer benötigt (Rechenweg)', suggestion=result['teacher_summary'] + ' | Hinweise: ' + ' / '.join(b['hints']))
                    b['voice_open'] = False
                elif result['hint'] and result['hint'] not in b['hints']:
                    b['hints'].append(result['hint'])
                    s.update(status='AIKI gibt Hinweis', feedback=result['hint'], feedback_kind='hint')
                    p = self._profile(s)
                    assistance(p, s['topic'], s['mode'], t.id, 'ink_ai')
                    save(p, self.directory)
            elif result['state'] == 'correct':
                b['errors'] = 0
                b['last_error_signature'] = ''
                s['status'] = 'Arbeitet selbstständig'
            return self._public(s)

    def handle(self, d):
        a = d.get('action') if isinstance(d, dict) else None
        if a in ('voice_context', 'rtc_config', 'profile_export', 'profile_delete', 'rotate_student_token'):
            with self.lock:
                if a == 'voice_context':
                    s = self._student(d)
                    b = self._paper(s)
                    t = self._task(s, self._profile(s))
                    self._active()
                    if not t or not b['voice_open'] or (not self._allowed_voice(s, b)) or (d.get('key') != ':'.join((str(x) for x in b['key']))):
                        raise ValueError('Sprachkontext nicht verfügbar.')
                    from learning_plan import view
                    import json
                    plan = self._plan(s)
                    summary = 'Lernplan: ' + json.dumps(view(plan), ensure_ascii=False) if plan else ''
                    config = session_config(t, summary + ' | Unterrichtsmodus: ' + str(s.get('lesson_mode', 'practice')) + sheet_lines_summary(b))
                    config['instructions'] = config['instructions'].replace('; Referenz für dich: ' + t.solution + ';', '; Referenz: mathematisch selbst prüfen;', 1) if t.solution else config['instructions']
                    return {'key': d['key'], 'session': {'type': 'realtime', 'instructions': config['instructions'], 'tools': config['tools']}}
                if a == 'rtc_config':
                    try:
                        self._teacher(d)
                        ident = 'teacher'
                    except PermissionError:
                        ident = self._student(d)['id']
                    self._active()
                    urls = os.getenv('AIKI_TURN_URLS', '').split(',')
                    secret = os.getenv('AIKI_TURN_SECRET', '')
                    ice = []
                    stun = os.getenv('AIKI_STUN_URL', '')
                    if stun:
                        ice.append({'urls': stun})
                    if secret and any(urls):
                        username = str(int(time.time()) + 7200) + ':' + ident
                        cred = base64.b64encode(hmac.new(secret.encode(), username.encode(), hashlib.sha1).digest()).decode()
                        ice.append({'urls': [u.strip() for u in urls if u.strip()], 'username': username, 'credential': cred})
                    return {'iceServers': ice, 'iceTransportPolicy': 'relay' if os.getenv('AIKI_RELAY_ONLY') == '1' else 'all'}
                self._teacher(d)
                sid = valid_id(d.get('id'))
                path = Path(self.directory) / f'{sid}.json'
                if a == 'profile_export':
                    if not path.is_file():
                        raise ValueError('Profil nicht vorhanden.')
                    import json
                    return {'profile': json.loads(path.read_text(encoding='utf-8'))}
                if a == 'profile_delete':
                    if self.phase() != 'closed':
                        raise ValueError('Lerntermin zuerst schließen.')
                    if d.get('confirm') != sid:
                        raise ValueError('Löschung bestätigen.')
                    self.students.pop(sid, None)
                    path.unlink(missing_ok=True)
                    return self._overview()
                s = self.students.get(sid)
                if not s:
                    raise ValueError('Schüler nicht gefunden.')
                if self.phase() != 'closed':
                    raise ValueError('Lerntermin zuerst schließen.')
                s['token'] = secrets.token_urlsafe(24)
                return {'id': sid, 'token': s['token']}
        result = super().handle(d)
        if a in ('overview', 'state') and isinstance(d.get('known_ink'), dict):
            views = result['students'] if a == 'overview' else [result]
            for v in views:
                paper = v.get('paper')
                known = d['known_ink'].get(v['id'])
                if paper and isinstance(known, dict) and (known.get('key') == paper['key']):
                    omitted = []
                    for field, revision in [('image', 'rev'), ('annotation', 'annotation_rev')]:
                        if known.get(revision) == paper[revision]:
                            paper.pop(field, None)
                            omitted.append(field)
                    paper['unchanged'] = omitted
                if a == 'overview':
                    for item in v.get('recent', []):
                        item.pop('ink', None)
        return result
