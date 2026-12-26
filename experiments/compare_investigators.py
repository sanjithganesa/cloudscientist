import json
from collections import defaultdict

from app.agents.evidence_agent import EvidenceAgent
from app.agents.investigator import InvestigatorAgent
from app.agents.llm_investigator import LLMInvestigator
from app.core.bedrock import BedrockLLM
from app.core.config import AWS_REGION, BEDROCK_MODEL_ID
from app.evaluation.categories import (
    ROOT_CAUSE_CATEGORIES,
    classify_hypothesis,
)
from app.evaluation.evidence_quality import (
    evaluate_evidence_references,
)
from app.models.incident import Incident, sanitize_incident


DATASET_PATH = "datasets/evaluation/incidents.json"


def load_incidents():
    """Load the evaluation dataset."""
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def classify_result(result):
    """Classify the selected root-cause hypothesis."""

    root_cause_id = result.root_cause.primary_hypothesis_id

    # Explicit abstention when the investigator determines
    # that the available evidence is insufficient.
    if (
        root_cause_id == "NONE"
        and result.root_cause.evidence_sufficiency == "insufficient"
    ):
        return "insufficient_evidence", None

    selected = next(
        (
            hypothesis
            for hypothesis in result.hypotheses
            if hypothesis.hypothesis_id == root_cause_id
        ),
        None,
    )

    if selected is None:
        return "unclassified", None

    category = classify_hypothesis(
        title=selected.title,
        explanation=selected.explanation,
    )

    return category or "unclassified", selected


def print_selected_hypothesis(selected, evidence):
    """Display the selected hypothesis and its referenced evidence."""
    if selected is None:
        print("  Selected hypothesis details unavailable.")
        return

    print(f"  Explanation: {selected.explanation}")
    print(
        f"  Supporting evidence IDs: "
        f"{selected.supporting_evidence}"
    )
    print(
        f"  Contradicting evidence IDs: "
        f"{selected.contradicting_evidence}"
    )
    print(
        f"  Missing evidence IDs: "
        f"{selected.missing_evidence}"
    )

    evidence_by_id = {
        item.evidence_id: item for item in evidence
    }

    referenced_ids = (
        selected.supporting_evidence
        + selected.contradicting_evidence
    )

    for evidence_id in referenced_ids:
        item = evidence_by_id.get(evidence_id)

        if item is not None:
            print(
                f"    {evidence_id}: {item.metric} = {item.value}"
                f" | {item.description}"
            )
        else:
            print(
                f"    {evidence_id}: NOT FOUND in collected evidence"
            )


def create_system_metrics():
    """Create storage for classification and evidence-quality metrics."""
    return {
        "rows": [],
        "evidence_checked": 0,
        "evidence_valid": 0,
        "unknown_references": 0,
        "duplicate_references": 0,
        "overlapping_references": 0,
        "supporting_references": 0,
        "contradicting_references": 0,
        "missing_evidence_requests": 0,
        "hypotheses_without_support": 0,
        "hypotheses_without_contradictions": 0,
    }


def calculate_classification_metrics(rows, categories):
    """
    Calculate per-category precision, recall, F1, and macro-F1.

    Only the actual root-cause categories contribute to macro-F1.

    Predictions such as 'unclassified' and
    'insufficient_evidence' are treated as non-category predictions.
    Therefore, they count as false negatives for the expected
    category but are not introduced as artificial root-cause classes.
    """
    per_category = {}

    for category in categories:
        true_positives = sum(
            row["expected"] == category
            and row["predicted"] == category
            for row in rows
        )

        false_positives = sum(
            row["expected"] != category
            and row["predicted"] == category
            for row in rows
        )

        false_negatives = sum(
            row["expected"] == category
            and row["predicted"] != category
            for row in rows
        )

        precision_denominator = true_positives + false_positives
        recall_denominator = true_positives + false_negatives

        precision = (
            true_positives / precision_denominator
            if precision_denominator
            else 0.0
        )

        recall = (
            true_positives / recall_denominator
            if recall_denominator
            else 0.0
        )

        f1_denominator = precision + recall

        f1 = (
            2 * precision * recall / f1_denominator
            if f1_denominator
            else 0.0
        )

        per_category[category] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": recall_denominator,
        }

    macro_f1 = (
        sum(scores["f1"] for scores in per_category.values())
        / len(per_category)
        if per_category
        else 0.0
    )

    return per_category, macro_f1


def print_classification_metrics(rows):
    """Print accuracy-independent classification metrics."""
    categories = sorted(ROOT_CAUSE_CATEGORIES)

    per_category, macro_f1 = calculate_classification_metrics(
        rows,
        categories,
    )

    print(f"  Macro-F1: {macro_f1:.4f}")
    print("  Per-category metrics:")

    for category, scores in per_category.items():
        print(
            f"    {category}: "
            f"Precision={scores['precision']:.4f}, "
            f"Recall={scores['recall']:.4f}, "
            f"F1={scores['f1']:.4f}, "
            f"Support={scores['support']}"
        )


