from pathlib import Path
from fractions import Fraction
from dataclasses import asdict
import re, json, os, uuid
from student_profile import StudentProfile, SubjectProfile
from student_model import KnowledgeComponent
from evaluator import Evaluator, Evidence, build_evidence
from curriculum import TOPICS, EXTRA, TASKS, T
DATA = Path(__file__).parent / 'data'

def valid_id(s):
    if not isinstance(s, str) or not re.fullmatch('[a-zA-Z0-9_-]{1,48}', s):
        raise ValueError('Ungültige Profil-ID')
    return s

def new_profile(sid):
    p = StudentProfile(valid_id(sid))
    s = SubjectProfile.mathematics_v1()
    s.kcs.update({k: KnowledgeComponent(k, n) for k, n in EXTRA})
    p.add_subject(s)
    return p

def load(sid, directory=DATA):
    sid = valid_id(sid)
    if (Path(directory) / f'{sid}.json').exists():
        p = StudentProfile.load(sid, directory)
        if p.student_id != sid or 'mathematics' not in p.subjects:
            raise ValueError('Profil beschädigt oder falsch zugeordnet.')
        for k, n in EXTRA:
            p.subjects['mathematics'].kcs.setdefault(k, KnowledgeComponent(k, n))
        return p
    return new_profile(sid)

