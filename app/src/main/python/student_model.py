from dataclasses import dataclass, field
from typing import Any, Dict, List
UPDATE_STRENGTHS = {'clean_correct': 0.15, 'correct_with_explanation': 0.2, 'successful_transfer': 0.25, 'correct_with_help': 0.07, 'execution_error': -0.03, 'conceptual_error': -0.15, 'guess': 0.0, 'unclear': 0.0}

@dataclass
class KnowledgeComponent:
    kc_id: str
    name: str
    mastery_probability: float = 0.2
    evidence_count: int = 0
    evidence_history: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def stage(self) -> int:
        if self.evidence_count < 2:
            return 1
        if self.mastery_probability < 0.5:
            return 2
        if self.mastery_probability < 0.75:
            return 3
        return 4

    def apply_update(self, evidence_type: str, evidence: Any=None) -> None:
        if evidence_type not in UPDATE_STRENGTHS:
            raise ValueError(f'Unknown evidence type: {evidence_type}')
        strength = UPDATE_STRENGTHS[evidence_type]
        p = self.mastery_probability
        if strength >= 0:
            self.mastery_probability = p + strength * (1 - p)
        else:
            self.mastery_probability = p - abs(strength) * p
        self.mastery_probability = max(0.0, min(1.0, self.mastery_probability))
        self.evidence_count += 1
        if evidence is not None:
            self.evidence_history.append(evidence)
