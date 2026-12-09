import secrets, copy
from room_v6 import RoomV6
from curriculum import TOPICS
from engine import save, stamp, assistance
from dynamic_tasks import SUPPORTED, LEVELS, VISUALS, example_visual
from methods import cards_for
from learning_plan import topic_for
from ai_backend import enabled

class RoomV7(RoomV6):

    def _paper(self, s):
        old = s.get('paper')
        b = super()._paper(s)
        if old is not b and old and (old['key'][0] == self.generation) and (s.get('lesson_generation') == self.generation) and (s.get('lesson_mode') in ('teacher', 'copilot')):
            b.update(takeover=True, call=old.get('call'), voice_open=False)
        return b

    def _public(self, s):
        d = super()._public(s)
        p = self._profile(s)
        policy = next((e for e in reversed(p.session_history) if e.get('kind') == 'task_policy' and e.get('topic') == s['topic']), {})
        d['task_policy'] = {k: policy.get(k, v) for k, v in {'source': 'bank', 'kc': '', 'level': 'normal'}.items()}
        t = self._task(s, p)
        effective = topic_for(t.kc, s['topic']) if t else s['topic']
        d['generator_skills'] = [k for k in TOPICS[effective][1] if k in SUPPORTED]
        d['lesson_mode'] = s.get('lesson_mode', 'practice') if s.get('lesson_generation') == self.generation else 'practice'
        d['visual_kind'] = VISUALS.get(effective, '')
        d['visual'] = copy.deepcopy(s.get('visual')) if d['phase'] == 'active' and s.get('visual_generation') == self.generation and (s['mode'] == 'practice') else None
        return d

    def _overview(self):
        d = super()._overview()
        for v in d['students']:
            s = self.students[v['id']]
            v['copilot'] = copy.deepcopy(s.get('copilot')) if s.get('copilot_generation') == self.generation else None
            t = self._task(s, self._profile(s))
            v['reference'] = t.solution if t and d['phase'] == 'active' else ''
        return d

    def handle(self, d):
        a = d.get('action') if isinstance(d, dict) else None
        if a not in ('lesson_mode', 'task_policy', 'copilot_plan', 'visual_share', 'visual_clear', 'voice_visual'):
            if a in ('takeover', 'release', 'resolve', 'assign', 'answer'):
                with self.lock:
                    s = self._student(d) if a == 'answer' else self.students.get(d.get('id'))
                    result = super().handle(d)
                    if s:
                        if a in ('takeover', 'release', 'resolve'):
                            s['lesson_generation'] = self.generation
                            s['lesson_mode'] = 'teacher' if a == 'takeover' else 'practice'
                        if a in ('assign', 'answer'):
                            s['copilot'] = None
                        if a == 'assign':
                            s['visual'] = None
                            if s['mode'] == 'diagnosis' and s.get('lesson_mode') == 'aiki':
                                s['lesson_mode'] = 'practice'
                    return self._public(s) if a == 'answer' else self._overview()
            return super().handle(d)
        with self.lock:
            self._active()
            if a == 'voice_visual':
                s = self._student(d)
                b = self._paper(s)
                if s['mode'] != 'practice' or not b['consent'] or b['takeover'] or (not b['voice_open']) or s['request']:
                    raise ValueError('Grafikhilfe im Sprachdialog nicht verfügbar.')
                t = self._task(s, self._profile(s))
                kind = VISUALS.get(topic_for(t.kc, s['topic'])) if t else None
                requested = d.get('kind')
                if not kind or requested != kind:
                    raise ValueError('Kein passendes geprüftes Modell für dieses Thema.')
                if s.get('visual_count_generation') != self.generation:
                    s['visual_count_generation'] = self.generation
                    s['visual_count'] = 0
                if s['visual_count'] >= 20:
                    raise ValueError('Grafiklimit für diesen Testtermin erreicht.')
                s['visual_count'] += 1
                self._share(s, kind, 'AIKI')
                return self._public(s)
            self._teacher(d)
            s = self.students.get(d.get('id'))
            if not s:
                raise ValueError('Schüler nicht gefunden.')
            t = self._task(s, self._profile(s))
            effective = topic_for(t.kc, s['topic']) if t else s['topic']
            if a == 'lesson_mode':
                mode = d.get('mode')
                b = self._paper(s)
                if mode not in ('teacher', 'copilot', 'aiki', 'practice'):
                    raise ValueError('Unterrichtsmodus ungültig.')
                if mode == 'aiki' and s['mode'] == 'diagnosis':
                    raise ValueError('Keine Sprach-KI in der Lernkontrolle.')
                if mode in ('teacher', 'copilot'):
                    if not b['takeover']:
                        super().handle({**d, 'action': 'takeover'})
                elif b['takeover']:
                    super().handle({**d, 'action': 'release'})
                s.update(lesson_mode=mode, lesson_generation=self.generation)
                s['version'] += 1
            elif a == 'task_policy':
                if s['mode'] != 'practice':
                    raise ValueError('Aufgabenquelle nur im Übungsmodus wechselbar.')
                source = d.get('source')
                kc = d.get('kc', '')
                level = d.get('level', 'normal')
                if source not in ('bank', 'dynamic') or level not in LEVELS or (kc and (kc not in SUPPORTED or kc not in TOPICS[effective][1])):
                    raise ValueError('Aufgabenquelle/Kompetenz ungültig.')
                p = self._profile(s)
                p.session_history.append({'kind': 'task_policy', 'topic': s['topic'], 'source': source, 'kc': kc, 'level': level, 'nonce': secrets.token_hex(8), 'at': stamp()})
                save(p, self.directory)
                s['paper_epoch'] = s.get('paper_epoch', 0) + 1
                s['version'] += 1
                s['feedback'] = ''
                s['last_work'] = ''
                s['copilot'] = None
                s['visual'] = None
            elif a == 'copilot_plan':
                if s['mode'] != 'practice':
                    raise ValueError('Kein Lösungsplan während der Lernkontrolle.')
                t = self._task(s, self._profile(s))
                cards = cards_for(effective)
                card = next((c for c in cards if c['id'] == t.kc), cards[0] if cards else None)
                s['copilot_generation'] = self.generation
                s['copilot'] = {'goal': s['goal'], 'task': t.prompt, 'reference': t.solution, 'steps': ['Vorwissen erfragen: ' + (card['title'] if card else s['topic']), 'Anschauliches Beispiel: ' + (card['example'] if card else t.hint), 'Regel formulieren lassen: ' + (card['rule'] if card else t.hint), 'Schüler die neue Aufgabe selbst rechnen und begründen lassen.', 'Transferaufgabe oder Probe ohne Hilfe.'], 'question': card['question'] if card else 'Warum ist dieser Schritt zulässig?', 'source': 'Lokaler Methodenplan', 'kind': VISUALS.get(effective, '')}
            elif a == 'visual_share':
                if s['mode'] != 'practice' or d.get('kind') != VISUALS.get(effective):
                    raise ValueError('Kein geprüftes Modell für diesen Unterricht.')
                self._share(s, d['kind'], 'Lehrer')
            else:
                s['visual'] = None
            return self._overview()

    def _share(self, s, kind, source):
        t = self._task(s, self._profile(s))
        p = self._profile(s)
        ident = secrets.token_hex(8)
        v = example_visual(kind, ident)
        v.update(id=ident, source=source)
        s.update(visual=v, visual_generation=self.generation)
        if t:
            assistance(p, s['topic'], s['mode'], t.id, 'visual:' + kind)
            save(p, self.directory)
