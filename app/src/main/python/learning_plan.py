from copy import deepcopy
from curriculum import TOPICS, PREREQUISITES
from engine import stamp
from lesson_generator import LessonPlan
PHASES = ['Vorwissen prüfen', 'Anschaulich verstehen', 'Methode formulieren', 'Angeleitet anwenden', 'Selbstständig lösen', 'Transfer und Begründung', 'Wiederholung']

def latest(p, topic):
    return next((deepcopy(e['plan']) for e in reversed(p.session_history) if e.get('kind') == 'learning_plan_v8' and e.get('topic') == topic), None)

def store(p, plan):
    p.session_history.append({'kind': 'learning_plan_v8', 'topic': plan['topic'], 'at': stamp(), 'plan': deepcopy(plan)})

def create(p, topic, goal):
    keys = TOPICS[topic][1]
    ks = p.subjects['mathematics'].kcs
    phases = [{'name': name, 'purpose': purpose} for name, purpose in zip(PHASES, ['Bekanntes erfragen', 'Konkretes Modell, dann Abstraktion', 'Merksatz selbst formulieren', 'Hinweise stufenweise abbauen', 'Zwei unterschiedliche Aufgaben ohne Hilfe', 'Andersartige Aufgabe und Erklärung prüfen', 'Später ohne Hilfe erneut abrufen'])]
    structure = LessonPlan(TOPICS[topic][0], goal, list(keys), phases, ['Zwei unterschiedliche Aufgaben ohne Hilfe', 'Transfer und Begründung persönlich bestätigen', 'Spätere Wiederholung prüfen']).to_dict()
    return {'topic': topic, 'goal': goal, 'structure': structure, 'index': 0, 'phase': 0, 'detours': [], 'checkpoint': len(p.session_history), 'observations': [], 'completed': False, 'review_due': False, 'confirmed': [], 'message': 'Plan vorbereitet. Vorwissen prüfen.', 'labels': {k: v.name for k, v in ks.items()}}

def topic_for(k, fallback=None):
    return next((topic for topic, (_, keys) in TOPICS.items() if k in keys), fallback)

def target(plan):
    if not plan:
        return None
    if plan.get('review_active'):
        return plan['review_active']['kc']
    if plan['completed']:
        return None
    if plan['detours']:
        return plan['detours'][-1]['kc']
    return plan['structure']['kc_sequence'][plan['index']]

def evidence(p, plan, k):
    return [e for e in p.session_history[plan['checkpoint']:] if e.get('kind') == 'answer' and e.get('kc') == k and (not e.get('guessed'))]

def safe(p, plan, k):
    last = {}
    for e in evidence(p, plan, k):
        if e['result'] != 'unknown':
            last.pop(e['task'], None)
            last[e['task']] = e
    ordered = list(last.values())
    return len(ordered) >= 2 and all((e['result'] == 'correct' and (not e['help']) for e in ordered[-2:]))

def pause(p, plan, k, reason):
    current = target(plan)
    if not current or not topic_for(k) or k not in PREREQUISITES.get(current, []) or (k in [x['kc'] for x in plan['detours']]):
        raise ValueError('Keine passende direkte Voraussetzung für den aktuellen Schritt.')
    plan['detours'].append({'kc': k, 'return_to': current, 'phase': plan['phase'], 'checkpoint': plan['checkpoint'], 'reason': reason})
    plan.update(phase=0, checkpoint=len(p.session_history), message='Plan pausiert: Voraussetzung prüfen, nicht als Defizit unterstellen.')

def resume(p, plan):
    if not plan['detours'] or not safe(p, plan, target(plan)):
        raise ValueError('Zuerst zwei verschiedene Aufgaben zur Voraussetzung selbstständig richtig lösen.')
    d = plan['detours'].pop()
    plan.update(phase=d['phase'], checkpoint=len(p.session_history), message='Voraussetzung erneut geprüft. Zurück zum ursprünglichen Lernschritt; Verständnis dort erneut überprüfen.')

def observe(p, plan):
    k = target(plan)
    if not k:
        return False
    if plan.get('review_active'):
        from review_cycle import observe_review
        return observe_review(p, plan)
    es = evidence(p, plan, k)
    if not es:
        return False
    if plan['detours'] and safe(p, plan, k):
        resume(p, plan)
        return True
    if not plan['detours'] and safe(p, plan, k) and (plan['phase'] < 5):
        plan.update(phase=5, message='Zwei selbstständige Lösungen beobachtet. Transfer und Begründung noch offen.')
        return True
    last = es[-2:]
    if len(last) == 2 and all((e['result'] == 'incorrect' for e in last)) and (len({e['task'] for e in last}) == 2):
        candidates = [x for x in PREREQUISITES.get(k, []) if topic_for(x) and x not in [y['kc'] for y in plan['detours']]]
        if candidates:
            pause(p, plan, candidates[0], 'Zwei unterschiedliche falsche Antworten; Voraussetzung als Hypothese prüfen.')
            return True
        plan['message'] = 'Wiederholte Fehler: Ursache persönlich oder sokratisch diagnostizieren.'
        return True
    return False

def advance(p, plan, note):
    if plan['completed']:
        raise ValueError('Plan abgeschlossen.')
    k = target(plan)
    if plan['detours']:
        resume(p, plan)
        return
    if plan['phase'] < 5:
        if plan['phase'] == 4 and (not safe(p, plan, k)):
            raise ValueError('Zwei unterschiedliche selbstständige Lösungen fehlen.')
        plan['phase'] += 1
    else:
        if not safe(p, plan, k):
            raise ValueError('Selbstständige Anwendung noch nicht belegt.')
        if not note.strip():
            raise ValueError('Bitte beobachteten Transfer bzw. spätere Wiederholung dokumentieren.')
        plan['confirmed'].append({'kc': k, 'phase': PHASES[plan['phase']], 'note': note[:500], 'at': stamp()})
        if plan['phase'] == 5:
            plan.update(phase=6, review_due=True, message='Transfer persönlich bestätigt. Wiederholung zu einem späteren Zeitpunkt einplanen.')
            return
        plan['review_due'] = False
        if plan['index'] + 1 == len(plan['structure']['kc_sequence']):
            plan.update(completed=True, message='Alle geplanten Schritte persönlich überprüft.')
            return
        plan.update(index=plan['index'] + 1, phase=0, checkpoint=len(p.session_history))
    plan['message'] = 'Nächster Lernschritt: ' + PHASES[plan['phase']]

def view(plan):
    if not plan:
        return None
    k = target(plan)
    return {'goal': plan['goal'], 'sequence': [{'kc': x, 'label': plan['labels'][x]} for x in plan['structure']['kc_sequence']], 'index': plan['index'], 'phase': PHASES[plan['phase']], 'phase_index': plan['phase'], 'target': k, 'target_label': plan['labels'].get(k, ''), 'detours': deepcopy(plan['detours']), 'message': plan['message'], 'completed': plan['completed'], 'review_due': plan['review_due'], 'prerequisites': [{'kc': x, 'label': plan['labels'].get(x, x)} for x in PREREQUISITES.get(k, []) if topic_for(x)]}
