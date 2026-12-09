import copy, secrets
from room import Room
from engine import assistance, save, stamp
from ai_backend import enabled
from ink_voice import analyze, check_png, connect, voice_enabled, extract_answer

class RoomV5(Room):

    def _paper(self, s):
        t = self._task(s, self._profile(s))
        key = (self.generation, t.id if t else None, s.get('paper_epoch', 0))
        b = s.get('paper')
        if not b or b['key'] != key:
            b = s['paper'] = {'key': key, 'rev': 0, 'image': '', 'annotation': '', 'annotation_rev': 0, 'analysis': None, 'hints': [], 'errors': 0, 'checked': 0, 'last_analysis': -1000000000.0, 'analyzing': False, 'voice_used': 0, 'voice_open': False, 'takeover': False, 'call': None, 'voice_summary': '', 'consent': s.get('external_consent_generation') == self.generation, 'ai_notes': [], 'ai_notes_rev': 0, 'lines': []}
        return b

    def _public(self, s):
        v = super()._public(s)
        b = self._paper(s) if self.phase() == 'active' else s.get('paper')
        if b:
            v['paper'] = {k: copy.deepcopy(b[k]) for k in ('rev', 'image', 'annotation', 'annotation_rev', 'analysis', 'hints', 'errors', 'checked', 'analyzing', 'takeover', 'call', 'voice_summary', 'consent')}
            v['paper']['ai_notes'] = copy.deepcopy(b.get('ai_notes', []))
            v['paper']['ai_notes_rev'] = b.get('ai_notes_rev', 0)
            v['paper']['key'] = ':'.join((str(x) for x in b['key']))
            v['paper']['voice_available'] = voice_enabled()
            v['paper']['vision_available'] = enabled()
            v['paper']['voice_open'] = b['voice_open']
        return v

    def handle(self, d):
        a = d.get('action') if isinstance(d, dict) else None
        if a == 'ink_analyze':
            return self._analyze(d)
        if a == 'ink_final':
            return self._final(d)
        if a == 'voice_connect':
            return self._connect(d)
        teacher_actions = ('ink_annotate', 'takeover', 'release', 'teacher_offer', 'teacher_hangup')
        student_actions = ('ink_save', 'ink_consent', 'voice_escalate', 'voice_stop', 'student_answer', 'student_hangup')
        if a not in teacher_actions + student_actions:
            with self.lock:
                if a in ('assign', 'answer'):
                    if a == 'assign':
                        self._teacher(d)
                        s = self.students.get(d.get('id'))
                    else:
                        s = self._student(d)
                    old_image = s.get('paper', {}).get('image', '') if s else ''
                    result = super().handle(d)
                    if s:
                        s['paper_epoch'] = s.get('paper_epoch', 0) + 1
                        if a == 'answer' and s['review'] and s.get('paper'):
                            s['review'][-1]['ink'] = old_image
                    return self._overview() if a == 'assign' else self._public(s)
                if a == 'resolve':
                    self._teacher(d)
                    s = self.students.get(d.get('id'))
                    result = super().handle(d)
                    if s:
                        b = self._paper(s)
                        b.update(takeover=False, call=None, errors=0, voice_open=False)
                    return self._overview()
            return super().handle(d)
        with self.lock:
            self._active()
            teacher = a in teacher_actions
            if teacher:
                self._teacher(d)
                s = self.students.get(d.get('id'))
                if not s:
                    raise ValueError('Schüler nicht gefunden.')
            else:
                s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            if not t:
                raise ValueError('Keine aktuelle Aufgabe.')
            if a in ('ink_save', 'ink_annotate'):
                if d.get('key') != ':'.join((str(x) for x in b['key'])):
                    raise ValueError('Blatt nicht aktuell.')
                image = check_png(d.get('image'))
                if a == 'ink_save':
                    if image != b['image']:
                        b['image'] = image
                        b['rev'] += 1
                else:
                    if not b['takeover']:
                        raise ValueError('Zuerst Betreuung übernehmen.')
                    b['annotation'] = image
                    b['annotation_rev'] += 1
            elif a == 'ink_consent':
                b['consent'] = d.get('consent') is True
                s['external_consent_generation'] = self.generation if b['consent'] else None
                if not b['consent']:
                    b['voice_open'] = False
            elif a == 'takeover':
                if any((x is not s and x.get('paper', {}).get('takeover') for x in self.students.values())):
                    raise ValueError('Zuerst laufende persönliche Betreuung beenden.')
                b.update(takeover=True, voice_open=False)
                s.update(status='Lehrer übernimmt', request=False)
            elif a == 'release':
                b.update(takeover=False, call=None, errors=0, voice_open=False)
                s.update(status='Arbeitet weiter', request=False)
            elif a == 'voice_escalate':
                b['voice_summary'] = self._text(d.get('summary') or 'Schüler benötigt Hilfe.', 1000)
                b['voice_open'] = False
                s.update(request=True, status='Lehrer benötigt (Sprachdialog)', suggestion=b['voice_summary'])
            elif a == 'voice_stop':
                b['voice_open'] = False
            elif a == 'teacher_offer':
                if not b['takeover']:
                    raise ValueError('Zuerst übernehmen.')
                b['call'] = {'id': secrets.token_hex(10), 'offer': self._sdp(d), 'answer': None}
            elif a == 'student_answer':
                if not b['takeover'] or not b['call'] or d.get('call_id') != b['call']['id']:
                    raise ValueError('Anruf nicht mehr aktiv.')
                b['call']['answer'] = self._sdp(d)
            elif a in ('teacher_hangup', 'student_hangup'):
                b['call'] = None
            return self._overview() if teacher else self._public(s)

    def _sdp(self, d):
        s = d.get('sdp')
        if not isinstance(s, str) or not s.startswith('v=0') or len(s) > 100000:
            raise ValueError('SDP ungültig.')
        return s

    def _analyze(self, d):
        with self.lock:
            self._active()
            s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            if not enabled() or not b['consent'] or s['mode'] == 'diagnosis' or b['takeover'] or s['request'] or (not t):
                raise ValueError('Automatische KI-Analyse nicht verfügbar.')
            if d.get('key') is not None and d['key'] != ':'.join((str(x) for x in b['key'])):
                raise ValueError('Blatt nicht aktuell.')
            rev = b['rev']
            generation = self.generation
            if not b['image'] or rev != d.get('rev') or rev <= b['checked'] or b['analyzing'] or (self.clock() - b['last_analysis'] < 12):
                return self._public(s)
            b.update(analyzing=True, last_analysis=self.clock())
            image = b['image']
            prior = list(b['hints'])[-4:]
        try:
            result = analyze(t, image, prior)
        finally:
            with self.lock:
                b['analyzing'] = False
        with self.lock:
            if self.phase() != 'active' or self.generation != generation or self.students.get(s['id']) is not s or (self._paper(s) is not b) or (b['rev'] != rev) or b['takeover'] or (not b['consent']) or s['request']:
                return self._public(s)
            b['checked'] = rev
            b['analysis'] = result
            if result['state'] == 'error' and result['confidence'] == 'high':
                b['errors'] += 1
                if b['errors'] >= 2:
                    s.update(request=True, status='Lehrer benötigt (Rechenweg)', suggestion=result['teacher_summary'] + ' | Bisherige Hinweise: ' + ' / '.join(b['hints']))
                    b['voice_open'] = False
                elif result['hint']:
                    b['hints'].append(result['hint'])
                    s.update(status='AIKI gibt Hinweis', feedback=result['hint'])
                    p = self._profile(s)
                    assistance(p, s['topic'], s['mode'], t.id, 'ink_ai')
                    save(p, self.directory)
            elif result['state'] == 'correct':
                b['errors'] = 0
                s['status'] = 'Arbeitet selbstständig'
            return self._public(s)

    def _connect(self, d):
        with self.lock:
            self._active()
            s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            gen = self.generation
            if not voice_enabled() or not b['consent'] or b['takeover'] or s['request'] or (s['mode'] == 'diagnosis') or (not t):
                raise ValueError('Sprach-KI nicht verfügbar.')
            if b['voice_open'] or b['voice_used'] >= 6:
                raise ValueError('Sprachverbindung läuft oder Testlimit erreicht.')
            b['voice_used'] += 1
            b['voice_open'] = True
            summary = (b['analysis'] or {}).get('teacher_summary', '')
            sdp = self._sdp(d)
            from learning_plan import latest, view
            import json
            plan = view(latest(self._profile(s), s['topic']))
            if plan:
                summary += ' | Unterrichtsplan (Kontext, kein vollständiger Dialog): ' + json.dumps(plan, ensure_ascii=False)
            summary += ' | Unterrichtsmodus: ' + str(s.get('lesson_mode', 'practice'))
        try:
            answer = connect(sdp, t, summary)
        except Exception:
            with self.lock:
                b['voice_open'] = False
            raise
        with self.lock:
            if self.phase() != 'active' or self.generation != gen or self.students.get(s['id']) is not s or (self._paper(s) is not b) or b['takeover'] or (not b['consent']) or (not b['voice_open']) or s['request']:
                raise ValueError('Sprachverbindung inzwischen beendet.')
            return {'sdp': answer}

    def _final(self, d):
        with self.lock:
            self._active()
            s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            gen = self.generation
            rev = b['rev']
            consent_revision = s.get('consent_revision', 0)
            if d.get('key') is not None and d['key'] != ':'.join((str(x) for x in b['key'])):
                raise ValueError('Blatt nicht aktuell.')
            if not enabled() or not b['consent'] or (not t) or (not b['image']) or b['analyzing'] or (d.get('rev') != rev):
                raise ValueError('Endergebnis kann gerade nicht gelesen werden.')
            if self.clock() - b.get('last_final', -1000000000.0) < 8:
                raise ValueError('Bitte kurz warten.')
            b['last_final'] = self.clock()
            image = b['image']
        result = extract_answer(t, image)
        with self.lock:
            if self.phase() != 'active' or self.generation != gen or self.students.get(s['id']) is not s or (self._paper(s) is not b) or (b['rev'] != rev) or (not b['consent']) or (s.get('consent_revision', 0) != consent_revision) or (getattr(self, 'require_paper_consent', False) and (b['takeover'] or s['request'])):
                raise ValueError('Rechenblatt oder Freigabe hat sich geändert.')
            return {'answer': result['answer'] if result['confidence'] == 'high' else '', 'confidence': result['confidence'], 'observed': result['observed']}
