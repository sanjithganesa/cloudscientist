
import json
from pathlib import Path
from typing import Dict, List
from types import SimpleNamespace

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.evaluation.categories import classify_hypothesis
from app.evaluation.models import (
    EvaluationResult,
    EvaluationSummary,
)
from app.models.incident import Incident, sanitize_incident

class InvestigatorEvaluator:
    """Evaluate investigations using semantic root-cause categories."""

    def __init__(
        self,
        evidence_agent: EvidenceAgent,
        investigator: InvestigatorAgent,
    ):
        self.evidence_agent = evidence_agent
        self.investigator = investigator

    def evaluate(
        self,
        incidents: List[Incident],
        expected_categories: Dict[str, str],
    ) -> EvaluationSummary:
        results: List[EvaluationResult] = []

        for incident in incidents:
            # Collect simulated evidence before removing simulator ground truth.
            evidence = self.evidence_agent.collect(incident)

            # The investigator must not receive the simulator scenario.
            safe_incident = sanitize_incident(incident)

            investigation = self.investigator.investigate(
                incident=safe_incident,
                evidence=evidence,
            )

            primary = investigation.root_cause

            predicted_category = classify_hypothesis(
                title=primary.primary_hypothesis,
                explanation=" ".join(primary.reasoning),
            )

            expected_category = expected_categories[
                incident.incident_id
            ]

            correct = predicted_category == expected_category

            results.append(
                EvaluationResult(
                    incident_id=incident.incident_id,
                    expected_root_cause_category=expected_category,
                    predicted_root_cause_category=(
                        predicted_category or "unknown"
                    ),
                    confidence=primary.confidence,
                    correct=correct,
                )
            )

        total_cases = len(results)
        correct_cases = sum(r.correct for r in results)

        accuracy = correct_cases / total_cases if total_cases else 0.0

        confidences = [r.confidence for r in results]
        correct_confidences = [
            r.confidence for r in results if r.correct
        ]
        incorrect_confidences = [
            r.confidence for r in results if not r.correct
        ]

        categories = sorted(
            {
                r.expected_root_cause_category for r in results
            }
            | {
                r.predicted_root_cause_category for r in results
            }
        )

        confusion_matrix = {
            expected: {predicted: 0 for predicted in categories}
            for expected in categories
        }

        for result in results:
            confusion_matrix[
                result.expected_root_cause_category
            ][
                result.predicted_root_cause_category
            ] += 1

        per_category_accuracy = {}

        for category in categories:
            category_results = [
                r for r in results
                if r.expected_root_cause_category == category
            ]

            if category_results:
                per_category_accuracy[category] = (
                    sum(r.correct for r in category_results)
                    / len(category_results)
                )

        return EvaluationSummary(
            total_cases=total_cases,
            correct_cases=correct_cases,
            accuracy=round(accuracy, 4),
            average_confidence=round(
                sum(confidences) / total_cases if total_cases else 0.0,
                4,
            ),
            correct_average_confidence=round(
                sum(correct_confidences) / len(correct_confidences)
                if correct_confidences else 0.0,
                4,
            ),
            incorrect_average_confidence=round(
                sum(incorrect_confidences) / len(incorrect_confidences)
                if incorrect_confidences else 0.0,
                4,
            ),
            per_hypothesis_accuracy=per_category_accuracy,
            confusion_matrix=confusion_matrix,
            results=results,
        )


