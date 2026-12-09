import copy
from room_v8 import RoomV8
import learning_plan as lp
import review_cycle as rc
from engine import save, assistance, has_assistance

class RoomV9(RoomV8):

    def _new_plan(self, s, replace=False):
        old = self._plan(s)
        super()._new_plan(s, replace)
        if replace and old and old.get('review_queue'):
            p = self._profile(s)
            new = lp.latest(p, s['topic'])
            new['review_queue'] = copy.deepcopy(old['review_queue'])
            lp.store(p, new)
            save(p, self.directory)

    def _plan(self, s):
        return lp.latest(self._profile(s), s['topic']) if s['mode'] == 'practice' else None

    def _public(self, s):
        v = super()._public(s)
        plan = self._plan(s)
        if plan:
            v['learning_plan']['active_topic'] = lp.topic_for(lp.target(plan), s['topic'])
            from curriculum import TOPICS
            v['learning_plan']['active_topic_label'] = TOPICS[v['learning_plan']['active_topic']][0]
            v['learning_plan']['review_active'] = bool(plan.get('review_active'))
            v['learning_plan']['review_queue'] = rc.view(plan, self.clock())
            if plan.get('review_active'):
                v.pop('methods', None)
                v['visual'] = None
                v['visual_kind'] = ''
                v['ai_enabled'] = False
                if v.get('paper'):
                    v['paper']['voice_available'] = False
                    v['paper']['vision_available'] = False
        return v

    def _overview(self):
        v = super()._overview()
        for s in v['students']:
            plan = s.get('learning_plan') or {}
            s['due_reviews'] = sum((x['due_now'] for x in plan.get('review_queue', [])))
            s['priority'] = 0 if s['request'] else 1 if (s.get('paper') or {}).get('takeover') else 2
            p = self._profile(self.students[s['id']])
            other = []
            from curriculum import TOPICS
            for topic in TOPICS:
                if topic == s['topic']:
                    continue
                other_plan = lp.latest(p, topic)
                if other_plan:
                    other.extend(({**x, 'topic': topic, 'topic_label': TOPICS[topic][0]} for x in rc.view(other_plan, self.clock()) if x['due_now']))
            s['other_due_reviews'] = other
            s['due_reviews'] += len(other)
        return v

    def handle(self, d):
        a = d.get('action') if isinstance(d, dict) else None
        if a in ('review_begin', 'review_abort', 'plan_next'):
            with self.lock:
                self._teacher(d)
                self._active()
                s = self.students.get(d.get('id'))
                if not s:
                    raise ValueError('Schüler nicht gefunden.')
                p = self._profile(s)
                plan = self._plan(s)
                if not plan:
                    raise ValueError('Kein Lernplan vorhanden.')
                if a == 'plan_next' and (not plan.get('review_active')) and (plan['phase'] not in (5, 6) or plan['detours']):
                    return super().handle(d)
                if a == 'review_begin':
                    if self._paper(s)['takeover']:
                        raise ValueError('Zuerst persönliche Unterstützung beenden.')
                    rc.begin(p, plan, d.get('kc'), self.clock())
                    s['lesson_mode'] = 'practice'
                    s['request'] = False
                elif a == 'review_abort':
                    if not plan.get('review_active'):
                        raise ValueError('Keine laufende Wiederholung.')
                    rc.finish(p, plan, self.clock(), False)
                else:
                    if plan.get('review_active'):
                        raise ValueError('Wiederholung erst abschließen oder abbrechen.')
                    if plan['completed']:
                        raise ValueError('Plan abgeschlossen.')
                    if plan['phase'] == 5:
                        lp.advance(p, plan, str(d.get('note', '')))
                    if plan['phase'] != 6:
                        raise ValueError('Transfer noch nicht bestätigt.')
                    rc.advance_after_transfer(p, plan, self.clock())
                lp.store(p, plan)
                save(p, self.directory)
                s['paper_epoch'] = s.get('paper_epoch', 0) + 1
                s['version'] += 1
                s['visual'] = None
                s['copilot'] = None
                s['feedback'] = ''
                s['status'] = 'Lernplan angepasst'
                return self._overview()
        if a in ('answer', 'hint', 'ai_hint', 'ink_analyze', 'ink_final', 'voice_connect', 'voice_visual', 'method_open', 'method_check', 'method_voice', 'visual_share', 'method_share', 'copilot_plan', 'teacher_ai', 'task_policy', 'plan_pause', 'plan_resume', 'plan_create', 'lesson_mode', 'takeover', 'ink_annotate', 'message', 'voice_escalate', 'ink_save'):
            with self.lock:
                teacher = a in ('visual_share', 'method_share', 'copilot_plan', 'teacher_ai', 'task_policy', 'plan_pause', 'plan_resume', 'plan_create', 'lesson_mode', 'takeover', 'ink_annotate', 'message')
                if teacher:
                    self._teacher(d)
                    s = self.students.get(d.get('id'))
                else:
                    s = self._student(d)
                if not s:
                    raise ValueError('Schüler nicht gefunden.')
                self._active()
                plan = self._plan(s)
                review = bool(plan and plan.get('review_active'))
                b = self._paper(s)
                t = self._task(s, self._profile(s))
                if review and a not in ('answer', 'ink_save', 'message', 'takeover', 'ink_annotate'):
                    raise ValueError('Selbstständige Wiederholung: erst beenden, bevor Hilfen eingesetzt werden.')
                if a in ('answer', 'ink_save', 'ink_annotate', 'ink_analyze', 'ink_final') and d.get('key') != ':'.join((str(x) for x in b['key'])):
                    raise ValueError('Blatt nicht aktuell. Bitte neu laden.')
                if a in ('ink_save', 'ink_annotate'):
                    rev = b['rev'] if a == 'ink_save' else b['annotation_rev']
                    if d.get('base_rev') != rev:
                        raise ValueError('Blatt wurde zwischenzeitlich geändert. Bitte neu laden.')
                if a == 'answer':
                    if not t or t.id != d.get('task'):
                        raise ValueError('Aufgabe nicht aktuell.')
                    p = self._profile(s)
                    if b['takeover'] or b.get('voice_open') or b.get('voice_used') or b['annotation']:
                        if not has_assistance(p, t.id):
                            assistance(p, s['topic'], s['mode'], t.id, 'personal_or_voice_help')
                            save(p, self.directory)
                    if review:
                        plan['review_active']['now'] = self.clock()
                        lp.store(p, plan)
                        save(p, self.directory)
                    old = lp.target(plan)
                    result = super().handle(d)
                    new = self._plan(s)
                    if old != lp.target(new):
                        s['visual'] = None
                        s['copilot'] = None
                    if review and (not new.get('review_active')):
                        s.update(request=False, status='Wiederholung ausgewertet', feedback=new['message'])
                        return self._public(s)
                    return result
                if a not in ('ai_hint', 'teacher_ai', 'ink_analyze', 'ink_final', 'voice_connect'):
                    return super().handle(d)
        return super().handle(d)
