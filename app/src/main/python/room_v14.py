from room_v11 import RoomV11
from curriculum import TOPICS
from engine import snapshot, save, stamp
import secrets
from sheet_notes import MAX_NOTES, merge, note_from_voice
MAX_VOICE_NOTES = 8

class RoomV14(RoomV11):

    def _handle_guarded(self, d):
        result = self._handle_v14(d)
        if isinstance(d, dict) and d.get('action') in ('add', 'restore', 'assign', 'start', 'student_topic'):
            with self.lock:
                for s in self.students.values():
                    self._ensure_dynamic(s)
        return result

    def _ensure_dynamic(self, s):
        p = self._profile(s)
        if not any((e.get('kind') == 'task_policy' and e.get('topic') == s['topic'] for e in p.session_history)):
            p.session_history.append({'kind': 'task_policy', 'topic': s['topic'], 'source': 'dynamic', 'kc': '', 'level': 'normal', 'nonce': secrets.token_hex(8), 'at': stamp()})
            save(p, self.directory)
            s['paper_epoch'] = s.get('paper_epoch', 0) + 1
            s['version'] += 1

    def _handle_v14(self, d):
        action = d.get('action') if isinstance(d, dict) else None
        if action == 'voice_note':
            with self.lock:
                self._active()
                s = self._student(d)
                b = self._paper(s)
                t = self._task(s, self._profile(s))
                if d.get('key') != ':'.join((str(x) for x in b['key'])):
                    raise ValueError('Blatt nicht aktuell.')
                if not t or not b.get('voice_open') or (not self._allowed_voice(s, b)):
                    raise ValueError('AIKI kann gerade nicht auf das Blatt schreiben.')
                voice_notes = [n for n in b.get('ai_notes', []) if n.get('source') == 'voice']
                if len(voice_notes) >= MAX_VOICE_NOTES:
                    raise ValueError('Auf diesem Blatt stehen schon genug AIKI-Notizen.')
                if voice_notes and self.clock() - voice_notes[-1].get('at', 0) < 2:
                    raise ValueError('Bitte kurz warten, bevor AIKI weiter schreibt.')
                args = d.get('note')
                note = note_from_voice(args, b.get('lines') or [], self.clock(), t)
                b['ai_notes'] = merge(b.get('ai_notes', []), [note], keep_sources=('voice', 'check'))[-MAX_NOTES:]
                b['ai_notes_rev'] = b.get('ai_notes_rev', 0) + 1
                out = self._public(s)
                out['note_saved'] = True
                return out
        if action == 'notes_clear':
            with self.lock:
                self._active()
                s = self._student(d)
                b = self._paper(s)
                if d.get('key') != ':'.join((str(x) for x in b['key'])):
                    raise ValueError('Blatt nicht aktuell.')
                b['ai_notes'] = []
                b['ai_notes_rev'] = b.get('ai_notes_rev', 0) + 1
                return self._public(s)
        if action == 'student_topic':
            with self.lock:
                self._active()
                s = self._student(d)
                topic = d.get('topic')
                if topic not in TOPICS:
                    raise ValueError('Thema unbekannt.')
                if s['mode'] != 'practice':
                    raise ValueError('In der Lernkontrolle legt die Lehrkraft das Thema fest.')
                if topic != s['topic']:
                    super()._handle_guarded({'action': 'assign', 'token': self.admin, 'id': s['id'], 'topic': topic, 'mode': 'practice', 'goal': ''})
                return self._public(s)
        return super()._handle_guarded(d)

    def _public(self, s):
        v = super()._public(s)
        if v.get('phase') == 'active' and s.get('mode') == 'practice':
            p = self._profile(s)
            rows = []
            for key, (label, kcs) in TOPICS.items():
                snap = snapshot(p, key)
                done = sum((1 for r in snap if r['status_code'] == 'nachgewiesen'))
                seen = sum((1 for r in snap if r['observations']))
                hard = any((r['status_code'] == 'foerderbedarf' for r in snap))
                if key == s['topic']:
                    info = 'Aktueller Lernauftrag'
                elif done == len(snap):
                    info = 'Nachgewiesen'
                elif hard:
                    info = 'Noch üben'
                elif seen:
                    info = f'{done} von {len(snap)} geschafft'
                else:
                    info = 'Noch nicht geprüft'
                rows.append({'key': key, 'label': label, 'info': info, 'current': key == s['topic']})
            v['topic_overview'] = rows
        return v