class CloudScientistEvaluator:
    """
    Backward-compatible evaluator for the existing H1/H2/H3 tests.

    This class loads the legacy dataset and evaluates the deterministic
    investigator. It does not replace the semantic evaluator above.
    """

    def __init__(self):
        self.evidence_agent = EvidenceAgent()
        self.investigator = InvestigatorAgent()

    def load_cases(self, dataset_path: str):
        with open(dataset_path, "r", encoding="utf-8") as file:
            cases = json.load(file)

        # Support the current semantic-category dataset.
        for case in cases:
            if "expected_root_cause" not in case:
                category = case.get("expected_root_cause_category")

                category_to_id = {
                    "connection_pool_exhaustion": "H1",
                    "database_cpu_saturation": "H2",
                    "deployment_failure": "H3",
                }

                if category in category_to_id:
                    case["expected_root_cause"] = category_to_id[category]

        return cases

    def evaluate(self, cases):
        results = []

        for case in cases:
            # Legacy dataset cases are expected to contain an incident
            # payload and an H1/H2/H3 expected_root_cause label.
            incident_data = case.get("incident", case)

            incident = Incident(**incident_data)

            # Collect simulated evidence before removing simulator ground truth.
            evidence = self.evidence_agent.collect(incident)

            # The investigator must not receive the simulator scenario.
            safe_incident = sanitize_incident(incident)

            investigation = self.investigator.investigate(
                incident=safe_incident,
                evidence=evidence,
            )

            root_cause = investigation.root_cause
            predicted = self._legacy_hypothesis_label(root_cause)

            expected = case["expected_root_cause"]

            results.append(
                SimpleNamespace(
                    incident_id=incident.incident_id,
                    expected_root_cause=expected,
                    predicted_root_cause=predicted,
                    confidence=root_cause.confidence,
                    correct=predicted == expected,
                )
            )

        total = len(results)
        correct_results = [r for r in results if r.correct]
        incorrect_results = [r for r in results if not r.correct]

        correct_count = len(correct_results)

        categories = sorted(
            {r.expected_root_cause for r in results}
            | {r.predicted_root_cause for r in results}
        )

        confusion_matrix = {
            expected: {predicted: 0 for predicted in categories}
            for expected in categories
        }

        for result in results:
            confusion_matrix[result.expected_root_cause][
                result.predicted_root_cause
            ] += 1

        per_hypothesis_accuracy = {}

        for category in categories:
            category_results = [
                r for r in results
                if r.expected_root_cause == category
            ]

            if category_results:
                per_hypothesis_accuracy[category] = (
                    sum(r.correct for r in category_results)
                    / len(category_results)
                )

        confidences = [r.confidence for r in results]

        return SimpleNamespace(
            total_cases=total,
            correct_cases=correct_count,
            accuracy=correct_count / total if total else 0.0,
            average_confidence=(
                sum(confidences) / total if total else 0.0
            ),
            correct_average_confidence=(
                sum(r.confidence for r in correct_results)
                / len(correct_results)
                if correct_results else 0.0
            ),
            incorrect_average_confidence=(
                sum(r.confidence for r in incorrect_results)
                / len(incorrect_results)
                if incorrect_results else 0.0
            ),
            per_hypothesis_accuracy=per_hypothesis_accuracy,
            confusion_matrix=confusion_matrix,
            results=results,
        )

    
    @staticmethod
    def _legacy_hypothesis_label(root_cause) -> str:
        """Map a predicted root cause to the legacy H1/H2/H3 label."""

        # First, use an explicit hypothesis ID if available.
        hypothesis_id = getattr(root_cause, "hypothesis_id", None)

        if hypothesis_id in {"H1", "H2", "H3"}:
            return hypothesis_id

        # Otherwise, classify the predicted title and reasoning.
        title = str(
            getattr(root_cause, "primary_hypothesis", "")
        )
        reasoning = getattr(root_cause, "reasoning", [])
        explanation = " ".join(str(item) for item in reasoning)

        category = classify_hypothesis(title, explanation)

        category_to_id = {
            "connection_pool_exhaustion": "H1",
            "database_cpu_saturation": "H2",
            "deployment_failure": "H3",
        }

        if category in category_to_id:
            return category_to_id[category]

        # Fallback for known legacy hypothesis titles.
        text = f"{title} {explanation}".lower()

        if any(term in text for term in (
            "deployment",
            "configuration error",
            "configuration failure",
            "misconfiguration",
        )):
            return "H3"

        if any(term in text for term in (
            "connection pool",
            "connection exhaustion",
            "connection leak",
        )):
            return "H1"

        if any(term in text for term in (
            "database cpu",
            "cpu saturation",
            "database resource saturation",
        )):
            return "H2"

        return "unknown"