def print_confusion_matrix(rows):
    """
    Print the expected-versus-predicted confusion matrix.

    'unclassified' and 'insufficient_evidence' are retained as
    prediction columns so that non-classification outcomes remain
    visible without becoming root-cause categories.
    """
    expected_categories = sorted(ROOT_CAUSE_CATEGORIES)

    predicted_categories = sorted(
        ROOT_CAUSE_CATEGORIES
        | {
            "insufficient_evidence",
            "unclassified",
        }
    )

    matrix = defaultdict(lambda: defaultdict(int))

    for row in rows:
        matrix[row["expected"]][row["predicted"]] += 1

    print("  Confusion matrix (expected -> predicted):")
    print(
        f"    Prediction columns: {predicted_categories}"
    )

    for expected_category in expected_categories:
        counts = {
            category: matrix[expected_category][category]
            for category in predicted_categories
        }

        print(
            f"    {expected_category}: {counts}"
        )


def print_evidence_quality_summary(metrics):
    """Print aggregate evidence-reference quality."""
    checked = metrics["evidence_checked"]
    valid = metrics["evidence_valid"]

    valid_rate = valid / checked if checked else 0.0

    print("  Aggregate evidence-reference quality:")
    print(f"    Cases checked: {checked}")
    print(
        f"    Cases with valid references: "
        f"{valid}/{checked}"
    )
    print(
        f"    Reference-validity rate: "
        f"{valid_rate:.1%}"
    )

    print(
        f"    Unknown evidence references: "
        f"{metrics['unknown_references']}"
    )

    print(
        f"    Duplicate evidence references: "
        f"{metrics['duplicate_references']}"
    )

    print(
        f"    Overlapping support/contradiction references: "
        f"{metrics['overlapping_references']}"
    )

    print(
        f"    Total supporting references: "
        f"{metrics['supporting_references']}"
    )

    print(
        f"    Total contradicting references: "
        f"{metrics['contradicting_references']}"
    )

    print(
        f"    Total missing-evidence entries: "
        f"{metrics['missing_evidence_requests']}"
    )

    print(
        f"    Selected hypotheses without supporting evidence: "
        f"{metrics['hypotheses_without_support']}"
    )

    print(
        f"    Selected hypotheses without contradicting evidence: "
        f"{metrics['hypotheses_without_contradictions']}"
    )


