from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List
import json
from student_model import KnowledgeComponent
from evaluator import Evidence
KC_DEFS = [('bruch_01', 'Bruch als mathematische Größe verstehen'), ('bruch_02', 'Gleichnamige Brüche addieren'), ('bruch_03', 'Gemeinsamen Nenner bestimmen'), ('bruch_04', 'Brüche erweitern'), ('bruch_05', 'Brüche mit unterschiedlichen Nennern addieren'), ('bruch_06', 'Lösungsweg bei Bruchaddition erklären')]

def evidence_to_update(e: Evidence):
    if e.process == 'guessed':
        return 'guess'
    if e.result == 'unknown' or e.process == 'unclear':
        return 'unclear'
    if e.concept == 'incorrect':
        return 'conceptual_error'
    if e.execution in {'error', 'multiple_errors'}:
        return 'execution_error'
    if e.result == 'correct' and e.process == 'with_help':
        return 'correct_with_help'
    if 'transfer' in e.tested_dimensions and e.result == 'correct':
        return 'successful_transfer'
    if 'explanation' in e.tested_dimensions and e.result == 'correct':
        return 'correct_with_explanation'
    if e.result == 'correct':
        return 'clean_correct'
    return 'unclear'

@dataclass
class SubjectProfile:
    subject_id: str
    kcs: Dict[str, KnowledgeComponent] = field(default_factory=dict)

    @classmethod
    def mathematics_v1(cls):
        return cls('mathematics', {i: KnowledgeComponent(i, n) for i, n in KC_DEFS})

    def apply_evidence(self, e: Evidence):
        self.kcs[e.kc_id].apply_update(evidence_to_update(e), e.__dict__)

    def live_package(self, current_kc=None):
        return {'subject': self.subject_id, 'kcs': {k: {'name': v.name, 'mastery_probability': v.mastery_probability, 'evidence_count': v.evidence_count, 'stage': v.stage} for k, v in self.kcs.items()}, 'current_kc': current_kc}

@dataclass
class StudentProfile:
    student_id: str
    subjects: Dict[str, SubjectProfile] = field(default_factory=dict)
    session_history: List[Dict[str, Any]] = field(default_factory=list)

    def add_subject(self, subject):
        self.subjects[subject.subject_id] = subject

    def apply_evidence(self, e, subject_id='mathematics'):
        self.subjects[subject_id].apply_evidence(e)

    def live_package(self, subject_id='mathematics', current_kc=None):
        return {'student_id': self.student_id, 'subjects': {sid: s.live_package(current_kc if sid == subject_id else None) for sid, s in self.subjects.items()}}

    def save(self, directory='data'):
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        data = {'student_id': self.student_id, 'subjects': {}, 'session_history': self.session_history}
        for sid, s in self.subjects.items():
            data['subjects'][sid] = {'kcs': {kid: {'name': kc.name, 'mastery_probability': kc.mastery_probability, 'evidence_count': kc.evidence_count, 'evidence_history': kc.evidence_history} for kid, kc in s.kcs.items()}}
        (d / f'{self.student_id}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

    @classmethod
    def load(cls, student_id, directory='data'):
        data = json.loads((Path(directory) / f'{student_id}.json').read_text(encoding='utf-8'))
        p = cls(data['student_id'], session_history=data.get('session_history', []))
        for sid, sd in data['subjects'].items():
            s = SubjectProfile(sid)
            for kid, kd in sd['kcs'].items():
                s.kcs[kid] = KnowledgeComponent(kid, kd['name'], kd['mastery_probability'], kd['evidence_count'], kd.get('evidence_history', []))
            p.add_subject(s)
        return p
