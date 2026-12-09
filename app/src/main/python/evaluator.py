from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
VALID_RESULTS = {'correct', 'incorrect', 'partial', 'unknown'}
VALID_CONCEPTS = {'correct', 'incorrect', 'partial', 'unknown'}
VALID_EXECUTIONS = {'correct', 'error', 'multiple_errors', 'unknown'}
VALID_PROCESSES = {'independent', 'with_help', 'guessed', 'unclear'}
VALID_CONFIDENCES = {'high', 'medium', 'low'}
VALID_DIMENSIONS = {'concept', 'application', 'independence', 'transfer', 'explanation', 'retention'}

class EvaluatorValidationError(ValueError):
    pass

@dataclass(frozen=True)
class Evidence:
    kc_id: str
    result: str
    concept: str
    execution: str
    process: str
    tested_dimensions: List[str] = field(default_factory=list)
    help_level: int = 0
    confidence: str = 'medium'
    diagnostic_note: Optional[str] = None

def build_evidence(raw: Dict[str, Any], target_kcs: List[str]) -> Evidence:
    kc_id = raw.get('kc_id')
    if kc_id not in target_kcs:
        raise EvaluatorValidationError(f'Invalid target KC: {kc_id!r}')
    result = raw.get('result', 'unknown')
    concept = raw.get('concept', 'unknown')
    execution = raw.get('execution', 'unknown')
    process = raw.get('process', 'unclear')
    dims = list(raw.get('tested_dimensions', []))
    help_level = raw.get('help_level', 0)
    confidence = raw.get('confidence', 'medium')
    note = raw.get('diagnostic_note')
    if result not in VALID_RESULTS or concept not in VALID_CONCEPTS or execution not in VALID_EXECUTIONS:
        raise EvaluatorValidationError('Invalid result/concept/execution')
    if process not in VALID_PROCESSES or confidence not in VALID_CONFIDENCES:
        raise EvaluatorValidationError('Invalid process/confidence')
    if not isinstance(help_level, int) or not 0 <= help_level <= 8:
        raise EvaluatorValidationError('Invalid help_level')
    if not set(dims).issubset(VALID_DIMENSIONS):
        raise EvaluatorValidationError('Invalid tested_dimensions')
    if not dims:
        result = concept = execution = 'unknown'
        process = 'unclear'
    if process == 'guessed':
        concept = execution = 'unknown'
    if concept == 'incorrect':
        execution = 'unknown'
    return Evidence(kc_id, result, concept, execution, process, dims, help_level, confidence, note)
ReasoningBackend = Callable[[dict, List[str], list, str], List[Dict[str, Any]]]

def no_backend(*args, **kwargs):
    raise NotImplementedError('No reasoning backend configured.')

class Evaluator:

    def __init__(self, reasoning_backend: ReasoningBackend=no_backend):
        self.reasoning_backend = reasoning_backend

    def evaluate(self, task, target_kcs, conversation_context, student_response):
        raw = self.reasoning_backend(task, target_kcs, conversation_context, student_response)
        if not isinstance(raw, list):
            raise EvaluatorValidationError('Backend must return a list')
        return [build_evidence(x, target_kcs) for x in raw]
