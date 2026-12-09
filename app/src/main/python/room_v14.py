from room_v11 import RoomV11
from sheet_notes import MAX_NOTES, merge, note_from_voice
MAX_VOICE_NOTES = 8

class RoomV14(RoomV11):

    def _handle_guarded(self, d):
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
        return super()._handle_guarded(d)
