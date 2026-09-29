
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
    print(f"  Supporting evidence IDs: {selected.supporting_evidence}")
    print(f"  Contradicting evidence IDs: {selected.contradicting_evidence}")
    print(f"  Missing evidence IDs: {selected.missing_evidence}")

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
            print(f"    {evidence_id}: NOT FOUND in collected evidence")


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


def main():
    cases = load_incidents()
    evidence_agent = EvidenceAgent()

    deterministic_agent = InvestigatorAgent()

    llm_client = BedrockLLM(
        model_id=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
    )
    llm_investigator = LLMInvestigator(llm_client=llm_client)

    llm_agent = InvestigatorAgent(
        llm_investigator=llm_investigator,
    )

    systems = {
        "Deterministic": create_system_metrics(),
        "LLM": create_system_metrics(),
    }

    for case in cases:
        # Keep evaluation labels out of the investigator input.
        expected = case["expected_root_cause_category"]

        # The scenario is used only by the simulator to generate evidence.
        incident_data = {
            key: value
            for key, value in case.items()
            if key != "expected_root_cause_category"
        }
        incident = Incident(**incident_data)

        evidence = evidence_agent.collect(incident)

        # Both investigators receive the sanitized incident.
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
        print(f"Investigator scenario field: {safe_incident.scenario}")

        for system_name, result in results.items():
            predicted, selected = classify_result(result)
            correct = predicted == expected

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
            print(f"  Root cause: {result.root_cause.primary_hypothesis}")
            print(
                f"  Hypothesis ID: "
                f"{result.root_cause.primary_hypothesis_id}"
            )
            print(f"  Predicted category: {predicted}")
            print(f"  Confidence: {result.root_cause.confidence:.2f}")
            print(f"  Correct: {correct}")

            print_selected_hypothesis(selected, evidence)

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

    categories = sorted(ROOT_CAUSE_CATEGORIES | {"unclassified"})

    print("\n" + "=" * 70)
    print("EVALUATION SUMMARY")

    for system_name, system_metrics in systems.items():
        rows = system_metrics["rows"]
        total = len(rows)
        correct_count = sum(row["correct"] for row in rows)

        accuracy = correct_count / total if total else 0.0
        avg_confidence = (
            sum(row["confidence"] for row in rows) / total
            if total
            else 0.0
        )

        print(f"\n{system_name}")
        print(f"  Total cases: {total}")
        print(f"  Correct: {correct_count}/{total}")
        print(f"  Accuracy: {accuracy:.1%}")
        print(f"  Average confidence: {avg_confidence:.2f}")

        # Classification confusion matrix.
        matrix = defaultdict(lambda: defaultdict(int))

        for row in rows:
            matrix[row["expected"]][row["predicted"]] += 1

        print("  Confusion matrix (expected -> predicted):")

        for expected_category in sorted(ROOT_CAUSE_CATEGORIES):
            counts = {
                category: matrix[expected_category][category]
                for category in categories
            }
            print(f"    {expected_category}: {counts}")

        # Aggregate evidence-reference quality.
        checked = system_metrics["evidence_checked"]
        valid = system_metrics["evidence_valid"]

        valid_rate = valid / checked if checked else 0.0

        print("  Aggregate evidence-reference quality:")
        print(f"    Cases checked: {checked}")
        print(f"    Cases with valid references: {valid}/{checked}")
        print(f"    Reference-validity rate: {valid_rate:.1%}")
        print(
            f"    Unknown evidence references: "
            f"{system_metrics['unknown_references']}"
        )
        print(
            f"    Duplicate evidence references: "
            f"{system_metrics['duplicate_references']}"
        )
        print(
            f"    Overlapping support/contradiction references: "
            f"{system_metrics['overlapping_references']}"
        )
        print(
            f"    Total supporting references: "
            f"{system_metrics['supporting_references']}"
        )
        print(
            f"    Total contradicting references: "
            f"{system_metrics['contradicting_references']}"
        )
        print(
            f"    Total missing-evidence entries: "
            f"{system_metrics['missing_evidence_requests']}"
        )
        print(
            f"    Selected hypotheses without supporting evidence: "
            f"{system_metrics['hypotheses_without_support']}"
        )
        print(
            f"    Selected hypotheses without contradicting evidence: "
            f"{system_metrics['hypotheses_without_contradictions']}"
        )

    print("\n" + "=" * 70)
    print("Evaluation complete.")
    print(
        "Note: results use a synthetic dataset; "
        "they do not establish real-world diagnostic accuracy."
    )


if __name__ == "__main__":
    main()