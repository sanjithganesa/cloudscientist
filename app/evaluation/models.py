from typing import Dict, List

from pydantic import BaseModel


class EvaluationCase(BaseModel):
    incident_id: str
    expected_root_cause_category: str


class EvaluationResult(BaseModel):
    incident_id: str
    expected_root_cause_category: str
    predicted_root_cause_category: str
    confidence: float
    correct: bool


class EvaluationSummary(BaseModel):
    total_cases: int
    correct_cases: int
    accuracy: float
    average_confidence: float
    correct_average_confidence: float
    incorrect_average_confidence: float

    per_hypothesis_accuracy: Dict[str, float]
    per_category_precision: Dict[str, float]
    per_category_recall: Dict[str, float]
    per_category_f1: Dict[str, float]

    confusion_matrix: Dict[str, Dict[str, int]]
    results: List[EvaluationResult]