def save(p, directory=DATA):
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory(dir=d) as td:
        sid = valid_id(p.student_id)
        p.save(td)
        tmp = Path(td) / f'{sid}.json'
        if os.name == 'posix':
            os.chmod(tmp, 384)
        with tmp.open('r+b') as f:
            os.fsync(f.fileno())
        os.replace(tmp, d / f'{sid}.json')
        if os.name == 'posix':
            fd = os.open(d, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
from answer_check import numeric, answer_matches

def local_backend(task, target_kcs, context, response):
    t = TASKS[task['id']]
    help_level = task.get('help_level', 0)
    if t.options:
        known = response in t.options
        correct = response == t.answer
    else:
        try:
            correct = answer_matches(response, t.answer, prompt=t.prompt, kc=t.kc)
            known = True
        except (ValueError, ZeroDivisionError):
            known = False
            correct = False
    process = 'guessed' if task.get('guessed') else 'with_help' if help_level else 'independent'
    return [dict(kc_id=t.kc, result='correct' if correct else 'incorrect' if known else 'unknown', concept='unknown', execution='unknown', process=process if known else 'unclear', tested_dimensions=['application'] if known else [], help_level=help_level, confidence='medium' if t.options else 'high', diagnostic_note='Antwort geprüft; Lösungsweg nicht unabhängig verifiziert.')]

def events(p, topic):
    return [e for e in p.session_history if e.get('kind') == 'answer' and e.get('topic') == topic]

def counts(p, k):
    return [e for e in p.session_history if e.get('kind') == 'answer' and e.get('kc') == k and (e.get('result') != 'unknown') and (not e.get('guessed'))]

def recent_distinct(es):
    latest = {}
    for e in es:
        latest.pop(e['task'], None)
        latest[e['task']] = e
    return list(latest.values())

def next_task(p, topic, mode='diagnosis'):
    keys = TOPICS[topic][1]
    ks = p.subjects['mathematics'].kcs
    history = events(p, topic)
    if mode == 'diagnosis':
        for k in keys:
            used = {e['task'] for e in history if e.get('mode') == 'diagnosis' and e['kc'] == k}
            choices = [t for t in T if t.kc == k][:2]
            choices = [t for t in choices if t.id not in used]
            if choices:
                return choices[0]
        return None

    def priority(k):
        es = counts(p, k)
        latest = recent_distinct(es)
        safe = len(latest) >= 2 and all((e['result'] == 'correct' and (not e['help']) for e in latest[-2:]))
        return (2 if safe else 0 if not es else 1, ks[k].mastery_probability, keys.index(k))
    k = min(keys, key=priority)
    policy = next((e for e in reversed(p.session_history) if e.get('kind') == 'task_policy' and e.get('topic') == topic), {})
    from dynamic_tasks import make, SUPPORTED, make_transfer, TRANSFER
    from learning_plan import latest, target
    lp = latest(p, topic)
    if lp and target(lp) in ks:
        k = target(lp)
    chosen = k if lp and target(lp) else policy.get('kc') or k
    if lp and (not lp.get('review_active')) and (not lp['detours']) and (not lp['completed']) and (lp['phase'] == 5) and (chosen in TRANSFER):
        used = {e['task'] for e in p.session_history if e.get('kind') == 'answer'}
        for attempt in range(100):
            task = make_transfer(chosen, f'{p.student_id}:{topic}:{len(history)}:{attempt}')
            if task.id not in used:
                TASKS[task.id] = task
                return task
    if (policy.get('source') == 'dynamic' or (lp and lp.get('review_active'))) and chosen in SUPPORTED:
        used = {e['task'] for e in p.session_history if e.get('kind') == 'answer'}
        for attempt in range(100):
            task, _ = make(chosen, f"{p.student_id}:{topic}:{len(history)}:{policy.get('nonce', '')}:{attempt}", policy.get('level', 'normal'))
            if task.id not in used:
                TASKS[task.id] = task
                return task
    candidates = [t for t in T if t.kc == k]
    recent = {e['task']: i for i, e in enumerate(p.session_history) if e.get('kind') == 'answer'}
    return min(candidates, key=lambda t: recent.get(t.id, -1))

def snapshot(p, topic):
    ks = p.subjects['mathematics'].kcs
    out = []
    lp = next((e['plan'] for e in reversed(p.session_history) if e.get('kind') == 'learning_plan_v8' and e.get('topic') == topic), {})
    for k in TOPICS[topic][1]:
        es = counts(p, k)
        latest = recent_distinct(es)
        independent = sum((e['result'] == 'correct' and (not e['help']) for e in latest))
        distinct = len(latest)
        safe = distinct >= 2 and all((e['result'] == 'correct' and (not e['help']) for e in latest[-2:]))
        status = 'Ungeprüft' if not es else 'Erste Hinweise' if distinct < 2 else 'Zwei Aufgaben sicher' if safe else 'Übungsbedarf'
        transfer = any((c.get('kc') == k and c.get('phase') == 'Transfer und Begründung' for c in lp.get('confirmed', [])))
        review = lp.get('review_queue', {}).get(k, {})
        if not es:
            code, label = ('ungeprueft', 'Noch nicht geprüft')
        elif distinct < 2:
            code, label = ('zu_wenig', 'Noch nicht ausreichend geprüft')
        elif safe and transfer and (review.get('state') == 'done'):
            code, label = ('gefestigt', 'Selbstständig nachgewiesen')
        elif safe and transfer and (review.get('state') != 'needs_practice'):
            code, label = ('transfer', 'Selbstständig nachgewiesen')
        elif safe:
            code, label = ('anwendung', 'Weitere Überprüfung notwendig')
        elif all((e['result'] == 'incorrect' for e in latest[-2:])):
            code, label = ('foerderbedarf', 'Förderbedarf festgestellt')
        else:
            code, label = ('pruefen', 'Weitere Überprüfung notwendig')
        out.append(dict(id=k, name=ks[k].name, score=round(ks[k].mastery_probability * 100), observations=len(es), distinct=distinct, independent=independent, status=status, status_code={'gefestigt': 'nachgewiesen', 'transfer': 'nachgewiesen', 'anwendung': 'pruefen'}.get(code, code), evidence_stage=code, status_label=label))
    return out

def plan(p, topic):
    rows = snapshot(p, topic)
    priority = [r for r in rows if r['status'] != 'Zwei Aufgaben sicher']
    units = []
    for r in priority:
        units.append(dict(title=r['name'], goal='Grundlagen überprüfen und zwei neue Aufgaben selbstständig lösen.', minutes=30))
    units.append(dict(title='Transfer und Lernkontrolle', goal='Neue Aufgaben ohne Hilfen; danach Lernplan überprüfen.', minutes=30))
    return units
BKT_SLIP = 0.15
BKT_LEARN = 0.0

def guess_rate(t):
    return 1 / len(t.options) if t.options else 0.15

def bkt_update(kc, correct, guess, evidence=None):
    prior = max(0.01, min(0.99, kc.mastery_probability))
    slip = BKT_SLIP
    likelihood = 1 - slip if correct else slip
    alternate = guess if correct else 1 - guess
    post = prior * likelihood / (prior * likelihood + (1 - prior) * alternate)
    kc.mastery_probability = max(0.01, min(0.99, post + (1 - post) * BKT_LEARN))
    kc.evidence_count += 1
    if evidence is not None:
        kc.evidence_history.append(evidence)

def record(p, topic, mode, task_id, answer, help_level=0, guessed=False):
    expected = next_task(p, topic, mode)
    if expected is None or task_id != expected.id:
        raise ValueError('Aufgabe nicht aktuell. Bitte neu laden.')
    t = expected
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 300:
        raise ValueError('Bitte eine kurze Antwort eingeben.')
    if not isinstance(help_level, int) or help_level not in (0, 1):
        raise ValueError('Ungültige Hilfeangabe')
    help_level = max(help_level, int(has_assistance(p, t.id)))
    e = Evaluator(local_backend).evaluate({'id': t.id, 'help_level': help_level, 'guessed': guessed}, [t.kc], [], answer)[0]
    prior = [x for x in counts(p, t.kc) if x['task'] == t.id]
    credited = not prior or (e.result == 'correct' and (not help_level) and (not any((x['result'] == 'correct' and (not x['help']) for x in prior))))
    if prior and (not help_level) and (not guessed) and (e.result == 'incorrect') and (prior[-1]['result'] == 'correct'):
        credited = True
    if e.result != 'unknown' and (not guessed) and credited:
        kc = p.subjects['mathematics'].kcs[t.kc]
        if not help_level:
            bkt_update(kc, e.result == 'correct', guess_rate(t), asdict(e))
        elif e.result == 'incorrect':
            kc.apply_update('execution_error', asdict(e))
        else:
            p.apply_evidence(e)
    p.session_history.append(dict(kind='answer', topic=topic, mode=mode, task=t.id, kc=t.kc, result=e.result, help=help_level, guessed=guessed, evidence=asdict(e), at=stamp(), answer=answer))
    feedback = 'Richtig!' if e.result == 'correct' else 'Noch nicht richtig.' if e.result == 'incorrect' else 'Diese Eingabe konnte ich nicht sicher auswerten.'
    return dict(result=e.result, feedback=feedback, solution=t.solution, guess=guessed, help=help_level)

def public_task(t):
    if not t:
        return None
    return dict(id=t.id, kc=t.kc, prompt=t.prompt, options=t.options, hint=t.hint)
from curriculum import PREREQUISITES
from datetime import datetime, timezone

def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def assistance(p, topic, mode, task_id, kind):
    t = next_task(p, topic, mode)
    if not t or t.id != task_id:
        raise ValueError('Aufgabe nicht aktuell.')
    p.session_history.append(dict(kind='assistance', topic=topic, mode=mode, task=task_id, source=kind, at=stamp()))

def has_assistance(p, task_id):
    for event in reversed(p.session_history):
        if event.get('task') != task_id:
            continue
        if event.get('kind') == 'answer':
            return False
        if event.get('kind') == 'assistance':
            return True
    return False

def local_dialogue(task, question, turn=0):
    q = question.casefold()
    if any((w in q for w in ('lösung', 'auflösung', 'ergebnis', 'auflösen', 'zeige die rechnung'))):
        return dict(reply='Hier ist ein möglicher Lösungsweg. Versuche anschließend eine neue Aufgabe ohne diese Hilfe.', board=[task.solution], follow_up='Welcher Schritt war für dich neu?')
    if turn > 0 and any((w in q for w in ('weiter', 'nicht verstanden', 'verstehe', 'nochmal', 'warum'))):
        return dict(reply='Betrachte zuerst den nächsten mathematischen Zusammenhang.', board=[task.hint, task.solution], follow_up='Kannst du begründen, warum dieser Schritt zulässig ist?')
    return dict(reply='Beginne mit diesem Hinweis. Ich möchte sehen, wie du selbst weiterrechnest.', board=[task.hint], follow_up='Was wäre dein erster Rechenschritt?')

def graph(p, topic):
    allskills = p.subjects['mathematics'].kcs
    out = []
    for k in TOPICS[topic][1]:
        for pre in PREREQUISITES.get(k, []):
            es = counts(p, pre)
            latest = {e['task']: e for e in es}
            independent = sum((e['result'] == 'correct' and (not e['help']) for e in latest.values()))
            out.append(dict(skill=allskills[k].name, prerequisite=allskills[pre].name, status='Mindestens zwei selbstständige Lösungen' if independent >= 2 else 'Noch prüfen' if not es else 'Vertiefen / prüfen'))
    return out

def profile_list(directory=DATA):
    out = []
    for path in sorted(Path(directory).glob('*.json'), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            p = load(path.stem, directory)
            meta = next((x for x in reversed(p.session_history) if x.get('kind') == 'profile'), {})
            out.append({'sid': p.student_id, 'label': meta.get('alias') or 'Testprofil ' + p.student_id[:6], 'answers': sum((e.get('kind') == 'answer' for e in p.session_history))})
        except (ValueError, KeyError, OSError):
            continue
    return out
