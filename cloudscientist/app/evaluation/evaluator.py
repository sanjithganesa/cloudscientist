import json
from typing import Dict, List

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.evaluation.models import EvaluationResult, EvaluationSummary
from app.models.incident import Incident


class CloudScientistEvaluator:

    def __init__(self):
        self.evidence_agent = EvidenceAgent()
        self.investigator = InvestigatorAgent()

    def load_cases(self, path: str) -> List[dict]:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def evaluate_case(self, case: dict) -> EvaluationResult:

        incident = Incident(
            incident_id=case["incident_id"],
            service=case["service"],
            severity=case["severity"],
            started_at=case["started_at"],
            scenario=case["scenario"],
            symptoms=case["symptoms"],
            affected_services=case["affected_services"],
            description=case["description"],
        )

        evidence = self.evidence_agent.collect(incident)

        result = self.investigator.investigate(
            incident=incident,
            evidence=evidence,
        )

        predicted = result.root_cause.primary_hypothesis_id
        expected = case["expected_root_cause"]

        return EvaluationResult(
            incident_id=case["incident_id"],
            expected_root_cause=expected,
            predicted_root_cause=predicted,
            confidence=result.root_cause.confidence,
            correct=predicted == expected,
        )

    def evaluate(self, cases: List[dict]) -> EvaluationSummary:

        results = [
            self.evaluate_case(case)
            for case in cases
        ]

        return self.summarize(results)

    def summarize(
        self,
        results: List[EvaluationResult],
    ) -> EvaluationSummary:

        total = len(results)

        correct = sum(
            1
            for result in results
            if result.correct
        )

        accuracy = (
            correct / total
            if total > 0
            else 0.0
        )

        # --------------------------------------------------
        # Overall confidence
        # --------------------------------------------------

        average_confidence = (
            sum(result.confidence for result in results) / total
            if total > 0
            else 0.0
        )

        # --------------------------------------------------
        # Confidence on correct predictions
        # --------------------------------------------------

        correct_results = [
            result
            for result in results
            if result.correct
        ]

        correct_average_confidence = (
            sum(
                result.confidence
                for result in correct_results
            )
            / len(correct_results)
            if correct_results
            else 0.0
        )

        # --------------------------------------------------
        # Confidence on incorrect predictions
        # --------------------------------------------------

        incorrect_results = [
            result
            for result in results
            if not result.correct
        ]

        incorrect_average_confidence = (
            sum(
                result.confidence
                for result in incorrect_results
            )
            / len(incorrect_results)
            if incorrect_results
            else 0.0
        )

        # --------------------------------------------------
        # Per-hypothesis accuracy
        # --------------------------------------------------

        hypothesis_stats: Dict[str, Dict[str, int]] = {}

        for result in results:

            expected = result.expected_root_cause

            if expected not in hypothesis_stats:
                hypothesis_stats[expected] = {
                    "total": 0,
                    "correct": 0,
                }

            hypothesis_stats[expected]["total"] += 1

            if result.correct:
                hypothesis_stats[expected]["correct"] += 1

        per_hypothesis_accuracy = {}

        for hypothesis, stats in hypothesis_stats.items():

            per_hypothesis_accuracy[hypothesis] = (
                stats["correct"]
                / stats["total"]
            )

        # --------------------------------------------------
        # Confusion matrix
        # --------------------------------------------------

        labels = ["H1", "H2", "H3"]

        confusion_matrix = {
            expected: {
                predicted: 0
                for predicted in labels
            }
            for expected in labels
        }

        for result in results:

            expected = result.expected_root_cause
            predicted = result.predicted_root_cause

            if expected not in confusion_matrix:
                confusion_matrix[expected] = {
                    label: 0
                    for label in labels
                }

            if predicted not in confusion_matrix[expected]:
                confusion_matrix[expected][predicted] = 0

            confusion_matrix[expected][predicted] += 1

        # --------------------------------------------------
        # Final evaluation summary
        # --------------------------------------------------

        return EvaluationSummary(
            total_cases=total,
            correct_cases=correct,
            accuracy=accuracy,
            average_confidence=average_confidence,
            correct_average_confidence=correct_average_confidence,
            incorrect_average_confidence=incorrect_average_confidence,
            per_hypothesis_accuracy=per_hypothesis_accuracy,
            confusion_matrix=confusion_matrix,
            results=results,
        )