def main():
    cases = load_incidents()

    evidence_agent = EvidenceAgent()

    deterministic_agent = InvestigatorAgent()

    llm_client = BedrockLLM(
        model_id=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
    )

    llm_investigator = LLMInvestigator(
        llm_client=llm_client,
    )

    llm_agent = InvestigatorAgent(
        llm_investigator=llm_investigator,
    )

    systems = {
        "Deterministic": create_system_metrics(),
        "LLM": create_system_metrics(),
    }

    for case in cases:
        # Keep the expected evaluation label out of investigator input.
        expected = case["expected_root_cause_category"]

        # The scenario is retained for evidence simulation only.
        incident_data = {
            key: value
            for key, value in case.items()
            if key != "expected_root_cause_category"
        }

        incident = Incident(**incident_data)

        # Collect evidence before removing the simulator scenario.
        evidence = evidence_agent.collect(incident)

        # Both investigators receive the same sanitized incident.
        safe_incident = sanitize_incident(incident)

        assert safe_incident.scenario is None

        deterministic_result = deterministic_agent.investigate(
            incident=safe_incident,
            evidence=evidence,
        )

        llm_result = llm_agent.investigate_with_llm(
            incident=safe_incident,
            evidence=evidence,
        )

        results = {
            "Deterministic": deterministic_result,
            "LLM": llm_result,
        }

        print("\n" + "=" * 70)
        print(f"Incident: {incident.incident_id}")
        print(f"Expected category: {expected}")
        print(
            f"Investigator scenario field: "
            f"{safe_incident.scenario}"
        )

        for system_name, result in results.items():
            predicted, selected = classify_result(result)

            # Three-way evaluation:
            #
            # correct:
            #     Investigator identified the expected category.
            #
            # insufficient_evidence:
            #     Investigator explicitly abstained because
            #     available evidence was insufficient.
            #
            # incorrect:
            #     Investigator selected a different root cause.
            if predicted == expected:
                status = "correct"
            elif predicted == "insufficient_evidence":
                status = "insufficient_evidence"
            else:
                status = "incorrect"

            correct = status == "correct"

            if selected is not None:
                evidence_quality = evaluate_evidence_references(
                    selected,
                    evidence,
                )
            else:
                evidence_quality = {
                    "supporting_count": 0,
                    "contradicting_count": 0,
                    "missing_count": 0,
                    "unknown_evidence_ids": [],
                    "duplicate_evidence_ids": [],
                    "overlapping_evidence_ids": [],
                    "references_valid": False,
                    "has_supporting_evidence": False,
                    "has_contradicting_evidence": False,
                    "has_missing_evidence_recorded": False,
                    "confidence": result.root_cause.confidence,
                }

            metrics = systems[system_name]

            metrics["rows"].append(
                {
                    "incident_id": incident.incident_id,
                    "expected": expected,
                    "predicted": predicted,
                    "confidence": result.root_cause.confidence,
                    "correct": correct,
                    "status": status,
                }
            )

            metrics["evidence_checked"] += 1

            metrics["evidence_valid"] += int(
                evidence_quality["references_valid"]
            )

            metrics["unknown_references"] += len(
                evidence_quality["unknown_evidence_ids"]
            )

            metrics["duplicate_references"] += len(
                evidence_quality["duplicate_evidence_ids"]
            )

            metrics["overlapping_references"] += len(
                evidence_quality["overlapping_evidence_ids"]
            )

            metrics["supporting_references"] += (
                evidence_quality["supporting_count"]
            )

            metrics["contradicting_references"] += (
                evidence_quality["contradicting_count"]
            )

            metrics["missing_evidence_requests"] += (
                evidence_quality["missing_count"]
            )

            metrics["hypotheses_without_support"] += int(
                not evidence_quality["has_supporting_evidence"]
            )

            metrics["hypotheses_without_contradictions"] += int(
                not evidence_quality["has_contradicting_evidence"]
            )

            print(f"\n{system_name}")

            print(
                f"  Root cause: "
                f"{result.root_cause.primary_hypothesis}"
            )

            print(
                f"  Hypothesis ID: "
                f"{result.root_cause.primary_hypothesis_id}"
            )

            print(
                f"  Predicted category: {predicted}"
            )

            print(
                f"  Confidence: "
                f"{result.root_cause.confidence:.2f}"
            )

            print(
                f"  Status: {status}"
            )

            print_selected_hypothesis(
                selected,
                evidence,
            )

            print("  Evidence-reference quality:")

            print(
                f"    Supporting references: "
                f"{evidence_quality['supporting_count']}"
            )

            print(
                f"    Contradicting references: "
                f"{evidence_quality['contradicting_count']}"
            )

            print(
                f"    Missing evidence entries: "
                f"{evidence_quality['missing_count']}"
            )

            print(
                f"    All references valid: "
                f"{evidence_quality['references_valid']}"
            )

            print(
                f"    Unknown evidence IDs: "
                f"{evidence_quality['unknown_evidence_ids']}"
            )

            print(
                f"    Duplicate evidence IDs: "
                f"{evidence_quality['duplicate_evidence_ids']}"
            )

            print(
                f"    Overlapping evidence IDs: "
                f"{evidence_quality['overlapping_evidence_ids']}"
            )

            print(
                f"    Has supporting evidence: "
                f"{evidence_quality['has_supporting_evidence']}"
            )

            print(
                f"    Has contradicting evidence: "
                f"{evidence_quality['has_contradicting_evidence']}"
            )

    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")

    for system_name, system_metrics in systems.items():
        rows = system_metrics["rows"]
        total = len(rows)

        correct_count = sum(
            row["status"] == "correct"
            for row in rows
        )

        incorrect_count = sum(
            row["status"] == "incorrect"
            for row in rows
        )

        insufficient_count = sum(
            row["status"] == "insufficient_evidence"
            for row in rows
        )

        accuracy = (
            correct_count / total
            if total
            else 0.0
        )

        avg_confidence = (
            sum(row["confidence"] for row in rows) / total
            if total
            else 0.0
        )

        print(f"\n{system_name}")
        print(f"  Total cases: {total}")
        print(
            f"  Correct: "
            f"{correct_count}/{total}"
        )
        print(
            f"  Incorrect: "
            f"{incorrect_count}/{total}"
        )
        print(
            f"  Insufficient evidence: "
            f"{insufficient_count}/{total}"
        )
        print(
            f"  Accuracy: "
            f"{accuracy:.1%}"
        )
        print(
            f"  Average confidence: "
            f"{avg_confidence:.2f}"
        )

        print_classification_metrics(rows)
        print_confusion_matrix(rows)
        print_evidence_quality_summary(system_metrics)

    print("\n" + "=" * 70)
    print("Evaluation complete.")

    print(
        "Note: results use a synthetic dataset; "
        "they do not establish real-world diagnostic accuracy."
    )


if __name__ == "__main__":
    main()