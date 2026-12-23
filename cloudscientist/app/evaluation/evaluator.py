
import json
from types import SimpleNamespace
from typing import Dict, List

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.evaluation.categories import classify_hypothesis
from app.evaluation.models import (
    EvaluationResult,
    EvaluationSummary,
)
from app.models.incident import Incident, sanitize_incident


def calculate_classification_metrics(
    confusion_matrix: Dict[str, Dict[str, int]],
    categories: List[str],
) -> tuple[Dict[str, float], Dict[str, float], Dict[str, float]]:
    """Calculate per-category precision, recall, and F1-score."""

    precision_by_category: Dict[str, float] = {}
    recall_by_category: Dict[str, float] = {}
    f1_by_category: Dict[str, float] = {}

    for category in categories:
        true_positives = confusion_matrix[category][category]

        false_positives = sum(
            confusion_matrix[actual][category]
            for actual in categories
            if actual != category
        )

        false_negatives = sum(
            confusion_matrix[category][predicted]
            for predicted in categories
            if predicted != category
        )

        precision = (
            true_positives / (true_positives + false_positives)
            if true_positives + false_positives
            else 0.0
        )

        recall = (
            true_positives / (true_positives + false_negatives)
            if true_positives + false_negatives
            else 0.0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )

        precision_by_category[category] = round(precision, 4)
        recall_by_category[category] = round(recall, 4)
        f1_by_category[category] = round(f1, 4)

    return precision_by_category, recall_by_category, f1_by_category


def build_confusion_matrix(
    results: list,
    categories: List[str],
    expected_attribute: str,
    predicted_attribute: str,
) -> Dict[str, Dict[str, int]]:
    """Build a confusion matrix for the specified result attributes."""

    matrix = {
        actual: {predicted: 0 for predicted in categories}
        for actual in categories
    }

    for result in results:
        actual = getattr(result, expected_attribute)
        predicted = getattr(result, predicted_attribute)
        matrix[actual][predicted] += 1

    return matrix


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
            if incident.incident_id not in expected_categories:
                raise ValueError(
                    "Missing expected category for incident "
                    f"{incident.incident_id!r}"
                )

            # Remove simulator ground truth before evidence collection.
            safe_incident = sanitize_incident(incident)

            # Collect only explicitly supplied observations.
            evidence = self.evidence_agent.collect_observed(
                safe_incident
            )

            investigation = self.investigator.investigate(
                incident=safe_incident,
                evidence=evidence,
            )

            primary = investigation.root_cause

            predicted_category = classify_hypothesis(
                title=primary.primary_hypothesis,
                explanation=" ".join(primary.reasoning),
            )

            expected_category = expected_categories[incident.incident_id]
            normalized_prediction = predicted_category or "unknown"

            results.append(
                EvaluationResult(
                    incident_id=incident.incident_id,
                    expected_root_cause_category=expected_category,
                    predicted_root_cause_category=normalized_prediction,
                    confidence=primary.confidence,
                    correct=normalized_prediction == expected_category,
                )
            )

        total_cases = len(results)
        correct_cases = sum(result.correct for result in results)

        accuracy = (
            correct_cases / total_cases
            if total_cases
            else 0.0
        )

        confidences = [result.confidence for result in results]

        correct_confidences = [
            result.confidence
            for result in results
            if result.correct
        ]

        incorrect_confidences = [
            result.confidence
            for result in results
            if not result.correct
        ]

        categories = sorted(
            {
                result.expected_root_cause_category
                for result in results
            }
            | {
                result.predicted_root_cause_category
                for result in results
            }
        )

        confusion_matrix = build_confusion_matrix(
            results,
            categories,
            "expected_root_cause_category",
            "predicted_root_cause_category",
        )

        precision, recall, f1 = calculate_classification_metrics(
            confusion_matrix,
            categories,
        )

        per_category_accuracy = {}

        for category in categories:
            category_results = [
                result
                for result in results
                if result.expected_root_cause_category == category
            ]

            if category_results:
                per_category_accuracy[category] = round(
                    sum(result.correct for result in category_results)
                    / len(category_results),
                    4,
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
                if correct_confidences
                else 0.0,
                4,
            ),
            incorrect_average_confidence=round(
                sum(incorrect_confidences) / len(incorrect_confidences)
                if incorrect_confidences
                else 0.0,
                4,
            ),
            per_hypothesis_accuracy=per_category_accuracy,
            per_category_precision=precision,
            per_category_recall=recall,
            per_category_f1=f1,
            confusion_matrix=confusion_matrix,
            results=results,
        )


