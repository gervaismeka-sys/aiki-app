from __future__ import annotations
import json, os
from dataclasses import dataclass, asdict
from typing import Any, Callable, Dict, List, Optional
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

@dataclass
class TeacherStep:
    teacher_message: str
    action: str
    target_kc: Optional[str]
    pedagogical_goal: str
    expected_student_action: str
    difficulty: str
    help_level: int
    decision_note: str

    @classmethod
    def from_dict(cls, d):
        return cls(str(d.get('teacher_message', '')).strip(), str(d.get('action', 'ask')).strip(), d.get('target_kc'), str(d.get('pedagogical_goal', '')).strip(), str(d.get('expected_student_action', '')).strip(), str(d.get('difficulty', 'normal')).strip(), int(d.get('help_level', 0)), str(d.get('decision_note', '')).strip())
SYSTEM_PROMPT = 'Du bist der Teacher-Agent eines adaptiven KI-Tutors.\nDu erzeugst IMMER NUR DEN NÄCHSTEN Lehrerbeitrag, niemals einen kompletten\nUnterrichtsdialog im Voraus.\n\nArbeite mit Lernziel, Student Model, bisherigem Dialog und Lesson Context.\nBeginne bei unbekanntem Stoff konkret und intuitiv; formalisiere erst später.\nWenn der Schüler etwas nicht versteht, gehe einen kleinen Schritt zurück.\nWenn er etwas sicher beherrscht, erhöhe Schwierigkeit oder prüfe Transfer.\nGib Lösungen nicht unnötig vor. Stelle natürliche Fragen und nutze Beispiele\noder Gegenbeispiele. Lass den Schüler arbeiten. Keine künstlichen Sätze wie\n"Jetzt prüfe ich dein Verständnis".\n\nAntworte ausschließlich als JSON:\n{\n "teacher_message":"...",\n "action":"explain|ask|probe|example|counterexample|guided_step|practice|transfer|recap",\n "target_kc":"..." ,\n "pedagogical_goal":"...",\n "expected_student_action":"...",\n "difficulty":"easy|normal|hard",\n "help_level":0,\n "decision_note":"kurze sachliche Begründung"\n}'

def _parse_json(text):
    text = text.strip()
    if '```' in text:
        text = text.replace('```json', '').replace('```', '').strip()
    a, b = (text.find('{'), text.rfind('}'))
    if a < 0 or b <= a:
        raise ValueError('Teacher backend returned no JSON object.')
    return json.loads(text[a:b + 1])

def openai_backend(payload):
    if OpenAI is None:
        raise RuntimeError('openai package is not installed.')
    client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
    model = os.environ.get('OPENAI_TEACHER_MODEL') or os.environ.get('AIKI_MODEL')
    if not model:
        raise ValueError('AIKI_MODEL oder OPENAI_TEACHER_MODEL konfigurieren.')
    r = client.responses.create(model=model, store=False, input=[{'role': 'system', 'content': SYSTEM_PROMPT}, {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False, indent=2)}])
    return _parse_json(r.output_text)

class Teacher:

    def __init__(self, backend: Optional[Callable]=None):
        self.backend = backend or openai_backend

    def generate_next_step(self, learning_goal, student_package, conversation, lesson_context=None):
        payload = {'learning_goal': learning_goal, 'student_model': student_package, 'conversation': conversation[-12:], 'lesson_context': lesson_context or {}}
        step = TeacherStep.from_dict(self.backend(payload))
        self._validate(step)
        return step

    @staticmethod
    def _validate(s):
        actions = {'explain', 'ask', 'probe', 'example', 'counterexample', 'guided_step', 'practice', 'transfer', 'recap'}
        if not s.teacher_message:
            raise ValueError('Teacher generated an empty message.')
        if s.action not in actions:
            raise ValueError('Invalid teacher action: ' + s.action)
        if s.difficulty not in {'easy', 'normal', 'hard'}:
            raise ValueError('Invalid difficulty.')
        if not 0 <= s.help_level <= 8:
            raise ValueError('help_level must be 0..8.')
        if len(s.teacher_message) > 1800:
            raise ValueError('Teacher message too long.')

def run_turn(teacher, learning_goal, student_profile, conversation, lesson_context=None, subject_id='mathematics', current_kc=None):
    package = student_profile.live_package(subject_id=subject_id, current_kc=current_kc)
    return teacher.generate_next_step(learning_goal, package, conversation, lesson_context)
