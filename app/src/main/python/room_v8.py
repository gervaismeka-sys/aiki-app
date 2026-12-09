import secrets, copy
from room_v7 import RoomV7
from methods import cards_for
from engine import save, assistance, stamp
import learning_plan as lp

class RoomV8(RoomV7):

    def _public(self, s):
        d = super()._public(s)
        plan = lp.latest(self._profile(s), s['topic']) if s['mode'] == 'practice' else None
        if plan:
            d['learning_plan'] = lp.view(plan)
        if d.get('methods'):
            b = self._paper(s)
            d['methods']['shared_focus'] = copy.deepcopy(b.get('shared_focus'))
        return d

    def _new_plan(self, s, replace=False):
        p = self._profile(s)
        if s['mode'] != 'practice':
            return
        if replace or not lp.latest(p, s['topic']):
            plan = lp.create(p, s['topic'], s['goal'])
            lp.store(p, plan)
            save(p, self.directory)
            s['paper_epoch'] = s.get('paper_epoch', 0) + 1
            s['version'] += 1

    def handle(self, d):
        a = d.get('action') if isinstance(d, dict) else None
        if a in ('plan_create', 'plan_next', 'plan_pause', 'plan_resume', 'method_share'):
            with self.lock:
                self._teacher(d)
                self._active()
                s = self.students.get(d.get('id'))
                if not s or s['mode'] != 'practice':
                    raise ValueError('Nur im aktiven Übungsunterricht verfügbar.')
                p = self._profile(s)
                b = self._paper(s)
                t = self._task(s, p)
                if a == 'method_share':
                    if not t or d.get('key') != ':'.join((str(x) for x in b['key'])):
                        raise ValueError('Blatt nicht aktuell.')
                    if not b['takeover']:
                        raise ValueError('Zuerst persönlichen Unterricht übernehmen.')
                    card = d.get('card')
                    if card is not None and card not in [c['id'] for c in cards_for(lp.topic_for(t.kc, s['topic']))]:
                        raise ValueError('Methodenkarte gehört nicht zum Thema.')
                    b['shared_focus'] = {'card': card, 'nonce': secrets.token_hex(8)}
                    if card:
                        assistance(p, s['topic'], s['mode'], t.id, 'teacher_shared_method:' + card)
                        save(p, self.directory)
                    return self._overview()
                if a == 'plan_create':
                    self._new_plan(s, True)
                    return self._overview()
                plan = lp.latest(p, s['topic'])
                if not plan:
                    raise ValueError('Zuerst Lernplan erstellen.')
                old_target = lp.target(plan)
                if a == 'plan_next':
                    lp.advance(p, plan, str(d.get('note', '')))
                elif a == 'plan_pause':
                    lp.pause(p, plan, d.get('kc'), self._text(d.get('note') or 'Voraussetzung gezielt prüfen.', 500))
                else:
                    lp.resume(p, plan)
                lp.store(p, plan)
                save(p, self.directory)
                if old_target != lp.target(plan):
                    s['paper_epoch'] = s.get('paper_epoch', 0) + 1
                s['version'] += 1
                s['request'] = False
                s['status'] = 'Lernplan angepasst'
                return self._overview()
        if a in ('start', 'add', 'restore', 'assign', 'answer', 'task_policy'):
            with self.lock:
                if a == 'answer':
                    s = self._student(d)
                    prior_request = s['request']
                    old_task = self._task(s, self._profile(s))
                else:
                    self._teacher(d)
                    s = self.students.get(d.get('id'))
                if a == 'task_policy' and s and d.get('kc'):
                    active = lp.latest(self._profile(s), s['topic'])
                    if lp.target(active) and d['kc'] != lp.target(active):
                        raise ValueError('Aktiver Lernplan: bitte aktuelle Kompetenz wählen oder eine Voraussetzung im Lernplan prüfen.')
                result = super().handle(d)
                if a == 'start':
                    for student in self.students.values():
                        self._new_plan(student)
                    return self._overview()
                if a in ('add', 'restore'):
                    self._new_plan(self.students[result['id']])
                    result['overview'] = self._overview()
                    return result
                if a == 'assign':
                    self._new_plan(s)
                    return self._overview()
                if a == 'answer' and s['mode'] == 'practice':
                    p = self._profile(s)
                    plan = lp.latest(p, s['topic'])
                    if plan:
                        old_target = lp.target(plan)
                        if lp.observe(p, plan):
                            lp.store(p, plan)
                            save(p, self.directory)
                            s['version'] += 1
                            if old_target != lp.target(plan):
                                s['paper_epoch'] = s.get('paper_epoch', 0) + 1
                            s['suggestion'] = plan['message']
                        recent = lp.evidence(p, plan, old_target)
                        if s['review'][-1]['result'] == 'incorrect' and (not prior_request):
                            if old_target != lp.target(plan):
                                s['request'] = False
                                s['status'] = 'Zwischenziel prüfen'
                                s['feedback_kind'] = 'hint'
                                s['feedback'] = 'Wir prüfen zuerst eine Grundlage und kommen dann zurück.'
                            elif len(recent) < 2 or recent[-2]['result'] != 'incorrect':
                                s['request'] = False
                                s['status'] = 'AIKI gibt Hinweis'
                                s['feedback'] = 'Noch nicht richtig. ' + (old_task.hint if old_task else 'Prüfe deinen Lösungsweg.')
                    return self._public(s)
                return result
        return super().handle(d)
