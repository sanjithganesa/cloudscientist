
from datetime import datetime, timezone

import pytest

from app.agents.evidence_relationship_validator import (
    EvidenceRelationshipValidator,
)
from app.models.evidence import Evidence
from app.models.hypothesis import Hypothesis


def make_evidence(evidence_id, metric, value, description):
    return Evidence(
        evidence_id=evidence_id,
        source="test",
        timestamp=datetime.now(timezone.utc),
        metric=metric,
        value=value,
        description=description,
        strength="strong",
    )


def make_hypothesis(
    supporting=None,
    contradicting=None,
    title="Database Connection Pool Exhaustion",
):
    return Hypothesis(
        hypothesis_id="H1",
        title=title,
        explanation="The application cannot acquire database connections.",
        supporting_evidence=supporting or [],
        contradicting_evidence=contradicting or [],
        missing_evidence=[],
        confidence=0.5,
    )


def test_low_cpu_is_removed_from_pool_contradictions():
    validator = EvidenceRelationshipValidator()

    evidence = [
        make_evidence(
            "E2",
            "database_cpu_percent",
            42,
            "Database CPU utilization",
        )
    ]

    hypothesis = make_hypothesis(contradicting=["E2"])

    result = validator.validate([hypothesis], evidence)[0]

    assert result.contradicting_evidence == []
    assert result.supporting_evidence == []


def test_relevant_support_is_preserved():
    validator = EvidenceRelationshipValidator()

    evidence = [
        make_evidence(
            "E1",
            "active_connections",
            495,
            "Database connections near configured maximum",
        )
    ]

    hypothesis = make_hypothesis(supporting=["E1"])

    result = validator.validate([hypothesis], evidence)[0]

    assert result.supporting_evidence == ["E1"]


def test_unknown_evidence_id_is_rejected():
    validator = EvidenceRelationshipValidator()

    hypothesis = make_hypothesis(supporting=["UNKNOWN"])

    with pytest.raises(ValueError, match="unknown evidence IDs"):
        validator.validate([hypothesis], [])


def test_overlapping_relationships_are_rejected():
    validator = EvidenceRelationshipValidator()

    evidence = [
        make_evidence("E1", "active_connections", 495, "Connection count")
    ]

    hypothesis = make_hypothesis(
        supporting=["E1"],
        contradicting=["E1"],
    )

    with pytest.raises(ValueError, match="cannot support and contradict"):
        validator.validate([hypothesis], evidence)
