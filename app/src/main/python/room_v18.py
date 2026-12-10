"""AIKI V18 – AIKI beginnt selbst zu sprechen, wenn die Lehrkraft übergibt;
der Stand der Sprachverbindung beim Schüler ist für die Lehrkraft sichtbar."""
from room_v17 import RoomV17, _clip


class RoomV18(RoomV17):

    def _handle_guarded(self, d):
        if isinstance(d, dict) and d.get('action') == 'voice_status':
            with self.lock:
                s = self._student(d)
                self._lesson(s)['voice_status'] = {'text': _clip(d.get('text'), 240), 'at': self.clock()}
                return {'ok': True}
        result = super()._handle_guarded(d)
        if isinstance(d, dict) and d.get('action') == 'ai_allow':
            with self.lock:
                s = self.students.get(d.get('id'))
                if s:
                    on = d.get('on') is True and s.get('mode') == 'practice'
                    s.update(lesson_mode='aiki' if on else 'practice', lesson_generation=self.generation)
                    s['version'] += 1
                result = self._overview()
        return result

    def _overview(self):
        out = super()._overview()
        for st in out.get('students', []):
            s = self.students.get(st['id'])
            if s and isinstance(st.get('lesson'), dict):
                vs = self._lesson(s).get('voice_status')
                st['lesson']['voice_status'] = vs['text'] if vs and self.clock() - vs['at'] < 900 else ''
        return out
