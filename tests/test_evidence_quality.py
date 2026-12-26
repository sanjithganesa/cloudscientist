
from datetime import datetime, timezone

from app.evaluation.evidence_quality import (
    evaluate_evidence_references,
)
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis


def make_evidence(evidence_id: str = "E1") -> Evidence:
    return Evidence(
        evidence_id=evidence_id,
        source="metrics",
        timestamp=datetime.now(timezone.utc),
        metric="database_cpu",
        value=94,
        description="Database CPU utilization reached 94%.",
        strength="strong",
    )


def make_hypothesis(**overrides) -> Hypothesis:
    data = {
        "hypothesis_id": "H1",
        "title": "Database CPU saturation",
        "explanation": "High database CPU may increase latency.",
        "supporting_evidence": ["E1"],
        "contradicting_evidence": [],
        "missing_evidence": ["Query execution plan"],
        "confidence": 0.75,
    }
    data.update(overrides)
    return Hypothesis(**data)


def test_valid_evidence_references():
    result = evaluate_evidence_references(
        make_hypothesis(),
        [make_evidence("E1")],
    )

    assert result["references_valid"] is True
    assert result["has_supporting_evidence"] is True
    assert result["unknown_evidence_ids"] == []
    assert result["missing_count"] == 1
    assert result["confidence"] == 0.75


def test_unknown_evidence_reference():
    result = evaluate_evidence_references(
        make_hypothesis(supporting_evidence=["UNKNOWN"]),
        [make_evidence("E1")],
    )

    assert result["references_valid"] is False
    assert result["unknown_evidence_ids"] == ["UNKNOWN"]


def test_duplicate_evidence_reference():
    result = evaluate_evidence_references(
        make_hypothesis(
            supporting_evidence=["E1", "E1"],
        ),
        [make_evidence("E1")],
    )

    assert result["duplicate_evidence_ids"] == ["E1"]


def test_overlapping_supporting_and_contradicting_evidence():
    result = evaluate_evidence_references(
        make_hypothesis(
            supporting_evidence=["E1"],
            contradicting_evidence=["E1"],
        ),
        [make_evidence("E1")],
    )

    assert result["overlapping_evidence_ids"] == ["E1"]


def test_no_supporting_evidence():
    result = evaluate_evidence_references(
        make_hypothesis(supporting_evidence=[]),
        [make_evidence("E1")],
    )

    assert result["has_supporting_evidence"] is False


def test_empty_evidence_collection():
    result = evaluate_evidence_references(
        make_hypothesis(supporting_evidence=["E1"]),
        [],
    )

    assert result["references_valid"] is False
    assert result["unknown_evidence_ids"] == ["E1"]
