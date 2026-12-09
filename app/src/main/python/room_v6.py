from room_v5 import RoomV5
from methods import cards_for, public_cards
from learning_plan import topic_for
from engine import assistance, save, stamp
import copy

class RoomV6(RoomV5):

    def _public(self, s):
        d = super()._public(s)
        if d['task'] and d['mode'] == 'practice':
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            d['methods'] = {'cards': public_cards(topic_for(t.kc, s['topic'])), 'focus': t.kc, 'events': copy.deepcopy(b.get('method_events', []))}
        return d

    def handle(self, d):
        a = d.get('action') if isinstance(d, dict) else None
        if a not in ('method_open', 'method_check', 'method_voice'):
            return super().handle(d)
        with self.lock:
            self._active()
            s = self._student(d)
            b = self._paper(s)
            t = self._task(s, self._profile(s))
            if s['mode'] != 'practice' or not t or d.get('key') != ':'.join((str(x) for x in b['key'])):
                raise ValueError('Methodenhilfe ist hier nicht verfügbar oder die Aufgabe wurde gewechselt.')
            card = next((c for c in cards_for(topic_for(t.kc, s['topic'])) if c['id'] == d.get('card')), None)
            if not card:
                raise ValueError('Methodenkarte gehört nicht zu diesem Thema.')
            event = {'card': card['id'], 'title': card['title'], 'kind': a, 'at': stamp()}
            if a == 'method_check':
                if type(d.get('choice')) is not bool:
                    raise ValueError('Richtig oder falsch auswählen.')
                event.update(correct=d['choice'] == card['truth'], choice=d['choice'])
            if a == 'method_voice' and (not b['consent'] or b['takeover'] or s['request']):
                raise ValueError('Sprachhilfe erst nach Freigabe und außerhalb der Lehrerübernahme.')
            events = b.setdefault('method_events', [])
            if len(events) >= 100:
                raise ValueError('Methoden-Testlimit für dieses Blatt erreicht.')
            events.append(event)
            p = self._profile(s)
            assistance(p, s['topic'], s['mode'], t.id, 'method:' + card['id'] + ':' + a)
            save(p, self.directory)
            result = {'event': event}
            if a == 'method_check':
                result['feedback'] = card['feedback']
            if a == 'method_voice':
                result['context'] = 'Der Schüler wählt die Methodenkarte „' + card['title'] + '“. Merksatz: ' + card['rule'] + ' Unabhängiges Beispiel: ' + card['example'] + ' Beginne mit einer kurzen mündlichen Erklärung oder einer sokratischen Frage genau zu diesem Punkt. Warte auf die Antwort, verrate nicht die Lösung der aktuellen Aufgabe.'
            return result
