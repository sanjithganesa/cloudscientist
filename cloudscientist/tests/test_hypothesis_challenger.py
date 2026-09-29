from app.agents.hypothesis_challenger import (
    HypothesisChallenger,
)
from app.models.hypothesis import Hypothesis


def test_challenger_handles_arbitrary_hypotheses():

    hypotheses = [
        Hypothesis(
            hypothesis_id="HX-101",
            title="Database connection leak",
            explanation=(
                "A connection leak may have gradually "
                "consumed the available database connections."
            ),
            supporting_evidence=["E1"],
            contradicting_evidence=[],
            missing_evidence=[
                "Connection lifecycle metrics"
            ],
            confidence=0.60,
        ),
        Hypothesis(
            hypothesis_id="HX-202",
            title="Database lock contention",
            explanation=(
                "Long-running locks may have prevented "
                "queries from completing normally."
            ),
            supporting_evidence=["E2"],
            contradicting_evidence=["E3"],
            missing_evidence=[
                "Database lock wait metrics"
            ],
            confidence=0.40,
        ),
        Hypothesis(
            hypothesis_id="HX-303",
            title="Downstream service timeout",
            explanation=(
                "A downstream dependency may have "
                "caused requests to remain pending."
            ),
            supporting_evidence=[],
            contradicting_evidence=[],
            missing_evidence=[
                "Downstream request latency"
            ],
            confidence=0.20,
        ),
    ]

    challenger = HypothesisChallenger()

    challenges = challenger.challenge(
        hypotheses
    )

    assert len(challenges) == 3

    # --------------------------------------------------
    # First hypothesis
    # --------------------------------------------------

    assert (
        challenges[0].hypothesis_id
        == "HX-101"
    )

    assert len(
        challenges[0].weaknesses
    ) > 0

    assert len(
        challenges[0].alternative_explanations
    ) > 0

    assert (
        "Connection lifecycle metrics"
        in challenges[0].required_evidence
    )

    # --------------------------------------------------
    # Second hypothesis
    # --------------------------------------------------

    assert (
        challenges[1].hypothesis_id
        == "HX-202"
    )

    assert len(
        challenges[1].weaknesses
    ) > 0

    assert (
        "Database lock wait metrics"
        in challenges[1].required_evidence
    )

    # --------------------------------------------------
    # Third hypothesis
    # --------------------------------------------------

    assert (
        challenges[2].hypothesis_id
        == "HX-303"
    )

    assert len(
        challenges[2].weaknesses
    ) > 0

    assert (
        "Downstream request latency"
        in challenges[2].required_evidence
    )


def test_challenger_preserves_hypothesis_ids():

    hypotheses = [
        Hypothesis(
            hypothesis_id="CUSTOM-1",
            title="Custom hypothesis",
            explanation="A custom explanation.",
            supporting_evidence=["E1"],
            contradicting_evidence=[],
            missing_evidence=[],
            confidence=0.50,
        )
    ]

    challenger = HypothesisChallenger()

    challenges = challenger.challenge(
        hypotheses
    )

    assert len(challenges) == 1

    assert (
        challenges[0].hypothesis_id
        == "CUSTOM-1"
    )


from datetime import datetime, timezone

from app.models.evidence import Evidence


def test_challenger_detects_unknown_evidence_ids():
    hypothesis = Hypothesis(
        hypothesis_id="H-UNKNOWN",
        title="Database CPU saturation",
        explanation="High CPU may cause latency.",
        supporting_evidence=["E-MISSING"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.7,
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp=datetime.now(timezone.utc),
            metric="database_cpu",
            value=94,
            description="Database CPU reached 94%.",
            strength="strong",
        )
    ]

    challenges = HypothesisChallenger().challenge(
        [hypothesis],
        evidence=evidence,
    )

    assert len(challenges) == 1
    assert any(
        "E-MISSING" in weakness
        for weakness in challenges[0].weaknesses
    )
    assert any(
        "E-MISSING" in item
        for item in challenges[0].required_evidence
    )


def test_challenger_accepts_known_evidence_references():
    hypothesis = Hypothesis(
        hypothesis_id="H-VALID",
        title="Database CPU saturation",
        explanation="High CPU may cause latency.",
        supporting_evidence=["E1"],
        contradicting_evidence=[],
        missing_evidence=[],
        confidence=0.7,
    )

    evidence = [
        Evidence(
            evidence_id="E1",
            source="metrics",
            timestamp=datetime.now(timezone.utc),
            metric="database_cpu",
            value=94,
            description="Database CPU reached 94%.",
            strength="strong",
        )
    ]

    challenges = HypothesisChallenger().challenge(
        [hypothesis],
        evidence=evidence,
    )

    assert len(challenges) == 1
    assert not any(
        "were not supplied" in weakness
        for weakness in challenges[0].weaknesses
    )