from copy import deepcopy
from datetime import datetime, timezone
import time
INTERVALS = (2, 7, 21)
DAY = 86400

def schedule(plan, kc, now):
    queue = plan.setdefault('review_queue', {})
    queue[kc] = {'kc': kc, 'stage': 0, 'due': now + INTERVALS[0] * DAY, 'state': 'scheduled', 'attempts': 0}

def advance_after_transfer(p, plan, now):
    import learning_plan as lp
    k = lp.target(plan)
    schedule(plan, k, now)
    plan['review_due'] = False
    if plan['index'] + 1 == len(plan['structure']['kc_sequence']):
        plan.update(completed=True, message='Hauptplan abgeschlossen. Geplante Wiederholungen bleiben aktiv.')
    else:
        plan.update(index=plan['index'] + 1, phase=0, checkpoint=len(p.session_history), message='Transfer bestätigt. Nächste Kompetenz; Wiederholung automatisch eingeplant.')

def begin(p, plan, kc, now):
    if plan.get('review_active') or plan['detours']:
        raise ValueError('Zuerst laufendes Zwischenziel beenden.')
    item = plan.get('review_queue', {}).get(kc)
    if not item or item['state'] == 'done' or item['due'] > now:
        raise ValueError('Diese Wiederholung ist noch nicht fällig.')
    plan['review_active'] = {'kc': kc, 'checkpoint': plan['checkpoint'], 'message': plan['message'], 'now': now}
    plan['checkpoint'] = len(p.session_history)
    plan['message'] = 'Wiederholung: zwei Aufgaben ohne Methoden- oder KI-Hilfe.'

def finish(p, plan, now, success):
    a = plan.pop('review_active')
    item = plan['review_queue'][a['kc']]
    item['attempts'] += 1
    if success:
        item['stage'] += 1
        item['state'] = 'done' if item['stage'] == len(INTERVALS) else 'scheduled'
        item['due'] = None if item['state'] == 'done' else now + INTERVALS[item['stage']] * DAY
    else:
        item.update(state='needs_practice', due=now + DAY)
    plan['checkpoint'] = a['checkpoint']
    plan['message'] = ('Wiederholung erfolgreich. ' if success else 'Wiederholung nicht sicher: persönlich nacharbeiten; morgen erneut prüfen. ') + a['message']

def observe_review(p, plan):
    import learning_plan as lp
    a = plan['review_active']
    es = lp.evidence(p, plan, a['kc'])
    now = a.get('now', time.time())
    if lp.safe(p, plan, a['kc']):
        finish(p, plan, now, True)
        return True
    attempts = [e for e in p.session_history[plan['checkpoint']:] if e.get('kind') == 'answer' and e.get('kc') == a['kc']]
    if len(attempts) >= 4 or (len(es) >= 2 and all((e['result'] == 'incorrect' for e in es[-2:]))):
        finish(p, plan, now, False)
        return True
    return False

def view(plan, now):
    result = []
    for k, item in plan.get('review_queue', {}).items():
        x = deepcopy(item)
        x.update(label=plan['labels'].get(k, k), due_now=x['due'] is not None and x['due'] <= now, date=datetime.fromtimestamp(x['due'], timezone.utc).strftime('%d.%m.%Y') if x['due'] is not None else 'abgeschlossen')
        result.append(x)
    return sorted(result, key=lambda x: (x['due'] is None, x['due'] or 0))
