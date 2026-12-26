
from collections import Counter
from typing import Any


def evaluate_evidence_references(
    selected_hypothesis: Any,
    evidence: list,
) -> dict:
    """Evaluate the structural quality of hypothesis evidence references."""

    evidence_by_id = {
        item.evidence_id: item
        for item in evidence
    }

    supporting = list(selected_hypothesis.supporting_evidence)
    contradicting = list(selected_hypothesis.contradicting_evidence)
    missing = list(selected_hypothesis.missing_evidence)

    referenced = supporting + contradicting
    reference_counts = Counter(referenced)

    unknown_ids = sorted(set(referenced) - set(evidence_by_id))
    duplicate_ids = sorted(
        evidence_id
        for evidence_id, count in reference_counts.items()
        if count > 1
    )

    # Evidence cannot simultaneously support and contradict
    # the same hypothesis without being explicitly reconciled.
    overlapping_ids = sorted(set(supporting) & set(contradicting))

    return {
        "supporting_count": len(supporting),
        "contradicting_count": len(contradicting),
        "missing_count": len(missing),
        "unknown_evidence_ids": unknown_ids,
        "duplicate_evidence_ids": duplicate_ids,
        "overlapping_evidence_ids": overlapping_ids,
        "references_valid": not unknown_ids,
        "has_supporting_evidence": len(supporting) > 0,
        "has_contradicting_evidence": len(contradicting) > 0,
        "has_missing_evidence_recorded": len(missing) > 0,
        "confidence": selected_hypothesis.confidence,
    }