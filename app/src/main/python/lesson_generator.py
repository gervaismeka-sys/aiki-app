from __future__ import annotations
import json, os
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Callable
from teacher import _parse_json
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

@dataclass
class LessonPlan:
    title: str
    learning_goal: str
    kc_sequence: List[str]
    phases: List[Dict[str, Any]]
    success_criteria: List[str]

    def to_dict(self):
        return asdict(self)
PROMPT = 'Du bist der Lesson Planner eines adaptiven KI-Tutors.\nErstelle keine fertigen Dialoge. Erstelle eine Unterrichtsstruktur, die der\nTeacher später Schritt für Schritt ausführt. Gehe von konkret/intuitiv zu\nformal/abstrakt. Berücksichtige die Knowledge Components. Die Phasen sind\nLeitplanken, keine Texte für den Schüler.\nAntworte als JSON mit title, learning_goal, kc_sequence, phases und\nsuccess_criteria.'

def generate_lesson_plan(topic, learning_goal, knowledge_components, backend: Optional[Callable]=None):
    payload = {'topic': topic, 'learning_goal': learning_goal, 'knowledge_components': knowledge_components}
    if backend:
        raw = backend(payload)
    else:
        if OpenAI is None:
            raise RuntimeError('openai package is not installed.')
        client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
        model = os.environ.get('OPENAI_TEACHER_MODEL') or os.environ.get('AIKI_MODEL')
        if not model:
            raise ValueError('AIKI_MODEL oder OPENAI_TEACHER_MODEL konfigurieren.')
        r = client.responses.create(model=model, store=False, input=[{'role': 'system', 'content': PROMPT}, {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}])
        raw = _parse_json(r.output_text)
    return LessonPlan(str(raw['title']), str(raw['learning_goal']), list(raw['kc_sequence']), list(raw['phases']), list(raw['success_criteria']))