class CloudScientistEvaluator:
    """Backward-compatible evaluator for legacy H1/H2/H3 tests."""

    def __init__(self):
        self.evidence_agent = EvidenceAgent()
        self.investigator = InvestigatorAgent()

    def load_cases(self, dataset_path: str):
        with open(dataset_path, "r", encoding="utf-8") as file:
            cases = json.load(file)

        category_to_id = {
            "connection_pool_exhaustion": "H1",
            "database_cpu_saturation": "H2",
            "deployment_failure": "H3",
            "insufficient_evidence": "insufficient_evidence",
        }

        for case in cases:
            if "expected_root_cause" not in case:
                category = case.get("expected_root_cause_category")

                if category not in category_to_id:
                    raise ValueError(
                        "Unknown expected root-cause category "
                        f"{category!r} in incident "
                        f"{case.get('incident_id')!r}"
                    )

                case["expected_root_cause"] = category_to_id[category]

        return cases

    def evaluate(self, cases):
        results = []

        for case in cases:
            incident_data = case.get("incident", case)
            incident = Incident(**incident_data)

            # Remove simulator ground truth before evidence collection.
            safe_incident = sanitize_incident(incident)

            # Collect only explicitly supplied observations.
            evidence = self.evidence_agent.collect_observed(
                safe_incident
            )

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

        correct_results = [
            result for result in results
            if result.correct
        ]

        incorrect_results = [
            result for result in results
            if not result.correct
        ]

        correct_count = len(correct_results)

        categories = sorted(
            {result.expected_root_cause for result in results}
            | {result.predicted_root_cause for result in results}
        )

        confusion_matrix = build_confusion_matrix(
            results,
            categories,
            "expected_root_cause",
            "predicted_root_cause",
        )

        precision, recall, f1 = calculate_classification_metrics(
            confusion_matrix,
            categories,
        )

        per_hypothesis_accuracy = {}

        # Only H1, H2 and H3 are hypotheses.
        # insufficient_evidence is an abstention outcome.
        for category in ("H1", "H2", "H3"):
            category_results = [
                result
                for result in results
                if result.expected_root_cause == category
            ]

            if category_results:
                per_hypothesis_accuracy[category] = round(
                    sum(result.correct for result in category_results)
                    / len(category_results),
                    4,
                )

        confidences = [
            result.confidence
            for result in results
        ]

        return SimpleNamespace(
            total_cases=total,
            correct_cases=correct_count,
            accuracy=correct_count / total if total else 0.0,
            average_confidence=(
                sum(confidences) / total if total else 0.0
            ),
            correct_average_confidence=(
                sum(result.confidence for result in correct_results)
                / len(correct_results)
                if correct_results
                else 0.0
            ),
            incorrect_average_confidence=(
                sum(result.confidence for result in incorrect_results)
                / len(incorrect_results)
                if incorrect_results
                else 0.0
            ),
            per_hypothesis_accuracy=per_hypothesis_accuracy,
            per_category_precision=precision,
            per_category_recall=recall,
            per_category_f1=f1,
            confusion_matrix=confusion_matrix,
            results=results,
        )

    @staticmethod
    def _legacy_hypothesis_label(root_cause) -> str:
        """Map a predicted root cause to the legacy H1/H2/H3 label."""

        hypothesis_id = getattr(
            root_cause,
            "primary_hypothesis_id",
            None,
        )

        if hypothesis_id in {"H1", "H2", "H3"}:
            return hypothesis_id

        if hypothesis_id == "NONE":
            return "insufficient_evidence"

        title = str(
            getattr(root_cause, "primary_hypothesis", "")
        )

        reasoning = getattr(root_cause, "reasoning", [])
        explanation = " ".join(
            str(item) for item in reasoning
        )

        category = classify_hypothesis(
            title,
            explanation,
        )

        category_to_id = {
            "connection_pool_exhaustion": "H1",
            "database_cpu_saturation": "H2",
            "deployment_failure": "H3",
            "insufficient_evidence": "insufficient_evidence",
        }

        if category in category_to_id:
            return category_to_id[category]

        text = f"{title} {explanation}".lower()

        if any(
            term in text
            for term in (
                "deployment",
                "configuration error",
                "configuration failure",
                "misconfiguration",
            )
        ):
            return "H3"

        if any(
            term in text
            for term in (
                "connection pool",
                "connection exhaustion",
                "connection leak",
            )
        ):
            return "H1"

        if any(
            term in text
            for term in (
                "database cpu",
                "cpu saturation",
                "database resource saturation",
            )
        ):
            return "H2"

        return "unknown"
